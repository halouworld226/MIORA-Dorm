const fs=require('fs'),vm=require('vm'),assert=require('assert')
let now=0,evt={},f={isConnected:true,contentWindow:{}},bar={style:{},append(){},querySelector(){return true}},timers=[],loops=[],music=[],call={active:false,start:async()=>{call.active=true},hangUp(){call.active=false}},w={URLSearchParams,location:{search:'',pathname:'/',origin:'a'},Date:{now:()=>now},localStorage:{getItem:()=>null},Audio:class{constructor(path){this.path=path}play(){music.push(this);return Promise.resolve()}pause(){}},document:{body:{append(){}},head:{append(){}},createElement:()=>({style:{}}),getElementById:()=>f,querySelector:q=>q==='.dorm-overlay'?bar:null,addEventListener(){}},setInterval:fn=>loops.push(fn),setTimeout:fn=>timers.push(fn),clearTimeout(){},addEventListener:(n,fn)=>evt[n]=fn,requestAnimationFrame(){},testCall:call}
w.window=w
vm.runInNewContext(fs.readFileSync('roommate.js','utf8').replace('let initialized=false','call=testCall;let initialized=true'),w)
function send(dorm,distance){evt.message({origin:'a',source:f.contentWindow,data:{dorm,distance}})}
;(async()=>{
send('loaded');timers.shift()();await Promise.resolve();assert(music[0].path.endsWith('0.wav'));music[0].onended()
send('move',1.2);await new Promise(setImmediate);assert(call.active);send('move',1.6);assert(call.active);send('move',2);assert(!call.active)
call.active=true;send('move',1);send('move',2);assert(call.active);call.active=false
now=119000;loops[0]();assert.equal(music.length,1);now=121000;loops[0]();assert(music[1].path.endsWith('1.wav'));console.log('PASS greeting, proximity, auto-hangup, manual call, idle')
})()


