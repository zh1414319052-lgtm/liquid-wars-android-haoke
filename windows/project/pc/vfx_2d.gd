# SPDX-License-Identifier: GPL-3.0-or-later
# PC High-Spec 2D VFX, Biome Ambience, 23 Vector Item Badges, King Crown & Tactical Split Anchors.
class_name BattleVfx2D
extends Node2D

const PICKUP_HP_MARKER := 0x4c574850
const PICKUP_TAIL_MARKER := 0x4c573136

# Tile indices in res://assets/visual3d/vfx_atlas.png (4x4 grid)
const T_GLOW := 0
const T_RING := 1
const T_SNOW := 2
const T_SPARK := 3
const T_COMET := 4
const T_RUNE := 5
const T_VORTEX := 6
const T_RIPPLE := 7
const T_FROST := 8
const T_HEX := 9
const T_BAR := 10
const T_SHARD := 11
const T_HORIZON := 12
const T_ARC := 13
const T_DISC := 14
const T_PETAL := 15

var map_w: int = 800
var map_h: int = 480
var map_id: int = 1
var biome_kind: String = "sand" # snow | lava | forest | ocean | sand
var biome_tint: Color = Color(0.75, 0.72, 0.62)
var ambient_enabled: bool = true

var tex_vfx_atlas: Texture2D = null
var tex_items: Array[Texture2D] = [] # 0..19 SVG + 20..23 active PNG
var tex_black_hole_atlas: Texture2D = null

# Dynamic particles & shockwave rings
var _sparks: Array[Dictionary] = []
var _rings: Array[Dictionary] = []
var _wakes: Array[Dictionary] = []
var _orders: Array[Dictionary] = []
var _float_tags: Array[Dictionary] = []
var _ambient: Array[Dictionary] = []
var _seen_event_serial: int = 0
var _last_openings_count: int = 0
var _clash_timer: float = 0.0
var _wake_timer: float = 0.0
var _devour_timer: float = 0.0
var _time_s: float = 0.0
var _rng := RandomNumberGenerator.new()

# Cached snapshots fed each frame from Battle2D
var snap_items: PackedInt32Array = PackedInt32Array()
var snap_ops: PackedInt32Array = PackedInt32Array()
var snap_modes: PackedInt32Array = PackedInt32Array()
var operations_mode: int = 0
var my_team: int = 0
var spectator: bool = false
var lost_match: bool = false
var split_points: Array[Vector2] = []
var zoom_factor: float = 1.0
var black_hole_active: bool = false
var hole_age_ms: int = 0
var gravity_lines: PackedFloat32Array = PackedFloat32Array()
var fog_active: bool = false
var fog_tex: Texture2D = null
var fog_raw: PackedByteArray = PackedByteArray()

# Dedicated shader node for Black Hole gravitational distortion disk
var black_hole_rect: ColorRect = null
var black_hole_mat: ShaderMaterial = null

static func classify_biome(id: int) -> Dictionary:
	# Maps 1..59 grouped accurately by visual terrain theme
	var snow_ids := [2, 5, 9, 19, 23, 33, 35, 43, 46, 50, 54]
	var lava_ids := [3, 6, 13, 15, 24, 26, 27, 44, 53]
	var forest_ids := [4, 7, 10, 12, 16, 17, 20, 21, 22, 29, 38, 41, 47, 56]
	var ocean_ids := [11, 14, 28, 32, 34, 36, 37, 40, 48, 55, 57, 58]
	if snow_ids.has(id):
		return { "kind": "snow", "tint": Color(0.62, 0.86, 1.0), "bg": Color(0.030, 0.068, 0.102) }
	if lava_ids.has(id):
		return { "kind": "lava", "tint": Color(1.0, 0.56, 0.30), "bg": Color(0.088, 0.036, 0.028) }
	if forest_ids.has(id):
		return { "kind": "forest", "tint": Color(0.56, 0.92, 0.66), "bg": Color(0.028, 0.072, 0.056) }
	if ocean_ids.has(id):
		return { "kind": "ocean", "tint": Color(0.45, 0.88, 0.94), "bg": Color(0.025, 0.074, 0.098) }
	return { "kind": "sand", "tint": Color(0.95, 0.78, 0.54), "bg": Color(0.076, 0.052, 0.034) }

func setup(w: int, h: int, m_id: int) -> void:
	map_w = w
	map_h = h
	map_id = m_id
	_rng.seed = m_id * 9973 + 2026
	var b := classify_biome(m_id)
	biome_kind = b.kind
	biome_tint = b.tint

	tex_vfx_atlas = load("res://assets/visual3d/vfx_atlas.png")
	tex_black_hole_atlas = App.load_external_texture("expedition/black-hole-atlas.png")

	tex_items.clear()
	for i in range(20):
		var path := "res://assets/classic-items/item_%02d.svg" % i
		var t = load(path)
		tex_items.append(t if t is Texture2D else null)
	tex_items.append(App.load_external_texture("expedition/freeze.png"))     # 20
	tex_items.append(App.load_external_texture("expedition/cleanse.png"))    # 21
	tex_items.append(App.load_external_texture("expedition/black-hole.png")) # 22
	tex_items.append(App.load_external_texture("expedition/death.png"))      # 23

	# Build GPU Black Hole accretion/distortion disk node centered on map
	if black_hole_rect == null:
		black_hole_rect = ColorRect.new()
		black_hole_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		black_hole_rect.visible = false
		black_hole_mat = ShaderMaterial.new()
		black_hole_mat.shader = preload("res://pc/shaders/black_hole_2d.gdshader")
		black_hole_rect.material = black_hole_mat
		add_child(black_hole_rect)
	var bh_sz := 142.0 if map_w > 1200 else 108.0
	black_hole_rect.size = Vector2(bh_sz, bh_sz)
	black_hole_rect.position = Vector2(map_w * 0.5 - bh_sz * 0.5, map_h * 0.5 - bh_sz * 0.5)

	_init_ambient_particles()

func _init_ambient_particles() -> void:
	_ambient.clear()
	var count := 72 if map_w > 1200 else 48
	for _i in range(count):
		_ambient.append({
			"x": _rng.randf_range(0.0, float(map_w)),
			"y": _rng.randf_range(0.0, float(map_h)),
			"sz": _rng.randf_range(1.6, 4.2),
			"spd": _rng.randf_range(8.0, 26.0),
			"phase": _rng.randf_range(0.0, TAU),
			"alpha": _rng.randf_range(0.14, 0.36)
		})

func emit_ring(pos: Vector2, max_r: float, col: Color, dur: float = 0.75, tile: int = T_RIPPLE, width: float = 3.0) -> void:
	if _rings.size() >= 48:
		_rings.pop_front()
	_rings.append({
		"p": pos, "r": max_r, "col": col, "age": 0.0, "dur": dur, "tile": tile, "w": width
	})

func emit_burst(pos: Vector2, col: Color, count: int = 12, speed: float = 55.0, life: float = 0.55, sz: float = 3.2, kind: String = "dot") -> void:
	for _i in range(count):
		if _sparks.size() >= 480:
			_sparks.pop_front()
		var ang := _rng.randf_range(0.0, TAU)
		var spd := _rng.randf_range(speed * 0.38, speed)
		_sparks.append({
			"p": pos + Vector2(_rng.randf_range(-2.0, 2.0), _rng.randf_range(-2.0, 2.0)),
			"v": Vector2(cos(ang), sin(ang)) * spd,
			"col": col,
			"age": 0.0,
			"dur": _rng.randf_range(life * 0.65, life * 1.15),
			"sz": _rng.randf_range(sz * 0.65, sz * 1.3),
			"kind": kind,
			"tile": T_SPARK if _rng.randf() < 0.55 else T_GLOW
		})

func trigger_king_slain(pos: Vector2, winner: int) -> void:
	var col := GameData.TEAM_COLORS[clampi(winner, 0, 5)]
	emit_ring(pos, 150.0, Color(1.0, 0.90, 0.35, 0.95), 1.25, T_RING, 5.0)
	emit_ring(pos, 95.0, col.lightened(0.25), 0.95, T_RUNE, 4.0)
	emit_burst(pos, Color(1.0, 0.92, 0.44), 32, 120.0, 0.95, 4.8)
	emit_burst(pos, col, 24, 95.0, 0.80, 4.0)

func trigger_flank_burst(sim_pos: Vector2, tier: int) -> void:
	var gp := Vector2(sim_pos.x, float(map_h) - sim_pos.y)
	var col := Color(1.0, 0.88, 0.40) if tier >= 2 else Color(0.68, 0.95, 0.85)
	emit_burst(gp, col, 14 if tier >= 2 else 8, 128.0, 0.42, 1.85, "weld")
	emit_ring(gp, 28.0 if tier >= 2 else 20.0, Color(col.r, col.g, col.b, 0.72), 0.36, T_RING, 2.0)
	if _float_tags.size() >= 3:
		_float_tags.pop_front()
	_float_tags.append({
		"p": gp + Vector2(0.0, -10.0),
		"txt": GameData.t("围杀!" if tier >= 2 else "夹击!", "CRUSH!" if tier >= 2 else "FLANK!"),
		"col": col,
		"age": 0.0,
		"dur": 0.85,
		"big": tier >= 2
	})

func trigger_anchor_pulse(world_pt: Vector2, team: int) -> void:
	var gp := Vector2(world_pt.x, float(map_h) - world_pt.y)
	var col := GameData.TEAM_COLORS[clampi(team, 0, 5)]
	emit_ring(gp, 32.0, col.lightened(0.2), 0.42, T_RING, 2.4)

func trigger_order_feedback(world_pt: Vector2, team: int, kind: String = "move") -> void:
	var gp := Vector2(world_pt.x, float(map_h) - world_pt.y)
	var base_col := GameData.TEAM_COLORS[clampi(team, 0, 5)]
	var col := base_col.lightened(0.24)
	if kind == "split":
		col = Color(0.50, 0.96, 0.90)
	elif kind == "merge":
		col = Color(1.0, 0.92, 0.45)
	elif kind == "hold":
		col = Color(0.55, 0.86, 1.0)
	elif kind == "spread":
		col = Color(0.95, 0.62, 1.0)
	if _orders.size() >= 18:
		_orders.pop_front()
	_orders.append({ "p": gp, "col": col, "kind": kind, "age": 0.0, "dur": 0.48 })
	emit_ring(gp, 26.0 if kind == "move" else 36.0, col, 0.42, T_RING, 2.2)
	if kind == "merge" or kind == "split":
		emit_burst(gp, col, 8, 52.0, 0.36, 2.4)

func trigger_excavation_sparks(openings: PackedInt32Array) -> void:
	var n := openings.size() / 2
	if n > _last_openings_count:
		var added := mini(8, n - _last_openings_count)
		for i in range(n - added, n):
			var p := Vector2(float(openings[i * 2]), float(openings[i * 2 + 1]))
			emit_burst(p, Color(0.84, 0.72, 0.54), 4, 34.0, 0.45, 2.6)
	_last_openings_count = n

func ingest_item_events() -> void:
	if snap_items.size() < 210:
		return
	var ev_count := snap_items[208]
	var base := 209
	for i in range(ev_count):
		var at := base + i * 9
		if at + 8 >= snap_items.size():
			break
		var serial := snap_items[at]
		if serial <= _seen_event_serial:
			continue
		_seen_event_serial = serial
		var kind := snap_items[at + 1]
		var team := snap_items[at + 2]
		var wx := snap_items[at + 3]
		var wy := snap_items[at + 4]
		var stage := snap_items[at + 8]
		var gp := Vector2(float(wx), float(map_h - wy))
		if wx <= 0 and wy <= 0:
			gp = Vector2(map_w * 0.5, map_h * 0.5)
		var c := GameData.ITEM_COLORS[clampi(kind, 0, GameData.ITEM_COLORS.size() - 1)]
		var tc := GameData.TEAM_COLORS[clampi(team, 0, 5)]
		if kind == 2 or kind == 20: # FREEZE
			emit_ring(gp, float(map_w) * 0.55, Color(0.45, 0.88, 1.0, 0.85), 1.15, T_FROST, 4.5)
			emit_burst(gp, Color(0.68, 0.94, 1.0), 22, 95.0, 0.85, 4.2)
		elif kind == 11 or kind == 21: # THAW / CLEANSE
			emit_ring(gp, 160.0, Color(1.0, 0.82, 0.42, 0.90), 0.90, T_RING, 4.0)
			emit_burst(gp, Color(0.55, 0.98, 0.78), 18, 85.0, 0.70, 3.8)
		elif kind == 7 or kind == 23: # HALF EVAPORATE
			if stage == 5: # Blocked by Death Ward
				emit_ring(gp, 85.0, Color(0.48, 0.96, 0.82, 0.95), 0.85, T_HEX, 4.0)
			else:
				emit_ring(gp, float(map_w) * 0.48, Color(1.0, 0.34, 0.44, 0.88), 1.05, T_RIPPLE, 5.0)
				emit_burst(gp, Color(1.0, 0.48, 0.52), 26, 110.0, 0.85, 4.2)
		elif kind == 3: # TELEPORT
			emit_ring(gp, 74.0, Color(0.72, 0.56, 1.0, 0.95), 0.85, T_RUNE, 3.6)
			emit_burst(gp, Color(0.78, 0.68, 1.0), 20, 80.0, 0.72, 3.6)
		elif kind == 4: # TIME REWIND
			emit_ring(Vector2(map_w * 0.5, map_h * 0.5), float(map_w) * 0.65, Color(1.0, 0.90, 0.46, 0.95), 1.4, T_RUNE, 5.5)
			emit_ring(Vector2(map_w * 0.5, map_h * 0.5), float(map_w) * 0.40, Color(0.60, 0.95, 1.0, 0.85), 1.1, T_RING, 4.0)
		elif kind == 22: # BLACK HOLE
			emit_ring(Vector2(map_w * 0.5, map_h * 0.5), 180.0, Color(0.76, 0.44, 1.0, 0.95), 1.2, T_VORTEX, 5.0)
		elif kind == 19: # REVEAL SPARK
			emit_ring(gp, float(map_w) * 0.6, Color(1.0, 0.95, 0.62, 0.82), 1.2, T_RING, 3.5)
		else:
			emit_ring(gp, 68.0, c, 0.72, T_RING, 3.2)
			emit_burst(gp, tc.lerp(c, 0.5), 16, 75.0, 0.62, 3.4)

func step_vfx(delta: float, core: Object) -> void:
	_time_s += delta

	# Update shockwaves
	for i in range(_rings.size() - 1, -1, -1):
		_rings[i].age += delta
		if _rings[i].age >= _rings[i].dur:
			_rings.remove_at(i)

	# Update living water-surface wake arcs trailing fast-moving mercury armies
	for i in range(_wakes.size() - 1, -1, -1):
		_wakes[i].age += delta
		if _wakes[i].age >= _wakes[i].dur:
			_wakes.remove_at(i)

	# Update RTS ground click confirmation markers
	for i in range(_orders.size() - 1, -1, -1):
		_orders[i].age += delta
		if _orders[i].age >= _orders[i].dur:
			_orders.remove_at(i)

	for i in range(_float_tags.size() - 1, -1, -1):
		_float_tags[i].age += delta
		if _float_tags[i].age >= _float_tags[i].dur:
			_float_tags.remove_at(i)

	# Update dynamic sparks / droplets
	for i in range(_sparks.size() - 1, -1, -1):
		var s: Dictionary = _sparks[i]
		s.age += delta
		if s.age >= s.dur:
			_sparks.remove_at(i)
		else:
			s.p += s.v * delta
			s.v *= pow(0.18, delta)

	# Update biome ambient particles
	if ambient_enabled:
		for a in _ambient:
			if biome_kind == "snow":
				a.x += (sin(_time_s * 1.1 + a.phase) * 8.0 + 10.0) * delta
				a.y += a.spd * delta
			elif biome_kind == "lava":
				a.x += sin(_time_s * 1.8 + a.phase) * 14.0 * delta
				a.y -= a.spd * 0.9 * delta
			elif biome_kind == "forest":
				a.x += sin(_time_s * 0.9 + a.phase) * 12.0 * delta
				a.y += cos(_time_s * 0.7 + a.phase) * 10.0 * delta
			elif biome_kind == "ocean":
				a.x += a.spd * 0.55 * delta
				a.y += sin(_time_s * 0.8 + a.phase) * 6.0 * delta
			else: # sand
				a.x += a.spd * 1.45 * delta
				a.y += (sin(_time_s * 1.3 + a.phase) * 4.0 + 3.0) * delta
			if a.x > map_w + 10: a.x = -8.0
			elif a.x < -10: a.x = float(map_w) + 8.0
			if a.y > map_h + 10: a.y = -8.0
			elif a.y < -10: a.y = float(map_h) + 8.0

	# Front-line liquid-mercury molten welding sparks & glossy splash beads from C++ spatial scanner (~15 Hz)
	_clash_timer += delta
	if _clash_timer >= 0.066 and core != null and core.has_game():
		_clash_timer = 0.0
		var clashes: PackedFloat32Array = core.get_2d_clash_points(my_team, spectator or lost_match)
		for i in range(0, clashes.size() - 3, 4):
			var p := Vector2(clashes[i], clashes[i + 1])
			var t1 := clampi(int(clashes[i + 2]), 0, 5)
			var t2 := clampi(int(clashes[i + 3]), 0, 5)
			var c1 := GameData.TEAM_COLORS[t1]
			var c2 := GameData.TEAM_COLORS[t2]
			# Incandescent white-gold radial welding needle sparks flying cleanly outward
			emit_burst(p, Color(1.0, 0.94, 0.68), 3, 96.0, 0.30, 1.35, "weld")
			# Delicate tiny gleaming liquid-metal splash micro-droplets (subtle, never cartoonish!)
			if _rng.randf() < 0.45:
				emit_burst(p, c1.lightened(0.22), 1, 72.0, 0.34, 1.25, "bead")
			if _rng.randf() < 0.45:
				emit_burst(p, c2.lightened(0.22), 1, 72.0, 0.34, 1.25, "bead")
			if _rng.randf() < 0.16:
				emit_ring(p, 13.0, Color(0.95, 0.99, 1.0, 0.54), 0.28, T_RIPPLE, 1.2)

	# Fast-moving vanguard water-surface wake ripples & trailing chrome micro-beads (~13 Hz)
	_wake_timer += delta
	if _wake_timer >= 0.075 and delta > 0.0 and core != null and core.has_game() and core.has_method("get_2d_flow_wakes"):
		_wake_timer = 0.0
		var wakes: PackedFloat32Array = core.get_2d_flow_wakes()
		for i in range(0, wakes.size() - 4, 5):
			var wp := Vector2(wakes[i], wakes[i + 1])
			var wv := Vector2(wakes[i + 2], wakes[i + 3])
			var wt := clampi(int(wakes[i + 4]), 0, 5)
			var wspd := wv.length()
			if wspd < 24.0:
				continue
			var ang := atan2(wv.y, wv.x)
			if _wakes.size() >= 64:
				_wakes.pop_front()
			var tc := GameData.TEAM_COLORS[wt]
			_wakes.append({
				"p": wp - wv.normalized() * 3.0,
				"ang": ang,
				"col": tc.lerp(Color(0.86, 0.96, 1.0), 0.62),
				"age": 0.0,
				"dur": 0.52,
				"max_r": clampf(8.0 + wspd * 0.14, 9.0, 17.0)
			})
			# Occasional tiny gleaming mercury splash bead drifting off the wake
			if _rng.randf() < 0.18:
				var drift_v := -wv * _rng.randf_range(0.18, 0.36) + Vector2(-wv.y, wv.x).normalized() * _rng.randf_range(-16.0, 16.0)
				if _sparks.size() >= 480:
					_sparks.pop_front()
				_sparks.append({
					"p": wp - wv.normalized() * 3.5,
					"v": drift_v,
					"col": tc.lightened(0.24),
					"age": 0.0,
					"dur": _rng.randf_range(0.28, 0.44),
					"sz": _rng.randf_range(0.85, 1.35),
					"kind": "bead",
					"tile": T_GLOW
				})

	# Update Black Hole shader node
	if black_hole_rect != null:
		black_hole_rect.visible = black_hole_active
		if black_hole_active and black_hole_mat != null:
			black_hole_mat.set_shader_parameter("sim_time", _time_s)
			var ramp := clampf(float(hole_age_ms - 1500) / 1000.0, 0.0, 1.0)
			black_hole_mat.set_shader_parameter("intensity", 0.38 + 0.62 * ramp)

	# Devouring item crumb particles
	_devour_timer += delta
	if _devour_timer >= 0.14:
		_devour_timer = 0.0
		_spawn_devour_crumbs()

	ingest_item_events()
	queue_redraw()

func _spawn_devour_crumbs() -> void:
	var locs := _locate_pickup_blocks()
	var hp_idx: int = locs.x
	var tail_idx: int = locs.y
	if tail_idx < 0 or hp_idx < 0:
		return
	var p_cnt := mini(6, snap_items[tail_idx + 1])
	for k in range(p_cnt):
		var p_kind := snap_items[tail_idx + 2 + k * 3]
		if p_kind < 0:
			continue
		var hp := snap_items[hp_idx + 2 + k * 10]
		var max_hp := maxi(1, snap_items[hp_idx + 2 + k * 10 + 1])
		var eater := snap_items[hp_idx + 2 + k * 10 + 3]
		if hp < max_hp and eater >= 0 and eater < 6:
			var px := float(snap_items[tail_idx + 2 + k * 3 + 1])
			var py := float(map_h - snap_items[tail_idx + 2 + k * 3 + 2])
			emit_burst(Vector2(px, py), GameData.TEAM_COLORS[eater].lightened(0.25), 2, 34.0, 0.36, 2.3)

func _locate_pickup_blocks() -> Vector2i:
	var hp_idx := -1
	var tail_idx := -1
	for i in range(snap_items.size() - 2, 180, -1):
		if snap_items[i] == PICKUP_TAIL_MARKER and tail_idx < 0:
			tail_idx = i
		elif snap_items[i] == PICKUP_HP_MARKER and hp_idx < 0:
			hp_idx = i
			break
	return Vector2i(hp_idx, tail_idx)

func _draw_atlas_tile(pos: Vector2, sz: float, tile: int, col: Color, rot: float = 0.0) -> void:
	if tex_vfx_atlas == null:
		return
	var tw := float(tex_vfx_atlas.get_width()) * 0.25
	var th := float(tex_vfx_atlas.get_height()) * 0.25
	var src := Rect2(float(tile % 4) * tw, float(tile / 4) * th, tw, th)
	draw_set_transform(pos, rot, Vector2.ONE)
	draw_texture_rect_region(tex_vfx_atlas, Rect2(-sz * 0.5, -sz * 0.5, sz, sz), src, col)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

func _draw() -> void:
	var font := GameData.get_bold_font()

	# 1. Conquest Sites (Multi-layer luminous beacon pedestals)
	if operations_mode == 1 and snap_ops.size() >= 14:
		var sites_n := snap_ops[5]
		var base := 7 + 6
		for i in range(sites_n):
			var at := base + i * 8
			if at + 7 >= snap_ops.size():
				break
			var pos := Vector2(float(snap_ops[at]), float(map_h - snap_ops[at + 1]))
			var owner_t := snap_ops[at + 2]
			var claim_t := snap_ops[at + 3]
			var prog := float(snap_ops[at + 4]) / 4000.0
			var col := GameData.TEAM_COLORS[owner_t] if owner_t >= 0 and owner_t < 6 else Color(0.84, 0.80, 0.58)
			_draw_atlas_tile(pos, 64.0, T_GLOW, Color(col.r, col.g, col.b, 0.28), 0.0)
			_draw_atlas_tile(pos, 50.0, T_RUNE, Color(col.r, col.g, col.b, 0.55), _time_s * 0.35)
			draw_arc(pos, 24.0, 0.0, TAU, 40, col, 2.4, true)
			draw_circle(pos, 6.5, Color(0.08, 0.14, 0.17, 0.92))
			draw_circle(pos, 4.2, col.lightened(0.25))
			if prog > 0.01 and claim_t >= 0 and claim_t < 6:
				draw_arc(pos, 28.5, -PI * 0.5, -PI * 0.5 + TAU * prog, 40, GameData.TEAM_COLORS[claim_t], 3.8, true)

	# 2. Persistent Army Buff Visuals (Frozen Frost Crystals, Invincible Gold Hex, Phase Vortex, Truce Beam)
	_draw_army_status_vfx()

	# 3. Black Hole Gravity Strands & Rotating Atlas Overlay
	if black_hole_active:
		var ramp := 0.55 + 0.45 * clampf(float(hole_age_ms - 1500) / 1000.0, 0.0, 1.0)
		for i in range(0, gravity_lines.size() - 3, 4):
			draw_line(
				Vector2(gravity_lines[i], gravity_lines[i + 1]),
				Vector2(gravity_lines[i + 2], gravity_lines[i + 3]),
				Color(0.84, 0.70, 1.0, 0.48 * ramp), 1.4, true
			)

	# 4. 23 Vector Map Pickups (NO plain text circles!)
	_draw_pickups()

	# 5. Refined King Cores (Floating Golden Crown + Compact Halo + Slim HP Bar)
	_draw_king_cores()

	# 5.2 Optional 2D Fog of War shroud (drawn over unseen pickups & terrain, beneath tactical markers)
	if fog_active and fog_tex != null:
		draw_texture_rect(fog_tex, Rect2(0.0, 0.0, float(map_w), float(map_h)), false)

	# 5.3 Shrinking Storm Ring & Endgame Straggler Radar
	_draw_storm_and_stragglers(font)

	# 5.5 Subtle living water-surface wake crescents behind fast-moving mercury streams
	for wk in _wakes:
		var w_t: float = clampf(float(wk.age) / maxf(0.01, float(wk.dur)), 0.0, 1.0)
		var ease_w: float = 1.0 - pow(1.0 - w_t, 2.1)
		var r_w: float = lerpf(3.5, float(wk.max_r), ease_w)
		var w_a: float = (1.0 - w_t) * (1.0 - w_t) * 0.32
		var w_col: Color = wk.col
		var a_center: float = float(wk.ang) + PI
		draw_arc(wk.p, r_w, a_center - 0.95, a_center + 0.95, 14, Color(w_col.r, w_col.g, w_col.b, w_a), 1.25 * (1.0 - w_t * 0.45), true)

	# 6. Dynamic Shockwave Rings & Sparks
	for r in _rings:
		var r_age: float = float(r.age)
		var r_dur: float = float(r.dur)
		var r_col: Color = r.col
		var r_max: float = float(r.r)
		var r_pos: Vector2 = r.p
		var r_tile: int = int(r.tile)
		var r_w: float = float(r.w)
		var t: float = clampf(r_age / maxf(0.01, r_dur), 0.0, 1.0)
		var ease_t: float = 1.0 - pow(1.0 - t, 2.4)
		var cur_r: float = lerpf(6.0, r_max, ease_t)
		var a: float = (1.0 - t) * r_col.a
		var c := Color(r_col.r, r_col.g, r_col.b, a)
		_draw_atlas_tile(r_pos, cur_r * 2.15, r_tile, Color(c.r, c.g, c.b, a * 0.65), _time_s * 1.2)
		draw_arc(r_pos, cur_r, 0.0, TAU, 44, c, r_w * (1.0 - t * 0.5), true)

	for s in _sparks:
		var s_age: float = float(s.age)
		var s_dur: float = float(s.dur)
		var s_col: Color = s.col
		var s_pos: Vector2 = s.p
		var s_vel: Vector2 = s.v
		var s_sz: float = float(s.sz)
		var s_kind: String = str(s.get("kind", "dot"))
		var t: float = clampf(s_age / maxf(0.01, s_dur), 0.0, 1.0)
		var a: float = 1.0 - t
		var sz: float = s_sz * (1.0 - t * 0.35)
		if s_kind == "weld":
			# Razor-fine tapered incandescent welding spark needle (no chunky flat sticks even at 2.6x zoom!)
			var vlen := s_vel.length()
			var dir := (s_vel / vlen) if vlen > 1.0 else Vector2.RIGHT
			var perp := Vector2(-dir.y, dir.x)
			var streak_len := clampf(vlen * 0.085, 2.2, 7.6) * (1.0 - t * 0.32)
			var half_w := maxf(0.28, sz * 0.28) * (1.0 - t * 0.35)
			var tip := s_pos + dir * 0.6
			var mid := s_pos - dir * (streak_len * 0.32)
			var tail := s_pos - dir * streak_len
			# Soft golden outer needle glow
			var poly_outer := PackedVector2Array([tip, mid + perp * (half_w * 1.9), tail, mid - perp * (half_w * 1.9)])
			draw_colored_polygon(poly_outer, Color(s_col.r, s_col.g, s_col.b, a * 0.62))
			# Blazing white-hot pinpoint needle core
			var poly_core := PackedVector2Array([tip, mid + perp * half_w, s_pos - dir * (streak_len * 0.65), mid - perp * half_w])
			draw_colored_polygon(poly_core, Color(1.0, 0.99, 0.94, a * 0.98))
		elif s_kind == "bead":
			# Delicate tiny liquid-mercury splash micro-bead with soft shadow & razor specular dot
			draw_circle(s_pos + Vector2(0.8, 1.0), sz * 1.05, Color(0.01, 0.03, 0.05, a * 0.32))
			draw_circle(s_pos, sz * 1.02, Color(s_col.r * 0.45, s_col.g * 0.45, s_col.b * 0.45, a * 0.82))
			draw_circle(s_pos, sz * 0.86, Color(s_col.r, s_col.g, s_col.b, a * 0.94))
			draw_circle(s_pos + Vector2(-sz * 0.26, -sz * 0.26), maxf(0.45, sz * 0.38), Color(1.0, 0.99, 0.95, a * 0.96))
		else:
			var c := Color(s_col.r, s_col.g, s_col.b, a * 0.92)
			draw_circle(s_pos, sz * 0.65, Color(1.0, 1.0, 1.0, a * 0.72))
			draw_circle(s_pos, sz, c)

	# 7. Biome Ambient Atmosphere Particles
	if ambient_enabled:
		_draw_ambient()

	# 8. PC RTS Ground Click / Command Confirmation Chevrons & Flank Callouts
	_draw_order_markers()
	_draw_float_tags(font)

	# 9. PC Tactical 1..5 Split Anchors (Dual rotating reticle rings + clean numbered badge)
	_draw_split_anchors(font)

func _draw_army_status_vfx() -> void:
	if snap_items.size() < 209:
		return
	for t in range(6):
		var score := snap_items[13 + t]
		if score <= 0:
			continue
		var stat_at := 147 + t * 10
		var cx := float(snap_items[stat_at + 2])
		var cy := float(map_h - snap_items[stat_at + 3])
		var minx := float(snap_items[stat_at + 4])
		var maxx := float(snap_items[stat_at + 6])
		var miny := float(snap_items[stat_at + 5])
		var maxy := float(snap_items[stat_at + 7])
		var rad := clampf(maxf(maxx - minx, maxy - miny) * 0.42, 18.0, 72.0)
		var buff_base := 25 + t * 20
		var freeze_ms := snap_items[buff_base + 2]
		var phase_ms := snap_items[buff_base + 5]
		var invinc_ms := snap_items[buff_base + 6]
		var ward_ms := snap_items[buff_base + 16]
		var pos := Vector2(cx, cy)

		if freeze_ms > 0:
			_draw_atlas_tile(pos, rad * 2.1, T_FROST, Color(0.55, 0.90, 1.0, 0.34), 0.2)
			for j in range(4):
				var ang := float(j) * PI * 0.5 + _time_s * 0.35
				var sp := pos + Vector2(cos(ang), sin(ang)) * (rad * 0.85)
				_draw_atlas_tile(sp, 11.0, T_SNOW, Color(0.80, 0.96, 1.0, 0.75), -ang)
		if invinc_ms > 0:
			_draw_atlas_tile(pos, rad * 2.2, T_HEX, Color(1.0, 0.90, 0.44, 0.45), _time_s * 0.4)
			draw_arc(pos, rad * 0.95, 0.0, TAU, 36, Color(1.0, 0.92, 0.52, 0.65), 1.8, true)
		elif ward_ms > 0:
			_draw_atlas_tile(pos, rad * 1.9, T_HEX, Color(0.48, 0.96, 0.82, 0.36), -_time_s * 0.3)
		if phase_ms > 0:
			_draw_atlas_tile(pos, rad * 2.0, T_VORTEX, Color(0.76, 0.52, 1.0, 0.38), _time_s * 0.8)

func _draw_pickups() -> void:
	var locs := _locate_pickup_blocks()
	var hp_idx: int = locs.x
	var tail_idx: int = locs.y
	if tail_idx < 0 or tail_idx + 2 + 18 > snap_items.size():
		return
	var p_cnt := mini(6, snap_items[tail_idx + 1])
	for k in range(p_cnt):
		var p_kind := snap_items[tail_idx + 2 + k * 3]
		if p_kind < 0:
			continue
		var px := float(snap_items[tail_idx + 2 + k * 3 + 1])
		var sim_py := float(snap_items[tail_idx + 2 + k * 3 + 2])
		if fog_active and not _fog_vis(px, sim_py):
			continue
		var py := float(map_h) - sim_py
		var hp_frac := 1.0
		var leader := -1
		var eater := -1
		if hp_idx > 0 and hp_idx + 2 + (k + 1) * 10 <= snap_items.size():
			var hp := float(snap_items[hp_idx + 2 + k * 10])
			var max_hp := maxf(1.0, float(snap_items[hp_idx + 2 + k * 10 + 1]))
			hp_frac = clampf(hp / max_hp, 0.0, 1.0)
			leader = snap_items[hp_idx + 2 + k * 10 + 2]
			eater = snap_items[hp_idx + 2 + k * 10 + 3]

		var col: Color = GameData.ITEM_COLORS[clampi(p_kind, 0, GameData.ITEM_COLORS.size() - 1)]
		var lead_col := GameData.TEAM_COLORS[leader] if (leader >= 0 and leader < 6) else col
		var being_eaten := (eater >= 0) or (hp_frac < 0.995)

		# Gentle bobbing & hit shake while devoured
		var bob := sin(_time_s * 3.2 + float(k) * 1.4) * 1.4
		var shake := Vector2.ZERO
		if eater >= 0:
			shake = Vector2(sin(_time_s * 42.0 + float(k)), cos(_time_s * 37.0 + float(k))) * 1.15
		var pos := Vector2(px, py + bob) + shake
		var r := (10.5 + 3.5 * hp_frac) * (1.28 if map_w > 1200 else 1.05)

		# Layer 1: Ground soft shadow + glowing aura & rotating rune halo
		draw_circle(Vector2(px + 1.5, py + 3.0), r * 1.05, Color(0.0, 0.02, 0.04, 0.44))
		_draw_atlas_tile(pos, r * 3.3, T_GLOW, Color(col.r, col.g, col.b, 0.40 if not being_eaten else 0.58), 0.0)
		_draw_atlas_tile(pos, r * 2.55, T_RUNE, Color(lead_col.r, lead_col.g, lead_col.b, 0.52), _time_s * (1.8 if being_eaten else 0.55))

		# Layer 2: Sculpted translucent crystal medallion base
		draw_circle(pos, r, Color(0.05, 0.11, 0.15, 0.90))
		draw_circle(pos, r * 0.86, Color(col.r * 0.26, col.g * 0.26, col.b * 0.26, 0.90))
		var cat_col: Color = GameData.item_category_color(p_kind)
		# Outer rim track + live devour progress arc colored by category / leading team
		draw_arc(pos, r + 1.4, 0.0, TAU, 32, Color(cat_col.r, cat_col.g, cat_col.b, 0.86), 2.0, true)
		draw_arc(pos, r, -PI * 0.5, -PI * 0.5 + TAU * hp_frac, 32, lead_col.lightened(0.2), 2.8 if being_eaten else 2.2, true)

		# Layer 3: Crisp Vector SVG / High-Res Item Icon + concise 2-char category label pill
		var icon_tex: Texture2D = tex_items[p_kind] if p_kind < tex_items.size() else null
		if icon_tex != null:
			var isz := r * 1.32
			draw_texture_rect(icon_tex, Rect2(pos - Vector2(isz * 0.5, isz * 0.5), Vector2(isz, isz)), false, Color(1.0, 1.0, 1.0, 0.98))
		var lbl := GameData.item_short_label(p_kind)
		if not lbl.is_empty():
			var fnt := GameData.get_bold_font()
			var fsz := 12 if map_w > 1200 else 9
			var tsz := fnt.get_string_size(lbl, HORIZONTAL_ALIGNMENT_CENTER, -1, fsz)
			var bw := tsz.x + 6.0
			var bh := float(fsz) + 4.0
			var by := pos.y + r + 2.5
			draw_rect(Rect2(pos.x - bw * 0.5, by, bw, bh), Color(0.03, 0.08, 0.11, 0.86))
			draw_string(fnt, Vector2(pos.x - bw * 0.5, by + float(fsz)), lbl, HORIZONTAL_ALIGNMENT_CENTER, bw, fsz, cat_col)

func _fog_vis(sim_x: float, sim_y: float) -> bool:
	if not fog_active or fog_raw.size() < 128 * 80 or map_w <= 0 or map_h <= 0:
		return true
	var gx := clampi(int(sim_x * 128.0 / float(map_w)), 0, 127)
	var gy := clampi(int(sim_y * 80.0 / float(map_h)), 0, 79)
	return int(fog_raw[gy * 128 + gx]) >= 180

func _draw_storm_and_stragglers(font: Font) -> void:
	if snap_modes.size() >= 12 and snap_modes[0] == 0x4c574d31 and (snap_modes[1] & GameData.FLAG_TERRAIN_STORM) != 0 and snap_modes[6] > 0:
		var sx := float(snap_modes[7])
		var sy := float(map_h - snap_modes[8])
		var sr := float(snap_modes[9])
		var sc := Color(1.0, 0.36, 0.30, 0.88) if snap_modes[6] == 2 else Color(1.0, 0.74, 0.32, 0.78)
		draw_arc(Vector2(sx, sy), sr, 0.0, TAU, 96, sc, 3.0 if map_w > 1200 else 2.2, true)
		if snap_modes[6] == 2:
			draw_arc(Vector2(sx, sy), float(snap_modes[10]), 0.0, TAU, 64, Color(1.0, 0.90, 0.62, 0.52), 1.4, true)
	if snap_items.size() < 207:
		return
	var total := snap_items[3]
	if total < 120:
		return
	var my_grp := snap_items[147 + clampi(my_team, 0, 5) * 10 + 8]
	var pulse := 1.0 + 0.25 * sin(_time_s * 7.5)
	for t in range(6):
		var sc := snap_items[13 + t]
		if sc <= 0:
			continue
		if (not spectator) and snap_items[147 + t * 10 + 8] == my_grp:
			continue
		if not (sc <= 30 or sc * 100 < total * 3):
			continue
		if (not spectator) and snap_items.size() >= 25 + 6 * 20 and snap_items[25 + t * 20 + 18] > 0 and snap_items[25 + clampi(my_team, 0, 5) * 20 + 19] <= 0:
			continue
		var cx := float(snap_items[147 + t * 10 + 2])
		var cy := float(snap_items[147 + t * 10 + 3])
		if fog_active and not _fog_vis(cx, cy):
			continue
		var gp := Vector2(cx, float(map_h) - cy)
		var rad := (22.0 if map_w > 1200 else 16.0) * pulse
		draw_arc(gp, rad, 0.0, TAU, 28, Color(1.0, 0.48, 0.40, 0.92), 2.0, true)
		var tag := GameData.t("残兵 %d" % sc, "%d" % sc)
		draw_string(font, gp + Vector2(-24.0, -rad - 4.0), tag, HORIZONTAL_ALIGNMENT_CENTER, 48.0, 12 if map_w > 1200 else 10, Color(1.0, 0.72, 0.64))

func _draw_float_tags(font: Font) -> void:
	for ft in _float_tags:
		var frac := clampf(float(ft.age) / maxf(0.01, float(ft.dur)), 0.0, 1.0)
		var a := 1.0 - frac
		var pos: Vector2 = ft.p + Vector2(0.0, -24.0 * frac)
		var fsz := (18 if ft.big else 14) if map_w > 1200 else (14 if ft.big else 11)
		var col: Color = ft.col
		draw_string(font, pos + Vector2(-41.0, 1.0), ft.txt, HORIZONTAL_ALIGNMENT_CENTER, 82.0, fsz, Color(0.02, 0.04, 0.06, a * 0.9))
		draw_string(font, pos + Vector2(-42.0, 0.0), ft.txt, HORIZONTAL_ALIGNMENT_CENTER, 82.0, fsz, Color(col.r, col.g, col.b, a))

func _draw_king_cores() -> void:
	if snap_modes.size() < 20 or snap_modes[0] != 0x4c574d31:
		return
	var t_cnt := snap_modes[2]
	var scale_m := 1.28 if map_w > 1200 else 1.05
	for t in range(mini(t_cnt, 6)):
		var at := 20 + t * 6
		if at + 5 >= snap_modes.size() or snap_modes[at + 1] == 0:
			continue
		var kx := float(snap_modes[at + 2])
		var ky := float(map_h - snap_modes[at + 3])
		var khp := float(snap_modes[at + 4])
		var kmax := maxf(1.0, float(snap_modes[at + 5]))
		var hp_frac := clampf(khp / kmax, 0.0, 1.0)
		var tc := GameData.TEAM_COLORS[t]
		var pos := Vector2(kx, ky)
		var pulse := 1.0 + 0.10 * sin(_time_s * 4.5 + float(t))

		# Compact, elegant royal aura right on the King droplet (does NOT cover the army!)
		_draw_atlas_tile(pos, 18.0 * scale_m * pulse, T_GLOW, Color(1.0, 0.88, 0.36, 0.45), 0.0)
		draw_arc(pos, 5.2 * scale_m * pulse, 0.0, TAU, 24, Color(1.0, 0.92, 0.42, 0.92), 1.5, true)
		draw_circle(pos, 2.8 * scale_m, tc.lightened(0.25))

		# Sculpted Floating Golden 3-Point Crown icon right above King
		var cy := ky - 9.0 * scale_m + sin(_time_s * 3.8 + float(t)) * 0.9
		var cw := 6.0 * scale_m
		var ch := 4.8 * scale_m
		var crown_pts := PackedVector2Array([
			Vector2(kx - cw, cy + ch * 0.5),
			Vector2(kx - cw * 1.08, cy - ch * 0.35),
			Vector2(kx - cw * 0.45, cy + ch * 0.05),
			Vector2(kx, cy - ch * 0.72),
			Vector2(kx + cw * 0.45, cy + ch * 0.05),
			Vector2(kx + cw * 1.08, cy - ch * 0.35),
			Vector2(kx + cw, cy + ch * 0.5)
		])
		# Dark outline shadow behind crown for crisp visibility over bright snow/white armies
		var crown_sh := PackedVector2Array()
		for pt in crown_pts:
			crown_sh.append(pt + Vector2(0.0, 1.0))
		draw_colored_polygon(crown_sh, Color(0.10, 0.06, 0.02, 0.85))
		draw_colored_polygon(crown_pts, Color(1.0, 0.88, 0.32, 0.98))
		draw_polyline(crown_pts, Color(1.0, 0.98, 0.82, 0.95), 1.0, true)
		# Tiny team-colored royal jewel at crown center
		draw_circle(Vector2(kx, cy + ch * 0.12), 1.35 * scale_m, tc)

		# Sleek compact HP bar neatly tucked above the crown
		var bw := 16.0 * scale_m
		var bh := 2.4 * scale_m
		var by := cy - ch * 0.95 - 3.5 * scale_m
		draw_rect(Rect2(kx - bw * 0.5 - 0.8, by - 0.8, bw + 1.6, bh + 1.6), Color(0.03, 0.06, 0.08, 0.82))
		var hp_col := Color(1.0, 0.88, 0.32) if hp_frac > 0.38 else Color(1.0, 0.36, 0.32)
		draw_rect(Rect2(kx - bw * 0.5, by, bw * hp_frac, bh), hp_col)

func _draw_ambient() -> void:
	for a in _ambient:
		var pos := Vector2(a.x, a.y)
		if biome_kind == "snow":
			draw_circle(pos, a.sz * 0.55, Color(0.88, 0.96, 1.0, a.alpha))
		elif biome_kind == "lava":
			var glow := 0.65 + 0.35 * sin(_time_s * 5.0 + a.phase)
			draw_circle(pos, a.sz * 0.6, Color(1.0, 0.56, 0.22, a.alpha * glow))
			draw_circle(pos, a.sz * 0.25, Color(1.0, 0.92, 0.58, a.alpha * glow))
		elif biome_kind == "forest":
			var tw := 0.5 + 0.5 * sin(_time_s * 2.8 + a.phase)
			draw_circle(pos, a.sz * 0.85, Color(0.68, 1.0, 0.72, a.alpha * 0.55 * tw))
			draw_circle(pos, a.sz * 0.32, Color(0.95, 1.0, 0.85, a.alpha * tw))
		elif biome_kind == "ocean":
			draw_circle(pos, a.sz * 0.7, Color(0.66, 0.94, 1.0, a.alpha * 0.55))
		else: # sand subtle wind streak
			draw_line(pos, pos + Vector2(a.sz * 3.8, a.sz * 0.5), Color(0.98, 0.86, 0.66, a.alpha * 0.55), 1.0, true)

func _draw_order_markers() -> void:
	var scale_o := (1.30 if map_w > 1200 else 1.0) / sqrt(maxf(0.65, zoom_factor))
	for o in _orders:
		var o_pos: Vector2 = o.p
		var o_col: Color = o.col
		var o_kind: String = str(o.kind)
		var o_age: float = float(o.age)
		var o_dur: float = float(o.dur)
		var t: float = clampf(o_age / maxf(0.01, o_dur), 0.0, 1.0)
		var a: float = (1.0 - t) * 0.95
		var c := Color(o_col.r, o_col.g, o_col.b, a)
		# 4 crisp contracting RTS chevrons pointing inward to the click coordinate
		var rad := lerpf(24.0, 5.5, 1.0 - pow(1.0 - t, 2.2)) * scale_o
		var arm := 5.2 * scale_o
		var rot0 := 0.0 if o_kind == "hold" else PI * 0.25
		for k in range(4):
			var ang := rot0 + float(k) * PI * 0.5
			var dir := Vector2(cos(ang), sin(ang))
			var perp := Vector2(-dir.y, dir.x)
			var tip := o_pos + dir * rad
			var wing1 := tip + dir * arm + perp * (arm * 0.72)
			var wing2 := tip + dir * arm - perp * (arm * 0.72)
			draw_line(wing1, tip, c, 2.2 * scale_o, true)
			draw_line(wing2, tip, c, 2.2 * scale_o, true)
		draw_circle(o_pos, 2.6 * scale_o * (1.0 - t * 0.4), Color(1.0, 1.0, 1.0, a))

func _draw_split_anchors(font: Font) -> void:
	if spectator or lost_match or split_points.is_empty():
		return
	var my_col: Color = GameData.TEAM_COLORS[clampi(my_team, 0, 5)]
	var screen_pts: Array[Vector2] = []
	for pt in split_points:
		screen_pts.append(Vector2(pt.x, float(map_h) - pt.y))

	# Subtle tactical formation web between multi-split anchors
	if screen_pts.size() >= 2:
		var center := Vector2.ZERO
		for sp in screen_pts:
			center += sp
		center /= float(screen_pts.size())
		for i in range(screen_pts.size()):
			draw_dashed_line(screen_pts[i], screen_pts[(i + 1) % screen_pts.size()], Color(my_col.r, my_col.g, my_col.b, 0.36), 1.3, 6.0)
			draw_dashed_line(center, screen_pts[i], Color(1.0, 1.0, 1.0, 0.16), 1.0, 5.0)
		draw_circle(center, 2.5, Color(1.0, 1.0, 1.0, 0.45))

	var base_r := (12.0 if map_w <= 1200 else 16.5) / sqrt(maxf(0.6, zoom_factor))
	for i in range(screen_pts.size()):
		var sp := screen_pts[i]
		var pulse_r := base_r * (1.0 + 0.07 * sin(_time_s * 5.0 + float(i) * 1.1))
		_draw_atlas_tile(sp, pulse_r * 3.1, T_GLOW, Color(my_col.r, my_col.g, my_col.b, 0.32), 0.0)
		# Rotating outer tactical segmented bracket arcs
		var rot := _time_s * 1.4 + float(i) * 0.7
		for seg in range(4):
			var a0 := rot + float(seg) * PI * 0.5
			draw_arc(sp, pulse_r, a0, a0 + 0.92, 16, Color(1.0, 1.0, 1.0, 0.94), 2.1, true)
		# Inner crisp faction ring & crosshair ticks
		draw_arc(sp, pulse_r * 0.64, 0.0, TAU, 24, my_col.lightened(0.18), 1.8, true)
		draw_circle(sp, 2.3, Color(1.0, 1.0, 1.0, 0.98))
		if screen_pts.size() >= 2:
			var badge_pos := sp + Vector2(pulse_r * 0.82, -pulse_r * 0.82)
			draw_circle(badge_pos, 6.8, Color(0.05, 0.12, 0.15, 0.92))
			draw_arc(badge_pos, 6.8, 0.0, TAU, 20, my_col.lightened(0.2), 1.4, true)
			draw_string(font, badge_pos + Vector2(-3.5, 4.0), str(i + 1), HORIZONTAL_ALIGNMENT_CENTER, -1, 11, Color(1.0, 0.98, 0.84))
