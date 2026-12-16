from pathlib import Path
import shutil,sys
web=Path(sys.argv[1] if len(sys.argv)>1 else 'D:/workspace/MIORA/web')
out=web/'assets/dorm3d'
src=Path('../room-local')
shutil.copytree(src,out,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.html'))
idx=web/'index.html'
backup=web.parent/'MIORA-original.html'
if not backup.exists():
 assert 'bridge.js' not in idx.read_text('utf8')
 shutil.copy2(idx,backup)
shutil.copy2('bridge.js',out/'bridge.js')
s=(src/'index.html').read_text('utf8')
def sub(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
sub('</style>','''header,footer{display:none}nav{top:64px;bottom:auto;left:12px;transform:none;gap:1px;padding:3px;border-radius:20px}button{padding:6px 10px;border-radius:18px;font-size:13px}
@media(max-width:560px){nav{top:106px}button{padding:6px 7px}}
</style>''')
sub('[-.43,1.36,3.19],.647,-.278','[-.08,1.29,4.68],.209,-.265')
sub('aspect*(mode===4?1.44','aspect*(mode===4?1.95')
sub('uniform float day;', 'uniform float day;uniform sampler2D wall;uniform float ready;')
sub(' float lamp=', ''' vec2 wallUV=vec2(-P.x/1.65,(P.y-1.55)/1.68)+.5;
 if(ready>.5 && abs(P.z-5.64)<.001 && all(lessThanEqual(abs(wallUV-.5),vec2(.5)))) col=texture(wall,(vec2(3.,4.)+wallUV*vec2(258.,262.))/vec2(266.,268.)).rgb*.98;
 float lamp=''')
sub('let actors=[]','''let art=new Image(),ready=0,wallTex=g.createTexture()
art.onload=()=>{g.activeTexture(g.TEXTURE3);g.bindTexture(g.TEXTURE_2D,wallTex);g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL,true);g.texImage2D(g.TEXTURE_2D,0,g.RGBA,g.RGBA,g.UNSIGNED_BYTE,art);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR);ready=1;draw()}
art.src="image(20261215-104044).webp"
let voice=0,lastTalk=0,frameAt=0,nextBlink=2400
onmessage=e=>{if(e.source===parent&&e.origin===location.origin&&Number.isFinite(e.data?.level)){voice=e.data.level;lastTalk=performance.now()}}
let actors=[]''')
sub('g.useProgram(scene)','''g.useProgram(scene);g.uniform1i(g.getUniformLocation(scene,'wall'),3);g.uniform1f(g.getUniformLocation(scene,'ready'),ready)''')
sub('uniform vec2 turn;', 'uniform vec2 turn;layout(location=3) in vec3 blink;uniform vec3 motion;')
sub('P=m*pos+', '''vec3 q=pos+motion.x*blink;
 q.y+=motion.y*smoothstep(.72,1.25,pos.y);
 float jaw=(1.-smoothstep(.03,.075,abs(pos.x)))*smoothstep(1.29,1.35,pos.y)*(1.-smoothstep(1.38,1.41,pos.y))*smoothstep(-.02,.015,pos.z);
 q.y-=motion.z*.013*jaw;
 P=m*q+''')
sub('let p=actorProgram;g.useProgram(p)','''let p=actorProgram;g.useProgram(p)
 let t=performance.now();if(t>nextBlink+175)nextBlink=t+2650+Math.random()*2400
 g.uniform3f(g.getUniformLocation(p,"motion"),Math.max(0,1-Math.abs(t-nextBlink-80)/80),.005*Math.sin(t*.00165),voice*Math.exp(-Math.max(0,t-lastTalk-45)/90))''')
sub('let images={}', '''let images={}
 const key=(x,y,z)=>[x,y,z].map(n=>Math.round(n*100000)).join()
 const moves=new Map((await (await fetch('blink.json')).json()).map(a=>[key(...a),a.slice(3)]))''')
sub('g.bindVertexArray(null);actors.push','''if(data.length){
 let delta=new Float32Array(data.length/8*3)
 for(let i=0;i<data.length;i+=8){if(data[i+1]<1.4)continue;let d=moves.get(key(data[i],data[i+1],data[i+2]));if(d)delta.set(d,i/8*3)}
 g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer());g.bufferData(g.ARRAY_BUFFER,delta,g.STATIC_DRAW);g.enableVertexAttribArray(3);g.vertexAttribPointer(3,3,g.FLOAT,false,0,0)
 }
 g.bindVertexArray(null);actors.push''')
sub('function step(t){','function step(t){if(!document.hidden&&actors.length&&t-frameAt>(t-lastTalk<250||Math.abs(t-nextBlink)<230?32:97)){frameAt=t;draw()}')
sub('document.querySelector("footer").textContent=String(e)','document.getElementById("loading").textContent=String(e)')
shutil.copy2('roommate.js',out/'roommate.js')
sub('function move(a,b){','''let lastStep=0
function signal(dorm){parent.postMessage({dorm,distance:Math.hypot(eye[0]-.68,eye[2]-1.719)},location.origin)}
for(const type of ['pointerdown','keydown'])addEventListener(type,()=>signal('input'),true)
function move(a,b){''')
sub('4)));draw()', '4)));signal("move");draw()')
sub('mode=i;[eye','mode=i;[eye')
sub('buttons.forEach((b,j)=>b.classList','signal("move");buttons.forEach((b,j)=>b.classList')
sub('then(()=>document.getElementById("loading").remove())','then(()=>{document.getElementById("loading").remove();signal("loaded")})')
(out/'index.html').write_text(s,'utf8')
idx.write_text(backup.read_text('utf8').replace('</body>','<script src="/assets/dorm3d/bridge.js?v=5"></script><script src="/assets/dorm3d/roommate.js?v=5"></script></body>'),'utf8')
import hashlib,re
sw=web/'sw.js'
bak=web.parent/'MIORA-original-sw.js'
if not bak.exists():shutil.copy2(sw,bak)
rev=hashlib.md5(idx.read_bytes()+(out/'bridge.js').read_bytes()+s.encode()+(out/'roommate.js').read_bytes()).hexdigest()
code=bak.read_text('utf8').replace('906a822e5e4eb2dbbfd6aee4546866bd',rev).replace('denylist:[',r'denylist:[/^\/assets\/dorm3d\//,')
sw.write_text('self.skipWaiting();self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));'+code,'utf8')

