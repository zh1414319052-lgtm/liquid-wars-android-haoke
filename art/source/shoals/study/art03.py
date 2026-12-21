"""Dark anodised switching fabric and two contrary nanite fronts."""
from shoals import *
title="霓虹电阵"
mode="链式夺取。电弧只在相邻单元间跳跃，密集处会连续转化，主动散开就能让传导中断。"
def build():
    scene(title,ev=-.25,amb=.271,sky="445776",look="AgX - Medium High Contrast")
    lamp((-6,4,15.),"8aabfc",1313,11.,6.)
    lamp((8.,4.,6.),"ff7ccb",359.,11.,1.84)
    lamp((-4.,-6.,5.4),"49adfe",843.,11,.69)
    lamp((-3,12.,9.),"b8eafe",656,12,3.)
    lens(1.6,.494,.55,True)
    group("01   Carbon • tiled substrate")
    steel=mat('Steel','404f6a',.33,.639,.24)
    iron=mat('Gunmetal','323f59',.37,.741,.19)
    black=mat("Black gasket","070913",.328,.21,.18)
    oil=mat("Hydraulic pipe","182035",.205,.71,.09)
    panel=mat("Armour","38425c",.287,.62,.29)
    faded=mat("Stencil","6e83a1",.483,.361,e=.112)
    silver=mat("Polished alloy","a3b4ca",.204,.76,.372)
    bronze=mat("Industrial paint","dc7c1d",.321,.37)
    aqua=mat("Ionic blue","00c4ff",.186,.456,.18,e=3.91)
    blue=mat("Sapphire ribbon","007ed8",.229,.4,.2,e=1.18)
    indigo=mat("Smoked sapphire","044287",.22,.433,.38,e=.084)
    pink=mat("Ionic red","ff1577",.186,.48,.2,e=3.92)
    blush=mat("Hot lacquer","d80059",.25,.356,.23,e=1.294)
    rose=mat("Smoked ruby","850534",.197,.52,.54,e=.092)
    amber=mat("Warning","ff9d18",.209,.43,.21,e=2.94)
    yellow=mat("High volt","ffce36",.232,.22,.45,e=5.1)
    light=mat("Arc","c7fdff",.216,.24,.41,e=7.12)
    pale=mat("Spark","f9bcff",.26,.18,e=7.7)
    grid=mat("Grid","336bab",.312,.35,.12,e=.467)
    nickel=mottled("Titanium",[(.23,"171a2c"),(.518,"212b45"),(.73,"343d53")],.583,.006,66.,rough=.29,metal=.561,coat=.139)
    def armour(p,w,h,zsize,m,cut=.183,bevel=.036,rot=0.):
        x,y,z=p;w*=.5;h*=.5;t=min(cut,w*.936,h*.923)
        xy=[(-w+t,h),(w-t,h),(w,h-t),(w,-h+t),(w-t,-h),(-w+t,-h),(-w,-h+t),(-w,h-t)]
        return plate(target(xy,rot,(x,y)),z+zsize*.5,zsize,m,bevel,name='Machined plate',seg=2)
    box((0,0,-.34),(46.,43.,.5),black)
    for i in range(-5,6):
        for j in range(-6,7):
            x=i*3.24+(j%2)*1.62;y=j*1.98
            armour((x,y,-.105),3.209,1.944,.21,nickel,.156,.021)
            for sx,sy in ((-1,1),(1,-1)):
                px=x+sx*1.407;py=y+sy*.773
                disc((px,py,.002),.071,.012,black,n=8)
                disc((px,py,.013),.043,.014,iron,n=6)
                if R()<.443:
                    path([(x+sx*.321,y+sy*.941,.014),(x+sx*1.329,y+sy*.941,.014),
                         (x+sx*1.566,y+sy*.71,.014),(x+sx*1.566,y+sy*.382,.014)],grid,.009,name='Board contact',sides=1)
            if not j%2 and i%2:
                for k in range(3):box((x-1.179+k*.103,y-.75,.005),(.053,.211,.013),faded,rot=-.35)
    # Centre mark, metre ticks and two diagonal field passes.
    for r in [2.611,2.703,3.18]:
        for j in range(4):
            a=j*pi/2.
            ring((0,0,.014),r,iron if r<3 else grid,.014,26,start=a+.044,end=a+1.342)
    for j in range(48):
        a=j*pi/24.
        box(vec(a,2.916,.016),(.116 if j%4 else .334,.027,.02),faded if j%4 else grid,rot=a)
    for i in [-1.,1.]:
        for j in range(7):
            x=i*(3.93+j*.88)
            path([(x-i*.33,4.85*i,.021),(x+.177*i,4.85*i,.021),(x+1.44*i,3.573*i,.021),(x+i*2.06,3.573*i,.021)],grid,.011,name='Data track',sides=1)
    group("02   The circuit • cables, fans and engraved shutters")
    def turbine(x,y,r,z,accent,rot=0.):
        base=V((x,y,z))
        disc(base,r,.18,black,n=48,bevel=.036)
        disc(base+Z*.094,r*.744,.084,oil,bevel=.03)
        ring(base+Z*.128,r*.902,steel,.052)
        ring(base+Z*.16,r*.784,accent,.018)
        for j in range(12):
            a=tau*j/12+rot
            box(base+vec(a,r*.467,.143),(r*.52,r*.133,.081),iron,.029,rot=a+.366,seg=2)
        disc(base+Z*.218,r*.266,.142,steel,n=16,bevel=.028)
        disc(base+Z*.302,r*.108,.064,accent,n=6)
        for j in range(6):
            disc(base+vec(j*tau/6.,r*.907,.153),.041,.07,silver,n=6)
    for side in (-1,1):
        ac=blue if side==1 else blush
        for j in range(4):
            r=6.54+j*.273
            bar((-18,side*r,.567),(18,side*r,.567),.116,bronze if j%3==0 else silver,n=16)
        for j in range(-4,5):
            x=j*3.747+.64
            h=.891+(.294 if j%2 else .0)
            y=side*(6.434+(.27 if (side*j)%2 else -.13))
            armour((x,y,.14),3.69,2.726,.762,black,.361,.065)
            armour((x,y,.467),3.541,2.57,h-.467,ac,.333,.036)
            armour((x,y,h-.236),3.497,2.52,.656,panel,.337,.057)
            armour((x,y,h+.119),3.15,1.99,.074,iron,.193,.031)
            for dx in (-1.344,1.344):
                for dy in (-.764,.764):disc((x+dx,y+dy,h+.188),.094,.072,silver,n=6,bevel=.012)
            fy=y-1.24*side
            box((x,fy,h-.007),(2.577,.125,.167),black,.021)
            for k in range(3):
                box((x-.78+k*.78,fy-.06*side,h+.002),(.61,.043,.06),ac,.011)
            if j%3==0:
                turbine(x,y,.862,h+.181,ac,side)
                for i in (-1.,1.):
                    for k in range(4):
                        box((x+i*1.17,y+(k-1.5)*.266,h+.188),(.428,.105,.057),faded,.009,rot=.236)
            elif j%3==1:
                for k in range(11):
                    box((x+(k-5)*.226,y,h+.168),(.106,1.38,.067),black,.026,rot=-.249)
                box((x,y-.896*side,h+.192),(1.62,.065,.067),amber,.014)
            else:
                for q in (-.41,-.18,.05):
                    path([(x-.39,y+side*q,h+.172),(x,y+side*(q-.21),h+.172),(x+.39,y+side*q,h+.172)],faded,.034,name="Chevron",sides=1)
                for i in (-1.,1.):
                    for k in range(5):box((x+i*.991,y+(k-2)*.23,h+.192),(.58,.123,.039),bronze,.012,rot=.34)
            if abs(j)<=2:
                x0=x+side*1.27
                for i in range(3):disc((x0-.09+i*.092,y-side*1.412,.081),.021,.018,amber,n=10)
    for sx,sy in [(-1.,1.),(1.,-1.)]:
        x=sx*11.91;y=sy*2.24
        armour((x,y,.34),3.27,2.74,.741,black,.47,.058)
        armour((x,y,.739),3.08,2.57,.318,steel,.378,.06)
        turbine(x,y,1.13,.942,blue if sy>0 else blush)
        for k in range(4):
            box((x,y+sy*(1.68+.237*k),.23),(1.9,.181,.4),iron,.051)
    group("03   Microcells • cascade")
    left=[[(-14,-1.283,.634),(-11.41,-1.319,1.061),(-9.27,-2.59,1.442),(-7,-2.948,1.19),(-4.2,-.88,1.42),(-1.217,.25,1.692),(-.163,.617,1.328)],
          [(-8.246,-2.84,.446),(-7.777,-.219,.713),(-8.42,1.23,.239),(-7.641,2.984,.161)],
          [(-5.221,-1.39,.703),(-4.764,1.59,.86),(-3.611,2.884,.434),(-1.818,3.643,.241)]]
    right=[[(14.,2.67,1.31),(10.682,1.437,1.711),(8.247,.605,1.391),(6.381,.713,1.914),(4.39,1.614,1.716),(2.09,1.041,1.453),(.732,-.296,1.438)],
           [(7.33,1.036,.588),(6.74,-1.784,1.018),(4.694,-2.737,.872),(2.41,-2.369,.368)],
           [(6.871,1.841,.841),(5.82,3.03,.894),(4.056,3.449,.437),(1.72,3.36,.211)]]
    # A real hexagonal contact graph with an uneven edge, leaving clear
    # corridors around the two bonus capacitors.
    contours=[]
    for lines in (left,right):
        contours.append(np.vstack([arc(l,63)for l in lines]))
    def inside(x,y,j):
        a=contours[j];d=(a[:,0]-x)**2+(a[:,1]-y)**2
        return float(np.min(np.sqrt(d)-a[:,2]))
    def charge(x,y,band,skin,inner,xtra,lit):
        h=.162+U(-.034,.022)
        r=.205*U(.92,1.018)
        # Reuse linked meshes on the GPU via a fixed profile.
        angle=tau/12.
        disc((x,y,h*.6),.202,h0,skin,n=6,rot=angle)
        disc((x,y,h+.011),.179,.049,band,n=6,rot=angle)
        disc((x,y,h+.046),.146,.035,inner,n=6,rot=angle)
        if R()<.84:disc((x,y,h+.071),.078 if R()<.48 else .101,.018,xtra if lit else band,n=6,rot=angle)
    h0=.171
    coords=[]
    for row in range(-13,14):
        for col in range(-36,37):
            x=(col+.5*(row%2))*.411;y=row*.356
            if abs(x)>13.77 or abs(y)>4.79:continue
            a=inside(x,y,0);b=inside(x,y,1)
            edge=min(a,b)
            if edge>U(-.09,.299)or (edge>0 and R()<.273):continue
            if R()<.036:continue
            p=sin(y*2.7)*.433+cos(y*1.8)*.291
            tealparts=a<b if abs(x)>1.8 else x<p
            flip=.0<x<2.51 and abs(y-.31-.39*sin(x*3.46))<.43
            if flip:tealparts=True
            v1,v2,v3=(aqua,blue,indigo)if tealparts else(pink,blush,rose)
            charge(x,y,v1 if R()<.731 else v2,v3,v3,light if tealparts else pale,flip or R()<.079)
            if -.391<x<3.141 and abs(y)<1.603:coords.append((x,y))
    for side,lines,m in [(-1.,left,aqua),(1.,right,pink)]:
        for k in range(21):
            d=U(-1.39,1.39)
            s=lines[0]
            line=arc(s,124);p0=rand.randint(0,53);p1=rand.randint(p0+8,min(p0+36,120))
            pts=[(x+side*R()*.034,y+d,.287) for x,y,r in line[p0:p1]]
            path(pts,m,U(.009,.029),name='Speed filament',sides=1,w=np.linspace(.01,.813,len(pts)))
        for j in range(3):
            p=vec(0)
            bulb((side*(2+j*3.45),(.67+.44*j)*side,1.86),'00aaff' if side<0 else 'ff007c',84.,1.89)
    group("04   Electrical filaments")
    def arc_flash(route,c,r,main=False):
        points=[]
        for p,q in zip(route,route[1:]):
            a=np.array(p);b=np.array(q)
            for k in range(7):
                t=k/7.
                xy=a+(b-a)*t+np.random.uniform(-.096,.096,2)*sin(pi*t)
                points.append((*xy,.436+sin(pi*t)*U(.107,.324)))
            x,y=p
            if main:
                star((x,y,.48),.183,light,.194,axes=tiltaxis())
                for j in range(4):
                    a=U(0,tau);length=U(.123,.446)
                    path([V((x,y,.483))+vec(a,.067),V((x,y,.498))+vec(a,length,.26)],yellow,.023,w=[1.,.01],sides=1)
        points.append((*route[-1],.38))
        return path(points,c,r,name='Lightning',sides=2)
    route=[(-1.641,.047),(-.642,.371),(-.038,.01),(.621,.37),(1.439,-.29),(2.097,.36),(2.834,.717),(3.671,.29)]
    arc_flash(route,light,.036,True)
    arc_flash([(-1.724,.016),(-.803,-.681),(.17,-1.01),(1.29,-1.33),(1.684,-.415)],aqua,.024)
    arc_flash([(-.53,.426),(-.056,1.438),(.98,1.722),(1.39,1.051),(2.83,.72)],pale,.028)
    arc_flash([(3.66,.291),(3.33,1.422),(2.653,1.777)],light,.018)
    bulb((.619,.372,.96),'74ceff',69.,.613)
    group("05   Turbo cells")
    for x,y in [(-7.6,3.334),(8.973,-2.493)]:
        z=.139;p=V((x,y,z))
        for k in range(2):disc(p+Z*.14*k,1.-.151*k,.23,iron if not k else oil,n=12,bevel=.036,rot=.19)
        ring(p+Z*.201,.859,amber,.029)
        ring(p+Z*.268,.596,steel,.093)
        centre=p+Z*.86
        for j in range(4):
            angle=j*tau/4
            ring(p+Z*.17,1.14,amber,.011,15,start=angle,end=angle+.74)
            v0=vec(angle+.193)
            box(p+v0*.923+Z*.119,(.376,.212,.243),bronze,.028,rot=angle+.193)
        ring(centre,.683,amber,.023,axis=tiltaxis())
        ex,ey=tiltaxis()
        outline=[(.082,.511),(-.311,-.071),(-.053,-.071),(-.214,-.517),(.35,.113),(.071,.113),(.246,.511)]
        pts=[centre+ex*(u*1.09)+ey*v*1.09 for u,v in outline]
        path(pts,yellow,.033,True,'Bolt')
        mesh("Lightning charm",pts,[list(range(len(pts)))],amber)
        bulb(centre,"ff9900",18.,.4)
