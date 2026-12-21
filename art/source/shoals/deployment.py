# SPDX-License-Identifier: GPL-3.0-or-later
"""Choose a different opening for each army count; measure routes, not radii."""
from shore import *
def roads(dist):
 # Dense 6 unit clearance graph; 16 legal steps with solid tests along diagonals.
 step=6
 ww,hh=W//step,H//step
 x,y=np.meshgrid(np.arange(0,W,step),np.arange(0,H,step))
 x=x.ravel();y=y.ravel()
 room=dist[y,x];orig=np.where(room>7)[0]
 edges=[]
 for dx,dy in ((1,0),(0,1),(1,1),(-1,1),(1,2),(-1,2),(2,1),(-2,1)):
  dest=orig+dy*ww+dx
  good=room[dest.clip(0,len(room)-1)]>7
  good&=dist[(y[orig]+dy*step//2).clip(0,H-1),(x[orig]+dx*step//2).clip(0,W-1)]>7
  dxw=math.hypot(dx,dy)*step
  edges.append((orig[good],dest[good],np.full(good.sum(),dxw)))
 a,b,c=[np.concatenate(v) for v in zip(*edges)]
 nodes=ww*hh
 graph=csr_matrix((np.hstack([c,c]),(np.hstack([a,b]),np.hstack([b,a]))),shape=(nodes,nodes))
 def index(p):
  u,v=p
  return int(round(v/step)*ww+round(u/step))
 return x,y,room,graph,index
def sites(r,dist,seed=21849):
 x,y,room,graph,index=roads(dist)
 # Three goals, two hazards, two tool chests, one sculpture.
 objectives=r['points'][:7]
 distance=dijkstra(graph,indices=list(map(index,objectives)))
 a,b=objectives[0]
 d=distance[0]
 assert all(np.isfinite(d[index(p)]) for p in objectives)
 offsets=np.min([np.hypot(x-u,y-v)/scale for (u,v),scale in zip(objectives,[195,98,98,95,95,84,84])],axis=0)
 rng=np.random.default_rng(r['num']*1231+seed)
 viable=(d>=242)&(d<=740)&(room>=34)&(offsets>=1.)
 ids=np.where(viable)[0]
 assert len(ids)>80,(r['num'],len(ids))
 best={}
 # Compare thousands of reachable combinations at matched route lengths.
 for count in range(2,7):
  best_value=-1.e8
  for trial in range(2):
   width=17 if not trial else 30
   lo=310 if not trial else 240
   j=0
   for meter in np.arange(lo,min(727,d[ids].max()+width),13):
    same=ids[np.abs(d[ids]-meter)<width]
    if same.size<count:continue
    repeat=520 if count>3 else 130
    first=rng.choice(same,size=repeat)
    positions=[first]
    all_d=np.full((repeat,len(same)),1.e6)
    spread=np.ones(repeat)*1800
    closest=np.minimum(distance[1,same],distance[2,same])
    for i in range(1,count):
     pos=positions[-1]
     sep=np.hypot((x[same]-x[pos,None])*.84,(y[same]-y[pos,None])*1.14)
     all_d=np.minimum(all_d,sep)
     factor=rng.uniform(.7,1.15,sep.shape)*np.clip(offsets[same],.85,1.14)
     weight=np.minimum(all_d,560)*factor
     choice=weight.argmax(axis=1)
     positions.append(same[choice])
     spread=np.minimum(spread,all_d[np.arange(repeat),choice])
    g=np.array(positions).T
    close_side=np.minimum(distance[1,g],distance[2,g])
    close_tool=np.minimum(distance[5,g],distance[6,g])
    nearest_rival=np.hypot(x[g[:,:,None]]-x[g[:,None,:]],y[g[:,:,None]]-y[g[:,None,:]])+np.eye(count)*5000
    nearest=nearest_rival.min(axis=-1)
    # Prefer surrounding the field to accidentally starting in two clusters.
    alpha=np.arctan2((y[g]-b)*1.36,x[g]-a)
    gap=np.diff(np.sort(alpha,axis=1),axis=1)
    sectors=np.c_[gap,tau-gap.sum(axis=1)]
    centre=np.hypot(x[g].mean(axis=1)-a,y[g].mean(axis=1)-b)
    goal_range=np.ptp(d[g],axis=1)
    extent=np.minimum(1.,spread/(339 if count>4 else 438))
    merit=extent*235+np.minimum(1.,spread/600)*68
    merit+=np.minimum(meter,540)*.25-np.abs(meter-(492-14*(count-2)))*.14
    merit-=np.sum(np.abs(sectors-tau/count),axis=1)*16+centre*.28
    merit-=goal_range*1.92+np.std(nearest,axis=1)*.18
    merit-=np.ptp(close_side,axis=1)*(.16 if r['mode'] in [1,3,7] else .048)
    merit-=np.ptp(close_tool,axis=1)*.04
    merit+=np.minimum(np.min(room[g],axis=1),60)*.35
    merit-=np.maximum(0,218-np.min(nearest,axis=1))*1.1
    merit-=np.maximum(0,goal_range/d[g].mean(axis=1)-.056)*1600
    # More than a quarter turn of bias would leave an entire wing unguarded.
    merit-=np.maximum(0,np.max(sectors,axis=1)-tau/count-1.)*66
    merit-=np.maximum(0,193-np.min(nearest,axis=1))*10.
    j=int(np.argmax(merit))
    if merit[j]>best_value:
     best_value=float(merit[j]);result_ids=g[j].copy()
   pair=np.hypot(x[result_ids[:,None]]-x[result_ids],y[result_ids[:,None]]-y[result_ids])+np.eye(count)*5000.
   if best_value>65 and np.min(pair)>193:break
  ids0=result_ids
  # Nudge each estate within its basin to equalise the first race.
  best_loss=float('inf')
  local=[ids[(x[ids]-x[o])**2+(y[ids]-y[o])**2<=33**2] for o in ids0]
  for level in np.arange(np.median(d[ids0])-24.,np.median(d[ids0])+24.,.375):
   adjust=[]
   for home,options in zip(ids0,local):
    delta=np.hypot(x[options]-x[home],y[options]-y[home])
    cost=np.abs(d[options]-level)+.033*delta+.044*np.maximum(0,44-room[options])
    adjust.append(options[np.argmin(cost)])
   loss=np.ptp(d[adjust])+.013*np.sum(np.hypot(x[ids0]-x[adjust],y[ids0]-y[adjust]))
   gap=np.hypot(x[np.array(adjust)[:,None]]-x[adjust],y[np.array(adjust)[:,None]]-y[adjust])+np.eye(count)*5000.
   loss+=max(0,191-gap.min())*5.
   if loss<best_loss:
    refined=np.array(adjust)
    best_loss=loss
  if np.ptp(d[refined])/d[refined].mean()>.05 or min(min(np.hypot(x[refined]-x[k],y[refined]-y[k])+5000*(np.arange(count)==j)) for j,k in enumerate(refined))<175:
   # Some long branches curve back on themselves. Try a second spread
   # using uniform angular sectors, including shorter exterior crosscuts.
   score=-1.e6
   heading=np.arctan2((y-b)*1.35,x-a)
   for arc in np.arange(0,tau/count,.095):
    ideal=arc+np.arange(count)*tau/count
    around=np.abs(np.arctan2(np.sin(heading[ids,None]-ideal),np.cos(heading[ids,None]-ideal)))
    for mid in np.arange(254,632,12):
     local=np.abs(d[ids]-mid)
     pick=ids[(around*17.+local[:,None]).argmin(axis=0)]
     sep=np.hypot(x[pick[:,None]]-x[pick],y[pick[:,None]]-y[pick])+np.eye(count)*5000.
     bias=np.ptp(d[pick])/d[pick].mean()
     val=min(sep.min(),355)-max(0.,200-sep.min())*4.-bias*1361.-max(0.,bias-.042)*4200.+min(mid,450)*.16
     if val>score:score=val;trial_pick=pick
   if score>80:refined=trial_pick
  # Sectors can replace the main solution late. Fit the race distance
  # again, retaining all clearance and pickup exclusions in each sector.
  def closest_pair(v):
   return (np.hypot(x[v[:,None]]-x[v],y[v[:,None]]-y[v])+np.eye(count)*5000.).min()
  def uneven(v):return np.ptp(d[v])/np.mean(d[v])
  if uneven(refined)>(.023 if r["plan"]=="chord" else .045) or closest_pair(refined)<175.:
   homes=refined.copy()
   best_score=1.e9
   local=[ids[np.hypot(x[ids]-x[o],y[ids]-y[o])<=96]for o in homes]
   for level in np.arange(np.median(d[homes])-70.,np.median(d[homes])+70.,.7):
    test=[]
    for home,opts in zip(homes,local):
     delta=np.hypot(x[opts]-x[home],y[opts]-y[home])
     gap=np.min(np.hypot(x[opts,None]-x[homes],y[opts,None]-y[homes])+5000.*(homes==home),axis=1)
     cost=np.abs(d[opts]-level)+.023*delta+np.maximum(0,194-gap)*2.52
     test.append(opts[np.argmin(cost)])
    z=np.array(test)
    score=1800*uneven(z)+max(0,190.-closest_pair(z))*6.+.051*np.hypot(x[z]-x[homes],y[z]-y[homes]).sum()
    if score<best_score:
     refined=z
     best_score=score
  if uneven(refined)>(.023 if r["plan"]=="chord" else .045) or closest_pair(refined)<175.:
   # Try several narrow equal-distance annuli. An irregular level can
   # wrap back on itself, so check the actual chord length after selection.
   recent=-1.e9
   for half in (4.,7.,10.,12.):
    for level in np.arange(258,640,5):
     opts=ids[np.abs(d[ids]-level)<half]
     if len(opts)<count:continue
     homes=[rng.choice(opts,36)]
     sep=np.full((36,len(opts)),1.e6)
     for _ in range(count-1):
      here=homes[-1][:,None]
      sep=np.minimum(sep,np.hypot(x[here]-x[opts],y[here]-y[opts]))
      homes.append(opts[(sep*rng.uniform(.90,1.09,sep.shape)).argmax(axis=1)])
     z=np.array(homes).T
     space=(np.hypot(x[z[:,:,None]]-x[z[:,None,:]],y[z[:,:,None]]-y[z[:,None,:]])+np.eye(count)*1.e5).min(axis=(1,2))
     dev=np.ptp(d[z],axis=1)/level
     heading=np.sort(np.arctan2((y[z]-b)*1.38,x[z]-a),axis=1)
     gap=np.c_[np.diff(heading,axis=1),tau-heading[:,-1]+heading[:,0]]
     drift=np.hypot(x[z].mean(axis=1)-a,y[z].mean(axis=1)-b)
     merit=np.minimum(space,340.)-np.maximum(0,195-space)*3.-dev*990.-np.maximum(.0,dev-.043)*10040.-np.abs(gap-tau/count).sum(axis=1)*18.-drift*.25-np.abs(level-455.)*.13
     j=np.argmax(merit)
     if merit[j]>recent:recent=merit[j];candidate=z[j].copy()
   if recent>-1.e7 and uneven(candidate)<.05 and closest_pair(candidate)>174:refined=candidate
  ids0=refined
  # Go clockwise from the west edge. The runtime rotates the human's seat independently.
  order=np.argsort(np.mod(np.arctan2(y[ids0]-b,x[ids0]-a)+math.pi+.45,tau))
  ids0=ids0[order]
  seats=np.array([x[ids0],y[ids0]]).T
  seats_d=dijkstra(graph,indices=ids0)
  supply=[]
  leg=[]
  for i,seat in enumerate(ids0):
   others=[j for j in range(count) if j!=i]
   seg=seats_d[i]
   avoid=seats_d[others].min(axis=0)>134
   for u,v in supply:avoid&=np.hypot(x-u,y-v)>=94
   v=avoid&(room>=20)&(seg>68)&(seg<130)&(d>141)&(offsets>.63)
   if not v.any():v=(room>17)&(seg>57)&(seg<130)&(offsets>.49)&avoid
   if not v.any():v=(room>15)&(seg>56)&(seg<118)&(offsets>.50)
   assert v.any(),(r['num'],seat)
   ix=np.where(v)[0]
   cost=np.abs(seg[ix]-88)*2+.40*(seg[ix]+d[ix]-d[seat])-.13*np.minimum(room[ix],53)
   z=ix[np.argmin(cost)]
   supply.append([int(x[z]),int(y[z])])
   leg.append(round(float(seg[z]),2))
  pairwise=seats_d[:,ids0]+np.eye(count)*5000.
  center=d[ids0].astype(float)
  best[str(count)]=dict(seats=seats.tolist(),supplies=supply,center=np.round(center,2).tolist(),spread=round(float(np.ptp(center)/np.mean(center)),4),opening=leg,nearest=np.round(pairwise.min(axis=1),2).tolist())
 return best
def store(r,sea,dist):
 n=r['num'];dst=OUTPUT/r['tag']
 result=sites(r,dist)
 draw(r,sea,result[str(r['sides'])]['seats'],dst)
 w=r['width'];h=w*3//5
 # Scale lattice around the chart origin. Keep an outer immutable rim for
 # tunnelling / phasing. The outer ocean is never an escape into the rectangle.
 v,u=np.mgrid[:h,:w].astype('f')*(W/w)
 raw=nd.map_coordinates(dist.astype('f'),[v,u],order=1,mode='nearest')
 wall=np.packbits(raw<=0,axis=None,bitorder='little')
 restricted=(raw>-66)
 for a,b in r['points'][7:]:
  restricted&=np.hypot(u-a,v-b)>40
 protected=np.packbits(restricted,axis=None,bitorder='little')
 land=r['points']
 directions=[int(round(z*1024)) for yaw in r['angles'] for z in (cos(math.radians(yaw)),sin(math.radians(yaw)))]
 words=[w,h,n,r['mode'],r['hazard'],r['art'],r['cycle'],r['warn'],r['burst'],r['span'],r['radius'],*directions,r['force'],r['key'],r['sides'],0]
 words+=sum(land,[])
 for k in ('seats','supplies'):
  for record in result.values():words+=sum(record[k],[])
 assert len(words)==115
 binary=struct.pack('<4s127i',b'SHL1',*words,*([0]*12))+wall.tobytes()+protected.tobytes()
 (RULES/f"bay{r['tag']}.bin").write_bytes(binary)
 old_area=0
 if r['key']<60:
  slug='world%02d'%r['key'] if r['key']!=2 else 'fjord'
  # Only the historical areas are input into the report. Legacy collision
  # binaries are deliberately not shipped to Android alongside the new bays.
  old_area=json.loads((HERE/'old_area.json').read_text())[str(r['key'])]
 rec=dict(sites=result,area=int((raw>0).sum()),old_area=old_area,extent=[w,h],coast=nd.label(~sea)[1]-1,profile=r['plan'],density=round(float(sea.mean()),4))
 (dst/'sites.json').write_text(json.dumps(rec,ensure_ascii=False,indent=1))
 print('%02d %d×%d  area %d / %d  worst %.2f%%  closest %.1f'%(n,w,h,rec['area'],old_area,max(a['spread'] for a in result.values())*100,min(min(a['nearest']) for a in result.values())),flush=True)
if __name__=='__main__':
 bad=[]
 for r in selected():
  try:
   sea,dist=terrain(r)
   store(r,sea,dist)
  except Exception as e:
   import traceback
   traceback.print_exc()
   bad.append(r['num'])
 publish()
 if bad:raise ValueError('Unreachable: '+str(bad))
