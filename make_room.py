from pathlib import Path
from PIL import Image
import json
out=Path('../room-local')
Image.new('RGB',(2,2),'white').save(out/'white.png')
page=Path('MIORA-Dorm.html').read_text('utf-8-sig')
a=Path('actor.txt').read_text('utf-8-sig')
a=a.replace('let actors=[]','let actors=[]')
a=a.replace(' draw()\n}', ''' let cs=parts.Chair_3,arr=[]
 for(let i=0;i<cs.length;i+=7){
 let x=cs[i]-.877,y=cs[i+1],z=cs[i+2]-1.719
 arr.push(-z*1.47,y,x*1.09,0,1,0,0,0)
 }
 let vao=g.createVertexArray();g.bindVertexArray(vao);g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer());g.bufferData(g.ARRAY_BUFFER,new Float32Array(arr),g.STATIC_DRAW)
 for(let i=0;i<3;i++){g.enableVertexAttribArray(i);g.vertexAttribPointer(i,i==2?2:3,g.FLOAT,false,32,12*i)}
 g.bindVertexArray(null);actors.push([vao,arr.length/8,images["white.png"],[.055,.11,.155],.025])
 draw()
}''')
page=page.replace('let all=[],ends=[]','let all=[],ends=[]').replace('ends.push(all.length/7)','if(name==="Chair_3")continue;ends.push(all.length/7)')
page=page.replace('let eye,yaw', 'const manifest='+ (out/'manifest.json').read_text()+';\n'+a+'\nlet eye,yaw')
page=page.replace('g.bindFramebuffer(g.FRAMEBUFFER,null);g.disable','drawActor(s,c,h,v,f,aspect);g.bindFramebuffer(g.FRAMEBUFFER,null);g.disable')
page=page.replace('preset(0);resize();','preset(4);resize();loadActor().catch(e=>document.querySelector("footer").textContent=String(e));')
page=page.replace('[[0,1.44,5.36]','[[0,1.44,5.36]').replace(',-pi/2]][i]',',-pi/2],[[-.43,1.36,3.19],.647,-.278]][i]')
page=page.replace('button id="light"','button>室友</button><button id="light"').replace('if(i===4)','if(i===5)').replace("'1234'","'12345'").replace('mode===1?1.24:1.49','mode===4?1.56:mode===1?1.24:1.49')
page=page.replace('if(a||b)move(a*d,b*d);','''if(a||b)move(a*d,b*d);
 if(mode!==3){aim=Math.atan2(eye[0]-.68,eye[2]-1.719);if(Math.abs(aim-angle)>.0005){angle+=(aim-angle)*(1-Math.exp(-d*5.3));draw()}}''')
page=page.replace('eye[0]=limit(x,-.49,.49);eye[2]=limit(z,.26,5.44);','eye[2]=limit(z,.26,5.44);eye[0]=limit(x,-.49,.49-.68*Math.exp(-Math.pow((eye[2]-1.719)/.76,4)));')
page=page.replace('if(y<.01){','if(y<.01){col*=1.-.39*exp(-4.*(pow(abs(P.x-.55),2.)+pow(abs(P.z-1.72),2.)));')
page=page.replace('四人宿舍','四人宿舍 · 室友版').replace('let q=id===3?.133:0','let q=id===3?.133:0')
page=page.replace('aspect*1.26','aspect*(mode===4?1.44:1.26)')
assert '[[-.43' in page and 'parts.Chair_3' in page
page=page.replace('if(i===5)','if(i===5)').replace('let cs=parts','let cs=parts').replace('[[.41,1.41,1.83]','[[.04,1.41,3.87]').replace('if(y<.01){col','if(y<.01){col')
page=page.replace('<canvas>', '<canvas>').replace('<header>', '<div id="loading" style="position:absolute;top:47%;left:50%;transform:translateX(-50%);background:#102029da;padding:12px 18px;border-radius:20px">正在载入室友模型…</div><header>').replace('loadActor().catch','loadActor().then(()=>document.getElementById("loading").remove()).catch')
(out/'index.html').write_text(page,encoding='utf8')
