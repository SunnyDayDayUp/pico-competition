"""Register review models separately from the four production assets."""
import json, sys, struct, hashlib
from pathlib import Path
project=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project/'studio'))
import server

def add(folder,book,key,file,revision,title,direction):
    asset=book['assets'][key]
    assert asset['approved']
    data=file.read_bytes()
    assert struct.unpack('<4sII',data[:12])==(b'glTF',2,len(data))
    doc=json.loads(data[20:20+int.from_bytes(data[12:16],'little')])
    assert doc['images'] and all('bufferView'in i for i in doc['images'])
    assert all('COLOR_0'in p['attributes'] for m in doc['meshes'] for p in m['primitives'])
    count=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives'])
    dest=folder/'media'/(hashlib.sha256(data).hexdigest()+'.glb')
    model=str(dest.relative_to(folder))
    history=asset.setdefault('prototypeHistory',{})
    previous=history.get(revision,{})
    if previous.get('approved') and previous['model']!=model:
        raise ValueError('不能覆盖已经确认的样板，请增加版本号')
    if not dest.exists():dest.write_bytes(data)
    assert dest.read_bytes()==data
    history[revision]=dict(model=model,name=title,approved=previous.get('approved',False))
    asset.update(prototype=model,prototypeVersion=revision,direction=direction)
    print(file.name,len(doc['meshes']),'meshes',count,'triangles',len(data),'bytes')

def register():
    folder=project/'stories/sangetsuki-demo'
    cfg=json.loads((folder/'scenes/reunion.json').read_text())
    path=folder/'book.json'
    before=path.read_bytes()
    book=json.loads(before)
    assert server.stage(book)>=4
    rev='0.3'
    assert book['assets'][cfg['id']]['prototypeHistory']['0.2']['approved']
    add(folder,book,cfg['id'],folder/'build'/('reunion-v'+rev+'.glb'),rev,'勒马听声 · 动效',
        '路线 B · V0.2 人马与灯具已确认。V0.3 为 38 秒无声动作样板。开头草丛中掠过虎影，马灯摆两下，一片叶子落到书外。拖动时间轴或点选剧情时刻可停帧批注。')
    assert book['assets']['farewell-mini']['prototypeHistory']['0.2']['approved']
    add(folder,book,'farewell-mini',folder/'build'/('farewell-v'+rev+'.glb'),rev,'临别嘱托 · 动效',
        '路线 B · 52 秒静音样板。随从收笔，袁傪静听。提到妻儿时，人物和风一起停住。告别后近景折回纸面，袁傪与随从沿山路远去，留下落叶与薄雾。')
    book.setdefault('reviewPage','farewell')
    for key,name in [(cfg['id'],'reunion-v0.3-front.png'),('farewell-mini','farewell-v0.3-front.png')]:
        preview=folder/'previews'/name
        if preview.exists():
            content=preview.read_bytes()
            dest=folder/'media'/(hashlib.sha256(content).hexdigest()+'.png')
            if not dest.exists():dest.write_bytes(content)
            book['assets'][key]['prototypePreview']=str(dest.relative_to(folder))
    if path.read_bytes()!=before:raise RuntimeError('书稿已修改，请重试')
    if book!=json.loads(before):server.write(folder,book)
if __name__=='__main__':register()
