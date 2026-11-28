class_name ExpeditionProps extends Node3D
## Original Blender models. State is supplied by C++; removed obstacles leave no collision/render ghost.
## Subtle lively bobbing/tilt & devour glow driven strictly by simulation time.
const ASSETS = [
    preload("res://assets/expedition/freeze.glb"), preload("res://assets/expedition/cleanse.glb"),
    preload("res://assets/expedition/teleport.glb"), preload("res://assets/expedition/anchor.glb"),
    preload("res://assets/expedition/devour.glb"), preload("res://assets/expedition/fortify.glb"),
    preload("res://assets/expedition/death.glb"), preload("res://assets/expedition/life.glb"),
    preload("res://assets/expedition/coin.glb"), preload("res://assets/expedition/shoes.glb"),
    preload("res://assets/expedition/armor.glb"), preload("res://assets/expedition/site_production.glb"),
    preload("res://assets/expedition/site_attack.glb"), preload("res://assets/expedition/obstacle_rock.glb"),
    preload("res://assets/expedition/obstacle_log.glb")
]
var pool: Dictionary = {}
var seen: Dictionary = {}
var automatic_icons: Array[Texture2D] = []
var last_epoch := -1
var devour_overlay: StandardMaterial3D
var ward_overlay: StandardMaterial3D

func _ready() -> void:
    for k in 20:
        automatic_icons.append(load("res://assets/classic-items/item_%02d.svg" % k))
    devour_overlay = StandardMaterial3D.new()
    devour_overlay.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    devour_overlay.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    devour_overlay.albedo_color = Color(1.0, 0.94, 0.72, 0.28)
    ward_overlay = StandardMaterial3D.new()
    ward_overlay.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    ward_overlay.albedo_color = Color(0.48, 0.82, 0.96, 0.28)
    ward_overlay.emission_enabled = true
    ward_overlay.emission = Color(0.35, 0.78, 1.0)
    ward_overlay.emission_energy_multiplier = 0.75

func update_frame(frame: PackedFloat32Array, offset: int, count: int, seconds: float) -> void:
    if int(frame[2]) != last_epoch:
        for node in pool.values():
            node.queue_free()
        pool.clear()
        last_epoch = int(frame[2])
    seen.clear()
    for i in count:
        var at := offset + i * 10
        var kind := int(frame[at])
        var id := int(frame[at + 1])
        if kind < 0 or (kind >= ASSETS.size() and (kind < 20 or kind >= 40)):
            continue
        seen[id] = true
        if not pool.has(id):
            var fresh: Node3D
            if kind >= 20:
                var sprite := Sprite3D.new()
                sprite.texture = automatic_icons[kind - 20]
                sprite.pixel_size = 0.036
                sprite.rotation_degrees.x = -90
                sprite.no_depth_test = false
                fresh = Node3D.new()
                fresh.add_child(sprite)
            else:
                fresh = ASSETS[kind].instantiate()
            fresh.set_meta("kind", kind)
            add_child(fresh)
            pool[id] = fresh
        var node: Node3D = pool[id]
        node.position = Vector3(frame[at + 2], frame[at + 3], frame[at + 4])
        node.scale = Vector3.ONE * frame[at + 5]
        if kind < 9 or kind >= 20:
            # Authoritative HP controls erosion. Idling never changes size or terrain.
            var remaining := clampf(frame[at + 8], 0.0, 1.0)
            var eating := frame[at + 7] > 0.5
            var pulse := 1.0 + (0.08 * sin(seconds * 8.5 + float(id)) if eating else 0.0)
            node.scale *= (0.35 + 0.65 * sqrt(remaining)) * pulse
            node.position.y += 0.75 + 0.18 * sin(seconds * 2.1 + float(id))
            node.rotation.y = seconds * (0.95 if eating else 0.42) + float(id)
            if kind < 9:
                node.rotation.x = sin(seconds * 1.4 + float(id)) * 0.09
                _set_overlay(node, "eating", devour_overlay if eating else null)
        else:
            node.rotation.y = float(id) * 0.77
        if kind == 13 or kind == 14:
            _set_overlay(node, "ward", ward_overlay if frame[at + 7] > 0.5 else null)
    for id in pool.keys():
        if not seen.has(id):
            pool[id].queue_free()
            pool.erase(id)

func _set_overlay(node: Node, meta_key: String, material: Material) -> void:
    var enabled := material != null
    if node.get_meta(meta_key, false) == enabled:
        return
    node.set_meta(meta_key, enabled)
    _apply_overlay(node, material)

func _apply_overlay(node: Node, material: Material) -> void:
    if node is MeshInstance3D:
        node.material_overlay = material
    for child in node.get_children():
        _apply_overlay(child, material)
