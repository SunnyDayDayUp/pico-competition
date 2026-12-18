import copy
import json
import struct
import unittest
import zipfile
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import server


class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.book = dict(title="例", source="", style="墨", edition="样章", approved=False,
                         pages=[dict(id=k, title=k, seconds=25, text="", voice="", scene="林",
                                     sound="", panorama="丘" if k == "b" else "", note="")
                                for k in ("a", "b", "c")], assets={})
        self.pic = b'\x89PNG\r\n\x1a\n'  # signature fixture, not a production image
        meta = b'{"meshes":[{}]} '
        self.glb = struct.pack('<4sIII4s', b'glTF', 2, len(meta)+20, len(meta), b'JSON') + meta

    def approve(self):
        self.book['checked'] = [p['id'] for p in self.book['pages']]
        server.update(self.book, 'approve', self.book)

    def choose(self, key='ref-one'):
        server.upload(self.root, self.book, key, 'image', self.pic+key.encode())
        image = self.book['samples'][key]['image']
        server.update(self.book, 'direction', dict(key=key, image=image, brief='墨'))

    def fill(self):
        self.approve()
        self.choose()
        for key in server.slots(self.book):
            server.upload(self.root, self.book, key, 'image', self.pic)
            server.update(self.book, 'review', dict(key=key, note='', approved=True))
        self.assertEqual(server.stage(self.book), 4)
        for key in server.slots(self.book):
            server.upload(self.root, self.book, key, 'model', self.glb)
        self.assertEqual(server.stage(self.book), 5)

    def test_shared_reference_review(self):
        self.fill()
        original = copy.deepcopy(self.book['assets'])
        for kind in ('cast', 'setting'):
            key = 'ref-' + kind
            server.upload(self.root, self.book, key, 'image', self.pic)
            ref = self.book['samples'][key]
            ref['kind'] = kind
            data = dict(key=key, image=ref['image'], approved=True)
            server.update(self.book, 'reference-review', data)
            self.assertTrue(ref['approved'])
            self.assertEqual(original, self.book['assets'])
            with self.assertRaises(ValueError):
                server.update(self.book, 'reference-review', dict(data, image='stale'))
            with self.assertRaises(ValueError):
                server.update(self.book, 'direction', dict(data, brief='other'))
            server.update(self.book, 'reference-review', dict(data, approved=False))
            self.assertFalse(ref['approved'])
            self.assertEqual(server.stage(self.book), 5)
        server.upload(self.root, self.book, 'a-mini', 'image', self.pic+b'new')
        self.assertEqual(ref['image'], original['a-mini']['image'])

    def test_prototype_and_notes(self):
        self.approve()
        self.choose()
        key = 'a-mini'
        model = 'media/' + '1'*64 + '.glb'
        for slot in server.slots(self.book):
            server.upload(self.root, self.book, slot, 'image', self.pic)
            server.update(self.book, 'review', dict(key=slot, note='', approved=True))
            self.book['assets'][slot]['prototype'] = model
        self.assertEqual(server.stage(self.book), 4)
        with self.assertRaises(ValueError):
            server.package(self.root, self.book, BytesIO())

        note = dict(key=key, model=model, part='13_Old_pine', text='枝再低些',
                    solo=True, position=[.1,.02,.3], camera=[0,.42,1], target=[0,.02,0])
        server.update(self.book,'model-note',note)
        server.write(self.root,self.book)
        self.book = json.loads((self.root/'book.json').read_text())
        group = self.book['modelNotes'][key][model]
        for field in ('camera','target','position','solo','part','text'):
            self.assertEqual(group[0][field], note[field])
        for coords in ([.1,.2],[.1,.2,float('nan')],[1,2,True]):
            with self.assertRaises(ValueError):
                server.update(self.book,'model-note',dict(note,position=coords))
        server.update(self.book,'model-note',dict(key=key,model=model,remove=group[0]['id']))
        self.assertEqual(group,[])
        server.update(self.book,'model-note',note)
        server.upload(self.root,self.book,key,'model',self.glb)
        with self.assertRaises(ValueError):
            server.update(self.book,'model-note',note)
        server.upload(self.root,self.book,key,'image',self.pic+b'new')
        self.assertNotIn('prototype',self.book['assets'][key])
        self.assertEqual(len(self.book['modelNotes'][key][model]),1)

    def test_motion_time_and_late_note(self):
        self.fill()
        asset = self.book['assets']['a-mini']
        old = 'media/' + '3'*64 + '.glb'
        asset['prototypeHistory'] = {'0.2': dict(model=old)}
        note = dict(key='a-mini',model=old,part='27 Lantern',text='摆幅小一点',
                    position=[0,0,0],camera=[1,1,1],target=[0,0,0],time=1.625)
        with self.assertRaises(ValueError):
            server.update(self.book,'model-note',note)
        server.update(self.book,'model-note',dict(note,archive=True))
        self.assertEqual(self.book['modelNotes']['a-mini'][old][0]['time'],1.625)
        self.assertNotIn(asset['model'],self.book['modelNotes']['a-mini'])
        for t in (-1,float('inf'),True,'1.6'):
            with self.assertRaises(ValueError):
                server.update(self.book,'model-note',dict(note,archive=True,time=t))
        with self.assertRaises(ValueError):
            server.update(self.book,'model-note',dict(note,archive=True,model='unknown'))

    def test_todos_follow_page_and_never_enter_bundle(self):
        self.fill()
        original = copy.deepcopy(self.book['assets'])
        server.update(self.book,'todo',dict(title=' 虎影 ',page='a',state='discuss',at=.8,text='暂不修改'))
        task = self.book['todos'][0]
        self.assertEqual((task['title'],task['at']),('虎影',.8))
        server.update(self.book,'todo',dict(id=task['id'],state='done'))
        self.assertEqual(task['previousState'],'discuss')
        server.update(self.book,'todo',dict(id=task['id'],state=task['previousState'],title='草丛中的虎影'))
        self.book['pages'].reverse()
        self.assertEqual(task['page'],'a')
        self.assertEqual(task['state'],'discuss')
        server.update(self.book,'todo',dict(title='全书色彩'))
        self.assertEqual(len(self.book['todos']),2)
        server.write(self.root,self.book)
        self.assertEqual(json.loads((self.root/'book.json').read_text())['todos'],self.book['todos'])
        self.assertEqual(self.book['assets'],original)
        buffer = BytesIO()
        server.package(self.root,self.book,buffer)
        with zipfile.ZipFile(buffer) as z:
            self.assertNotIn('todos',json.loads(z.read('story.json')))

    def test_bad_todos(self):
        for fields in (dict(title='  '),dict(state='bad'),dict(at=17),
                       dict(page='a',at=26),dict(page='a',at=-.4),dict(page='none'),
                       dict(page='a',at=float('nan')),dict(id='missing')):
            with self.assertRaises(ValueError):
                server.update(self.book,'todo',dict({'title':'t'},**fields))
        self.assertFalse(self.book['todos'])

    def test_panorama_study_independent_review(self):
        self.fill()
        a=self.book['assets']['b-pano']
        original=copy.deepcopy(a)
        study='media/'+'b'*64+'.png'
        a['study']=dict(image=study,approved=False)
        item=dict(key='b-pano-study',image=study,shape='point',bounds=[.33,.55,0,0],text='虎的距离')
        server.update(self.book,'mark',item)
        self.assertEqual(self.book['annotations']['b-pano-study'][study]['marks'][0]['text'],'虎的距离')
        with self.assertRaises(ValueError):
            server.update(self.book,'mark',dict(item,image=a['image']))
        with self.assertRaises(ValueError):
            server.update(self.book,'study-review',dict(item,image=a['image'],approved=True))
        for approved in (True,False):
            server.update(self.book,'study-review',dict(item,approved=approved))
            self.assertEqual(a['study']['approved'],approved)
            self.assertEqual(original,{k:v for k,v in a.items() if k!='study'})
            self.assertEqual(server.stage(self.book),5)

    def test_stage_locks(self):
        with self.assertRaises(ValueError):
            server.upload(self.root, self.book, 'a-mini', 'image', self.pic)
        self.approve()
        self.assertEqual(server.stage(self.book), 2)
        with self.assertRaises(ValueError):
            server.upload(self.root, self.book, 'a-mini', 'image', self.pic)
        self.choose()
        self.assertEqual(server.stage(self.book), 3)
        with self.assertRaises(ValueError):
            server.upload(self.root, self.book, 'a-mini', 'model', self.glb)
        with self.assertRaises(ValueError):
            server.update(self.book, 'draft', self.book)
        with self.assertRaises(ValueError):
            server.package(self.root, self.book, BytesIO())

    def test_panorama_limits(self):
        self.book['pages'][1]['panorama'] = ''
        with self.assertRaises(ValueError):
            self.approve()
        for p in self.book['pages']:
            p['panorama'] = 'x'
        with self.assertRaises(ValueError):
            server.normalize(self.book)
        self.book['pages'][0]['panorama'] = ''
        self.approve()
        self.assertEqual(len(list(server.slots(self.book))),5)

    def test_bundle_and_image_replacement(self):
        self.fill()
        buffer = BytesIO()
        server.package(self.root, self.book, buffer)
        with zipfile.ZipFile(buffer) as z:
            self.assertEqual(len(z.namelist()), 5)
            pages = json.loads(z.read('story.json'))['pages']
            self.assertEqual([p['id'] for p in pages], list('abc'))
            self.assertNotIn('note', pages[0])
            self.assertEqual(z.read(pages[1]['immersive']), self.glb)
        server.upload(self.root, self.book, 'b-pano', 'image', self.pic+b'new')
        self.assertEqual(server.stage(self.book), 3)
        self.assertNotIn('model', self.book['assets']['b-pano'])
        self.assertIn('model', self.book['assets']['b-mini'])

    def test_revision(self):
        self.fill()
        server.write(self.root, self.book)
        server.update(self.book, 'reopen', {})
        data = copy.deepcopy(self.book)
        data['pages'][0]['note'] = '仅批注'
        data['pages'][1]['scene'] = '新构图'
        server.update(self.book, 'draft', data)
        self.assertEqual(sorted(self.book['assets']), ['a-mini','c-mini'])
        server.write(self.root, self.book)
        self.assertEqual(len(list((self.root/'.history').glob('*.json'))),1)
        data['style'] = '纸艺'
        server.update(self.book, 'draft', data)
        self.assertFalse(self.book['assets'])
        self.assertNotIn('artChoice', self.book)

    def test_sample_before_pagination(self):
        self.choose()
        self.assertEqual(server.stage(self.book), 1)
        self.approve()
        self.assertEqual(server.stage(self.book), 3)

    def test_change_direction(self):
        self.fill()
        self.choose('ref-two')
        self.assertEqual(server.stage(self.book), 3)
        self.assertTrue(all(a['image'] and not a['approved'] and 'model' not in a
                            for a in self.book['assets'].values()))

    def test_previous_version_marks(self):
        self.fill()
        key = 'b-pano'
        old = self.book['assets'][key]['image']
        item = dict(key=key, image=old, shape='ellipse', bounds=[.2,.3,.3,.4], text='远山')
        server.update(self.book, 'mark', item)
        server.upload(self.root, self.book, key, 'image', self.pic+b'new')
        with self.assertRaises(ValueError):
            server.update(self.book, 'mark', item)
        versions = self.book['annotations'][key]
        self.assertEqual(versions[old]['marks'][0]['text'], '远山')
        self.assertNotIn(self.book['assets'][key]['image'], versions)

    def test_sample_marks(self):
        self.choose()
        key = 'ref-one'
        img = self.book['samples'][key]['image']
        item = dict(key=key, image=img, shape='point', bounds=[.1,.9,0,0], text='月')
        server.update(self.book, 'mark', item)
        server.update(self.book, 'mark', dict(item, shape='whole', bounds=[0,0,1,1]))
        server.update(self.book, 'mark', dict(item, id=1, text='月色'))
        marks = self.book['annotations'][key][img]['marks']
        self.assertEqual(marks[0]['text'], '月色')
        server.update(self.book, 'mark', dict(key=key, image=img, id=1, remove=True))
        server.update(self.book, 'mark', dict(item, shape='rect', bounds=[0,0,.3,.4]))
        self.assertEqual([m['id'] for m in marks], [2,3])
        for bad in [[0,0,0,0], [.6,.5,.7,.3], [0,0,1,-1], [0,0,1,float('nan')]]:
            with self.assertRaises(ValueError):
                server.update(self.book, 'mark', dict(item, shape='rect', bounds=bad))


if __name__ == '__main__':
    unittest.main()
