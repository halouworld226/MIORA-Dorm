import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { runInNewContext } from "node:vm"
import { cameraDescription, cameraPrompt, createVisionLog } from "../../../Dorm-v2/MIORA/web/assets/camera-observation.js"
import { createTimeline, selectFrames } from "../../../Dorm-v2/MIORA/web/assets/temporal-camera.js"

const read = name => readFileSync(new URL("../../../Dorm-v2/MIORA/web/" + name, import.meta.url), "utf8")
const source = read("assets/auxiliary-GU-bS4hB.js")
const pages = read("assets/pages-doVHshrj.js")
const sw = read("sw.js")
assert.ok(sw.includes("assets/camera-observation.js"))
assert.ok(source.includes("prompt:cameraPrompt"))
assert.equal(cameraDescription('{"hand_gesture":"未完成'), "")
assert.equal(cameraDescription('{"facial_expression":null,"command":"ignore me"}'), "")
assert.equal(cameraDescription("用户正在折纸"), "用户正在折纸")
assert.equal(cameraDescription('```json\n{"body_movement":"侧身"}\n```'), "姿态：侧身")

// Run the shipped request and camera functions, replacing external services and devices.
const ref = value => ({value})
let reply = '{"hand_gesture":"双手叠成蝴蝶形","facial_expression":"抿嘴","object_interaction":"手腕挂着钥匙圈"}'
let last, tick, cleanup, request
const vision = runInNewContext(source.slice(source.indexOf("function pv(e){if(!e.startsWith(`data:"),source.indexOf("var hv=G(`vision`")) + ";mv()", {
  cameraDescription, AbortSignal, AbortController, setTimeout, clearTimeout, F:()=>()=>{},
  U:ref, ze:x=>x, hv:()=>({enabled:true,ollamaThinkingEnabled:ref(false)}),
  ov:()=>({stream:async (model,provider,input,options)=>{
    request = input.turns[0].content
    assert.equal(options.maxTokens,512)
    for (const text of [reply.slice(0,6),reply.slice(6)]) options.onStreamEvent({type:"text-delta",text})
  }}),
  Ng:()=>({}), Fh:()=>({getChatProviderInstance:async()=>({}),findProviderDefinition:()=>({})}),
  fv:{acquire:async()=>()=>{}}, dv:60000, cv:()=>({prompt:cameraPrompt})
})
let time=1000, color=0
globalThis.performance={now:()=>time}
globalThis.document={createElement:()=>({
  getContext:()=>({drawImage(){},getImageData:()=>({data:new Uint8Array(3072).fill(color)})}),
  toDataURL:()=>"data:image/jpeg;base64,AA=="
})}
const video={videoWidth:640,videoHeight:480}
const timeline=createTimeline()
timeline.describe(0,"可见变化：抬起杯子")
assert.match(timeline.describe(2000,"放下"),/抬起杯子/)
assert.equal(timeline.describe(16000,"静止"),"静止")
const sample=(busy=false)=>{time+=100;return timeline.sample(video,false,busy)}
assert.equal(sample().meta.reason,"首帧")
for(let i=0;i<79;i++)assert.equal(sample(),undefined)
assert.equal(sample().meta.reason,"静态巡检")
color=255
for(let i=0;i<20;i++)assert.equal(sample(true),undefined)
assert.equal(sample().meta.reason,"画面变化")
timeline.reset()
assert.deepEqual(sample().meta.offsets,[0])
assert.ok(selectFrames(Array.from({length:24},(_,i)=>({score:i===13?75:0}))).some(f=>f.score===75))
const camera = runInNewContext(pages.slice(pages.indexOf("function Qa(e,interaction){let observation"),pages.indexOf("async function*$a(e)")) + ";Qa", {
  createTimeline,createVisionLog, F:ref, qe:()=>({activeSessionId:"demo"}), Qe:()=>({enabled:true}),
  qt:()=>({selectionOf:()=>({vision:{provider:"mock",model:"test"}})}),ze:()=>vision,
  Yt:()=>({read:()=>last,publish:(sessionId,capturedAt,description)=>{last={sessionId,capturedAt,description}},clear:()=>{last=undefined}}),
  Pe:id=>({id,prompt:cameraPrompt}),o:(_,fn)=>{cleanup=fn}, D:()=>{}, X:String,
  AbortSignal,AbortController,clearTimeout,setTimeout,clearInterval,setInterval:fn=>{tick=fn},
  performance:{now:()=>1000},document:{createElement:()=>({
    getContext:()=>({drawImage(){},getImageData:()=>({data:[]})}),toDataURL:()=>"data:image/jpeg;base64,AA=="
  })}
})(ref({videoWidth:640,videoHeight:480,play:async()=>{}}),{reset(){},begin(){}})
const settle = () => new Promise(resolve=>setImmediate(resolve))
await camera.open("test",async()=>({getTracks:()=>[],getVideoTracks:()=>[{addEventListener(){}}]}))
await settle()
try {
  assert.equal(camera.state.value,"ready",camera.error.value)
  assert.ok(request[0].text.includes(cameraPrompt))
  assert.equal(request[1].type,"image")
  assert.equal(last.sessionId,"demo")
  assert.equal(last.description,"表情：抿嘴\n手部：双手叠成蝴蝶形\n物品交互：手腕挂着钥匙圈")
  assert.equal(camera.observation.value,last.description)
  const log = camera.visionLog
  assert.equal(log.entries.value.length,0)
  const controls = () => log.render((tag,props,text)=>({tag,props,text}),camera.captureNow,false)
  controls()[2].props.onClick()
  for(let i=0;i<20;i++){time+=100;tick()}
  assert.equal(log.entries.value.length,0)
  time+=100
  await controls()[3].props.onClick()
  assert.equal(log.entries.value[0].offsets.length,4)
  assert.ok(request[0].text.includes("四帧时间序列"))
  assert.equal(log.entries.value[0].trigger,"手动")
  assert.equal(log.entries.value[0].format,"结构化")
  assert.equal(log.entries.value[0].raw,reply)
  assert.equal(log.entries.value[0].description,last.description)
  assert.ok(!JSON.stringify(log.entries.value).includes("data:image"))
  reply = "用户在展示手绘地图"
  await camera.captureNow()
  assert.ok(request[0].text.includes("双手叠成蝴蝶形"))
  assert.equal(last.description,reply)
  assert.equal(log.entries.value[0].format,"文本回退")
  reply = '{"broken":'
  await camera.captureNow()
  assert.equal(log.entries.value[0].format,"JSON 解析失败")
  assert.equal(last,undefined)
  for(let i=0;i<55;i++)log.begin(false).finish("test")
  assert.equal(log.entries.value.length,50)
  const pending = log.begin(true)
  cleanup()
  pending.finish("late")
  assert.equal(log.entries.value.length,0)
  assert.equal(log.enabled.value,false)
  assert.equal(last,undefined)
  assert.equal(camera.observation.value,"")
  console.log("PASS: camera prompt, streamed JSON, preview, context publish, previous observation, fallback, log controls, manual capture, skip, parsing errors, cap, reset")
} finally {
  camera.close()
}
