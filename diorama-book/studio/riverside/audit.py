from motion import *

def world(p,n):
    x,r=p[n]
    if n==46:return x,r
    if n==31:
        a,b=p[32];x=a+b@x;r=b@r
    a,b=p[45]
    return a+S*b@x,S*b@r
def vertices(p,n):
    x,r=world(p,n)
    return np.einsum("ij,kj->ik",meshes[n],r)+x
meshes={i:xyz(i) for i in range(31,45)}
def check(frames):
    floor=lambda i: 3.914 if i<=354 else 4.2 if i<=405 else 4.8
    mins=[]
    for i,p in enumerate(frames):
        y=floor(i)
        vs=[vertices(p,n) for n in range(31,45)]
        mins.append([v[:,1].min()-y for v in vs])
    mins=np.array(mins)
    print('min',mins.min(axis=0).round(3),'at',mins.argmin(axis=0))
    for a,b in [(80,354),(375,405),(426,750)]:
        feet=mins[a:b+1,-2:].min(1)
        print('air',a,b,feet.max(),np.where(feet>.004)[0][:15]+a)
    crawl=mins[488:,-4:]
    print('crawl lift minmax',crawl[:,:2].min(1).max(),crawl[:,2:].min(1).max())
    for n in range(41,45):
        near=mins[:,n-31]<.001
        delta=np.linalg.norm(np.diff(np.array([world(f,n)[0] for f in frames]),axis=0),axis=1)
        slip=np.where(near[:-1]&near[1:],delta,0)
        print('slip',n,slip.max(),np.where(slip>.006)[0][:25])
    for n in range(31,45):
        rs=np.stack([f[n][1] for f in frames])
        angle=np.arccos(np.clip((np.einsum('ijk,ijk->i',rs[1:],rs[:-1])-1)/2,-1,1))
        if angle.max()>.52:print('spin',n,angle.argmax(),round(angle.max()*180/np.pi))
if __name__=='__main__':check([sample(i/30) for i in range(751)])
