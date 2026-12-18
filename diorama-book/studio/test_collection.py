import unittest
import server


class Collection(unittest.TestCase):
    def setUp(self):
        self.asset={'approved':False,'model':'prop','origins':{'mountain':'draft'}}
        self.scene={'approved':False,'model':'draft'}
        self.book={'approved':True,'artChoice':{'key':'c'},'pages':[{'id':'mountain','panorama':''}],
                   'assets':{'mountain-mini':{'prototype':'draft','approved':True,'prototypeVersion':'0.6',
                             'prototypeHistory':{'0.6':self.scene}}},
                   'collection':{'horse':self.asset}}

    def test_independent_reviews(self):
        server.update(self.book,'collection-review',dict(key='horse',model='prop',approved=True))
        self.assertTrue(self.asset['approved'])
        self.assertFalse(self.scene['approved'])
        server.update(self.book,'prototype-review',dict(key='mountain-mini',model='draft',approved=True))
        self.assertTrue(self.scene['approved'])
        self.assertEqual(server.stage(self.book),4)
        server.update(self.book,'collection-review',dict(key='horse',model='prop',approved=False))
        self.assertTrue(self.scene['approved'])

    def test_stale_scene(self):
        self.book['assets']['mountain-mini']['prototype']='replacement'
        with self.assertRaises(ValueError):
            server.update(self.book,'collection-review',dict(key='horse',model='prop',approved=True))
        with self.assertRaises(ValueError):
            server.update(self.book,'prototype-review',dict(key='mountain-mini',model='draft',approved=True))

    def test_notes_by_model(self):
        data=dict(key='collection:horse',model='prop',part='20',text='马蹄',position=[0]*3,camera=[1]*3,target=[0]*3)
        server.update(self.book,'model-note',data)
        notes=self.book['modelNotes'][data['key']]['prop']
        self.assertEqual(notes[0]['text'],'马蹄')
        server.update(self.book,'model-note',dict(data,remove=notes[0]['id']))
        self.assertFalse(notes)
        with self.assertRaises(ValueError):
            server.update(self.book,'model-note',dict(data,model='draft'))
