import {Muxer,ArrayBufferTarget} from 'mp4-muxer';
import {FPS} from './history.js';

const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const check=signal=>{if(signal.aborted)throw new DOMException('Cancelled','AbortError')};

// WebCodecs uses explicit sample times, so even a slow GPU yields a 10 s
// file with the same indices as the scrubber. Nothing is recorded live.
async function mp4(canvas,count,draw,progress,signal){
  const {width,height}=canvas;
  const config={codec:'avc1.420028',width,height,framerate:FPS,bitrate:5_000_000,
    latencyMode:'realtime',avc:{format:'avc'}};
  if(!(await VideoEncoder.isConfigSupported(config)).supported)throw Error('H.264 unavailable');
  const target=new ArrayBufferTarget();
  const mux=new Muxer({target,video:{codec:'avc',width,height,frameRate:FPS},fastStart:'in-memory'});
  let failure,written=0;
  const encoder=new VideoEncoder({
    output(chunk,meta){
      try{mux.addVideoChunk(chunk,meta);written++}catch(err){failure=err}
    },
    error(err){failure=err}
  });
  const stamp=i=>Math.round(i*1e6/FPS);
  try{
    encoder.configure(config);
    for(let i=0;i<count;i++){
      check(signal);
      if(failure)throw failure;
      draw(i);
      const frame=new VideoFrame(canvas,{timestamp:stamp(i),duration:stamp(i+1)-stamp(i)});
      try{encoder.encode(frame,{keyFrame:i%(2*FPS)===0})}finally{frame.close()}
      if(encoder.encodeQueueSize>5){
        const start=performance.now();
        while(encoder.encodeQueueSize>2 && !failure){
          check(signal);
          if(performance.now()-start>5000)throw Error('Video encoder stalled');
          await wait(5);
        }
      }
      if(i%3===0){progress(i+1);await wait(0)}
    }
    await encoder.flush();
    if(failure || written!==count)throw failure||Error('Incomplete recording');
    mux.finalize();
    return new Blob([target.buffer],{type:'video/mp4'});
  }finally{
    if(encoder.state!=='closed')encoder.close();
  }
}

// Use the local canvas only. No screen-sharing, audio tracks or microphone.
async function recorder(canvas,count,draw,progress,signal){
  const mimeType=['video/mp4','video/webm;codecs=vp8','video/webm'].find(t=>MediaRecorder.isTypeSupported(t));
  if(!mimeType || !canvas.captureStream)throw Error('No video codec');
  draw(0);
  const stream=canvas.captureStream(FPS);
  let recorder;
  try{
    recorder=new MediaRecorder(stream,{mimeType,videoBitsPerSecond:5_000_000});
    const chunks=[];
    const stopped=new Promise(resolve=>recorder.onstop=resolve);
    let failure;
    recorder.onerror=e=>{failure=e.error||Error('Recording failed')};
    recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
    recorder.start();
    const start=performance.now();
    let i=0;
    while(i<count){
      check(signal);
      if(failure)throw failure;
      draw(i);
      progress(i+1);
      const elapsed=()=>performance.now()-start;
      await wait(Math.max(1,(i+1)*1000/FPS-elapsed()));
      i=Math.max(i+1,Math.floor(elapsed()*FPS/1000));
    }
    recorder.stop();
    await stopped;
    if(failure || !chunks.length)throw failure||Error('No video produced');
    return new Blob(chunks,{type:mimeType.split(';')[0]});
  }finally{
    if(recorder?.state==='recording')recorder.stop();
    stream.getTracks().forEach(t=>t.stop());
  }
}

export async function encodeClip(canvas,count,draw,progress,signal){
  if(globalThis.VideoEncoder && globalThis.VideoFrame){
    try{return await mp4(canvas,count,draw,progress,signal)}
    catch(e){check(signal);console.warn('MP4 encoder unavailable',e)}
  }
  check(signal);
  if(!globalThis.MediaRecorder)throw Error('Video unavailable');
  return recorder(canvas,count,draw,progress,signal);
}
