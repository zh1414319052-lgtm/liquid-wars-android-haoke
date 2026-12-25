# SPDX-License-Identifier: GPL-3.0-or-later
## The halo, the actual object and its chew indicator are deliberately
## separate. The root of the indicator is the hit point, regardless of zoom.
extends Node3D
const Vault=preload("res://shoals/vault.gd")
const Bay=preload("res://shoals/seabed.gd")
const Waters=preload("res://shoals/waters.gd")
const Relief=preload("res://shoals/relief.gd")
const SIGIL=preload("res://shoals/circle.gdshader")
var halos:Array[MeshInstance3D]=[]
var shades:Array[ShaderMaterial]=[]
var bodies:Array[MeshInstance3D]=[]
var glass:Array[ShaderMaterial]=[]
var chart:Bay
var waters:Waters
var library:Vault
var tones:PackedVector3Array
var hint:=-1
var active:=PackedInt32Array()
var first_seen:=PackedFloat32Array()
var centers:=PackedVector3Array()

func setup(vault:Vault,seabed:Bay,field:Waters)->void:
    chart=seabed
    library=vault
    waters=field
    active.resize(8)
    first_seen.resize(8)
    centers.resize(8)
    active.fill(-1)
    var face:=PlaneMesh.new()
    face.size=Vector2(2.3,2.3)
    for i in 10:
        var halo:=MeshInstance3D.new()
        var m:=Bay.material(SIGIL,{"role":0 if i<6 else 1 if i<8 else 2,"size_scale":1.15,"noise_tex":Bay.Grain})
        halo.mesh=face
        halo.material_override=m
        halo.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        halo.visible=false
        add_child(halo)
        halos.append(halo)
        shades.append(m)
        if i>=6:continue
        var piece:=MeshInstance3D.new()
        piece.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        var enamel:=Vault.paint()
        piece.material_override=enamel
        piece.visible=false
        piece.lod_bias=2.
        add_child(piece)
        bodies.append(piece)
        glass.append(enamel)
    for value in Vault.TONES:
        var c:=Color(value)
        tones.append(Vector3(c.r,c.g,c.b))

func reset()->void:
    active.fill(-1)
    for o in bodies:o.visible=false
    for o in halos:o.visible=false
    for j in 2:
        var m:=shades[8+j]
        m.set_shader_parameter("style",int(chart.row.hazard))
        m.set_shader_parameter("region",int(chart.row.key))
        m.set_shader_parameter("feature",int(chart.row.art))
        m.set_shader_parameter("which",j)

func tick(s:PackedInt32Array,t:float,camera:Camera3D,quiet:bool,survey:bool,settled:=false)->void:
    var zoom:=clampf(camera.size/291.,.89,1.68)
    var bob:=float(not quiet)
    for i in 8:
        var native:=i>=6
        var k:=634+10*(i-6) if native else 696+i*10
        var kind:=(-1 if not s[k+2] or not s[4] else 24) if native else s[k]
        if kind==23:kind=7
        var body:=chart.gear[i-6] if native else bodies[i]
        var h:=halos[i]
        var m:=shades[i]
        if kind<0 or s[k+3]<=0:
            body.visible=false
            h.visible=false
            active[i]=-1
            continue
        h.visible=not survey
        body.visible=true
        var local_time:=t*1.91+i*1.773
        var hp:=clampf(s[k+3]/1200.,0.,1.)
        var chewed:=1.-hp
        var tip:=Vector2(s[k],s[k+1]) if native else Vector2(s[k+1],s[k+2])
        var floor_y:=Relief.at(tip.x,tip.y)
        var ground:=Vector3(tip.x,1.78+floor_y,tip.y)
        if active[i]!=kind or centers[i].distance_squared_to(ground)>1.:
            active[i]=kind
            centers[i]=ground
            first_seen[i]=t
            m.set_shader_parameter("tint",Vector3(1.,.74,.23) if native else tones[kind])
        m.set_shader_parameter("quiet",1.-bob)
        m.set_shader_parameter("clock",t+i)
        m.set_shader_parameter("charging",chewed)
        var arrive:=clampf((t-first_seen[i])*2.56,0.,1.)
        if survey or settled:arrive=1.
        var pop:=1.+bob*(.124*sin(arrive*PI)-.72*pow(1.-arrive,3.))
        var d:=(.71+.29*sqrt(hp))*pop
        var radius:=(19.8 if native else 15.4)*zoom
        h.position=ground
        h.basis=Relief.lie(tip.x,tip.y).scaled(Vector3.ONE*radius)
        var up:=1.42+cos(local_time)*bob*1.8
        var hover:=Vector3(tip.x,floor_y+16.7+up*1.7+7.*chewed,tip.y)
        if native:
            var neutral:Transform3D=chart.rest["Charm%d"%(i-6)]
            body.basis=neutral.basis.rotated(Vector3.UP,(.105*sin(local_time) if chart.index==50 else .21*sin(local_time))*bob).scaled(Vector3.ONE*(.97+.12*zoom)*d)
            body.position=hover
        elif kind>=0 and kind<=22:
            var a:=sin(local_time)
            var sway:=bob*Vector3(.16*a,.48*sin(local_time*.83),.068*sin(local_time*.42))
            var energy:=smoothstep(.02,.4,chewed)
            var light:=glass[i]
            light.set_shader_parameter("flashing",energy*(.48+.35*sin(local_time*8.))+maxf(.0,.42-arrive))
            light.set_shader_parameter("horizon",sin(t*12.)*14.)
            library.mount(body,kind,radius*1.88*d,camera.basis,sway,hover)
    for j in 2:
        var k:=664+j*14
        var p:=halos[8+j]
        p.visible=s[4] and not survey
        if not p.visible:continue
        var m:=shades[8+j]
        var owner:=s[k+6]
        var phase:=3 if owner!=-1 else s[k+2]
        var q:=Vector2(s[k+9],s[k+10]).normalized()
        var swatch:=Vector3(.33,.81,1.)
        if phase==1:swatch=Vector3(1.,.61,.08)
        if phase==2:
            if s[47] in [0,2,3,7,13]:swatch=Vector3(.19,.81,.982)
            elif s[47] in [5,12]:swatch=Vector3(.48,.89,1.)
            elif s[47] in [6,9]:swatch=Vector3(.79,.47,1.)
            elif s[47] in [4,11]:swatch=Vector3(.74,.92,.22)
            else:swatch=Vector3(1.,.27,.12)
        if owner!=-1:swatch=waters.hues[owner]
        p.position=Vector3(s[k],.92+Relief.at(s[k],s[k+1]),s[k+1])
        p.basis=Relief.lie(s[k],s[k+1],30.).scaled(Vector3.ONE*float(chart.row.radius))
        m.set_shader_parameter("opacity",1. if phase!=0 else .69)
        m.set_shader_parameter("clock",t)
        m.set_shader_parameter("quiet",1.-bob)
        m.set_shader_parameter("route",q)
        m.set_shader_parameter("stage",phase)
        m.set_shader_parameter("age",s[k+4]*.001 if phase!=3 else (int(chart.row.span)-s[k+7])*.001)
        m.set_shader_parameter("fuel",s[k+3]/float(chart.row.warn))
        m.set_shader_parameter("tint",swatch)
