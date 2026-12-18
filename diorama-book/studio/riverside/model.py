"""Read the pinned 0.8 sample without touching the book or shared character."""
from pathlib import Path
import struct,json,numpy as np
home=Path(__file__).resolve().parent
media=home.parents[1]/'stories/sangetsuki-long/media'
source=media/'83b1cb3b12f3e4d29ea5beacf4f6a350aee68b5b057448c72030d7fe045eb498.glb'
def read(src):
    with src.open('rb') as f:
        f.seek(12)
        n,k=struct.unpack('<II',f.read(8))
        doc=json.loads(f.read(n))
        f.read(8)
        return doc,bytearray(f.read())
doc,data=read(source)
def prim(i):return doc['meshes'][doc['nodes'][i]['mesh']]['primitives'][0]
def arr(i):
    a=doc['accessors'][i]
    view=doc['bufferViews'][a['bufferView']]
    width={'SCALAR':1,'VEC3':3,'VEC4':4,'VEC2':2}[a['type']]
    return np.frombuffer(data, dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],count=a['count']*width,offset=view.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,width).copy()
def xyz(i):return arr(prim(i)['attributes']['POSITION'])*100
