// Included in the room's classic script. Use the same depth projection as
// the furniture, not a second transparent canvas on top of the room.
let actors=[], angle=-.41, aim=angle
let pose
let emotion='neutral', reacted=-Infinity
const shapes=['happy','sad','angry','think','surprised']
addEventListener('message',e=>{
  if(e.source!==parent||e.origin!==location.origin||typeof e.data?.emotion!=='string')return
  const key=e.data.emotion
  emotion=shapes.includes(key)?key:['question','awkward','curious'].includes(key)?'think':'neutral'
  reacted=performance.now()
})
const naiProgram=program(`
layout(location=0) in vec3 pos;
layout(location=1) in vec3 rgb;
layout(location=2) in vec4 joints;
layout(location=3) in vec4 weights;
layout(location=4) in vec3 eyelid;
layout(location=5) in vec3 mouth;
layout(location=6) in vec3 happy;
layout(location=7) in vec3 sad;
layout(location=8) in vec3 angry;
layout(location=9) in vec3 think;
layout(location=10) in vec3 surprised;
uniform float moods[5];
uniform mat4 bones[22];
uniform vec3 eye,R,U,F;
uniform vec2 lens,turn,expression;
out vec3 albedo;
void main(){
  mat4 skin=mat4(0.);
  for(int i=0;i<4;i++)skin+=weights[i]*bones[int(joints[i])];
  vec3 delta=happy*moods[0]+sad*moods[1]+angry*moods[2]+think*moods[3]+surprised*moods[4];
  vec3 p=(skin*vec4(pos+expression.x*eyelid+expression.y*mouth+delta*(1.-max(expression.x,expression.y)),1.)).xyz;
  mat3 facing=mat3(turn.y,0.,-turn.x,0.,1.,0.,turn.x,0.,turn.y);
  vec3 d=facing*p+vec3(.48,.004,1.719)-eye;
  float z=dot(d,F);
  gl_Position=vec4(vec2(dot(d,R),dot(d,U))*lens,z*1.00334-.0601,z);
  albedo=rgb;
}`,`
in vec3 albedo;
uniform float day;
out vec4 frag;
void main(){
  vec3 c=mix(albedo*12.92,1.055*pow(max(albedo,vec3(0.)),vec3(1./2.4))-.055,step(vec3(.0031308),albedo));
  frag=vec4(c*mix(vec3(.29,.38,.55),vec3(1.),day),1.);
}`)

function uploadMesh(mesh){
  const geo=mesh.geometry, a=geo.attributes
  const vao=g.createVertexArray()
  g.bindVertexArray(vao)
  function attribute(slot,attr){
    if(!attr)return // disabled vertex attributes default to (0,0,0,1)
    g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer())
    g.bufferData(g.ARRAY_BUFFER,new Float32Array(attr.array),g.STATIC_DRAW)
    g.enableVertexAttribArray(slot)
    g.vertexAttribPointer(slot,attr.itemSize,g.FLOAT,false,0,0)
  }
  attribute(0,a.position)
  attribute(1,a.color)
  attribute(2,a.skinIndex)
  attribute(3,a.skinWeight)
  for(const [slot,key] of [[4,'blink'],[5,'aa'],...shapes.map((s,i)=>[i+6,s])]){
    const index=mesh.morphTargetDictionary?.[key]
    if(index!==undefined)attribute(slot,geo.morphAttributes.position[index])
  }
  g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,g.createBuffer())
  g.bufferData(g.ELEMENT_ARRAY_BUFFER,new Uint32Array(geo.index.array),g.STATIC_DRAW)
  g.bindVertexArray(null)
  actors.push({vao,count:geo.index.count,skeleton:mesh.skeleton})
}

async function loadActor(){
  const V=await import('../vrm-preview-C10z9bcc.js')
  const {Qi:Scene,s:Mixer}=await import('../three.core-D7gS5s0s.js')
  const scene=new Scene()
  const {_vrm:r,_vrmGroup:group}=await V.c('/assets/dorm3d/Naiwa-V3.vrm',{scene,lookAt:false})
  const clip=await V.l(r,await V.u(V.n.idleLoop.toString()))
  V.d(clip,r)
  const mixer=new Mixer(r.scene)
  mixer.clipAction(clip).play()
  const skeleton=r.scene.getObjectByName('Waterdrop')?.skeleton
  if(!skeleton)throw Error('请使用奶娃 V3 模型')
  r.scene.traverse(obj=>{if(obj.isSkinnedMesh)uploadMesh(obj)})
  if(actors.some(a=>a.skeleton.bones.length>22))throw Error('骨架超出 V3 范围')
  const matrices=new Float32Array(22*16)
  const inv=group.matrixWorld.clone(), m=inv.clone()
  let previous
  pose=(t,sk=skeleton)=>{
    if(t!==previous){
      previous=t
      mixer.setTime(t)
      r.humanoid.update()
      scene.updateMatrixWorld(true)
      inv.copy(group.matrixWorld).invert()
    }
    sk.bones.forEach((bone,i)=>{
      m.multiplyMatrices(inv,bone.matrixWorld).multiply(sk.boneInverses[i]).toArray(matrices,i*16)
    })
    return matrices
  }
  if(!actors.length)throw Error('没有找到蒙皮网格')
  draw()
}

function drawActor(s,c,h,v,f,aspect){
  if(!actors.length)return
  const t=performance.now()
  if(t>nextBlink+175)nextBlink=t+2650+Math.random()*2400
  const loc=name=>g.getUniformLocation(naiProgram,name)
  g.useProgram(naiProgram)
  const elapsed=t-reacted, weight=Math.max(0,Math.min(.85,elapsed/200,(2600-elapsed)/480))
  g.uniform1fv(loc('moods[0]'),shapes.map(s=>s===emotion?weight:0))
  g.uniform2f(loc('expression'),Math.max(0,1-Math.abs(t-nextBlink-80)/80),
    Math.min(.65,voice*Math.exp(-Math.max(0,t-lastTalk-45)/90)))
  for(const [k,a] of Object.entries({eye,R:[c,0,s],F:[s*h,v,-c*h],U:[-s*v,h,c*v]}))
    g.uniform3fv(loc(k),a)
  g.uniform2f(loc('lens'),f/aspect,f)
  g.uniform1f(loc('day'),day)
  g.uniform2f(loc('turn'),Math.sin(angle),Math.cos(angle))
  for(const {vao,count,skeleton} of actors){
    g.uniformMatrix4fv(loc('bones[0]'),false,pose(t/1000,skeleton))
    g.bindVertexArray(vao)
    g.drawElements(g.TRIANGLES,count,g.UNSIGNED_INT,0)
  }
  g.bindVertexArray(null)
}
