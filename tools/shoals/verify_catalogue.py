#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Audit the 50 wide charts as a set: size, outline, storeys, ramps, openings
and every picture that the game reads. Run after art/source/shoals/wide.py.
  build/mapvenv/bin/python tools/shoals/verify_catalogue.py [--rules]
--rules skips the pictures, for use while the renders are still running."""
from pathlib import Path
import collections,csv,hashlib,itertools,json,struct,sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
Image.MAX_IMAGE_PIXELS=None
root=Path(__file__).resolve().parents[2];HERE=root/'art/source/shoals';sys.path.insert(0,str(HERE))
from roster import ROWS
GFX=root/'app/fjord/shoals';RULES=root/'app/src/main/assets/shoals';FIELDS=root/'app/fjord/mobile';REPORT=root/'docs/game/shoals'
SE=.88294759;OLD=1200*720;STEEP=.60
SHAPES={(2160,1200),(2400,1080),(1800,1440),(1440,1800),(1640,1600)}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def size(p):
    with Image.open(p) as im:im.load();return im.size
def chart(raw):
    head=struct.unpack('<4s127i',raw[:512]);W,H=head[1:3];b=W*H//8
    solid=np.unpackbits(np.frombuffer(raw,'u1',b,512),bitorder='little').reshape(H,W)>0
    lim=np.unpackbits(np.frombuffer(raw,'u1',b,512+b),bitorder='little').reshape(H,W)>0
    rise=np.frombuffer(raw,'u1',(W//8)*(H//8),512+2*b).reshape(H//8,W//8)
    return head,solid,lim,rise
def reach(solid,rise):
    # Eight-unit cells, joined unless the step between them is a cliff.
    free=~solid[4::8,4::8];h,w=free.shape;ix=np.arange(h*w).reshape(h,w);z=rise.astype(int);A=[];B=[]
    for a,b in((np.s_[:,:-1],np.s_[:,1:]),(np.s_[:-1],np.s_[1:])):
        ok=free[a]&free[b]&(abs(z[a]-z[b])<=2*8*STEEP*1.6);A.append(ix[a][ok]);B.append(ix[b][ok])
    A,B=map(np.concatenate,(A,B));return free,connected_components(coo_matrix((np.ones(len(A)),(A,B)),shape=(h*w,)*2),directed=False)[1].reshape(h,w)
def run(pictures=True):
    records=[];problems=[];outlines={}
    def need(n,ok,msg):
        if not ok:problems.append(f'{n:02d}: {msg}')
    assert sorted(ROWS)==list(range(1,51)) and collections.Counter(r['sides'] for r in ROWS.values())=={i:10 for i in range(2,7)}
    for f in('name','title','key'):assert len({r[f] for r in ROWS.values()})==50,f
    game=json.loads((GFX/'roster.gd').read_text().split('const ARENAS:=')[1].splitlines()[0])
    for n,r in ROWS.items():
        g=game[n];path=RULES/f'bay{n:02d}.bin';raw=path.read_bytes();head,solid,lim,rise=chart(raw);W,H=head[1:3]
        need(n,head[0]==b'SHL1' and head[3]==n and len(raw)==512+W*H//4+W*H//64,'chart file')
        need(n,(W,H) in SHAPES and [W,H]==g['size'] and 2.9<=W*H/OLD<=3.1,'not three times the old field')
        need(n,list(head[116:119])==[W,H,1],'relief header')
        at=lambda p:bool(solid[p[1],p[0]]);lift=lambda p:int(rise[p[1]//8,p[0]//8])
        need(n,not any(at(p) for p in g['points'][:7]) and at(g['points'][7]),'blocked feature')
        need(n,sum(map(list,g['points']),[])==list(head[20:36]),'feature list')
        free,lab=reach(solid,rise);home=lab[g['points'][0][1]//8,g['points'][0][0]//8];joined=float((lab[free]==home).mean())
        need(n,joined>.93,f'only {joined:.1%} of the floor is joined')
        spots=list(g['points'][:7]);worst=0;near=9e9
        for m in range(2,7):
            s=g['sites'][str(m)];spots+=s['seats']+s['supplies'];worst=max(worst,s['spread']);near=min(near,min(s['nearest']))
            need(n,len(s['seats'])==m and not any(map(at,s['seats']+s['supplies'])),f'{m} sides start in a wall')
        need(n,all(lab[p[1]//8,p[0]//8]==home for p in spots),'a start or a feature is cut off')
        need(n,near>=220,'starts too close');need(n,worst<=.21,'unequal openings')
        up=(rise>=60)&free&(lab==home);share=float(up.sum()/free.sum());decks=nd.label(up)[1]
        need(n,share>=.08 and decks>=1,f'raised ground {share:.1%}')
        small=np.asarray(Image.fromarray((~solid).astype('u1')*255).resize((96,64),Image.Resampling.BOX))/255.;tall=np.asarray(Image.fromarray(np.where(free,rise,0).astype('u1')).resize((96,64),Image.Resampling.BOX))/144.
        outlines[n]=(small,tall)
        rec=dict(number=n,name=r['name'],sides=r['sides'],width=W,height=H,field_ratio=round(W*H/OLD,3),open_area=int((~solid).sum()),open_share=round(float((~solid).mean()),3),raised_share=round(share,3),decks=int(decks),top=int(rise[free].max())//2,joined=round(joined,4),worst_percent=round(worst*100,2),closest=round(near,1),collision_sha256=digest(path))
        need(n,g['area']==rec['open_area'],'area')
        if pictures:
            tag=f'{n:02d}';e=size(GFX/f'earth{tag}.webp');h=size(GFX/f'height{tag}.webp');want=(W+128)/(H*SE+128)
            need(n,min(e)>1700 and max(e)==4096 or e in((3856,2796),(3536,3080),(3136,3432)),f'picture {e}')
            need(n,abs(e[0]/e[1]-want)<.01 and abs(h[0]/h[1]-want)<.01,'picture shape');need(n,size(GFX/f'tier{tag}.webp')==(W//2,H//2),'walking height')
            need(n,size(GFX/'cards'/f'{tag}.webp')==(540,243) and size(GFX/'tools'/f'{tag}.png')==(208,208),'card')
            q=size(GFX/'radar'/f'{tag}.png');need(n,max(q)==400 and abs(q[0]/q[1]-W/H)<.02,'radar')
            still=g['stills'];need(n,set(still)>={'duel','melee','crowd','lobby','charge','frost'},'lobby scene')
            field=FIELDS/f'field{tag}.scn';blob=field.read_bytes()
            for part in('earth','height','tier'):need(n,(GFX/f'{part}{tag}.webp').read_bytes() in blob,f'{field.name} holds an old {part}')
            blend=HERE/'scenes'/f'{tag}_wide.blend';need(n,blend.stat().st_size>20e6,'Blender source')
            rec.update(picture='%dx%d'%e,picture_sha256=digest(GFX/f'earth{tag}.webp'),field_sha256=digest(field),blend_sha256=digest(blend))
        records.append(rec)
    # No two charts may share an outline. Compare walls and storeys, also mirrored.
    pairs=[]
    for a,b in itertools.combinations(outlines,2):
        (sa,ta),(sb,tb)=outlines[a],outlines[b];best=0
        for f in(lambda q:q,np.fliplr,np.flipud,lambda q:q[::-1,::-1]):
            p,t=f(sb),f(tb);wall=np.minimum(1-sa,1-p).sum()/np.maximum(np.maximum(1-sa,1-p).sum(),1e-6);deck=np.minimum(ta,t).sum()/max(np.maximum(ta,t).sum(),1e-6);best=max(best,.5*wall+.5*deck)
        pairs.append((best,a,b))
    pairs.sort(reverse=True)
    if pairs[0][0]>.62:problems.append('look-alike charts %s'%(pairs[:3],))
    for f in records[0]:
        if f.endswith('sha256'):assert len({k[f] for k in records})==50,f
    if problems:print(*problems,sep='\n');raise SystemExit(f'{len(problems)} problems')
    REPORT.mkdir(parents=True,exist_ok=True)
    if pictures:
        with (REPORT/'atlas.csv').open('w',encoding='utf-8-sig',newline='') as out:
            w=csv.DictWriter(out,fieldnames=records[0].keys());w.writeheader();w.writerows(records)
    v=lambda k:[q[k] for q in records]
    print('50 charts, 250 openings OK','' if pictures else '(rules only)')
    print('field',min(v('field_ratio')),'to',max(v('field_ratio')),'times the old one · floor joined, lowest',min(v('joined')))
    print('raised share',min(v('raised_share')),'to',max(v('raised_share')),'· decks',min(v('decks')),'to',max(v('decks')),'· top',min(v('top')),'to',max(v('top')))
    print('worst spread %',max(v('worst_percent')),'· closest starts',min(v('closest')),'· most alike',[(round(float(a),2),b,c) for a,b,c in pairs[:3]])
if __name__=='__main__':run('--rules' not in sys.argv)
