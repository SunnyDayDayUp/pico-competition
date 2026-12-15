import sys, math, json
from PIL import Image, ImageDraw
F = 480/math.tan(math.radians(35)); W,H=960,540
def parse(line):
    d=dict(kv.split('=',1) for kv in line.strip().split(';'))
    def hand(s):
        if s=='-': return None
        v=[float(x) for x in s.split(',')]; return [v[i*3:i*3+3] for i in range(6)]
    return int(d['t']), hand(d['L']), hand(d['R'])
def uv(p): return (p[0]/-p[2], p[1]/-p[2], -p[2])
def px(u,v): return (W/2+F*u, H/2-F*v)
def straight(a,b,c):
    L=lambda p,q: math.dist(p,q); return L(a,c)/(L(a,b)+L(b,c))
def ang(a,b):
    import numpy
def analyze(h):
    th=[uv(p) for p in h]
    out={}
    t3=[h[2][k]-h[0][k] for k in range(3)]; i3=[h[5][k]-h[3][k] for k in range(3)]
    dot=sum(a*b for a,b in zip(t3,i3)); n=math.hypot(*t3)*math.hypot(*i3)
    out['angle3d']=round(math.degrees(math.acos(max(-1,min(1,dot/n)))))
    out['thumbStraight']=round(straight(h[0],h[1],h[2]),3); out['indexStraight']=round(straight(h[3],h[4],h[5]),3)
    out['depth']=round((th[0][2]+th[3][2])/2,3)
    return out
lines=open(sys.argv[1]).read().split('\n')
samples=[parse(l) for l in lines if l.strip()]
times=[int(x) for x in sys.argv[2].split(',')]
for t in times:
    s=min(samples,key=lambda s:abs(s[0]-t))
    print(t, 'L', analyze(s[1]) if s[1] else None, 'R', analyze(s[2]) if s[2] else None)

def finger(h, base, edge, tip):
    b=uv(h[base]); t=uv(h[tip]); pts=[uv(h[i])[:2] for i in edge]
    du,dv=t[0]-b[0],t[1]-b[1]; return dict(pts=pts,du=du,dv=dv,len=math.hypot(du,dv))
def handview(h):
    return dict(thumb=finger(h,0,[1,2],2), index=finger(h,3,[4,5],5))
def edges(hv,ex,ey):
    al=lambda f,e:(f['du']*e[0]+f['dv']*e[1])/f['len']
    mean=lambda f,e: sum(p[0]*e[0]+p[1]*e[1] for p in f['pts'])/len(f['pts'])
    th=abs(al(hv['thumb'],ex))>abs(al(hv['thumb'],ey)); ih=abs(al(hv['index'],ex))>abs(al(hv['index'],ey))
    if th==ih: return None, f"both fingers {'horizontal' if th else 'vertical'} (thumb {math.degrees(math.atan2(hv['thumb']['dv'],hv['thumb']['du'])):.0f}°, index {math.degrees(math.atan2(hv['index']['dv'],hv['index']['du'])):.0f}°)"
    h_=hv['thumb'] if th else hv['index']; v_=hv['index'] if th else hv['thumb']
    return dict(y=mean(h_,ey),vDir=al(v_,ey),x=mean(v_,ex),hDir=al(h_,ex)), None
def detect(L,R):
    a,b=handview(L),handview(R)
    c4=s4=0
    for f in [a['thumb'],a['index'],b['thumb'],b['index']]:
        g=math.atan2(f['dv'],f['du']); c4+=f['len']*math.cos(4*g); s4+=f['len']*math.sin(4*g)
    th=math.atan2(s4,c4)/4
    ex=(math.cos(th),math.sin(th)); ey=(-math.sin(th),math.cos(th))
    ea,ra=edges(a,ex,ey); eb,rb=edges(b,ex,ey)
    if not ea: return None, 'L hand '+ra, th
    if not eb: return None, 'R hand '+rb, th
    reasons=[]
    if (eb['y']-ea['y'])*ea['vDir']<=0: reasons.append('L vertical finger points away')
    if (ea['y']-eb['y'])*eb['vDir']<=0: reasons.append('R vertical finger points away')
    if (eb['x']-ea['x'])*ea['hDir']<=0: reasons.append('L horizontal finger points away')
    if (ea['x']-eb['x'])*eb['hDir']<=0: reasons.append('R horizontal finger points away')
    return (ea,eb,ex,ey), '; '.join(reasons) or 'ok', th

import glob
snaps=sorted(glob.glob('snapshots/lock-20261212-05[45]*.png'))
for t,snap in zip(times,snaps):
    s=min(samples,key=lambda s:abs(s[0]-t))
    res,reason,th=detect(s[1],s[2])
    print(snap[-14:-4], f"tilt={math.degrees(th):.1f}°", reason)
    im=Image.open(snap).convert('RGB'); d=ImageDraw.Draw(im)
    for h,col in ((s[1],(80,200,255)),(s[2],(130,230,130))):
        for i,p in enumerate(h):
            x,y=px(*uv(p)[:2]); d.ellipse((x-5,y-5,x+5,y+5),outline=col,width=2); d.text((x+6,y-6),'TtTIiI'[i] if False else ['t2','t3','t4','i5','i6','i8'][i],fill=col)
    if res:
        ea,eb,ex,ey=res
        xs=sorted([ea['x'],eb['x']]); ys=sorted([ea['y'],eb['y']])
        cs=[(xs[0],ys[0]),(xs[1],ys[0]),(xs[1],ys[1]),(xs[0],ys[1])]
        P=[px(ex[0]*x+ey[0]*y, ex[1]*x+ey[1]*y) for x,y in cs]
        d.line(P+[P[0]],fill=(255,0,255),width=3)
    d.text((10,10),f"NEW: {reason}  tilt={math.degrees(th):.1f}",fill=(255,0,255))
    im.save('/private/tmp/claude-501/s/186219856688/scratchpad/ana/'+snap.split('/')[-1])
print('--- sizes')
for t in times:
    s=min(samples,key=lambda s:abs(s[0]-t))
    res,reason,th=detect(s[1],s[2])
    ea,eb,ex,ey=res
    dl=(uv(s[1][0])[2]+uv(s[1][3])[2])/2; dr=(uv(s[2][0])[2]+uv(s[2][3])[2])/2; d=(dl+dr)/2
    w=abs(eb['x']-ea['x'])*d-0.016; h=abs(eb['y']-ea['y'])*d-0.016
    print(t, f"depth L={dl:.2f} R={dr:.2f} avg={d:.2f}  w={w*100:.1f}cm h={h*100:.1f}cm  (pixels {abs(eb['x']-ea['x'])*F:.0f}x{abs(eb['y']-ea['y'])*F:.0f})")
