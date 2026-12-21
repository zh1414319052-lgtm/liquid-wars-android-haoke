# SPDX-License-Identifier: GPL-3.0-or-later
"""Render the actual six-way kernel on the editable 03 stage.
Frame files come straight from tools/shoals, never from an engine image.
Do not include a HUD in these source cameras. Use the matching photo view.
"""
import sys,os,math,time,json
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from roster import *
import coil
def render(r,views):
 folder=OUTPUT/r['tag']
 src=SCENES/(r['tag']+'_'+r['name']+'.blend')
 bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
 sc=bpy.context.scene;ax=coil.study()
 sc.render.resolution_x=1600;sc.render.resolution_y=720
 coil.setup(sc,int(os.environ.get("REF_SAMPLES","11")))
 cells=ax.group('06   Gameplay reference · measured contacts')
 body=['Smoked sapphire','Smoked ruby']
 bright=['Ionic blue','Ionic red']
 low=['Sapphire ribbon','Hot lacquer']
 pearl=['Arc','Spark']
 slots=[]
 for j,c in enumerate(['1e9bfe','ff2457','ffa119','21ff99','b063ff','c6f734']):
  if j<2:slots.extend([bpy.data.materials[q[j]]for q in [body,bright,low,pearl]])
  else:
   name='Side %d '%(j+1)
   slots.extend([ax.mat(name+'rim',ax.fade('051530',c,.185),.22,.43,.38,e=.076),
    ax.mat(name+'rail',c,.19,.456,.18,e=2.27),
    ax.mat(name+'low',ax.fade('051530',c,.65),.23,.4,.2,e=1.02),
    ax.mat(name+'spark',ax.fade('ffffff',c,.21),.22,.24,.41,e=4.08)])
 def units(s,title):
  words=np.asarray(s[s[63]:],np.int64).astype(np.uint32).reshape(-1,2)
  spot=words[:,0];meta=words[:,1]
  pitch=1200/s[16]
  team=(spot>>20)&7
  seed=((meta>>16)&255)/255.
  hp=((spot>>23)&15)/10.
  heat=((spot>>27)/31.)**2
  prev=(((meta[:,None]>>np.array([0,8]))&255).astype(float)-128.)/96.
  cy=(spot>>10)&1023
  cx=(spot&1023)+.5*(cy%2)
  center=np.column_stack([cx,cy])+.77*prev
  centre=np.c_[center[:,0]*pitch,-center[:,1]*pitch,2.2+(1.1+.061*seed+.37*heat)*pitch]
  radius=(.492+.051*heat)*pitch
  # Same lip, rounded shoulder, dark recess and four conductor materials as
  # the 03 master. Pointy ends on X, row offset and pitch from the kernel.
  outline=np.stack([np.cos(tau*np.arange(6)/6),np.sin(tau*np.arange(6)/6)*1.128],axis=1)
  pts=[];faces=[];paint=[]
  base=team*4
  rail=base+np.where(seed>.27,1,2)
  hot=np.where((seed>.917)|(heat>.15),base+3,rail)
  lite=np.where(np.mod(seed*7.3,1.)<.14,base,hot)
  n=len(team)
  core=np.where((seed*41.1)%1.<.5,.344,.475)
  profile=[(1.,.016,base),(.921,.52,base),(.848,.824,rail),(.663,.824,rail),(.606,.616,base),(core,.81,base),(core*.946,.847,lite)]
  for m,(size,height,edge)in enumerate(profile):
   q=centre[:,None,:]+np.c_[outline,np.zeros(6)][None,:,:]*(radius*size)[:,None,None]
   q[:,:,2]+=height*pitch
   pts.append(q.reshape(-1,3))
   if not m:continue
   start=(np.arange(n)*6+6*m*n)
   for j in range(6):
    a=start+j;b=start+(j+1)%6
    faces.append(np.stack([a-n*6,b-n*6,b,a],1))
    paint.append(edge)
  cap=np.arange(n)[:,None]*6+np.arange(6)[None,:]+6*m*n
  me=bpy.data.meshes.new(title)
  me.from_pydata(np.vstack(pts).tolist(),[],np.vstack(faces).tolist()+cap.tolist())
  for mat in slots:me.materials.append(mat)
  me.polygons.foreach_set('material_index',np.concatenate([*paint,lite]).astype('i'))
  ob=bpy.data.objects.new(title,me);cells.objects.link(ob)
  # Small emissive cores in the master use mesh lights as well as camera
  # bloom. Avoid sampling every individual microscopic cap as an area lamp.
  for material in slots:material.cycles.emission_sampling='NONE'
  return ob
 for name in views:
  s=json.loads((folder/(name+'.json')).read_text())
  assert s[3]==r['num'] and s[18]*2+s[63]==len(s)
  cam=sc.objects.get('Channel · 90°')
  cues=HERE/'cues.json'
  viewspec=json.loads(cues.read_text()).get(str(r['num']),{}) if cues.exists() else {}
  fallback=[s[9],s[82],s[83],156] if name=='charge' else [s[9],600,360,764 if name=='melee' else 124]
  if name.startswith('spell'):
   fallback=[s[9],s[82],s[83],162]
  tick,u,v,span=viewspec.get(name,fallback)[:4]
  assert s[9]==tick,(r['num'],name,s[9],tick)
  cam.location=(u,-v,1350);cam.data.ortho_scale=span*20/9
  sc.camera=cam
  ui=units(s,name)
  keep={o:(o.hide_render,o.matrix_world.copy()) for o in sc.objects if o.name in ("Charm0","Charm1")}
  extras=[]
  if name=='frost':
   from rime import salvo,inventory
   extras=salvo(ax,s,cells)
   extras.extend(inventory(ax,s,cells,r))
  elif name.startswith('spell'):
   from salvos import cast
   extras=cast(ax,s,cells,int(name[5:]))
  arcs=[]
  for k in range(s[62],s[63],8):
   x,y,u,v,team,life,rank,sequence=s[k:k+8]
   if rank==-1 or life>=228:continue
   a=ax.V((x/16.,-y/16.,10.8));b=ax.V((u/16.,-v/16.,10.8))
   side=ax.V((a.y-b.y,b.x-a.x,0.))
   q=[a.lerp(b,t)+side*math.sin(t*math.pi)*math.cos((sequence+3*t)*11.)*.148 for t in [0.,.2,.38,.51,.65,.78,1.]]
   arcs.append(ax.path(q,slots[4*team+3],.105 if rank<0 else .164,name='Contact trace',sides=1))
  sc.render.filepath=str(folder/('reference-'+name+'.png'))
  print('REPLAY',name,'teams',s[2],'elapsed',s[0],'live cells',s[18],'arcs',len(arcs),flush=True)
  bpy.ops.render.render(write_still=True)
  for ob in [ui,*arcs,*extras]:bpy.data.objects.remove(ob,do_unlink=True)
  for obj,(hide,mat) in keep.items():obj.hide_render=hide;obj.matrix_world=mat
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 for row in selected(args):render(row,[q for q in args if q in ('duel','melee','charge','crowd','frost','spell20','spell21','spell22','spell07')] or ['duel','melee','charge','crowd','frost'])
