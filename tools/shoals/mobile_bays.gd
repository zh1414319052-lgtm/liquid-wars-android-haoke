# SPDX-License-Identifier: GPL-3.0-or-later
## One field file per chart: the ground picture, the height of its pixels, the
## walking height, and the two trap tokens that move during play.
extends SceneTree
const VERSION=3
const Roster=preload("res://shoals/roster.gd")
var failed:=false
var after:=0

func _initialize()->void:
    start.call_deferred()

func reject(reason:String)->void:
    failed=true
    push_error(reason)

func bytes(file:String)->PackedByteArray:
    if not FileAccess.file_exists(file):reject("Missing "+file)
    return FileAccess.get_file_as_bytes(file)

func open(raw:PackedByteArray)->Vector2i:
    var pic:=Image.new()
    return pic.get_size() if pic.load_webp_from_buffer(raw)==OK else Vector2i.ZERO

func pack_bay(n:int)->void:
    var row:Dictionary=Roster.ARENAS[n]
    var parts:=["res://shoals/earth%02d.webp"%n,"res://shoals/height%02d.webp"%n,"res://shoals/tier%02d.webp"%n,"res://shoals/tokens/%02d.scn"%n]
    var file:="res://mobile/field%02d.scn"%n
    var key:="%s.%s"%[VERSION,Engine.get_version_info().string]
    for part in parts:
        if not FileAccess.file_exists(part):
            reject("Missing "+part)
            return
        key+="."+FileAccess.get_sha256(part)
    key+=str(row.points)
    var marker:="res://.godot/mobile%02d.dat"%n
    if FileAccess.file_exists(file) and FileAccess.file_exists(marker) and FileAccess.get_file_as_string(marker)==key:
        print("Cached ",n)
        return
    var from:=(ResourceLoader.load(parts[3],"PackedScene",ResourceLoader.CACHE_MODE_IGNORE) as PackedScene).instantiate()
    var to:=Node3D.new()
    to.name="Field%02d"%n
    for j in 2:
        var source:=from.get_node("Charm%d"%j) as MeshInstance3D
        var piece:=MeshInstance3D.new()
        piece.name=source.name
        piece.mesh=source.mesh
        piece.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        to.add_child(piece)
        piece.owner=to
        piece.transform=source.transform
        piece.position=Vector3(row.points[5+j][0],source.position.y,row.points[5+j][1])
    var exported:=PackedScene.new()
    if exported.pack(to)!=OK:reject("Node packing "+str(n))
    from.free()
    to.free()
    exported.set_meta("webp",bytes(parts[0]))
    exported.set_meta("height",bytes(parts[1]))
    exported.set_meta("tier",bytes(parts[2]))
    if ResourceSaver.save(exported,file,ResourceSaver.FLAG_BUNDLE_RESOURCES)!=OK:
        reject("Scene write "+file)
        return
    var result:=ResourceLoader.load(file,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
    if not result:
        reject("Saved field "+str(n))
        return
    var shot:=open(result.get_meta("webp"))
    var high:=open(result.get_meta("height"))
    var tier:=open(result.get_meta("tier"))
    var frame:=Vector2(row.size[0]+128.,row.size[1]*.88294759+128.)
    if shot.x<1400 or absf(float(shot.x)/shot.y-frame.x/frame.y)>.01:reject("Picture %d %s"%[n,shot])
    if absf(float(high.x)/high.y-frame.x/frame.y)>.01:reject("Heights %d %s"%[n,high])
    if tier!=Vector2i(row.size[0]/2,row.size[1]/2):reject("Tiers %d %s"%[n,tier])
    if ResourceLoader.get_dependencies(file).size():reject("External dependency "+str(ResourceLoader.get_dependencies(file)))
    if not failed:
        var handle:=FileAccess.open(marker,FileAccess.WRITE)
        handle.store_string(key)
        handle.close()
    var size:=FileAccess.open(file,FileAccess.READ).get_length()
    print("Packed ",n," · ",shot," ",size," bytes, SHA256 ",FileAccess.get_sha256(file))
    after+=size

func start()->void:
    DirAccess.make_dir_recursive_absolute("res://mobile")
    var args:=OS.get_cmdline_user_args()
    for n in range(1,51):
        if not args.is_empty() and not "%02d"%n in args:continue
        if Roster.ARENAS[n].is_empty():continue
        pack_bay(n)
        if failed:break
    print("Mobile atlas · ",after," bytes. ","FAIL" if failed else "OK")
    quit(3 if failed else 0)
