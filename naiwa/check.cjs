const assert=require('node:assert/strict')
const path=require('node:path')
const {spawnSync}=require('node:child_process')
const make=require('./gestures.js')
const head={faceLandmarks:[[null,{x:.5}]],faceBlendshapes:[]}
const empty={landmarks:[]}
const pt=(x,y)=>({x,y})
function hand(x,straight){
  const marks=[pt(x,.8),pt(x,.7),pt(x,.6),pt(x,.44),pt(x,.24)]
  for(let i=0;i<4;i++){
    const a=x+(i-1.5)*.055
    const spread=straight===2&&i<2?(i-.5)*.05:0
    marks.push(pt(a,.5),pt(a,.4),pt(a+spread,i<straight ? .3 : .48),pt(a+2*spread,i<straight ? .2 : .54))
  }
  return {landmarks:[marks]}
}
for(const [n,label] of [[0,'点赞'],[2,'比 V'],[4,undefined]]){
  const detect=make()
  for(let i=0;i<14;i++)assert.equal(detect(head,hand(.5,n),110*i),i===5?label:undefined)
}
const detect=make()
const wave=[.3,.44,.58,.45,.3,.45,.59]
assert.deepEqual(wave.map((x,i)=>detect(head,hand(x,4),110*i)).filter(Boolean),['挥手'])
const still=make()
assert(!wave.some((x,i)=>still({...head,faceLandmarks:[[null,{x}]]},hand(x,4),110*i)))
for(const [names,label] of [['mouthSmileLeft mouthSmileRight','微笑'],['browInnerUp jawOpen','抬眉张嘴'],['browDownLeft browDownRight','皱眉']]){
  const f={...head,faceBlendshapes:[{categories:names.split(' ').map(categoryName=>({categoryName,score:.7}))}]}
  const test=make()
  assert.deepEqual(Array.from({length:18},(_,i)=>test(f,empty,i*110)).filter(Boolean),[label])
}
console.log('PASS six synthetic gestures, held poses, head-relative wave')
for(const file of ['check.mjs','reaction-check.mjs']){
  const result=spawnSync(process.execPath,[path.join(__dirname,'vision',file)],{stdio:'inherit'})
  assert.equal(result.status,0)
}
