# SPDX-License-Identifier: GPL-3.0-or-later
## Load one physical basin at a time. The other shores are not kept in memory.
extends Node3D
const Shore=preload("res://shoals/roster.gd")
const Vault=preload("res://shoals/vault.gd")
const Track=preload("res://shoals/conduit.gdshader")
const Contact=preload("res://shoals/contact.gdshader")
const Grain=preload("res://art/wave.png")
var row:Dictionary
var terrain:Node3D
var parts:Dictionary={}
var rest:Dictionary={}
var deck:ShaderMaterial
var base:ShaderMaterial
var motor:ShaderMaterial
var inks:Array[ShaderMaterial]=[]
var index:=-1
var score:=0.
var wet:=false
var gear:Array[MeshInstance3D]=[]
var rotor:Node3D
var axis:=Vector3.ZERO
var walking:=false

# Lightmaps are single-use compressed WebP bytes, identical to the Cycles
# export. Keep decoding away from the render thread when changing fields.
class Exposure:
    var sheet:Image
    func develop(bytes:PackedByteArray)->void:
        var pic:=Image.new()
        if pic.load_webp_from_buffer(bytes)==OK:sheet=pic

var prepared:int=-1
var ticket:Exposure

static func mobile_path(n:int)->String:
    return "res://mobile/field%02d.scn"%n

static func compact(n:int)->bool:
    return OS.has_feature("android") and ResourceLoader.exists(mobile_path(n))

func lightmap(n:int,scene:PackedScene)->Texture2D:
    if not scene.has_meta("webp"):
        return load("res://shoals/earth%02d.webp"%n)
    if ticket==null or prepared!=n:
        ticket=Exposure.new()
        ticket.develop(scene.get_meta("webp"))
    var img:Image=ticket.sheet
    ticket=null
    prepared=-1
    if img==null:return null
    return ImageTexture.create_from_image(img)

func decode(n:int,scene:PackedScene)->int:
    ticket=Exposure.new()
    prepared=n
    return WorkerThreadPool.add_task(ticket.develop.bind(scene.get_meta("webp")),true,"Develop atlas")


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
    inks.clear()
    rotor=null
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
    var mesh:PackedScene=load(mobile_path(n) if compact(n) else "res://shoals/bay%02d.glb"%n)
    if not mesh:return false
    var image:=lightmap(n,mesh)
    if not image:return false
    terrain=mesh.instantiate()
    if not terrain:return false
    add_child(terrain)
    index=n
    return load_circuit(image,liquid,hues)

func load_circuit(image:Texture2D,liquid:ImageTexture,hues:PackedVector3Array)->bool:
    base=material(Track,{"albedo_map":image,"field_tex":liquid,"bed":true,"tones":hues})
    deck=material(Track,{"albedo_map":image,"field_tex":liquid})
    for surface in [base,deck]:
        if index==32:surface.set_shader_parameter("lacquer",.102)
        if index==35:surface.set_shader_parameter("ash_fill",.0108)
        elif index in [3,5]:surface.set_shader_parameter("ash_fill",.0061)
    var key:int=row.key
    var bounce:=Vector3(.89,1.,1.06)
    if key in [1,13,16,24,39,49,51,52,3,26,44,53]:bounce=Vector3(1.17,.92,.83)
    elif key in [4,7,10,17,20,21,30,36,38,56]:bounce=Vector3(1.,1.05,.94)
    elif key in [5,12,15,29,33,48,57,58]:bounce=Vector3(.97,.87,1.12)
    elif key in [2,23,35,43,50,54]:bounce=Vector3(.82,.981,1.09)
    var coil:=material(Contact,{"cuts":liquid,"voltage":key==61,"bounce":bounce})
    # A copper spool over green serpentine. With the default cold sky it
    # reads as brushed aluminium against the shaded stone in this gorge.
    if key==47:coil.set_shader_parameter("patina",Vector3(.886,.706,.513))
    # Aged brass on the lunar orrery under a much bluer sky.
    if key==57:coil.set_shader_parameter("patina",Vector3(.719,.812,.693))
    motor=material(Contact,{"cuts":liquid,"cell":true,"voltage":true}) if key==61 else Vault.paint()
    if key!=61:motor.set_shader_parameter("medallion",true)
    inks=[base,deck,coil]
    for node:MeshInstance3D in terrain.find_children("*","MeshInstance3D",true,false):
        var label:=String(node.name)
        parts[label]=node
        rest[label]=node.transform
        node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        match label:
            "Strata","Bed","Dial","Traces","Grooves":node.material_override=base
            "AxleX","AxleY","AxleZ":
                node.material_override=coil
                rotor=node
                axis={"AxleX":Vector3.RIGHT,"AxleY":Vector3.FORWARD,"AxleZ":Vector3.UP}[label]
            "Charm0","Charm1":node.material_override=motor
            _:node.material_override=deck
    for keyname in ["Crown","Strata","Bed","Monument","Charm0","Charm1"]:
        if not parts.has(keyname):
            push_error("Missing %d / %s"%[index,keyname])
            discharge()
            return false
    gear=[parts.Charm0,parts.Charm1]
    resets()
    return true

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
    for m in [base,deck]:
        m.set_shader_parameter("cold_spot",Vector3.ZERO)
    for m in inks:
        m.set_shader_parameter("dug",false)
        m.set_shader_parameter("clock",0.)

func turn(t:float,calm:bool,dug:bool)->void:
    if wet!=dug:
        wet=dug
        for m in inks:m.set_shader_parameter("dug",wet)
    base.set_shader_parameter("clock",t*(.24 if calm else 1.))
    if index!=50:
        motor.set_shader_parameter("gain",.884)
        motor.set_shader_parameter("flashing",.37*float(not calm))
        motor.set_shader_parameter("horizon",sin(t*2.24)*20.)
    if rotor:
        var rest_t:Transform3D=rest[String(rotor.name)]
        rotor.basis=rest_t.basis.rotated(axis,t*(.092 if calm else .46))
