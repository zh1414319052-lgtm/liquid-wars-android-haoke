# SPDX-License-Identifier: GPL-3.0-or-later
extends SubViewport
const Vault=preload("res://shoals/vault.gd")
var catalog:Vault
var item:MeshInstance3D
var camera:Camera3D
var selected:=-1
var pitch:=0.
var yaw:=0.
var spin:=Vector2.ZERO
var rock:=0.
var glass:ShaderMaterial
var zoom:=1.

func arrange(source:Vault,pixels:=560)->void:
    catalog=source
    size=Vector2i.ONE*pixels
    transparent_bg=true
    own_world_3d=true
    render_target_update_mode=SubViewport.UPDATE_DISABLED
    msaa_3d=Viewport.MSAA_4X
    screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
    camera=Camera3D.new()
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.position=Vector3(0,0,100)
    camera.size=35.
    camera.near=1.
    camera.far=205.
    add_child(camera)
    camera.current=true
    item=MeshInstance3D.new()
    glass=Vault.paint()
    item.material_override=glass
    item.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    item.lod_bias=64.
    add_child(item)

func close()->void:
    selected=-1
    render_target_update_mode=SubViewport.UPDATE_DISABLED

func exhibit(i:int)->void:
    selected=i
    pitch=0.
    yaw=0.
    rock=0.
    zoom=1.
    spin=Vector2.ZERO
    glass.set_shader_parameter("flashing",0.)
    pose()

func pose()->void:
    if selected<0:return
    catalog.mount(item,selected,35.*zoom,Basis.IDENTITY,Vector3(pitch,yaw,rock),Vector3.ZERO)
    render_target_update_mode=SubViewport.UPDATE_ONCE

func roll(delta:Vector2)->void:
    yaw=wrapf(yaw+delta.x,-PI,PI)
    pitch=wrapf(pitch+delta.y,-PI,PI)
    pose()
