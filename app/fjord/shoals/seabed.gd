# SPDX-License-Identifier: GPL-3.0-or-later
## Load one physical basin at a time. The other shores are not kept in memory.
extends Node3D
const Shore=preload("res://shoals/roster.gd")
const Vault=preload("res://shoals/vault.gd")
const Track=preload("res://shoals/terrain.gdshader")
const Relief=preload("res://shoals/relief.gd")
const Contact=preload("res://shoals/contact.gdshader")
const Grain=preload("res://art/wave.png")
var row:Dictionary
var terrain:Node3D
var parts:Dictionary={}
var rest:Dictionary={}
var span:=Vector2(1200.,720.)
var base:ShaderMaterial
var motor:ShaderMaterial
var index:=-1
var score:=0.
var wet:=false
var gear:Array[MeshInstance3D]=[]
var walking:=false

# Pictures are single-use compressed WebP bytes, identical to the Blender
# export. Keep decoding away from the render thread when changing fields.
class Exposure:
    var sheet:Image
    var heights:Image
    var tiers:Image
    func develop(scene:PackedScene)->void:
        sheet=open(scene.get_meta("webp"))
        heights=open(scene.get_meta("height"))
        tiers=open(scene.get_meta("tier"))
        # Zooming out never shimmers: the picture carries its own mipmaps.
        if sheet:sheet.generate_mipmaps()
    func open(bytes:PackedByteArray)->Image:
        var pic:=Image.new()
        return pic if pic.load_webp_from_buffer(bytes)==OK else null

var prepared:int=-1
var ticket:Exposure

static func mobile_path(n:int)->String:
    return "res://mobile/field%02d.scn"%n

func decode(n:int,scene:PackedScene)->int:
    ticket=Exposure.new()
    prepared=n
    return WorkerThreadPool.add_task(ticket.develop.bind(scene),true,"Develop atlas")

static func material(source:Shader,settings:Dictionary)->ShaderMaterial:
    var shade:=ShaderMaterial.new()
    shade.shader=source
    for k in settings:shade.set_shader_parameter(k,settings[k])
    return shade

func pt(i:int)->Vector2:
    var q:Array=row.points[i]
    return Vector2(q[0],q[1])

func discharge()->void:
    index=-1
    parts.clear()
    rest.clear()
    gear.clear()
    if terrain:
        remove_child(terrain)
        terrain.free()
        terrain=null

func load_chart(n:int,liquid:ImageTexture,hues:PackedVector3Array)->bool:
    if n==index and terrain:
        base.set_shader_parameter("tones",hues)
        resets()
        return true
    discharge()
    if n<1 or n>50 or Shore.ARENAS[n].is_empty():return false
    row=Shore.ARENAS[n]
    var scene:PackedScene=load(mobile_path(n))
    if not scene or not scene.has_meta("height"):return false
    if ticket==null or prepared!=n:
        ticket=Exposure.new()
        ticket.develop(scene)
    var shot:=ticket
    ticket=null
    prepared=-1
    if shot.sheet==null or shot.heights==null or shot.tiers==null:return false
    span=Vector2(row.size[0],row.size[1])
    Relief.install(span,shot.tiers)
    terrain=scene.instantiate()
    if not terrain:return false
    add_child(terrain)
    index=n
    var ground:=MeshInstance3D.new()
    ground.name="Bed"
    ground.mesh=table()
    ground.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    terrain.add_child(ground)
    var dark:=Color(row.colors[0]).srgb_to_linear()
    base=material(Track,{"albedo_map":ImageTexture.create_from_image(shot.sheet),"height_map":ImageTexture.create_from_image(shot.heights),"tier_map":Relief.texture,"field_tex":liquid,"grain":grit(),"tones":hues,"span":span,"beyond":Vector3(dark.r,dark.g,dark.b)*.35})
    ground.material_override=base
    var key:int=row.key
    motor=material(Contact,{"cuts":liquid,"cell":true,"voltage":true}) if key==61 else Vault.paint()
    if key!=61:motor.set_shader_parameter("medallion",true)
    for node:MeshInstance3D in terrain.find_children("*","MeshInstance3D",true,false):
        parts[String(node.name)]=node
        rest[String(node.name)]=node.transform
        node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        if node!=ground:node.material_override=motor
    if not parts.has("Charm0") or not parts.has("Charm1"):
        push_error("Missing charm in %d"%index)
        discharge()
        return false
    gear=[parts.Charm0,parts.Charm1]
    resets()
    return true

static var sand:ImageTexture
static func grit()->ImageTexture:
    if not sand:
        var pic:Image=(load("res://shoals/grain.png") as Texture2D).get_image()
        if pic.is_compressed():pic.decompress()
        pic.generate_mipmaps()
        sand=ImageTexture.create_from_image(pic)
    return sand

# One sheet under the whole picture. It runs on past the edge so that the
# gallery view never ends in a hard line.
func table()->ArrayMesh:
    var a:=Vector2(-2600.,-2600.)
    var b:=span+Vector2(2600.,2600.)
    var data:=[]
    data.resize(Mesh.ARRAY_MAX)
    data[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(a.x,0.,a.y),Vector3(b.x,0.,a.y),Vector3(b.x,0.,b.y),Vector3(a.x,0.,b.y)])
    data[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2,0,2,3])
    var mesh:=ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
    return mesh

func resets()->void:
    for k in rest:
        parts[k].transform=rest[k]
        parts[k].visible=true
    wet=false
    score=0.
    if index!=50:
        motor.set_shader_parameter("gain",.372)
        motor.set_shader_parameter("flashing",.0)
        motor.set_shader_parameter("horizon",0.)
    base.set_shader_parameter("cold_spot",Vector3.ZERO)
    base.set_shader_parameter("dug",false)
    base.set_shader_parameter("clock",0.)

func turn(t:float,calm:bool,dug:bool)->void:
    if wet!=dug:
        wet=dug
        base.set_shader_parameter("dug",wet)
    base.set_shader_parameter("clock",t*(.24 if calm else 1.))
    if index!=50:
        motor.set_shader_parameter("gain",.884)
        motor.set_shader_parameter("flashing",.37*float(not calm))
        motor.set_shader_parameter("horizon",sin(t*2.24)*20.)
