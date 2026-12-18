"""Publish only snapshots that still match the scene versions they came from."""
import json,hashlib,struct
from register import server,project

def register():
    folder=project/'stories/sangetsuki-long'
    path=folder/'book.json'
    raw=path.read_bytes()
    b=json.loads(raw)
    entries=json.loads((folder/'build/collection/manifest.json').read_text())
    library=b.setdefault('collection',{})
    lengths={p['id']:p['seconds'] for p in b['pages']}
    for key,item in entries.items():
        assert server.IDENT.fullmatch(key) and item['source'] in item['uses']
        for page,t in item['uses'].items():
            assert 0<=t<=lengths[page]
            assert item['origins'][page]==b['assets'][page+'-mini']['prototype']
        for field in ('preview','model'):
            file=folder/item[field]
            data=file.read_bytes()
            assert hashlib.sha256(data).hexdigest()==file.stem
            if field=='model':
                assert struct.unpack('<4sII',data[:12])==(b'glTF',2,len(data))
                doc=json.loads(data[20:20+int.from_bytes(data[12:16],'little')])
                assert not doc.get('animations') and doc['meshes'] and doc['images']
                assert all('bufferView' in im for im in doc['images'])
                assert all('COLOR_0' in p['attributes'] for m in doc['meshes'] for p in m['primitives'])
            else:assert data.startswith(b'\x89PNG')
        old=library.get(key,{})
        history=old.get('history',{})
        if old.get('model') and old['model']!=item['model']:
            if old['version']==item['version'] and old['approved']:
                raise ValueError('请为已确认资产增加版本号 '+key)
            history[old['model']]={k:v for k,v in old.items() if k!='history'}
        item['approved']=old.get('model')==item['model'] and old.get('approved',False)
        item['history']=history
        library[key]=item
    if raw!=path.read_bytes():raise RuntimeError('书稿已更新，请重新注册')
    if b!=json.loads(raw):server.write(folder,b)
    print(len(entries),'assets,',sum(len(a['uses']) for a in entries.values()),'scene links')
if __name__=='__main__':register()
