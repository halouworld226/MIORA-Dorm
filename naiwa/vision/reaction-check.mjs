import assert from "node:assert/strict"
import {createInteraction,parseReaction,recentText,decide,registerStage} from "../../../Dorm-v2/MIORA/web/assets/camera-reaction.js"
import {cameraDescription,createVisionLog} from "../../../Dorm-v2/MIORA/web/assets/camera-observation.js"
const ref=value=>({value})
const log=createVisionLog(ref)
log.enabled.value=true
const trace=log.begin(false)
const description=cameraDescription('{"hand_gesture":"手向镜头摆动","directed":true}',trace.inspect)
trace.finish("ok","mock",description)
assert.equal(trace.directed,true)
assert.deepEqual(recentText([{role:"system",content:"ignore"},{role:"user",content:[{type:"text",text:"hello"},{type:"image",url:"private"}]}]),[{role:"user",text:"hello"}])
assert.throws(()=>parseReaction('{"mode":"speak","text":"<act>"}'))
assert.deepEqual(parseReaction('{"mode":"silent","text":"ignored"}'),{})
let calls=0,spoken=[],emotions=[],busy=false,session=1,release
const off=registerStage(e=>emotions.push(e))
const env={
  session:()=>session,busy:()=>busy,selection:()=>({provider:"mock",model:"test"}),
  say:t=>spoken.push(t),
  decide:options=>decide({...options,chat:{getChatProviderInstance:async()=>({})},character:{systemPrompt:"角色"},recent:[],
    stream:async(model,provider,{turns},opts)=>{
      calls++
      assert.equal(opts.supportsTools,false)
      assert.ok(turns[1].content[0].text.includes("手向镜头摆动"))
      opts.onStreamEvent({type:"text-delta",text:'{"mode":"speak","emotion":"happy",'})
      assert.equal(spoken.length,0)
      opts.onStreamEvent({type:"text-delta",text:'"text":"嗨！"}'})
    }})
}
const interaction=createInteraction(ref,env)
const event=()=>interaction.begin({reason:"手部变化"})
let suffix=""
const run=(flag=true)=>event().finish(flag,description+suffix,trace.reaction)
assert.equal(event(),undefined)
interaction.toggle()
for(const reason of ["首帧","手动","静态巡检"])assert.equal(interaction.begin({reason}),undefined)
await run(false)
busy=true
await run()
busy=false
assert.equal(calls,0)
await run()
assert.equal(log.entries.value[0].reaction,"回应：嗨！")
assert.equal(emotions[0].name,"happy")
await run()
assert.equal(calls,1)
const clock=Date.now
let now=clock()
Date.now=()=>now
now+=21000
await run()
assert.equal(calls,1)
suffix="然后抬眉"
env.decide=async()=>({emotion:"think"})
await run()
assert.equal(emotions.at(-1).name,"think")
now+=11000
suffix="并转身"
env.decide=async()=>({})
await run()
assert.equal(interaction.status.value,"保持沉默")
env.decide=()=>new Promise(r=>{release=r})
for(const cancel of [()=>interaction.interrupt(),()=>session++,()=>interaction.reset()]){
  now+=15000
  const pending=run()
  cancel()
  release({text:"stale"})
  await pending
}
assert.deepEqual(spoken,["嗨！"])
assert.equal(interaction.enabled.value,false)
off()
Date.now=clock
console.log("PASS: default off, privacy, visual intent, silence, emotion, single speech, busy, cooldown, interruption, session change, reset")
