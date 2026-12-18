// Keep the poses of rendered frames, not pixels or a second simulation.
// The bridge reuses the same Float64Array for every skeleton update.
export const FPS=30;
export const WINDOW_SECONDS=10;
export class RecentFrames {
  constructor(){this.clear()}
  clear(){
    this.time=0;
    this.rows=[];
  }
  record(dt,state,view){
    if(this.rows.length)this.time+=dt;
    const s=state.slice();
    for(const i of [7,21,22])s[i]=state[i].slice();
    this.rows.push({time:this.time,state:s,view});
    const lower=this.time-WINDOW_SECONDS;
    // Retain one predecessor to sample the left edge between display ticks.
    while(this.rows.length>1 && this.rows[1].time<=lower)this.rows.shift();
  }
  clip(){
    if(!this.rows.length)return [];
    const duration=Math.min(WINDOW_SECONDS,this.time);
    const count=Math.max(1,Math.ceil(duration*FPS-1e-6));
    let j=0;
    return Array.from({length:count},(_,i)=>{
      const t=this.time-(count-1-i)/FPS;
      while(j+1<this.rows.length && this.rows[j+1].time<=t+1e-7)j++;
      return this.rows[j];
    });
  }
}
