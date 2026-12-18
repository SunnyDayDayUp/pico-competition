"""Project-wide preview settings, independent of book approvals and asset hashes."""
import json
import re
import tempfile
import os
if os.name == 'nt':
    import msvcrt
else:
    import fcntl

def read(root):
    path = root / 'visual-library.json'
    return json.loads(path.read_text(encoding='utf8')) if path.exists() else {}

def save(root, data, expected, digest):
    key, value = data['key'], data['value']
    cast = key.startswith('cast-')
    if cast:
        counts = dict(li=4,yuan=4,attendant=2,officer=1,wife=1,child=1,crowd=4,clerks=2)
        if not re.fullmatch(r'cast-[a-z0-9_-]{1,200}',key):
            raise ValueError('无效的场景人物')
        if value is not None and not (isinstance(value,dict) and set(value)=={'id','member','action','start'}
                and isinstance(value['id'],str) and value['id'] in counts
                and type(value['member']) is int and 0<=value['member']<counts[value['id']]
                and value['action'] in ('stand','walk','bow','ride','sit','kneel')
                and type(value['start']) in (float,int) and 0<=value['start']<=86400):
            raise ValueError('人物动作参数不正确')
    elif not re.fullmatch(r'(person|place)-[a-z0-9_-]{1,150}', key):
        raise ValueError('无效的关联项')
    elif not (isinstance(value, dict) and set(value)=={'tint','strength','light'}
            and isinstance(value['tint'],str) and re.fullmatch('#[0-9a-fA-F]{6}',value['tint'])
            and type(value['strength']) is int and 0<=value['strength']<=100
            and type(value['light']) is int and 50<=value['light']<=160):
        raise ValueError('外观参数不正确')
    # Serialize the HTTP server and short-lived Electron bridge processes.
    with open(__file__, 'rb') as lock:
        if os.name == 'nt':
            msvcrt.locking(lock.fileno(),msvcrt.LK_LOCK,1)
        else:
            fcntl.flock(lock, fcntl.LOCK_EX)
        current = read(root)
        if expected != digest(current):
            return None
        if (value is not None if cast else value['strength'] or value['light']!=100):
            current[key] = value
        else:
            current.pop(key,None)
        with tempfile.NamedTemporaryFile(mode='w',dir=root,encoding='utf8',delete=False) as tmp:
            json.dump(current,tmp,ensure_ascii=False,indent=2,sort_keys=True)
            tmp.write('\n')
        (root / tmp.name).replace(root/'visual-library.json')
        return current

def catalog(root, ident):
    result=[]
    for path in sorted(root.glob('*/book.json'),reverse=True):
        if not ident.fullmatch(path.parent.name):continue
        b=json.loads(path.read_text(encoding='utf8'))
        for index,p in enumerate(b['pages'],1):
            for kind in ('mini','pano') if p['panorama'].strip() else ('mini',):
                a=b['assets'].get(p['id']+'-'+kind,{})
                result.append(dict(story=path.parent.name,edition=b.get('edition') or b['title'],
                    page=p['id'],title=p['title'],number=index,kind=kind,
                    model=a.get('model') or a.get('prototype'),version=a.get('prototypeVersion'),
                    image=(a.get('study') or {}).get('image') or a.get('image') or a.get('prototypePreview')))
    return result
