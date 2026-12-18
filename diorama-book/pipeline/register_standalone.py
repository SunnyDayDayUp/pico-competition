"""Import an independent GLB without inventing page links or changing reviews."""
from register import project,server
from pathlib import Path
import hashlib,json,struct,argparse

def register(key,title,category,detail,revision,model,cover,water=None):
    folder=project/'stories/sangetsuki-long'
    path=folder/'book.json'
    original=path.read_bytes()
    book=json.loads(original)
    library=book['collection']
    if not server.IDENT.fullmatch(key) or key in library:
        raise ValueError('需要未占用的资产标识')
    raw=Path(model).read_bytes()
    png=Path(cover).read_bytes()
    if struct.unpack('<4sII',raw[:12])!=(b'glTF',2,len(raw)) or not png.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('需要 GLB 和 PNG')
    doc=json.loads(raw[20:20+int.from_bytes(raw[12:16],'little')])
    if doc.get('animations') or any('uri' in x for x in doc.get('images',[])+doc['buffers']):
        raise ValueError('需要自包含静态模型')
    count=0
    for n in doc['nodes']:
        if 'mesh' not in n: continue
        attrs=n.get('extensions',{}).get('EXT_mesh_gpu_instancing',{}).get('attributes',{})
        copies=doc['accessors'][next(iter(attrs.values()))]['count'] if attrs else 1
        for p in doc['meshes'][n['mesh']]['primitives']:
            if p.get('mode',4)!=4:raise ValueError('需要三角面')
            count+=copies*(doc['accessors'][p.get('indices',p['attributes']['POSITION'])]['count']//3)
    if not count:raise ValueError('空模型')
    def save(data,ext):
        file=folder/'media'/(hashlib.sha256(data).hexdigest()+ext)
        if not file.exists():file.write_bytes(data)
        if file.read_bytes()!=data:raise ValueError('资产校验失败')
        return str(file.relative_to(folder))
    library[key]=dict(title=title,category=category,detail=detail,version=revision,standalone=True,
        model=save(raw,'.glb'),preview=save(png,'.png'),triangles=count,uses={},origins={},approved=False,history={})
    if water is not None:
        maps={}
        for name in ('mossy_rock','rock_surface','forest_ground_04','river_small_rocks'):
            for channel in ('Diffuse','nor_gl'):
                k=name+'_'+channel
                data=(Path(model).parent/'web/maps'/(k+'.jpg')).read_bytes()
                if not data.startswith(b'\xff\xd8'):raise ValueError('非 JPEG 纹理')
                maps[k]=save(data,'.jpg')
        library[key]['water']=dict(index=water,maps=maps)
    if path.read_bytes()!=original:raise RuntimeError('书稿已更新，请重试')
    server.write(folder,book)
    print(key,count)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for field in 'key title category detail revision model cover'.split():cli.add_argument(field)
    cli.add_argument("--water",type=int,choices=range(3))
    register(**vars(cli.parse_args()))
