"""Side-by-side gallery of the approved art and unmodified Blender previews."""
import base64, hashlib, html, json, mimetypes
from pathlib import Path
project=Path(__file__).resolve().parents[1]
root=project/'stories/sangetsuki-long'
book=json.loads((root/'book.json').read_text())
notes={
    2:('看马头和前蹄是否从山色里分出来，再看小吏与马蹄之间的空隙。','人马在本页随纸景放大，到松下恢复原比例。两版预览取自不同的扬蹄时刻。'),
    4:('从左前方的书箱出发，顺着榜墙、石桥和官署，看到右下方灯笼下的一家人。','这里选在四座院落全部展开后。递帽的手势可看短片第 21 至 26 秒。'),
    8:('沿着三级瀑布看向潭面，再找右岸盘根下的一双眼睛。','水中倒影由墨色与动态亮纹表现，树木倒影不会随视角实时改变。')}
def uri(name):
    data=(root/name).read_bytes()
    assert hashlib.sha256(data).hexdigest()==Path(name).stem
    return 'data:'+mimetypes.guess_type(name)[0]+';base64,'+base64.b64encode(data).decode()
cards=[]
for n,(focus,note) in notes.items():
    p=book['pages'][n-1]
    a=book['assets'][p['id']+'-mini']
    assert a['approved']
    imgs=[('已确认的美术图',a['image'])]
    for ver in ('0.6','0.7'):
        stem=p['id']+'-v'+ver
        t=json.loads((root/'build'/(stem+'.json')).read_text())['preview']
        preview=a['prototypeHistory'][ver]['preview']
        assert (root/preview).read_bytes()==(root/'previews'/(stem+'.png')).read_bytes()
        imgs.append((f'V{ver}　·　{t} 秒',preview))
    frames=''.join(f'<figure><figcaption>{label}</figcaption><button aria-label="放大{label}"><img src="{uri(src)}" alt="{label}"></button></figure>' for label,src in imgs)
    cards.append(f'<article id="p{n}"><div class="info"><h2><span>0{n}</span> {html.escape(p["title"])}</h2><small>全页时长 {p["seconds"]} 秒</small></div><p>{focus}</p><div class="frames">{frames}</div><p class="note">{note}</p></article>')
page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>山月记 · 三页对照</title>
<style>
*{box-sizing:border-box}body{background:#f6f3eb;color:#1e3542;font:16px/1.68 system-ui,"PingFang SC",sans-serif;margin:auto;max-width:2060px;padding:0 3.2vw 60px}
header,.info,nav{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{padding:30px 0 14px}h1,h2{font:600 32px/1.4 "Songti SC",serif;letter-spacing:2px;margin:0}h2{font-size:25px}small,.note{color:#606e6c;font-size:14px}
span{color:#953e2a}nav{position:sticky;top:0;z-index:1;background:#f6f3ebf7;border-block:1px solid #b4beb9;padding:11px 0}a{color:inherit;text-underline-offset:6px;text-decoration-color:#bdbdb6;margin-right:18px}
button{font:inherit;cursor:pointer;color:inherit;background:transparent;border:0;padding:0}
nav button{font-size:14px;padding:5px 14px;border-radius:4px}
[aria-pressed=true]{color:white;background:#2b4653}
article{padding:28px 0 20px;scroll-margin-top:100px;border-bottom:1px solid #bcc5bf}
p{margin:9px 0 16px}.frames{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
figure{margin:0}figcaption{font-size:14px;padding:4px 0 7px}figure:last-child figcaption{color:#903521;font-weight:600}
figure button{width:100%;display:block;cursor:zoom-in}
img{width:100%;display:block;aspect-ratio:3/2;object-fit:contain;background:#201c1a;border-radius:4px}
body[data-mode=art] figure:nth-child(2),body[data-mode=old] figure:first-child{display:none}
body:not([data-mode=all]) .frames{grid-template-columns:repeat(2,1fr)}
dialog{padding:0;border:none;background:#151617;color:white;max-width:97vw;border-radius:6px}
dialog::backdrop{background:#101821db}dialog img{height:81vh;width:92vw;cursor:zoom-out}dialog div{display:flex;justify-content:space-between;padding:10px 20px}
@media(max-width:800px){.frames,body:not([data-mode=all]) .frames{grid-template-columns:1fr}article{scroll-margin-top:120px}nav button{padding:4px 9px}body{font-size:15px}h1{font-size:26px}}
</style><body data-mode="all"><header><h1>山月记　<span>三页对照</span></h1><small>入卷　/　十二页版　·　V0.7</small></header>
<nav><div><a href="#p2">02 惊马</a><a href="#p4">04 春日</a><a href="#p8">08 静潭</a></div><div><button data-set="all" aria-pressed="true">三图并排</button><button data-set="art" aria-pressed="false">美术与新版</button><button data-set="old" aria-pressed="false">新旧版本</button></div></nav>
<p class="note">两版均取自各自的 Blender 整书预览。点击任意图片可放大，再点一次或按 Esc 关闭。</p>
""" + ''.join(cards) + """
<dialog><div><b></b><button>关闭 ×</button></div><img alt="放大查看"></dialog>
<script>
const dialog=document.querySelector('dialog'),controls=document.querySelectorAll('[data-set]');
for(const b of controls)b.onclick=()=>{document.body.dataset.mode=b.dataset.set;for(const other of controls)other.setAttribute('aria-pressed',String(b===other))};
for(const b of document.querySelectorAll('figure button'))b.onclick=()=>{dialog.querySelector('img').src=b.firstChild.src;dialog.querySelector('b').textContent=b.closest('article').querySelector('h2').textContent+'　'+b.firstChild.alt;dialog.showModal()};
dialog.onclick=()=>dialog.close();
</script></body></html>"""
(project/'山月记-V0.7三页对照.html').write_text(page)
