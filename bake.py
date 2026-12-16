from readmodel import *
import json
out=Path('../room-local');out.mkdir(exist_ok=True)
A=O['Armature.001'];update=b.context.view_layer.update
A.animation_data_clear()
for j in A.pose.bones:
 if j.name.startswith('mixamorig:'):
  for c in list(j.constraints):j.constraints.remove(c)
  j.matrix_basis=Matrix.Identity(4)
update()
def bone(k):return A.pose.bones['mixamorig:'+k]
def point(k,d):
 j=bone(k);a=j.head.copy();r=(j.tail-a).rotation_difference(Vector(d)).to_matrix().to_4x4()
 m=r@j.matrix;m.translation=a;j.matrix=m;update()
for s,side in [(1,'Left'),(-1,'Right')]:
 point(side+'UpLeg',(s*.21,-1,-.17))
 point(side+'Leg',(s*.02,-.09,-1))
 point(side+'Foot',(s*.08,-1,-.69))
 point(side+'Arm',(s*.08,-.31,-1))
 point(side+'ForeArm',(-s*.34,-1,-.53))
 point(side+'Hand',(-s*.35,-1,-.42))
 for k in ['Foot','Leg','Hand']:print(side,k,vec(bone(side+k).head))
dg=b.context.evaluated_depsgraph_get()
items={}
for o in O:
 if o.type!='MESH' or not o.visible_get() or o.hide_render or o.name.startswith('cs_'):continue
 ob=o.evaluated_get(dg);m=ob.data;m.calc_loop_triangles()
 points=np.array([ob.matrix_world@v.co for v in m.vertices])
 points=(points[:,[0,2,1]]-[0,.571,.012])*[1.69,1.69,-1.69]+[0,.595,-.06]
 print(o.name,len(points),vec(points.min(0)),vec(points.max(0)))
 normals=np.array([ob.matrix_world.to_3x3().normalized()@v.normal for v in m.vertices])[:,[0,2,1]]*[1,1,-1]
 if not m.uv_layers:continue
 uv=np.array([a.uv for a in m.uv_layers.active.data])
 for t in m.loop_triangles:
  mat=m.materials[t.material_index].name
  items.setdefault(mat,[]).append(np.column_stack((points[list(t.vertices)],normals[list(t.vertices)],uv[list(t.loops)])))
files=[]
for i,(mat,arr) in enumerate(items.items()):
 name='part%d.bin'%i;np.vstack(arr).astype('<f4').tofile(out/name)
 img='Thanos_Albedo.png';tint=[1,1,1];gloss=.054
 if 'Boots' in mat:img='lowr_diff_000_a_uni';gloss=.14
 if 'Pants' in mat:img=None;tint=[.115,.134,.19]
 if 'Gauntlet' in mat:img='InfinityGauntlet_M_albedo.jpg';gloss=.28
 for k,c in zip(['Time','Mind','Power','Space','Reality','Soul','5555'],[[.2,1,.34],[1,.89,.23],[.74,.22,1],[.16,.55,1],[1,.17,.1],[1,.42,.13],[1,.4,.1]]):
  if mat.startswith(k):img=None;tint=c;gloss=.45
 if img=='lowr_diff_000_a_uni':
  import io
  from PIL import Image
  url='boots.png';Image.open(io.BytesIO(b.data.images[img].packed_file.data)).save(out/url)
 elif img:
  url=img+'.dat';(out/url).write_bytes(b.data.images[img].packed_file.data)
 else:url='white.png'
 files.append((name,url,tint,gloss))
 print(mat,url)
(out/'manifest.json').write_text(json.dumps(files))
sys.stdout.flush();os._exit(0)
