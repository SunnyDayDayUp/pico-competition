"""Register review versions without changing final assets, art approvals or notes."""
import hashlib,json,sys
from long_versions import revision
from register import add, project, server

descriptions=[
'一条山路从山间绕到读者面前。小吏引路，袁傪骑白马随后，在路中停步。',
'路中受惊时，人马与小吏一同放大，小吏后撤避蹄。看草隙红眼消失，袁傪收缰向左，松下复位。',
'点「草间视角」从李徵藏身处看袁傪。小吏留在马旁。',
'从左下提箱离家，至左上与袁傪同榜中第。过桥到右上初任江南尉，再循坡回到右下家门，俯身递帽。',
'从拒绝文书到灯下写诗。书房墨迹逐行显现，右页诗稿越出书沿。',
'官员先在高堂展开委任状，持卷走下石阶。李徵在阶下双手接过，低头领命。',
'李徵空手赤足出门，借溪石两次跃至对岸，落地后伏身爬行。全程使用同一个等比例纸人。',
'两岸古木围住静潭。留意叠瀑下的碎光和右岸盘根下的暗红双眼，19 秒处短暂闭眼。',
'点「卷面近景」查看尾联。小吏从马旁走到案前，俯身坐定，尾联随笔锋逐字显现。',
'沿用前页同一张诗卷，收笔后袁傪听到“是虎啊”时手指收紧。',
'原地长揖后近景折下，人马沿驿道远去。银穗伸出右下书沿。',
'仅供审阅回到书页后的空山与桌面芦苇。翻页入境的写实全景及合书后计时另行制作。']
def register(pages=()):
    folder=project/'stories/sangetsuki-long'
    path=folder/'book.json'
    raw=path.read_bytes()
    b=json.loads(raw)
    assert len(b['pages'])==len(descriptions) and server.stage(b)>=4
    if any(i<1 or i>len(descriptions) for i in pages):raise ValueError('页码超出范围')
    for i,(p,text) in enumerate(zip(b['pages'],descriptions),1):
        if pages and i not in pages:continue
        version=revision(i)
        key=p['id']+'-mini'
        stem=p['id']+'-v'+version
        file=folder/'build'/(stem+'.glb')
        meta=json.loads((folder/'build'/(stem+'.json')).read_text())
        assert all(0<=sec<=p['seconds'] and title for sec,title in meta['cues'])
        a=b['assets'][key]
        old=a.get('prototypeHistory',{}).get(a.get('prototypeVersion'))
        if old and a.get('prototypePreview'):old.setdefault('preview',a['prototypePreview'])
        add(folder,b,key,file,version,p['title']+' · 精修样板',f'V{version} · 微缩精修　'+text)
        a=b['assets'][key]
        a['prototypeHistory'][version]['cues']=meta['cues']
        data=(folder/'previews'/(stem+'.png')).read_bytes()
        assert data.startswith(b'\x89PNG')
        img='media/'+hashlib.sha256(data).hexdigest()+'.png'
        if not (folder/img).exists():(folder/img).write_bytes(data)
        a['prototypePreview']=img
        a['prototypeHistory'][version]['preview']=img
    if (not pages or 4 in pages) and revision(4)=='0.8' and b.get('reviewPage') in (None,'rustle'):
        b['reviewPage']='golden-years'
    if raw!=path.read_bytes():raise RuntimeError('书稿已更改，请重新注册')
    if json.loads(raw)!=b:server.write(folder,b)
if __name__=='__main__':register(tuple(map(int,sys.argv[1:])))
