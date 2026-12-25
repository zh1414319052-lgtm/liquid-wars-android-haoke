# SPDX-License-Identifier: GPL-3.0-or-later
## Local, deterministic light choreography for the classic item rules.
## The battle is authoritative. No logic, time or random stream writes back.
extends Node3D
const Lamps=preload("res://shoals/lumens.gd")
const Field=preload("res://shoals/seabed.gd")
const Vault=preload("res://shoals/vault.gd")
const Tank=preload("res://shoals/waters.gd")
const SLOTS=[20,21,22,7]
const Relief=preload("res://shoals/relief.gd")
const UP:=Vector3.UP
const FLAT:=Basis(Vector3.RIGHT,Vector3.BACK,Vector3.DOWN)
const FROST:=Color("54ceff")
const ICE:=Color("b3f6ff")
const SNOW:=Color("f0feff")
const AZURE:=Color("3485fc")
const AURA:=Color("47ffd6")
const DAWN:=Color("ffd462")
const SUNNY:=Color("fff6a4")
const CORAL:=Color("ff5940")
const FLAME:=Color("ff9d33")
const MAUVE:=Color("bf84ff")
const NOON:=Color("80edff")
const BURST:=Color("ff748e")
const PAIR:=Color("ff8ca1")
const LIME:=Color("bbfa54")
const GREEN:=Color("58ff96")
const CACHE=1
const USE=2
const TAKE=3
const THROW=4
const HAZARD=5
const REWIND=9
const FALL=11
const FINISH=14
const WARNING=15
var water:Tank
var local_team:=0
var ground:Field
var badges:Array[MeshInstance3D]=[]
var token_count:=0
var vault:Vault
var flares:Lamps
var threads:Lamps
var crystals:Lamps
var seals:Lamps
var domes:Lamps
var pit:MeshInstance3D
var shadow:MeshInstance3D
var horizon:ShaderMaterial
var pool:ShaderMaterial
var chains:Array[Lamps]=[]
var lit:Array[ShaderMaterial]=[]
var actors:Array[MeshInstance3D]=[]
var coatings:Array[ShaderMaterial]=[]
var cast_count:=0
var previous_cast:PackedInt32Array
var feeds:PackedInt32Array
var current_events:PackedInt32Array
var camera:Camera3D
var frame:=Basis.IDENTITY
var look:=Vector3.ZERO
var scale_up:=1.
var overview:=0.
var scoping:=1.
var current:=0
var t:=0.
var s:PackedInt32Array
var quiet:=false
var last_id:=-1
var voices:Array=[]
var impact:=Vector2.ZERO
var punch:=0.
var bend:=0.
var opening:=-999999
var closed:=-999999
var swallowed:=0
var previous_pull:=0
var centre:=Vector3(600.,0.,360.)
var well_at:=centre
var warning_left:=0
var last_thaw:=PackedInt32Array()
var last_ice:=PackedInt32Array()
var recently_frozen:=PackedInt32Array()
var flare_time:=PackedInt32Array()
var cue_lock:=PackedInt32Array()
var flicker:=PackedFloat32Array()
var moments:={}
var latest_seen:=-10000
var next_heat:=0
var press_id:=-1
var item_at:=-10000
var item_id:=-1
var item_delta:=0
var stress:=0
var impact_colour:=Color.WHITE
var border:=0.
var cold_spot:=Vector3.ZERO
var reflecting:=false
var cloud_factor:=1.
var broad_glow:=1.
var eye:Vector3

func prepare(cargo:Vault,tank:Tank,deck:Field)->void:
    ground=deck
    vault=cargo
    water=tank
    var tile:=Lamps.square()
    seals=Lamps.new(self,tile,preload("res://shoals/sigil.gdshader"),72,2)
    crystals=Lamps.new(self,Lamps.jewel(),preload("res://shoals/prism.gdshader"),384,1)
    flares=Lamps.new(self,tile,preload("res://shoals/flare.gdshader"),821,8)
    threads=Lamps.new(self,Lamps.thread(),preload("res://shoals/streamer.gdshader"),204,6)
    var bubble:=SphereMesh.new()
    bubble.radial_segments=40
    bubble.rings=19
    bubble.radius=1.
    bubble.height=2.
    domes=Lamps.new(self,bubble,preload("res://shoals/membrane.gdshader"),31,4)
    chains=[seals,crystals,flares,threads,domes]
    for mat:ShaderMaterial in [seals.material,flares.material]:mat.set_shader_parameter("grain",Field.Grain)
    lit=[seals.material,threads.material,domes.material]
    horizon=Field.material(preload("res://shoals/well.gdshader"),{"grain":Field.Grain})
    pool=Field.material(preload("res://shoals/drain.gdshader"),{"grain":Field.Grain})
    horizon.render_priority=10
    pool.render_priority=1
    pit=spawn(tile,horizon)
    shadow=spawn(tile,pool)
    for k in 10:
        var enamel:=Vault.paint()
        coatings.append(enamel)
        actors.append(spawn(null,enamel))
    for i in 6:
        badges.append(spawn(null,null))
    previous_cast.resize(4)
    feeds.resize(4)
    last_thaw.resize(6)
    last_ice.resize(6)
    recently_frozen.resize(6)
    flare_time.resize(6)
    cue_lock.resize(6)
    flicker.resize(6)
    reset()

func spawn(mesh:Mesh,shader:ShaderMaterial)->MeshInstance3D:
    var body:=MeshInstance3D.new()
    body.mesh=mesh
    body.material_override=shader
    body.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    body.visible=false
    add_child(body)
    return body

func reset()->void:
    broad_glow=1.
    cloud_factor=1.
    for chain in chains:
        chain.used=0
        chain.commit()
    for body in actors:body.visible=false
    for badge in badges:
        badge.visible=false
        badge.mesh=null
        badge.material_override=null
    token_count=0
    shadow.visible=false
    pit.visible=false
    opening=-999999
    centre=Vector3(ground.span.x*.5,0.,ground.span.y*.5)
    well_at=centre
    closed=-999999
    previous_pull=0
    warning_left=0
    swallowed=0
    last_id=-1
    current=0
    cast_count=0
    next_heat=0
    press_id=-1
    item_at=-10000
    item_id=-1
    item_delta=0
    stress=0
    moments.clear()
    current_events.clear()
    voices.clear()
    impact=Vector2.ZERO
    punch=0.
    bend=0.
    border=0.
    latest_seen=-10000
    previous_cast.fill(-10000)
    feeds.fill(-10000)
    last_thaw.fill(-10000)
    recently_frozen.fill(-10000)
    flare_time.fill(-10000)
    cue_lock.fill(-10000)
    last_ice.fill(0)
    flicker.fill(0.)

func live(q:int)->bool:
    return q>=0 and q<s[2] and s[64+80*q]>0 and not s[66+80*q]

func anchor(q:int)->Vector3:
    var k:=64+80*q
    var u:=k+40
    var best:=0
    for j in s[k+3]:
        var p:=k+40+9*j
        if s[p]>best:
            u=p
            best=s[p]
    return Vector3(s[u+1],.0,s[u+2]) if best else Vector3(s[k+18],.0,s[k+19])

func hull(q:int)->float:
    var i:=104+80*q
    var size:=0
    for k in s[67+80*q]:size=maxi(size,s[i+9*k])
    return clampf(13.+sqrt(size)*.413,17.,51.)

func close(p:Vector3,pad:=195.)->bool:
    var d:=p-look
    return absf(d.dot(frame.x))<scoping+pad and absf(d.dot(frame.y))<camera.size*.5+pad

func polar(a:float,r:=1.)->Vector3:return Vector3(cos(a)*r,0.,sin(a)*r)
func random_w(k:int)->float:
    return fposmod(sin(k*26.6931+12.721)*739.21397,1.)
func ramp(u:float)->float:
    return clampf(u,.0,1.)
func pop(u:float)->float:
    return 1.-pow(1.-ramp(u),3.)
func fan(u:float,start:float,finish:float)->float:
    return smoothstep(.0,start,u)*(1.-smoothstep(finish,1.,u))
func light(c:Color,alpha:float)->Color:
    return Color(c,minf(1.,alpha)*cloud_factor)

func star(p:Vector3,r:float,c:Color,weight:float,style:=1.,yaw:=.0,aspect:=1.,age:=.0,key:=.0)->void:
    if r<.05 or weight<.009:return
    var axes:=frame*Basis(Vector3.BACK,yaw)
    axes.x*=r*aspect
    axes.y*=r
    flares.push(p,axes,light(c,weight),Color(style,age,key,.72))

func bloom(p:Vector3,width:float,c:Color,value:float)->void:
    star(p+eye*3.,width,c,value*(.48 if quiet else .87),.0)

func scroll(p:Vector3,end:Vector3,w:float,c:Color,brightness:float,type:float,age:float,key:float,gravity:float)->void:
    var d:=end-p
    if d.length_squared()<.26 or w<.07:return
    d.y+=Relief.at(end.x,end.z)-Relief.at(p.x,p.z)
    var axis:=UP if absf(d.normalized().y)<.97 else Vector3.RIGHT
    var side:=d.cross(axis).normalized()
    var pose:=Basis(d,side*w,d.normalized().cross(side))
    threads.push(p,pose,light(c,brightness*(.63 if quiet else .99)),Color(type,age,key,gravity))

func halo(p:Vector3,r:float,c:Color,v:float,form:float,age:float,phase:=.0,tilt:=.0,flash:=.0)->void:
    if r<.19 or v<.004:return
    var base:=Relief.lie(p.x,p.z)*FLAT if r<90. else FLAT
    if tilt:base=base.rotated(Vector3.RIGHT,tilt)
    base.x*=r
    base.y*=r
    seals.push(p,base,light(c,v),Color(form,age,phase,flash*(.24 if quiet else 1.)*(1.-.714*overview)))

func shield(p:Vector3,r:float,c:Color,w:float,lift:=1.)->void:
    if w<.005:return
    domes.push(p,Basis.from_scale(Vector3(r,r*lift,r)),light(c,w),Color(0.,.1,.0,.0))

func prism(p:Vector3,d:Vector3,width:float,c:Color,shine:=.0,turn:=.0)->void:
    if width<.17 or d.length_squared()<.34:return
    var y:=d.normalized()
    var x:=y.cross(Vector3.BACK if absf(y.z)<.93 else Vector3.RIGHT).normalized().rotated(y,turn)
    var base:=Basis(x*width,d,x.cross(y)*width)
    crystals.push(p,base,c,Color(fposmod(t*.92+turn,1.),shine,turn,.0))

func statue(p:Vector3,idx:int,w:float,age:float,who:int,bright:float)->void:
    if cast_count>=actors.size() or idx<0 or idx>=23 or w<.22:return
    var gem:=actors[cast_count]
    gem.visible=true
    var sway:=Vector3(.0,.0,.0)
    if not quiet:sway=Vector3(-.11*sin(age*PI),.66*pow(1.-age,3.)-.22*age,.07*sin(age*TAU+who))
    var shader:=coatings[cast_count]
    shader.set_shader_parameter("flashing",bright)
    shader.set_shader_parameter("horizon",age*740.-391.)
    vault.mount(gem,idx,w,frame,sway,p+UP*Relief.at(p.x,p.z))
    cast_count+=1

func showpiece(at:Vector3,k:int,u:float,q:int,power:=1.,shimmer:=true)->void:
    if u<=0. or u>=1.:return
    var scale:=minf(scale_up,minf(1.38,camera.size/203.))
    var v:=pop(u*4.)*(1.-smoothstep(.656,1.,u))
    var c:=Color(Vault.TONES[k])
    var travel:=pop(u*2.6)
    var raised:=at+UP*(17.+26.*travel)+frame.y*((10.+14.*u)*scale)
    var size:float=scale*(28.+10.*power)*(1.+.127*sin(PI*pop(u*4.)))*v
    if quiet:
        raised=at+UP*39.+frame.y*15.
        size*=.73
    if shimmer:bloom(raised-eye*1.6,43.*scale,c,fan(u,.076,.49)*.69)
    statue(raised,k,size,u,q,.52*pow(1.-u,4.))

func scatter(root:Vector3,u:float,span:float,n:int,c:Color,seed:int,height:float,style:=1.,spin:=.0)->void:
    if u<0. or u>=1.:return
    var total:=mini(n,6) if quiet else n
    for j in total:
        var salt:=seed*23+j*31
        var k:=random_w(salt)
        var l:=random_w(salt+8)
        var m:=random_w(salt+11)
        var age:=(u-.27*l)*(1.19+.37*k)
        if age<.0 or age>1.:continue
        var phase:=pop(age)
        var v:=fan(age,.24,.49)
        var radius:=span*(.16+(.32+.664*m)*phase)
        var a:=(j+.45*k)*TAU/total+seed*.713+phase*spin
        var point:=root+polar(a,radius)+UP*(height*(.33+.67*l)*sin(PI*pow(age,.8)))
        var w:=scale_up*(2.8+4.5*k)*(.63+.48*v)
        star(point,w,c,v*.94,style,a+age*.83,1.,age,m)
        if not quiet and j%3==0:bloom(point,2.56*w,c,.28*v)

func nova(p:Vector3,c:Color,u:float,r:float,energy:=1.)->void:
    if u<=.0 or u>=1.:return
    var glow:=fan(u,.132,.185)*energy
    if quiet:glow*=.32
    var center:=p+eye*6.
    bloom(center,r,c,glow)
    star(center,18.*scale_up,Color.WHITE,glow*.85,2.)
    star(center,r*.8,c,glow*.68,2.,PI*.5-.08,.068)
    star(center,r*.431,c,glow*.73,1.,.08,.815)

func hurl(p:Vector3,c:Color,span:float,u:float,n:int,token:int)->void:
    if u<=0. or u>=1. or quiet:return
    for j in n:
        var seed:=random_w(j*13+token)
        var a:=(j+seed*.46)*TAU/n+token*.241
        var r:=span*(.47+.53*seed)
        var age:=(u-.18*seed)*(1.02+.37*seed)
        if age<=0. or age>=1.:continue
        var point:=p+polar(a,r)+UP*seed*8.
        scroll(p,point,3.33+2.4*seed,c,fan(age,.25,.57),2.,age,seed,2.84)

# Suction exists only while the kernel reports a non-exempt army. Short local
# filaments bend its leading drops. Longer arcs start in a real near-field sample.
func vortex()->void:
    var active:=s[29]>0
    if active:
        opening=s[58]
        well_at=Vector3(s[598],.0,s[599])
        swallowed=s[30]
    elif previous_pull>0:closed=current
    if not active and current-closed>=792:
        pit.visible=false
        shadow.visible=false
        previous_pull=0
        warning_left=0
        return
    if s[32]==0 and warning_left>0 and active:
        voices.append(["suction",well_at,.0])
    if previous_pull>0 and not active:
        voices.append(["collapse",well_at,.0])
    previous_pull=s[29]
    warning_left=s[32]
    var age:=(current-opening)*.001
    var remaining:=(current-closed)*.001
    var step:=ramp(age/1.5)
    var inhale:=smoothstep(1.34,1.81,age)
    var amount:=smoothstep(.0,618.,float(swallowed))
    var end:=.0 if active else smoothstep(.0,.54,remaining)
    var fade:=(1.-end)*pop(age/.39)
    var lightness:=smoothstep(.0,.176,age)*(1.-end)
    var spin:=age*.495+maxf(.0,age-1.47)*1.18
    pit.visible=fade>.016
    shadow.visible=fade>.016
    var size:=((29.+30.*step)+11.*inhale+amount*4.)*fade
    size*=1.+.133*pow(sin(smoothstep(1.45,2.24,age)*PI),2.)
    var center:=well_at+UP*16.1+eye*15.
    var base:=Relief.at(well_at.x,well_at.z)
    shadow.transform=Transform3D(FLAT.scaled(Vector3.ONE*maxf(1.,(101.+47.*inhale)*fade)),well_at+UP*(2.16+base))
    pit.transform=Transform3D(frame.scaled(Vector3.ONE*maxf(1.,size)),center+UP*base)
    for mat:ShaderMaterial in [pool,horizon]:
        mat.set_shader_parameter("opacity",lightness)
        mat.set_shader_parameter("spin",spin)
        mat.set_shader_parameter("phase",step)
        mat.set_shader_parameter("mass",amount)
        mat.set_shader_parameter("calm",float(quiet))
    if not close(well_at,305.):return
    if not active:
        var x:=remaining/.774
        nova(center,NOON,x,117.,.84)
        halo(well_at+UP*11.,142.*pop(x),MAUVE,fan(x,.218,.36),7.,x)
        scatter(center,x,104.,24,DAWN,66,30.)
        return
    if age<2.02:
        var ramp_up:=ramp((age-1.38)/.593)
        nova(center-eye*3.,MAUVE,ramp_up,137.,.84)
        halo(well_at+UP*6.,157.*pop(ramp_up),NOON,fan(ramp_up,.16,.23),7.,ramp_up)
    var n:=18 if quiet else 58
    for j in n:
        var key:=random_w(j+344)
        var u:=fposmod(key+age*(.16+.53*inhale+.14*key)*(.37 if quiet else 1.),1.)
        var vis:=fan(u,.26,.79)*fade
        var angle:=j*2.396-u*(2.54+1.45*inhale)-age*.91
        var a:=polar(angle,(1.-u)*(.44+key*.56)*102.+21.)
        var b:=well_at+a+UP*(3.4+14.*u+16.*key*(1.-u))
        var tint:=MAUVE.lerp(NOON,key) if j%3 else DAWN
        var scale:=scale_up*(3.77+key*4.9)
        star(b,scale,tint,vis,1. if j%5==0 else 2.,-angle,.41,age)
        if j%8==0:bloom(b,scale*3.,tint,vis*.26)
    if age<1.501 or quiet:return
    var i:=0
    var counts:=[0,0,0,0,0,0]
    for k in range(s[61],s[62],4):
        var q:=s[k+2]
        var tag:=s[k+3]>>4
        if not s[78+q*80] or tag%6>1 or counts[q]>=7:continue
        var a:=Vector3(s[k]*.0625,6.5,s[k+1]*.0625)
        var d:=a.distance_to(well_at)
        if d<23. or d>216.:continue
        var strength:=(1.-smoothstep(139.,216.,d))*inhale
        var key:=float(tag%419)/419.
        var l:=ramp((d-28.)/97.)
        var near:=a.lerp(well_at,.18+.71*(1.-l))
        near.y=11.
        var c:Color=water.tint[q].lerp(NOON,.179)
        # Keep the long spiral close to the core. A thin wake, not a false
        # particle trail across the length of an unbroken stone bank.
        if d<102.:
            scroll(a,center,2.68+5.33*key,c,.87*strength,1.,age*1.71,key,.61)
        else:
            scroll(a,near,2.18+3.12*key,c,.46*strength,1.,age*1.69,key,.136)
        counts[q]+=1
        i+=1
        if i>=33:break

func plumes()->void:
    for j in range(s[60],s[61],5):
        var age:=(current-s[j+2])*.001
        if age<.0:continue
        var salt:=s[j+2]+s[j]*17+s[j+1]*3
        if quiet and salt%4:continue
        var p:=Vector3(s[j],6.4,s[j+1])
        var side:=s[j+3]
        var key:=random_w(salt)
        var offset:=random_w(salt+33)
        if s[j+4]==23:
            if not close(p,114.):continue
            var u:=(age-.063-offset*.257)*(.783+.293*key)
            if u<.0 or u>1.:continue
            var catch:=fan(u,.23,.5)
            var point:=p+polar(offset*TAU+u*1.684,(6.+16.*offset)*u)
            point.y+=(35.+key*62.)*pop(u*.62)*(.49 if quiet else 1.)
            var warm:=FLAME.lerp(SUNNY,key)
            var colour:=water.tint[side].lerp(warm,smoothstep(.0,.43,u))
            colour=colour.lerp(Color("ffddb8"),smoothstep(.39,1.,u))
            if salt%3==0 and not quiet:
                scroll(p,point,(1.-u)*8.3,colour,catch*.6,3.,u,key,5.1)
            var plume:=scale_up*(8.+16.*u)*(.61+.49*key)
            if salt%2==0:
                star(point,plume,colour,.34*catch,3.,offset,.73,u,key)
            if salt%3:
                star(point,scale_up*(3.5+4.4*key),colour,.91*catch,2.,.27*sin(u*6.+offset),.53)
            elif salt%9==0:star(point,8.61*scale_up,colour,catch,1.,key+u)
        elif s[j+4]==22:
            if not close(well_at):continue
            var u:=age*(1.63+key*.91)
            if u>=1.:continue
            var a:=(p-well_at).signed_angle_to(Vector3.RIGHT,UP)-u*3.73
            # A particle has crossed the physical core. Its colour remains
            # as a small closing arc on the near side of the accretion disc.
            var pos:=well_at+polar(a,(1.-u)*34.+9.)+UP*(12.+12.*u)
            star(pos,scale_up*(3.72+key*3.83),water.tint[side],fan(u,.2,.71),2.,-a,.49)

func freeze_hit(p:Vector3,q:int,age:float,salt:int)->void:
    # One seal for the caster. At the receiving edge a fault line
    # propagates around each squad. Offset the arrivals in a melee.
    var u:=age-.082-.061*float(q%5)
    if u<0. or u>1.47:return
    var c:=FROST.lerp(AZURE,.37)
    var z:=p+UP*9.4
    var r:=minf(hull(q),camera.size*.142)
    var ice_weight:=(.84 if s[2]<=3 else .56)+.261*overview
    # At full field a single lit edge is sub-pixel. Distinct, short spokes
    # mark the teams actually hit while leaving their centres readable.
    if overview>.0:
        var flare:=overview*fan(u/1.06,.092,.46)*(.54 if quiet else 1.)
        var reach:=maxf(9.,1.59*r*pop(u*2.2))
        halo(z,reach,FROST,.71*flare,.0,u,salt*.291,.0,.638)
        halo(z,reach*1.07,SNOW,.657*flare,4.,u,.26)
    halo(z,1.68*r*pop(u*2.2),c,ice_weight*.52*fan(u/1.11,.08,.31),7.,u)
    nova(z,c,u*2.81,1.316*r,.57*ice_weight)
    scatter(z,u/1.37,2.1*r,13,ICE,salt,21.,4.,.12)
    hurl(z,FROST,2.18*r,u*1.82,6,salt)
    if quiet or last_ice[q]==0:return
    # Crystal tips point away from the centre to keep the contact line clear.
    var pieces:=10 if s[2]<4 else 7
    for j in pieces:
        var k:=random_w(salt+j*2)
        var m:=random_w(salt+j*2+1)
        var x:=(u-.146*m)/1.46
        if x<.0 or x>1.:continue
        var width:=pop(x*4.8)*(1.-smoothstep(.41,.93,x))
        var a:=j*TAU/pieces+.16*m+salt*.263
        var b:=polar(a)
        var base:=p+b*r*(.79+.34*m)+UP*2.21
        var h:=(12.+k*21.)*(.63+.28*scale_up)*width
        var tip:=(b*(.37+.91*m)+UP).normalized()*h
        prism(base,tip,(1.33+2.24*k)*width,FROST.lerp(AZURE,.5*m),.72,m)
        prism(base+b.cross(UP)*3.,(tip+b.cross(UP)*h*.32)*.62,(.86+1.016*m)*width,ICE,.85,k)
        star(base+tip,6.7*scale_up,ICE,fan(x,.31,.41)*(.72+.27*sin(x*8.+j)),1.,m)

func chill()->void:
    var cold:=false
    for q in s[2]:
        var ice:=s[86+80*q] if live(q) else 0
        if ice>0:cold=true
        if ice>0 and not last_ice[q]:recently_frozen[q]=current
        if ice==0 and last_ice[q] and live(q):last_thaw[q]=current
        if current-last_thaw[q]<860 and live(q):
            var pos:=anchor(q)
            if close(pos):break_ice(pos,q,(current-last_thaw[q])*.001)
        last_ice[q]=ice
    if not cold:return
    var used:=[0,0,0,0,0,0]
    for k in range(s[61],s[62],4):
        var q:=s[k+2]
        if not last_ice[q]:continue
        var tag:=s[k+3]>>4
        if tag%5>1 or used[q]>=(8 if quiet else 16):continue
        var p:=Vector3(s[k]*.0625,3.87,s[k+1]*.0625)
        if not close(p,56.):continue
        var key:=(tag%419)/419.
        var m:=(tag%79)/79.
        var time:=(current-recently_frozen[q])*.001
        var live_height:=smoothstep(.056,.367,time-m*.34)*smoothstep(.0,500.,float(last_ice[q]))
        var scale:=minf(scale_up,1.33)
        var h:=(7.3+14.2*m)*live_height*scale
        var off:=polar(key*TAU)
        var d:=(UP+off*(key*.81)).normalized()*h
        var r:=(1.27+1.7*m)*live_height*scale
        prism(p,d,r,AZURE.lerp(ICE,m*.82),.51,m*3.72)
        if used[q]%3==1 and not quiet:
            var twinkle:=pow(maxf(.0,cos(6.31*t+m*39.)),5.)
            star(p+d,6.71*scale_up,SNOW,twinkle,1.,.136)
        used[q]+=1

func break_ice(p:Vector3,q:int,age:float)->void:
    if quiet:return
    var u:=age/.853
    for j in 15:
        var k:=random_w(221+q*19+j)
        var a:=j*2.391+k*.37+q*.783
        var b:=polar(a)
        var base:=p+b*(8.+(24.+k*33.)*u)+UP*(2.+(22.+17.*k)*sin(u*PI))
        var scale:=1.-smoothstep(.39,.95,u)
        var aim:=(b*sin(a+u*4.)+UP*cos(a+u*4.))*(5.2+9.4*k)
        prism(base,aim*scale,2.53*scale,ICE.lerp(AZURE,k),.63,k)
        if j%4==0:star(base,9.*scale_up,SNOW,scale,1.,a)

func snow_pulse(p:Vector3,age:float,salt:int)->void:
    var strength:=fan(age/.87,.24,.39)*(.24 if quiet else 1.)*(1.-overview*.79)
    if strength>cold_spot.z:cold_spot=Vector3(p.x,p.z,strength)
    var z:=p+UP*10.81
    var r:=minf(86.*scale_up,camera.size*.354)
    var u:=age/1.41
    halo(z,r*pop(1.82*age),FROST,fan(u,.11,.43)*.91,.0,u,.36*pop(u),.0,1.)
    var x:=ramp((age-.041)/1.23)
    halo(p+UP*2.84,r*1.56*pop(x),FROST,fan(x,.128,.19)*.71,7.,x)
    hurl(z,ICE,r,age*1.187,12,salt)
    nova(z,FROST,age*1.98,r*.924,.79)
    scatter(z,u,r*1.19,19,ICE,salt,34.,4.)
    if quiet:return
    for j in 6:
        var a:=.36*pop(u)+j*TAU/6.
        var b:=polar(a)
        var base:=p+b*29.*pop(age*2.63)+UP*4.
        var rise:=fan(u,.173,.476)
        var h:=rise*31.*scale_up
        var tip:=(UP*.77+b*.66)*h
        prism(base,tip,4.7*rise,FROST,.97,j)
        star(base+tip,13.*rise,ICE,.79,1.,a)

func warm_current(p:Vector3,age:float,salt:int)->void:
    # A passive thaw is three rising ribbons. Only the charged cleanse
    # unfolds the full eight-petal lily and sends out a shock front.
    var u:=age/1.16
    if u>=1.:return
    var r:=minf(camera.size*.239,53.*scale_up)
    var a:=fan(u,.143,.54)*(.56 if quiet else 1.)
    var root:=p+UP*11.
    var crest:=pop(u*1.38)
    halo(root,r*crest*1.12,FLAME,.71*a,5.,u,2.14)
    nova(root,FLAME,2.54*u,r*.627,.692)
    scatter(root,u,r*1.22,11,SUNNY,salt,22.,1.,.37)
    for i in 3:
        var offset:=(i-1)*r*.247
        var c:=CORAL if i==0 else FLAME if i==1 else SUNNY
        var x:=(2.*crest-1.)*r
        var tip:=root+Vector3(x,5.,offset-.31*r*crest)
        var bend:=root+Vector3(x-.486*r,6.,offset-.093*r)
        var foot:=root+Vector3(x-1.21*r,.0,offset+.28*r*crest)
        scroll(foot,bend,r*.123,c,.86*a,4.,u,.73,10.)
        scroll(bend,tip,r*.135,c,.874*a,4.,u,.52,-5.)
        star(tip,r*.153,c,a,1.,u)

func thaw(p:Vector3,age:float,salt:int)->void:
    var u:=age/1.73
    var z:=p+UP*11.
    var c:=AURA
    var reach:=minf(89.*scale_up,camera.size*.361)
    halo(z,reach*pop(age*1.661),DAWN.lerp(c,ramp(.46+u*1.78)),fan(u,.12,.67),1.,u,.0,.0,1.)
    halo(p+UP*2.183,reach*1.83*pop(age*1.28),AURA,.93*fan(age,.14,.39),7.,u,.0,.0,1.)
    nova(z,SUNNY,age*1.93,reach*1.162,.78)
    bloom(z+UP*7.,reach*.633,c,fan(u,.23,.79)*.41)
    scatter(z,u,66.,29,SUNNY,salt,65.,1.,1.34)
    if quiet:return
    for j in 8:
        var k:=random_w(salt+j)
        var a:=j*TAU/8.+pop(u)*.97
        var axis:=polar(a)
        var left:=axis.cross(UP)
        var width:=fan(u,.246,.56)
        var tail:=p+axis*11.+UP*10.
        var point:=p+axis*(reach*.731)*pop(u*1.81)+UP*5.
        var height:=(31.+21.*k)*width
        var c2:=DAWN if j%2 else c
        scroll(tail+left*7.,point,7.1,c2,width*.87,4.,u,k,height)
        scroll(tail-left*7.,point,3.81,Color.WHITE,width*.78,4.,u,k,height*.82)
        star(point,10.68*width,c2,width,1.,a)
    var origin:=z+UP*14.
    var v:=fan(u,.18,.437)
    for j in 4:
        var a:=j*PI*.5
        var petal:=23.*v*scale_up
        var end:=origin+(frame.x*cos(a)+frame.y*sin(a))*petal
        star(end,6.4*v,SUNNY,v*.76,1.,a)
        scroll(origin,end,6.4*v,AURA,v,4.,u,0.,.0)

func solar(p:Vector3,q:int,age:float,salt:int,hit:bool)->void:
    var c:=FLAME
    var z:=p+UP*11.23
    var x:=age-(.061 if hit else .0)
    if x<=.0:return
    var u:=x/(1.52 if hit else 1.28)
    var flame_width:=minf((81. if hit else 107.)*scale_up,camera.size*.44)
    halo(z,flame_width*pop(x*1.49),CORAL,fan(u,.15,.47),2.,u,salt*.347,.0,.19 if hit else 1.)
    var r:=minf(128.,camera.size*.65)*pop(x*1.21)
    halo(p+UP*2.83,r,CORAL,fan(x,.13,.32)*.899,7.,x,.0,.0,.24 if hit else .89)
    nova(z,CORAL,x*2.03,flame_width*.99,.789 if hit else .63)
    scatter(z,u,flame_width*.91,18,FLAME,salt+5,56.,2.,.734)
    hurl(z,CORAL,92.,x*1.471,6,salt)
    if hit:bloom(z+UP*21.,63.,FLAME,.53*fan(u,.24,.54))
    if quiet:return
    if not hit:
        var crest:=fan(u,.128,.246)
        var span:=flame_width*pop(x*1.49)
        var shimmer:=Color("fff5d7")
        star(z+UP*5.,span*.629,shimmer,crest,5.,.093+u*.303,1.342)
        for i in 9:
            var spin:=i*TAU/9.+.23*age+.36+salt*.347
            var gleam:=fan((u-.062*random_w(i+salt))/.48,.314,.467)
            var at:=z+polar(spin,span*(.653+.094*random_w(i+41)))+UP*5.
            star(at,scale_up*(7.9+random_w(i*3+salt)*6.1),shimmer,.97*gleam,1.,spin+.46)
            if i%2==0:star(at,scale_up*11.87,shimmer,.89*gleam,5.,spin,.69)
    var front:=hull(q)*.92
    for j in 13:
        var k:=random_w(salt+j)
        var a:=j*2.34+salt*.53+u*1.21
        var dir:=polar(a)
        var arm:=front*ramp(u*2.71)
        var off:=z+dir*arm
        var pos:=z+dir*(arm+13.)+UP*(41.+48.*k)
        if not hit:pos=z+dir*(arm+32.)+UP*18.
        var v:=(x-.063-.18*k)*.943
        if v<.0 or v>1.:continue
        var colour:=Color("ff391c").lerp(FLAME,k)
        scroll(off,pos,(7.33-3.61*k)*scale_up,colour,fan(v,.227,.57)*.684,2.,v,k,6.)
        var y:=off.lerp(pos,v)
        star(y,(7.4+5.16*k)*scale_up,colour,.69*fan(v,.147,.33),2.,.34*sin(a),.23)

func resist(p:Vector3,q:int,age:float,item:int,broken:bool)->void:
    var u:=age/1.25
    var colour:=DAWN if broken else ICE
    var x:=p+UP*11.
    var shade:=(1.-smoothstep(.27,.84,u))
    var r:=hull(q)*1.43
    halo(x,r*2.1*pop(age*2.66),colour,fan(u,.1,.49),4.,age)
    shield(p,r*(1.+.166*sin(PI*ramp(u*3.73))),colour,shade)
    scatter(x,u,76.,13,colour,item*11+q,33.,1.)
    nova(x,colour,u*2.284,68.,.71)
    if broken:hurl(x,DAWN,86.,u*1.9,8,q+91)

func pickup(p:Vector3,q:int,age:float,item:int,salt:int)->void:
    var col:=DAWN if item<0 else Color(Vault.TONES[item])
    var z:=p+UP*15.
    var x:=age/1.26
    halo(p+UP*6.,61.*scale_up*pop(age*1.84),col,fan(x,.12,.37),3.,age)
    nova(z,col,age*1.61,64.,.79)
    scatter(z,x,45.,14,col,salt,29.,1.,1.4)

# Singular effects use the world clock and the original event source. Avoid
# timers on particles so pause, speed controls and restarts stay in phase.
func split_beads(p:Vector3,u:float,w:float,salt:int,closed_gate:bool)->void:
    var direction:=-1. if closed_gate else 1.
    var age:=1.-u if closed_gate else u
    var expansion:=pop(age*1.34)
    var glow:=fan(u,.13,.58)
    var a:=BURST if closed_gate else GREEN
    var b:=CORAL if closed_gate else SUNNY
    for j in (3 if quiet else 6):
        var angle:=j*PI/3.+.41+random_w(salt+j)*.24
        var root:=p+polar(angle,w*.11)+UP*8.
        var point:=root+polar(angle+.21*age,w*(.15+.55*expansion))
        point+=UP*13.*sin(age*PI)
        var z:=.58+.41*random_w(salt*11+j)
        var chip:float=glow*(w*.109*z)
        shield(point,chip,a,.79*glow)
        star(point,chip*1.5,b,.64*glow,2.)
        if not quiet:
            for l in [-1.,1.]:
                var path:=polar(angle+PI*.5,l*w*.16*expansion)
                var end:=point+path+polar(angle,w*.117*age)
                star(end,chip*.878,a,glow,.0)
                scroll(root,end,2.92*scale_up,b,glow*.55,2.,u,z,direction*l*5.)

func fissure(p:Vector3,u:float,r:float,seed:int,splinter:bool)->void:
    var a:=fan(u,.092,.48)
    var c:=NOON if splinter else FLAME
    for j in (4 if quiet else 9):
        var angle:float=TAU*j/9.+.21*random_w(j+seed)+.23
        var phase:=pop(u*(1.17+.31*random_w(35*j+seed)))
        var h:=.77+.26*sin(angle*4.6)
        var start:=p+polar(angle,r*(.14+.75*phase)*h)+UP*(7.+sin(u*PI)*15.)
        var velocity:=polar(angle+.37*u,r*(.127+.109*h))+UP*float(11.-14.*u)
        prism(start,velocity,a*wedge(j)*scale_up,c if j%2 else SUNNY,a*.44,angle+u*4.)
        if not quiet:
            scroll(p+UP*8.,start+velocity,3.71*scale_up,c,.683*a,2.,u,h,h*4.)
            star(start,4.72*scale_up,SNOW,.65*a,2.)
    scatter(p+UP*7.,u,r,13,c,seed,35.,1.,-.27)

func wedge(slot:int)->float:
    return 2.7+.74*(slot%4)

func link(p:Vector3,q:int,other:int,u:float,r:float,break_it:bool)->void:
    var v:=fan(u,.113,.65)
    var d:=pop(u*1.47)
    var colour:=DAWN if break_it else PAIR
    var hole:=(.024+.414*d) if break_it else .0
    var center:=p+UP*14.
    halo(center,r,colour,.885*v,11.,u,hole)
    if not break_it and live(q) and live(other):
        var a:=anchor(q)+UP*21.
        var b:=anchor(other)+UP*21.
        if close(a) or close(b):
            for j in [-1.,1.]:
                scroll(a,b,3.3*scale_up,AURA if j<0. else PAIR,.626*v,3.,u,.22,16.*j)
            if close(b):halo(b,r*.77,AURA,.58*v,11.,u)
    if break_it:
        for k in [-1.,1.]:
            var side:=p+Vector3(r*k*(.18+d*.55),13.,sin(PI*u)*r*.14)
            scroll(p+UP*7.,side,4.3*scale_up,SUNNY,.83*v,2.,u,.4,6.*k)
            for j in 4:
                var pitch:=d*PI-.03+float(j)*PI*.12
                prism(side,polar(pitch*j+pitch,r*.199)+UP*8.,3.91*v*scale_up,colour,.29,pitch)
    scatter(p+UP*10.,u,r*.857,11,colour,int(q*18+11),34.,1.,-.68)

func timepiece(p:Vector3,u:float,r:float,locked:bool)->void:
    var v:=fan(u,.111,.77)
    var c:=BURST if locked else NOON
    var root:=p+UP*15.
    var age:=pop(u)
    halo(root,r,c,.827*v,9.,age if not locked else .873)
    if locked:
        halo(root+UP*4.,r*.976,CORAL,fan(u,.294,.67)*.78,12.,u)
    var glow:=v*(.41 if quiet else .73)
    for j in (4 if quiet else 12):
        var theta:=j*TAU/(4. if quiet else 12.)
        var step:=theta-TAU*age
        var a:=root+polar(step,r*.867)
        var end:=root+polar(step-.357,r*.817)
        star(a,(7.74 if j%3==0 else 4.87)*scale_up,DAWN if j%3 else SNOW,glow,1.,theta)
        if not quiet:
            scroll(a,end,2.14*scale_up,c,glow,3.,u,.6,.94)
    if not locked:
        for q in s[2]:
            if live(q) and close(anchor(q)):
                var unit:=anchor(q)+UP*6.
                halo(unit,r*.754,water.tint[q],.55*v,5.,u)
                if not quiet:scatter(unit,u,r*.77,8,c,q,28.,1.,-2.87)

func rewind_field()->void:
    if not s[10]:return
    var age:=ramp(1.-s[10]/3003.)
    var point:=centre if close(centre,1.) else Vector3(look.x,.0,look.z)
    var size:=minf(camera.size*.326,148.)
    timepiece(point,age,size*(.38+.62*pop(age*2.65)),false)
    showpiece(point,4,age*1.65,0,.69)
    if not quiet:scatter(point+UP*24.,age,size*1.5,23,NOON,18,28.,1.,-3.7)

func passive(p:Vector3,q:int,age:float,item:int,salt:int,kind:int,target:int)->void:
    var u:=age/(1.26 if item in [15,18,19,5,6] else 1.15)
    if u>=1. or u<.0:return
    var alpha:=fan(u,.113,.56)
    var col:=Color(Vault.TONES[item])
    var actor:=anchor(q) if live(q) else p
    var power:=1. if q==local_team else .774
    if quiet:power*=.637
    var r:=minf(61.*scale_up,camera.size*.32)*(.33+.67*pop(u*1.92))
    var root:=p+UP*10.
    var a:=alpha*power
    var v:=pop(u*1.16)
    var target_point:=actor+UP*10.
    if item in [6,5,16,18,19,11]:root=root.lerp(target_point,pop(u*1.7))
    var cv:=col.lerp(SNOW,.18)
    nova(root,col,u*2.51,r*.87,.711*power)
    match item:
        0,9:
            # Growth buds outwards. Suppression draws every seed back in.
            var blocked:=item==9
            halo(root,r,col,a*.837,8.,1.-u if blocked else u)
            if blocked:halo(root+UP*2.,r*.91,CORAL,.8*a,12.,u)
            split_beads(p,u,r,salt,blocked)
        1:
            halo(root,r,col,.647*a,2.,u)
            fissure(p,u,r,salt,false)
        3:
            var arrival:=kind==USE
            var angle:=(1.-v)*2.37
            halo(root,r,AURA if arrival else col,.83*a,10.,u,angle)
            halo(root+UP*2.,r*(.837-.26*u),DAWN,.694*a,5.,u,-angle)
            for k in (3 if quiet else 6):
                var bolt:=PI*k/3.+angle
                var dest:=root+polar(bolt,r*(.94-.19*u))
                var exit_vector:=root+polar(bolt+.62,r*(.69*u+.14))
                scroll(dest if arrival else exit_vector,exit_vector if arrival else dest,4.8*scale_up,cv if k%2 else DAWN,.81*a,2.,u,.33,8.)
        4:timepiece(p,u,r,false)
        5:
            halo(root,r,NOON,a*.844,14.,u)
            for k in [-1.,1.]:
                var left:=root+Vector3(k*r*.51,7.,-.68*r)
                var end:=root+Vector3(k*r*.53,7.,.68*r)
                scroll(left,end,4.91*scale_up,col,a,2.,u,.83,k*r*.13)
                star(root+polar(.0,k*r*v),10.*scale_up,cv,.671*a,1.,u*2.)
            scatter(root,u,r*.81,13,AURA,salt,22.,1.,1.16)
        6,16:
            var ward:=item==16
            var side:=.97 if ward else 1.19
            shield(root,r*.78,col,a*(.623 if ward else .779))
            halo(root,r,col,.94*a,4.,u)
            for j in (3 if quiet else 6):
                var angle:=j*PI/3.+PI/6.
                var point:=root+polar(angle,.84*r)
                var jet:=polar(angle+PI*.5,.134*r)
                star(point,8.7*scale_up,SUNNY if ward else SNOW,.854*a,1.,angle)
                prism(point,jet+UP*8.,3.*a*side,col,.39,angle)
            if ward:
                # A pair of gold wings folds over the vow.
                for k in [-1.,1.]:
                    for j in (2 if quiet else 5):
                        var end:=root+Vector3(r*k*(1.08-j*.119),.0,r*(.091*j-.406))
                        scroll(root+polar(.0,k*r*.2),end,3.2*scale_up,cv,.74*a,4.,u,.51*k,7.+j)
        8,17:link(p,q,target,u,r,item==17)
        10:
            halo(root,r,BURST,.77*a,12.,u)
            for j in (4 if quiet else 8):
                var angle:=j*TAU/(4. if quiet else 8.)
                var v1:=root+polar(angle-.328,r*(1.18-.52*v))
                var v2:=root+polar(angle+.322,r*(1.18-.52*v))
                prism(v1,v2-v1,6.38*a*scale_up,FLAME if j%2 else DAWN,.38,angle)
        12:
            # A falling anchor pulls three lines taut.
            halo(root,r,NOON,.739*a,10.,1.-u)
            for k in 3:
                var point:=root+polar(k*TAU/3.+PI/6.,.838*r)
                scroll(root,point,3.1*scale_up,SNOW,.74*a,3.,u,.91,1.2)
                for j in (2 if quiet else 6):
                    var along:=point.lerp(root,.163*(j+1))
                    star(along,(6. if j==0 else 3.)*scale_up,col,.841*a,1.,u*3.)
        13:timepiece(p,u,r,true)
        14:
            halo(root,r,MAUVE,.68*a,14.,1.-u)
            for j in 4:
                var d:=polar(j*PI*.5+.77)
                var pin:=root+d*r*(1.171-.66*v)
                prism(pin,-d*r*.381-UP*5.,4.73*a*scale_up,cv,.77,u*2.)
                star(pin,7.2*scale_up,SNOW,.72*a,1.,PI*.27)
            scatter(root,u,r*.77,11,MAUVE,salt,23.,1.,-.41)
        15:
            halo(root,r*(1.-.41*v),DAWN,a*(1.-u),4.,u)
            halo(root,.85*r,CORAL,.74*a,6.,u)
            fissure(p,u,r*1.12,salt,true)
        18:
            halo(root,r,MAUVE,.824*a,15.,u)
            for k in (3 if quiet else 8):
                var m:=k*TAU/8.+u*.81
                var d:=root+polar(m,.933*r)
                scroll(d,root,4.83*scale_up,MAUVE,.677*a,1.,u,k*.13,-1.62)
                if not quiet:star(d,13.*scale_up,col,.24*a,3.,m,.83,u,.17*k)
        19:
            halo(root,r*1.08,NOON,.921*a,13.,u)
            for j in (3 if quiet else 8):
                var end:=root+polar(TAU*j/8.+.2+u*.22,r*(1.21+.11*sin(j)))
                scroll(root+polar(TAU*j/8.+.2,r*.66),end,3.12*scale_up,col,.83*a,2.,u,j*.18,1.)
                star(end,6.*scale_up,SNOW,.635*a,1.,u*.6)
            for team in s[2]:
                if team!=q and live(team) and close(anchor(team)):
                    halo(anchor(team)+UP*7.,r*.61,NOON,a*.53,13.,u)
        _:pickup(p,q,age,item,salt)

# The two models that sit on a field are the meshes that fly to its traps.
# Keep them separate from the 23 classic items in the player's cabinet.
func coin(point:Vector3,u:float,salt:int,w:float)->void:
    if not ground or ground.gear.size()!=2 or token_count>=badges.size() or u<.0 or u>=1.:return
    var model:=ground.gear[salt%2]
    var token:=badges[token_count]
    var base:Transform3D=ground.rest[String(model.name)]
    var scale:=pop(u*5.)*(1.-smoothstep(.61,1.,u))
    var spin:=.0 if quiet else (1.-pop(u*1.37))*.91-.116*u
    var breadth:=scale*minf(1.35,scale_up)*w*(.73 if quiet else 1.)
    token.mesh=model.mesh
    token.basis=base.basis.rotated(UP,spin).scaled(Vector3.ONE*breadth)
    token.material_override=ground.motor
    token.position=point+UP*(32.+Relief.at(point.x,point.z))+frame.y*scale_up*(8.+11.*u)
    token.visible=true
    token_count+=1

func trigger(point:Vector3,q:int,age:float,item:int,index:int,salt:int)->void:
    if not ground or q<0 or q>=s[2]:return
    var carry:=anchor(q)+UP*13. if live(q) else point+UP*9.
    var landing:=point+UP*8.
    var beam:=water.tint[q].lerp(SNOW,.17)
    var travel:=ramp(age/.43)
    var glow:=fan(travel,.14,.68)
    if not quiet and travel<1.:
        var mid:=carry.lerp(landing,travel)
        var delta:=landing-carry
        var normal:=(delta.cross(UP)).normalized()
        var bend_dist:=clampf(delta.length()*.159,8.,49.)*(-1. if index else 1.)
        mid+=normal*bend_dist*sin(travel*PI)
        if close(mid,64.):
            star(mid,9.8*scale_up,SUNNY,.813*glow,1.,travel*TAU)
            bloom(mid+UP*3.,23.*scale_up,beam,.63*glow)
        if delta.length()>40.:
            scroll(carry,landing,4.01*scale_up,beam,glow*.679,.0,travel,.22,bend_dist)
    if not close(point):return
    var u:=(age-.168)/1.36
    if u<.0 or u>1.:return
    var r:=float(ground.row.radius)
    var a:=fan(u,.156,.51)*(.61 if quiet else 1.)*(.98 if q==local_team else .724)
    var v:=pop(u*1.817)
    var k:=664+14*index
    var angle:=atan2(float(s[k+10]),float(s[k+9]))
    var color:=beam.lerp(DAWN,.293)
    var root:=landing+UP*1.87
    var lens:=r*(.47+.627*v)
    halo(root,lens,beam,a*.584,16.,u,angle)
    coin(root,u*1.33,index,.91)
    if item in [1,4,8,12]:
        # Cleared passage, repair and shelter.
        halo(root+UP*3.,lens*.89,GREEN if item==4 else DAWN,.686*a,8. if item==4 else 4.,u)
        if item!=4:shield(landing,r*.82*v,beam,.438*a,.47)
    elif item in [2,5,7,11,15]:
        var reverse:=item==5 or item==7
        var cycle:=u*1.48
        for j in (3 if quiet else 8):
            var yaw:=angle+TAU*j/8.+cycle*(.31 if reverse else -.43)
            var dst:=root+polar(yaw,r*.91)
            var src:=root+polar(yaw+.566,r*.27)
            scroll(dst if reverse else src,src if reverse else dst,4.27*scale_up,color,.64*a,2.,ramp(u*1.12),.43,17. if item==5 else 6.)
            star(dst,5.17*scale_up,DAWN,.84*a,1.,yaw)
    elif item in [3,9]:
        halo(landing,lens*.94,color,a*.62,12. if item==3 else 5.,v,angle)
        for j in 3:
            var phase:=u*2.11-j*.47
            if phase>0. and phase<1.:halo(root,r*phase,beam,a*(1.-phase)*.78,5.,phase)
    elif item in [6,10,13]:
        halo(root,lens*.87,NOON if item!=13 else MAUVE,.69*a,13. if item==6 else 10. if item==10 else 15.,u)
        if item==10 and age<.95 and not quiet:
            var other:=664+14*(1-index)
            var link_end:=Vector3(s[other],12.,s[other+1])
            scroll(root,link_end,4.61*scale_up,beam,.64*a,.0,ramp(u*1.81),.17,34.)
    elif item==14:
        for j in (3 if quiet else 10):
            var m:=angle+TAU*j/10.
            var edge:=root+polar(m,r*.88)
            var turn:=root+polar(m+.28,r*.47)
            scroll(root,turn,4.1*scale_up,DAWN,.82*a,.0,v,.481,4.)
            scroll(turn,edge,3.62*scale_up,beam,.91*a,3.,u,.57,-3.)
            star(edge,8.*scale_up,SNOW,.8*a,1.,m)
    else:
        halo(root,r*(1.-.6*v),AURA,.63*a,1.,v)
    scatter(root,u,lens*.88,12,DAWN,salt,46.,1.,.39)

func surge(p:Vector3,age:float,style:int,index:int,salt:int)->void:
    if not ground or not s[4] or index not in [0,1]:return
    var k:=664+14*index
    if s[k+6]>=0:return
    var width:=float(ground.row.radius)
    var axis:=atan2(float(s[k+10]),float(s[k+9]))
    var u:=age/.88
    if u>=1.:return
    var a:=fan(u,.118,.43)*(.32 if quiet else .57)
    var v:=pop(u*1.56)
    var source:=p+UP*5.
    if style in [1,5,10,14,15,16]:
        var hue:=ICE if style==5 else DAWN if style==14 else CORAL
        halo(source,width*v,hue,.75*a,2.,u)
        if quiet:return
        for i in 7:
            var phi:=axis+TAU*(i+random_w(salt+i)*.5)/7.
            var d:=polar(phi,width*.77)
            var mid:=source+(v-.177)*d
            if style==14:
                scroll(source,source+d,3.38*scale_up,hue,a*.93,.0,u,.43,4.)
            else:
                prism(mid,polar(phi,width*.14)+UP*(11.*sin(PI*u)),4.61*a,hue,a,phi)
        scatter(source,u,width*.79,10,hue,salt,32.,1.,.25)
    elif style in [0,12,13,17]:
        for offset in [-.41,.0,.41]:
            var lateral:=polar(axis+PI*.5,width*offset)
            var d:=polar(axis,width*.81)
            scroll(source+lateral-d,source+lateral+d,4.11*scale_up,NOON,.88*a,2.,u,offset+1.,1.8)
    elif style in [2,3,6,9]:
        var hue:=MAUVE if style==9 or style==6 else AURA
        halo(source,width*(1.-.61*v),hue,.61*a,10. if style==9 else 7.,u)
        if not quiet:
            for j in 6:scroll(source+polar(j*TAU/6.,width*.82),source,3.73*scale_up,hue,a,1.,u,j*.11,1.7)
    else:
        halo(source,width*v,NOON if style==7 else GREEN,.56*a,16.,u,axis)
        scatter(source,u,width*.65,9,AURA,salt,23.,1.,-.57)

# Integrate concurrent casts in simulation time. Count the cast once,
# never the five individual hits of a single freeze. Fading a support
# effect should not make the other teams flash or dim on the next step.
func overview_light()->float:
    if overview<.001:return 1.
    var weight:=.0
    var wards:=.0
    for i in range(832,s[60],10):
        var age:=(current-s[i+1])*.001
        if age<.0 or age>1.997:continue
        var which:=s[i+2]
        var item:=s[i+6]
        var envelope:=fan(age/1.946,.058,.419)
        if which==USE and s[i+7]==-1 and s[i+9]==2 and (item==23 or item in SLOTS):
            weight+=envelope*1.13
        elif which==CACHE and item==2:weight+=envelope
        elif which in [CACHE,TAKE,THROW,FALL]:
            weight+=.47*fan(age/1.284,.061,.297)
    for q in s[2]:
        var k:=64+80*q
        if not s[k]:continue
        var timers:=maxi(maxi(s[k+26],s[k+36]),maxi(s[k+25],s[k+38]))
        wards+=.306*smoothstep(.0,721.,float(timers))
    var concurrent:=smoothstep(1.166,2.91,weight+wards)
    return 1.-overview*.514*concurrent

func actions(i:int)->void:
    var serial:=s[i]
    var at:=s[i+1]
    var tag:=s[i+2]
    var q:=s[i+3]
    var p:=Vector3(s[i+4],.0,s[i+5])
    var item:=s[i+6]
    var target:=s[i+7]
    var value:=s[i+8]
    var stage:=s[i+9]
    var age:=(current-at)*.001
    if age<.0 or age>2.26:return
    var actor:=anchor(q) if live(q) else p
    var first:=serial>last_id and age<.258
    var gear:=SLOTS.find(item) if item!=23 else 3
    var skill:=tag==USE and target==-1 and stage==2 and gear>=0
    var take:=tag==CACHE and gear>=0
    var mine:=q==local_team
    var visible_here:=close(p)
    # Keep the local cast intact. Tone down a supporting glow while
    # leaving targeting, the actual 3D emblems and all orders untouched.
    cloud_factor=1. if mine else broad_glow
    var colour:=Color(Vault.TONES[7 if item==23 else item]) if item>=0 and item<24 else DAWN
    if first:
        if take and mine:feeds[gear]=at
        if mine and tag==CACHE and item>=0 and item<23:
            item_at=at
            item_id=item
            item_delta=value
        if skill and mine:
            previous_cast[gear]=at
            press_id=gear
        if tag in [CACHE,TAKE] and (mine or visible_here):
            var ear:="deny" if value<0 else "store" if take or tag==TAKE else "power%02d"%item
            if tag==TAKE or item!=2:voices.append([ear,p,.0 if mine else -8.])
        if tag==USE and item==3 and stage==2 and (mine or visible_here):
            voices.append(["arrive",p,-.8 if mine else -7.])
        if tag==THROW and (mine or visible_here):
            voices.append(["switch%d"%(item%6),p,-1.4 if mine else -7.])
        if tag==WARNING and close(p,28.) and target in [0,1] and s[670+14*target]<0:
            voices.append(["forecast",p,-6.44])
        if skill or (tag==CACHE and item==2):
            var slot:=gear if gear>=0 else 0
            var cue:="power%02d"%(SLOTS[slot] if gear>=0 else 2)
            if mine or visible_here or slot!=1:
                voices.append([cue,p if item==22 else actor,.0 if mine else -4.])
            if mine or visible_here:
                flare_time[q]=at
                flicker[q]=1. if mine else .62
                impact_colour=colour
        if tag==USE and stage in [3,5,7] and (target==local_team or q==local_team) and current-next_heat>0:
            voices.append(["ward" if stage==5 else "deny",p,-3.])
            next_heat=current+246
        if tag==FALL and (mine or visible_here):voices.append(["sink",p,-4.])
    if tag in [CACHE,USE,TAKE,THROW,FALL,REWIND]:current_events.append(i)
    if tag==REWIND:
        if first:voices.append(["power04",centre,.0])
        rewind_field()
        return
    if age>1.95:return
    # Keep a casting emblem above the actor and leave the impact unobscured.
    if skill:
        if close(actor):
            if item==20:snow_pulse(actor,age,serial)
            if item==21:thaw(actor,age,serial)
            if item==23:solar(actor,q,age,serial,false)
            if item==22:
                var v:=age/1.13
                halo(actor+UP*7.,73.*scale_up*pop(v*1.83),MAUVE,fan(v,.136,.39),3.,v,.0,.0,1.)
                nova(actor+UP*14.,MAUVE,v*1.78,87.)
                scatter(actor+UP*7.,v,53.,16,NOON,serial,37.,1.,-2.06)
            showpiece(actor,7 if item==23 else item,age/1.24,q)
        if item==22 and age<.83 and not quiet:
            scroll(actor+UP*12.,p+UP*14.,10.,MAUVE,1.,.0,age/.83,1.,28.)
        return
    if tag==USE and target>=0 and item in [7,20,2]:
        if stage in [3,5,7]:
            if visible_here:resist(p,target,age,item,stage==5)
        elif (item==7 and stage==2) or stage==6:
            if not quiet and age<.739:
                var c:=CORAL if item==7 else FROST
                scroll(actor+UP*14.,p+UP*13.,4.89*scale_up,c,.69 if s[2]<=3 else .51,.0,age/.739,.38,15.)
            if visible_here:
                if item==7:solar(p,target,age,serial,true)
                elif live(target) and last_ice[target]:freeze_hit(p,target,age,serial)
        return
    if tag==CACHE and value<0:
        if visible_here:
            halo(p+UP*11.,54.*scale_up,BURST,fan(age,.11,.47),6.,age)
            scatter(p+UP*6.,age,39.,8,BURST,serial,33.)
        return
    if take or tag==TAKE:
        if visible_here:
            pickup(p,q,age,item if take else -1,serial)
            if take:showpiece(p,item,age/.89,q,.53)
            else:coin(p,age/.99,maxi(0,target),.783)
        return
    if tag in [CACHE,USE] and item>=0 and item<20 and visible_here:
        if item==2 and tag==CACHE:snow_pulse(p,age,serial)
        elif item==11:warm_current(p,age,serial)
        else:passive(p,q,age,item,serial,tag,target)
        if tag==CACHE:showpiece(p,item,age/1.05,q,.56)
    if tag==THROW:trigger(p,q,age,item,target,serial)
    if tag==HAZARD and visible_here:surge(p,age,item,target,serial)
    if tag==FALL and visible_here:
        scatter(p+UP*6.,age/1.7,74.,27,water.tint[q],serial,71.,2.)
        halo(p+UP*4.,87.*pop(age),water.tint[q],fan(age,.09,.53),7.,age)

func enduring()->void:
    for q in s[2]:
        if not live(q):continue
        cloud_factor=1. if q==local_team else broad_glow
        var i:=64+80*q
        var p:=anchor(q)
        if not close(p,136.):continue
        if s[i+26]>0:
            var alpha:=smoothstep(.0,530.,float(s[i+26]))
            shield(p,hull(q)*1.392,DAWN,.826*alpha)
        if s[i+36]>0:
            var w:=smoothstep(.0,604.,float(s[i+36]))
            halo(p+UP*2.,hull(q)*1.624,FLAME,.53*w,4.,t)
        if s[i+15]>0 and not last_ice[q]:
            var w:=smoothstep(.0,694.,float(s[i+15]))
            halo(p+UP*3.,hull(q)*1.53,AURA,.41*w,1.,t,t*.11)
        if s[i+25]>0:
            halo(p+UP*3.,hull(q)*1.39,NOON,.62,5.,t)
        if s[i+38]>0:
            halo(p+UP*4.,hull(q)*1.51,MAUVE,.68,3.,t)
        var v:=(current-flare_time[q])*.001
        if quiet or v>.741:continue
        var force:=flicker[q]*fan(v/.741,.13,.24)
        if force>border:border=force
        if q==local_team:
            punch=maxf(punch,force)
            bend=maxf(bend,.93*force)
            impact=Vector2(sin(22.*v),.74*sin(32.*v))*force

func step(data:PackedInt32Array,view:Camera3D,calm:bool)->void:
    camera=view
    frame=view.basis
    eye=frame.z
    look=view.position-eye*Relief.AWAY
    scoping=view.size*view.get_viewport().get_visible_rect().size.aspect()*.5
    quiet=calm
    scale_up=clampf(view.size/338.,.74,1.59)
    overview=smoothstep(228.,533.,view.size)
    s=data
    current=s[0]
    t=current*.001
    voices.clear()
    current_events.clear()
    cast_count=0
    token_count=0
    border=.0
    punch=.0
    bend=.0
    impact=Vector2.ZERO
    for mat in lit:
        mat.set_shader_parameter("clock",t)
        mat.set_shader_parameter("calm",float(quiet))
    broad_glow=overview_light()
    cloud_factor=broad_glow
    chill()
    vortex()
    cold_spot=Vector3.ZERO
    var top:=last_id
    for i in range(832,s[60],10):
        actions(i)
        top=maxi(top,s[i])
    last_id=top
    if cold_spot.z>0. or reflecting:
        reflecting=cold_spot.z>0.
        ground.base.set_shader_parameter("cold_spot",cold_spot)
    cloud_factor=broad_glow
    enduring()
    cloud_factor=broad_glow
    plumes()
    cloud_factor=1.
    for j in range(cast_count,actors.size()):actors[j].visible=false
    for j in range(token_count,badges.size()):badges[j].visible=false
    for batch in chains:batch.commit()
