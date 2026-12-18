"""Measure 120 Hz canine BVH from Han et al. Only summary statistics are used.
Run with a directory containing the raw dog_*.bvh files. No motion is copied.
"""
import sys
from pathlib import Path
import numpy as np

def read(path):
    head,raw=path.read_text().split("MOTION")
    keys=[]; parents=[]; stack=[]
    for row in head.splitlines():
        bits=row.split()
        if not bits:continue
        if bits[0] in ['ROOT','JOINT']:
            keys.append(bits[1])
            parents.append(stack[-1] if stack else -1)
        elif bits[0]=='{':stack.append(len(keys)-1)
        elif bits[0]=='}':stack.pop()
        elif bits[0]=='CHANNELS':assert bits[1:]==['6','Xposition','Yposition','Zposition','Zrotation','Xrotation','Yrotation']
    count,step,values=raw.strip().split('\n',2)
    n=int(count.split()[-1])
    raw=np.fromstring(values,sep=' ').reshape(n,len(keys),6)
    dt=float(step.split()[-1])
    xyz=raw[:,:,:3].copy()
    sn=np.sin(np.deg2rad(raw[:,:,3:]))
    cs=np.cos(np.deg2rad(raw[:,:,3:]))
    rot=np.zeros((n,len(keys),3,3))
    for j,p in enumerate(parents):
        r=np.broadcast_to(np.eye(3),(n,3,3))
        for k,axis in enumerate((2,0,1)):
            b,c=(axis+1)%3,(axis+2)%3
            part=np.zeros((n,3,3))
            part[:,axis,axis]=1
            part[:,b,b]=part[:,c,c]=cs[:,j,k]
            part[:,c,b]=sn[:,j,k];part[:,b,c]=-sn[:,j,k]
            r=r@part
        if p>=0:
            xyz[:,j]=xyz[:,p]+np.einsum("fij,fj->fi",rot[:,p],xyz[:,j])
            r=rot[:,p]@r
        rot[:,j]=r
    return xyz*.01,dt,keys


def clusters(mask):
    indices=np.flatnonzero(mask)
    return [run for run in np.split(indices,np.where(np.diff(indices)>1)[0]+1) if len(run)>=5]

def contacts(x,dt,ids):
    # An approximate contact interval, not force plate measurements.
    toes=x[:,ids]
    v=np.linalg.norm((x[24:,2]-x[:-24,2])[:,[0,2]],axis=1)/(24*dt)
    v=np.pad(v,(12,12),mode='edge')
    y=toes[:,:,1]
    speed=np.linalg.norm((toes[6:]-toes[:-6])[:,:,[0,2]],axis=-1)/(6*dt)
    speed=np.pad(speed,((3,3),(0,0)),mode="edge")
    close=(y<np.percentile(y,6,axis=0)+.05)&(speed<np.maximum(v[:,None]*.44,.52))
    return [clusters(np.convolve(k,np.ones(7),mode="same")>3) for k in close.T]

def analyse(file):
    x,dt,keys=read(file)
    ids=[keys.index(k) for k in ("b__LeftFinger","b_RightFinger","b_LeftToe","b_RightToe")]
    print(file.name,len(x),"frames",round(1/dt),"Hz")
    feet=contacts(x,dt,ids)
    if file.stem in ('dog_jump_002','dog_jump_high_001'):
        # Find separated airborne runs in the clearance phase.
        for run in clusters(x[:,ids,1].min(axis=1)>.175):
            if len(run)<12:continue
            first,last=run[0],run[-1]
            tops=[np.argmax(x[first-10:last+20,k,1])+first-10 for k in [6,2]]
            strikes=[next((int(t[0]) for t in foot if t[0]>last),None) for foot in feet]
            print("  flight window",first,last,"chest/hip peaks",*tops,"next contacts LF RF LH RH",strikes)
    elif file.stem in ("dog_fast_run_02_005","dog_quad_walkrun_001","dog_quad_run_002"):
        left=np.array([r[0] for r in feet[0]])
        right=np.array([r[0] for r in feet[1]])
        stride=[]
        for a,b in zip(left,left[1:]):
            speed=np.linalg.norm(x[b,2]-x[a,2])/((b-a)*dt)
            other=right[(right>a)&(right<b)]
            if not (speed>3.0 and 30<b-a<65 and len(other)==1):continue
            phase=(other[0]-a)/(b-a)
            segment=x[a:b,6]-x[a:b,2]
            pitch=np.rad2deg(np.arctan2(segment[:,1],np.linalg.norm(segment[:,[0,2]],axis=1)))
            stride.append([min(phase,1-phase),(b-a)*dt,np.ptp(pitch)])
        if stride:
            print("  running cycles",len(stride),"median forepaw phase separation / duration (s) / pitch range (deg)",np.median(stride,axis=0).round(3))
    else:
        heading=np.unwrap(np.arctan2(x[:,6,0]-x[:,2,0],x[:,6,2]-x[:,2,2]))
        nose=np.unwrap(np.arctan2(x[:,10,0]-x[:,6,0],x[:,10,2]-x[:,6,2]))
        diff=np.angle(np.exp(1j*(nose-heading)))
        print("  neck vs trunk yaw, absolute median and p90 (deg)", np.rad2deg(np.percentile(abs(diff),[50,90])).round(2))
    return len(x)
if __name__=='__main__':
    print("Total",sum(analyse(f) for f in sorted(Path(sys.argv[1]).glob('dog_*.bvh'))))
