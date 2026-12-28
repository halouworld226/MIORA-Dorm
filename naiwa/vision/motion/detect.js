// Dedicated worker: send change signals only, never classify an action.
importScripts("./vision_bundle.js")
let prior
async function init() {
  const files = await Vision.FilesetResolver.forVisionTasks(new URL("./wasm", location.href).href)
  const options = file => ({
    baseOptions:{modelAssetPath:new URL("../"+file,location.href).href}, runningMode:"VIDEO"
  })
  const face = await Vision.FaceLandmarker.createFromOptions(files,{
    ...options("face_landmarker-y6w30NYK.task"),outputFaceBlendshapes:true
  })
  const hands = await Vision.HandLandmarker.createFromOptions(files,{...options("hand_landmarker-BA8W11YW.task"),numHands:2})
  self.onmessage = ({data:{bitmap,time}}) => {
    try {
      const f = face.detectForVideo(bitmap,time)
      const h = hands.detectForVideo(bitmap,time)
      const current = {
        face:f.faceBlendshapes[0]?.categories.map(c=>c.score) ?? [],
        head:f.faceLandmarks[0]?.[1],
        hands:h.landmarks.slice().sort((a,b)=>a[0].x-b[0].x).flat()
      }
      const moved = (a,b,threshold) => a && b && Math.hypot(a.x-b.x,a.y-b.y)>threshold
      let change = ""
      if (prior) {
        if (current.hands.length!==prior.hands.length ||
          current.hands.some((p,i)=>moved(p,prior.hands[i],0.065))) change="手部变化"
        else if (current.face.length!==prior.face.length || moved(current.head,prior.head,0.045) ||
          current.face.some((v,i)=>Math.abs(v-prior.face[i])>0.28)) change="面部变化"
      }
      prior=current
      postMessage({change,time})
    } catch { postMessage({failed:true}) }
    finally { bitmap.close() }
  }
  postMessage({ready:true})
}
init().catch(()=>postMessage({failed:true}))
