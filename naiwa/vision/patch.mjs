import {readFileSync} from "node:fs"
function replace(source, pattern, replacement) {
  const parts = source.split(pattern)
  if (parts.length !== 2) throw Error("Unexpected MIORA version: " + pattern)
  return parts.join(replacement)
}
const [aux, pages] = JSON.parse(readFileSync(0,"utf8"))
let a=aux, p=pages
a = 'import { cameraPrompt, cameraDescription } from "./camera-observation.js";\n' + a
a = replace(a, /id:`camera:observe`,label:`Camera`,description:`Describe a video call frame\.`,prompt:\[.*?\]\.join\(`\n`\)/s,
  'id:"camera:observe",label:"Camera",description:"Describe a video call frame.",prompt:cameraPrompt')
a = replace(a, 's?{maxTokens:120}', 's?{maxTokens:512}')
a = replace(a, 'e.workloadId===`camera:observe`)return t;s.value=t',
  'e.workloadId===`camera:observe`)return cameraDescription(t,e.inspectCamera);s.value=t')

// Keep the preview tied to the same session, cancellation and freshness as the camera.
p = 'import { createTimeline } from "./temporal-camera.js";import { createVisionLog } from "./camera-observation.js";\n'+p
p = 'import { registerStage,createInteraction,decide,recentText } from "./camera-reaction.js";import { n as visionCharacter,i as visionOrchestrator } from "./context-channel-CL9fN59z.js";import { w as visionLLM } from "./auxiliary-GU-bS4hB.js";\n'+p
p = replace(p,'pe.push(ot.onSignal(async e=>{if(e.type===`act`)','pe.push(registerStage(emotion=>it.enqueue(emotion)));pe.push(ot.onSignal(async e=>{if(e.type===`act`)')
p = replace(p,'A=Qa(ee),{state:j',`character=visionCharacter(),spark=visionOrchestrator(),llm=visionLLM(),selection=qt(),
    interaction=createInteraction(N,{
      session:()=>_.activeSessionId,
      selection:()=>selection.selectionOf(_.activeSessionId).chat,
      busy:()=>!i.active||!H.value||!A.stream.value||spark.processing||!["listening","muted"].includes(ge.value)||v.activeTurns.length>0,
      decide:args=>decide({...args,chat:b,stream:llm.stream,character,recent:recentText(_.messages)}),
      say:text=>{
        const id="camera:"+crypto.randomUUID();
        character.onSparkNotifyReactionStreamEvent(id,text);
        character.onSparkNotifyReactionStreamEnd(id,text)
      }
    }),A=Qa(ee,interaction),{state:j`)
p = replace(p,'o(()=>a.transcript?.corrected.text,e=>{i.active&&e', 'o(()=>interaction.enabled.value&&interactionBusy(),busy=>{if(busy)interaction.interrupt()},{flush:"sync"});function interactionBusy(){return !["listening","muted"].includes(ge.value)||spark.processing||v.activeTurns.length>0}o(()=>a.transcript?.corrected.text,e=>{i.active&&e')
p = replace(p, 'function Qa(e){let t=qe()', 'function Qa(e){let observation=F(""),expiry,visionLog=createVisionLog(F),timeline=createTimeline();let t=qe()')
p = replace(p, 'g=0,a.clear()', 'g=0,a.clear(),clearTimeout(expiry),observation.value="",visionLog.reset(),timeline.reset()')
p = replace(p,'function Qa(e){let observation','function Qa(e,interaction){let observation')
p = replace(p,'visionLog.reset(),timeline.reset()', 'visionLog.reset(),timeline.reset(),interaction.reset()')
p = replace(p, /async function C\(\)\{let o=e.value;if\(!s.value\|\|!o\?\.videoWidth[^]*?let b=new AbortController;y=b;/,
  `async function C(manual=false){
    let o=e.value;
    if(!s.value||!o?.videoWidth||!o.videoHeight)return;
    let c=t.activeSessionId,d=r(c).vision;
    if(!n.enabled||!d.provider||!d.model||!c){
      if(manual||l.value!=="unconfigured")visionLog.begin(manual).finish("视觉服务未配置或未启用");
      l.value="unconfigured";return
    }
    let sample;
    try{sample=timeline.sample(o,manual,!!y)}
    catch(error){l.value="failed";u.value=X(error)??"Camera capture failed";return}
    if(!sample)return;
    let trace=visionLog.begin(manual,sample.meta);
    let candidate=interaction.begin(sample.meta);
    if(candidate)sample.intro+=candidate.prompt;
    let b=new AbortController;y=b;`)
p = replace(p, 'n=await i({workloadId:e.id,selection:d,promptOverride:t&&`${e.prompt}', 'n=await i({inspectCamera:trace.inspect,workloadId:e.id,selection:d,promptOverride:!t?sample.intro+"\\n"+e.prompt:`${sample.intro}\\n${e.prompt}')
p = replace(p, 'imageDataUrl:f.toDataURL(`image/jpeg`,.72)', 'imageDataUrl:sample.image')
p = replace(p, 'JSON.stringify(t.description)}`,imageDataUrl:sample.image', 'JSON.stringify(t.description.split("\\n近期记录（非当前状态）：")[0])}`,imageDataUrl:sample.image')
p = replace(p, 'setInterval(()=>void C(),2500)', 'setInterval(()=>void C(),100)')
p = replace(p, 'S.throwIfAborted(),y===b&&n?', 'S.throwIfAborted(),y===b&&trace.finish(n?"识别成功":"未得到描述",d.model,n),y===b&&n?')
p = replace(p, 'b.signal.aborted||(l.value=`failed`,u.value=X(e)', 'b.signal.aborted||(trace.finish(S.aborted?"请求超时":"请求失败",d.model),l.value=`failed`,u.value=X(e)')
p = replace(p, 'a.publish(c,x,n),l.value=`ready`',
  'a.publish(c,x,timeline.describe(x,n)),observation.value=n,void candidate?.finish(trace.directed,n,trace.reaction).catch(()=>trace.reaction("互动异常")),clearTimeout(expiry),expiry=setTimeout(()=>{observation.value=""},Math.max(0,x+25000-Date.now())),l.value=`ready`')
p = replace(p, 'y===b&&(l.value=`preview`)', 'y===b&&(a.clear(),observation.value="",l.value=`preview`)')
p = replace(p, '{stream:s,state:l,cameraId:c,error:u', '{visionLog,captureNow:()=>C(true),observation,stream:s,state:l,cameraId:c,error:u')
p = replace(p, 's(P)?(T(),h(`p`,po,k(s(P)),1))',
  'H.value&&A.observation.value?(T(),h("details",{key:"vision",class:"text-sm",style:"flex-shrink:0"},[p("summary",{style:"cursor:pointer"},"视觉观察"),p("div",{style:"white-space:pre-wrap;overflow-wrap:anywhere"},k(A.observation.value),1)])):L("",!0),s(P)?(T(),h(`p`,po,k(s(P)),1))')

p = replace(p, 'H.value&&A.observation.value?', 'H.value?(T(),h("details",{key:"vision-test",class:"text-sm",style:"flex-shrink:0"},A.visionLog.render(p,A.captureNow,s(j)==="analyzing"))):L("",!0),H.value&&A.observation.value?')
p = replace(p,'H.value?(T(),h("details",{key:"vision-test"', 'H.value?(T(),h("div",{key:"vision-reactions",class:"text-sm",style:"flex-shrink:0"},interaction.render(p))):L("",!0),H.value?(T(),h("details",{key:"vision-test"')
process.stdout.write(JSON.stringify([a,p]))
