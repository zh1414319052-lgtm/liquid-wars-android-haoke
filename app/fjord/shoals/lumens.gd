# SPDX-License-Identifier: GPL-3.0-or-later
## One MultiMesh per optical material. No per-particle nodes, timers or tweens.
## Animation is evaluated directly from the native clock, including slow motion.
extends RefCounted
const Relief=preload("res://shoals/relief.gd")
var batch:MultiMesh
var material:ShaderMaterial
var limit:int
var used:=0
var high_water:=0
var layer:MultiMeshInstance3D
const Bounds=AABB(Vector3(-264,-160,-264),Vector3(3000,900,2500))

func _init(owner:Node3D,shape:Mesh,shade:Shader,maximum:int,priority:int=0)->void:
    limit=maximum
    material=ShaderMaterial.new()
    material.shader=shade
    material.render_priority=priority
    batch=MultiMesh.new()
    batch.transform_format=MultiMesh.TRANSFORM_3D
    batch.mesh=shape
    batch.use_colors=true
    batch.use_custom_data=true
    batch.instance_count=maximum
    batch.visible_instance_count=0
    batch.custom_aabb=Bounds
    layer=MultiMeshInstance3D.new()
    layer.multimesh=batch
    layer.material_override=material
    layer.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    owner.add_child(layer)

func push(center:Vector3,matrix:Basis,colour:Color,props:Color)->void:
    if used>=limit or colour.a<.003:return
    # Every light, seal and shard stands on the terrain under it.
    center.y+=Relief.at(center.x,center.z)
    batch.set_instance_transform(used,Transform3D(matrix,center))
    batch.set_instance_color(used,colour)
    batch.set_instance_custom_data(used,props)
    used+=1

func commit()->void:
    batch.visible_instance_count=used
    high_water=maxi(used,high_water)
    used=0

static func square()->QuadMesh:
    var tile:=QuadMesh.new()
    tile.size=Vector2.ONE*2.
    return tile

static func thread()->ArrayMesh:
    const cuts=60
    var mesh:=ArrayMesh.new()
    var points:=PackedVector3Array()
    var indices:=PackedInt32Array()
    for i in cuts+1:
        var u:=float(i)/cuts
        points.append(Vector3(u,-1,0))
        points.append(Vector3(u,1,0))
        if i:
            var k:=2*i
            indices.append_array(PackedInt32Array([k-2,k-1,k,k-1,k,k+1]))
    var data:=[]
    data.resize(ArrayMesh.ARRAY_MAX)
    data[ArrayMesh.ARRAY_VERTEX]=points
    data[ArrayMesh.ARRAY_INDEX]=indices
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
    return mesh

static func jewel()->ArrayMesh:
    var mesh:=ArrayMesh.new()
    var points:=PackedVector3Array()
    var normals:=PackedVector3Array()
    var marks:=PackedVector2Array()
    var heights:=[-.14,.051,.62,.743,.96,1.]
    var widths:=[.54,.93,1.,.846,.221,.008]
    for i in 6:
        var a:=TAU*i/6.
        var b:=a+TAU/6.
        for j in 5:
            var q:Array[Vector3]=[]
            for k in 4:
                var s:=j+int(k>=2)
                var angle:=a if k%2==0 else b
                angle+=.088*sin(s*1.2)
                q.append(Vector3(cos(angle)*widths[s],heights[s],sin(angle)*widths[s]))
            for face in [[0,2,1],[1,2,3]]:
                var d:Vector3=q[face[0]]
                var n:Vector3=(q[face[1]]-d).cross(q[face[2]]-d).normalized()
                for k in face:
                    points.append(q[k])
                    normals.append(n)
                    marks.append(Vector2(float(k%2),q[k].y))
    var data:=[]
    data.resize(ArrayMesh.ARRAY_MAX)
    data[ArrayMesh.ARRAY_VERTEX]=points
    data[ArrayMesh.ARRAY_NORMAL]=normals
    data[ArrayMesh.ARRAY_TEX_UV]=marks
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
    return mesh
