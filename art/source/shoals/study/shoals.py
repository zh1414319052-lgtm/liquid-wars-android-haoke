"""Spline-defined flow fronts, clearance placement, ribbons and terrain."""
from atelier import *
def spline(knots,sub=8,loop=False):
    a=np.array(knots,float)
    ext=np.vstack([a[-1] if loop else a[0],a,a[0] if loop else a[-1],a[1] if loop else a[-1]])
    u=np.linspace(0,1,sub,endpoint=False).reshape(-1,1)
    res=[]
    for j in range(len(a)-int(not loop)):
        a0,b,c,d=ext[j:j+4]
        coef=(2*b-2*c+(c-a0)*.5+(d-b)*.5)
        res.append(b+.5*(c-a0)*u+(-3*b+3*c-(c-a0)-.5*(d-b))*u*u+coef*u**3)
    if not loop:res.append(a[-1:])
    return np.vstack(res)
def arc(controls,n=26,loop=False):
    p=spline(controls,8,loop)
    if loop:p=np.vstack((p,p[:1]))
    dist=np.cumsum(np.r_[0.,np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1)])
    v=np.linspace(0.,dist[-1],n,endpoint=not loop)
    return np.array([np.interp(v,dist,col)for col in p.T]).T
def target(p,a=0.,translate=(0.,0.),mirror=1):
    return [[x*cos(a)-y*mirror*sin(a)+translate[0],x*sin(a)+y*mirror*cos(a)+translate[1],*w]for x,y,*w in p]
def scatter(lines,d,minimum=.55,waver=.14,seed=100,reject=None,salt=.0,edge=.07):
    # Stateful Poisson discs, sampled over the union of varying-radius strokes.
    # Return x, y, angle of flow, distance to bank, size and section index.
    samples=[]
    for j,l in enumerate(lines):
        length=sum(math.dist(p[:2],q[:2])for p,q in zip(l,l[1:]))
        m=arc(l,max(5,int(length/max(.084,d*.36))))
        g=np.gradient(m[:,:2],axis=0)
        a=np.arctan2(g[:,1],g[:,0])
        for pt,theta in zip(m,a):samples.append([*pt,theta,j])
    grid={}
    rnd=rand.Random(seed)
    rng=np.random.default_rng(seed)
    disks=np.array(samples)
    count=int(sum((x[2]*1.6+d)*.37*d for x in samples)/(d*d)*27)+1264
    weight=disks[:,2];indexes=rng.choice(len(disks),size=count,p=weight/np.sum(weight))
    xx,yy,r,ang,idx=disks[indexes].T
    a=rng.uniform(-pi,pi,count)
    df=np.sqrt(rng.random(count))
    width=minimum+(1.-minimum)*(1.-df**3)
    radius=d*.5*width*rng.uniform(1.-waver,1.+waver,count)
    xs=xx+r*np.cos(a)*df;ys=yy+r*np.sin(a)*df
    valid=np.nonzero((xs>=-14.)&(xs<=14.)&(ys>-10.)&(ys<10.))[0]
    grains=[]
    for i in valid:
        x,y,rr=float(xs[i]),float(ys[i]),float(radius[i])
        if reject and reject(x,y,rr):continue
        ia=floor(x/(1.45*d));ib=floor(y/(1.45*d))
        conflict=False
        for b in (-1,0,1):
            if conflict:break
            for a in (-1,0,1):
                for q in grid.get((ia+a,ib+b),[]):
                    if (q[0]-x)**2+(q[1]-y)**2<((q[4]+rr)*(1.+salt))**2:
                        conflict=True;break
                if conflict:break
        if conflict:continue
        item=(x,y,float(ang[i]),float(r[i]*(1.-df[i])),rr,int(idx[i]))
        grains.append(item)
        grid.setdefault((ia,ib),[]).append(item)
    return grains
def strip(name,pts,w,m,z=0.,h=.012,bevel=0.,k=18):
    sm=arc(pts,k)
    dx,dy=np.gradient(sm[:,:2],axis=0).T
    angle=np.arctan2(dy,dx)
    if sm.shape[1]>2:width=sm[:,2]*w
    else:width=w
    shift=np.c_[-np.sin(angle)*width,np.cos(angle)*width]
    left=sm[:,:2]+shift;right=sm[:,:2]-shift
    if h>0.:
        return plate(np.vstack((right,left[::-1])),z,h,m,bevel,name)
    points=[(*p,z) for pair in zip(right,left)for p in pair]
    return mesh(name,points,[(i,i+2,i+3,i+1) for i in range(0,len(points)-2,2)],m)
def ridge(name,knots,m,z=.1,w=1.,depth=.23,nx=41,ny=16,cap=.0,along=None):
    line=arc(knots,nx)
    verts=[];faces=[]
    for i,(v,n) in enumerate(zip(line,np.gradient(line,axis=0))):
        x,y,r=v[:3];dz=v[3] if len(v)>3 else z
        k=atan2(n[1],n[0]);t=vec(k+pi/2)
        for j in range(ny):
            a=tau*j/ny
            base=V((x,y,dz))+t*(w*r*cos(a))+Z*(r*depth*sin(a))
            if along is not None:base=along(base,i/nx,j/ny)
            verts.append(base)
            k=i*ny+j
            if i:
                a=i*ny+(j+1)%ny
                faces.append((k-ny,a-ny,a,k))
    faces+=[list(reversed(range(ny))),list(range((nx-1)*ny,nx*ny))]
    return mesh(name,verts,faces,m,True)
def spiral(p,a,b,r0,r1,n=61,z=.1):
    arr=[]
    for t in np.linspace(0,1,n):
        k=lerp(a,b,t);r=lerp(r0,r1,t)
        arr.append((p[0]+r*cos(k),p[1]+r*sin(k),z))
    return arr
def rayline(pts,z,m,w,name='Wash',n=28,expn=.67,warp=0.):
    arr=arc(pts,n);ws=[.006+sin(pi*i/(n-1))**expn*U(1-warp,1.+warp) for i in range(n)]
    return path([(p[0],p[1],z)for p in arr],m,w,False,name,ws,sides=1)
def snowflake(p,r,main,inside=None,width=.046,angle=pi/6):
    ex,ey=tiltaxis()
    cx=ex.cross(ey);p=V(p)
    for j in range(6):
        a=j*tau/6.+angle
        u=cos(a)*ex+sin(a)*ey;v=u.cross(cx)
        tip=p+u*r
        bar(p,tip,width*r,main,width*r*.64,n=8)
        for k in [1.,-1.]:
            bar(p+u*r*.51,p+u*r*.78+v*k*r*.208,width*r*.82,main,width*r*.23,n=8)
            if inside:bar(p+u*r*.227,p+u*r*.387+v*k*r*.198,width*r*.76,inside,width*r*.22,n=6)
        ico(tip,width*r*1.8,inside or main,1)
    ico(p,.196*r,inside or main,2)
    if inside:ico(p+cx*.123*r,.131*r,main,2)
def platform(p,m,core,glint,r=.76,hover=1.):
    x,y,z=p
    disc((x,y,z+.036),r*.87,.081,m,bevel=.033)
    disc((x,y,z+.087),r*.703,.045,core,bevel=.02)
    ring((x,y,z+.119),r*.541,glint,.018)
    for i in range(3):
        a=i*tau/3
        ring((x,y,z+.043),r*1.09,glint,.029,22,start=a,end=a+1.51)
        ico((x+r*1.124*cos(a-.26),y+r*1.124*sin(a-.26),z+.082),r*.1,glint,1)
    return V((x,y,z+hover))
def ledge(points,m,z,h=.63,name="Border",bevel=.046):
    pts=spline(points,6,True)
    return plate(pts,z,h,m,bevel,name)
def camera_frame(level=0.):
    return V((0,0,level))
