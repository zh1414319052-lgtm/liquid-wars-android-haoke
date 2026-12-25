# SPDX-License-Identifier: GPL-3.0-or-later
## One true beveled mesh per live particle through a single instanced draw.
## Ground traces and luminous transfers are separate from the contact rules.
extends Node3D
const Lamps=preload("res://shoals/lumens.gd")
const HEX=preload("res://shoals/electro.gdshader")
const GAP=preload("res://shoals/spark_gap.gdshader")
const Relief=preload("res://shoals/relief.gd")
const COUNT=25*15
var chart_width:=1200.
var wide:=480
var tall:=288
const PALETTE0=["40bcff","ff3075","ffac19","3ff6ac","bc65ff","bfea38"]
const PALETTE1=["2bbaff","ff7117","ffde37","31de98","b982ff","ff55b8"]
var tint:Array[Color]=[]
var hues=PackedVector3Array()
var status:Array[Vector4]=[]
var sheet:ImageTexture
var water:ShaderMaterial
var tiles:MultiMesh
var skin:MultiMeshInstance3D
var high_contrast:=false
var gentle:=false
var snapshot:Image
var data_cells:Image
var ribbon:ImageTexture
var size_rows:=0
var signals:Lamps
var shadows:=0
var pitch:=2.5
var last_cell_count:=0
var last_contacts:=0

func armour()->ArrayMesh:
    # Lip, raised conductor and central recess. Each side is independently
    # tessellated to keep the corner sharp at the closest camera setting.
    var output:=ArrayMesh.new()
    var p:=PackedVector3Array()
    var c:=PackedInt32Array()
    var radii:=[1.,.921,.848,.663,.606,.458]
    var lift:=[.016,.52,.824,.824,.616,.847]
    for row in radii.size():
        for k in 6:
            var a:=TAU*k/6.
            var r:float=radii[row]
            p.append(Vector3(r*cos(a),lift[row],r*sin(a)))
            if not row:continue
            var i:=row*6+k
            var j:=row*6+(k+1)%6
            c.append_array(PackedInt32Array([i-6,j-6,j,i-6,j,i]))
    for j in range(1,5):c.append_array(PackedInt32Array([30,30+j,31+j]))
    var data:=[]
    data.resize(ArrayMesh.ARRAY_MAX)
    data[Mesh.ARRAY_VERTEX]=p
    data[Mesh.ARRAY_INDEX]=c
    output.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
    return output

func setup()->void:
    snapshot=Image.create_empty(wide,tall,false,Image.FORMAT_RGBA8)
    sheet=ImageTexture.create_from_image(snapshot)
    water=ShaderMaterial.new()
    water.shader=HEX
    tiles=MultiMesh.new()
    tiles.transform_format=MultiMesh.TRANSFORM_3D
    tiles.mesh=armour()
    tiles.custom_aabb=AABB(Vector3(-50,-20,-50),Vector3(2700,300,2100))
    skin=MultiMeshInstance3D.new()
    skin.multimesh=tiles
    skin.material_override=water
    skin.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(skin)
    signals=Lamps.new(self,Lamps.square(),GAP,752,2)
    resize(8192)
    for i in 6:status.append(Vector4.ZERO)
    palette(false,0,false)

# The density sheet follows the chart: 0.4 texels for every world unit. The
# texture object stays, because the ground already holds on to it.
func fit(size:Vector2)->void:
    chart_width=size.x
    wide=int(size.x)*2/5
    tall=int(size.y)*2/5
    if snapshot.get_width()!=wide or snapshot.get_height()!=tall:
        snapshot=Image.create_empty(wide,tall,false,Image.FORMAT_RGBA8)
        sheet.set_image(snapshot)
    water.set_shader_parameter("span",size)
    water.set_shader_parameter("tier_map",Relief.texture)

func resize(n:int)->void:
    if n<=tiles.instance_count:return
    size_rows=maxi(16,ceili(n/4096.)*16)
    tiles.instance_count=size_rows*256
    tiles.visible_instance_count=0
    data_cells=Image.create_empty(512,size_rows,false,Image.FORMAT_RGBA8)
    ribbon=ImageTexture.create_from_image(data_cells)
    water.set_shader_parameter("residents",ribbon)

func palette(accessible:bool,choice:int,calm:bool)->void:
    high_contrast=accessible
    gentle=calm
    tint.clear()
    hues.clear()
    var codes:Array=PALETTE1 if accessible else PALETTE0
    for i in 6:
        var rgb:=Color(codes[choice if i==0 else 0 if i==choice else i])
        tint.append(rgb)
        hues.append(Vector3(rgb.r,rgb.g,rgb.b))
    water.set_shader_parameter("tones",hues)
    water.set_shader_parameter("contrast",accessible)
    water.set_shader_parameter("calm",float(calm))

func environment_tint(bed:Color)->void:
    # The rust and copper fields carry more red fill into smoked ruby
    # cells than the stone and sea beds. Sample their own art palette.
    water.set_shader_parameter("copper",smoothstep(.036,.361,bed.r-maxf(bed.g,bed.b)))

func clear()->void:
    tiles.visible_instance_count=0
    signals.commit()
    snapshot.fill(Color(0,0,0,0))
    sheet.update(snapshot)
    last_cell_count=0
    last_contacts=0

func feed(s:PackedInt32Array,data:PackedByteArray,t:float)->void:
    if data.size()!=wide*tall*4+COUNT or s[16]<1 or s[63]<s[62] or s[63]+2*s[18]!=s.size():return
    data.resize(wide*tall*4)
    snapshot.set_data(wide,tall,false,Image.FORMAT_RGBA8,data)
    sheet.update(snapshot)
    for i in s[2]:
        var k:=64+i*80
        status[i]=Vector4(clampf(s[k+22]/480.,0.,1.),
            clampf(maxi(s[k+26],s[k+75])/420.,0.,1.),
            clampf(s[k+72]/480.,0.,1.),
            clampf(maxi(s[k+25],s[k+17])/580.,0.,1.))
    pitch=chart_width/s[16]
    resize(s[18])
    var series:=s.slice(s[63]).to_byte_array()
    series.resize(2048*size_rows)
    data_cells.set_data(512,size_rows,false,Image.FORMAT_RGBA8,series)
    ribbon.update(data_cells)
    tiles.visible_instance_count=s[18]
    last_cell_count=s[18]
    var cam:=get_viewport().get_camera_3d()
    var size:=cam.size if cam else 240.
    water.set_shader_parameter("pitch",pitch)
    water.set_shader_parameter("effects",status)
    water.set_shader_parameter("clock",t)
    water.set_shader_parameter("contact",smoothstep(3.,46.,float(s[23]))*(.32 if gentle else 1.))
    water.set_shader_parameter("distant",smoothstep(265.,600.,size))
    water.set_shader_parameter("distance_light",smoothstep(125.,163.,size))
    arcs(s,size)

func axes(d:Vector2,x:float,y:float)->Basis:
    var u:=Vector3(d.x,0.,d.y)
    return Basis(u*x,Vector3(d.y,0.,-d.x)*y,Vector3.UP)

func arcs(s:PackedInt32Array,extent:float)->void:
    var strength:=.42 if gentle else 1.
    var zoom:=clampf(extent/238.,1.,1.55)
    var lift:=Vector3.UP*10.8
    last_contacts=0
    for i in range(s[62],s[63],8):
        var j:=s[i+4]
        var age:=s[i+5]/264.
        var hop:=s[i+6]
        var trail:=hop< -1
        if age>=1. or (hop== -1 and (gentle or age>.24)):continue
        var a:=Vector2(s[i],s[i+1])*.0625
        var b:=Vector2(s[i+2],s[i+3])*.0625
        var dir:=(b-a).normalized()
        var pos:=Vector3(b.x,0.,b.y)+lift
        var at:=Vector3(a.x+b.x,.0,a.y+b.y)*.5+lift
        var opacity:=(1.-age*age)*strength*(.189 if hop== -1 else .913)
        if trail:
            var distance:=float(-2-hop)/10.
            var pulse:=1.-smoothstep(.06,.39,absf(age*1.93+distance-.94))
            opacity*=clampf(.937+.038*hop-age*.473+.42*pulse,.11,1.12)
        var seed:=fposmod(s[i+7]*.61803399,1.)
        var hue:=tint[j].lerp(Color("f4edff"),.19 if trail else .33)
        hue.a=opacity
        var r:=a.distance_to(b)
        if r<.02:continue
        var m:=axes(dir,r*.73,maxf(1.,r*(.95 if trail else .903))*sqrt(zoom))
        signals.push(at,m,hue,Color(age,seed,.0,.0))
        if hop>=0:
            var wide:=pitch*zoom*(1.57+seed*.69)*(1.-age*.73)
            if not gentle and hop==0:
                # The footprint stays centred on a captured unit. At most
                # one brief halo per 189 ms and participating colour.
                var span:=pitch*(4.7+1.15*age)*zoom
                var bloom:=Color(tint[j].lerp(Color.WHITE,.136),opacity*.353)
                signals.push(pos,axes(dir,span,span*.82),bloom,Color(age,seed,1.5,.0))
            var axis:=Vector2.from_angle(seed*1.5+age*.28)
            signals.push(pos,axes(axis,wide,wide*.719),Color(tint[j],opacity*.5),Color(age,seed,1.,.0))
            if not gentle and hop%2==0:
                for k in 3:
                    var v:=Vector2.from_angle(seed*6.28+2.0944*k+1.8)
                    var stem:=Vector3(v.x,.0,v.y)
                    var h:=pitch*(.28+seed*.18)*zoom
                    var tip:=pos+stem*(h*(.93+age*3.1))
                    signals.push(tip,axes(v,h*.81,.413*zoom),Color(Color("ffe1a3"),opacity*.684),Color(age,seed,.7,.0))
        last_contacts+=1
    signals.commit()
