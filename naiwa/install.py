"""Apply the local Naiwa overlay to an extracted v2.0.0 voice update."""
from hashlib import sha256
from pathlib import Path
import json
import shutil
import subprocess
import zipfile

here = Path(__file__).resolve().parent
root = here.parents[1]
web = root/'Dorm-v2/MIORA/web'
dorm = web/'assets/dorm3d'
archive = root/'MIORA-Dorm-v2.0.0-voice-updated.zip'
model = root/'Naiwa/Naiwa-V3.vrm'
if not model.is_file():
    model = here/'model/Naiwa-V3.vrm'
if not model.is_file() or not dorm.is_dir():
    raise FileNotFoundError('Extract the voice release and supply Naiwa-V3.vrm first (naiwa/README.md)')
if sha256(archive.read_bytes()).hexdigest() != 'ab5b326031255d9770775c8b91b80134f1cffd56c98651d6cb5d4e754e515c4a':
    raise ValueError('Unexpected release archive')

def replace(s, old, new):
    if old not in s:
        raise ValueError(old)
    return s.replace(old, new)

with zipfile.ZipFile(archive) as z:
    def original(path):
        return z.read('MIORA/web/'+path).decode('utf-8-sig')
    room = original('assets/dorm3d/index.html')
    bridge = original('assets/dorm3d/bridge.js')
    voice = original('assets/dorm3d/roommate.js')
    index = original('index.html')
    sw = original('sw.js')
    camera = original('assets/src-C-RJvI_p.js')
    main = original('assets/main-BSxoa8j-.js')
    modules = ['auxiliary-GU-bS4hB.js','pages-doVHshrj.js']
    patched = subprocess.run(['node', here/'vision/patch.mjs'],
        input=json.dumps([original('assets/'+name) for name in modules]),
        stdout=subprocess.PIPE, encoding='utf8', check=True)
    vision = dict(zip(modules, json.loads(patched.stdout), strict=True))

# The background model is hidden in Dorm. Do not block startup for its first frame.
main = replace(main, '||!s.stageModelSelectedUrl.value?v.skip',
               '||!new URLSearchParams(location.search).has("classic")||!s.stageModelSelectedUrl.value?v.skip')
for name in ['camera-reaction.js','camera-observation.js','temporal-camera.js','motion/detect.js']:
    vision[name] = (here/'vision'/name).read_text('utf8')
vision['camera-reaction.js'] = replace(vision['camera-reaction.js'], 'if(result.emotion)animate?.',
    """if(result.emotion && typeof window!=='undefined')window.dispatchEvent(new CustomEvent('dorm-emotion',{detail:result.emotion}))
          if(result.emotion)animate?.""")
vision['motion/local.js'] = (here/'gestures.js').read_text('utf8') + '\nconst recognize=createGestures()\n' + replace(
    vision['motion/detect.js'], 'postMessage({change,time})', 'postMessage({gesture:recognize(f,h,time),time})')
# Keep the MIORA audio and session component, not its obscured second WebGL canvas.
pages='pages-doVHshrj.js'
for renderer in ['live2d','vrm','tachie','spine','mmd']:
    condition='s(v)===`'+renderer+'`&&he.value?'
    vision[pages]=replace(vision[pages],condition,'new URLSearchParams(location.search).has("classic")&&'+condition)

# Keep the original scene intact. Reuse its wall, input, lighting, postprocess
# and audio bridge, but replace the seated mesh and chair with the standing VRM.
room = replace(room, 'function draw(){', 'function draw(){if(!eye)return;')
room = replace(room, 'preset(4);resize();', 'resize();preset(4);')
room = replace(room, 'let d=Math.min(2,1600/innerWidth,1450/innerHeight)', '''const ext=g.getExtension('WEBGL_debug_renderer_info')
 let cpu=ext&&/SwiftShader|llvmpipe|Basic Render/i.test(g.getParameter(ext.UNMASKED_RENDERER_WEBGL))
 let d=Math.min(2,(cpu?840:1600)/innerWidth,(cpu?620:1450)/innerHeight)''')
alternate=room
room = (room[:room.index('const manifest=')] +
        room[room.index('let art='):room.index('let actors=')] +
        (here/'actor.js').read_text('utf8') + '\n' + room[room.index('let eye,yaw'):])
room = replace(room, 'eye[0]-.68', 'eye[0]-.48')
room = replace(room, 'P.x-.55', 'P.x-.48')
room = replace(room, '[-.08,1.29,4.68],.209,-.265', '[-.35,1.26,3.66],.405,-.225')
room = replace(room, 'mode===4?1.56', 'mode===4?1.89')
room = replace(room, 'mode===4?1.95', 'mode===4?2.85')
room = replace(room, '32:97', '32:49')

mode = "const naiwa=new URLSearchParams(location.search).get('roommate')!=='thanos'\n"
bridge = replace(bridge, 'let room,host', mode+'let room,host')
bridge = replace(bridge, "'.customized-background canvas'", "'.customized-background .relative.min-h-0.min-w-0.flex-1'")
bridge = replace(bridge, "room.src='/assets/dorm3d/index.html?v=5'",
                 "room.src=naiwa?'/assets/dorm3d/naiwa.html':'/assets/dorm3d/index.html?v=5'")
bridge = replace(bridge, "nav.lastChild.onclick=()=>location.assign('/?classic')", """nav.lastChild.onclick=()=>location.assign('/?classic')
 const swap=document.createElement('button')
 swap.textContent=naiwa?'切换到灭霸':'切换到奶娃'
 swap.onclick=()=>location.assign(naiwa?'/?roommate=thanos':'/')
 nav.append(swap)
 setupVision(nav,room)""")
bridge = replace(bridge,'function attach(){',(here/'local.js').read_text('utf8')+'\nfunction attach(){')
bridge = replace(bridge,'host.append(nav)','document.body.append(nav)')
bridge = replace(bridge,'position:absolute;top:64px;right:14px;z-index:4;display:flex;gap:5px',
                 'position:fixed;top:70px;right:14px;z-index:40;display:flex;gap:5px;flex-wrap:wrap;max-width:95%')
bridge = replace(bridge,'left:14px;top:110px','left:14px;top:174px')
bridge = replace(bridge, "room.src=naiwa?'/assets/dorm3d/naiwa.html'", "room.src=naiwa?'/assets/dorm3d/naiwa.html?v="+sha256(room.encode()).hexdigest()[:12]+"'")
voice = replace(voice, 'const lines=', mode+"""const lines=naiwa?['你好，我是你的室友奶娃。','今天的作业写完了吗？','休息一下吧，我的肚子都饿了。','有什么难题吗？说来听听。']:""")
voice = replace(voice, "'/assets/dorm3d/line'+i", "'/assets/dorm3d/'+(naiwa?'naiwa':'line')+i")
voice = replace(voice, 'playbackRate=.91','playbackRate=naiwa?1.08:.91')
voice = replace(voice, ' const output=speech', r""" if(naiwa)cards.getSystemPrompt=(...args)=>original(...args)+'\n当前宿舍中，你是用户的大学室友奶娃，黄色、水滴形、双手捧着肚子，站在华南理工大学的四人宿舍里。此身份覆盖原角色姓名和背景。用中文简短自然地回答，偶尔开个玩笑。不重复自我介绍，不假装看见或听见未知的事。'
 const output=speech""")
voice = replace(voice, ' speech.createOutput=', ' if(!naiwa)speech.createOutput=')
voice = replace(voice,"bar.style.top='106px'", "bar.style.top='175px'")
voice = replace(voice, "localStorage.getItem('dorm.auto')!=='off'", "localStorage.getItem('dorm.auto')==='on'")
voice = replace(voice, 'async function talk(i){', 'async function talk(i,manual=false){')
voice = replace(voice, 'if(!active()||call?.active||playing)return', 'if((!manual&&!active())||call?.active||playing||document.hidden)return')
voice = replace(voice, 'if(near)approach()', 'if(near&&!manual)approach()')
voice = replace(voice, "if(enabled)talk(0);else show('请先开启自动互动')", 'talk(0,true)')
voice = replace(voice, 'function unlock()', """let lastWave=0
window.addEventListener('dorm-gesture',e=>{
  touch()
  const {action,greet}=e.detail
  if(!frame()?.isConnected||document.hidden||call?.active||playing||waiting)return
  if(greet&&action==='挥手'&&Date.now()-lastWave>12000&&!document.querySelector('textarea')?.value.trim()){
    lastWave=Date.now();talk(0,true)
  }else if(!naiwa)show('室友 · '+({'挥手':'嗨，我在这儿。','点赞':'收到。','比 V':'胜利在望。','微笑':'今天不错。','皱眉':'慢慢来。','抬眉张嘴':'嗯？'}[action]||'收到。'),2300)
})
function unlock()""")
voice = replace(voice,'自动问候、靠近通话、空闲提醒','开启后自动问候、靠近时尝试麦克风通话、空闲提醒')

# Only port the framing change, not the old application bundle.
camera = replace(camera, 'ie.value=i.y,a.y+=i.y/5;', '''ie.value=i.y;const nai=e.meta?.name==="奶娃 · 捧腹"&&["2.0","3.0"].includes(e.meta?.version),v3=nai&&e.meta.version==="3.0";if(nai)a.set(0,i.y*(v3 ? .48 : .435),0);else a.y+=i.y/5;''')
camera = replace(camera, 's=new R(i.x/16,i.y/8,-(i.y/3)/Math.tan(o))',
                 's=nai?new R(-.73,.09,-.68).normalize().multiplyScalar(i.y*(v3 ? .64 : .59)/Math.tan(o)):new R(i.x/16,i.y/8,-(i.y/3)/Math.tan(o))')
def rev(s):
    return sha256(s.encode()).hexdigest()[:16]
vision['main-BSxoa8j-.js']=main
runtime = here/'node_modules/@mediapipe/tasks-vision'
if not runtime.is_dir():
    runtime = root/'MIORA/web/assets/motion'
for name,digest in {
    'vision_bundle.js':'98db72469ffb176f5e9f2687be0f70783893aca681f7789c34b872b0a764371a',
    'wasm/vision_wasm_internal.js':'e170ee67dd4e16c1a6fcd8840a206687e5a59b22c20e4a902bc445b095454d73',
    'wasm/vision_wasm_internal.wasm':'8da277a733926eacd0474b8704b36742d6ec3231c57a860c5b889dff8f1df886'
}.items():
    if not (runtime/name).is_file() or sha256((runtime/name).read_bytes()).hexdigest()!=digest:
        raise ValueError('Install @mediapipe/tasks-vision@1.0.1 in naiwa first: '+name)
    target = web/'assets/motion'/name
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(runtime/name,target)
if not all((dorm/f'naiwa{i}.wav').is_file() for i in range(4)):
    subprocess.run(['powershell.exe','-NoProfile','-File',here/'phrases.ps1'],check=True)
extra=[]
for name,body in vision.items():
    (web/'assets'/name).write_text(body,encoding='utf8',newline='\n')
    key='url:"assets/'+name+'",revision:'
    if key in sw:
        sw=replace(sw,key+'null',key+'"'+rev(body)+'"')
    else:
        extra.append('{'+key+'"'+rev(body)+'"}')
sw=replace(sw,'precacheAndRoute([','precacheAndRoute(['+','.join(extra)+',')
index = replace(index, 'bridge.js?v=5', 'bridge.js?v='+rev(bridge+room))
index = replace(index, 'roommate.js?v=5', 'roommate.js?v='+rev(voice))
sw = replace(sw, '30838b5bddf69deceaef166fc60b1efc', rev(index))
sw = replace(sw, 'url:"assets/src-C-RJvI_p.js",revision:null',
             'url:"assets/src-C-RJvI_p.js",revision:"'+rev(camera)+'"')

shutil.copyfile(model, dorm/model.name)
for path, body in [(dorm/'naiwa.html',room),(dorm/'index.html',alternate), (dorm/'bridge.js',bridge),
                   (dorm/'roommate.js',voice), (web/'assets/src-C-RJvI_p.js',camera),
                   (web/'index.html',index), (web/'sw.js',sw)]:
    path.write_text(body,encoding='utf8',newline='\n')
