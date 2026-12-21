# SPDX-License-Identifier: GPL-3.0-or-later
## A whole-case view of the actual models. It sleeps until the next drag.
extends SubViewport
const Vault=preload("res://shoals/vault.gd")
const CLOTH=preload("res://shoals/velvet.webp")
const SIZE=Vector2(320,144)
var catalog:Vault
var figures:Array[MeshInstance3D]=[]
var pitch:=0.
var yaw:=0.

static func spot(i:int)->Vector3:
    return Vector3((i%6-(2. if i>=18 else 2.5))*47.,(1.5-int(i/6))*34.,0.)

func display(book:Vault,pixels:int)->void:
    catalog=book
    var width:=clampi(pixels,1280,2560)
    size=Vector2i(width,roundi(width*.45))
    transparent_bg=true
    own_world_3d=true
    render_target_update_mode=SubViewport.UPDATE_DISABLED
    msaa_3d=Viewport.MSAA_4X
    var camera:=Camera3D.new()
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.position=Vector3(0,0,212.)
    camera.size=144.
    camera.near=1.
    camera.far=352.
    add_child(camera)
    camera.current=true
    for i in 23:
        var mesh:=MeshInstance3D.new()
        mesh.material_override=book.finish
        mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        mesh.lod_bias=48.
        add_child(mesh)
        figures.append(mesh)
    pose(Vector2.ZERO)

func pose(motion:Vector2)->void:
    yaw=wrapf(yaw+motion.x,-PI,PI)
    pitch=wrapf(pitch+motion.y,-PI,PI)
    for i in 23:
        catalog.mount(figures[i],i,33.8,Basis.IDENTITY,Vector3(pitch,yaw,0.),spot(i))
    render_target_update_mode=SubViewport.UPDATE_ONCE
