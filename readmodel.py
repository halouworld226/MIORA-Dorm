import sys,os
sys.path[:0]=[os.path.abspath(i) for i in ['../work/np','../work/bp']]
import bpy as b, numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
b.ops.wm.open_mainfile(filepath=str(Path.home()/'Downloads/ThanosIW_Rig_V_T.blend'),use_scripts=False,load_ui=False)
O=b.data.objects
def vec(a):return np.round(a,3)
if __name__=='__main__':
 for o in O:
  if o.name.startswith('cs_'):continue
  print(o.name,o.type,o.hide_render,o.visible_get(),vec(o.location),vec(o.dimensions),o.parent and o.parent.name,o.parent_bone,[i.name for i in o.data.materials if i] if o.type=='MESH' else '')
  if o.type=='ARMATURE':
   for j in o.data.bones:
    if j.use_deform and not any(k in j.name.lower() for k in ['finger','thumb','pinky','ring','index','middle']):print('J',j.name,vec(o.matrix_world@j.head_local),vec(o.matrix_world@j.tail_local))
  if o.type=='MESH' and o.data.shape_keys: print('KEY',len(o.data.shape_keys.key_blocks))
 for m in b.data.materials:
  if m.use_nodes:print('MAT',m.name,[(t.image.name,bool(t.image.packed_file)) for t in m.node_tree.nodes if t.type=='TEX_IMAGE' and t.image])
 print('IMAGES',[i.name for i in b.data.images if i.packed_file])
 sys.stdout.flush();os._exit(0)

