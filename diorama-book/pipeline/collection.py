"""Extract reusable, real scale poses from the reviewed scene geometry."""
from pathlib import Path
import json,sys,hashlib,math
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from long_versions import revision
from continuity import VALLEY
folder=Path(__file__).resolve().parents[1]/'stories/sangetsuki-long'
book=json.loads((folder/'book.json').read_text())
pages=book['pages']
def pid(n):return pages[n-1]['id']
valley=dict(zip(VALLEY,[17,1.26,11,52,6,39,1]))
talk={3:11,9:54,10:6,11:18}
horse={1:17,2:1.26,**talk}
catalog={}
def add(key,title,category,detail,source,parts,used,group='',yaw=0,elevation=.36,reference='cast01'):
    catalog[key]=dict(title=title,category=category,detail=detail,source=source,parts=parts,
                      used=used,group=group,yaw=yaw,elevation=elevation,reference='ref-'+reference)

people='人物'
add('yuan','袁傪 · 松下',people,'平眉方颌、短髭与颏须。黑幞头双带沿肩背垂落。',3,[23,24,25,26],talk,yaw=-.79)
add('yuan-riding','袁傪 · 赶路',people,'靛色披风与双带随步态摆动。连同白马和提灯检查持缰姿势。',2,[20,21,22,23,24,25,26,27,28,45],{1:17,2:1.08,11:46},yaw=-.81)
add('yuan-bow','袁傪 · 长揖',people,'从原座起身，拢袖向草间行礼。',11,[49,50,51],{11:39.7},yaw=-.55)
add('yuan-youth','袁傪 · 同榜',people,'蓝衣，尚未蓄须。留意同一张脸上的眉形与下颌。',4,[53,54],{4:14.9},'friend',.55)
add('li-young','李徵 · 青年',people,'青绿衫、深青襟与赭色发带。离家时提旧书箱。',4,[53,54,60],{4:3},'li',-2.52)
add('li-poet','李徵 · 诗人',people,'灰蓝衣，窄脸挑眉，唇上添薄须。',5,[53,54],{5:5},'poet',2.34)
add('li-kneel','李徵 · 领命',people,'褪色袍袖和抬起的双手呼应孩子接帽的姿势。',6,[53,54],{6:29},'poet',2.45)
add('li-river','李徵 · 夜奔',people,'松发、赤足、浅色寝衣。两次跃溪再伏地，全程同一比例。',7,list(range(73,79)),{7:12.125},yaw=-.48)
add('attendant','小吏 · 引路',people,'圆脸小髻、窄袖和斜挎笔囊。',3,[29,30,31],{1:17,2:1.26,3:11,9:10,11:47},yaw=-.73)
add('copyist','小吏 · 录诗',people,'伏案执笔与搁笔共用同一纸人。',9,[29,30,31,36],{9:52,10:1,11:15},'Copyist',-.7)
add('family','妻儿 · 接帽',people,'门前暖灯下的母亲与孩子。',4,[53,54],{4:41.4},'wife|child')
add('officer','旧日同年',people,'朱袍官员持卷下阶。',6,[53,54,62,63,64],{6:21},'official|Writ|root',-.54)
add('horse','白马 · 鞍辔','动物','鬃毛和尾束分层折出，鞍毯、缰绳及马镫保留实物比例。',3,[20,21,22],horse,yaw=-.47)
add('lamp','马灯','道具','提梁和灯笼纸分层，出场时暖灯随马背摇晃。',2,[27,28],horse,yaw=-.58)
add('desk','矮案与尾联','道具','字头朝远侧，前后页保持落笔方向和字距。',10,[32,33,36,47,48],{9:54,10:6,11:21},yaw=-1.57,elevation=1.08)
add('case','旧书箱','道具','青年提在手中，领命时搁在身侧。',6,[60],{4:3,6:29},yaw=.55)
add('scroll','委任状','道具','两根卷轴、纸面墨线与印记。',6,[62,63],{6:26.5},yaw=.38,elevation=1.13)
add('hat','官帽','道具','初任时戴上，回家时递给孩子。',4,[59],{4:25},yaw=.75)
add('letter','书外诗稿','道具','从书房伸到书页边缘，末端垂向桌面。',5,[64],{5:21},yaw=.6,elevation=.77,reference='placestudy')
for i,(title,t,detail) in enumerate([('离家',3,'旧书和书架'),('放榜',15,'榜单和朱绶'),('初任',25,'官案和斗拱'),('归家',41,'家门和暖灯')]):
    add('court-'+str(i),title+' · 纸楼','建筑',detail+'。四景沿同一条纸路展开。',4,[58,80+i,96+i],{4:t},title,.34,reference='placecourt')
add('hall','高堂石阶','建筑','屏风、门廊与八级台阶。',6,[61,84],{6:21},yaw=.21,reference='placehall')
add('study','书斋与文房','建筑','桌案、纸笔、书架和旧卷。',5,[63,85,86],{5:24},yaw=.3,reference='placestudy')
add('inn','汝水客舍','建筑','床榻和月窗，鞋留在床前。',7,[71,87],{7:3},yaw=-.22,reference='placeriver')
for key,name,ids,n,used,detail in [
    ('pine','老松',[13,14],3,valley,'枝干和针簇共用同一方向的风。'),
    ('reeds','芒草',[17,18],3,valley,'银色花穗与靛蓝折叶，草隙为红眼留出遮挡。'),
    ('reed','书外芦苇',[44],12,{11:55,12:2},'前页垂到书沿，末页落到桌面。'),
    ('leaf','落叶',[35],2,{1:20,2:1},'沿左侧书沿飘出，跨页继续落定。'),
    ('valley','商於山路',[3,4,5,6,7,8,9,10,11,15,16,19],3,valley,'单一山路，远山与近景保持相同轮廓。'),
    ('falls','三级叠瀑',[67,68,69,70,89],8,{8:15},'上游叠瀑逐级落入前景静潭。'),
    ('trees','溪岸密林',[65,66,88,92,72],8,{8:15},'树根、层叠山石与近岸草木。'),
    ('binding','装帧与书页',[1,2],3,{i:1 for i in range(1,13)},'布面封皮、书脊与不齐的纸边。')]:
    add(key,name,'植被' if key in ('pine','reeds','reed','leaf','trees') else '山水与装帧',detail,n,ids,used,
        elevation=.95 if key in ('leaf','reed','binding') else .38,reference='placeforest' if n==8 else 'placeroad')

for key in ('pine','valley','reeds'):
    catalog[key]['used']={i:t for i,t in valley.items() if i!=2}
add('alarm-range','商於 · 层山','山水与装帧','四层远山与松林在路旁留出空地。',2,[3,4,5,6,7,8,9,10,11,15,16,19,90,91],{2:1.08},reference='placeroad')
add('alarm-pine','商於 · 斜松','植被','高枝让出人马受惊时的轮廓。',2,[13,14],{2:1.08},reference='placeroad')
add('alarm-reeds','商於 · 芒草','植被','银穗后藏着一双红眼。',2,[17,18,43],{2:1.26},reference='placeroad')
add('spring','长安 · 杏花','植被','两侧高枝和桥前低树沿石岸分布。',4,[94],{4:20},reference='placecourt')
add('lane','长安 · 石桥与街巷','建筑','桥下水道连着石岸，巷道连接四个院落。',4,[56,57,93,95],{4:20},reference='placecourt')
add('river-falls','汝水 · 溪石与飞瀑','山水与装帧','过溪处留出落脚的踏石。',7,[67,68,69,70,89],{7:13},reference='placeriver')
add('river-trees','汝水 · 林岸','植被','客舍外的山林。',7,[65,66,88],{7:20},reference='placeriver')

def record(p):
    data=p.read_bytes()
    dest=folder/'media'/(hashlib.sha256(data).hexdigest()+p.suffix)
    if not dest.exists():dest.write_bytes(data)
    return str(dest.relative_to(folder))

def extract(s,key,item,originals):
    t=item['used'][item['source']]
    s.frame_set(round(t*24))
    graph=bpy.context.evaluated_depsgraph_get()
    parts=[];bounds=[]
    rot=Matrix.Rotation(item['yaw'],4,'Z')
    for ob in originals:
        if not ob.name[:2].isdigit() or int(ob.name[:2]) not in item['parts']:continue
        if item['group'] and (ob.parent.name if ob.parent else 'root') not in item['group'].split('|'):continue
        eo=ob.evaluated_get(graph)
        if abs(eo.matrix_world.determinant())<1e-12:continue
        mesh=bpy.data.meshes.new_from_object(eo,preserve_all_data_layers=True,depsgraph=graph)
        mesh.transform(rot@eo.matrix_world)
        copy=bpy.data.objects.new(ob.name+' · 资产',mesh)
        bpy.context.collection.objects.link(copy)
        parts.append(copy)
        bounds.extend(v.co.copy() for v in mesh.vertices)
    assert parts and set(int(o.name[:2]) for o in parts)==set(item['parts']),key
    lo,hi=(Vector(tuple(fn(c) for c in zip(*bounds))) for fn in (min,max))
    center=(lo+hi)*.5
    shift=Vector((center.x,center.y,lo.z))
    for ob in parts:
        ob.data.transform(Matrix.Translation(-shift));ob.data.update()
    bpy.ops.object.select_all(action='DESELECT')
    for ob in parts:ob.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    path=folder/'build'/'collection'/('v'+revision(item['source']))
    path.mkdir(parents=True,exist_ok=True)
    glb=path/(key+'.glb');png=path/(key+'.png')
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,export_vertex_color='ACTIVE',
                             export_lights=False,export_yup=True,export_animations=False,export_morph=False)
    cam=s.camera
    theta=item['elevation']
    cam.data.type='ORTHO'
    cam.location=center-shift+Vector((0,-math.cos(theta),math.sin(theta)))
    cam.rotation_euler=((center-shift)-cam.location).to_track_quat('-Z','Y').to_euler()
    heights=[v.y*math.sin(theta)+v.z*math.cos(theta) for v in bounds]
    cam.data.ortho_scale=1.22*max(hi.x-lo.x,(max(heights)-min(heights))*4/3)
    # Balance asymmetric silhouettes vertically in the thumbnail.
    cam.location+=Vector((0,math.sin(theta),math.cos(theta)))*((max(heights)+min(heights))*.5-center.y*math.sin(theta)-center.z*math.cos(theta))
    s.render.filepath=str(png)
    bpy.ops.render.render(write_still=True)
    item.update(model=record(glb),preview=record(png),triangles=sum(sum(len(p.vertices)-2 for p in ob.data.polygons) for ob in parts))
    for ob in parts:
        mesh=ob.data
        bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.meshes.remove(mesh)
    print('EXTRACTED',key,flush=True)

# Reuse unaffected exports when publishing a subset of the book.
partial='--changed' in sys.argv
if partial:
    for key,item in catalog.items():
        n=item['source']
        old=book.get('collection',{}).get(key,{})
        if old.get('version')!=revision(n) or old.get('source')!=pid(n):continue
        if old['origins'][pid(n)]!=book['assets'][pid(n)+'-mini']['prototype']:continue
        if old['uses'].get(pid(n))!=item['used'][n]:continue
        item.update({k:old[k] for k in ('model','preview','triangles')})
for n in sorted(set(x['source'] for x in catalog.values() if 'model' not in x)):
    stem=pid(n)+'-v'+revision(n)
    # Never label a rebuilt, unpublished scene as the current workbench revision.
    model=(folder/'build'/(stem+'.glb')).read_bytes()
    assert 'media/'+hashlib.sha256(model).hexdigest()+'.glb'==book['assets'][pid(n)+'-mini']['prototype']
    bpy.ops.wm.open_mainfile(filepath=str(folder/'build'/(stem+'.blend')))
    s=bpy.context.scene
    originals=[ob for ob in s.objects if ob.type=='MESH' and ob.name[:2].isdigit()]
    for ob in originals:ob.hide_render=True
    for ob in s.objects:
        if ob.type=='LIGHT' and ob.data.type=='POINT':ob.hide_render=True
    ground=next(o for o in s.objects if o.type=='MESH' and o not in originals)
    ground.data.materials.clear()
    bg=bpy.data.materials.new('Rice');bg.diffuse_color=(.44,.385,.305,1)
    ground.data.materials.append(bg)
    s.render.resolution_x=480;s.render.resolution_y=360;s.cycles.samples=4
    for key,item in catalog.items():
        if item['source']==n and 'model' not in item:extract(s,key,item,originals)
out={}
for k,r in catalog.items():
    n=r['source']
    out[k]={field:r[field] for field in ['title','category','detail','model','preview','triangles','reference']}
    out[k].update(version=revision(n),source=pid(n),uses={pid(i):t for i,t in r['used'].items()},
                  origins={pid(i):book['assets'][pid(i)+'-mini']['prototype'] for i in r['used']})
(folder/'build'/'collection'/'manifest.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
