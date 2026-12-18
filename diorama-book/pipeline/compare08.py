"""Render the same moments and cameras in both editions for the fourth page."""
from pathlib import Path
import base64,tempfile
import bpy
from mathutils import Vector
project=Path(__file__).resolve().parents[1]
root=project/'stories/sangetsuki-long/build'
cache=Path(tempfile.gettempdir())/'rujuan-4-compare'
cache.mkdir(exist_ok=True)
shots=[('提箱离家',3,(-1,-33,18),(-15,-4,8),'看书箱、发带和书架的位置。'),
       ('同榜中第',14.9,(-4,-27,16),(-9,5,10),'看榜前挥手的袁傪，以及两个人与屋檐的距离。'),
       ('过桥赴任',24.8,(2,-28,18),(10,5,10),'看官帽和屋檐，留意青绿衣袍的下摆。'),
       ('归家递帽',41.4,(11,-39,15),(15,-9,6.7),'看家门、孩子的手和李徵蹲下时的落脚处。')]
for version in ['0.7','0.8']:
    bpy.ops.wm.open_mainfile(filepath=str(root/f'golden-years-v{version}.blend'))
    s=bpy.context.scene;s.cycles.samples=5
    s.render.resolution_x=1020;s.render.resolution_y=680
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
    for i,(_,t,cam,target,_) in enumerate(shots):
        s.frame_set(round(24*t));s.camera.location=Vector(cam)*.01
        s.camera.rotation_euler=(Vector(target)*.01-s.camera.location).to_track_quat('-Z','Y').to_euler()
        s.camera.data.lens=52
        s.render.filepath=str(cache/f'{i}-{version}.jpg')
        bpy.ops.render.render(write_still=True)
page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>山月记 · 榜上有名</title>
<style>
*{box-sizing:border-box}body{background:#faf6ed;color:#372c22;font:16px/1.65 system-ui,sans-serif;margin:auto;max-width:1740px;padding:30px 4vw 60px}
h1,h2{font-family:"Songti SC",serif;margin:0}small,p{color:#715d47}header,article{border-bottom:1px solid #ccbfae;padding-bottom:20px;margin-bottom:26px}
nav{display:flex;gap:18px;flex-wrap:wrap}a,b,span{color:#9b4321;text-underline-offset:5px}
section{display:grid;grid-template-columns:1fr 1fr;gap:14px}figure{margin:0}img{width:100%;display:block;border-radius:4px}figcaption{margin:6px 0}
figure img{cursor:zoom-in}dialog{padding:0;border:0;background:#241c15;max-width:98vw}dialog img{cursor:zoom-out;max-width:96vw;max-height:92vh;object-fit:contain}
@media(max-width:740px){section{grid-template-columns:1fr}nav{gap:8px}body{font-size:14px}}
</style><header><small>入卷　/　山月记　/　第四页</small><h1>榜上有名　<span>四景对照</span></h1>
<p>两版使用相同的机位和时间。点图放大，再点一次关闭。</p><nav>"""
page+=''.join(f'<a href="#s{i}">{name}</a>' for i,(name,*_) in enumerate(shots))+'</nav></header>'
for i,(name,t,_,_,note) in enumerate(shots):
    page+=f'<article id="s{i}"><h2><span>0{i+1}</span>　{name}</h2><p>{t} 秒　{note}</p><section>'
    for ver in ['0.7','0.8']:
        src=base64.b64encode((cache/f'{i}-{ver}.jpg').read_bytes()).decode()
        page+=f'<figure><figcaption>V{ver}</figcaption><img alt="{name} V{ver}" src="data:image/jpeg;base64,{src}"></figure>'
    page+='</section></article>'
page+='''<dialog><img alt="大图"></dialog><script>const d=document.querySelector('dialog');for(const img of document.querySelectorAll('figure img')){img.tabIndex=0;img.onclick=()=>{d.firstChild.src=img.src;d.showModal()};img.onkeydown=e=>{if(e.key==='Enter')img.click()}}d.onclick=()=>d.close()</script></html>'''
(project/'山月记-V0.8第四页对照.html').write_text(page)
