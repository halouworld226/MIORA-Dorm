(()=>{
if(new URLSearchParams(location.search).has('classic')){
 const a=document.createElement('a');a.href='/';a.textContent='3D 宿舍';a.style.cssText='position:fixed;top:68px;left:14px;z-index:99;color:white;background:#10242be8;border-radius:18px;padding:7px 14px';document.body.append(a);return
}
let room,host,collapsed=false
const style=document.createElement('style')
style.textContent=`
.miora-stage{isolation:isolate}
.miora-stage>div.h-full.w-full{visibility:hidden!important;pointer-events:none!important}
#dorm-view{position:absolute;inset:0;width:100%;height:100%;border:0;z-index:1}
.dorm-overlay{position:absolute;top:64px;right:14px;z-index:4;display:flex;gap:5px}
.dorm-overlay button{background:#10242be8;color:#fff;border:1px solid #ffffff44;border-radius:18px;font:13px system-ui;padding:7px 12px;cursor:pointer}
@media(min-width:768px){.dorm-overlay{left:14px;top:110px;right:auto}}
.dorm-quiet{visibility:hidden!important;pointer-events:none!important}
.dorm-quiet *{pointer-events:none!important}
`
document.head.append(style)
function toggle(){
 const t=document.querySelector('textarea')?.closest('body > div.fixed')
 const panel=document.querySelector('textarea')?.closest('.absolute.right-4')
 if(!t&&!panel)return
 collapsed=!collapsed
 if(panel)panel.classList.toggle('dorm-quiet',collapsed)
 if(t)for(const el of [...t.children].slice(1,-1))el.classList.toggle('dorm-quiet',collapsed)
 if(t?.children.length===2)t.firstElementChild.classList.toggle('dorm-quiet',collapsed)
 document.querySelector('#d-chat').textContent=collapsed?'展开聊天':'收起聊天'
}
function attach(){
 const c=document.querySelector('.customized-background canvas')
 const target=c?.closest('.relative.min-h-0.min-w-0.flex-1')
 if(!target||room?.isConnected)return
 host=target;host.classList.add('miora-stage')
 room=document.createElement('iframe');room.title='MIORA 四人宿舍';room.id='dorm-view';room.src='/assets/dorm3d/index.html?v=5'
 host.append(room)
 let nav=document.createElement('div');nav.className='dorm-overlay'
 nav.innerHTML='<button id="d-chat">收起聊天</button><button id="d-classic">原角色</button>'
 host.append(nav);nav.firstChild.onclick=toggle;nav.lastChild.onclick=()=>location.assign('/?classic')
}
new MutationObserver(attach).observe(document.body,{childList:true,subtree:true});attach()
const proto=window.AudioNode?.prototype
if(proto){
 const orig=proto.connect, meters=new WeakMap()
 proto.connect=function(dest,...args){
  const out=orig.call(this,dest,...args)
  try{
   if(dest===this.context.destination && !meters.has(this)){
    const meter=this.context.createAnalyser();meter.fftSize=512;orig.call(this,meter);meters.set(this,meter)
    let buf=new Float32Array(512),idle=0
    const timer=setInterval(()=>{
     meter.getFloatTimeDomainData(buf)
     let level=Math.min(1,Math.sqrt(buf.reduce((a,x)=>a+x*x,0)/512)*7)
     if(level>.015){idle=0;room?.contentWindow?.postMessage({level},location.origin)}
     if(++idle>300 && this instanceof AudioBufferSourceNode || this.context.state==='closed')clearInterval(timer)
    },40)
   }
  }catch{}
  return out
 }
}
})()

