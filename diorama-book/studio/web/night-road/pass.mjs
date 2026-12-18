// The path is specified by horizontal position, projected station and elevation.
// Increasing station is toward the reader. Compensate for the elevated profile in the hero camera.
export const pass=[
 [657,184,155],[621,209,149],[716,237,141],[769,268,131],
 [594,287,118],[635,312,108],[514,342,98],[647,382,89],
 [448,420,69],[311,444,57],[253,484,49],[379,548,37],
 [255,606,23],[298,665,11],[458,709,4],[689,737,3],[853,784,3]
]
export function passGeometry({V,pt,quad,tri,mix,color,rand,jitter},line,C){
 const route=line(pass.map(([x,v,h])=>pt(x,v+C*h,h)))
 route.arcLengthDivisions=2600
 // Keep the interpolated grade monotone even at the nearly level last bend.
 const samples=[]
 for(let i=0;i<=2160;i++){
  const p=route.getPointAt(i/2160)
  if(i)p.y=Math.max(3,Math.min(p.y,samples[i-1].y))
  samples.push(p)
 }
 function at(u){
  const pos=Math.min(1,Math.max(0,u))*2160,i=Math.min(2159,Math.floor(pos))
  return samples[i].clone().lerp(samples[i+1],pos-i)
 }
 const width=u=>8+36*u
 function edge(u,d){
  const t=route.getTangentAt(u)
  return at(u).addScaledVector(new V(-t.z,0,t.x).normalize(),d)
 }
 // A continuous shoulder joins adjacent bends instead of a vertical skirt along the road.
 const anchors=samples.filter((_,i)=>i%6===0)
 function hillside(x,z,info){
  let height=0,limit=Infinity,bank=Infinity
  for(let i=0;i<anchors.length;i++){
   const p=anchors[i],dx=x-p.x,dz=z-p.z
   if(Math.abs(dx)>370||Math.abs(dz)>370)continue
   const d=Math.sqrt(dx*dx+dz*dz)-width(i/360)
   bank=Math.min(bank,d)
   const slope=.86+.21*Math.sin(p.x*.019)+.09*Math.sin(p.z*.037)+(dz>0?.24:0)
   height=Math.max(height,p.y-3.1-Math.max(0,d)*slope)
   if(d<38)limit=Math.min(limit,p.y-1.9+Math.max(0,d)*.64)
  }
  if(info)info.bank=bank
  return Math.max(0,Math.min(limit,height))
 }
 for(const side of [-1,1]){
  let prev
  for(let i=0;i<=432;i++){
   const u=i/432,w=width(u),p=edge(u,side*w),q=edge(u,side*(w+3+rand()*3))
   q.y-=1.3+rand()
   const toe=q.clone();toe.y-=9
   if(prev){
    const k=mix(0x52637c,0x8493a6,rand())
    quad(prev.p,p,q,prev.q,0xc2b7af,0xe6d2bd,k,k)
    quad(prev.q,q,toe,prev.toe,k,k,0x485c74,0x455970)
   }
   prev={p,q,toe}
  }
 }
 const sections=540
 for(let i=0;i<sections;i++){
  const a=i/sections,b=(i+1)/sections
  const pigment=mix(0xadb3c4,0xe3c4ac,Math.min(1,a*1.05))
  for(let j=-3;j<3;j++){
   const left=u=>edge(u,width(u)*j/3),right=u=>edge(u,width(u)*(j+1)/3)
   const k=pigment.clone().multiplyScalar(.96+jitter()*.1)
   quad(left(a),left(b),right(b),right(a),k,pigment,k,pigment)
  }
 }
 return {at,width,edge,hillside,length:route.getLength()}
}

export const bookView={distance:5400,pitch:.44,y:8}
// Measure the road along its projected centre line in the book's default view.
// Use the same distance clock for both travellers, including the final bend.
export function travelClock(at,ends,duration=22){
 const count=4320,dist=new Float64Array(count+1)
 const {pitch,distance,y}=bookView,up=Math.sqrt(1-pitch*pitch)
 function project(p){
  const scale=distance/(distance-up*p.z-pitch*(p.y-y))
  return [scale*p.x,scale*(pitch*p.z-up*(p.y-y))]
 }
 let [px,py]=project(at(0))
 for(let i=1;i<=count;i++){
  const [x,y]=project(at(i/count))
  dist[i]=dist[i-1]+Math.hypot(x-px,y-py)
  px=x;py=y
 }
 const station=u=>{
  const i=Math.min(count-1,Math.floor(u*count))
  return dist[i]+(dist[i+1]-dist[i])*(u*count-i)
 }
 const stops=ends.map(station),travel=stops[0]-station(.115)
 function position(i,time){
  const d=stops[i]-travel*(1-Math.min(1,Math.max(0,time/duration)))
  let lo=0,hi=count
  while(hi-lo>1){
   const mid=(lo+hi)>>1
   if(dist[mid]<d)lo=mid
   else hi=mid
  }
  return (lo+(d-dist[lo])/(dist[hi]-dist[lo]))/count
 }
 return {position,station,speed:travel/duration}
}
