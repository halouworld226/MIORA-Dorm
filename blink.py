from pathlib import Path
exec(Path("bake.py").read_text(encoding="utf-8-sig").split("items={}")[0])
rows=[]
for obj in ['Body','Eye_L','Eye_R']:
 o=O[obj]
 def coords(val):
  for k in ['LBlink','RBlink']:o.data.shape_keys.key_blocks[k].value=val
  update()
  ob=o.evaluated_get(dg)
  return (np.array([ob.matrix_world@v.co for v in ob.data.vertices])[:,[0,2,1]]-[0,.571,.012])*[1.69,1.69,-1.69]+[0,.595,-.06]
 p=coords(0);d=coords(1)-p;coords(0)
 rows.extend([list(a)+list(v) for a,v in zip(p,d) if np.linalg.norm(v)>1e-5])
print(len(rows));(out/'blink.json').write_text(json.dumps(rows))
sys.stdout.flush();os._exit(0)
