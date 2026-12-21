# SPDX-License-Identifier: GPL-3.0-or-later
"""Close-range, map-specific models for in-world landmarks and the gallery.

All distances here are in the same object space used by monuments.py.
Details share a mesh and a palette with the primary form. Only real moving
parts go into the axle mesh. Drainage, paths and walls are independent of
these display models.
"""
from monuments import *

def treads(b,x,y,z,w,step,depth,n,color):
    for i in range(n):
        b.box(x,y+depth*i,z-.28,w-i*.25,depth+.09,step*(1+i)+.28,
              tilt(color,.91+.09*(i%2)),bevel=min(step*.24,.48))

def stringer(b,start,end,count=7,r=.37,droop=3.,paint=paper,flags=()):
    a=Vector(start);d=Vector(end)-a
    def knot(t):return a+d*t-X(0,0,droop*4*t*(1.-t))
    last=a
    for j in range(count):
        v=knot((j+1)/count)
        b.bar(last,v,r,paint,4)
        if flags:
            p=last.lerp(v,.54)+X(.6,-.82,-min(6.,d.length/count*1.4))
            b.face([last,p,v],flags[j%len(flags)])
        last=v

def bracket(b,x,y,z,h,paint=wood,tip=gold):
    b.column((x,y,z),[(-2,1.9),(2,1.7),(3,1.21),(h-1.8,1.25),(h,1.61),(h+1,1.5)],
             [ink,brass,paint,brass,tip],6)

def rail(b,a,d,n=4,h=6,r=.58):
    u=Vector(a);v=Vector(d)
    for j in range(n+1):
        p=u.lerp(v,j/n)
        b.bar(p,p+X(z=h+.65),r*1.5,wood,5)
        if j:
            b.bar(t+X(z=h),p+X(z=h),r,gold,5)
            b.bar(t+X(z=h*.42),p+X(z=h*.42),r*.66,hide,4)
        t=p

def ladder(b,base,top,w=8,steps=8,paint=hide):
    base,top=map(Vector,(base,top))
    h=Vector((w*.5,0,0))
    for sign in [-1,1]:
        b.bar(base+h*sign,top+h*sign,.9,bark)
    for j in range(steps):
        p=base.lerp(top,(j+.43)/steps)
        b.bar(p-h,p+h,.74,paint,5)

def crate(b,x,y,z,w=6,c=hide):
    b.box(x,y,z,w,w,w,c,bevel=.46)
    for s in (-1,1):
        b.box(x+w*.34*s,y,z-.03,.86,w+.21,w+.19,wood)
    b.bar((x-w*.3,y-w*.51,z+1.),(x+w*.3,y-w*.51,z+w-1),.41,wheat,4)

def barrel(b,x,y,z,s=1.,paint=plank):
    b.column((x,y,z),[(k*s,d*s) for k,d in [(0,2.5),(1,2.88),(1.74,2.96),(4,3.14),(6,2.87),(6.7,2.77),(7.6,2.58)]],
             [paint,slate,paint,paint,slate,hide],8,dapple=True)

def inset(b,x,y,z,w,h,c,t=paper):
    # Small arched doors and lancet windows, with a raised stone surround.
    def archline(w,h):
        return [X(-w,0,0)]+[X(-w*cos(pi*i/8),0,h-w+sin(i*pi/8)*w) for i in range(9)]+[X(w,0,0)]
    path=[p+X(x,y,z) for p in archline(w*.5,h)]
    b.face(path[::-1],c)
    b.line(path,.41+.05*w,t,5)
    b.box(x,y,z-.43,w+1.36,1.41,.6,t)

def iris(b,o,r,axis=front,c=lake,trim=gold):
    b.column(o,[(0,r),(1.01,r*.93)],c,12,axis=axis)
    b.loop(Vector(o)+Vector(axis),r,.63,trim,axis,n=16)
    for j in range(4):
        v=X(r*cos(pi*j/4),0,r*sin(pi*j/4))
        b.bar(Vector(o)+v+Vector(axis)*1.34,Vector(o)-v+Vector(axis)*1.34,.35,trim,4)

def gem(b,where,s,color=gold):
    b.column(where,[(-s*1.2,.12),(0,s),(.92*s,.17)],[tilt(color,.73),color],5,dapple=True)

def lampion(b,x,y,z,s=1.,color=red):
    b.bar((x,y,z-10*s),(x,y,z+.1),.32,brass)
    b.column((x,y,z-4*s),[(h*s,r*s) for h,r in [(-4.3,.6),(-3,1.88),(-2.3,2.1),(-1.,2.86),(1,2.86),(2.7,2.1),(3,1.8)]],
             [gold,brass,color,tilt(color,1.21),color,gold],8,dapple=True)
    for j in range(3):
        b.bar((x,y,z-8*s),(x+.66*(j-1),y-.55,z-11*s),.37,gold,4)

def naos(b):
    # White cliff chapel. Buttresses support the nave. The bell tower sits
    # beside the roof, so the visible arch never merges with the roof ridge.
    b.box(.6,0,-6,53,39,10,slate,bevel=1.9)
    b.box(.6,0,3.8,51,37,1.48,ivory,bevel=.58)
    treads(b,-8,-32,0,21,1.08,3,5,paper)
    x=-8
    b.box(x,1,5,25,32,20,ivory,bevel=.48)
    b.column((x,15,5),[(0,10),(14,10),(15,11),(22,.8)],[ivory,brass,red],10)
    for sign in (-1,1):
        b.face([(x-12.5,sign*16+1,24.8),(x,sign*16+1,35),(x+12.5,sign*16+1,24.8)][::sign],ivory)
        for i in range(6):
            y=-17+6*i
            b.face([(x,y,35.4),(x+sign*14.2,y,23.4),(x+sign*14.2,y+6.02,23.4),(x,y+6.02,35.4)][::sign],tilt(red,1.0 if i%2 else .86))
            b.bar((x,y,35.4),(x+sign*14.2,y,23.4),.39,plank,5)
        b.bar((x+sign*14.2,-17,23.4),(x+sign*14.2,19,23.4),.85,brass)
        b.bar((x,-17,35.4),(x+sign*14.2,-17,23.4),.91,wheat)
        for i in range(4):
            b.box(x+sign*12.5,-14+10*i,4,3.25,2.5,19,paper,bevel=.6)
            if i<3:
                q=B();inset(q,0,0,10,4.4,11.1,fir,hide)
                q.bar((0,-.43,10),(0,-.43,21),.32,wheat,4)
                q.box(0,-.4,16.7,4.4,.53,.65,wheat)
                b.add(q,(x+sign*12.68,-9+i*10,0),a=sign*pi*.5)
    b.bar((x,-17,35.5),(x,19,35.5),.91,gold)
    inset(b,x,-15.37,5.22,8.4,12.5,wood,hide)
    b.bar((x,-15.72,5),(x,-15.72,16.9),.38,brass,4)
    iris(b,(x,-15.2,23.8),4.38,front,lake,brass)
    for k in (-1,1):b.lamp(x+8*k,-18,5,.52)
    b.box(13,-4,3,15,17,31,ivory,bevel=1.1)
    for z in [6,18,31,34.1]:
        b.box(13,-4,z,16.82,18,1.37,mix(wheat,ivory,.46),bevel=.39)
    inset(b,13,-12.71,21,4.1,8.51,fir,hide)
    for u in (-1,1):
        for v in (-1,1):
            b.column((13+u*5.25,-4+v*6.1,35),[(0,1.7),(2,1.6),(3,1.24),(11,1.24),(12,1.7),(13,1.7)],
                     [paper,brass,ivory,paper,hide],7)
    b.column((13,-4,37),[(-1,1.12),(1,1.05),(1.5,3.99),(2.5,3.87),(5.1,2.6),(8,2),(9,1),(11,.52)],
             [onyx,gold,brass,gold,gold,brass,brass])
    b.box(13,-4,47.8,18,19,1.5,paper)
    b.column((13,-4,49),[(0,13),(2,12.4),(4,10.1),(14,.86)],[brass,fir,lake],4,pi/4,dapple=True)
    b.bar((13,-4,61),(13,-4,70),.83,gold)
    b.bar((10,-4,67),(16,-4,67),.8,gold)
    for x,y in [(26,14),(26,7),(-26,7),(-24,-13)]:
        b.bar((x,y,-2),(x,y,10),1.4,wood)
        b.column((x,y,7),[(0,2.8),(4,4),(16,.61)],[fir,malachite],7,dapple=True)

def outpost(b,rotor,c,t,L,trim):
    for j in range(9):
        a=j*pi/8
        r=26
        h=R(16,48) if j!=5 else 56
        b.shard(flat(r,a,-7),R(8,13),h,one([c,L,t]),8*cos(a),8*sin(a),6)
    for x in (-24,-12,0,12,24):
        for y in (-14,8):b.bar((x,y,-6),(x,y,12),1.56,fir,6)
        b.bar((x,-15,2),(x,8,12),1.,steel)
    b.box(0,-2,10,56,30,2.6,fir,bevel=.61)
    b.box(-4,-1,12.5,35,20,14,red,bevel=2.)
    b.box(-4,-1,25.7,36,21,4.1,silver,bevel=1.6)
    for j in range(6):
        x=-18.5+j*5.78
        if j==2:
            b.box(x,-11.1,12.5,5.,1.,11.3,slate)
            b.box(x,-11.9,18,2.8,1.,3.,sky)
            ladder(b,(x,-28,0),(x,-15.5,13),6.4,6,ivory)
            continue
        b.box(x,-11.07,17.6,4.2,.86,5.8,ivory)
        b.box(x,-11.5,18.2,3.44,.33,4.5,onyx)
        b.box(x,-11.71,21.53,3.13,.16,1.,sky)
    for x in [-21,12]:
        b.box(x,-1,12.5,1.5,21,15,gold,bevel=.25)
    b.bar((-16,3,27),(-16,3,51),.82,fir)
    b.flag(-16,3,38,red,16,13)
    for i in range(4):
        b.bar((-21+i,3,40+i*2),(-11-i,3,40+i*2),.42,onyx,4)
    # Tracking dish rotates independently on the annex.
    b.column((21,1,12),[(0,6),(3.5,6),(5,4.2),(15,3.6),(17,5),(20,2.1)],[amber,fir,ivory,red,gold],8)
    dish(rotor,.7)
    rail(b,(-28,-16,12.5),(-13,-16,12.5),3)
    rail(b,(0,-16,12.5),(27,-16,12.5),5)
    crate(b,21,-10,12.7,6.2)
    barrel(b,3,-23,0,1.1,lake)
    barrel(b,10,-24,0,.97,amber)
    for i in range(4):b.shard((-27+5*i,-19.,-3.),4.,7.+i,c,-4,-2)
    return b,rotor,(21,1,36.65),1

def dish(rotor,scale=1.):
    b=B()
    b.column((0,0,0),[(-6,3),(4,4.2),(8,2.5)],[fir,brass],9)
    w=B()
    for j in range(3):
        r=[.4,7,13,18][j];R1=[7,13,18,19][j]
        for k in range(14):
            a=k*tau/14
            def v(rad,a):return flat(rad,a,rad*rad*.025)
            s=a+tau/14
            w.face([v(r,a),v(R1,a),v(R1,s),v(r,s)],tilt(silver,1. if k%2 else .81))
            w.bar(v(r,a)-X(z=.45),v(R1,a)-X(z=.45),.47,lake,4)
    w.loop((0,0,8.1),18.05,.79,gold,n=14)
    for j in range(3):w.bar(flat(17,j*tau/3,7.4),(0,0,17),.54,onyx,4)
    w.column((0,0,15),[(0,1.41),(3,1.45),(5,.71)],[red,gold],6)
    b.add(w,(0,0,6),rotate=Matrix.Rotation(.78,3,'X'))
    rotor.add(b,scale=scale)

def sandstone(b,c,t,L,trim):
    # The three tiers recede along +Y. Ladders lean out from the faces.
    for j in range(3):
        y=16*j-16
        z=18+14*j
        for i in range(3):
            x=14*i-14
            r=R(-.6,.6)
            h=z+R(-.58,.58) if i!=1 else z
            b.box(x+r,y,-6,15,18,h+5,tilt(c,R(.68,1.01)),bevel=2.4)
            b.box(x+r,y,h-2.,14.4,18,2.6,tilt(t,R(.86,1.08)),bevel=1.23)
            b.box(x+r,y,h-6.2,15.6,18.42,1.56,mix(c,t,.44),bevel=.41)
            if i!=1:
                b.stone(x+R(-4,4),y+R(-6,4),h,3.8,3.4,c,n=5)
        x=[-4,5,-3][j]
        y0=y-9.7
        base=0. if not j else z-13.56
        b.box(x,y0+2.6,z+.38,13,6,1.,wood,bevel=.28)
        ladder(b,(x,y0-7,base),(x,y0-.52,z+1.65),8.7,6 if j==0 else 5)
        for v in [-1,1]:
            bracket(b,x+6*v,y0+1,z,5)
            b.line([(x+6*v,y0-7,base),(x+5*v,y0-8,base+6),
                    (x+6*v,y0-4.9,z-3),(x+6*v,y0+1,z+5)],.49,wheat)
    rail(b,(-19,11,46.4),(-19,23,46.4),2)
    rail(b,(-19,23,46.4),(18,23,46.4),5)
    crate(b,-13,16,46.5,7.1)
    barrel(b,7,13,46.6,.8)
    b.flag(12,17,45,red,23,14)
    for s in (-1,1):
        x=21*s
        b.line([(x,-25,-1),(x,-18,17),(x,1,31),(x,13,45)],1.13,brass,6)
        for k in range(3):
            z=18+k*14
            b.bar((x-1,-18+16*k,z),(x+1,-18+16*k,z+4),1.38,onyx)

def jade(b,rotor,c,t,L,trim):
    # Triangulated steel derrick. Keep the jade vein below the chain wheel.
    b.column((0,0,0),[(-9,25),(4,25),(5,24)],[onyx,t],9,dapple=True)
    for k in range(11):
        a=k*tau/11
        h=R(12,26) if sin(a)>.01 else R(6,13)
        b.shard(flat(21,a,-3),R(4,9),h,one([L,c,t]),8*cos(a),8*sin(a),6)
    for sx in [-1,1]:
        for sy in [-1,1]:
            b.bar((sx*18,sy*16,2),(sx*7,sy*7,55),1.76,brass,6)
            b.bar((sx*18,sy*16,2),(sx*13,sy*12,8),2.65,slate,6)
            for i in range(3):
                x=18-3.67*i;y=16-3*i;z=3+17.333*i
                b.bar((sx*x,sy*y,z),(sx*(x-3.67),-sy*(y-3),z+17.33),.78,plank,5)
                b.bar((sx*x,sy*y,z),(-sx*(x-3.67),sy*(y-3),z+17.33),.62,brass,5)
                b.bar((sx*x,sy*y,z),(-sx*x,sy*y,z),1.01,slate,5)
    b.column((0,0,3),[(0,.1),(11,6),(31,6),(33,4),(52,4)],[silver,fir,gold,steel],10)
    b.line([flat(6.34,tau*j/9,14+j*.76) for j in range(28)],1.4,gold,5)
    b.box(0,0,54,22,22,2.42,fir,bevel=.59)
    b.column((0,0,56),[(0,6),(2,7),(8,6),(10,4),(12,3.)],[gold,red,brass,slate],8)
    b.lamp(0,0,67,.52,sky)
    b.bar((0,0,35),(0,-15.6,35),2.5,steel)
    b.bar((0,-15,35),(0,-9,55),1.43,brass)
    gears(rotor,(0,0,0),11,gold)
    rotor.loop((0,-1,0),8.,.66,L,front)
    b.flag(-8,6,54,L,16,11,-1)
    return b,rotor,(0,-19,35),2

def refine(row,b,rotor,pivot,axis):
    n=row['id']
    f,e,c,t,L,trim=palette(row)
    if n==5:b,rotor,pivot,axis=geode(c,t,L,trim)
    elif n<=13 or n in (22,56):first_pass(row,b,rotor)
    elif n==19:
        b=B()
        naos(b)
    elif n==29:
        b,rotor,pivot,axis=jade(B(),B(),c,t,L,trim)
    elif n==43:
        b,rotor,pivot,axis=outpost(B(),B(),c,t,L,trim)
    elif n==45:
        b=B()
        sandstone(b,c,t,L,trim)
    elif n==46:
        rotor=B()
        dish(rotor)
        polar(b)
    elif 14<=n<=21:second_pass(row,b,rotor)
    elif n==25:
        b=B()
        vault(b,c,t,trim)
    elif 23<=n<=28:third_pass(row,b,rotor)
    elif n==30:honey(b,L)
    elif n==31:pots(b,c,t)
    elif n==32:reef_arch(b,c,t,L)
    elif n==33:b=bloom(c,t,L)
    elif n==34:cairn(b,trim)
    elif n in (35,50):quay(b,n,trim)
    elif n==36:delta(b,rotor)
    elif n==37:turbine_cover(b,rotor,trim)
    elif n==38:b=marsh(c,t,L,trim)
    elif n==39:minaret(b,c,t,trim)
    elif n==40:fan(b,t,L,trim)
    elif n==41:generator(b,rotor,L,trim)
    elif n in (42,59):rampart(b,n,c,t,L,trim)
    elif n==44:kiln(b,t)
    elif n==47:capstan(b,c,t,trim)
    elif n==48:b=choir(c,t,L,trim)
    elif n==49:dig(b,c,t)
    elif n==51:red_rock(b,c,t)
    elif n==52:zephyr(b,rotor,trim)
    elif n==53:lava(b,c,L,trim)
    elif n==54:b=saltbed(c,t,L,trim)
    elif n==55:breakwater(b)
    elif n==57:lunar(b,rotor,trim)
    elif n==58:b=jumpgate(c,t,L,trim)
    return bearings(n,b,rotor,pivot,axis)

def gong(b,o,r,paint):
    b.column(o,[(-1.5,r*.81),(-1,r),(1,r),(1.6,r*.87),(2,r*.53),(2.42,r*.21)], [bark,paint,gold,paint,brass],12,axis=front)
    b.loop(Vector(o)+X(y=-1.64),r*.72,.57,gold,front,n=15)
    b.column(Vector(o)+X(y=-2.2),[(0,r*.34),(2,r*.23)],gold,8,axis=front)

def canopy_leaves(b,p,paint,r,n=7):
    for j in range(n):
        t=tau*j/n
        a=flat(.31*r,t+pi*.5)
        k=R(.68,1.16)
        v=flat(r*k,t,-r*.13)+p
        ridge=p+flat(.55*r*k,t,r*.37)
        for sign in [-1,1]:
            s=ridge+a*sign-X(z=r*.23)
            b.face([p,ridge,s][::sign],tilt(paint,R(.77,1.12)))
            b.face([ridge,v,s][::sign],tilt(paint,R(.98,1.32)))

def tree_detail(b,n,L,trim):
    # A walkway and a bark shelter on 04, strangling roots and a forest
    # sanctuary on 56. Secondary leaves lighten the outline of the great tree.
    for k in range(12):
        a=tau*k/12
        rad=R(12,23)
        v=flat(rad,a,R(33,49))
        b.line([flat(7,a,25),flat(rad*.83,a-.15,32),v],2.25,bark,5,.86)
        canopy_leaves(b,v,tilt(L,1.21),R(8,16),6)
        if k%2==0:
            pod=v+flat(4,a,-14.)
            b.line([v,v+flat(5,a,-7),pod],.41,malachite,4)
            gem(b,pod,1.74,wheat if n==4 else sky)
    if n==4:
        # Tree station and rope ascent.
        b.column((0,0,0),[(17,19),(18,20),(19.5,20)],[bark,hide],14)
        for k in range(7):
            a=tau*k/7
            b.bar(flat(11,a,10),flat(19,a,17),1.12,wood)
        q=B();localhouse(q,fir,hide)
        b.add(q,(-4,-13,19),.67,.04)
        ladder(b,(8,-27,-2),(8,-18,20),6,8,hide)
        stringer(b,(-16,-13,26),(12,-16,27),7,.35,3.1,ivory,[sky,paper,red])
        b.flag(12,-14,19,amber,15,9)
    else:
        for i in range(16):
            a=tau*i/16
            b.line([flat(7,a-.19,46),flat(18,a,34),flat(19+sin(a)*3,a+.13,24),
                flat(13,a+.35,12),flat(24,a+.74,-1)],R(1.18,2.96),mix(wood,malachite,.23+i%3*.12),5,.66)
        gate=B();arch(gate,9,10,3,slate,hide)
        b.add(gate,(0,-19,2))
        b.loop((0,-22,15.5),5.9,.91,gold,front,n=12)
        gem(b,(0,-22,15.5),3.5,trim)
        treads(b,0,-32,-1,16,1.13,3.,4,slate)  # stone landing

def bunker(b,c,L,trim):
    # Blast-furnace appendages. The gear belongs to the moving axle.
    b.box(0,-21.3,6.6,17,6,11,onyx,bevel=1.1)
    b.box(0,-24.4,8.2,14,.7,7.6,amber)
    for j in range(5):b.box(-5.6+j*2.8,-24.94,7.8,.75,1.1,9.4,bark)
    b.box(0,-27,6,16.3,8.7,1.,slate)
    b.box(0,-27,6.86,11.,8.3,.3,amber)
    for i in (-1,1):
        x=i*21
        b.column((x,-12,7),[(0,6),(5,6),(6,5.6),(16,5.6),(17,6),(19,5.),(21,2.6)],
                 [slate,brass,red,brass,slate,brass],9)
        b.line([(x,-12,28),(x,-12,32),(x*.65,-9,36)],1.78,brass,6)
        iris(b,(x,-17.76,18),2.82,front,ink)
        x=18*i
        b.line([(x,10,37),(i*25,11,47),(i*25,11,64)],2.85,slate,7)
        b.column((i*25,11,62),[(0,3.),(2,4.3),(4,4.3),(5,3.4)],[brass,onyx,amber],9)
        b.shard((i*25,11,65),2.,R(5,10),gold,2.,1.)
    b.loop((0,0,62),12.4,1.,gold,n=16)
    ladder(b,(9,-18,9),(8,-13,54),4.6,13)

def canoe(b,o,a,pigment,s=1.):
    q=B()
    for j in range(2):
        w=3.8+j*.5
        p=[(-17-j*2,0),(-11,-w*.72),(-4,-w),(9,-w*.85),(18+j*2,0),(8,w*.94),(-6,w),(-11,w*.72)]
        q.slab(p,j*1.3-.31,1.3+j*1.3,pigment if not j else wood)
        if j:
            for t,k in zip(p,p[1:]+p[:1]):q.bar((*t,2.61),(*k,2.61),.54,hide,4)
    for x in [-7,-1,6]:q.box(x,0,2.64,2.1,7.,.5,paper)
    q.bar((-7,-7,3),(5,7,4),.51,brass,5)
    q.bar((-7,-7,3),(-11,-11,2),1.12,plank,4)
    b.add(q,o,s,a)

def rig(b,n,trim):
    for k in [-1,1]:
        bracket(b,k*22,-14,11,13,wood)
        if n==7:b.lamp(k*22,-14,25,.5,amber)
        else:lampion(b,k*22,-14,24,.85,red)
    stringer(b,(-22,-14,24),(22,-14,24),10,.41,6.5,hide,[paper,red,trim,ivory])
    if n==7:
        canoe(b,(12,-24,1),.12,fir,.9)
        ladder(b,(-14,-24,-1),(-14,-16.4,12),7,6,plank)
        stringer(b,(24,-14,13),(25,-24,3),4,.46,1.8,wheat)
        for i in range(5):
            t=8+i*2
            b.bar((-24,t-4,11),(-35,t+1,1),.34,ivory,4)
            b.bar((-24,4,-i*.7+11),(-24,14,-i*.7+11),.29,paper,4)
    else:
        for x in [16,-13]:
            for j in range(4):
                y=-19-j*2.
                b.bar((x-4,y,5),(x+9,y,5),1.21,hide,6)
                b.bar((x-4,y,7),(x+9,y,7),1.13,wheat,6)
            for d in (x-2,x+6):b.bar((d,-26,6),(d,-18,6),.66,bark)
        barrel(b,-3,-12,12.32,.81)
        crate(b,4,-12.,12.3,5.6)
        b.bar((23,-20,3),(30,-18,28),.77,wood)
        stringer(b,(30,-18,28),(15,3,28),6,.52,2.5,ivory)
        b.flag(29,-18,25,trim,6.8,6.3)

def first_pass(row,b,rotor):
    n=row['id']
    f,e,c,t,L,trim=palette(row)
    if n==1:
        for j in range(12):
            a=j*tau/12
            b.bar(flat(19,a,8.35),flat(23.4,a,8.35),.99,ivory if j%3==0 else brass,4)
        ladder(b,(0,-23,8),(0,-11.4,38),7.3,10)
        for i in [-1,1]:
            b.bar((i*11,9,38),(i*23,13,8),.53,steel,4)
            b.bar((i*26,-4,18),(i*11,-8,33),.42,hide,4)
            b.lamp(i*10,-11.6,39,.45,trim)
        iris(b,(0,-10.7,25),5.3,front,ivory,brass)
        for j in range(4):
            a=tau*j/4+.18
            rotor.bar(flat(18,a),flat(18,a,5),.59,gold)
            rotor.line([flat(18,a,5),flat(21,a+.14,5.6),flat(24,a+.31,6.6)],.84,paper)
        b.flag(-23,14,6,sky,22,11)
        crate(b,15,-14,7.8)
    elif n==3:bunker(b,c,L,trim)
    elif n in (4,56):tree_detail(b,n,L,trim)
    elif n==6:
        # Keystones, bearing blocks and the channel passing over the wheel.
        for j in range(3):
            x=(j-1)*31
            b.box(x,-2,-3,11,20,9,c,bevel=1.36)
            b.box(x,-6,4,8,11,18,t,bevel=.68)
            b.box(x,-6,19,10,13,3,hide,bevel=.52)
            b.box(x,-8,25,10,4,7,plank,bevel=.84)
        for j in range(13):
            x=-34+j*5.6
            b.box(x,-7.2,37.8,5.14,4.,2.65,tilt(t,.8+.08*(j%3)),bevel=.37)
        b.box(-2,0,37.7,68.,6,.7,lake)
        for j in range(6):
            b.bar((-32+11*j,-1.3,38.43),(-25+11*j,-1.24,38.43),.24,sky,4)
        rail(b,(-32,7,39),(34,7,39),9,4.5,.38)
        rotor.loop((0,-3.34,0),13.65,.78,brass,front)
    elif n in (7,22):rig(b,n,trim)
    elif n==8:
        # Crescent suspended between the two limestone piers.
        b.loop((0,-3,30),8.1,2.18,gold,front,n=19,start=.4,part=.75)
        gem(b,(2,-3,31),3.,sky)
        for j in range(7):
            a=pi*(.08+.14*j)
            b.column((23*cos(a),-7.3,23+sin(a)*23),[(0,2.39),(1,2.1)],gold if j==3 else paper,8,axis=front)
        b.column((0,0,0),[(-5,16),(3,15),(4,14),(5,12)],[c,paper,lake],11)
        treads(b,0,-21,-1,19,1.54,3.,4,c)
        for k in (-1,1):gem(b,(k*23,-9,16),3.7,sky)
    elif n==9:
        for k in [-1,1]:
            b.bar((-15+k*4,-12,29),(-11+k*4,-22,1),.82,bark)
            rail(b,(k*16,-12,32),(k*16,11,32),3,5.7,.47)
        b.box(5,-16,30.8,22,6.4,1.4,plank)
        b.bar((9,-16,32),(9,-16,41),.96,brass)
        b.column((9,-16,41),[(-1,1.67),(2,1.51),(7,2.5),(9,3.26),(11,3.32),(11.51,2.71)],
                 [onyx,brass,onyx,brass,sky],8,axis=(.24,-1,.4))
        rail(b,(-7,-17.8,32),(3,-17.8,32),2,5.3,.41)
        stringer(b,(11,0,61),(-14,8,47),6,.32,2.,ivory,[amber,silver])
        b.lamp(-9,-13,32,.53)
        barrel(b,10,-11,7.9)
    elif n==10:
        b.box(-15,-12,20,27,4,1,wood)
        for i in range(9):
            x=-27+3*i
            b.face([(x,-15,21),(x+3,-15,21),(x+1,-15,24)],silver)
        b.bar((-29,-15,21),(-2,-15,21),.84,steel)
        b.column((13,10,32),[(0,3.3),(11,2.7),(12,3.4),(14,3.4),(16,2.)],[bark,brass,bark,ink],7)
        for z in [29,30.4]:
            b.bar((-32,9,z),(-11,9,z-8),1.05,hide)
        for x in [-32,-25]:b.bar((x,9,2),(x,9,29),1.46,wood)
        rotor.loop((0,-3.78,0),14.35,.78,brass,front)
        rotor.column((0,0,0),[(-5,2.62),(5,2.63),(6.5,2.25)],[slate,gold],9,axis=front)
    elif n==11:
        for u in [-1,1]:
            x=u*22
            for z in [5,19,30]:b.box(x,-.12,z,12.6,25.7,2.14,brass,bevel=.48)
            b.box(x,-12.36,7,4,1.,20.1,ivory)
            for i in range(8):b.box(x+(-.41 if i%2 else 0),-13,8.1+i*2.5,2.1+i%2,.41,.84,red if i%4==3 else onyx)
            b.bar((u*14,-4,2),(u*14,-4,31),.81,gold)
            for i in range(5):b.bar((u*16,-4,5+5*i),(u,-4,5+5*i),.47,amber,5)
        b.box(0,5,31,36,7,2.51,plank)
        rail(b,(-23,8,33),(23,8,33),6)
        rotor.loop((0,-1.,0),7.3,.75,gold,front)
    elif n==12:
        for j in range(18):
            a=j*tau/18
            b.bar(flat(7,a,35),flat(24,a,39),.86,tilt(L,1.19),5,.5)
            if j%3==0:
                p=flat(24,a,39)
                b.bar(p,p-X(z=7),.31,ivory,4)
                gem(b,p-X(z=7),1.51,sky)
        for j in range(12):
            a=tau*(j+.37)/12
            r=R(16.5,21)
            b.column(flat(r,a,54.8-(r-14)*.66),[(0,1.35),(1,1)],wheat,6)
            p=flat(R(8,18),a,1.2)
            canopy_leaves(b,p,mix(malachite,trim,.4),6.5,5)
        for j in range(5):
            a=j*tau/5
            b.shard(flat(12,a,0),2.,R(9,21),sky,1.7,1.,5)
    elif n==13:
        for j in range(24):
            a=tau*j/24
            b.bar(flat(16 if j%3==0 else 20,a,8.1),flat(23.5,a,8.1),.81,
                  gold if j%3==0 else wheat,4)
        b.loop((0,0,8.27),15,.56,brass,n=28)
        for i in range(5):
            a=tau*i/5
            gem(rotor,flat(18,a,4.*sin(a)),2.,red if i%2 else silver)
        for k in range(4):
            a=tau*k/4
            v=flat(25,a,6)
            b.lamp(v.x,v.y,6.,.46,amber)

def pearl(b):
    # Lower ribbed valve with a luminous interior and a seated pearl.
    coralpaint=col('ef8c7d')
    for i in range(15):
        a=pi*i/14
        v=flat(32.,-a,3.5)
        b.line([(0,4.,5),v*.61+X(z=1.),v+X(z=6.3)],2.77,mix(coralpaint,ivory,.46 if i%2 else .73),6,2.4)
        if i:
            b.face([X(0,4,4),v+X(z=6),prev+X(z=6)],ivory if i%2 else paper)
        prev=v
    for i in range(10):
        v=flat(27,-pi*(i+.5)/10,8.6)
        b.stone(v.x,v.y,v.z,1.86,2.39,one([silver,paper,sky]),n=7,d=1,noise=.04)
    # Nacre filigree along the lip of the upper valve.
    for i in range(10):
        a=pi*i/10;d=a+pi/10
        b.bar((36*cos(a),16,3+36*sin(a)),(36*cos(d),16,3+36*sin(d)),1.23,ivory,6)
    for j in range(3):
        a=(j+1)*pi/4
        b.bar((10*cos(a),4.,4+10.*sin(a)),(34*cos(a),8.8,4+34*sin(a)),1.,coralpaint,5)
    b.stone(-6,-17,24,2.57,2.15,silver,n=7,d=.9)
    gem(b,(-10,-19,20),1.69,sky)

def canal_lock(b,rotor,t):
    # Paddies on two levels, with a raised trough feeding the wheel.
    for i in range(3):
        x=-17.-i*3.;y=-6.+i*8.
        h=5.6+i*3.2
        b.box(x,y,0,19.,10.,h,wood,bevel=.31)
        b.box(x,y,h-.13,17.,8.6,.56,lake,bevel=.19)
        for k in range(4):
            px=x-7+k*4.5
            b.bar((px,y,h),(px-.6,y,h+3.),.29,malachite,4)
            b.bar((px-.5,y,h+2.),(px+.81,y,h+4.),.34,wheat,4)
    for i in range(3):
        b.box(-22+10*i,-14,9,10.3,9,3.41,hide,bevel=.32)
        b.box(-22+10*i,-14,12.2,10.,6,.72,blue)
    rail(b,(-22,-21,10),(-2,-21,11),3,4.)
    b.bar((-18,-16,2),(-18,-16,10),1.24,bark)
    rotor.loop((0,3.42,0),16,.93,brass,front)
    rotor.loop((0,-3.69,0),16,.93,gold,front)
    for k in range(10):
        a=k*tau/10
        rotor.bar((13*cos(a),-2.7,13*sin(a)),(16*cos(a),-3.7,16*sin(a)),1.07,brass)

def second_pass(row,b,rotor):
    n=row['id']
    f,e,c,t,L,trim=palette(row)
    if n==14:pearl(b)
    elif n==15:
        # A split line of molten gold winds up the obsidian.
        for k in range(3):
            a=tau*k/3+.1
            b.line([flat(26,a,9),flat(21,a+.39,22),flat(13,a+.13,44),
                    flat(12,a-.22,52)+X(7,-3,0),X(9,-4,76)],.92,gold,5,.38)
        for i in range(11):
            a=i*tau/11
            v=flat(29.,a,2.)
            b.shard(v,2.14,R(6,12),amber,-3.4*cos(a),-3.4*sin(a))
        b.loop((7,-4,58),11.65,.82,gold,(-.62,.5,1.),n=21)
        gem(b,(9,-4,77.5),3.35,wheat)
    elif n==16:
        for j in range(12):
            a=tau*j/12
            m=X(cos(a),0,sin(a))
            u=X(-sin(a),0,cos(a))
            rotor.face([m*20+u*2.6,m*(28 if j%3 else 31),m*20-u*2.6],
                gold if j%2 else amber)
            rotor.bar(m*21,m*(27 if j%3 else 30),.51,brass,4)
        gong(rotor,(0,-4.3,0),6.7,red)
        b.loop((0,0,4),23.,1.,wheat)
        for j in range(7):
            a=tau*j/7
            m=flat(24,a,26.)
            b.column(m,[(0,4),(2,4.8),(3.7,3.8),(5.,2.)],[brass,gold,wheat],7)
        treads(b,0,-34,-1,18,1.36,3.,6,t)
    elif n==17:canal_lock(b,rotor,t)
    elif n==18:
        for j in range(3):
            a=tau*j/3+.23
            w=B()
            for side in [-1,1]:
                y=4.5*side
                w.bar((13,y,8),(33,y,2),1.64,plank,5)
                w.bar((30,y,-1),(30,y,7),1.32,brass,6)
                w.bar((19,y,7),(19,y,22),1.11,bark,5)
            w.face([(13,-4.4,8.4),(32,-4.4,2.4),(32,4.4,2.4),(13,4.4,8.4)],lake)
            w.bar((16,0,7.65),(30,0,3.29),.64,sky,4)
            w.box(20,0,15,1.3,12,7.75,wood)
            b.add(w,a=a)
        b.loop((0,0,17),14.,1.4,brass)
        for i in range(12):gem(b,flat(16,tau*i/12,17),1.5,gold)
    elif n==20:
        # Two storeys of pendant lights, a drum, and the gatehouse stair.
        for z,s in [(15.,1.),(33.,.81)]:
            for x in [-17,17]:
                lampion(b,x*s,-18*s,z+2,.64*s,red if z<20 else gold)
        q=B()
        for x in (-5,5):q.bar((x,0,2),(x,0,12),.81,brass)
        q.bar((-6,0,12),(6,0,12),.91,gold)
        gong(q,(0,-.1,8),4.5,red)
        b.add(q,(22,-9,0),1.23,.16)
        treads(b,0,-31,-.5,15,1.5,2.25,6,t)
        for sign in [-1,1]:
            b.bar((sign*8,-32,5),(sign*8,-17,13),.67,red)
            for y,z in [(-31,0),(-25,3),(-18,7)]:bracket(b,sign*8,y,z,6,red)
        for i in range(10):
            v=flat(R(19,30),R(0,tau),0)
            canopy_leaves(b,v,amber,4,5)
    elif n==21:
        stringer(b,(-21,-5.,32),(0,-6,27),6,.83,2.2,hide,[ivory,paper,red])
        stringer(b,(0,-6,27),(21,-5.,32),6,.83,2.2,hide,[red,paper,ivory])
        gong(b,(0,-6.,34),3.72,red)
        for s in [-1,1]:
            lampion(b,29*s,-3,44,.86)
            for i in range(4):
                x=s*(21.+i*3);y=7+i*2
                h=R(16,37)
                b.bar((x,y,-3),(x+1,y,h),1.37,fir,6,1.)
                for z in range(5,int(h),7):
                    b.bar((x+.6,y,z),(x+.6,y,z+1),1.58,malachite,5)
                canopy_leaves(b,X(x+1,y,h),L,6,6)
        treads(b,0,-32,-1,23,1.98,3.11,5,mix(slate,t,.27))
        for i in range(7):
            y=-7+3*i
            b.box(0,y,7.84,20.,2.73,.69,slate if i%2==0 else steel)

def geode(c,t,L,trim):
    b=B()
    rotor=B()
    b.column((0,0,0),[(-6,25),(3,27),(6,24),(9,24),(10,20),(10.5,17)],
             [c,t,mix(ink,L,.37),blue,sky],11,dapple=True)
    for j in range(11):
        a=-.42+(pi+.84)*j/10
        r=25.+2*sin(j)
        h=23.+27*sin(pi*j/10)+R(-3,4)
        b.shard(flat(r,a,-5),R(7.,10.),h,one([c,t,L]),-3*cos(a),5*sin(a),6)
        b.shard(flat(r+7.,a,-4),4.,h*.65,one([c,t]),7*cos(a),5*sin(a),6)
        if j%2==1:
            b.shard(flat(r-5.,a,5),3.7,h*.46,mix(t,sky,.39),-6*cos(a),-3*sin(a),6)
    for i in range(12):
        a=pi+i*pi/11
        b.shard(flat(27,a,-3),R(4,6),21-10*sin(pi*i/11),mix(t,paper,.36),3*cos(a),6*sin(a),5)
    b.shard((4,26,1),9.,57.,L,0,2,n=7)
    rotor.column((0,0,0),[(-16,.13),(-3,9.),(1,9.8),(17,.16)],
                 [lake,sky,mix(silver,sky,.56)],7,dapple=True)
    rotor.loop((0,0,0),13.24,.88,paper,(.47,.4,1),n=23)
    for j in range(3):
        a=j*tau/3
        gem(rotor,flat(12,a,5.6),1.63,sky if j else gold)
    return b,rotor,(0.,-2.,28.),1

def mine_cage(b):
    # Suspended ore cart, cable returns and the deck above the pit.
    b.column((0,0,0),[(-6,22),(2.,22),(3.,17),(3.15,15.)],[bark,brass,ink],10)
    for i in [-1,1]:
        b.bar((i*6,-12,23),(i*6,-12,54),.74,steel,5)
        b.bar((i*7,7,3),(i*6,7,54),.45,onyx,4)
        b.bar((i*5,7,58),(i*5,-11,58),.44,steel)
        b.bar((i*6,-5,11),(i*6,-5,23),.68,brass,5)
        b.bar((i*6,-16,11),(i*6,-16,23),.68,brass,5)
        b.box(i*6,-10.5,22.6,1.22,13,1.01,brass)
        b.box(i*6,-10.5,9,1.33,14,6.,wood)
    b.box(0,-11,9,14,13,2.,wood)
    b.box(0,-16.9,11,14.5,1.51,5.,hide)
    for y in [-17,-5]:
        b.box(0,y,15,14.7,1.29,1.,gold)
        b.box(0,y,22.75,14,1.18,1.,brass)
    for j in range(6):
        b.stone(-3+j%3*3,-8-j//3*4.,14.,2.85,R(2.,5.),one([amber,slate,paper]),n=5)
    rail(b,(-16,9,46),(16,9,46),5)
    ladder(b,(17,-21,-2),(17,-9,46),5.5,13,wheat)
    b.lamp(12,-13,46,.62,amber)

def vault(b,c,t,trim):
    # A limestone apse around a shallow pool. Open the middle arch to the
    # front, leaving the points to form buttresses on the sides.
    arch(b,20,25,7.3,c,t,1)
    for k in [-1,1]:
        b.column((k*21,-8,1),[(0,5),(9,6),(12,4),(23,3.3),(25,4.2),(28,5),(43,.28)],
                 [c,t,c,t,ivory,t],7)
        b.lamp(k*21,-13.,12.,.83,sky)
        b.shard((26*k,8,-7),7.88,46.,c,5*k,-4.,6)
        b.shard((25*k,-13,-4),6.,27.,t,6*k,-6.,6)
        b.shard((23*k,13,-4),4.,34.,trim,-4*k,-6.,6)
    for i in range(7):
        x=-13.+i*4.333
        b.column((x,-1,41),[(0,3.9),(6,2.8),(R(9,15)+4*(i%2),.29)],t,7,axis=(0,0,-1))
    b.column((0,0,0),[(-8,22),(3,21),(5.,19),(5.8,16),(6.2,15.6)],[c,t,fir,lake],12,dapple=True)
    b.loop((0,-.5,6.41),11.41,.43,sky,n=17)
    b.column((0,0,6),[(0,6.6),(4,3.41),(7,5.13),(9.,5.)],[c,hide,trim],8)
    gem(b,(0,0,19.8),4.,sky)
    treads(b,0,-29,-1.,12.,1.43,2.94,5,t)
    for j in range(3):
        v=(-9+j*9,2.,43+2.*j)
        b.shard(v,4.,11+6*(j%2),t,(j-1)*3,0)

def third_pass(row,b,rotor):
    n=row['id']
    f,e,c,t,L,trim=palette(row)
    if n==23:
        for side in [-1,1]:
            x=side*21
            b.column((x,-8,-3),[(0,8.4),(10,8.5),(12,7.5),(25,6),(29,7.2),(32,7.7),(34,7.8),(42,.81)],
                     [slate,t,c,fir,slate,silver,silver],8,dapple=True)
            b.lamp(x,-14,19,.71)
            gong(b,(x,-15.2,11),4.92,red)
            for i in range(5):
                b.column((side*(3+i*3.8),-7,40),[(0,1.64),(R(6,13),.12)],
                         mix(silver,L,.38),5,axis=(0,0,-1))
            b.bar((side*15,-2,3),(side*15,-2,40),1.28,brass,5)
        b.box(0,0,45.,44,11,3.21,slate,bevel=.69)
        for i in range(6):b.box(-19+i*7.55,0,47.,5.48,12.,3.02,silver,bevel=.8)
        for s in [-1,1]:
            b.line([(s*19,-6,31),(s*11,-5,26),(0,-5,24)],.53,brass,4)
        lampion(b,0,-6,24.,1.,gold)
    elif n==24:mine_cage(b)
    elif n==26:
        for i in range(5):
            a=tau*i/5+.38
            b.shard(flat(11,a,29),R(2.5,4.5),R(9,19),mix(L,wheat,.4),-6*cos(a),-6*sin(a),6)
        b.line([(21,-7,8),(26,-9,11),(26,-9,39),(15,-9,39),(6,-9,28)],2.9,brass,8)
        for z in [12,16,32,36]:b.column((26,-9,z),[(0,4),(1,4)],steel,7)
        b.column((23,-19,-1),[(0,6),(4.,6),(7.,4.3),(22.,4.2),(24.,5.4),(26.,5.4),(32.,3.4)],
                 [onyx,brass,red,brass,gold,slate],8)
        b.bar((23,-19,24),(26,-9,24),2.,brass)
        iris(b,(23,-22.9,13),3.14,front,ivory,onyx)
        b.bar((23,-24.53,13),(24.91,-24.53,14.6),.57,red)
        b.bar((-30,-16,37),(-30,-24,36),2.5,steel)
        b.loop((0,0,33),13,.75,gold,n=13)
    elif n==27:
        for side in [-1,1]:
            # Curved cloth in front of the woodwork. The older sheets form
            # the two rear fins, visible from the reverse orbit.
            origin=X(0,-12.5,17)
            tip=X(27*side,-13,32)
            mast=X(0,-12.5,52)
            def line_at(i,j):
                v=j/4
                d=origin.lerp(mast,i/6)
                return d.lerp(tip,v)+X(0,-4.*sin(pi*v)*(1-.22*abs(i-3)),0)
            for i in range(6):
                for j in range(4):
                    pts=[line_at(i,j),line_at(i,j+1),line_at(i+1,j+1)]
                    if j==3:pts=pts[:2]
                    pts.append(line_at(i+1,j))
                    b.face(pts[::side],red if i==2 else (ivory if side==1 else amber))
            for i in range(0,7,2):b.line([line_at(i,j) for j in range(5)],.49,brass,4)
            if side==1:
                b.bar((0,-12.,16.),(0,-12.,54),.89,wood,5)
                b.bar((0,0,49),(0,-12.,49),1.38,wood,6)
                b.bar((0,0,22),(0,-12.,22),1.02,bark,6)
            b.bar((side*26,2,30),tip,.68,wood,5)
            for j in range(5):
                p=X(0,-.5,20.+j*6.)
                m=X(26.*side,1.78,30.)
                b.bar(p,m,.61,brass,5)
            stringer(b,(0,0,57),(side*31,3,3),9,.52,3.8,ivory,[red,wheat,amber])
            bracket(b,side*31,3,-5,8)
            b.bar((side*26,2,30),(side*14,12,6),.53,wheat,4)
        b.bar((-19,-8,19),(19,-8,19),.83,brass)
        gong(b,(0,-9,15),6.,red)
        for i in range(3):b.bar((-25,-18+i*3,1.),(-7,-18+i*3,1.),1.42,paper)
    elif n==28:
        for k in range(8):
            a=k*tau/8
            p=flat(24,a,37)
            b.column(p,[(-1,4.38),(2,3.74),(3,3.42),(5,2.67)],[c,brass,ivory],7)
            b.line([p+X(z=3),flat(21,a,46),flat(14,a,50),flat(9,a,51)],1.28,paper,6,.82)
            b.face([flat(24,a,37),flat(24,a+pi/4,37),flat(21,a+pi/4,46),flat(21,a,46)],lake if k%2 else fir)
            if k%2:gem(b,flat(25,a,42),2.38,trim)
            b.bar(flat(17,a,13),flat(6,a,16),.42,sky,4)
        b.loop((0,0,51),9.,1.19,gold,n=16)
        b.loop((0,0,13.3),12,.5,ivory,n=19)
        treads(b,0,-36,-.3,15,1.9,3.,5,t)

def honey(b,L):
    # A skepped hive, roped between two glazed combs. The yellow mark on
    # the landing board is smaller than the mission ring.
    for i,r in enumerate([16.96,17.,16.76,16.4,16.,13.5,10.6]):
        b.loop((0,0,26+i*3.41),r,.86,tilt(wheat,.94 if i%2 else .83),n=20)
    b.column((0,-16.9,31),[(0,4.5),(1.,4.36),(1.4,3.5)],[brass,ink],9,axis=front)
    b.box(0,-20.55,25.82,14,10.1,1.5,hide,bevel=.5)
    for u in [-1,1]:
        for j in range(5):
            x=u*(17.+j%2*4.91)
            z=22+j*3.
            b.column((x,-6,z),[(-4.,3.65),(-3.3,3.5),(1.,3.5),(2.15,2.91)],[hide,amber,wheat],6,axis=front)
            b.column((x,-8.35,z),[(0,2.42),(.48,2.15)],amber if j%2 else gold,6,axis=front)
        # An oversized carving of the local bee on the landing board.
        b.stone(4*u,-20,29,1.9,1.2,silver,n=6,noise=.09)
    b.column((0,-19,28),[(-3.6,.2),(-2.,1.62),(-1.13,1.67),(.35,1.67),(1.33,1.64),(2.29,1.22),(3,.54)],
             [ink,amber,onyx,gold,onyx,brass],7,axis=front)
    for i in range(7):
        a=tau*i/7
        v=flat(26,a,4.)
        for j in range(4):
            p=v+flat(2,tau*j/4)
            b.stone(p.x,p.y,p.z,2.13,2.8,L,n=5,noise=.12)
        gem(b,v+X(z=2.9),1.84,wheat)

def pots(b,c,t):
    # Painted slips and a glazed neck on the central amphora.
    for z,r,paint in [(28,16,brass),(32,15.7,fir),(34,14.8,ivory),(37,12.76,blue),(42,8.,red),(47,7.53,ivory)]:
        b.loop((0,0,z),r,.74,paint,n=18)
    for i in range(16):
        a=tau*i/16
        v=flat(15.8,a,31)
        b.face([v,flat(15.8,a+.13,31),flat(16.6,a+.076,28.4)],ivory)
    b.column((0,0,50),[(0,8),(.46,8.4)],bark,12)
    b.loop((0,0,50.4),9.1,.79,gold,n=12)
    for i in range(3):
        d=flat(17,tau*i/3)
        b.loop(d+X(z=15),10.8,.8,red if i==0 else lake,n=12)
        b.column(d+X(z=22),[(0,6.4),(.36,6.14)],bark,10)
    # Throwing table and unfired bowls to the south.
    b.box(5,-23,5.,21.,8.,6.42,wood,bevel=.5)
    for i in range(3):
        b.column((-2+i*7,-23,11.4),[(0,1.6),(1.,1.7),(3.,3.),(3.37,2.86)],[brass,c,t],8)

def reef_arch(b,c,t,L):
    for s in [-1,1]:
        x=22*s
        for j in range(5):
            b.stone(x+R(-8,8),R(-13,-9),R(1,8),R(2.,4.1),R(2.33,5.2),one([t,paper,c]),n=6)
        q=B();coral(q,L,14.)
        b.add(q,(x,-14.,4),.65)
        b.bar((s*20,-2,7),(s*18,-3,17),1.65,slate)
    canoe(b,(-6,-16,1),-.2,red,.75)
    for k in range(2):
        r=17.+4.*k
        b.loop((0,-5,.7),r,.69,sky if not k else silver,(0,0,1),n=17,start=3.24,part=.41)
    stringer(b,(-21,-7,22),(21,-7,22),10,.51,4.26,hide,[lake,wheat,amber,paper])
    gong(b,(0,-6.,29),4.,blue)

def bloom(c,t,L):
    b=B()
    b.column((0,0,0),[(-9,27),(1,25),(5,21),(7,22)],[c,t,ivory],9,dapple=True)
    # Folded petals. Each has a pale, angular ridge and a warm underside.
    for k,(sx,h,yaw) in enumerate([(37,19,0),(27,28,.32),(16,39,.11)]):
        count=11-k*2
        for i in range(count):
            a=tau*i/count+yaw
            base=flat(3,a,k*5.)
            r=R(.91,1.13);w=flat(10.-k,a+pi*.5)
            tip=flat(sx*r,a+.11,h*R(.85,1.11))
            edge=flat(sx*r*.82,a+.05,h*.76)
            center=flat(sx*r*.44,a,h*.93)
            back=flat(sx*r*.79,a,h*.28)
            inside=mix(L,wheat,.35+.21*k)
            for s in [-1,1]:
                side=edge+s*w
                b.face([base,center,side][::s],mix(c,inside,.47))
                b.face([center,tip,side][::s],tilt(inside,1. if s==1 else .82))
                b.face([base,side,back][::s],mix(c,t,.48))
                b.face([back,side,tip][::s],t)
                b.bar(side,tip,.46,ivory,4)
    for i in range(7):
        a=tau*i/7
        b.shard(flat(7,a,4),3.2,R(31,42),mix(t,gold,.58),-2.*cos(a),-2.*sin(a),6)
    return b

def cairn(b,trim):
    for i in [-1,1]:
        x=i*28
        bracket(b,x,-8.,-1.,24,wood,red)
        stringer(b,(0.,0.,55.),(x,-8.,23.),9,.44,8.1,wheat,[red,ivory,blue,amber,malachite])
        b.bar((x,-8,14),(x+i*3,-15,1),.46,brass)
    for k in range(2):
        h=5+6*k
        b.loop((0,0,h),20-k*2.,.97,hide,n=14)
    for j in range(9):
        a=j*tau/9+.24
        P=flat(23.,a,1)
        b.shard(P,1.8,6,trim,0,0,5)
    # River gauge and two arrows point down the navigation channel.
    bracket(b,10,-20,0,24)
    for k in range(2):
        face=B()
        face.slab([(-7,-1),(7,-1),(10,0),(7,1),(-7,1)],-2.,2.,paper if k else red)
        b.add(face,(10,-20,15+6*k),a=(pi if not k else -.68))

def quay(b,n,trim):
    for x in [-26.,-13.,0.,13.,26.]:
        b.column((x,-22.,0.),[(-4.,1.7),(5.,2.),(6.,2.21),(9.,2.21),(10.,1.82)],[wood,brass,bark,paper],7)
        b.loop((x,-22,7.8),2.11,.46,ivory,n=8)
    stringer(b,(-26,-22,9),(-13,-22,9),5,.31,2.76,ivory)
    stringer(b,(-13,-22,9),(0,-22,9),5,.31,2.43,ivory)
    b.line([(-27,-22,8.7),(-28,-14,8),(-20,-4,12)],.54,ivory,5)
    b.line([(26,-22,8.7),(25,-11,7.1),(21,1,12)],.54,ivory,5)
    if n==35:
        crate(b,16,-17,4.94,6.1,amber)
        crate(b,23,-17,4.94,5.2)
        b.box(-9,-17,5.,11,6.5,2.5,silver,bevel=.6)
        barrel(b,7,-17,5.,.77,red)
        b.lamp(-20,-17,5.,.72,amber)
        b.loop((-25,-20,19),3.51,.88,paper,front,n=13)
    else:
        for s in [-1,1]:
            b.line([(-10,4*s,33),(-11,4*s,50),(32,-4,44),(0,6*s,38)],.66,steel,4)
        b.box(-12,0,41.5,12,13,7.81,slate,bevel=.72)
        b.box(-12,-6.6,43.7,11.5,.61,3.,amber)
        b.box(0,0,42,19.,17,2.31,brass,bevel=.57)
        b.bar((-16,0,49.3),(0,0,49.3),1.11,fir)
        b.column((33,-4,16),[(0,2.6),(3,2.79),(5.,1.93)],[gold,brass],7)
        b.loop((33,-4,13),3.,.69,steel,front,n=14,part=.85)
        crate(b,28,-16,4.86,6.95)
        crate(b,19,-16,4.86,7.22,red)
        crate(b,23,-16,12.,6.19)
        b.flag(-12,-1,47,trim,14,10,-1)

def delta(b,rotor):
    for j in range(6):
        a=j*tau/6
        q=B()
        inset(q,0,-17.,9.,3.51,7.1,onyx,paper)
        inset(q,0,-14.,28.,2.71,6.2,lake,brass)
        b.add(q,a=a)
    b.bar((0,-8,40),(0,-18,40),2.16,bark)
    rotor.column((0,-3.3,0),[(0,5),(1,4.3),(4,2.1)],[fir,gold],8,axis=front)
    for i in range(5):
        a=tau*i/5
        def v(r,s):return X(r*cos(s),-.51,r*sin(s))
        for k in range(3):
            rotor.bar(v(14+7*k,a),v(14+7*k,a+.58),.64,hide,4)
        rotor.bar(v(12.,a+.58),v(28.,a+.58),.72,wood,4)
    q=B();localhouse(q,plank,paper)
    b.add(q,(-21.,6.,0.),.7,-.39)
    for j in range(3):barrel(b,-18+j*4.,-14,3,.63)

def turbine_cover(b,rotor,trim):
    # Propeller within a stationary brass shroud.
    for y in [-32.,-20.]:
        b.loop((0,y,31),24.9,1.29,steel,front,n=26)
    for j in range(12):
        a=tau*j/12
        b.bar((25*cos(a),-32,31+25*sin(a)),(25*cos(a),-20,31+25*sin(a)),.62,gold,5)
        if j%3==0:
            p=X(25*cos(a),-32,31+25*sin(a))
            b.column(p,[(0,1.62),(1,1.62),(1.6,.78)],[brass,trim],6,axis=front)
    for side in [-1,1]:
        b.bar((side*20,-14,6),(side*24,-20,28),1.96,onyx,6)
        b.bar((side*19,11,2),(side*24,-20,30),1.56,brass,6)
    rotor.column((0,0,0),[(-6,3),(3,5),(7,4),(11,.7)],[onyx,gold,trim],9,axis=front)
    rotor.loop((0,-3.,0),18.17,.94,brass,front)

def marsh(c,t,L,trim):
    b=B()
    # Canvas shelter on a reed platform with a signal fire visible between
    # the two shelter frames.
    for x in range(-23,25,4):
        b.box(x,2,5.1,3.92,36,2.13,tilt(plank,R(.69,1.16)),bevel=.28)
        for y in [-14,17]:
            b.bar((x,y,-7),(x,y,8),1.05,wood)
    for s in [-1,1]:
        tent=B()
        for u in [-1,1]:
            for y in [-9,8]:
                tent.bar((u*9,y,0),(u*-1.2,y,15.34),.77,bark,5)
            for j in range(4):
                a=-8+j*4.
                tent.face([(0,a,14),(u*9,a,0),(u*9,a+4,0),(0,a+4,14)][::u],paper if j==1 else fir)
            tent.face([(0,-8,14),(u*2,-8,1),(u*9,-8,0)][::u],hide)
            tent.bar((u*9,-8,1),(u*10,-11,0),.52,wheat)
        tent.bar((0,-10,14),(0,9,14),.91,brass)
        b.add(tent,(13*s,8,7),.92,.27*s)
    for j in range(10):
        a=tau*j/10
        b.stone(8.4*cos(a),-9+5.8*sin(a),7.8,2.1,2.,one([c,t,slate]),n=5)
        b.bar((6.5*cos(a),-9+5*sin(a),8),(cos(a),-9+sin(a),13),1.5,bark,5)
        b.shard((4*cos(a),-9+3*sin(a),9),2.61,R(7,14),amber if j%2 else red,-cos(a),2.)
    b.shard((0,-9,11),3.82,14.,gold,1.,2.,6)
    b.shard((1,-11,11),2.44,7.,wheat,-2.,2.,6)
    for s in [-1,1]:
        bracket(b,s*21,0,6,25)
        b.lamp(s*21,0,32,.6,gold)
        barrel(b,s*18,-10,7.13,1.03)
        for j in range(9):
            x=(25+R(0.,5.))*s;y=R(-14,16)
            h=R(6,17.)
            b.bar((x,y,-4),(x+1,y,h),.64,L,4)
            b.bar((x+1,y,h-2),(x+1,y,h+2.1),1.02,hide,5)
    stringer(b,(-21,0,28),(21,0,28),12,.45,2.8,wheat,[ivory,amber,trim])
    ladder(b,(-13,-24.,-1),(-13,-16,8),7,5)
    b.flag(0,14,7,trim,34,12)
    return b

def minaret(b,c,t,trim):
    for i in range(10):
        a=tau*i/10
        q=B()
        inset(q,0,-12.64,18.,4.,12.,fir,gold)
        q.bar((0,-13,19),(0,-13,26.3),.33,sky,4)
        b.add(q,a=a)
        # Ornaments around the copper dome.
        b.line([flat(13,a,55),flat(10.2,a,60),flat(6.1,a,64),flat(1.,a,69)],.53,wheat,4)
    for i in [-1,1]:
        q=B();arch(q,6,8,1.9,t,paper)
        b.add(q,(i*15,-12.,8),.93,.37*i)
        b.column((i*15,-12,22),[(0,6),(4,5.2),(7.,1.)],[lake,gold],8)
        b.lamp(i*18,-17.,5,.4,amber)
    inset(b,0,-14,8.,7.2,11.,onyx,brass)
    treads(b,0,-28,-.8,13.,1.75,3.,5,t)
    gem(b,(0,0,73),1.41,trim)

def fan(b,t,L,trim):
    # Secondary fan branches form irregular windows of water between the ribs.
    for j in range(8):
        a=(j-4)*.25
        def ray(a,dist):return X(42*sin(a)*dist,5+sin(a*17)*2,49*cos(a)*dist)
        for k in range(3):
            d=.4+.16*k
            p=ray(a,d);q=ray(a+.25,d+.08)
            w=p.lerp(q,.5)+X(0,-.63,1.48)
            b.line([p,w,q],.89,L,5)
            b.line([w,ray(a+.13,d+.17)],.67,mix(L,paper,.26),5)
        tip=ray(a,1)
        for u in [-1,1]:
            v=tip+X(3*u,1,5.1 if j%2 else 8.)
            b.bar(tip,v,1.26,trim,5,.81)
            gem(b,v,1.72,one([trim,amber,t]))
    for k in range(12):
        a=tau*k/12
        p=flat(23.,a,2.)
        q=B()
        for j in range(3):
            q.column((j*2.,0,0),[(0,1.45),(5+j*.71,1.8),(6+j*.71,1.4),(6.3+j*.71,.76)],
                     [malachite,t,ink],6,axis=(.24*(j-1),0,1))
        b.add(q,p,a=a)

def bearings(n,b,rotor,pivot,axis):
    """Axle clearances in Blender space. Align fixed seats to rotating hubs.

    The end of the spindle is set back from the back plate. A small gap
    prevents depth fighting when a wheel is turned or viewed end on.
    """
    if not axis:return b,rotor,pivot,axis
    # These are local to each model. The two paddle wheels must clear both
    # the deck and the supporting logs. They have different seats.
    if n==1:pivot=(0.,0.,57.24)
    elif n==12:pivot=(0,0,63)
    elif n==13:pivot=(0,0,46.)
    elif n==16:
        rotor=B().add(rotor,scale=.79)
    elif n==41:pivot=(0,0,65.)
    elif n==46:pivot=(0,0,47.3)
    elif n==47:pivot=(0,0,48.76)
    elif n==52:
        pivot=(0,0,67.25)
        rotor.column((0,0,-1.8),[(0,3.9),(1.6,4.3),(4.3,3.7),(5.5,1.7)],[bark,brass,gold],9)
    elif n==57:
        pivot=(0,0,53)
        b.column((0,0,28),[(0,3),(3,3.7),(5,3.1),(8,1.9)],[brass,lake,gold],8)
    elif n==58:
        pivot=(0,0,41.5)
        rotor=B().add(rotor,scale=.9)
    seats={
        3:(0.,-29.,23.,-16.),
        6:(0.,-18.,18.,-7.),
        10:(16.,-26.,26.8,3.),
        11:(0.,-8.,28.,-1.),
        16:(0.,-34.,35.,0.),
        17:(16.,-23.,27.,2.),
        24:(0.,-20.,51.,3.),
        26:(-30.,-31.,35.,-19.),
        29:(0.,-20.,35.,-14.),
        36:(0.,-26.,40.,-9.),
        37:(0.,-26.,31.,-8.)
    }
    if axis==2:
        x,y,z,end=seats[n]
        pivot=(x,y,z)
        back=max(v[1] for v in rotor.v if v[0]**2+v[2]**2<7.6**2)
        limit=y+back+.23
        assert limit<end
        b.bar((x,limit,z),(x,end,z),1.47,slate,8)
        b.bar((x,limit+.14,z),(x,min(end,limit+2.2),z),2.63,brass,8)
        if n in (10,17):
            b.line([(x-6,-10,7),(x,-9,z),(x+7,-6,7)],1.57,wood)
            b.bar((x,-5,z),(x,-14,11),1.2,brass)
        if n==16:
            b.line([(-8,-24,1),(0,-24,z),(8,-23,1)],1.31,brass)
            b.bar((0,-23,2),(0,-23,z),2.8,wood)
    return b,rotor,pivot,axis

def generator(b,rotor,L,trim):
    # Commutator, copper traces, insulators and exit conductors.
    for s in [-1,1]:
        u=s*20
        b.bar((u,2,5),(u,2,42),1.21,slate,5)
        for j in range(5):
            b.column((u,2,32.+2.51*j),[(0.,2.68),(1.43,2.61),(2.,1.44)],
                     [ivory,brass],7)
        gem(b,(u,2,46.4),2.44,trim)
        stringer(b,(u,2,46),(s*10,1,52),6,.79,2.,gold)
        b.line([(s*16,-14,8),(s*16,-13,14),(s*10,-8,19)],1.52,brass,6)
    for i in range(16):
        a=tau*i/16
        b.bar(flat(15.4,a,47.5),flat(15.4,a,51.),.64,amber if i%2 else onyx,5)
    b.box(0,-20,7,16.,7.,11.,onyx,bevel=.9)
    iris(b,(0,-23.61,13.1),3.61,front,ivory,brass)
    b.bar((0,-25.,13.1),(2,-25,15.45),.44,red,4)
    b.column((0,0,54),[(0,5.46),(1.5,4.),(3.4,3.6)],[gold,ink],8)
    for k in range(4):
        a=k*tau/4
        gem(rotor,flat(8,a,6+3*sin(a)),1.53,sky)

def rampart(b,n,c,t,L,trim):
    # A southern barbican for the fort, a covered court and a central stair
    # for the citadel. Corner machicolations follow the octagonal towers.
    walled=n==59
    for i in [-1,1]:
        x=i*19
        b.box(x,0,7,5.5,19.,15.3,c,bevel=1.)
        for j in range(4):
            b.box(x,-8+j*5,22,6.5,3.,3.84,t,bevel=.56)
        for k in [-1,1]:
            y=k*14
            for l in range(8):
                a=(l+.5)*tau/8
                b.bar((x+cos(a)*9.25,y+sin(a)*9.25,24.5),
                      (x+cos(a)*10.42,y+sin(a)*10.42,28.3),.92,mix(c,t,.36),4)
                if l%2:
                    q=B();q.box(0,-9.3,15.1,1.71,.71,5.9,ink)
                    q.box(0,-9.6,19.,2.6,.87,.7,paper)
                    b.add(q,(x,y,0),a=a+pi*.5)
            if walled:
                b.column((x,y,33),[(0,6.3),(4.,6.5),(5.,9.6),(6.9,8.),(12,1.06),(14,.52)],
                         [red,gold,fir,ink,gold],8,dapple=True)
                b.bar((x,y,47),(x,y,51),.73,gold)
            elif k==-1:
                b.column((x,y,33),[(0,7.61),(1.2,7.6)],slate,8)
                b.bar((x,y,34),(x+2*i,y-8,37),1.73,onyx,7)
                b.bar((x+2*i,y-8,37),(x+i*2.5,y-10.,37.8),2.1,brass,8)
        b.lamp(8.2*i,-21,5.5,.54,amber)
        if walled:
            bracket(b,i*12,-23,2,25,red)
            b.flag(i*12,-23,23,red,13,9,i)
            b.line([(i*8.2,-31,4),(i*8.2,-27,7),(i*8.2,-21.,10)],.82,gold)
        else:
            b.bar((x,13,32),(x,13,46),.91,bark)
            lampion(b,x,13,46,.92,gold)
    # Arched lintel, gates and metal strapwork.
    for k in range(9):
        a=pi*k/9;d=pi*(k+1)/9
        b.bar((cos(a)*7,-18,15.+sin(a)*7),(cos(d)*7,-18,15.+sin(d)*7),
              1.44,gold if k==4 else paper,5)
    for h in (9,15.):b.box(0,-18.4,h,14.,.72,1.16,brass)
    if walled:
        treads(b,0,-31,-1.2,15.5,1.91,2.24,5,t)
        b.box(0,-16,22,34,6,2.52,gold,bevel=.56)
        for u in [-1,1]:
            lampion(b,9*u,-18,28,.88,red)
            stringer(b,(19*u,14,44),(19*u,-14,44),6,.48,4.1,wheat,[red,gold])
        gong(b,(0,-19.,27.),3.,red)
    else:
        rail(b,(-10,-13.,23),(10,-13.,23),4)
        treads(b,0,-30,-2,16.,2.32,2.2,4,t)
        b.flag(10,17,29,L,22,13)

def kiln(b,t):
    # Reinforced firing chamber and prepared billets.
    for z,r in [(10,21.),(13,20.5),(24,18.5),(31,14.5),(40,9.5),(50.,6.89)]:
        b.loop((0,0,z),r,1.26,onyx,n=18)
    b.box(0,-19,6,18.,8.7,13.,bark,bevel=1.41)
    inset(b,0,-23.61,7.9,12.,10.,red,slate)
    for j in range(6):
        b.shard((j*1.58-4,-24,8),1.18,R(2,7),gold,.71,0,5)
    for x in range(-4,6,2):b.bar((x,-24.45,8),(x,-24.45,15),.38,onyx,4)
    for s in [-1,1]:
        for j in range(6):
            x=s*(16+(j%3)*3)
            z=8+(j//3)*3.
            b.bar((x,-21,z),(x,-8,z),1.52,wood,6)
            b.bar((x,-21.9,z),(x,-20.83,z),1.24,hide,7)
    b.column((0,0,54),[(0,8.11),(.43,6.7),(.59,6.11)],[amber,ink],10)

def polar(b):
    for k in range(10):
        a=tau*k/10
        wall=B()
        wall.box(0,-14.71,24.,5.41,1.2,5.32,ivory)
        wall.box(0,-15.46,24.6,4.07,.62,4.13,lake)
        wall.box(0,-15.77,27.5,4.13,.31,.54,sky)
        b.add(wall,a=a)
    b.box(0,-16.74,8,9.36,4.,12.56,amber,bevel=.68)
    b.box(0,-18.84,8.,6.,.7,10.2,onyx)
    b.box(0,-19.23,14.2,4.3,.46,2.71,sky)
    treads(b,0,-29,-1,9.3,1.97,2.,5,slate)
    b.column((0,0,39),[(0,3.21),(1.,3.61),(2.,2.71)],brass,8)
    for s in [-1,1]:
        b.line([(s*16,-11,6),(s*23,-10,9),(s*23,-10,12)],.87,steel)
        b.lamp(19*s,-12,11,.47,gold)
        barrel(b,10*s,-17,7,.83,red)

def capstan(b,c,t,trim):
    for j in range(12):
        a=tau*j/12
        b.bar(flat(17.,a,39),flat(17.,a,43.),.82,brass)
    for s in [-1,1]:
        b.column((s*31,-3,-2),[(0,5.21),(4,5.62),(5,3.14),(14,3.22),(15,4.21),(16,4.12)],
                 [c,t,onyx,gold,slate],7)
        b.loop((31*s,-3,9.),3.73,.81,hide,n=11)
        b.line([(0.,0.,14),(s*13.,-6.,11.),(s*29.,-8.,8)],1.13,hide)
        b.bar((31*s,-3.,8.),(37*s,-8,6.2),1.16,wheat)
        b.bar((23.*s,0,2),(31.*s,-3,3.),1.32,brass)
    ladder(b,(-9,-25,-2),(-9,-19.,9.),6.8,5)
    for j in range(6):
        a=tau*j/6
        gem(b,flat(18.5,a,10),1.6,trim)

def choir(c,t,L,trim):
    b=B()
    # Seven faceted resonators step down in a shallow arc, clear of the
    # amethyst fan. Distinct visible pipes replace a buried ring of tips.
    b.column((0,0,0),[(-8,26),(5,27),(6,27),(8,24),(9,23)],[c,trim,t,fir],11,dapple=True)
    for i in range(9):
        a=pi*i/8
        b.shard(flat(18,a,1),5.61,22.+22.*sin(a),one([c,t,L]),9*cos(a),8*sin(a),6)
    for i in range(7):
        x=-24.+i*8.
        y=-14+abs(i-3)*1.59
        h=58-5*i
        b.column((x,y,0),[(0,3.9),(10,4.),(13.,3.34),(h-4,3.3),(h-3.,3.76),(h,3.74),(h+.1,2.48)],
                 [c,brass,mix(t,L,.35+.07*i),gold,L,ink],8,dapple=True)
        b.column((x,y,h-5),[(0,4.1),(1,4.1)],gold,8)
        b.bar((x,y-3.39,13),(x,y-3.39,h-6),.55,sky,4)
        b.box(x,y-4.13,10.,4.21,1.31,3.55,fir)
        b.box(x,y-5.,10.91,3.12,1.09,.51,ivory)
        b.box(x*.67,-21.4,9,4.87,7.39,1.81,ivory if i not in [1,3,5] else onyx,bevel=.3)
        gem(b,(x,y,h+3.47),2.02,trim)
    rail(b,(-23.,2.,8.),(23.,2.,8.),5,7.)
    return b

def dig(b,c,t):
    for i in range(10):
        a=.42+tau*i/10
        v=flat(31.,a,7.31)
        s=R(.7,1.1)
        b.bar(v,v+flat(9.*s,a,2),1.26,paper,6,.61)
        b.stone(v.x,v.y,v.z,2.03,2.76,ivory,n=6)
    # Skull at the broad end of the rib cage.
    b.stone(-25.,-6.,28.,8.7,8.36,ivory,n=8,d=1.)
    b.box(-30.,-8.,22.,13.,10.9,7.11,paper,bevel=1.7)
    b.stone(-25,-13.2,30,2.5,2.7,bark,n=7)
    for x in range(-34,-25,2):
        b.column((x,-12.17,23),[(0,1.),(3,.11)],ivory,6,axis=(0,0,-1))
    for k in range(4):
        b.bar((25+k*3,-6,27-k*3),(28+k*3,-6,24-k*3),1.9,paper,6)
        b.bar((25+k*3,-6,27-k*3),(25+k*3,-8,30-k*3),1.02,ivory,5)
    crate(b,20,-23,5.,5.1)
    b.flag(17,-19,6,red,18,9)

def red_rock(b,c,t):
    # A climbing path stitched along the arch. The planks follow the
    # limestone sections without forming a playable route over the water.
    for j in range(12):
        a=pi*j/12.
        d=pi*(j+1)/12.
        v=X(29*cos(a),-6,23+29*sin(a))
        u=X(29*cos(d),-6,23+29*sin(d))
        b.bar(v,u,1.21,hide,5)
        for i in range(2):
            mid=v.lerp(u,.3+i*.45)
            b.bar(mid-X(y=2),mid+X(y=7),1.18,plank if (i+j)%2 else wood,4)
        if j%2==0:
            p=v-X(y=2.4)
            b.bar(p,p+X(z=5),.68,wood,4)
            if j:
                stringer(b,last,p+X(z=5),4,.35,1.6,wheat)
            last=p+X(z=5)
    ladder(b,(-28,-16,2),(-29,-7,22.),6,7)
    for i in range(7):
        b.stone(R(-16,13),R(-13,-8),2.,R(1,3.5),R(1,4),one([c,t,hide]),n=5)
    b.flag(-24,-14,2,gold,15,9)

def zephyr(b,rotor,trim):
    for k in range(6):
        a=tau*k/6.
        rotor.bar(flat(32,a,-11),flat(30,a+.5,13),.76,brass,5)
        rotor.bar(flat(13,a,-8),flat(12,a+.25,11),.67,wood,5)
        rotor.bar(flat(30,a+.5,13),flat(12,a+.25,11),.56,wheat,5)
        rotor.bar(flat(13,a,-8),flat(32,a,-11),.56,brass,5)
        rotor.bar(flat(28,a-.07,.5),flat(28,a+.3,1.),.61,red if k%2==0 else paper,4)
    for j in [18,34,46]:
        b.loop((0,0,j),20.-j*.12,1.06,brass,n=8)
    stringer(b,(-14,-12,4),(-11,-9,39),7,.46,1.46,wheat,[red,gold,trim])
    ladder(b,(6,-19.,8),(5,-10,46),5.5,11,paper)
    b.lamp(15,-7,5,.85,trim)
    b.flag(-17,-9.,3,red,18,12,-1)
    b.bar((0,0,62),(0,0,65.2),1.92,steel)

def lava(b,c,L,trim):
    # Contrasting magma fissures carved into the basalt slopes.
    for i in range(5):
        a=tau*i/5-.5
        points=[flat(6,a,34.),flat(13,a+.1,37.),flat(20,a+.21,38.),
                flat(25,a+.28,30.),flat(29,a+.2,20.),flat(33,a+.31,11.),
                flat(37,a+.28,3.)]
        b.line(points,1.92,L,5,.89)
        b.line([v+X(z=1.42) if k<3 else v+flat(1.35,a) for k,v in enumerate(points)],.52,trim,4,.35)
        for j in range(4):
            t=a+.12*j
            x=flat(31.,t,1.2)
            h=R(5,16)
            b.column(x,[(-4,4.3),(h*.71,3.91),(h,3.21)], [tilt(c,.66),c],6,dapple=True)
    b.column((0,0,31),[(0.,15.4),(2.,15.4),(3.,12.1)],[red,amber],11,dapple=True)
    for j in range(7):
        t=tau*j/7
        v=flat(10.,t,35.)
        b.shard(v,1.85,R(5,14),gold,1.21*cos(t),1.92*sin(t),6)
    b.loop((0,0,34.4),10.,.79,trim,n=17)

def snow_pine(b,x,y,z,h,fircolor):
    # Folded boughs droop away from the trunk. Each has its own mantle,
    # with gaps at the edges so the needles are visible from below.
    b.bar((x,y,z-5),(x,y,z+h),.056*h,bark,7,.011*h)
    for tier in range(5):
        width=h*(.34-tier*.052)
        top=h*(.41+.14*tier)+z
        n=11-tier
        for j in range(n):
            a=tau*j/n+.42*tier
            length=width*R(.78,1.07)
            edge=flat(length*.41,a+pi*.5)
            p=X(x,y,top)
            shoulder=p+flat(.58*length,a,-h*.09)
            tip=p+flat(length,a+.12,-h*.14)
            ridge=shoulder+X(z=h*.059)
            for k in (-1,1):
                v=shoulder+edge*k
                b.face([p,shoulder,v][::k],tilt(fircolor,R(.63,1.1)))
                b.face([shoulder,tip,v][::k],tilt(fircolor,R(.79,1.22)))
                lip=v.lerp(ridge,.15)+X(z=.46)
                mantle=tip.lerp(shoulder,.13)+X(z=.84)
                b.face([p+X(z=h*.03),ridge,lip][::k],mix(silver,steel,R(.08,.19)))
                b.face([ridge,mantle,lip][::k],mix(silver,ivory,R(.08,.28)))
            if j%3==2:
                b.bar(tip-X(z=h*.033),tip,.39,silver,4,.87)
    b.column((x,y,z+h*.84),[(0,h*.084),(h*.04,h*.061),(h*.18,.14)],[fircolor,silver],6,dapple=True)

def saltbed(c,t,L,trim):
    b=B()
    b.column((0,0,0),[(-11,31),(1,32),(3.3,30),(5,26),(6.,24)],[c,L,t,steel],6,dapple=True)
    for i in range(6):
        a=i*tau/6
        b.column(flat(22,a,3.),[(0,9),(1.7,9),(2.6,8.3),(2.7,6.2)],[c,steel,L],6,dapple=True)
        for k in range(2):
            p=a+k*.27
            b.shard(flat(24,p,.91),3.2,10+4*sin(i)+3*k,mix(silver,L,.59),5*cos(a),4*sin(a),6)
    snow_pine(b,-5,3,6,56.,fir)
    snow_pine(b,14,-6,6,33.,lake)
    b.box(-4,-16.,5.,18.62,6.5,3.,wood,bevel=.5)
    for x in [-10,-5,0]:
        b.column((x,-16.,8.),[(0,2.2),(2.4,2.5),(4,1.8),(4.9,1.3),(5.4,1.38)],[paper,ivory,hide,ivory],7)
    b.lamp(-17,-13,4,.84,trim)
    return b

def breakwater(b):
    # Tangled rigging and a folded sail on the lee side of the wreck.
    b.line([(-38,-1.,12.),(-29,-11,14.),(6,2,55.),(24,-9.,19.)],.51,wheat,4)
    b.line([(6,-1,54),(25,-5,44),(45,-10,18)],.55,hide,5)
    b.bar((-18,-11,34),(18,-11,41),1.1,bark,7)
    for i in range(7):
        def patch(j,h):
            s=j/7.
            return X(-18+s*36,-11.-5*sin(h*pi*.5)+3.4*sin(s*2.1),34+7*s-h*(10.5+.5*(j%3)+2*sin(j*2.45)))
        for k in range(2):
            if i==4 and k==1:continue
            b.face([patch(i,k),patch(i,k+1),patch(i+1,k+1),patch(i+1,k)],red if i in (2,3) else paper)
            if i%2==0:b.bar(patch(i,k),patch(i,k+1),.33,hide,4)
    for i in range(8):
        b.loop((27.-i*4.1,-24.,7.-.41*i),2.21,.54,onyx,front if i%2 else up,n=10)
    for k in range(4):
        p=B();barrel(p,0.,0.,-3.,.88,plank if k else red)
        b.add(p,(-26+k*6.4,-23+sin(k*2)*3.,3.),a=k*.78,rotate=Matrix.Rotation(pi*.5,3,'X'))
    b.bar((-4,-23,4),(-18,-18,7),1.36,wood)
    b.bar((11,-23,3),(21,-14,8),1.1,hide)

def lunar(b,rotor,trim):
    # Engraved calendar marks around the outer spirals.
    for i in range(24):
        a=i*tau/24.
        r=37.+2.*sin(a*2.)
        v=flat(r,a,1.5+.83*(i%4))
        b.column(v,[(-4.,1.32),(4.,1.51),(6.,1.48),(7.9,.52)],[slate,gold,silver if i%4==0 else trim],5)
        if not i%4:
            gem(b,v+X(z=10),1.44,sky)
    for i in range(4):
        a=tau*i/4
        b.line([flat(22,a,7),flat(13,a+.37,14),flat(7,a+.69,23)],1.,brass,5)
    b.loop((0.,0.,29.),6.,.93,sky)
    for i in range(6):
        a=tau*i/6.
        gem(rotor,flat(24,a,8.+5*sin(a*2)),1.34,gold if i%3 else sky)

def jumpgate(c,t,L,trim):
    b=B()
    b.column((0,0,0),[(-8,34),(3,34),(6,33),(8,30),(9,28)],[c,ink,t,fir],10,dapple=True)
    b.loop((0,0,9),21.,1.24,trim,n=18)
    b.loop((0,0,9.64),13.,.69,L,n=12)
    for j in range(18):
        a=j*tau/18
        b.bar(flat(18.5,a,9.41),flat(23.6,a,9.41),.66,paper if j%3==0 else brass,5)
    for s in (-1,1):
        # Clear the inner sweep. The prongs turn out as they rise.
        b.shard((s*24,0,-3),9.,58.,c,s*11,-1,7)
        b.shard((s*30,6,-3),6.,39.,t,s*8,6.,6)
        b.shard((s*22,-15,0),5.,17.,L,s*8,-4.,6)
        b.line([(s*25,-7,7),(s*31,-7,28),(s*35,-4,53)],.96,trim,5)
        gem(b,(s*35,-1,57.),2.72,trim)
        b.column((s*24,0,3),[(0,9),(5,10),(6,11),(8,9),(10,8)], [c,brass,fir,trim],8)
        for k in range(3):
            a=-.78+s*.19+k*1.06
            p=flat(28,a,8)
            b.shard((s*abs(p.x),p.y,7),2.6,R(4,11),L,2*s,0)
    treads(b,0,-37,0,14,1.89,3.32,5,t)
    return b
