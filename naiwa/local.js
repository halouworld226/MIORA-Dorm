// Local preview owns only a video track. Video calls use MIORA's own
// preview and temporal timeline instead; never compete for the same device.
function setupVision(nav,frame){
  const button=document.createElement('button')
  button.id='d-vision'
  button.textContent='视觉互动'
  nav.append(button)
  const pane=document.createElement('section')
  pane.id='d-camera'
  pane.hidden=true
  pane.style.cssText='position:absolute;top:calc(100% + 8px);left:0;width:min(275px,90vw);padding:14px;background:#0b232bf5;color:white;border-radius:16px;font:14px/1.55 system-ui;box-shadow:0 4px 18px #0003'
  pane.innerHTML='<b>本地动作识别</b><video muted playsinline hidden style="width:100%;max-height:18vh;transform:scaleX(-1);border-radius:10px;margin-top:8px"></video><div role="status" style="color:#a5f5dd;margin:6px 0"></div><button type="button" style="background:#166960">开启摄像头</button><div style="font-size:12px;color:#c5d8de;margin-top:9px">仅本机处理，不上传、不录制。试试微笑、抬眉张嘴、皱眉、点赞、比 V，或面对镜头来回挥手。<hr style="margin:9px 0;opacity:.24">想让室友看懂物品和动作？请配置视觉模型并使用「视频通话」。通话画面可能发给服务商，主动回应需另行开启。</div>'
  nav.append(pane)
  const video=pane.querySelector('video'), info=pane.querySelector('[role=status]'), start=pane.querySelector('button')
  const wave=document.createElement('label')
  wave.style.cssText='display:block;margin-top:9px;font-size:13px'
  wave.innerHTML='<input type="checkbox"> 挥手时播放本地问候'
  start.after(wave)
  let serial=0,worker,timer,timeout,fade,active=false,last=-Infinity
  function stop(msg='摄像头已关闭'){
    serial++
    active=false
    worker?.terminate()
    worker=undefined
    clearInterval(timer);clearTimeout(timeout);clearTimeout(fade)
    video.srcObject?.getTracks().forEach(track=>track.stop())
    video.srcObject=null
    video.hidden=true
    delete video.dataset.processed
    start.textContent='开启摄像头'
    button.textContent='视觉互动'
    info.textContent=msg
  }
  const inVideo=()=>!!document.querySelector('[data-testid=stage-call] video')
  const unavailable=()=>!frame.isConnected||location.pathname!=='/'||document.hidden||inVideo()
  function close(){stop();pane.hidden=true}
  button.onclick=()=>{
    if(!pane.hidden)return close()
    pane.hidden=false
    info.textContent=inVideo()?'视频通话中，请使用通话面板':'摄像头已关闭'
  }
  const expressions={'微笑':'happy','比 V':'happy','点赞':'happy','挥手':'happy','皱眉':'think','抬眉张嘴':'surprised'}
  async function open(){
    if(unavailable())return stop('请先结束视频通话，或使用通话面板')
    const id=++serial
    active=true
    info.textContent='等待摄像头授权…'
    start.textContent='关闭摄像头'
    button.textContent='视觉互动 · 开'
    last=-Infinity
    try{
      const stream=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:640},height:{ideal:480}},audio:false})
      if(id!==serial){stream.getTracks().forEach(t=>t.stop());return}
      video.srcObject=stream
      stream.getVideoTracks()[0].onended=()=>{if(id===serial)stop('摄像头已断开')}
      video.hidden=false
      await video.play()
      if(id!==serial)return
      info.textContent='加载本地识别模型…'
      worker=new Worker('/assets/motion/local.js')
      const fail=()=>{if(id===serial)stop('本地识别不可用，请刷新重试')}
      worker.onerror=fail
      timeout=setTimeout(fail,25000)
      let busy=false
      worker.onmessage=({data})=>{
        if(id!==serial)return
        clearTimeout(timeout)
        busy=false
        if(data.failed)return fail()
        if(data.ready){
          info.textContent='识别中 · 等待动作'
          timer=setInterval(async()=>{
            if(unavailable())return close()
            if(busy||video.readyState<2)return
            busy=true
            timeout=setTimeout(fail,5500)
            try{
              const bitmap=await createImageBitmap(video,{resizeWidth:384,resizeHeight:Math.round(384*video.videoHeight/video.videoWidth)})
              if(id!==serial)return bitmap.close()
              worker.postMessage({bitmap,time:performance.now()},[bitmap])
            }catch{fail()}
          },110)
        }
        if(data.time)video.dataset.processed='true'
        const action=data.gesture
        if(!expressions[action]||performance.now()-last<1800)return
        last=performance.now()
        info.textContent='识别到：'+action
        frame.contentWindow.postMessage({emotion:expressions[action]},location.origin)
        window.dispatchEvent(new CustomEvent('dorm-gesture',{detail:{action,greet:wave.firstChild.checked}}))
        clearTimeout(fade)
        fade=setTimeout(()=>info.textContent='识别中 · 等待动作',3000)
      }
    }catch(e){
      if(id===serial)stop(e.name==='NotAllowedError'?'未获授权，请在地址栏允许摄像头':'无法打开摄像头，请检查设备占用')
    }
  }
  start.onclick=()=>active?stop():open()
  const controller=new AbortController()
  const guard=()=>{
    if(unavailable()&&active)close()
    if(!frame.isConnected){controller.abort();watch.disconnect();nav.remove()}
  }
  const watch=new MutationObserver(guard)
  watch.observe(document.body,{childList:true,subtree:true})
  document.addEventListener('visibilitychange',guard,{signal:controller.signal})
  window.addEventListener('pagehide',close,{signal:controller.signal})
  window.addEventListener('dorm-emotion',e=>{
    if(frame.isConnected&&!document.hidden)frame.contentWindow.postMessage({emotion:e.detail},location.origin)
  },{signal:controller.signal})
}
