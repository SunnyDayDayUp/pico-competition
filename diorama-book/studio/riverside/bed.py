"""Compress the tails against the mattress and turn the loose ribbon onto the pillow."""
import numpy as np
from motion import ramp
def world(p,n):
    x,r=p[n]
    if n==31:
        a,b=p[32];x=a+b@x;r=b@r
    a,b=p[45]
    return a+1.36*b@x,1.36*b@r

def contacts(p,n,verts):
    pos,rot=world(p,n)
    v=np.einsum('ij,kj->ik',verts,rot)+pos
    x,y,z=v.T
    # The pillow rises from y=5.91 to 6.50. Five overlapping folded cloth strips
    # are on the right side of the bed. Weight the transition around the edge.
    pillow=6.17+.333*np.sqrt(np.maximum(0,1-((x+19)**2+((z-1.86)/1.626)**2)))
    top=np.where(x<-18,pillow,np.where(x<-15.03,5.945,6.245))
    inside=np.clip((4.95-z)/.53,0,1)*np.clip((-12.0-x)/.21,0,1)
    delta=np.maximum(0,top+.061-y)*inside
    return v,delta

def compression(frames,n,verts):
    corrections=[]
    for p in frames[:111]:
        pos,rot=world(p,n)
        v,dy=contacts(p,n,verts)
        delta=dy[:,None]*rot[1]/(1.36**2)
        if n==31:delta[:,2]+=dy*.25
        corrections.append(delta.flatten())
    # Low rank shape keys retain vertex correspondence; no rigid body scaling.
    a=np.array(corrections)
    u,s,v=np.linalg.svd(a,full_matrices=False)
    k=next(k for k in range(1,33) if np.max(abs(np.einsum('ij,jk->ik',u[:,:k]*s[:k],v[:k])-a))<.012)
    weights=np.zeros((len(frames),k))
    weights[:len(a)]=u[:,:k]
    return (v[:k]*s[:k,None]).reshape(k,-1,3),weights
