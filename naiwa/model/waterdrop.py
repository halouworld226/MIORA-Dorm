"""Continuous, symmetric waterdrop avatar. Dimensions in reference image units."""
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.sparse import coo_matrix
from skimage.measure import marching_cubes
import fast_simplification
import json
import numpy as np
from scipy.interpolate import CubicSpline
import build as b

pose=json.loads((b.BASE/'Naiwa-V2-pose.json').read_text())
mouth=b.pieces[-3:]
b.pieces.clear()
b.ground=0
b.unit=.00221
shades=[]
def xyz(q):
    return (np.asarray(q)-[0,755,0])*[1,-1,1]

def joint(k,p):
    b.bones[k]=(b.bones[k][0],xyz(p))
for k,y in zip(['hips','spine','chest','upperChest','neck','head'],[527,464,368,285,219,191]):
    joint(k,[0,y,0])
for side,s in [('left',1),('right',-1)]:
    for k,x,y,z in [('Shoulder',60,276,0),('UpperArm',102,286,0),('LowerArm',215,288,22),
                    ('Hand',344,294,40),('UpperLeg',65,521,0),('LowerLeg',76,620,3),
                    ('Foot',82,709,0),('Toes',110,738,93)]:
        joint(side+k,[s*x,y,z])

def norm(v):
    return v/np.maximum(1.e-10,np.linalg.norm(v,axis=-1,keepdims=True))

def mix(t,keys,levels):
    js=np.zeros((len(t),4),int)
    w=np.zeros_like(js,float)
    pos=np.interp(t,levels,np.arange(len(keys)))
    i=np.minimum(pos.astype(int),len(keys)-2)
    f=b.smooth(pos-i)
    ids=np.array([list(b.bones).index(k) for k in keys])
    js[:,:2]=np.stack([ids[i],ids[i+1]],1)
    w[:,:2]=np.stack([1-f,f],1)
    return js,w

def torso(y):
    return mix(y,['head','upperChest','chest','spine','hips'],[168,279,365,464,533])

def emit(name,p,n,idx,rig,color,mat=3,expr=None):
    j,w=mix(np.zeros(len(p)),[rig,rig],[0,1]) if isinstance(rig,str) else rig
    # One affine blend per vertex lets the palms stay on the curved belly at idle.
    matrices=np.array([np.linalg.inv(np.array(pose.get(k,np.eye(4))).reshape(4,4).T) for k in b.bones])
    inv=np.linalg.inv(np.sum(matrices[j]*w[:,:,None,None],axis=1))
    rot=inv[:,:3,:3]
    def rotate(d):
        return np.einsum('nij,nj->ni',rot,d*[1,-1,1])
    v=rotate(p-[0,755,0])+inv[:,:3,3]/b.unit
    b.add(name,v,norm(rotate(n)),idx,mat,(j,w),{k:rotate(d) for k,d in (expr or {}).items()})
    shades.append(np.where(color<=.04045,color/12.92,((color+.055)/1.055)**2.4))

def grid(p,closed=True):
    h,w,_=p.shape
    a=np.arange((h-1)*w)
    if not closed:a=a[a%w!=w-1]
    c=a+1-(a%w==w-1)*w
    idx=np.stack([a,c,c+w,a,c+w,a+w],1).ravel()
    dx=np.roll(p,-1,1)-np.roll(p,1,1) if closed else np.gradient(p,axis=1)
    n=norm(np.cross(dx,np.gradient(p,axis=0)))
    return p.reshape(-1,3),n.reshape(-1,3),idx

# Spline the squared radii. Both ends close with rounded poles. The anterior
# profile is the actual face: no extra "beak" or floating mouth plane.
profile=np.array([
 [64,0,0,33],[72,35,35,33],[90,58,58,34],[110,71,72,35],
 [135,79,81,35],[156,81,84,25],[182,83,86,3],[205,89,91,-11],
 [235,100,104,-16],[275,117,121,-11],[320,137,144,-4],
 [374,155,162,-1],[427,164,168,-3],[475,158,161,-2],
 [519,135,141,-1],[550,98,103,0],[567,53,56,0],[573,0,0,0]],float)
profile[:,1:3]**=2
section=CubicSpline(profile[:,0],profile[:,1:])
def radii(y):
    rr,dd,z=np.moveaxis(section(np.clip(y,64,573)),-1,0)
    return np.sqrt(np.maximum(0,rr)),np.sqrt(np.maximum(0,dd)),z

def face(x,y):
    r,d,c=radii(y)
    return c+d*np.sqrt(np.maximum(0,1-(x/r)**2))

def union(a,b,k):
    return np.minimum(a,b)-np.maximum(k-np.abs(a-b),0)**2/(4*k)

def envelope(x,y,z):
    r,d,c=radii(y)
    return np.sqrt(x*x+((z-c)*(r+1)/(d+1))**2)-r

def socket(x,y,z):
    # Recess the eye rim into a symmetric tangent plane instead of stretching
    # the iris along the brow. The surface returns smoothly outside the socket.
    h=.50*(x-35)+.866*(z-93-.42*(y-103))
    u=.866*(x-35)-.50*(z-93-.42*(y-103))
    t=np.sqrt(u*u+(y-103)**2)
    return h+1., b.smooth((39-t)/20)*b.smooth((z-35)/44)

def sweep(x,y,z,controls):
    # Tangent-continuous tapered capsules along a cubic centerline.
    if x.ndim==3:
        coords=np.array(controls)
        margin=coords[:,3].max()+(54 if len(controls)==8 else 25)
        roi=[]
        for axis,arr in enumerate((x,y,z)):
            if arr.size>arr.shape[axis]:
                roi.append(slice(None))
            else:
                lo,hi=arr.ravel().searchsorted([coords[:,axis].min()-margin,coords[:,axis].max()+margin])
                roi.append(slice(lo,hi))
        roi=tuple(roi)
        out=np.full(np.broadcast_shapes(x.shape,y.shape,z.shape),999.,dtype='f')
        positions=[np.broadcast_to(arr,out.shape)[roi] for arr in (x,y,z)]
        out[roi]=sweep(*(arr.ravel() for arr in positions),controls).reshape(out[roi].shape)
        return out
    path=CubicSpline(np.arange(len(controls)),controls)
    d=999.
    prev=np.array(controls[0],float)
    for nxt in path(np.linspace(0,len(controls)-1,3*len(controls))[1:]):
        dx,dy,dz,dr=nxt-prev
        px,py,pz,r=prev
        a,b_,c=x-px,y-py,z-pz
        l2=dx*dx+dy*dy+dz*dz
        t=(a*dx+b_*dy+c*dz)/l2
        # Account for the taper when finding the closest point on the sweep.
        radial=np.sqrt((a-t*dx)**2+(b_-t*dy)**2+(c-t*dz)**2)
        t=np.clip(t+dr*radial/np.sqrt(l2*max(.01,l2-dr*dr)),0,1)
        d=np.minimum(d,np.sqrt((a-t*dx)**2+(b_-t*dy)**2+(c-t*dz)**2)-r-dr*t)
        prev=nxt
    return d

def sleeve(x,y,z,body):
    arm=sweep(x,y,z,[[66,254,0,30],[90,272,6,34],[111,304,22,41],
                     [121,335,44,40],[119,353,78,38],[109,369,112,36],
                     [101,382,140,32],[86,389,155,28]])
    # Local curved palm coordinates. Finger pads wrap around the abdomen instead
    # of intersecting the belly when the finger tips turn towards the midline.
    depth=body
    palm=np.sqrt((1.22*(x-70))**2+(.94*(y-391+.23*(x-70)))**2+
                 (1.45*(depth-16))**2)-27
    hand=palm
    for cy,tip,bend,rad in [(385,17,4,7.1),(403,18,3,7.35),(421,28,1,6.9)]:
        finger=sweep(x,y,depth,[[65,cy-9,16,9.5],[49,cy-5,15.5,8.3],
                                 [tip+11,cy+1,13.8,rad+.7],[tip,cy+bend,12.5,rad]])
        hand=union(hand,finger,2.5)
    thumb=sweep(x,y,depth,[[71,386,18,11],[62,375,19,10.3],
                           [51,365,16,8.5],[38,361,13,7.4]])
    hand=union(hand,thumb,5)
    arm=union(arm,hand,17)
    # Keep a real air gap beneath forearm and palm. Blend to the shoulder only
    # at the root of the upper arm, not at points of near-contact.
    free=b.smooth((z+.22*(y-280)-27)/44)
    clipped=-union(-arm,depth-4.2,10)
    arm=arm+(clipped-arm)*free
    return arm,1+51*(1-b.smooth((z+.16*(y-265)-6)/53))

def lower(x,y,z):
    leg=sweep(x,y,z,[[64,514,-2,54],[71,559,-2,53],[78,600,-2,47],
                     [82,640,-10,34],[83,684,-21,18],[82,711,-22,14]])
    foot=sweep(x,(y-726)*1.48,z,[[80,0,-39,22],[84,-5,-13,27],
                              [99,-1,24,31],[114,1,53,33]])
    for k in [-1,0,1]:
        toe=sweep(x,(y-731)*.85,z,[[112+18*k,0,50-9*k,13.6],
                    [116+19*k,1,69-10*k,12.1],[118+20*k,3,82-11*k,10.7]])
        foot=union(foot,toe,3)
    return -union(-union(leg,foot,13),748-y,5)

def smooth_mesh(p,f):
    edges=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
    mat=coo_matrix((np.ones(len(edges)),edges.T),shape=(len(p),len(p))).tocsr()
    mat=mat+mat.T
    count=np.maximum(1,np.asarray(mat.sum(axis=1)))
    for coeff in [.48,.48,.45,-.38,.44,-.37]:
        p+=coeff*(mat@p/count-p)
    a,c,d=p[f].transpose(1,0,2)
    normals=np.cross(c-a,d-a)
    if np.sum(a*normals)<0:
        normals*=-1
        f=f[:,::-1]
    n=np.zeros_like(p)
    for i in range(3):
        np.add.at(n,f[:,i],normals)
    return p,norm(n),f

def geometry():
    # Build half the distance volume and reflect it for identical left/right limbs.
    h=1.7
    x=np.arange(125,dtype='f')[:,None,None]*h
    y=48+np.arange(422,dtype='f')[None,:,None]*h
    z=-185+np.arange(239,dtype='f')[None,None,:]*h
    field=envelope(x,y,z).astype('f')
    patch=np.s_[:50,:62,130:]
    eye,mask=socket(x[:50],y[:,:62],z[:,:,130:])
    field[patch]+=np.maximum(eye-field[patch],0)*mask
    arm_slice=np.s_[:,68:246,43:]
    arm,k=sleeve(x,y[:,68:246],z[:,:,43:],field[arm_slice])
    field[arm_slice]=union(field[arm_slice],arm,k)
    field[:,247:,57:178]=union(field[:,247:,57:178],lower(x,y[:,247:],z[:,:,57:178]),14)
    field=np.concatenate([field[:0:-1],field])
    origin=np.array([-124*h,48,-185])
    p,f,_,_=marching_cubes(field,0,allow_degenerate=False)
    p=p*h+origin
    p,f=fast_simplification.simplify(p,f,target_count=112000,agg=5)
    p,n,f=smooth_mesh(p,f)
    # Local occlusion from the actual solid angle around the skin.
    ao=np.ones(len(p))
    for width,strength in [(7,.45),(22,.4),(47,.19)]:
        vol=gaussian_filter((field[::2,::2,::2]<0).astype('f'),width/(2*h))
        occ=map_coordinates(vol,((p+width*.42*n-origin)/(2*h)).T,order=1)
        ao-=strength*np.clip((occ-.327)*1.7,0,1)
    return p,n,f,ao

def paint(n,base,occlusion=1):
    base=np.broadcast_to(base,n.shape)
    light=np.clip(.55+.45*(n@norm(np.array([.55,-.8,.26]))),0,1)[:,None]
    gradient=np.array([.67,.42,.23])+light*[.38,.65,.97]
    highlight=np.maximum(light-.69,0)**2*[4,30,325]
    return np.clip((base*gradient+highlight)*np.broadcast_to(occlusion,len(n))[:,None]/255,0,1)

def add_skin():
    p,n,f,ao=geometry()
    x,y,z=p.T
    a=np.abs(x)
    r,d,c=radii(y)
    arm_area=(y>212)&(y<452)&(z>-65)
    depth=envelope(a,y,z)
    isarm=np.zeros(len(p))
    idx=np.where(arm_area)[0]
    arm,k=sleeve(a[idx],y[idx],z[idx],depth[idx])
    isarm[idx]=b.smooth(.5+(depth[idx]-arm)/np.maximum(k,5))
    # Colour the belly on the surface itself, so no layer can break through it.
    angle=np.arctan2(a,z-c)
    patch=np.sqrt(((y-365)/110)**2+(angle/1.08)**2)
    cream=(1-b.smooth((patch-.97)/.06))*(1-isarm)
    base=np.array([246.,202.,69.])+cream[:,None]*[-20,-4,76]
    hand=isarm*(1-b.smooth((a-48)/47))*b.smooth((z-115)/29)
    shade=hand[:,None]
    base=base*(1-shade)+shade*[100,77,34]
    lower_color=b.smooth((y-636)/95)[:,None]
    base=base*(1-lower_color)+lower_color*[121,88,31]
    toe=b.smooth((z-35)/56)*b.smooth((y-678)/40)
    base-=toe[:,None]*[62,42,16]
    ao*=1-.21*np.exp(-((y-558)/63)**2)*b.smooth((y-514)/43)
    ao*=1-.085*np.exp(-((y-112)/19)**2-((a-38)/23)**2)*(z>0)
    color=paint(n,base,ao)
    j,w=torso(y)
    for side,sign in [('left',1),('right',-1)]:
        leg=(x*sign>0)&(y>518)
        j[leg],w[leg]=mix(y[leg],['hips',side+'UpperLeg',side+'LowerLeg',side+'Foot'],
                           [518,579,665,716])
        # Contact constraint: a held hand follows the skin immediately under it.
        # A small arm contribution keeps idle breathing without sweeping through the abdomen.
        limb=(x*sign>0)&(isarm>0)
        t=z[limb]
        armj,armw=mix(t,[side+'UpperArm',side+'LowerArm',side+'Hand'],[22,100,164])
        influence=(isarm[limb]*(.03+.21*(1-b.smooth((t-20)/100))))[:,None]
        w[limb,:2]*=1-influence
        w[limb,2:]=armw[:,:2]*influence
        j[limb,2:]=armj[:,:2]
    emit('Waterdrop',p,n,f.ravel(),(j,w),color)
    print('Skin:',len(p),'vertices',len(f),'triangles')
add_skin()
# Both eyes use one mirrored coordinate chart on the rounded face.
def eyes(sign,side):
    for label,radius,mat in [('Iris',19.5,6),('Pupil',9.75,5),('Spark',1.25,4)]:
        t,a=np.meshgrid(np.linspace(.001,1,32),np.arange(64)*2*np.pi/64,indexing='ij')
        radial=np.sin(t*2.85) if mat==6 else t
        u,v=radius*radial*np.cos(a),radius*radial*np.sin(a)
        if mat==4:
            u=u-3.6*sign
            v=v-4
        def position(u,v):
            if mat==6:
                h=-3+11.5*np.cos(t*2.85)
            else:
                h=-3+11.5*np.sqrt(np.maximum(0,1-(u*u+v*v)/19.5**2))+(1.1 if mat==5 else 2.)
            return np.stack([sign*35+.866*u+.50*sign*h,103+v,93+.42*v-.50*sign*u+.866*h],-1)
        p,n,idx=grid(position(u,v))
        delta={}
        def deform(y):
            return position(u,y).reshape(-1,3)-p
        for key,f,slant,lift in [('blink',.065,0,0),('happy',.76,0,-.7),('angry',.68,-.31,2),
                                ('sad',.82,.24,1),('think',.86,0,-2*sign),('surprised',1.09,0,-1)]:
            target=f*v+slant*u*sign+lift
            if key=='blink':target=target+.009*u*u
            delta[key]=deform(target)
        delta['blinkLeft' if sign>0 else 'blinkRight']=delta['blink']
        if mat!=6:
            for key,dx,dy in [('Left',4.5,0),('Right',-4.5,0),('Up',0,-3.6),('Down',0,3.6)]:
                delta['look'+key]=position(u+dx,v+dy).reshape(-1,3)-p
        if mat==6:
            val=b.smooth((t.ravel()-.32)/.23)
            rgb=([141,181,101]-val[:,None]*[61,63,40]-v.ravel()[:,None]*[1.7,1.25,.67])/255.
        elif mat==5:
            rgb=np.tile([.026,.057,.041],(len(p),1))
        else:
            rgb=np.tile([.93,.98,.87],(len(p),1))
        emit(side+label,p,n,idx,'head',rgb,mat,delta)
eyes(1,'left')
eyes(-1,'right')

for name,v,n,idx,mat,j,w,morph in mouth:
    def project(verts):
        x=verts[:,0]*95
        y=138-(verts[:,1]-4.25)*81
        height=np.ptp(y)
        z=face(x,y)+.85+.003*x*x+.012*(y-138)**2
        if mat:
            z+=1.65 if height>4 else -.5
        return np.stack([x,y,z],1)
    p=project(v)
    color=np.array([[46,24,14],[251,239,211],[216,81,68]])[mat]
    emit(name,p,n*[1,-1,1],idx,'head',np.tile(color/255,(len(p),1)),mat,
         {k:project(v+d)-p for k,d in morph.items()})
b.export('Naiwa-V3.vrm',shades,version='3.0')
