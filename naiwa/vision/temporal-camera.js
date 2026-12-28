// Frame data is kept in RAM for the active camera only.
const WINDOW = 2400, GAP = 1800, HEARTBEAT = 8000

export function selectFrames(frames) {
  if (frames.length < 4) return frames.slice(-1)
  const last = frames.length-1
  // Retain the motion peak even if the subject has returned to rest.
  let peak = 1
  for (let i=2; i<last; i++) if (frames[i].score>frames[peak].score) peak=i
  if (!frames[peak].score) peak=Math.round(last/3)
  const extra = peak>last/2 ? Math.floor(peak/2) : Math.ceil((peak+last)/2)
  return [0,peak,extra,last].sort((a,b)=>a-b).map(i=>frames[i])
}

export function createTimeline() {
  let events=[]
  function describe(now,text) {
    const change=text.split("\n").find(line=>line.startsWith("可见变化："))?.slice(5)
    events=events.filter(e=>now-e.time<15000 && e.change!==change).slice(-2)
    const history=events.map(e=>new Date(e.time).toLocaleTimeString()+" "+e.change)
    if(change)events.push({time:now,change})
    return history.length ? text+"\n近期记录（非当前状态）："+history.join("；") : text
  }
  let frames=[], worker, pending=false, ready=false, failed=false, watchdog
  let lastRequest=-Infinity, motion, lastVideo, lastProbe=-Infinity, previous, shape
  const probe=document.createElement("canvas")
  probe.width=32; probe.height=24
  const ctx=probe.getContext("2d",{willReadFrequently:true})
  function reset() {
    worker?.terminate()
    clearTimeout(watchdog)
    frames=[]; events=[]; worker=previous=lastVideo=motion=shape=undefined
    pending=ready=failed=false
    lastRequest=lastProbe=-Infinity
  }
  function mark(frame,reason,score) {
    frame.score=Math.max(score,frame.score)
    motion={start:motion?.start??frame.time,last:Math.max(motion?.last??0,frame.time),
      reason:reason==="画面变化" && motion ? motion.reason : reason}
  }
  function analyze(frame) {
    if (failed || pending || frame.time-lastProbe<190) return
    const fallback=()=>{
      failed=true; ready=false; worker?.terminate(); worker=undefined
      clearTimeout(watchdog)
    }
    if (!worker) {
      try {
        const w=new Worker(new URL("./motion/detect.js", import.meta.url))
        worker=w
        watchdog=setTimeout(fallback,15000)
        w.onerror=()=>{if(worker===w)fallback()}
        w.onmessage=({data})=>{
          if(worker!==w)return
          clearTimeout(watchdog)
          if(data.failed)return fallback()
          if(data.ready)ready=true
          pending=false
          const match=frames.find(f=>f.time===data.time)
          if(data.change && match && match.time>lastRequest)mark(match,data.change,100)
        }
      } catch {fallback()}
      return
    }
    if(!ready)return
    pending=true; lastProbe=frame.time
    const w=worker
    watchdog=setTimeout(fallback,4000)
    createImageBitmap(frame.canvas).then(bitmap=>{
      if(w!==worker){bitmap.close();return}
      w.postMessage({bitmap,time:frame.time},[bitmap])
    }).catch(()=>{if(worker===w)fallback()})
  }
  function sample(video,manual,busy) {
    const time=performance.now()
    const size=video.videoWidth+"x"+video.videoHeight
    if(shape && (!frames.length || shape!==size || time-frames.at(-1).time>WINDOW))reset()
    shape=size
    if(!manual && video.currentTime!=null && video.currentTime===lastVideo)return
    lastVideo=video.currentTime
    const scale=Math.min(1,448/Math.max(video.videoWidth,video.videoHeight))
    const width=Math.round(video.videoWidth*scale),height=Math.round(video.videoHeight*scale)
    const spare=frames.length>=24 ? frames.shift().canvas : null
    frames=frames.filter(f=>time-f.time<=WINDOW)
    const canvas=spare??document.createElement("canvas")
    if(!spare){canvas.width=width;canvas.height=height}
    canvas.getContext("2d").drawImage(video,0,0,width,height)
    const frame={time,canvas,score:0}
    frames.push(frame)
    ctx.drawImage(canvas,0,0,32,24)
    const pixels=ctx.getImageData(0,0,32,24).data
    if(previous){
      let changed=0
      for(let i=0;i<pixels.length;i+=4){
        const delta=Math.abs(pixels[i]-previous[i])+Math.abs(pixels[i+1]-previous[i+1])+Math.abs(pixels[i+2]-previous[i+2])
        if(delta>90)changed++
      }
      if(changed>30)mark(frame,"画面变化",changed/8)
    }
    previous=pixels
    analyze(frame)
    if(motion && time-motion.last>WINDOW)motion=undefined
    const elapsed=time-lastRequest
    const reason=manual?"手动":lastRequest===-Infinity?"首帧":
      motion && elapsed>=GAP && time-motion.start>=800 ? motion.reason :
      elapsed>=HEARTBEAT?"静态巡检":null
    if(busy || !reason)return
    const recent=motion ? frames.filter(f=>f.time>=motion.start-300) : frames
    const selected=selectFrames(recent.length>=4 ? recent : frames)
    for(const f of frames)f.score=0
    const grid=document.createElement("canvas")
    const multi=selected.length===4
    grid.width=width*(multi?2:1);grid.height=height*(multi?2:1)
    const out=grid.getContext("2d")
    selected.forEach((item,i)=>{
      out.drawImage(item.canvas,(i%2)*width,Math.floor(i/2)*height)
    })
    const offsets=selected.map(item=>Math.round(item.time-time))
    const intro=multi ? "输入是同一摄像头按左上、右上、左下、右下排列的四帧时间序列，相对最新帧的毫秒数为 "+offsets.join(",")+"。不要把不同时间的人当作多人。以右下最新帧描述当前状态，在 temporal_change 描述按时间实际可见的动作过程、方向及物体位置变化。证据不足时不要推断帧间过程。" : "输入是单帧，只描述可见状态。"
    lastRequest=time; motion=undefined
    return {image:grid.toDataURL("image/jpeg",.78),intro,meta:{reason,offsets,detector:ready?"MediaPipe + 帧差":failed?"帧差降级":"帧差（加载中）"}}
  }
  return {reset,sample,describe}
}
