# SPDX-License-Identifier: GPL-3.0-or-later
"""The inhabited archipelago. Construction uses local Z-up Blender coordinates.
Imported by forge.py after the gameplay landmarks. Does not write to the arena mask.
"""
from math import cos,sin,tau,pi
from mathutils import Vector,Matrix
import random

def add_outposts(Builder,h,dist,brass,granite):
    rng=random.Random(11211)
    r=rng.uniform
    up=Vector((0,0,1))
    indigo=(27,57,76)
    slate=(48,81,101)
    chalk=(218,237,237)
    white=(239,244,238)
    rust=(157,73,39)
    copper=(192,110,51)
    gold=(238,173,72)
    brass_cap=(247,204,124)
    beam=(255,232,154)
    oak=(101,61,49)
    dark=(50,41,48)
    larch=(147,87,55)
    sail=(205,184,131)
    spruce=(16,69,77)
    blue=(34,111,144)

    def box(b,x,y,z,sx,sy,sz,c):
        a,d=sx*.5,sy*.5
        pts=[(x-a,-y-d),(x+a,-y-d),(x+a,-y+d),(x-a,-y+d)]
        b.block(pts,z+sz,z,c)
    def pair(b,pts,c):
        b.face(pts,c)
        b.face(pts[::-1],c)
    def place(src,dst,x,z,scale,heading,offset=0,pitch=0):
        assert dist(x,z)<-8,(x,z)
        origin=Vector((x,-z,h(x,z)+offset))
        rot=Matrix.Rotation(heading,3,'Z')@Matrix.Rotation(pitch,3,'X')
        j=len(dst.v)
        dst.v.extend(origin+rot@(Vector(v)*scale) for v in src.v)
        dst.f.extend(tuple(i+j for i in face) for face in src.f)
        dst.cs.extend(src.cs)
    def ensign(b,base,height,cloth,size):
        pole=Vector(base)
        b.bar(pole,pole+up*height,.72,indigo)
        top=pole+up*height
        b.lathe(top,up,[(0,.92),(1.1,.92),(2,.16)],[gold,brass_cap],6)
        # Bowed triangular pennant with a contrasting tip.
        for j in range(6):
            def cloth_point(k,edge):
                t=k/6.
                return top+Vector((1.85*t*size,(.14*sin(t*6)-.09*t)*size,(-.07-.3*t-edge*(1-t))*size))
            pair(b,[cloth_point(j,0),cloth_point(j,1),cloth_point(j+1,1),cloth_point(j+1,0)],cloth if j<4 else beam)
    def cottage(timber,roof,tall=False):
        b=Builder()
        box(b,0,0,-10,22,17,11,indigo)
        box(b,0,0,1,22,17,1.2,slate)
        box(b,0,0,2.2,19.6,14,11,timber)
        # Bright mullions in the two gables.
        for u in (-1,1):
            for a in [-5.6,0,5.6]:
                box(b,a,u*7.3,5.,3.,.82,4.,beam)
                b.bar((a-1.6,u*7.9,7.),(a+1.6,u*7.9,7.),.25,timber)
            b.face([(-9.8,u*6.96,13.),(0,u*6.96,25.),(9.8,u*6.96,13.)][::u],timber)
            for sign in [-1,1]:
                b.bar((sign*9.2,u*7.11,1.7),(sign*9.2,u*7.11,12.8),.92,oak)
        # Steep gabled roofs, snow cornice, copper ridge, flue and porch.
        for j in [-1,1]:
            a=[(0,-10,26),(12*j,-10,11),(12*j,10,11),(0,10,26)]
            b.face(a[::j],roof)
            b.face([(x,y,v-2.) for x,y,v in a[::-j]],timber)
            for y in [-10.,10.]:
                b.bar((0,y,25.7),(j*12.,y,11.),1.15,brass_cap)
            for y in [-6.,-.8,5.]:
                b.bar((j*.8,y,25.1),(j*11.,y,12.2),.35,indigo)
            b.bar((j*12.,-10.,11.),(j*12.,10.,11.),1.22,white)
            b.face([(0,-10.,26.8),(j*5.,-10.,20.7),(j*3.,0.,23.2),(j*7.,10.,18.15),(0,10.,26.8)][::j],chalk)
        b.bar((0,-11.,26.),(0,11.,26.),1.27,chalk)
        box(b,-4,4,17,3.2,4.,10.,indigo)
        box(b,-4,4,26.3,4.1,5.,1.4,chalk)
        box(b,0,-7.6,2.,4.8,1.,6.8,oak)
        for i in range(4):
            box(b,0,-8.2-i*1.76,.91-i*.7,8.2,1.76,1.4,slate)
        if tall:ensign(b,(0,4.5,25.),15.,rust,6.75)
        return b
    def beacon():
        b=Builder()
        rings=[(-14,15.1),(0,15.1),(1.4,14.8),(2.7,13.6),(5,12.4),(6,11.),(14,9.5),
               (15,9.45),(23,8.6),(29,8.1),(31,9.8),(33,10.5),(34.1,10.5),(35.2,8.55)]
        b.lathe((0,0,0),up,rings,[indigo,slate,brass_cap,indigo,blue,chalk,brass_cap,rust,chalk,slate,oak,brass_cap,indigo],10)
        # A caged lantern with a pagoda-like copper crown.
        b.lathe((0,0,0),up,[(35,6.6),(38,6.),(43,6.2),(44.,8.9),(45,9.7),(46.3,8.9),(51,3.2),(52.,2.4),(55.,.3)],
                [gold,beam,brass_cap,slate,copper,rust,brass_cap,white],10)
        for j in range(10):
            a=j*tau/10
            u=Vector((cos(a),sin(a),0))
            b.bar(u*7+up*34,u*7+up*44,.7,oak)
            b.bar(u*10+up*34,u*10+up*37.9,.33,slate)
            b.bar(u*11+up*6,u*9.2+up*23,.78,slate)
            if j%2==0:b.bar(u*9.8+up*46,u*2+up*52,.48,brass_cap)
        b.torus((0,0,37.5),up,10.,.49,brass_cap,30,4)
        ensign(b,(0,0,53.),12.,copper,7.5)
        return b
    def wreck():
        b=Builder()
        # A grounded clinker-built survey boat pointing towards the pass.
        def row(t,height):
            length=27.+height*3.2
            x=t*length
            width=(1.-abs(t)**1.7)*(6.3+height*4.3)
            return x,width,1.4+4.*abs(t)**3+height*9.
        for layer in range(5):
            v1=layer/5;v2=(layer+1)/5
            for i in range(12):
                t=i/6-1;q=(i+1)/6-1
                for j in [-1,1]:
                    def hull(t,z):
                        x,y,h0=row(t,z)
                        return (x,j*y,h0-5)
                    a,h2=hull(t,v1),hull(q,v1)
                    e,d=hull(t,v2),hull(q,v2)
                    if (j==1 and i==8 and layer>1):continue
                    b.face([a,e,d,h2][::j],[oak,larch,oak,copper,indigo][layer])
                    if layer==4:
                        b.bar(e,d,.74,brass_cap)
                        b.face([e,(e[0],0,e[2]),(d[0],0,d[2]),d][::j],oak if i%2 else larch)
        b.bar((-7,0,4),(-1,-3.4,44.),1.17,oak,9)
        b.bar((-6,-1,27.),(18.,-3.,26.),.93,gold,8)
        for j in [-1.,1.]:
            b.bar((-1,-3.,41.),(27*j,0,9.),.36,indigo)
        for k in range(5):
            for rowindex in range(4):
                def p(a,t):
                    a=a/5.;t=t/4.
                    return (-4.+21.*a-2.*t,-2.+5.5*sin(t*pi)-a*3,27.-1.5*a-t*(16.+sin(a*7)*2.))
                if rowindex==3 and k in [1,4]:continue
                pair(b,[p(k,rowindex),p(k,rowindex+1),p(k+1,rowindex+1),p(k+1,rowindex)],sail if k%2==0 else rust)
        ensign(b,(-1,-3.4,44.),4.,rust,5.)
        return b
    structures=Builder()
    for x,z,sz,yaw,cap in [(249,181,.99,-.55,True),(221,171,.66,.4,False),(960,108,.83,.42,True),
                              (489,334,.92,.5,False),(286,403,.75,.13,True),(1177,320,1.1,-1.16,False),
                              (121,597,1.06,.37,False),(880,632,1.04,-.8,True)]:
        place(cottage(oak,blue if cap else rust,cap),structures,x,z,sz,yaw,2.3)
    for x,z,sz in [(463,332,1.03),(1153,322,.85),(275,382,.71)]:
        place(beacon(),structures,x,z,sz,-.23,1.3)
    place(wreck(),structures,334,511,1.05,.56,3.7,-.28)
    # Raised timber track from the central lookout to the bridge hut.
    b=Builder()
    for i in range(12):
        box(b,-14+i*2.3,0,0,2.04,8.,1.8,larch if i%3 else oak)
    for j in [-1,1]:
        b.bar((-15.,4.*j,.3),(12.,4.*j,.3),.84,dark)
        for x in [-14.,-6.,2.,10.]:
            b.bar((x,4.*j,-10.),(x,4.*j,4.),.78,slate)
        b.bar((-14.,4.*j,4.),(10.,4.*j,4.),.55,brass_cap)
    place(b,structures,473,315,.85,-.72,3.)
    structures.obj("FjordPost",brass)
    # Snow-capped firs repeat at different scales, massed on sheltered banks.
    b=Builder()
    for x,z,n,s in [(216,181,5,.7),(273,182,8,.66),(981,115,6,.73),(266,414,6,.72),(362,480,8,.66),
                 (92,579,17,.9),(123,596,9,.81),(493,350,6,.74),(521,359,9,.82),(655,406,8,.8),
                 (900,469,4,.67),(929,446,4,.57),(867,635,12,.9),(890,585,8,.8),(924,671,9,.8),
                 (1138,311,5,.7),(1137,293,8,.72),(370,121,13,.79),(406,140,9,.92),(702,138,17,.76),
                 (771,88,9,.77),(50,409,10,.82),(1182,571,15,1.),(1140,607,9,.93)]:
        placed=[]
        for i in range(n):
            a=r(0,tau);dis=r(4,29) if n<10 else r(2,45)
            u=x+cos(a)*dis;v=z+sin(a)*dis*.66
            if dist(u,v)>-8:continue
            if any((u-px)**2+(v-py)**2 < 65 for px,py in placed):continue
            if min((u-px)**2+(v-py)**2 for px,py in [(463,332),(489,334),(249,181),(221,171),(960,108),(286,403),(275,382),(1153,322)])<13**2:continue
            placed.append((u,v))
            q=s*r(.63,1.36)
            pos=Vector((u,-v,h(u,v)-2.6))
            b.lathe(pos,up,[(0,1.4*q),(9*q,1.*q)],[oak],5)
            for j in range(3):
                k=(1.-j*.186)*q
                ring=pos+up*(5.+j*5.8)*q
                b.lathe(ring,up,[(-2.*k,1.*k),(0,7.1*k),(2.3*k,5.95*k),(3.1*k,6.1*k),(14.*k,.12)],[indigo,spruce,blue,chalk if j==2 else (167,208,220)],6,a+j*.44)
    b.obj("NorthPines",granite)
