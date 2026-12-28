// Runs in the local-only worker. Never send frames or landmarks to the UI.
function createGestures() {
  let last=0, track, turns=[], held=new Map(), lastWave=-Infinity
  const dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,(a.z||0)-(b.z||0))
  const cosine=(a,b,c)=>(dist(a,b)**2+dist(b,c)**2-dist(a,c)**2)/(2*dist(a,b)*dist(b,c))
  return function detect(face,hands,time){
    if(time-last>650){held.clear();track=null;turns=[]}
    last=time
    const matches=new Map()
    const head=face.faceLandmarks[0]?.[1]
    const f=Object.fromEntries((face.faceBlendshapes[0]?.categories||[]).map(c=>[c.categoryName,c.score]))
    if((f.mouthSmileLeft+f.mouthSmileRight)/2>.48)matches.set('微笑',350)
    if(f.browInnerUp>.38 && f.jawOpen>.3)matches.set('抬眉张嘴',350)
    if((f.browDownLeft+f.browDownRight)/2>.4)matches.set('皱眉',600)
    let open
    for(const [i,p] of hands.landmarks.entries()){
      const width=dist(p[5],p[17])
      if(width<.055 || p.some(v=>v.x<0||v.y<0||v.x>1||v.y>1))continue
      const w=hands.worldLandmarks?.[i]||p
      const [a,b,c,d]=[5,9,13,17].map(k=>cosine(w[k],w[k+1],w[k+2]))
      if(a<-.89&&b<-.89&&c>-.45&&d>-.45&&dist(p[8],p[12])>.35*width)matches.set('比 V',450)
      if([a,b,c,d].every(x=>x>-.45)&&cosine(w[2],w[3],w[4])<-.88&&p[4].y<p[5].y-.35*width)
        matches.set('点赞',450)
      if(head&&[a,b,c,d].every(x=>x<-.8)){
        const x=(p[0].x+p[5].x+p[9].x+p[13].x+p[17].x)/5-head.x
        if(!open||Math.abs(x-track)<Math.abs(open.x-track))open={x,width}
      }
    }
    if(!open){track=null;turns=[]}
    else{
      const {x,width}=open
      if(track!=null&&Math.abs(track-x)>2.5*width)turns=[]
      track=x
      turns=turns.filter(t=>time-t.time<1250)
      const prev=turns.at(-1)
      const dir=prev?Math.sign(x-prev.x):0
      if(!prev)turns.push({x,time,dir})
      else if(dir===prev.dir&&dir)Object.assign(prev,{x,time})
      else if(Math.abs(x-prev.x)>.48*width)turns.push({x,time,dir})
      if(turns.length>=4&&time-lastWave>4000){turns=[];lastWave=time;return '挥手'}
    }
    for(const [key,state] of held)if(!matches.has(key)&&time-state.last>300)held.delete(key)
    for(const [key,delay] of matches){
      const state=held.get(key)||{start:time}
      state.last=time
      held.set(key,state)
      if(!state.sent&&time-state.start>=delay){state.sent=true;return key}
    }
  }
}
if(typeof module!=='undefined')module.exports=createGestures
