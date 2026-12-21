# SPDX-License-Identifier: GPL-3.0-or-later
## Material and shadow are baked on static surfaces, so only the original
## positions and triangles are read by conduit.gdshader. Weld exact duplicates.
## Preserve colour, normals and bench UVs on every moving part and portable tool.
extends SceneTree
const VERSION=2
var failed:=false
var before:=0
var after:=0
var triangles:=0

func _initialize()->void:
    start.call_deferred()

func reject(reason:String)->void:
    failed=true
    push_error(reason)

func compress_static(src:Mesh)->ArrayMesh:
    var dest:=ArrayMesh.new()
    var vertices:=PackedVector3Array()
    var indices:=PackedInt32Array()
    var known:Dictionary[Vector3,int]={}
    for surface in src.get_surface_count():
        var attrs:=src.surface_get_arrays(surface)
        var locations:PackedVector3Array=attrs[Mesh.ARRAY_VERTEX]
        var remap:=PackedInt32Array()
        remap.resize(locations.size())
        for i in locations.size():
            var p:=locations[i]
            var n:int=known.get(p,-1)
            if n==-1:
                n=vertices.size()
                known[p]=n
                vertices.append(p)
            remap[i]=n
        if attrs[Mesh.ARRAY_INDEX]==null:
            indices.append_array(remap)
        else:
            for k in attrs[Mesh.ARRAY_INDEX]:indices.append(remap[k])
    if indices.size()%3 or vertices.is_empty():
        reject("Invalid faces")
        return dest
    var geo:=[]
    geo.resize(Mesh.ARRAY_MAX)
    geo[Mesh.ARRAY_VERTEX]=vertices
    geo[Mesh.ARRAY_INDEX]=indices
    dest.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,geo)
    if dest.surface_get_array_index_len(0)!=indices.size():reject("Dropped triangle")
    if not dest.get_aabb().is_equal_approx(src.get_aabb()):
        var diff:=dest.get_aabb().position.distance_to(src.get_aabb().position)+dest.get_aabb().size.distance_to(src.get_aabb().size)
        if diff>.18:reject("Bounds diverged by "+str(diff))
    triangles+=indices.size()/3
    return dest

func pack_bay(n:int)->void:
    var path:="res://shoals/bay%02d.glb"%n
    var light:="res://shoals/earth%02d.webp"%n
    var file:="res://mobile/field%02d.scn"%n
    if not FileAccess.file_exists(light) or not FileAccess.file_exists(path):
        reject("Missing source pair %d"%n)
        return
    var key:="%s.%s.%s.%s.%s"%[VERSION,FileAccess.get_sha256(path),FileAccess.get_sha256(light),FileAccess.get_sha256(path+".import"),Engine.get_version_info().string]
    var marker:="res://.godot/mobile%02d.dat"%n
    if FileAccess.file_exists(file) and FileAccess.file_exists(marker) and FileAccess.get_file_as_string(marker)==key:
        print("Cached ",n)
        return
    var scene=load(path) as PackedScene
    if not scene:
        reject("Unable to open "+path)
        return
    var from:=scene.instantiate()
    var to:=Node3D.new()
    to.name="Field%02d"%n
    var charms:Mesh
    var total:=0
    for source:MeshInstance3D in from.find_children("*","MeshInstance3D",true,false):
        var piece:=MeshInstance3D.new()
        piece.name=source.name
        var label:=String(piece.name)
        var active:=label.begins_with("Charm") or label.begins_with("Axle")
        if active:
            if label.begins_with("Charm") and charms:
                piece.mesh=charms
            else:
                var body:=source.mesh.duplicate(true) as ArrayMesh
                body.shadow_mesh=null
                for i in body.get_surface_count():body.surface_set_material(i,null)
                body.resource_path=""
                piece.mesh=body
                if label.begins_with("Charm"):charms=body
        else:
            piece.mesh=compress_static(source.mesh)
        to.add_child(piece)
        piece.owner=to
        piece.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        var xf:Transform3D=source.transform
        var anc:=source.get_parent() as Node3D
        while anc:
            xf=anc.transform*xf
            anc=anc.get_parent() as Node3D
        piece.transform=xf
        total+=1
    var exported:=PackedScene.new()
    if total<6 or exported.pack(to)!=OK:reject("Node packing "+str(n))
    from.free()
    to.free()
    exported.set_meta("webp",FileAccess.get_file_as_bytes(light))
    if ResourceSaver.save(exported,file,ResourceSaver.FLAG_COMPRESS|ResourceSaver.FLAG_BUNDLE_RESOURCES)!=OK:
        reject("Scene write "+file)
        return
    var result:=ResourceLoader.load(file,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
    var art:=Image.new()
    if not result or art.load_webp_from_buffer(result.get_meta("webp"))!=OK or art.get_size()!=Vector2i(3600,2016):
        reject("Saved lightmap "+str(n))
        return
    var scene_copy:=result.instantiate()
    if scene_copy.get_child_count()!=total:reject("Missing node in "+file)
    scene_copy.free()
    if ResourceLoader.get_dependencies(file).size():reject("External dependency "+str(ResourceLoader.get_dependencies(file)))
    if not failed:
        var handle:=FileAccess.open(marker,FileAccess.WRITE)
        handle.store_string(key)
        handle.close()
    var size:=FileAccess.open(file,FileAccess.READ).get_length()
    print("Packed ",n," · ",total," meshes, ",size," bytes, SHA256 ",FileAccess.get_sha256(file))
    after+=size

func start()->void:
    DirAccess.make_dir_recursive_absolute("res://mobile")
    var args:=OS.get_cmdline_user_args()
    for n in range(1,51):
        if not args.is_empty() and not "%02d"%n in args:continue
        if args.is_empty() and not FileAccess.file_exists("res://shoals/earth%02d.webp"%n):continue
        pack_bay(n)
        if failed:break
    print("Mobile atlas · ",triangles," static triangles / ",after," bytes. ", "FAIL" if failed else "OK")
    quit(3 if failed else 0)
