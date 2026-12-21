# SPDX-License-Identifier: GPL-3.0-or-later
extends RefCounted
const SHADING=preload("res://shoals/lustre.gdshader")
const STUDIO=preload("res://shoals/lustre.png")
const POSES=preload("res://shoals/poses.gd")
const BOOK=[20,21,22,7,0,1,2,3,4,5,6,8,9,10,11,12,13,14,15,16,17,18,19]
const TONES=["70f47c","ffb55e","7cdcfc","c785ff","f1cf76","55eaff","fdde66","ff612d","ff8e86","ff6986","ff8964","ffb540","5bd2fa","bd8bff","a696ff","ffc44f","ffa662","fff1bc","b885ff","5bfaed","65ccff","51ffd8","c488ff"]
var models:Array[Mesh]=[]
var art:Array[Texture2D]=[]
var finish:ShaderMaterial
var sizes:Array[float]=[]

static func paint()->ShaderMaterial:
    var shiny:=ShaderMaterial.new()
    shiny.shader=SHADING
    shiny.set_shader_parameter("studio",STUDIO)
    return shiny

func unpack()->bool:
    if not models.is_empty():return models[22]!=null
    var pack:PackedScene=load("res://shoals/cargo.glb")
    if not pack:return false
    var objects:=pack.instantiate()
    models.resize(23)
    finish=paint()
    for node:MeshInstance3D in objects.find_children("Drop*","MeshInstance3D",true,false):
        var k:=int(String(node.name).substr(4,2))
        if k in range(23):models[k]=node.mesh
    objects.free()
    for k in 23:
        if not models[k] or models[k].get_surface_count()!=1:
            push_error("Missing charm %02d"%k)
            return false
        var image:Texture2D=load("res://shoals/icons/%02d.png"%k)
        if not image:return false
        art.append(image)
        sizes.append(float(POSES.BOOK[k][6]))
    return true

static func view(k:int)->Basis:
    var p:Array=POSES.BOOK[k]
    var angle:=deg_to_rad(p[0])
    var yaw:=deg_to_rad(p[1])
    var roll:=deg_to_rad(p[2])
    var axis:=Vector3(sin(yaw)*cos(angle),sin(angle),cos(yaw)*cos(angle))
    return Basis.looking_at(-axis,Vector3.UP)*Basis(Vector3.BACK,roll)

static func center(k:int)->Vector3:
    var p:Array=POSES.BOOK[k]
    return Vector3(p[3],p[4],p[5])

# Model's transform in camera space, also used when it replaces a chewed item.
func mount(node:MeshInstance3D,k:int,width:float,camera_frame:Basis,sway:Vector3,where:Vector3)->void:
    var frame:=camera_frame*Basis.from_euler(sway)*view(k).inverse()
    frame=frame.scaled(Vector3.ONE*width/sizes[k])
    if node.mesh!=models[k]:node.mesh=models[k]
    node.transform=Transform3D(frame,where-frame*center(k))
