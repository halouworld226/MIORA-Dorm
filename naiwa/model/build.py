"""Convert this specific Naiwa GLB into a self-contained MIORA avatar. Requires NumPy."""
import hashlib
import json
import struct
from pathlib import Path
import numpy as np

BASE = Path(__file__).resolve().parent
SOURCE = "https://github.com/yandnan933-tech/-"
raw = (BASE / "source/naiwa_douyin_three_actions.glb").read_bytes()
if hashlib.sha256(raw).hexdigest() != "d08dc810f6b86182f580a91a5634399d48c591be625bfafa004f85534daa27b4":
    raise ValueError("Expected the original 17-joint Naiwa GLB. Remap before using a new revision.")
end = 20 + struct.unpack_from("<I", raw, 12)[0]
src = json.loads(raw[20:end])
nodes = src['nodes']
skin = src['skins'][0]
unit = 0.302
ground = 0.017

def read(i):
    a = src['accessors'][i]
    v = src['bufferViews'][a['bufferView']]
    assert not v.get('byteStride')
    cols = {'SCALAR':1, 'VEC2':2, 'VEC3':3, 'VEC4':4, 'MAT4':16}[a['type']]
    return np.frombuffer(raw, {5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],
                         a['count']*cols, end+8+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,cols)

def primitive(idx):
    p = src['meshes'][nodes[idx]['mesh']]['primitives'][0]
    a = {k:read(v) for k,v in p['attributes'].items()}
    return a,read(p['indices']).ravel(),p['material']

bind = np.linalg.inv(read(skin['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1))
orig = dict(zip(skin['joints'],bind))
def local(i):
    o = nodes[i]
    x,y,z,w = o.get('rotation',[0,0,0,1])
    cross = np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    m = np.eye(4)
    m[:3,:3] = (np.eye(3)+2*w*cross+2*cross@cross)*o.get('scale',[1,1,1])
    m[:3,3] = o.get('translation',[0,0,0])
    return m

def arm_rot(s):
    # Bake the hanging arm back to a raised rest pose. Preserve outward bow around the belly.
    t = s*np.deg2rad(77)
    c,d = np.cos(t),np.sin(t)
    return np.array([[c,-d,0],[d,c,0],[0,0,1]])

def arm_point(v,s):
    pivot = np.array([s*.76,3.34,-.02])
    return (v-pivot)@arm_rot(s).T+pivot

# A clean, translation-only skeleton. The source labels L/R by screen side.
bones = {}
def bone(name, parent, p):
    bones[name] = parent, np.asarray(p,dtype=float)
bone('hips',None,[0,1.28,-.02])
bone('spine','hips',[0,1.68,0])
bone('chest','spine',[0,2.45,0])
bone('upperChest','chest',[0,3.02,0])
bone('neck','upperChest',[0,3.28,0])
bone('head','neck',[0,3.5,0])
old = {51:'hips',38:'spine',23:'head'}
for side,s,arms,legs in [('left',1,[33,32,31,30],[50,49,48]),('right',-1,[28,27,26,25],[44,43,42])]:
    parent = side+'Shoulder'
    bone(parent,'upperChest',[.48*s,3.3,0])
    for key,n in zip(['UpperArm','LowerArm','Hand'],arms):
        name = side+key
        bone(name,parent,arm_point(orig[n][:3,3],s))
        old[n] = parent = name
    old[arms[-1]] = side+'Hand'
    parent = 'hips'
    for key,n in zip(['UpperLeg','LowerLeg','Foot'],legs):
        name = side+key
        bone(name,parent,orig[n][:3,3])
        old[n] = parent = name
    bone(side+'Toes',parent,[.54*s,.09,.51])

pieces = []
def add(name,v,n,idx,mat,joint,morphs=None):
    if isinstance(joint,str):
        joints = np.zeros((len(v),4),dtype='u2')
        joints[:,0] = list(bones).index(joint)
        weights = np.zeros_like(joints,dtype=float)
        weights[:,0] = 1
    else:
        joints,weights = joint
    pieces.append((name,v,n,idx,mat,joints,weights,morphs or {}))

def smooth(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)

def weights_for(v):
    # Smooth vertical transitions; mouth and its supporting surface must share the same head transform.
    y=v[:,1]
    cuts=[('hips','spine',1.24,1.9),('spine','chest',2.04,2.9),
          ('chest','upperChest',2.9,3.38),('upperChest','head',3.38,3.96)]
    j=np.zeros((len(v),4),dtype='u2')
    w=np.zeros_like(j,dtype=float)
    w[:,0]=1
    for a,b,lo,hi in cuts:
        m=y>=lo
        j[m,:2]=[list(bones).index(a),list(bones).index(b)]
        f=smooth((y[m]-lo)/(hi-lo))
        w[m,0]=1-f
        w[m,1]=f
    return j,w

for i in [52,53,55]:
    a,idx,mat=primitive(i)
    v,n=a['POSITION'].astype(float),a['NORMAL'].astype(float)
    j=np.array([list(bones).index(old[k]) for k in skin['joints']])[a['JOINTS_0']]
    w=a['WEIGHTS_0'].copy()
    if i in (52,53):
        sign=1 if i==53 else -1
        v=arm_point(v,sign)
        n=n@arm_rot(sign).T
        j[j==list(bones).index('spine')]=list(bones).index(('left' if sign>0 else 'right')+'Shoulder')
    else:
        # The source abruptly switched from left to right thigh across the bottom
        # of the abdomen. Fade both legs into the pelvis before they meet.
        torso=j[:,0]<=list(bones).index('head')
        leg=(~torso)&(v[:,1]>.76)
        w[leg,0]=1-smooth((v[leg,1]-.76)/.48)
        j[leg,1]=list(bones).index('hips')
        w[leg,1]=1-w[leg,0]
        j[torso],w[torso]=weights_for(v[torso])
        body=v
        body_idx=idx.reshape(-1,3)
        body_normals=n
    add(nodes[i]['name'],v,n,idx,mat,(j,w))

def belly():
    # Resample the source patch as a regular oval on the actual torso triangles.
    # Keep the rim close to the body even at an oblique camera angle.
    step=96
    angle=np.tile(np.arange(step)*2*np.pi/step,24)
    radius=np.repeat(np.arange(1,25)/24,step)
    xy=np.column_stack([np.r_[0,.793*radius*np.cos(angle)],np.r_[2.37,2.37+.905*radius*np.sin(angle)]])
    v=np.zeros((len(xy),3))
    n=np.zeros_like(v)
    for tri in body_idx:
        p=body[tri]
        if p[:,2].min()<.58 or p[:,1].min()>3.28 or p[:,1].max()<1.46:
            continue
        m=np.where((xy[:,0]>=p[:,0].min())&(xy[:,0]<=p[:,0].max())&
                   (xy[:,1]>=p[:,1].min())&(xy[:,1]<=p[:,1].max()))[0]
        if not len(m):
            continue
        abc=np.c_[xy[m],np.ones(len(m))]@np.linalg.inv(np.c_[p[:,:2],np.ones(3)])
        inside=abc.min(1)>-1e-7
        v[m[inside]]=abc[inside]@p
        n[m[inside]]=abc[inside]@body_normals[tri]
    assert np.all(v[:,2]>.6)
    n/=np.linalg.norm(n,axis=1)[:,None]
    v[:,2]+=.013+.025*(1-np.r_[0,radius]**2)
    idx=[]
    for k in range(len(radius)):
        a=k+1
        b=a+1 if a%step else a+1-step
        if k<step:
            idx.extend([0,a,b])
        else:
            idx.extend([a-step,a,b,a-step,b,b-step])
    add('Naiwa_BellyPatch',v,n,np.array(idx),9,weights_for(v))
belly()

# Keep fingers and toes as rigid geometry, not unskinned scene attachments.
for i,parent in [(24,25),(29,30)]+[(k,42 if k<45 else 48) for k in (39,40,41,45,46,47)]:
    a,idx,mat=primitive(i)
    m=orig[parent]@local(i)
    v=a['POSITION']@m[:3,:3].T+m[:3,3]
    n=a['NORMAL']@m[:3,:3].T
    if i in (24,29):
        sign=1 if i==29 else -1
        v=arm_point(v,sign)
        n=n@arm_rot(sign).T
    add(nodes[i]['name'],v,n,idx,mat,old[parent])

# Eyes: gaze acts only on pupils and catchlights. Blink compresses the entire eye into an arc.
for s,eye,aim,pupil,shine in [(1,20,18,17,16),(-1,19,15,14,13)]:
    center=(orig[23]@local(eye))[:3,3]
    for i in (eye,pupil,shine):
        a,idx,mat=primitive(i)
        m=orig[23]@(local(eye) if i==eye else local(aim)@local(i))
        v=a['POSITION']@m[:3,:3].T+m[:3,3]
        n=a['NORMAL']@m[:3,:3].T
        if i==shine:
            v=(v-m[:3,3])*2.25+m[:3,3]+[-.004,.002,.008]
        x,y,z=(v-center).T
        blink=np.zeros_like(v)
        blink[:,1]=.028-1.08*x*x-(.965 if i==eye else .89)*y
        blink[:,2]=-.09*z if i!=shine else -.24*z
        blink[:,0]=.5*x if i==pupil else 0
        morph={'blink':blink,'blinkLeft' if s==1 else 'blinkRight':blink}
        for key,squash,slope,lift in [('happy',.19,-.04,.014),('angry',.43,.42,-.025),
                                     ('sad',.23,-.28,-.01),('think',.24 if s==1 else .06,-.12,.06*s),
                                     ('surprised',-.14,0,.045)]:
            delta=np.zeros_like(v)
            delta[:,1]=-squash*y+slope*s*x+lift
            morph[key]=delta
        if i!=eye:
            for key,dx,dy in [('lookLeft',.054,0),('lookRight',-.054,0),('lookUp',0,.048),('lookDown',0,-.048)]:
                morph[key]=np.tile([dx,dy,-.004],(len(v),1))
        add(nodes[i]['name'],v,n,idx,mat,'head',morph)

# Thin curved mouth layers: dark opening, upper teeth, and a warm lower tongue.
# Each target is an absolute shape converted to a glTF displacement from the neutral line.
def mouth(layer,mat):
    cols,rows=49,9
    u,t=np.meshgrid(np.linspace(-1,1,cols),np.linspace(0,1,rows))
    u,t=u.flatten(),t.flatten()
    k=np.arange((rows-1)*cols)
    k=k[k%cols!=cols-1]
    idx=np.stack([k,k+1,k+cols,k+1,k+cols+1,k+cols],1).ravel()
    def form(width,height,curve=0,tilt=0,drop=0):
        q=u*[1,.80,.66][layer]
        arc=np.maximum(0,1-q*q)**.68
        x=width*q
        if layer==0:
            h=2*t-1
        elif layer==1:
            h=.75-.25*(1-u*u)+.38*t*(1-u*u)
        else:
            h=-.80+.61*(1-u*u)*t
        y=4.25+curve*q*q+tilt*q+height*h*arc-drop
        z=.774-.62*x*x-.77*(y-4.39)**2
        if layer:
            z+=.012 if height>.045 else -.002
        return np.stack([x,y,z],1)
    v=form(.253,.017,.009)
    shapes={'aa':(.30,.236,.032,0,.055),'ih':(.37,.087,.05,0,.01),
            'ou':(.142,.141,0,0,.032),'ee':(.345,.134,.028,0,.028),
            'oh':(.219,.21,0,0,.043),'happy':(.35,.106,.138,0,.038),
            'angry':(.261,.03,-.083,0,0),'sad':(.227,.024,-.11,0,.019),
            'think':(.18,.018,-.014,.047,.012),'surprised':(.138,.142,0,0,.033)}
    add(['Mouth','Teeth','Tongue'][layer],v,np.tile([0,0,1.],(len(v),1)),idx,mat,'head',
        {k:form(*a)-v for k,a in shapes.items()})
for layer in range(3):
    mouth(layer,layer)

def export(filename='Naiwa.vrm', shades=None, version='2.0'):
    data=bytearray()
    doc={'asset':{'version':'2.0','generator':'Naiwa MIORA adapter'},
         'scene':0,'scenes':[{'nodes':[0]}],'nodes':[],'meshes':[],'skins':[],
         'materials':[],'accessors':[],'bufferViews':[]}
    def write(values,kind,ctype=5126):
        a=np.array(values,dtype={5126:'<f4',5123:'<u2'}[ctype])
        assert np.isfinite(a).all()
        data.extend(bytes(-len(data)%4))
        vi=len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer':0,'byteOffset':len(data),'byteLength':a.nbytes})
        if kind!='MAT4':
            doc['bufferViews'][-1]['target']=34963 if kind=='SCALAR' else 34962
        data.extend(a.tobytes())
        desc={'bufferView':vi,'componentType':ctype,'count':len(a),'type':kind}
        if kind=='VEC3':
            desc.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        doc['accessors'].append(desc)
        return len(doc['accessors'])-1
    colors=[[.032,.009,.013],[1,.91,.74],[.92,.13,.12],[1,.606,.05],[1,1,.95],
            [.005,.005,.003],[.28,.64,.14],[.14,.074,.021],[.048,.028,.014],[1,.775,.375]]
    if shades is not None:
        colors=[[1,1,1]]*10
    for i,color in enumerate(colors):
        doc['materials'].append({'name':src['materials'][i]['name'],'doubleSided':True,
            'pbrMetallicRoughness':{'baseColorFactor':color+[1],'roughnessFactor':.82,'metallicFactor':0},
            'emissiveFactor':(np.array(color)*(.45 if i==4 else .08)).tolist()})
    def point(v):
        return (v-[0,ground,0])*unit
    ids={}
    ib=[]
    for name,(parent,p) in bones.items():
        ids[name]=len(doc['nodes'])
        d=point(p)
        delta=d if not parent else d-point(bones[parent][1])
        if parent:
            doc['nodes'][ids[parent]].setdefault('children',[]).append(ids[name])
        doc['nodes'].append({'name':name,'translation':delta.tolist()})
        inv=np.eye(4)
        inv[3,:3]=-d
        ib.append(inv.ravel())
    doc['skins'].append({'joints':list(ids.values()),'skeleton':0,'inverseBindMatrices':write(ib,'MAT4')})
    preset={'neutral':{}}
    for part,(name,v,n,idx,mat,j,w,morph) in enumerate(pieces):
        assert len(v)<65535 and idx.max()<len(v) and np.allclose(w.sum(1),1)
        j=np.where(w>0,j,0)
        attr={'POSITION':write(point(v),'VEC3'),'NORMAL':write(n,'VEC3'),
              'JOINTS_0':write(j,'VEC4',5123),'WEIGHTS_0':write(w,'VEC4')}
        if shades is not None:
            attr['COLOR_0']=write(shades[part],'VEC3')
        prim={'attributes':attr,'indices':write(idx,'SCALAR',5123),'material':mat}
        node=len(doc['nodes'])
        mesh={'name':name,'primitives':[prim]}
        if morph:
            mesh['extras']={'targetNames':list(morph)}
            mesh['weights']=[0]*len(morph)
            for k,(key,delta) in enumerate(morph.items()):
                prim.setdefault('targets',[]).append({'POSITION':write(delta*unit,'VEC3')})
                preset.setdefault(key,{'isBinary':False,'morphTargetBinds':[]})['morphTargetBinds'].append(
                    {'node':node,'index':k,'weight':1})
        doc['scenes'][0]['nodes'].append(node)
        doc['nodes'].append({'name':name,'mesh':len(doc['meshes']),'skin':0})
        doc['meshes'].append(mesh)
    custom={'think':preset.pop('think')}
    meta={'name':'奶娃 · Naiwa','version':'1.0','authors':['yandnan933-tech (source project)'],
          'references':[SOURCE],'copyrightInformation':'Original assets belong to their respective authors.',
          'licenseUrl':'https://vrm.dev/licenses/1.0/','avatarPermission':'onlyAuthor',
          'commercialUsage':'personalNonProfit','allowRedistribution':False,'modification':'prohibited',
          'creditNotation':'required','otherLicenseUrl':SOURCE}
    look={'type':'expression','offsetFromHeadBone':[0,.34,.17]}
    for axis in ['HorizontalInner','HorizontalOuter','VerticalDown','VerticalUp']:
        look['rangeMap'+axis]={'inputMaxValue':35,'outputScale':1}
    doc['extensionsUsed']=['VRMC_vrm']
    if shades is not None:
        doc['extensionsUsed'].append('KHR_materials_unlit')
        for m in doc['materials']:
            m['extensions']={'KHR_materials_unlit':{}}
            m.pop('emissiveFactor')
        meta.update(name='奶娃 · 捧腹',version=version)
        look['offsetFromHeadBone']=[0,.17,.13]
    doc['extensions']={'VRMC_vrm':{'specVersion':'1.0','meta':meta,'lookAt':look,
        'humanoid':{'humanBones':{k:{'node':i} for k,i in ids.items()}},
        'expressions':{'preset':preset,'custom':custom}}}
    doc['buffers']=[{'byteLength':len(data)}]
    data.extend(bytes(-len(data)%4))
    head=json.dumps(doc,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    head+=b' '*(-len(head)%4)
    result=struct.pack('<4s4I',b'glTF',2,28+len(head)+len(data),len(head),0x4e4f534a)
    result+=head+struct.pack('<I4s',len(data),b'BIN\0')+data
    (BASE/filename).write_bytes(result)
    print(filename,len(result),'bytes,',len(ids),'human bones,',len(preset)+len(custom),'expressions')
if __name__=='__main__':
    export()
