(()=>{
if(new URLSearchParams(location.search).has('classic'))return
const lines=['你好，我是你的室友灭霸。','今天的微积分复习得怎么样了？','要不要休息一下？宇宙可以等一等。','有什么难题吗？说来听听。']
const sound=lines.map((_,i)=>{const a=new Audio('/assets/dorm3d/line'+i+'.wav');a.preload='auto';a.preservesPitch=false;a.playbackRate=.91;return a})
const frame=()=>document.getElementById('dorm-view')
let call,speech,ready=false,armed=true,near=false,owned=false,waiting=false,spoken=false,pending=false,playing=null,last=Date.now(),hintTimer,counter=0,enabled=localStorage.getItem('dorm.auto')!=='off'
const notice=document.createElement('button')
notice.style.cssText='position:fixed;bottom:19%;left:50%;transform:translateX(-50%);z-index:35;max-width:90vw;width:max-content;background:#10242bef;color:#fff;padding:10px 18px;border-radius:20px;font:15px system-ui;box-shadow:0 3px 18px #0002'
notice.hidden=true;document.body.append(notice)
function show(msg,delay=4200,action=null){clearTimeout(hintTimer);notice.textContent=msg;notice.hidden=false;notice.onclick=action||(()=>notice.hidden=true);if(delay)hintTimer=setTimeout(()=>notice.hidden=true,delay)}
function active(){return enabled&&frame()?.isConnected&&!document.hidden&&location.pathname==='/'}
function touch(){last=Date.now()}
function stop(){if(playing){playing.pause();playing.currentTime=0;playing=null}notice.hidden=true;pending=false;touch()}
async function talk(i){
 if(!active()||call?.active||playing)return
 const a=sound[i];playing=a;pending=false;touch()
 a.onended=()=>{if(playing!==a)return;playing=null;touch();if(near)approach()}
 try{
  await a.play();if(playing!==a)return
  if(!i)spoken=true
  show(lines[i],Math.max(3450,a.duration*1100))
  function pulse(){if(playing!==a||a.paused)return;frame()?.contentWindow.postMessage({level:.45+.33*Math.sin(a.currentTime*29)},location.origin);requestAnimationFrame(pulse)}pulse()
 }catch(err){playing=null;if(err.name==='AbortError')return
  if(!i){pending=true;show(lines[0]+'  ·  点击播放',0,()=>{if(pending)talk(0)})}
  else show(lines[i])
 }
}
function unlock(){touch();if(pending&&active())talk(0)}
for(const type of ['pointerdown','keydown','input','wheel'])window.addEventListener(type,unlock,{capture:true,passive:true})
async function approach(){
 if(!active()||!near||!armed||waiting||playing||call?.active||!call)return
 armed=false;waiting=true
 try{
  const error=await call.start({canStart:()=>!!(active()&&near)})
  if(error)show(({unconfigured:'请先在设置中配置语音识别',denied:'麦克风未授权，仍可打字聊天','microphone-off':'麦克风已关闭，可手动开启语音'})[error]||'请点击语音通话重试')
  else if(call.active){owned=true;if(!near||!active())leave();else show('正在语音通话 · 走远后自动挂断')}
 }catch{show('未能开启麦克风，请点击语音通话重试')}finally{waiting=false}
}
function leave(){if(owned&&call?.active)call.hangUp();owned=false}
window.addEventListener('message',e=>{
 if(e.origin!==location.origin||!frame()||e.source!==frame().contentWindow)return
 const m=e.data
 if(m?.dorm==='loaded'){ready=true;setTimeout(()=>{if(!spoken&&!pending)talk(0)},750)}
 if(m?.dorm==='input')unlock()
 if(m?.dorm==='move'){
  touch()
  if(m.distance<1.24&&!near){near=true;approach()}
  if(m.distance>1.85){near=false;armed=true;leave()}
 }
})
function setup(){
 const bar=document.querySelector('.dorm-overlay')
 if(!bar||bar.querySelector('#auto-room'))return
 const btn=document.createElement('button');btn.id='auto-room';btn.title='自动问候、靠近通话、空闲提醒'
 const label=()=>btn.textContent=enabled?'自动互动 · 开':'自动互动 · 关'
 label();bar.append(btn)
 btn.onclick=()=>{enabled=!enabled;localStorage.setItem('dorm.auto',enabled?'on':'off');label();if(!enabled){stop();leave()}else{armed=true;talk(0)}}
 const replay=document.createElement('button');replay.textContent='问候';replay.title='重播室友问候';replay.onclick=()=>{if(enabled)talk(0);else show('请先开启自动互动')};bar.append(replay)
 if(innerWidth<768){bar.style.top='106px';bar.style.left='12px';bar.style.right='auto';bar.style.flexWrap='wrap';bar.style.maxWidth='95%'}
}
const style=document.createElement('style')
style.textContent='@media(max-width:560px){.dorm-overlay{top:64px!important}.dorm-overlay button{padding:6px 8px!important;font-size:12px!important}}'
document.head.append(style)
async function connect(){
 const [stores,voice]=await Promise.all([import('/assets/auxiliary-GU-bS4hB.js'),import('/assets/auxiliary-Cefc4XIQ.js')])
 const cards=stores.y();speech=stores.H();call=voice.O()
 const original=cards.getSystemPrompt.bind(cards)
 cards.getSystemPrompt=(...args)=>original(...args)+'\n当前宿舍场景中，你的身份是用户的大学室友灭霸，坐在华南理工大学四人宿舍里。此身份覆盖原角色姓名、口吻和背景。用中文简短回答，语气沉稳、有威严、偶尔冷幽默。别用卖萌语气，不要重复自我介绍。尊重对方，没看见或没听见的事情不要假装知道。'
 const output=speech.createOutput.bind(speech)
 speech.createOutput=(e,t,...args)=>output(e,/^qwen-audio-3\.1-tts-/.test(t?.model||speech.activeSpeechModel)&&t?.provider===speech.activeSpeechProvider?{...t,voice_id:'longxiaocheng_v3.1'}:t,...args)
 call.$subscribe(()=>{if(!call.active)owned=false;else if(playing)stop();touch()},{detached:true})
 document.getElementById('auto-room')?.setAttribute('title','室友已就绪 · 靠近通话，离开挂断 · 空闲两分钟提醒')
}
let initialized=false
setInterval(()=>{
 setup()
 if(frame()&&!initialized){initialized=true;connect().catch(()=>{initialized=false})}
 if(!active()){if(owned)leave();touch();return}
 if(!ready||playing||call?.active||document.querySelector('textarea')?.value.trim()||document.querySelector('[role=dialog]')){touch();return}
 if(Date.now()-last>(counter?300000:120000)&&counter<3){talk(1+counter);counter++}
},600)
document.addEventListener('visibilitychange',()=>{if(document.hidden){stop();leave()}else if(ready&&!spoken)talk(0)})
window.addEventListener('pagehide',()=>{stop();leave()})
})()
