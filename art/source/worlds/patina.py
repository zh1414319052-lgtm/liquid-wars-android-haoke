# SPDX-License-Identifier: GPL-3.0-or-later
"""Terrain colour and wet-edge field on the same lattice as the shoreline mesh."""
import numpy as np
from PIL import Image

def sat(a):
    return np.clip(a,0.,1.)

def step(a):
    x=sat(a)
    return x*x*(3-2*x)

def dye(pigment):
    return np.frombuffer(bytes.fromhex(pigment),dtype='uint8').astype('f')

def add(rgb,light,weight):
    rgb+=light*weight[...,None]

def blend(rgb,light,weight):
    rgb+=(light-rgb)*weight[...,None]

def ridge(s,width):
    return np.exp(-np.square(s/width))

# An individual deep, shelf and reflected sun colour per chart.
TIDES={
    7:('143038','459574','d5edaa'),11:('10294a','51adad','fdeec9'),
    14:('0a3355','56d4c4','ffe9bf'),19:('122f4b','63b0ad','fff4cf'),
    23:('142243','70abcd','e6fcff'),28:('153550','65ccc4','f9edbb'),
    32:('0a2c42','52a694','dbf2c6'),34:('162d43','648c95','fae1c7'),
    35:('112447','64b5d4','e4f8ff'),36:('103336','8ca15c','fee697'),
    37:('092843','4d94a4','dfefde'),40:('11305b','54cbb8','fff4c3'),
    43:('0c2440','5fbce2','e3ffff'),50:('0e2445','60abd0','e3f9ff'),
    54:('102f45','75b2b2','f2f8e2'),55:('13273f','58969c','f9daad'),
}

def marine(ctx,xx,zz,target):
    n=ctx['n']
    glacial=n in (23,35,43,50,54)
    estuary=n in (7,36)
    reef=n in (14,40)
    ink,shine,sun=map(dye,TIDES[n])
    dst=ctx['floor']
    d=np.maximum(0.,ctx['dist'])
    n1,n2,n3,wind,tiny=[ctx[v] for v in ('n1','n2','n3','wind','tiny')]
    # Narrow ambient cusp, ribbons of wind across a wide shelf, dark channels.
    shelf=step(1.-(d+8*n1+3*n3+2*wind-6)/(82 if reef else 71))
    shallow=step(1.-(d+2.8*n2+n3-2.)/35.)
    outer=step((d+13*n1-18.)/77.)
    blend(dst,ink,.39*outer+.09)
    blend(dst,shine,sat(shelf*(.31+.062*n1+.06*wind)+shallow*.39))
    # Bands of refracted light across the bottom. The warp differentiates
    # the two axes and avoids a repeating tiled cellular pattern.
    u=xx*.29+.85*n1+.42*n3-.083*zz
    v=zz*.38-.64*n2+.035*xx+ctx['lo']
    a=np.cos(u+.68*np.sin(v))+.84*np.cos(v+.51*np.sin(u))-.41*np.sin(u+v)
    caustics=ridge(a-.17,.28)*sat(.68+n2*.51)
    add(dst,sun,(shelf*.105+.025)*(caustics+.16*wind))
    if reef:
        # Dusky purple staghorn beds and shell sand below the clear water.
        branches=step((n2+.47*tiny+.24*ctx['texel']-.5)*2)
        grotto=step((n1+tiny*.27+.05)*2)*step(1.-abs(d-28)/33.)
        blend(dst,dye('855081' if n==14 else 'b45a70'),branches*grotto*.59)
        add(dst,dye('feaa94'),grotto*(.03+.13*branches*sat(tiny+.39)))
        blend(ctx['albedo'],dye('edc996'),step((ctx['dist']+13+n3*2)/12.)*.73)
    if glacial:
        # Blue faces beneath a broken ice sheet. The displaced half of
        # the fissure receives sky reflection. Dark water remains visible.
        rime=ctx['fault']*sat(.37+.6*n1-.2*ctx['low'])
        cuts=(.37+.36*shallow)*rime
        add(dst,shine,ctx['bleed']*(.052+.046*shelf))
        add(dst,sun,cuts*.69+sat((tiny-1.28)*1.4)*shallow*.27)
        add(dst,dye('24446a'),-np.roll(cuts,2,axis=0)*.53)
        blend(ctx['albedo'],sun,step((ctx['dist']+19+3.*n2)/19.)*sat(.42+.23*n2))
    if estuary:
        # Sand bars eroded by the current; a soft muddy outer lip.
        crest=np.cos(xx*.047+zz*.147+wind*.7+2*n1)
        blend(dst,dye('c29459'),step((crest+n1)*.57-.15)*shelf*.27)
        add(dst,dye('e1ea99'),sat(.46+n2)*shallow*.055)
    lines=step((.44+ctx['fine']*.37+ctx['grain']*.21+.13*wind)*1.35)
    cusps=ridge(d-5.9-.95*n3,1.88)+.52*ridge(d-10.5+2*n2+.71*n3,1.61)
    lace=lines*cusps*(.42 if not estuary else .21)
    add(dst,sun,lace+.085*ridge(d-6.5,5.)+.08*shallow*sat(ctx['texel']-1.03))
    # 2 units per texel, projection independent of native collision density.
    # The shader samples unorm distance with no colour transfer function.
    target.mkdir(exist_ok=True,parents=True)
    field=d[144:864,300:1500]
    Image.fromarray(np.clip(field*2.,0,255).astype('uint8')).resize(
        (600,360),Image.Resampling.BILINEAR).save(target/(ctx['tag']+'.png'))

def impact(ctx,xx,zz):
    """Local subarrays keep the micro crater shader inexpensive to bake."""
    n=ctx['n']
    rng=np.random.default_rng(3123+n)
    dst=ctx['floor']
    tone=dye('dda07c' if n==13 else 'b1b6ef')
    for i in range(174):
        x,y=rng.integers(1,1200)+300,rng.integers(1,720)+144
        if ctx['dist'][y,x]<8:continue
        radius=float(rng.uniform(15,41) if i<23 else rng.uniform(3.5,12))
        s=int(radius*1.48)
        sl=np.s_[y-s:y+s+1,x-s:x+s+1]
        ax=(xx[sl]-(x-300))/radius
        ay=(zz[sl]-(y-144))/radius
        z=np.hypot(ax,ay)+ctx['tiny'][sl]*.027
        lip=ridge(z-1.,.126)
        depth=step(1.-(z-.64)/.41)
        view=dst[sl]
        view*=(1.-depth*.24-.145*lip*sat(ay+.16))[...,None]
        add(view,tone,(lip*(.04+.22*sat(-ay-.32*ax))+.126*ridge(z-.76,.11)*sat(ay+.36*ax)))

def polish(ctx,xx,zz,game):
    n=ctx['n']
    if ctx['chan']:
        marine(ctx,xx,zz,game/'tides')
        return
    dst=ctx['floor']
    d=np.maximum(ctx['dist'],0)
    n1,n2,n3,tiny,low,grain=[ctx[v] for v in ('n1','n2','n3','tiny','low','grain')]
    rock,light,plant,metal=[ctx[v] for v in ('rock','light','growth','metal')]
    shore=step(1.-(d+n2*5.5+n3*2.-1.)/40.)
    rim=step(1.-(d+n2*2.3)/17.)
    cap=step((ctx['dist']+14+1.9*n3)/15.)
    shadow=step((d-16.)/73.)
    dst*=(1.-.113*shadow)[...,None]
    add(dst,light,shore*(.071+.056*sat(n1))+rim*.043)
    add(ctx['albedo'],light,.11*cap*sat(1.+n1))
    # Subtle talus particles, strongest close to the foot of the rock.
    grit=step(1.46*(.67*tiny+.33*grain+.38*n3-1.16))*shore
    dst*=(1.-.42*np.roll(grit,2,axis=0))[...,None]
    add(dst,light,.31*grit)
    if n in (13,57):
        impact(ctx,xx,zz)
    if ctx['sand'] and n!=13:
        # A distinct wind vector per location. The small sand ripples taper
        # against wider dune crests; alternate lee slopes collect deep umber.
        phi={1:-.43,6:.31,9:1.07,18:.76,24:-.54,27:-.31,39:.19,42:1.26,45:-.12,51:.44,52:-.71}[n]
        z=(xx*np.sin(phi)+zz*np.cos(phi))*(.1 if n in (1,18,45,52) else .071)
        coord=z+1.78*low+.76*n1+.41*np.sin(xx*.019-zz*.03)+.133*n3
        drift=step(ctx['med']*.36+n1*.47+.57)*(.74+.26*shore)
        crest=step((np.cos(coord)-.44)*2.0)
        dust=ridge(np.sin(coord*2.75+.72*ctx['fine']),.32)
        add(dst,light,drift*(.092*crest+.068*dust+.058*shore))
        dst*=(1.-drift*(.18*step(-np.sin(coord+.04)*2.7-.8)+.09*np.roll(dust,2,axis=0)))[...,None]
        if n in (6,18,24,45,51,52):
            add(ctx['albedo'],light,cap*.098*step(.9-ctx['med']))
    if ctx['wood']:
        # Irregular quilts of moss, leaves and needles blowing down from the bank.
        leaf=step((.42*n2+.48*tiny+.21*grain-.18)*1.6)
        grove=step(.74+n1*.73+low*.49)
        patch=grove*(shore*.64+rim*.22+.14)
        accent=plant if n not in (12,44) else metal
        blend(dst,plant,patch*(.37+.2*leaf))
        add(dst,accent,.14*patch*leaf+.095*rim)
        if n==12:
            spores=step((grain+.4*tiny-1.44)*2.6)
            add(dst,metal,grove*(.04+.26*spores))
            add(dst,plant,step(n2-.24)*shore*.135)
        if n in (20,30,17,44):
            bud=step((grain*.7+tiny*.41+.29*n3-1.12)*2.8)
            add(dst,metal,(.045+.143*bud)*(patch+.49*shore))
        if n in (4,10,16,21,56):
            # Canopy shadows cast over the road.
            canopy=step((n2*.64+.56*tiny+n1*.51-.05)*1.5)
            dst*=(1.-.207*canopy*(.67*shore+.33))[...,None]
    if n in (3,5,15,26,29,33,41,48,53,58):
        hot=n in (3,26,41,53)
        vein=ctx['fault']
        surround=ctx['bleed']
        main=plant if n!=5 else metal
        intensity=step(.4-.63*low+.48*n1+.19*n2)
        add(dst,main,(.116*surround+.18*vein+.105*rim)*intensity)
        if hot:
            add(dst,metal,.16*vein*intensity*sat(n3+.44))
            add(ctx['albedo'],main,.11*cap*sat(ctx['fine']+.44))
        else:
            add(dst,main,step(.92*n3+grain-1.4)*(.13+.17*shore)*intensity)
            dst*=(1.-.184*intensity*np.roll(vein,2,axis=1))[...,None]
    if n in (8,24,31,46):
        fracture=ctx['fault']
        weight=step(.43+.66*n1+.16*grain)+.12
        dst*=(1.-.54*weight*fracture)[...,None]
        add(dst,light,np.roll(fracture,2,axis=0)*weight*(.18 if n==46 else .086))
        if n==46:
            add(dst,dye('beeafd'),shore*step(n1*.86+.29)*.23)
        if n==31:
            add(dst,dye('f6954b'),.114*step(.4+n1+.25*n3))
            split=np.sqrt(fracture)
            dst*=(1.-.5*split*(.56+weight*.39))[...,None]
            add(dst,light,np.roll(split,3,axis=0)*.142)
            add(dst,dye('f5a063'),shore*(.094+.064*sat(n2)))
    if n in (25,38):
        # Droplet rings in a subterranean pool or a reed fringe.
        pool=step((n1*.78+.51*low+.59)*1.3)
        blend(dst,dye('2b5764' if n==25 else '335e56'),pool*.54)
        rng=np.random.default_rng(n*376)
        for _ in range(137):
            x,y=rng.integers(300,1500),rng.integers(144,864)
            if ctx['dist'][y,x]<8 or pool[y,x]<.48:continue
            r=rng.uniform(4.3,17.3)
            sl=np.s_[y-22:y+23,x-22:x+23]
            radial=np.hypot(xx[sl]+300-x,zz[sl]+144-y)
            add(dst[sl],metal,.13*ridge(radial-r,.82)+.075*ridge(radial-r*.58,.78))
    if n in (47,49):
        veins=step(np.sin(.042*xx+.064*zz+1.3*n1+3*low+.3*n3)*2.1-1.38)
        add(dst,plant,(shore*.22+.056)*veins*step(n2+.47))
    if n==59:
        # Gold-inlaid threshold tiles and worn moss at the foot of the walls.
        moss=step(n2*.49+tiny*.46+n1*.17+.1)
        blend(dst,plant,(.52*rim+.126*shore)*moss)
        tess=ridge(abs(xx%46.-23.)+abs(zz%48.-24.)-8.,.85)
        add(dst,metal,.16*tess*step(n1+.46)*shore)

        # The same two processional roads pass directly through the animated
        # portcullises. Use broken brass keywork only at the pavement edge.
        for i,(x,z) in enumerate(ctx['r']['points'][4:6]):
            length=step((352.-abs(xx-x))/74.)
            weather=step(.84+.34*n1+.36*n3)*length
            v=abs(zz-z+.34*n2)
            walk=step((43-v)*1.1)*weather
            blend(dst,dye('914642' if i==0 else '8b5041'),.38*walk)
            add(dst,dye('f3cd9b'),walk*.078)
            moat=ridge(v-43.,1.1)+.61*ridge(v-29.,1.)
            tile=((abs(xx-x)+7.)%20<1.8)&(v>29.)&(v<43.)
            key=(abs(((xx-x)%20)-10.)+abs(v-36.))
            add(dst,metal,weather*(.42*moat+.156*tile+.27*ridge(key-4.,1.)))
            add(dst,metal,.108*weather*ridge((xx-x+11)%22.-11.,.92)*step(v-36.)*step(43.-v))
        # Setts spread around the old square at the junction, no tactical ring.
        u=abs(xx-763.+n3*.186)
        v=abs(zz-372.+n3*.181)
        square=np.maximum((u+v)*.707,np.maximum(u,v))
        quadrant=np.minimum((u+v)*.707,np.maximum(u,v))
        inlay=step(.91+n2*.41)*step((d-1.)*.085)
        border=ridge(square-79.,2.)+.68*ridge(square-70.,1.43)+ridge(square-23.,2.)
        blend(dst,dye('a29480'),step((82.-square)/4.)*.27*inlay)
        add(dst,metal,border*inlay*.33)
        add(dst,light,ridge(quadrant-44.,1.8)*step((59.-square)*.31)*inlay*.32)
