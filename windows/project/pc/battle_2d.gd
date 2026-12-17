# SPDX-License-Identifier: GPL-3.0-or-later
# PC High-Spec 2D Battle Scene:
# - GPU Offscreen Liquid Metaball Fluid Pipeline (zero muddy mixing + 3D meniscus specular + shadows)
# - Sculpted Diorama 2D Map Shader (wall bevels, directional shadows, AO, Stone Eater rubble breaches)
# - 4x Large Map 2x2 High-Res Tile Stitching + Seamless Borderless Surround Canvas
# - Full 23 Vector Item Badges, All Trigger VFX, GPU Black Hole Disk, Floating King Crowns, Tactical Split Anchors
# - Frosted Desktop Tactical HUD & 100% Android 2.15 Cross-Platform LAN Parity
extends Node2D

const ACTIVE_MARKER := 0x4c574131
const HOLE_FACTS := 0x4c574248
const EVAP_MARKER := 0x4c574556

# ============================================================================
# Seamless Borderless Ambient Backdrop (eliminates harsh black bars around map)
# ============================================================================
class SurroundBackdrop extends Node2D:
	var map_w: float = 800.0
	var map_h: float = 480.0
	var bg_col: Color = Color(0.03, 0.07, 0.10)
	var accent: Color = Color(0.55, 0.80, 0.92)

	func _draw() -> void:
		var pad := 1600.0
		draw_rect(Rect2(-pad, -pad, map_w + pad * 2.0, map_h + pad * 2.0), bg_col)
		# Soft radial biome atmospheric glow behind the sculpted map table
		var c := Vector2(map_w * 0.5, map_h * 0.5)
		draw_circle(c, maxf(map_w, map_h) * 0.72, Color(accent.r, accent.g, accent.b, 0.07))
		# Soft deep shadow beneath map slab
		draw_rect(Rect2(-8.0, -6.0, map_w + 20.0, map_h + 20.0), Color(0.0, 0.01, 0.02, 0.62))
		# Refined metallic bevel frame around map perimeter
		draw_rect(Rect2(-2.0, -2.0, map_w + 4.0, map_h + 4.0), Color(accent.r, accent.g, accent.b, 0.42), false, 2.5)

# ============================================================================
# Interactive Minimap Drawer (Click/Drag to jump camera or Blink Gate teleport)
# ============================================================================
class MinimapControl extends Control:
	var owner_battle: Node2D = null
	var _dragging: bool = false

	func _gui_input(event: InputEvent) -> void:
		if owner_battle == null:
			return
		if event is InputEventMouseButton:
			var mb := event as InputEventMouseButton
			if mb.button_index == MOUSE_BUTTON_LEFT:
				if mb.pressed:
					_dragging = true
					owner_battle.on_minimap_click(mb.position, size, true, MOUSE_BUTTON_LEFT)
					accept_event()
				else:
					_dragging = false
					accept_event()
			elif mb.button_index == MOUSE_BUTTON_RIGHT and mb.pressed:
				owner_battle.on_minimap_click(mb.position, size, true, MOUSE_BUTTON_RIGHT)
				accept_event()
		elif event is InputEventMouseMotion and _dragging:
			owner_battle.on_minimap_click(event.position, size, false, MOUSE_BUTTON_LEFT)
			accept_event()

	func _draw() -> void:
		if owner_battle != null:
			owner_battle.draw_minimap(self)

# ============================================================================
# Score Balance Bar (6-team proportional glossy bar with numeric readouts)
# ============================================================================
class ScoreStrip extends Control:
	var scores: PackedInt32Array = PackedInt32Array()
	var my_team: int = 0
	var spectator: bool = false

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		var bg := StyleBoxFlat.new()
		bg.bg_color = Color(0.04, 0.09, 0.12, 0.94)
		bg.set_corner_radius_all(6)
		draw_style_box(bg, r)
		var total := 0
		for i in range(mini(scores.size(), 6)):
			total += maxi(0, scores[i])
		if total <= 0:
			return
		var x := 1.0
		var usable_w := size.x - 2.0
		var font := GameData.get_bold_font()
		for i in range(mini(scores.size(), 6)):
			if scores[i] <= 0:
				continue
			var w := usable_w * float(scores[i]) / float(total)
			var col := GameData.TEAM_COLORS[i]
			draw_rect(Rect2(x, 1.0, maxf(1.0, w), size.y - 2.0), col)
			# Subtle top highlight gloss on bar
			draw_rect(Rect2(x, 1.0, maxf(1.0, w), (size.y - 2.0) * 0.42), Color(1, 1, 1, 0.18))
			if w >= 38.0:
				var txt_col := Color(0.05, 0.08, 0.10, 0.95) if (i == 3 or i == 4 or i == 0) else Color(0.98, 1.0, 0.98, 0.96)
				draw_string(font, Vector2(x + 2.0, size.y - 5.0), str(scores[i]), HORIZONTAL_ALIGNMENT_CENTER, int(w - 4.0), 11, txt_col)
			if not spectator and i == my_team:
				draw_rect(Rect2(x, 1.0, maxf(2.0, w), size.y - 2.0), Color(1, 1, 1, 0.85), false, 1.8)
			x += w
		draw_rect(r, Color(0.42, 0.70, 0.68, 0.58), false, 1.2)

# ============================================================================
# Core Match State
# ============================================================================
var cfg: Dictionary = {}
var mode: String = "classic"
var my_team: int = 0
var spectator: bool = false
var map_w: int = 800
var map_h: int = 480
var map_id: int = 1
var map_flip: int = 0
var time_limit: int = 240
var ai_difficulty: int = 1
var operations_mode: int = 0
var alliances: PackedInt32Array = PackedInt32Array([0, 1, 2, 3, 4, 5])

var xs: Array = []
var ys: Array = []
var ai_runner: AiRunner = null
var ai_start_delay: int = 6

# Mouse & 2-5 point splitting state
var use_pc_16_9: bool = true
var split_points: Array[Vector2] = []
var dragging_left: bool = false
var dragging_right_anchor: bool = false
var dragging_anchor_idx: int = -1
var dragging_pan: bool = false
var pan_last_screen: Vector2 = Vector2.ZERO
var last_left_click_ms: int = 0
var last_left_click_pos: Vector2 = Vector2.ZERO
var spread_cycle: int = 0
var cam_follow: bool = false
var cam_vel: Vector2 = Vector2.ZERO
var _hover_last_ms: int = 0

# Camera state
var cam: Camera2D = null
var zoom_factor: float = 1.0
var base_fit_zoom: float = 1.0
var cam_center: Vector2 = Vector2(480, 270)
var particle_scales: PackedFloat32Array = PackedFloat32Array([0.85, 1.10, 1.38, 1.72])
var particle_scale_idx: int = 1

# Simulation pacing
const SPEED_STEPS: Array[float] = [0.5, 1.0, 1.5, 2.0]
var paused: bool = false
var sim_speed_mult: float = 1.0
var sim_accum: float = 0.0
var local_substep_mod: int = 0
var _mini_accum: float = 0.0
const STEP_INTERVAL := 0.070       # LAN protocol v33 fixed 10-substep packet cadence
const SUBSTEP_INTERVAL := 0.007    # Local 142.8 Hz fine 1-substep cadence (identical speed, zero PPT stutter!)
var game_finished: bool = false
var lost_match: bool = false
var waiting_gene_choice: bool = false
var gene_modal_shown: bool = false
var active_serial: int = 1
var ops_generation: int = 0
var last_item_epoch: int = 0
var last_terrain_rev: int = -1

# Pending targeting card
var pending_card_kind: int = 0
var pending_card_nonce: int = -1
var aiming_teleport: bool = false

# Active slots cache
var slot_counts: PackedInt32Array = PackedInt32Array([0, 0, 0, 0])
var slot_cooldowns: PackedInt32Array = PackedInt32Array([0, 0, 0, 0])
var player_frozen_ms: int = 0
var hole_start_ms: int = 0
var hole_until_ms: int = 0
var sim_elapsed_ms: int = 0

# Snapshots
var snap_items: PackedInt32Array = PackedInt32Array()
var snap_ops: PackedInt32Array = PackedInt32Array()
var snap_modes: PackedInt32Array = PackedInt32Array()
var snap_mini: PackedInt32Array = PackedInt32Array()
var snap_scores: PackedInt32Array = PackedInt32Array()
var last_king_event: int = 0
var last_flank_event: int = 0
var last_rout_event: int = 0
var last_fog_ver: int = -1
var _fog_accum: float = 0.0
var fog_tex: ImageTexture = null
var fog_raw: PackedByteArray = PackedByteArray()
var banner_text: String = ""
var banner_until_ms: int = 0
var _visual_time: float = 0.0
var _qa_fx_triggered: bool = false

# LAN state
var lan_step: int = 0
var lan_history: Array = []
var lan_client_inbox: Array = []
var lan_ready_teams: PackedInt32Array = PackedInt32Array([1, 1, 1, 1, 1, 1])
var lan_all_ready: bool = true
var lan_ack_ms: int = 0
var lan_last_time_diff: int = -1

# Rendering nodes (PC Upgraded Pipeline)
var surround_bg: SurroundBackdrop = null
var map_sprite: Sprite2D = null
var map_shader_mat: ShaderMaterial = null
var wall_mask_tex: ImageTexture = null

var fluid_raw_vp: SubViewport = null
var fluid_raw_root: Node2D = null
var fluid_dome_vp: SubViewport = null
var fluid_dome_rect: ColorRect = null
var fluid_dome_mat: ShaderMaterial = null
var particles_mm: MultiMeshInstance2D = null
var mm_res: MultiMesh = null
var mm_capacity: int = 8192
var fluid_composite_sprite: Sprite2D = null
var fluid_composite_mat: ShaderMaterial = null
var vfx_2d: BattleVfx2D = null

# HUD nodes
var hud_layer: CanvasLayer = null
var lbl_top_info: Label = null
var lbl_timer: Label = null
var score_strip: ScoreStrip = null
var banner_panel: PanelContainer = null
var lbl_banner: Label = null
var lbl_bottom_hint: Label = null
var minimap_panel: PanelContainer = null
var minimap_ctrl: MinimapControl = null
var active_slot_bar: ActiveSlotBar = null
var card_panel: PanelContainer = null
var card_title_lbl: Label = null
var card_btn_row: HBoxContainer = null
var scoreboard_panel: PanelContainer = null
var scoreboard_box: VBoxContainer = null
var modal_overlay: Control = null
var btn_pause: Button = null
var btn_speed: Button = null
var btn_psize: Button = null
var btn_amb: Button = null
var lbl_net_delta: Label = null
var pause_banner: PanelContainer = null

func _ready() -> void:
	cfg = App.match_cfg.duplicate(true)
	mode = str(cfg.get("mode", "classic"))
	my_team = int(cfg.get("team", 0))
	spectator = bool(cfg.get("spectator", mode == "watch"))
	map_id = int(cfg.get("map_id", 1))
	time_limit = int(cfg.get("time_limit", 240))
	ai_difficulty = int(cfg.get("ai_difficulty", 1))
	operations_mode = int(cfg.get("operations_mode", 0))
	if cfg.has("alliances") and cfg["alliances"] is PackedInt32Array and cfg["alliances"].size() == 6:
		alliances = cfg["alliances"]

	var saved_ps := float(App.prefs.get("particle_scale", 1.10))
	for i in range(particle_scales.size()):
		if is_equal_approx(particle_scales[i], saved_ps):
			particle_scale_idx = i

	for _p in range(6):
		xs.append([-1, -1, -1, -1, -1])
		ys.append([-1, -1, -1, -1, -1])

	_init_native_match()
	_build_world_nodes()
	_build_hud()
	_setup_lan_hooks()
	App.audio.reset_match()

	# QA demo modes (only invoked via CLI --qa-shot=...)
	if bool(cfg.get("qa_demo_split", false)):
		split_points = [
			Vector2(map_w * 0.22, map_h * 0.72),
			Vector2(map_w * 0.76, map_h * 0.74),
			Vector2(map_w * 0.50, map_h * 0.48),
			Vector2(map_w * 0.26, map_h * 0.24),
			Vector2(map_w * 0.78, map_h * 0.26)
		]
		_apply_local_split_points()
		# Advance deterministic sim steps so armies flow/clash live across all 5 split anchors
		for _s in range(70):
			_step_local_match()
		vfx_2d.trigger_order_feedback(split_points[2], my_team, "move")
	elif bool(cfg.get("qa_demo_fx", false)):
		App.core.spawn_sandbox_item(22) # Black Hole
		for p in range(6):
			xs[p][0] = map_w / 2
			ys[p][0] = map_h / 2
		split_points = [Vector2(map_w * 0.5, map_h * 0.5)]
		_apply_local_split_points()
		for _s in range(65):
			_step_local_match()

func _exit_tree() -> void:
	if mode == "lan_host" and App.lan_host != null:
		if App.lan_host.peer_message.is_connected(_on_host_peer_msg):
			App.lan_host.peer_message.disconnect(_on_host_peer_msg)
		if App.lan_host.peer_disconnected.is_connected(_on_host_peer_left):
			App.lan_host.peer_disconnected.disconnect(_on_host_peer_left)
	if mode == "lan_client" and App.lan_client != null:
		if App.lan_client.server_message.is_connected(_on_client_server_msg):
			App.lan_client.server_message.disconnect(_on_client_server_msg)
		if App.lan_client.disconnected.is_connected(_on_client_disconnected):
			App.lan_client.disconnected.disconnect(_on_client_disconnected)

func _init_native_match() -> void:
	var core = App.core
	if core == null:
		return
	# Dual-track map grid: true 16:9 (960x540 / 1920x1080) for PC play;
	# Android 5:3 (800x480 / 1600x960) strictly preserved for cross-platform Android Wi-Fi LAN!
	use_pc_16_9 = (mode != "lan_host" and mode != "lan_client")
	core.set_pc_map_mode(use_pc_16_9)
	var seed_val := int(cfg.get("seed", 20261210))
	var dots := int(cfg.get("dots_per_team", 400))
	core.create_2d(my_team, map_id, seed_val, dots)
	core.configure_alliances(alliances)
	core.configure_operations(operations_mode)
	core.set_ai_difficulty(ai_difficulty)
	var flags := int(cfg.get("tactical_flags", GameData.DEFAULT_CLASSIC_FLAGS))
	var sb_item := int(cfg.get("sandbox_item", -1))
	if mode == "lan_host" or mode == "lan_client":
		flags = 0
	else:
		if mode != "sandbox":
			flags |= GameData.FLAG_ENDGAME_FAIR
		if spectator:
			flags &= ~GameData.FLAG_FOG
	core.configure_modes(flags, sb_item)

	var info: PackedInt32Array = core.get_map_info()
	if info.size() >= 6:
		map_w = info[0]
		map_h = info[1]
		map_id = info[3]
		map_flip = info[4]
		last_terrain_rev = info[5]

	var starts: PackedInt32Array = core.get_initial_positions()
	for p in range(6):
		for k in range(5):
			xs[p][k] = -1
			ys[p][k] = -1
		if p * 2 + 1 < starts.size():
			xs[p][0] = starts[p * 2]
			ys[p][0] = starts[p * 2 + 1]
	if not spectator and my_team >= 0 and my_team < 6 and xs[my_team][0] >= 0:
		split_points = [Vector2(xs[my_team][0], ys[my_team][0])]

	ai_runner = AiRunner.new(ai_difficulty, operations_mode)
	ai_start_delay = 6
	cam_center = Vector2(map_w * 0.5, map_h * 0.5)

	if (flags & GameData.FLAG_GENE) != 0 and not spectator and mode != "lan_host" and mode != "lan_client":
		waiting_gene_choice = true

func _build_world_nodes() -> void:
	var biome := BattleVfx2D.classify_biome(map_id)
	RenderingServer.set_default_clear_color(biome.bg)

	# 1. Seamless borderless biome surround canvas
	surround_bg = SurroundBackdrop.new()
	surround_bg.map_w = float(map_w)
	surround_bg.map_h = float(map_h)
	surround_bg.bg_col = biome.bg
	surround_bg.accent = biome.tint
	add_child(surround_bg)

	# 2. Diorama Sculpted 2D Map Sprite with live C++ wall_mask shadow/bevel/breach shader
	map_sprite = Sprite2D.new()
	map_sprite.centered = false
	map_sprite.position = Vector2.ZERO
	map_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	map_shader_mat = ShaderMaterial.new()
	map_shader_mat.shader = preload("res://pc/shaders/map_diorama_2d.gdshader")
	map_shader_mat.set_shader_parameter("map_texel", Vector2(1.0 / float(map_w), 1.0 / float(map_h)))
	map_shader_mat.set_shader_parameter("theme_tint", Vector3(biome.tint.r, biome.tint.g, biome.tint.b))
	map_shader_mat.set_shader_parameter("pre_shaded", 1.0 if use_pc_16_9 else 0.0)
	map_sprite.material = map_shader_mat
	add_child(map_sprite)
	_load_map_texture()
	_refresh_wall_mask_texture()

	# 3. GPU Offscreen Liquid Metaball Pipeline (Pass 1 Raw Fluid SubViewport -> Pass 2 Glossy Composite)
	var vp_sz := _fluid_vp_resolution()
	fluid_raw_vp = SubViewport.new()
	fluid_raw_vp.name = "FluidRawVP"
	fluid_raw_vp.disable_3d = true
	fluid_raw_vp.transparent_bg = true
	fluid_raw_vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ALWAYS
	fluid_raw_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	fluid_raw_vp.size = vp_sz
	add_child(fluid_raw_vp)

	fluid_raw_root = Node2D.new()
	fluid_raw_root.scale = Vector2(float(vp_sz.x) / float(map_w), float(vp_sz.y) / float(map_h))
	fluid_raw_vp.add_child(fluid_raw_root)

	var blob_tex := _build_metaball_blob_texture()
	var quad := QuadMesh.new()
	# Tight high-surface-tension mercury droplet radius gives scalloped metallic edges & crisp detached beads!
	quad.size = Vector2(4.75, 4.75)

	mm_res = MultiMesh.new()
	mm_res.transform_format = MultiMesh.TRANSFORM_2D
	mm_res.use_colors = true
	mm_res.mesh = quad
	mm_capacity = maxi(8192, int(cfg.get("dots_per_team", 400)) * 8)
	mm_res.instance_count = mm_capacity
	mm_res.visible_instance_count = 0

	particles_mm = MultiMeshInstance2D.new()
	particles_mm.multimesh = mm_res
	particles_mm.texture = blob_tex
	fluid_raw_root.add_child(particles_mm)

	# Pass 1.5: Ultra-lightweight 1/4-res broad convex dome heightfield for liquid-chrome interior reflections
	var dome_sz := Vector2i(maxi(160, vp_sz.x / 4), maxi(90, vp_sz.y / 4))
	fluid_dome_vp = SubViewport.new()
	fluid_dome_vp.name = "FluidDomeVP"
	fluid_dome_vp.disable_3d = true
	fluid_dome_vp.transparent_bg = false
	fluid_dome_vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ALWAYS
	fluid_dome_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	fluid_dome_vp.size = dome_sz
	add_child(fluid_dome_vp)

	fluid_dome_rect = ColorRect.new()
	fluid_dome_rect.position = Vector2.ZERO
	fluid_dome_rect.size = Vector2(dome_sz)
	fluid_dome_mat = ShaderMaterial.new()
	fluid_dome_mat.shader = preload("res://pc/shaders/fluid_2d_dome.gdshader")
	fluid_dome_mat.set_shader_parameter("raw_fluid", fluid_raw_vp.get_texture())
	fluid_dome_mat.set_shader_parameter("dome_texel", Vector2(1.0 / float(dome_sz.x), 1.0 / float(dome_sz.y)))
	fluid_dome_rect.material = fluid_dome_mat
	fluid_dome_vp.add_child(fluid_dome_rect)

	# Pass 2 Composite Sprite overlaid exactly 1:1 over the diorama map
	fluid_composite_sprite = Sprite2D.new()
	fluid_composite_sprite.centered = false
	fluid_composite_sprite.position = Vector2.ZERO
	fluid_composite_sprite.texture = fluid_raw_vp.get_texture()
	fluid_composite_sprite.scale = Vector2(float(map_w) / float(vp_sz.x), float(map_h) / float(vp_sz.y))
	fluid_composite_mat = ShaderMaterial.new()
	fluid_composite_mat.shader = preload("res://pc/shaders/fluid_2d_composite.gdshader")
	fluid_composite_mat.set_shader_parameter("raw_fluid", fluid_raw_vp.get_texture())
	fluid_composite_mat.set_shader_parameter("dome_fluid", fluid_dome_vp.get_texture())
	fluid_composite_mat.set_shader_parameter("texel_size", Vector2(1.0 / float(vp_sz.x), 1.0 / float(vp_sz.y)))
	fluid_composite_mat.set_shader_parameter("smooth_radius", 1.18 if map_w <= 1200 else 1.05)
	fluid_composite_sprite.material = fluid_composite_mat
	add_child(fluid_composite_sprite)

	# 4. Full PC VFX, 23 Vector Items, Floating King Crowns, Biome Ambience & Tactical Split Anchors
	vfx_2d = BattleVfx2D.new()
	add_child(vfx_2d)
	vfx_2d.setup(map_w, map_h, map_id)
	vfx_2d.ambient_enabled = bool(App.prefs.get("ambient_fx", true))

	# 5. Camera2D
	cam = Camera2D.new()
	cam.enabled = true
	cam.position_smoothing_enabled = false
	add_child(cam)
	_recompute_base_zoom()
	if map_w > 1200:
		zoom_factor = 1.65
		if my_team >= 0 and my_team < 6 and xs[my_team][0] >= 0:
			cam_center = Vector2(xs[my_team][0], map_h - ys[my_team][0])
	_apply_camera()
	_apply_quality_preset()

func _fluid_vp_resolution() -> Vector2i:
	var q := int(App.prefs.get("quality_preset", 2))
	if use_pc_16_9:
		if map_w > 1200:
			return Vector2i(1920, 1080) if q >= 2 else (Vector2i(1440, 810) if q == 1 else Vector2i(1120, 630))
		return Vector2i(1600, 900) if q >= 2 else (Vector2i(1280, 720) if q == 1 else Vector2i(960, 540))
	if map_w > 1200:
		return Vector2i(1600, 960) if q >= 2 else (Vector2i(1360, 816) if q == 1 else Vector2i(1040, 624))
	return Vector2i(1400, 840) if q >= 2 else (Vector2i(1120, 672) if q == 1 else Vector2i(900, 540))

func _apply_quality_preset() -> void:
	var q := int(App.prefs.get("quality_preset", 2))
	var vp_sz := _fluid_vp_resolution()
	if fluid_raw_vp != null and fluid_raw_vp.size != vp_sz:
		fluid_raw_vp.size = vp_sz
		fluid_raw_root.scale = Vector2(float(vp_sz.x) / float(map_w), float(vp_sz.y) / float(map_h))
		fluid_composite_sprite.scale = Vector2(float(map_w) / float(vp_sz.x), float(map_h) / float(vp_sz.y))
		fluid_composite_mat.set_shader_parameter("texel_size", Vector2(1.0 / float(vp_sz.x), 1.0 / float(vp_sz.y)))
		if fluid_dome_vp != null:
			var dome_sz := Vector2i(maxi(160, vp_sz.x / 4), maxi(90, vp_sz.y / 4))
			fluid_dome_vp.size = dome_sz
			if fluid_dome_rect != null:
				fluid_dome_rect.size = Vector2(dome_sz)
			if fluid_dome_mat != null:
				fluid_dome_mat.set_shader_parameter("dome_texel", Vector2(1.0 / float(dome_sz.x), 1.0 / float(dome_sz.y)))
	if map_shader_mat != null:
		map_shader_mat.set_shader_parameter("shadow_strength", 0.54 if q >= 1 else 0.36)
		map_shader_mat.set_shader_parameter("relief_strength", 1.0 if q >= 2 else (0.85 if q == 1 else 0.62))
	if vfx_2d != null:
		vfx_2d.ambient_enabled = bool(App.prefs.get("ambient_fx", true))
	if active_slot_bar != null:
		active_slot_bar.queue_redraw()
	_refresh_bottom_hint()

func _load_map_texture() -> void:
	var img: Image = null
	# For 4x large maps (50..59), stitch the 4 ultra-HD native tiles (removing 8px gutter) for 4K clarity!
	if map_id >= 50 and map_id <= 59:
		img = _try_stitch_large_tiles(map_id)
	if img == null:
		var img_path := App.resolve_map_path("%d-image.png" % map_id, use_pc_16_9)
		var cand := Image.new()
		if not img_path.is_empty() and FileAccess.file_exists(img_path) and cand.load(img_path) == OK:
			img = cand
	if img == null:
		var wall_path := App.resolve_map_path("%d-map.png" % map_id, use_pc_16_9)
		var cand := Image.new()
		if not wall_path.is_empty() and FileAccess.file_exists(wall_path) and cand.load(wall_path) == OK:
			img = cand
	if img == null:
		img = Image.create(map_w, map_h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0.08, 0.14, 0.16))

	# Exact pixel-to-wall flip parity with Map::originalWall() in map.cpp
	if (map_flip & 1) != 0:
		img.flip_x()
	if (map_flip & 2) != 0:
		img.flip_y()
	var tex := ImageTexture.create_from_image(img)
	map_sprite.texture = tex
	map_sprite.scale = Vector2(float(map_w) / maxf(1.0, float(img.get_width())), float(map_h) / maxf(1.0, float(img.get_height())))

func _try_stitch_large_tiles(id: int) -> Image:
	var tiles: Array[Image] = []
	for k in range(4):
		var p := App.resolve_map_path("%d-tile%d.png" % [id, k], use_pc_16_9)
		if p.is_empty() or not FileAccess.file_exists(p):
			return null
		var ti := Image.new()
		if ti.load(p) != OK or ti.get_width() <= 16 or ti.get_height() <= 16:
			return null
		if ti.get_format() != Image.FORMAT_RGBA8:
			ti.convert(Image.FORMAT_RGBA8)
		tiles.append(ti)
	var gutter := 8
	var tw := tiles[0].get_width() - gutter * 2
	var th := tiles[0].get_height() - gutter * 2
	var stitched := Image.create(tw * 2, th * 2, false, Image.FORMAT_RGBA8)
	for k in range(4):
		var col := k % 2
		var row := k / 2
		stitched.blit_rect(tiles[k], Rect2i(gutter, gutter, tw, th), Vector2i(col * tw, row * th))
	return stitched

func _refresh_wall_mask_texture() -> void:
	var raw: PackedByteArray = App.core.get_wall_mask_rgba()
	if raw.size() != map_w * map_h * 4:
		return
	var img := Image.create_from_data(map_w, map_h, false, Image.FORMAT_RGBA8, raw)
	if wall_mask_tex == null:
		wall_mask_tex = ImageTexture.create_from_image(img)
	else:
		wall_mask_tex.update(img)
	map_shader_mat.set_shader_parameter("wall_mask", wall_mask_tex)

func _build_metaball_blob_texture() -> ImageTexture:
	var sz := 32
	var img := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var half := (sz - 1) * 0.5
	for y in range(sz):
		for x in range(sz):
			var dx := (float(x) - half) / half
			var dy := (float(y) - half) / half
			var r := sqrt(dx * dx + dy * dy)
			if r >= 1.0:
				img.set_pixel(x, y, Color(0, 0, 0, 0))
			else:
				# Crisp bell falloff ideal for high-surface-tension liquid mercury beads & smooth chrome pooling
				var a := pow(clampf(1.0 - r * r, 0.0, 1.0), 1.48)
				img.set_pixel(x, y, Color(1.0, 1.0, 1.0, a))
	return ImageTexture.create_from_image(img)

func _build_hud() -> void:
	hud_layer = CanvasLayer.new()
	add_child(hud_layer)

	var hud_root := Control.new()
	hud_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.theme = GameData.get_theme()
	hud_layer.add_child(hud_root)

	# --- Top Frosted Tactical Glass Bar ---
	var top_panel := PanelContainer.new()
	top_panel.anchor_left = 0.0
	top_panel.anchor_right = 1.0
	top_panel.anchor_top = 0.0
	top_panel.offset_left = 12
	top_panel.offset_right = -12
	top_panel.offset_top = 8
	top_panel.offset_bottom = 52
	top_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.04, 0.10, 0.14, 0.86), Color(0.32, 0.62, 0.64, 0.72), 11, 1, 14, 6))
	hud_root.add_child(top_panel)

	var top_row := HBoxContainer.new()
	top_row.add_theme_constant_override("separation", 12)
	top_panel.add_child(top_row)

	lbl_top_info = Label.new()
	lbl_top_info.add_theme_font_override("font", GameData.get_bold_font())
	lbl_top_info.add_theme_font_size_override("font_size", 14)
	lbl_top_info.add_theme_color_override("font_color", Color(0.95, 0.99, 0.95))
	var tag := GameData.map_name(map_id)
	if mode == "sandbox": tag += " · " + GameData.t("沙盒试玩", "Sandbox")
	elif spectator: tag += " · " + GameData.t("观战", "Spectator")
	elif mode == "lan_host": tag += " · " + GameData.t("局域网房主", "LAN Host")
	elif mode == "lan_client": tag += " · " + GameData.t("局域网客机", "LAN Client")
	else: tag += " · " + GameData.ai_name(ai_difficulty) + " AI"
	lbl_top_info.text = tag
	top_row.add_child(lbl_top_info)

	score_strip = ScoreStrip.new()
	score_strip.my_team = my_team
	score_strip.spectator = spectator
	score_strip.custom_minimum_size = Vector2(240, 22)
	score_strip.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	score_strip.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	top_row.add_child(score_strip)

	lbl_timer = Label.new()
	lbl_timer.custom_minimum_size = Vector2(78, 0)
	lbl_timer.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_timer.add_theme_font_override("font", GameData.get_bold_font())
	lbl_timer.add_theme_font_size_override("font_size", 16)
	lbl_timer.add_theme_color_override("font_color", Color(1.0, 0.92, 0.62))
	lbl_timer.text = "00:00"
	top_row.add_child(lbl_timer)

	btn_psize = Button.new()
	btn_psize.text = GameData.t("液滴 %.1fx" % particle_scales[particle_scale_idx], "Fluid %.1fx" % particle_scales[particle_scale_idx])
	btn_psize.pressed.connect(_cycle_particle_scale)
	top_row.add_child(btn_psize)

	btn_amb = Button.new()
	btn_amb.text = GameData.t("氛围：开" if vfx_2d.ambient_enabled else "氛围：关", "Ambience: On" if vfx_2d.ambient_enabled else "Ambience: Off")
	btn_amb.pressed.connect(func() -> void:
		vfx_2d.ambient_enabled = not vfx_2d.ambient_enabled
		App.prefs["ambient_fx"] = vfx_2d.ambient_enabled
		App.save_prefs()
		btn_amb.text = GameData.t("氛围：开" if vfx_2d.ambient_enabled else "氛围：关", "Ambience: On" if vfx_2d.ambient_enabled else "Ambience: Off")
	)
	top_row.add_child(btn_amb)

	if mode != "lan_host" and mode != "lan_client":
		btn_speed = Button.new()
		btn_speed.text = "1x"
		btn_speed.tooltip_text = GameData.t("调节倍速 ([ / ])", "Game speed ([ / ])")
		btn_speed.pressed.connect(func() -> void: _step_speed(1))
		top_row.add_child(btn_speed)

	lbl_net_delta = Label.new()
	lbl_net_delta.visible = false
	lbl_net_delta.add_theme_font_override("font", GameData.get_bold_font())
	lbl_net_delta.add_theme_font_size_override("font_size", 13)
	top_row.add_child(lbl_net_delta)

	if mode != "lan_host" and mode != "lan_client":
		btn_pause = Button.new()
		btn_pause.text = GameData.t("暂停 (P)", "Pause (P)")
		btn_pause.pressed.connect(_toggle_pause)
		top_row.add_child(btn_pause)

	var btn_menu := Button.new()
	btn_menu.text = GameData.t("菜单 (Esc)", "Menu (Esc)")
	btn_menu.pressed.connect(_show_pause_menu)
	top_row.add_child(btn_menu)

	# --- Luminous Tactical Event Banner ---
	banner_panel = PanelContainer.new()
	banner_panel.anchor_left = 0.24
	banner_panel.anchor_right = 0.76
	banner_panel.anchor_top = 0.0
	banner_panel.offset_top = 60
	banner_panel.offset_bottom = 98
	banner_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	banner_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.06, 0.14, 0.19, 0.88), Color(1.0, 0.88, 0.48, 0.88), 16, 1, 18, 6))
	banner_panel.visible = false
	hud_root.add_child(banner_panel)

	lbl_banner = Label.new()
	lbl_banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_banner.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl_banner.add_theme_font_override("font", GameData.get_bold_font())
	lbl_banner.add_theme_font_size_override("font_size", 15)
	lbl_banner.add_theme_color_override("font_color", Color(1.0, 0.94, 0.64))
	banner_panel.add_child(lbl_banner)

	# --- Non-blocking Tactical Pause Banner ---
	pause_banner = PanelContainer.new()
	pause_banner.anchor_left = 0.28
	pause_banner.anchor_right = 0.72
	pause_banner.anchor_top = 0.0
	pause_banner.offset_top = 60
	pause_banner.offset_bottom = 92
	pause_banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pause_banner.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.20, 0.14, 0.06, 0.90), Color(1.0, 0.84, 0.36, 0.95), 14, 2, 16, 4))
	pause_banner.visible = false
	hud_root.add_child(pause_banner)
	var lbl_pb := Label.new()
	lbl_pb.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_pb.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl_pb.add_theme_font_override("font", GameData.get_bold_font())
	lbl_pb.add_theme_font_size_override("font_size", 14)
	lbl_pb.add_theme_color_override("font_color", Color(1.0, 0.94, 0.70))
	lbl_pb.text = GameData.t("战术暂停 · 可落旗布阵与切换阵型（按 P 继续）", "TACTICAL PAUSE · Place flags & formations (press P to resume)")
	pause_banner.add_child(lbl_pb)

	# --- Bottom-Left RTS Minimap (16:9 proportions; Left=Jump, Right=Direct Order!) ---
	minimap_panel = PanelContainer.new()
	minimap_panel.anchor_left = 0.0
	minimap_panel.anchor_top = 1.0
	minimap_panel.anchor_bottom = 1.0
	minimap_panel.offset_left = 16
	minimap_panel.offset_top = -170
	minimap_panel.offset_right = 282
	minimap_panel.offset_bottom = -16
	minimap_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.04, 0.09, 0.13, 0.92), Color(0.38, 0.70, 0.66, 0.85), 11, 2, 5, 5))
	minimap_panel.visible = (map_w > 1200)
	hud_root.add_child(minimap_panel)

	minimap_ctrl = MinimapControl.new()
	minimap_ctrl.owner_battle = self
	minimap_ctrl.clip_contents = true
	minimap_ctrl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	minimap_ctrl.size_flags_vertical = Control.SIZE_EXPAND_FILL
	minimap_panel.add_child(minimap_ctrl)

	# --- Bottom-Right PC Tactical 4-Slot Active Item Bar (replaces cramped buttons!) ---
	if not spectator:
		active_slot_bar = ActiveSlotBar.new()
		active_slot_bar.anchor_left = 1.0
		active_slot_bar.anchor_right = 1.0
		active_slot_bar.anchor_top = 1.0
		active_slot_bar.anchor_bottom = 1.0
		active_slot_bar.offset_left = -(ActiveSlotBar.SLOT_W * 4.0 + ActiveSlotBar.SLOT_GAP * 3.0) - 18.0
		active_slot_bar.offset_right = -18.0
		active_slot_bar.offset_top = -ActiveSlotBar.SLOT_H - 16.0
		active_slot_bar.offset_bottom = -16.0
		active_slot_bar.slot_activated.connect(_activate_slot)
		hud_root.add_child(active_slot_bar)

	# --- Pending Card Selector (Blink Gate / Friend Time) ---
	card_panel = PanelContainer.new()
	card_panel.anchor_left = 0.5
	card_panel.anchor_right = 0.5
	card_panel.anchor_top = 1.0
	card_panel.anchor_bottom = 1.0
	card_panel.offset_left = -230
	card_panel.offset_right = 230
	card_panel.offset_top = -164
	card_panel.offset_bottom = -82
	card_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.08, 0.18, 0.24, 0.94), Color(0.85, 0.72, 1.0, 0.9), 12, 2, 14, 8))
	card_panel.visible = false
	hud_root.add_child(card_panel)

	var card_v := VBoxContainer.new()
	card_v.add_theme_constant_override("separation", 6)
	card_panel.add_child(card_v)
	card_title_lbl = Label.new()
	card_title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	card_title_lbl.add_theme_font_size_override("font_size", 14)
	card_v.add_child(card_title_lbl)
	card_btn_row = HBoxContainer.new()
	card_btn_row.alignment = BoxContainer.ALIGNMENT_CENTER
	card_btn_row.add_theme_constant_override("separation", 6)
	card_v.add_child(card_btn_row)

	# --- Bottom Control Hint Pill ---
	var hint_pill := PanelContainer.new()
	hint_pill.anchor_left = 0.18
	hint_pill.anchor_right = 0.68
	hint_pill.anchor_top = 1.0
	hint_pill.anchor_bottom = 1.0
	hint_pill.offset_top = -42
	hint_pill.offset_bottom = -12
	hint_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hint_pill.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.04, 0.10, 0.14, 0.80), Color(0.30, 0.56, 0.58, 0.58), 15, 1, 14, 4))
	hud_root.add_child(hint_pill)

	lbl_bottom_hint = Label.new()
	lbl_bottom_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_bottom_hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl_bottom_hint.add_theme_font_size_override("font_size", 13)
	lbl_bottom_hint.add_theme_color_override("font_color", Color(0.92, 0.97, 0.95))
	hint_pill.add_child(lbl_bottom_hint)
	_refresh_bottom_hint()

	# --- Quick Formation Bar (for mouse-only players & pause ordering) ---
	if not spectator:
		var form_bar := HBoxContainer.new()
		form_bar.anchor_left = 0.5
		form_bar.anchor_right = 0.5
		form_bar.anchor_top = 1.0
		form_bar.anchor_bottom = 1.0
		form_bar.offset_left = -210
		form_bar.offset_right = 120
		form_bar.offset_top = -74
		form_bar.offset_bottom = -46
		form_bar.alignment = BoxContainer.ALIGNMENT_CENTER
		form_bar.add_theme_constant_override("separation", 6)
		hud_root.add_child(form_bar)
		var f_specs := [
			[GameData.t("合兵", "Merge"), 0],
			[GameData.t("钳形 2", "Pincer 2"), 1],
			[GameData.t("凹阵 3", "Arc 3"), 2],
			[GameData.t("围剿 5", "Ring 5"), 3]
		]
		for fs in f_specs:
			var fb := Button.new()
			fb.text = fs[0]
			fb.add_theme_font_size_override("font_size", 12)
			var fk: int = fs[1]
			fb.pressed.connect(func() -> void: _apply_preset_formation(fk, false))
			form_bar.add_child(fb)

	# --- Sandbox Spawner Dock (with crisp vector SVG icons!) ---
	if mode == "sandbox":
		var sb_panel := PanelContainer.new()
		sb_panel.anchor_left = 1.0
		sb_panel.anchor_right = 1.0
		sb_panel.anchor_top = 0.0
		sb_panel.anchor_bottom = 1.0
		sb_panel.offset_left = -224
		sb_panel.offset_right = -14
		sb_panel.offset_top = 60
		sb_panel.offset_bottom = -112
		sb_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.05, 0.12, 0.16, 0.90), Color(0.36, 0.68, 0.64, 0.82), 12, 1, 8, 8))
		hud_root.add_child(sb_panel)

		var sb_v := VBoxContainer.new()
		sb_v.add_theme_constant_override("separation", 6)
		sb_panel.add_child(sb_v)
		var sb_t := Label.new()
		sb_t.text = GameData.t("沙盒无限召唤道具", "Sandbox Item Spawner")
		sb_t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		sb_t.add_theme_font_override("font", GameData.get_bold_font())
		sb_t.add_theme_color_override("font_color", Color(1.0, 0.92, 0.62))
		sb_v.add_child(sb_t)

		var sb_scroll := ScrollContainer.new()
		sb_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
		sb_v.add_child(sb_scroll)
		var sb_list := VBoxContainer.new()
		sb_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sb_list.add_theme_constant_override("separation", 4)
		sb_scroll.add_child(sb_list)
		for k in range(GameData.ITEM_NAMES_ZH.size()):
			var btn := Button.new()
			btn.text = " %02d · %s" % [k + 1, GameData.item_name(k)]
			btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
			btn.add_theme_font_size_override("font_size", 12)
			if k < vfx_2d.tex_items.size() and vfx_2d.tex_items[k] != null:
				btn.icon = vfx_2d.tex_items[k]
				btn.expand_icon = true
			var kk := k
			btn.pressed.connect(func() -> void:
				if App.core != null and App.core.spawn_sandbox_item(kk):
					_show_banner(GameData.t("已在战场召唤：%s" % GameData.item_name(kk), "Spawned: %s" % GameData.item_name(kk)))
			)
			sb_list.add_child(btn)

	# --- Tab-Hold Live Tactical Scoreboard Overlay ---
	scoreboard_panel = PanelContainer.new()
	scoreboard_panel.anchor_left = 0.24
	scoreboard_panel.anchor_right = 0.76
	scoreboard_panel.anchor_top = 0.16
	scoreboard_panel.anchor_bottom = 0.76
	scoreboard_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	scoreboard_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.04, 0.10, 0.14, 0.92), Color(0.42, 0.78, 0.74, 0.85), 14, 2, 20, 16))
	scoreboard_panel.visible = false
	hud_root.add_child(scoreboard_panel)

	scoreboard_box = VBoxContainer.new()
	scoreboard_box.add_theme_constant_override("separation", 8)
	scoreboard_panel.add_child(scoreboard_box)

	modal_overlay = Control.new()
	modal_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	modal_overlay.visible = false
	hud_root.add_child(modal_overlay)

	if waiting_gene_choice:
		call_deferred("_show_gene_picker")

# ============================================================================
# LAN Synchronization Setup (Unchanged Wire Protocol Parity with Android 2.15)
# ============================================================================
func _setup_lan_hooks() -> void:
	if mode == "lan_host" and App.lan_host != null:
		lan_step = 0
		lan_history.clear()
		lan_ready_teams = PackedInt32Array([1, 1, 1, 1, 1, 1])
		for t in range(6):
			if App.lan_host.teams[t] > 0:
				lan_ready_teams[t] = 0
		lan_all_ready = _check_all_ready()
		App.lan_host.peer_message.connect(_on_host_peer_msg)
		App.lan_host.peer_disconnected.connect(_on_host_peer_left)
	elif mode == "lan_client" and App.lan_client != null:
		lan_step = -1
		lan_client_inbox.clear()
		App.lan_client.server_message.connect(_on_client_server_msg)
		App.lan_client.disconnected.connect(_on_client_disconnected)
		App.lan_client.send(PackedInt32Array([LanProtocol.CLIENT_READY, 0]))

func _check_all_ready() -> bool:
	for i in range(6):
		if lan_ready_teams[i] == 0:
			return false
	return true

func _on_host_peer_msg(pid: int, args: PackedInt32Array) -> void:
	if args.size() < 2 or App.lan_host == null:
		return
	var cmd := args[0]
	var t := App.lan_host.team_of_peer(pid)
	if cmd == LanProtocol.CLIENT_READY:
		if t >= 0 and t < 6:
			lan_ready_teams[t] = 1
			lan_all_ready = _check_all_ready()
	elif cmd == LanProtocol.PLAYER_POSITION_DATA and args.size() == 11:
		if t >= 0 and t < 6:
			for i in range(5):
				xs[t][i] = args[1 + i]
				ys[t][i] = args[6 + i]
	elif cmd == LanProtocol.RESEND_STEPS:
		var first := args[1]
		var last := lan_step - 1
		if first >= 0 and first <= last and (last - first) < lan_history.size():
			for s in range(first, last + 1):
				var idx := lan_history.size() - 1 - (last - s)
				if idx >= 0 and idx < lan_history.size():
					var pkt := PackedInt32Array()
					pkt.resize(63)
					pkt[0] = LanProtocol.STEP_GAME
					pkt[1] = LanProtocol.FAST_STEP
					pkt[2] = s
					var snap: PackedInt32Array = lan_history[idx]
					for k in range(60):
						pkt[3 + k] = snap[k]
					App.lan_host.send_to_one(pid, pkt)

func _on_host_peer_left(pid: int) -> void:
	for i in range(6):
		if lan_ready_teams[i] == 0 and (App.lan_host == null or App.lan_host.teams[i] <= 0):
			lan_ready_teams[i] = 1
	lan_all_ready = _check_all_ready()
	_show_banner(GameData.t("玩家 #%d 已断开连接，已由 AI 接管" % pid, "Peer #%d disconnected; AI took over" % pid))

func _on_client_server_msg(args: PackedInt32Array) -> void:
	if not args.is_empty():
		lan_client_inbox.append(args)

func _on_client_disconnected(reason: String) -> void:
	if not game_finished:
		game_finished = true
		_show_result_modal(GameData.t("与房主断开连接", "Disconnected from host"), reason)

func _send_client_targets() -> void:
	if mode != "lan_client" or App.lan_client == null or my_team < 0 or my_team >= 6:
		return
	var pkt := PackedInt32Array()
	pkt.resize(11)
	pkt[0] = LanProtocol.PLAYER_POSITION_DATA
	for i in range(5):
		pkt[1 + i] = xs[my_team][i]
		pkt[6 + i] = ys[my_team][i]
	App.lan_client.send(pkt)

# ============================================================================
# Main Simulation & Upgraded GPU Rendering Loop
# ============================================================================
func _process(delta: float) -> void:
	if App.core == null or not App.core.has_game():
		return

	if mode == "lan_host" and App.lan_host != null:
		App.lan_host.poll()
	elif mode == "lan_client" and App.lan_client != null:
		App.lan_client.poll()
		var now := Time.get_ticks_msec()
		if now - lan_ack_ms >= 60:
			lan_ack_ms = now
			App.lan_client.send(PackedInt32Array([LanProtocol.CLIENT_CURRENT_GAMESTEP, lan_step]))

	_process_camera_keys(delta)

	if not paused and not waiting_gene_choice and not game_finished:
		_visual_time += delta
		if mode == "lan_client":
			_process_lan_client_inbox()
		elif mode == "lan_host":
			if not lan_all_ready:
				App.lan_host.send_to_all(PackedInt32Array([LanProtocol.CLIENT_READY_QUERY, 0]))
			else:
				sim_accum += minf(delta, 0.12)
				while sim_accum >= STEP_INTERVAL and not game_finished:
					sim_accum -= STEP_INTERVAL
					_step_lan_host()
		else:
			# Fine 142.8 Hz 1-substep simulation eliminates 14 FPS PPT jumping completely while keeping identical game speed!
			sim_accum += minf(delta, 0.08) * sim_speed_mult
			var substeps_run := 0
			var max_substeps := int(ceil(14.0 * maxf(1.0, sim_speed_mult)))
			while sim_accum >= SUBSTEP_INTERVAL and substeps_run < max_substeps and not game_finished:
				sim_accum -= SUBSTEP_INTERVAL
				_step_local_substep()
				substeps_run += 1

		# QA FX showcase: trigger visual shockwaves & active Black Hole shader live check
		if bool(cfg.get("qa_demo_fx", false)) and not _qa_fx_triggered and _visual_time >= 0.40:
			_qa_fx_triggered = true
			vfx_2d.emit_ring(Vector2(map_w * 0.5, map_h * 0.5), 240.0, Color(0.45, 0.88, 1.0, 0.88), 1.6, BattleVfx2D.T_FROST, 5.0)
			vfx_2d.emit_ring(Vector2(map_w * 0.34, map_h * 0.44), 130.0, Color(1.0, 0.38, 0.46, 0.90), 1.4, BattleVfx2D.T_RIPPLE, 4.5)
			vfx_2d.emit_burst(Vector2(map_w * 0.5, map_h * 0.5), Color(0.84, 0.56, 1.0), 36, 125.0, 1.4, 4.5)

	_update_visuals_and_hud(delta)

func _step_local_substep() -> void:
	var core = App.core
	for p in range(6):
		var arr := PackedInt32Array([xs[p][0], xs[p][1], xs[p][2], xs[p][3], xs[p][4], ys[p][0], ys[p][1], ys[p][2], ys[p][3], ys[p][4]])
		core.set_player_targets(p, arr)
	core.step_dots(1)
	local_substep_mod += 1
	if local_substep_mod >= 10:
		local_substep_mod = 0
		var play_ms: int = core.get_play_time_ms()
		var time_sec := play_ms / 1000
		core.set_time_sidebar(clampf(float(time_sec) / maxf(1.0, float(time_limit)), 0.0, 1.0))

		if play_ms > 0 and ai_start_delay <= 0:
			var ai_mask := 0x3F if spectator else (0x3F & ~(1 << my_team))
			ai_runner.update(core, xs, ys, ai_mask)
		else:
			ai_start_delay -= 1

		_check_rewind_and_victory(time_sec)

func _step_local_match() -> void:
	var core = App.core
	for p in range(6):
		var arr := PackedInt32Array([xs[p][0], xs[p][1], xs[p][2], xs[p][3], xs[p][4], ys[p][0], ys[p][1], ys[p][2], ys[p][3], ys[p][4]])
		core.set_player_targets(p, arr)
	core.step_dots(10)

	var play_ms: int = core.get_play_time_ms()
	var time_sec := play_ms / 1000
	core.set_time_sidebar(clampf(float(time_sec) / maxf(1.0, float(time_limit)), 0.0, 1.0))

	if play_ms > 0 and ai_start_delay <= 0:
		var ai_mask := 0x3F if spectator else (0x3F & ~(1 << my_team))
		ai_runner.update(core, xs, ys, ai_mask)
	else:
		ai_start_delay -= 1

	_check_rewind_and_victory(time_sec)

func _step_lan_host() -> void:
	var core = App.core
	var hist_row := PackedInt32Array()
	hist_row.resize(60)
	var off := 0
	for p in range(6):
		for k in range(5):
			hist_row[off] = xs[p][k]
			hist_row[off + 1] = ys[p][k]
			off += 2
	lan_history.append(hist_row)
	if lan_history.size() > 240:
		lan_history.pop_front()

	var pkt := PackedInt32Array()
	pkt.resize(63)
	pkt[0] = LanProtocol.STEP_GAME
	pkt[1] = LanProtocol.REGULATED_STEP
	pkt[2] = lan_step
	for k in range(60):
		pkt[3 + k] = hist_row[k]
	App.lan_host.send_to_all(pkt)

	for p in range(6):
		var arr := PackedInt32Array([xs[p][0], xs[p][1], xs[p][2], xs[p][3], xs[p][4], ys[p][0], ys[p][1], ys[p][2], ys[p][3], ys[p][4]])
		core.set_player_targets(p, arr)
	core.step_dots(10)
	lan_step += 1

	var play_ms: int = core.get_play_time_ms()
	var time_sec := play_ms / 1000
	if time_sec != lan_last_time_diff:
		lan_last_time_diff = time_sec
		App.lan_host.send_to_all(PackedInt32Array([LanProtocol.TIME_DIFF, time_sec]))
	core.set_time_sidebar(clampf(float(time_sec) / maxf(1.0, float(time_limit)), 0.0, 1.0))

	if play_ms > 0 and ai_start_delay <= 0:
		var ai_mask := 0
		for p in range(6):
			if App.lan_host.teams[p] == -1:
				ai_mask |= (1 << p)
		ai_runner.update(core, xs, ys, ai_mask)
	else:
		ai_start_delay -= 1

	_check_rewind_and_victory(time_sec)

func _process_lan_client_inbox() -> void:
	var core = App.core
	var processed := 0
	while not lan_client_inbox.is_empty() and processed < 4 and not game_finished:
		var args: PackedInt32Array = lan_client_inbox.pop_front()
		var cmd := args[0]
		if cmd == LanProtocol.STEP_GAME and args.size() == 63:
			var step_num := args[2]
			if step_num == lan_step + 1:
				var off := 3
				for p in range(6):
					var arr := PackedInt32Array()
					arr.resize(10)
					for k in range(5):
						arr[k] = args[off]
						arr[5 + k] = args[off + 1]
						off += 2
					core.set_player_targets(p, arr)
				core.step_dots(10)
				lan_step = step_num
				_check_rewind_and_victory(core.get_play_time_ms() / 1000)
				processed += 1
			elif step_num > lan_step + 1:
				App.lan_client.send(PackedInt32Array([LanProtocol.RESEND_STEPS, lan_step + 1]))
		elif cmd == LanProtocol.CLIENT_READY_QUERY:
			App.lan_client.send(PackedInt32Array([LanProtocol.CLIENT_READY, 0]))
		elif cmd == LanProtocol.TIME_DIFF and args.size() >= 2:
			core.set_time_sidebar(clampf(float(args[1]) / maxf(1.0, float(time_limit)), 0.0, 1.0))
		elif cmd == LanProtocol.OUT_OF_TIME and args.size() >= 2:
			game_finished = true
			_finish_with_winner(args[1], true)
		elif cmd == LanProtocol.KILL_GAME or cmd == LanProtocol.BACK_TO_MENU:
			game_finished = true
			App.open_lan_lobby()
			return

func _check_rewind_and_victory(time_sec: int) -> void:
	var core = App.core
	var item_s: PackedInt32Array = core.get_item_snapshot()
	if item_s.size() >= 209 and item_s[146] != last_item_epoch:
		last_item_epoch = item_s[146]
		last_fog_ver = -1
		lost_match = false
		ai_start_delay = 6
		ai_runner.reset()
		var starts: PackedInt32Array = core.get_initial_positions()
		for p in range(6):
			for k in range(5):
				xs[p][k] = -1
				ys[p][k] = -1
			if p * 2 + 1 < starts.size():
				xs[p][0] = starts[p * 2]
				ys[p][0] = starts[p * 2 + 1]
		if not spectator and my_team >= 0 and my_team < 6:
			split_points = [Vector2(xs[my_team][0], ys[my_team][0])]
		_show_banner(GameData.t("时间回溯触发！全员重置开局阵型", "Time Rewind! Opening positions restored"))
		App.audio.play("rewind", 300, -4.0)

	if mode == "sandbox":
		return
	var total_dots: int = core.get_total_particles()
	if total_dots == 0:
		game_finished = true
		_show_result_modal(GameData.t("全场粒子归零 · 平局", "All Particles Lost · Draw"), "")
		return
	if core.is_black_hole_active():
		return

	if operations_mode == 1:
		var op_win: int = core.get_operation_winner()
		if op_win >= 0:
			game_finished = true
			_finish_with_winner(op_win, false)
			return

	for t in range(6):
		var a_score: int = core.get_alliance_score(t)
		if a_score == total_dots and a_score > 0:
			game_finished = true
			_finish_with_winner(t, false)
			return

	if mode != "lan_client" and time_sec >= time_limit:
		var best_t := 0
		var best_s := -1
		for t in range(6):
			var sc: int = core.get_alliance_score(t)
			if sc > best_s:
				best_s = sc
				best_t = t
		if mode == "lan_host" and App.lan_host != null:
			App.lan_host.send_to_all(PackedInt32Array([LanProtocol.OUT_OF_TIME, best_t]))
		game_finished = true
		_finish_with_winner(best_t, true)
		return

	if not spectator and not lost_match and core.get_alliance_score(my_team) == 0:
		lost_match = true
		_show_banner(GameData.t("你的军团已阵亡，正在观战剩余战局…", "Your army fell — spectating remaining match..."))

func _finish_with_winner(win_team: int, by_timeout: bool) -> void:
	var allied_win: bool = (not spectator) and App.core.are_allied(win_team, my_team)
	var title := ""
	if by_timeout:
		title = GameData.t("时间到 · 你获胜了！", "Time Up · You Win!") if allied_win else GameData.t("时间到 · %s获胜！" % GameData.team_name(win_team), "Time Up · %s Wins!" % GameData.team_name(win_team))
	else:
		title = GameData.t("胜利！你的军团统治了战场！", "Victory! You Dominated the Arena!") if allied_win else GameData.t("%s获得本局胜利！" % GameData.team_name(win_team), "%s Wins the Match!" % GameData.team_name(win_team))
	_show_result_modal(title, _build_score_summary())

func _build_score_summary() -> String:
	var scores: PackedInt32Array = App.core.get_team_scores()
	var order: Array[int] = [0, 1, 2, 3, 4, 5]
	order.sort_custom(func(a: int, b: int) -> bool: return scores[a] > scores[b])
	var lines: PackedStringArray = []
	for rank in range(order.size()):
		var t := order[rank]
		var tag := GameData.t("（你）", " (You)") if (not spectator and t == my_team) else ""
		lines.append("%d. %s%s — %d %s" % [rank + 1, GameData.team_name(t), tag, scores[t], GameData.t("颗粒子", "units")])
	return "\n".join(lines)

# ============================================================================
# Visuals & HUD Update
# ============================================================================
func _update_visuals_and_hud(delta: float) -> void:
	var core = App.core
	# 1. GPU Fluid Pass 1 MultiMesh upload
	var total_dots: int = core.get_total_particles()
	if total_dots > mm_capacity:
		mm_capacity = maxi(8192, int(pow(2.0, ceil(log(float(total_dots)) / log(2.0)))))
		mm_res.instance_count = mm_capacity
	var dot_scale := particle_scales[particle_scale_idx] * (1.18 if map_w > 800 else 1.0)
	var live_dt := 0.0 if (paused or waiting_gene_choice or game_finished) else delta
	var pbuf: PackedFloat32Array = core.get_2d_particles_buffer_live(my_team, spectator or lost_match, dot_scale, mm_capacity, live_dt)
	var vis_dots: int = core.get_last_visible_dots()
	if pbuf.size() == mm_capacity * 12:
		mm_res.buffer = pbuf
		mm_res.visible_instance_count = vis_dots
	else:
		mm_res.visible_instance_count = 0

	# Drive shader clocks smoothly
	map_shader_mat.set_shader_parameter("sim_time", _visual_time)
	fluid_composite_mat.set_shader_parameter("sim_time", _visual_time)

	# 2. Live wall mask & Stone Eater debris sparks when terrain changes
	var minfo: PackedInt32Array = core.get_map_info()
	if minfo.size() >= 6 and minfo[5] != last_terrain_rev:
		last_terrain_rev = minfo[5]
		_refresh_wall_mask_texture()
		vfx_2d.trigger_excavation_sparks(core.get_map_openings())

	# 3. Snapshots & Audio (minimap throttled to 20 Hz for locked high FPS!)
	snap_scores = core.get_team_scores()
	snap_items = core.get_item_snapshot()
	snap_ops = core.get_operations_snapshot(my_team, spectator)
	snap_modes = core.get_modes_snapshot()
	_mini_accum += delta
	if snap_mini.is_empty() or _mini_accum >= 0.050:
		_mini_accum = 0.0
		snap_mini = core.get_minimap_snapshot(spectator or lost_match)
	var fog_enabled: bool = (not spectator) and (not lost_match) and snap_modes.size() >= 2 and snap_modes[0] == 0x4c574d31 and (snap_modes[1] & GameData.FLAG_FOG) != 0
	if fog_enabled:
		_fog_accum += delta
		if last_fog_ver < 0 or _fog_accum >= 0.075:
			_fog_accum = 0.0
			var fb: PackedByteArray = core.godot_fog(last_fog_ver)
			if fb.size() >= 4 + 128 * 80:
				last_fog_ver = int(fb[0]) | (int(fb[1]) << 8) | (int(fb[2]) << 16) | (int(fb[3]) << 24)
				fog_raw = fb.slice(4, 4 + 128 * 80)
				var rgba := PackedByteArray()
				rgba.resize(128 * 80 * 4)
				for r in range(80):
					var sy := 79 - r
					for c0 in range(128):
						var v := int(fog_raw[sy * 128 + c0])
						var a := 0 if v >= 245 else mini(234, int(round(float(255 - v) * 0.94)))
						var dst := (r * 128 + c0) * 4
						rgba[dst + 0] = 10
						rgba[dst + 1] = 21
						rgba[dst + 2] = 29
						rgba[dst + 3] = a
				var fimg := Image.create_from_data(128, 80, false, Image.FORMAT_RGBA8, rgba)
				if fog_tex == null:
					fog_tex = ImageTexture.create_from_image(fimg)
				else:
					fog_tex.update(fimg)
	vfx_2d.fog_active = fog_enabled
	vfx_2d.fog_tex = fog_tex if fog_enabled else null
	vfx_2d.fog_raw = fog_raw if fog_enabled else PackedByteArray()
	sim_elapsed_ms = core.get_play_time_ms()
	App.audio.consume_audio_snapshot(core.get_audio_snapshot(my_team, spectator))

	_parse_hud_snapshots()

	# 4. Feed VFX layer & step dynamic particles/clashes
	vfx_2d.snap_items = snap_items
	vfx_2d.snap_ops = snap_ops
	vfx_2d.snap_modes = snap_modes
	vfx_2d.operations_mode = operations_mode
	vfx_2d.my_team = my_team
	vfx_2d.spectator = spectator
	vfx_2d.lost_match = lost_match
	vfx_2d.split_points = split_points
	vfx_2d.zoom_factor = zoom_factor
	var bh_on: bool = core.is_black_hole_active() or (bool(cfg.get("qa_demo_fx", false)) and _qa_fx_triggered)
	vfx_2d.black_hole_active = bh_on
	vfx_2d.hole_age_ms = (sim_elapsed_ms - hole_start_ms) if core.is_black_hole_active() else 2800
	vfx_2d.gravity_lines = core.get_2d_gravity_lines(my_team, spectator or lost_match) if core.is_black_hole_active() else PackedFloat32Array()
	vfx_2d.step_vfx(0.0 if paused else delta, core)

	# 5. Update HUD bars
	score_strip.scores = snap_scores
	score_strip.queue_redraw()
	var remain := maxi(0, time_limit - sim_elapsed_ms / 1000)
	if time_limit >= 1000000:
		lbl_timer.text = "%02d:%02d" % [(sim_elapsed_ms / 1000) / 60, (sim_elapsed_ms / 1000) % 60]
	else:
		lbl_timer.text = "%02d:%02d" % [remain / 60, remain % 60]

	if banner_until_ms > 0 and Time.get_ticks_msec() < banner_until_ms:
		lbl_banner.text = banner_text
		banner_panel.visible = true
	else:
		banner_panel.visible = false
	if pause_banner != null:
		pause_banner.visible = paused and (not banner_panel.visible) and (modal_overlay == null or not modal_overlay.visible) and not waiting_gene_choice and not game_finished

	minimap_panel.visible = (map_w > 800) or (zoom_factor > 1.05) or (pending_card_kind == 3)
	if minimap_panel.visible:
		minimap_ctrl.queue_redraw()

func _parse_hud_snapshots() -> void:
	if snap_ops.size() >= 14:
		var sites_n := snap_ops[5]
		var pos := 7 + 6 + sites_n * 8
		for t in range(6):
			if pos + 4 > snap_ops.size():
				break
			if t == my_team:
				ops_generation = snap_ops[pos + 3]
			pos += 4
			for _g in range(3):
				if pos + 8 > snap_ops.size():
					break
				pos += 8 + snap_ops[pos + 7] * 2

	if snap_items.size() >= 209:
		if not spectator and my_team >= 0 and my_team < 6:
			var a := 147 + my_team * 10
			var p_kind := snap_items[a]
			var p_nonce := snap_items[a + 1]
			if p_kind != pending_card_kind or p_nonce != pending_card_nonce:
				pending_card_kind = p_kind
				pending_card_nonce = p_nonce
				aiming_teleport = (p_kind == 3)
				_rebuild_pending_card_ui()

		for b in range(snap_items.size() - 3, 208, -1):
			if snap_items[b] != ACTIVE_MARKER:
				continue
			var teams_n := snap_items[b + 2]
			var footer := b + 3 + teams_n * 10
			if teams_n >= 2 and teams_n <= 10 and my_team >= 0 and my_team < teams_n and footer + 8 < snap_items.size() and snap_items[footer] == HOLE_FACTS:
				var stime := snap_items[b + 1]
				var at := b + 3 + my_team * 10
				slot_counts[0] = snap_items[at]
				slot_counts[1] = snap_items[at + 1]
				slot_cooldowns[0] = maxi(0, snap_items[at + 2] - stime)
				slot_cooldowns[1] = maxi(0, snap_items[at + 3] - stime)
				player_frozen_ms = maxi(0, snap_items[at + 4] - stime)
				slot_counts[2] = snap_items[at + 8]
				hole_start_ms = snap_items[footer + 1]
				hole_until_ms = snap_items[footer + 2]
				slot_cooldowns[2] = maxi(0, hole_until_ms - stime)
				var evap_blk := footer + 9
				if evap_blk + teams_n * 2 < snap_items.size() and snap_items[evap_blk] == EVAP_MARKER:
					slot_counts[3] = snap_items[evap_blk + 1 + my_team * 2]
					slot_cooldowns[3] = maxi(0, snap_items[evap_blk + 2 + my_team * 2] - stime)
				else:
					slot_counts[3] = snap_items[footer + 7]
					slot_cooldowns[3] = maxi(0, snap_items[footer + 8] - stime)
				if active_slot_bar != null:
					active_slot_bar.update_state(slot_counts, slot_cooldowns, player_frozen_ms)
				break

	if snap_modes.size() >= 20 and snap_modes[0] == 0x4c574d31:
		var ev_serial := snap_modes[12]
		if ev_serial > 0 and ev_serial != last_king_event:
			last_king_event = ev_serial
			var loser := snap_modes[13]
			var winner := snap_modes[14]
			var kx := float(snap_modes[15])
			var ky := float(map_h - snap_modes[16])
			var flipped := snap_modes[17]
			vfx_2d.trigger_king_slain(Vector2(kx, ky), winner)
			_show_banner(GameData.t(
				"王核斩首！%s 击败 %s 王核，瞬间收编 %d 颗粒子！" % [GameData.team_name(winner), GameData.team_name(loser), flipped],
				"King Slain! %s captured %s's King (+%d troops)!" % [GameData.team_name(winner), GameData.team_name(loser), flipped]
			), 4200)
			App.audio.play("capture", 200, -3.0)
		var tc := snap_modes[2]
		var tail := 20 + tc * 6
		if snap_modes.size() >= tail + 12 and snap_modes[tail] == GameData.TELEMETRY_MAGIC:
			var f_ser := snap_modes[tail + 1]
			if f_ser > 0 and f_ser != last_flank_event:
				last_flank_event = f_ser
				vfx_2d.trigger_flank_burst(Vector2(float(snap_modes[tail + 3]), float(snap_modes[tail + 4])), snap_modes[tail + 6])
			var nd := snap_modes[tail + 7]
			if lbl_net_delta != null:
				if (not spectator) and abs(nd) >= 3:
					lbl_net_delta.visible = true
					lbl_net_delta.text = GameData.t("3秒 %+d" % nd, "3s %+d" % nd)
					lbl_net_delta.add_theme_color_override("font_color", Color(0.47, 0.94, 0.66) if nd > 0 else Color(1.0, 0.54, 0.48))
				else:
					lbl_net_delta.visible = false
			var r_ser := snap_modes[tail + 8]
			if r_ser > 0 and r_ser != last_rout_event:
				last_rout_event = r_ser
				var r_loser := snap_modes[tail + 9]
				_show_banner(GameData.t("%s 残兵士气溃散归降！" % GameData.team_name(r_loser), "%s stragglers routed!" % GameData.team_name(r_loser)), 2600)

func _rebuild_pending_card_ui() -> void:
	for c in card_btn_row.get_children():
		c.queue_free()
	if pending_card_kind != 3 and pending_card_kind != 8:
		card_panel.visible = false
		return
	card_panel.visible = true
	if pending_card_kind == 3:
		card_title_lbl.text = GameData.t("瞬间移动就绪：直接左键点击主图或左下角小地图地面即可瞬移！", "Blink Gate Ready: Click floor on map or minimap to teleport!")
		var btn_cancel := Button.new()
		btn_cancel.text = GameData.t("暂缓使用", "Hold")
		btn_cancel.pressed.connect(func() -> void: aiming_teleport = false)
		card_btn_row.add_child(btn_cancel)
		var btn_aim := Button.new()
		btn_aim.text = GameData.t("开启瞬移瞄准", "Aim Blink")
		btn_aim.pressed.connect(func() -> void: aiming_teleport = true)
		card_btn_row.add_child(btn_aim)
	elif pending_card_kind == 8:
		card_title_lbl.text = GameData.t("朋友时间：选择一支存活敌军签订 10 秒停战协议", "Friend Time: Pick a rival team for 10s ceasefire")
		for e in range(6):
			if e == my_team or App.core.are_allied(my_team, e) or (e < snap_scores.size() and snap_scores[e] <= 0):
				continue
			var b := Button.new()
			b.text = GameData.team_name(e)
			b.add_theme_color_override("font_color", GameData.TEAM_COLORS[e])
			var target_e := e
			b.pressed.connect(func() -> void: _send_card_target(target_e, 0))
			card_btn_row.add_child(b)

func _send_card_target(tx: int, ty: int) -> void:
	if spectator or my_team < 0 or my_team >= 6 or pending_card_nonce < 0:
		return
	var arr := PackedInt32Array([-2, -1, -1, tx, -3, -2, -1, -1, ty, pending_card_nonce])
	for i in range(5):
		xs[my_team][i] = arr[i]
		ys[my_team][i] = arr[5 + i]
	if mode == "lan_client":
		_send_client_targets()
	aiming_teleport = false
	App.audio.play("order", 80, -4.0)

func _activate_slot(slot_idx: int) -> void:
	if spectator or game_finished or my_team < 0 or my_team >= 6:
		return
	if slot_counts[slot_idx] <= 0 or slot_cooldowns[slot_idx] > 0:
		return
	if slot_idx != 1 and player_frozen_ms > 0:
		return
	active_serial = (active_serial % 32766) + 1
	var px := [-5, active_serial, slot_idx, -1, -1]
	var py := [8 * 4 + 3, ops_generation, 0, -1, -1]
	if mode == "lan_client":
		var pkt := PackedInt32Array()
		pkt.resize(11)
		pkt[0] = LanProtocol.PLAYER_POSITION_DATA
		for i in range(5):
			pkt[1 + i] = px[i]
			pkt[6 + i] = py[i]
		App.lan_client.send(pkt)
	else:
		App.core.set_player_targets(my_team, PackedInt32Array([px[0], px[1], px[2], px[3], px[4], py[0], py[1], py[2], py[3], py[4]]))
	App.audio.play("black_hole_dark" if slot_idx == 2 else "item", 100, -4.0)

# ============================================================================
# Minimap Rendering & Click Interaction
# ============================================================================
func draw_minimap(ctrl: Control) -> void:
	var sz := ctrl.size
	ctrl.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.04, 0.10, 0.14, 0.96))
	if map_sprite != null and map_sprite.texture != null:
		ctrl.draw_texture_rect(map_sprite.texture, Rect2(Vector2.ZERO, sz), false, Color(0.78, 0.85, 0.84, 0.86))
	if snap_mini.size() >= 5 and snap_mini[0] == 0x4c575349:
		var count := snap_mini[4]
		var idx := 5
		for _i in range(count):
			if idx + 3 >= snap_mini.size():
				break
			var t := snap_mini[idx]
			var mx := float(snap_mini[idx + 1]) / float(map_w) * sz.x
			var my := float(map_h - snap_mini[idx + 2]) / float(map_h) * sz.y
			idx += 4
			if t >= 0 and t < 6:
				ctrl.draw_circle(Vector2(mx, my), 2.8, GameData.TEAM_COLORS[t])
	var vp := get_viewport_rect().size
	var half_w := vp.x * 0.5 / cam.zoom.x
	var half_h := vp.y * 0.5 / cam.zoom.y
	var rx := (cam_center.x - half_w) / float(map_w) * sz.x
	var ry := (cam_center.y - half_h) / float(map_h) * sz.y
	var rw := (half_w * 2.0) / float(map_w) * sz.x
	var rh := (half_h * 2.0) / float(map_h) * sz.y
	ctrl.draw_rect(Rect2(rx, ry, rw, rh), Color(1.0, 0.96, 0.72, 0.94), false, 1.8)

func on_minimap_click(local_pos: Vector2, box_size: Vector2, is_press: bool, btn: int = MOUSE_BUTTON_LEFT) -> void:
	var wx := clampi(int(local_pos.x / maxf(1.0, box_size.x) * float(map_w)), 2, map_w - 3)
	var gy := clampf(local_pos.y / maxf(1.0, box_size.y) * float(map_h), 2.0, float(map_h) - 3.0)
	var wy := clampi(int(float(map_h) - gy), 2, map_h - 3)
	if aiming_teleport and pending_card_kind == 3 and is_press and btn == MOUSE_BUTTON_LEFT:
		_send_card_target(wx, wy)
		return
	if btn == MOUSE_BUTTON_RIGHT and is_press:
		# RTS Minimap Right-Click: issue direct march/split order to that map point!
		if not spectator and not lost_match and not game_finished:
			var pt := Vector2(float(wx), float(wy))
			if Input.is_key_pressed(KEY_SHIFT):
				_add_or_toggle_split_anchor(pt)
			else:
				if split_points.size() <= 1:
					split_points = [pt]
				else:
					split_points[_nearest_split_anchor(pt)] = pt
				_apply_local_split_points()
				vfx_2d.trigger_order_feedback(pt, my_team, "move")
				App.audio.play("route", 50, -11.0)
		return
	cam_follow = false
	cam_center = Vector2(float(wx), gy)
	_apply_camera()

# ============================================================================
# PC RTS Mouse & Zero-Conflict Keyboard Controls
# ============================================================================
func _unhandled_input(event: InputEvent) -> void:
	if modal_overlay != null and modal_overlay.visible:
		if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE and not waiting_gene_choice and not game_finished:
			_close_modal()
			get_viewport().set_input_as_handled()
		return

	if event is InputEventKey:
		var ke := event as InputEventKey
		if ke.keycode == KEY_TAB:
			if scoreboard_panel != null:
				scoreboard_panel.visible = ke.pressed
				if ke.pressed:
					_refresh_scoreboard_overlay()
			get_viewport().set_input_as_handled()
			return
		if not ke.pressed or ke.echo:
			return
		var is_moba := int(App.prefs.get("keybind_scheme", 0)) == 1
		match ke.keycode:
			KEY_ESCAPE:
				if aiming_teleport:
					aiming_teleport = false
					Input.set_default_cursor_shape(Input.CURSOR_ARROW)
					_show_banner(GameData.t("已取消瞬移瞄准（保留传送卡）", "Teleport aiming cancelled"), 1600)
				else:
					_show_pause_menu()
				get_viewport().set_input_as_handled()
			KEY_P:
				if mode != "lan_host" and mode != "lan_client":
					_toggle_pause()
			KEY_BRACKETLEFT:
				_step_speed(-1)
			KEY_BRACKETRIGHT:
				_step_speed(1)
			KEY_BACKSLASH:
				_cycle_particle_scale()
			KEY_SPACE:
				_merge_split_points_to_cursor()
				get_viewport().set_input_as_handled()
			KEY_F:
				_toggle_hover_follow_mode()
			KEY_X:
				_spread_formation_at_cursor()
			KEY_G:
				_hold_army_centroid()
			KEY_S:
				if is_moba or ke.shift_pressed or (zoom_factor <= 1.02 and map_w <= 1200):
					_hold_army_centroid()
			KEY_A:
				if is_moba and not spectator and not lost_match and not game_finished:
					var wpt := _screen_to_sim_world(get_viewport().get_mouse_position())
					split_points = [wpt]
					_apply_local_split_points()
					vfx_2d.trigger_order_feedback(wpt, my_team, "merge")
					App.audio.play("route", 50, -10.0)
			KEY_H, KEY_HOME:
				_center_on_my_army()
			KEY_C:
				cam_follow = not cam_follow
				_show_banner(GameData.t("镜头自动跟随：开" if cam_follow else "镜头自动跟随：关", "Camera Follow: On" if cam_follow else "Camera Follow: Off"), 1500)
			KEY_F1, KEY_F2, KEY_F3, KEY_F4, KEY_F5:
				_assign_anchor_hotkey(int(ke.keycode - KEY_F1))
			KEY_1, KEY_KP_1:
				_activate_slot(0)
			KEY_2, KEY_KP_2:
				_activate_slot(1)
			KEY_3, KEY_KP_3:
				_activate_slot(2)
			KEY_4, KEY_KP_4:
				_activate_slot(3)
			KEY_Q:
				if is_moba:
					_activate_slot(0)
				else:
					_trigger_quick_card()
			KEY_W:
				if is_moba:
					_activate_slot(1)
			KEY_E:
				if is_moba:
					_activate_slot(2)
			KEY_R:
				if is_moba:
					_activate_slot(3)
		return

	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		var z_sens := clampf(float(App.prefs.get("zoom_sens", 1.0)), 0.6, 1.8)
		var step_z := 1.0 + 0.16 * z_sens
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			_zoom_at(step_z, mb.position)
			return
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			_zoom_at(1.0 / step_z, mb.position)
			return
		elif mb.button_index == MOUSE_BUTTON_MIDDLE:
			dragging_pan = mb.pressed
			pan_last_screen = mb.position
			if mb.pressed:
				cam_follow = false
			Input.set_default_cursor_shape(Input.CURSOR_MOVE if mb.pressed else Input.CURSOR_ARROW)
			return
		elif mb.button_index == MOUSE_BUTTON_XBUTTON1 and mb.pressed:
			_activate_slot(0)
			return
		elif mb.button_index == MOUSE_BUTTON_XBUTTON2 and mb.pressed:
			_activate_slot(1)
			return

		if spectator or lost_match or game_finished:
			if mb.button_index == MOUSE_BUTTON_LEFT:
				dragging_pan = mb.pressed
				pan_last_screen = mb.position
				Input.set_default_cursor_shape(Input.CURSOR_MOVE if mb.pressed else Input.CURSOR_ARROW)
			return

		var world_pt := _screen_to_sim_world(mb.position)
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed:
				if aiming_teleport and pending_card_kind == 3:
					_send_card_target(int(world_pt.x), int(world_pt.y))
					Input.set_default_cursor_shape(Input.CURSOR_ARROW)
					return
				if Input.is_key_pressed(KEY_SHIFT):
					_add_or_toggle_split_anchor(world_pt)
					return
				var hit_idx := _hit_split_anchor(world_pt)
				if hit_idx >= 0 and split_points.size() >= 2:
					dragging_anchor_idx = hit_idx
					dragging_left = true
					return
				var now := Time.get_ticks_msec()
				var dbl_merge := bool(App.prefs.get("dblclick_merge", true))
				if dbl_merge and now - last_left_click_ms < 280 and last_left_click_pos.distance_to(mb.position) < 20.0:
					split_points = [world_pt]
					vfx_2d.trigger_order_feedback(world_pt, my_team, "merge")
					App.audio.play("route", 55, -10.0)
				elif split_points.size() <= 1:
					split_points = [world_pt]
					vfx_2d.trigger_order_feedback(world_pt, my_team, "move")
					App.audio.play("route", 45, -13.0)
				else:
					var nearest := _nearest_split_anchor(world_pt)
					dragging_anchor_idx = nearest
					split_points[nearest] = world_pt
					vfx_2d.trigger_order_feedback(world_pt, my_team, "move")
					App.audio.play("route", 45, -13.0)
				last_left_click_ms = now
				last_left_click_pos = mb.position
				dragging_left = true
				_apply_local_split_points()
			else:
				dragging_left = false
				dragging_anchor_idx = -1
		elif mb.button_index == MOUSE_BUTTON_RIGHT:
			if mb.pressed:
				if aiming_teleport:
					aiming_teleport = false
					Input.set_default_cursor_shape(Input.CURSOR_ARROW)
					_show_banner(GameData.t("已取消瞬移瞄准（保留传送卡）", "Teleport aiming cancelled"), 1600)
					return
				_add_or_toggle_split_anchor(world_pt)
				var hit_r := _hit_split_anchor(world_pt)
				if hit_r >= 0:
					dragging_right_anchor = true
					dragging_anchor_idx = hit_r
			else:
				dragging_right_anchor = false
				if not dragging_left:
					dragging_anchor_idx = -1

	elif event is InputEventMouseMotion:
		var mm := event as InputEventMouseMotion
		if dragging_pan:
			var delta_screen := mm.position - pan_last_screen
			pan_last_screen = mm.position
			cam_center -= delta_screen / cam.zoom
			_apply_camera()
			return
		if spectator or lost_match or game_finished:
			return
		var wpt := _screen_to_sim_world(mm.position)
		if dragging_anchor_idx >= 0 and dragging_anchor_idx < split_points.size() and (dragging_left or dragging_right_anchor):
			split_points[dragging_anchor_idx] = wpt
			_apply_local_split_points()
		elif dragging_left and split_points.size() <= 1:
			split_points = [wpt]
			_apply_local_split_points()
		elif int(App.prefs.get("control_mode", 0)) == 1 and not aiming_teleport and not paused:
			# Classic PC Hover-Follow Mode (smoothly guides army without holding mouse buttons!)
			var now_h := Time.get_ticks_msec()
			if now_h - _hover_last_ms >= 24:
				_hover_last_ms = now_h
				if split_points.size() <= 1:
					split_points = [wpt]
				else:
					split_points[0] = wpt
				_apply_local_split_points()
		# Dynamic PC Tactical Cursor Shape Feedback
		if aiming_teleport:
			Input.set_default_cursor_shape(Input.CURSOR_CROSS)
		elif _hit_split_anchor(wpt) >= 0:
			Input.set_default_cursor_shape(Input.CURSOR_POINTING_HAND)
		else:
			Input.set_default_cursor_shape(Input.CURSOR_ARROW)

func _screen_to_sim_world(screen_pos: Vector2) -> Vector2:
	var canvas_pos := get_canvas_transform().affine_inverse() * screen_pos
	var wx := clampf(canvas_pos.x, 1.0, float(map_w) - 2.0)
	var wy := clampf(float(map_h) - canvas_pos.y, 1.0, float(map_h) - 2.0)
	return Vector2(wx, wy)

func _hit_split_anchor(world_pt: Vector2) -> int:
	var thresh := 24.0 / sqrt(maxf(0.5, zoom_factor))
	for i in range(split_points.size()):
		if split_points[i].distance_to(world_pt) <= thresh:
			return i
	return -1

func _nearest_split_anchor(world_pt: Vector2) -> int:
	var best := 0
	var best_d := 1e18
	for i in range(split_points.size()):
		var d := split_points[i].distance_squared_to(world_pt)
		if d < best_d:
			best_d = d
			best = i
	return best

func _add_or_toggle_split_anchor(world_pt: Vector2) -> void:
	var hit := _hit_split_anchor(world_pt)
	if hit >= 0 and split_points.size() > 1:
		split_points.remove_at(hit)
	elif split_points.size() < 5:
		split_points.append(world_pt)
		vfx_2d.trigger_order_feedback(world_pt, my_team, "split")
	else:
		var idx := _nearest_split_anchor(world_pt)
		split_points[idx] = world_pt
		vfx_2d.trigger_order_feedback(world_pt, my_team, "split")
	_apply_local_split_points()
	App.audio.play("route", 60, -10.0)

func _merge_split_points_to_cursor() -> void:
	if spectator or lost_match or game_finished:
		return
	var target := _screen_to_sim_world(get_viewport().get_mouse_position())
	split_points = [target]
	_apply_local_split_points()
	vfx_2d.trigger_order_feedback(target, my_team, "merge")
	App.audio.play("route", 60, -9.0)
	_show_banner(GameData.t("已一键合兵突击至光标处", "Merged all forces to cursor"), 1400)

func _hold_army_centroid() -> void:
	if spectator or lost_match or game_finished:
		return
	var c := _get_my_army_centroid()
	split_points = [c]
	_apply_local_split_points()
	vfx_2d.trigger_order_feedback(c, my_team, "hold")
	App.audio.play("route", 60, -10.0)
	_show_banner(GameData.t("原地收缩驻守主力核心", "Holding position at army core"), 1400)

func _spread_formation_at_cursor() -> void:
	if spectator or lost_match or game_finished:
		return
	var kind := 1 + (spread_cycle % 3)
	spread_cycle += 1
	_apply_preset_formation(kind, true)

func _apply_preset_formation(kind: int, at_cursor: bool) -> void:
	if spectator or lost_match or game_finished:
		return
	var own := _get_my_army_centroid()
	var center := _screen_to_sim_world(get_viewport().get_mouse_position()) if at_cursor else _find_nearest_enemy_centroid(own)
	if not at_cursor and split_points.size() == 1 and split_points[0].distance_to(own) > 28.0:
		center = split_points[0]
	var dir := center - own
	var fwd := dir.normalized() if dir.length() > 1.0 else Vector2.RIGHT
	var perp := Vector2(-fwd.y, fwd.x)
	var rad := (96.0 if map_w > 1200 else 68.0) / sqrt(maxf(0.8, zoom_factor))
	var pts: Array[Vector2] = []
	var label := ""
	if kind == 0:
		pts.append(center)
		label = GameData.t("已部署合兵突击（1点）", "Deployed Merge (1)")
	elif kind == 1:
		pts.append(center + perp * rad)
		pts.append(center - perp * rad)
		label = GameData.t("已展开两翼钳形阵型（2点）", "Deployed Pincer (2)")
	elif kind == 2:
		pts.append(center - fwd * (rad * 0.50) + perp * (rad * 1.05))
		pts.append(center - fwd * (rad * 0.85))
		pts.append(center - fwd * (rad * 0.50) - perp * (rad * 1.05))
		label = GameData.t("已展开半月凹阵（3点）", "Deployed Concave Arc (3)")
	else:
		for i in range(5):
			var ang := -PI * 0.5 + float(i) * TAU / 5.0
			pts.append(center + Vector2(cos(ang), sin(ang)) * rad)
		label = GameData.t("已展开环形围剿（5点）", "Deployed Surround (5)")
	for i in range(pts.size()):
		pts[i] = Vector2(clampf(pts[i].x, 12.0, float(map_w) - 12.0), clampf(pts[i].y, 12.0, float(map_h) - 12.0))
		vfx_2d.trigger_order_feedback(pts[i], my_team, "merge" if kind == 0 else "spread")
	split_points = pts
	_apply_local_split_points()
	App.audio.play("route", 65, -9.0)
	_show_banner(label + GameData.t("（X 键循环切换）", " (X cycles)"), 1600)

func _find_nearest_enemy_centroid(own: Vector2) -> Vector2:
	var best := Vector2(float(map_w) * 0.5, float(map_h) * 0.5)
	var best_d := 1e18
	if snap_items.size() >= 207 and my_team >= 0 and my_team < 6:
		var my_grp := snap_items[147 + my_team * 10 + 8]
		for t in range(6):
			var at := 147 + t * 10
			if t == my_team or snap_items[at + 9] <= 0 or snap_items[at + 8] == my_grp:
				continue
			var p := Vector2(float(snap_items[at + 2]), float(snap_items[at + 3]))
			var d := own.distance_squared_to(p)
			if d < best_d:
				best_d = d
				best = p
	return best

func _step_speed(delta_idx: int) -> void:
	if mode == "lan_host" or mode == "lan_client":
		return
	var cur := 1
	for i in range(SPEED_STEPS.size()):
		if absf(sim_speed_mult - SPEED_STEPS[i]) < 0.05:
			cur = i
			break
	var nxt := (cur + delta_idx + SPEED_STEPS.size()) % SPEED_STEPS.size()
	sim_speed_mult = SPEED_STEPS[nxt]
	if btn_speed != null:
		btn_speed.text = ("%dx" % int(round(sim_speed_mult))) if absf(sim_speed_mult - round(sim_speed_mult)) < 0.05 else ("%.1fx" % sim_speed_mult)

func _assign_anchor_hotkey(slot_i: int) -> void:
	if spectator or lost_match or game_finished:
		return
	var target := _screen_to_sim_world(get_viewport().get_mouse_position())
	if slot_i < split_points.size():
		split_points[slot_i] = target
	else:
		while split_points.size() <= slot_i and split_points.size() < 5:
			split_points.append(target)
	_apply_local_split_points()
	vfx_2d.trigger_order_feedback(target, my_team, "split")
	App.audio.play("route", 50, -11.0)

func _toggle_hover_follow_mode() -> void:
	var nxt := 1 if int(App.prefs.get("control_mode", 0)) == 0 else 0
	App.prefs["control_mode"] = nxt
	App.save_prefs()
	_refresh_bottom_hint()
	_show_banner(GameData.t(
		"已切换：经典 PC 自由悬停跟随（指针指哪打哪）" if nxt == 1 else "已切换：RTS 精准点控 + 拖拽微调",
		"Switched: Classic Hover-Follow" if nxt == 1 else "Switched: RTS Point-Click + Drag"
	), 2200)

func _trigger_quick_card() -> void:
	if pending_card_kind == 3:
		aiming_teleport = not aiming_teleport
		Input.set_default_cursor_shape(Input.CURSOR_CROSS if aiming_teleport else Input.CURSOR_ARROW)
		_show_banner(GameData.t("瞬移瞄准已开启：左键点击主图或小地图地面瞬移" if aiming_teleport else "已取消瞬移瞄准", "Blink Aim ON" if aiming_teleport else "Blink Aim OFF"), 1800)

func _get_my_army_centroid() -> Vector2:
	if snap_items.size() >= 147 + (my_team + 1) * 10:
		var stat_at := 147 + my_team * 10
		var cx := float(snap_items[stat_at + 2])
		var cy := float(snap_items[stat_at + 3])
		if cx > 1.0 or cy > 1.0:
			return Vector2(clampf(cx, 8.0, float(map_w) - 8.0), clampf(cy, 8.0, float(map_h) - 8.0))
	if not split_points.is_empty():
		return split_points[0]
	return Vector2(float(map_w) * 0.5, float(map_h) * 0.5)

func _center_on_my_army() -> void:
	var c := _get_my_army_centroid()
	cam_center = Vector2(c.x, float(map_h) - c.y)
	_apply_camera()

func _refresh_scoreboard_overlay() -> void:
	if scoreboard_box == null:
		return
	for c in scoreboard_box.get_children():
		c.queue_free()
	var title := Label.new()
	title.text = GameData.t("实时战术态势板（松开 Tab 关闭）", "Live Tactical Scoreboard (Release Tab)")
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_override("font", GameData.get_bold_font())
	title.add_theme_font_size_override("font_size", 18)
	title.add_theme_color_override("font_color", Color(1.0, 0.92, 0.62))
	scoreboard_box.add_child(title)

	var total := 0
	for i in range(mini(snap_scores.size(), 6)):
		total += maxi(0, snap_scores[i])
	total = maxi(1, total)

	for t in range(mini(snap_scores.size(), 6)):
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 12)
		scoreboard_box.add_child(row)

		var swatch := ColorRect.new()
		swatch.custom_minimum_size = Vector2(14, 18)
		swatch.color = GameData.TEAM_COLORS[t]
		row.add_child(swatch)

		var nm := Label.new()
		nm.custom_minimum_size = Vector2(110, 0)
		nm.text = GameData.team_name(t) + (GameData.t("（你）", " (You)") if (not spectator and t == my_team) else "")
		nm.add_theme_font_override("font", GameData.get_bold_font())
		nm.add_theme_font_size_override("font_size", 14)
		row.add_child(nm)

		var sc := maxi(0, snap_scores[t])
		var pct := float(sc) * 100.0 / float(total)
		var l_sc := Label.new()
		l_sc.custom_minimum_size = Vector2(130, 0)
		l_sc.text = "%d (%.1f%%)" % [sc, pct]
		l_sc.add_theme_font_size_override("font_size", 14)
		row.add_child(l_sc)

		var extra_parts: PackedStringArray = []
		if snap_modes.size() >= 20 + (t + 1) * 6 and snap_modes[0] == 0x4c574d31:
			var at := 20 + t * 6
			var g_id := snap_modes[at]
			if g_id > 0:
				extra_parts.append(GameData.gene_name(g_id))
			if snap_modes[at + 1] != 0:
				extra_parts.append(GameData.t("王核 %d/%d" % [snap_modes[at + 4], snap_modes[at + 5]], "King %d/%d" % [snap_modes[at + 4], snap_modes[at + 5]]))
		if snap_items.size() >= 25 + (t + 1) * 20:
			var bb := 25 + t * 20
			if snap_items[bb + 2] > 0: extra_parts.append(GameData.t("冻结中", "Frozen"))
			if snap_items[bb + 6] > 0: extra_parts.append(GameData.t("无敌", "Invincible"))
			if snap_items[bb + 5] > 0: extra_parts.append(GameData.t("穿墙", "Phase"))
			if snap_items[bb + 18] > 0: extra_parts.append(GameData.t("隐身", "Cloak"))

		var l_ex := Label.new()
		l_ex.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		l_ex.text = " · ".join(extra_parts) if not extra_parts.is_empty() else (GameData.t("已阵亡", "Eliminated") if sc == 0 else GameData.t("常规作战", "Active"))
		l_ex.add_theme_font_size_override("font_size", 13)
		l_ex.add_theme_color_override("font_color", Color(0.74, 0.88, 0.84) if sc > 0 else Color(0.55, 0.58, 0.60))
		row.add_child(l_ex)

func _apply_local_split_points() -> void:
	if my_team < 0 or my_team >= 6:
		return
	for i in range(5):
		if i < split_points.size():
			xs[my_team][i] = clampi(int(round(split_points[i].x)), 0, map_w - 1)
			ys[my_team][i] = clampi(int(round(split_points[i].y)), 0, map_h - 1)
		else:
			xs[my_team][i] = -1
			ys[my_team][i] = -1
	if mode == "lan_client":
		_send_client_targets()
	_refresh_bottom_hint()

func _refresh_bottom_hint() -> void:
	if lbl_bottom_hint == null:
		return
	var keys_str := "Q/W/E/R" if int(App.prefs.get("keybind_scheme", 0)) == 1 else "1/2/3/4"
	var hover_on := int(App.prefs.get("control_mode", 0)) == 1
	if spectator:
		lbl_bottom_hint.text = GameData.t("观战 · 滚轮光标缩放 · 左键/中键/WASD 平移 · Tab 战况板", "Spectator · Cursor Zoom · Drag/WASD Pan · Tab Scoreboard")
	elif split_points.size() >= 2:
		lbl_bottom_hint.text = GameData.t(
			"%d 点均分 · 右键增删锚点 · Space 合兵 · X 切阵型 · P 暂停 · [ / ] 倍速 · %s 道具 · Tab 战况" % [split_points.size(), keys_str],
			"%d-Split · R-Click Anchor · Space Merge · X Form · P Pause · [ / ] Speed · %s Items · Tab" % [split_points.size(), keys_str]
		)
	else:
		var mode_tag := GameData.t("悬停跟随(F关)" if hover_on else "左键点控(F悬停)", "Hover(F)" if hover_on else "Click(F Hover)")
		lbl_bottom_hint.text = GameData.t(
			"%s · 右键分兵 · X 切阵型 · P 暂停 · [ / ] 倍速 · %s 道具 · Tab 战况" % [mode_tag, keys_str],
			"%s · R-Click Split · X Form · P Pause · [ / ] Speed · %s Items · Tab" % [mode_tag, keys_str]
		)

func _recompute_base_zoom() -> void:
	var vp := get_viewport_rect().size
	if vp.x < 10.0 or vp.y < 10.0:
		return
	if use_pc_16_9:
		# 100% edge-to-edge full-screen fit on 16:9 monitors (ZERO black bars, ZERO side stripes!)
		base_fit_zoom = minf(vp.x / float(map_w), vp.y / float(map_h))
	else:
		var zx := (vp.x - 16.0) / float(map_w)
		var zy := (vp.y - 70.0) / float(map_h)
		base_fit_zoom = minf(zx, zy)

func _zoom_at(mult: float, screen_pos: Vector2) -> void:
	var before := get_canvas_transform().affine_inverse() * screen_pos
	zoom_factor = clampf(zoom_factor * mult, 1.0, 3.8 if map_w > 1200 else 3.2)
	_apply_camera()
	var after := get_canvas_transform().affine_inverse() * screen_pos
	cam_center += (before - after)
	_apply_camera()
	if minimap_panel != null:
		minimap_panel.visible = (map_w > 1200) or (zoom_factor > 1.06)

func _process_camera_keys(delta: float) -> void:
	if modal_overlay != null and modal_overlay.visible:
		cam_vel = Vector2.ZERO
		return
	var is_moba := int(App.prefs.get("keybind_scheme", 0)) == 1
	var dir := Vector2.ZERO
	if Input.is_key_pressed(KEY_UP): dir.y -= 1.0
	if Input.is_key_pressed(KEY_DOWN): dir.y += 1.0
	if Input.is_key_pressed(KEY_LEFT): dir.x -= 1.0
	if Input.is_key_pressed(KEY_RIGHT): dir.x += 1.0
	if not is_moba and (zoom_factor > 1.02 or map_w > 1200):
		if Input.is_key_pressed(KEY_W): dir.y -= 1.0
		if Input.is_key_pressed(KEY_S): dir.y += 1.0
		if Input.is_key_pressed(KEY_A): dir.x -= 1.0
		if Input.is_key_pressed(KEY_D): dir.x += 1.0

	# Optional PC RTS Edge Panning when zoomed in or on 4x large maps
	if bool(App.prefs.get("edge_pan", true)) and (zoom_factor > 1.02 or map_w > 1200) and DisplayServer.window_is_focused():
		var vp := get_viewport_rect().size
		var mp := get_viewport().get_mouse_position()
		var margin := 18.0
		if mp.x >= 0.0 and mp.y >= 0.0 and mp.x <= vp.x and mp.y <= vp.y:
			var ep_spd := clampf(float(App.prefs.get("edge_pan_speed", 1.0)), 0.5, 1.8)
			if mp.x < margin: dir.x -= ep_spd
			elif mp.x > vp.x - margin: dir.x += ep_spd
			if mp.y < margin: dir.y -= ep_spd
			elif mp.y > vp.y - margin: dir.y += ep_spd

	var spd := 420.0 * clampf(float(App.prefs.get("cam_speed", 1.0)), 0.5, 1.8) / maxf(1.0, zoom_factor)
	if dir.length_squared() > 0.001:
		cam_follow = false
		var target_v := dir.normalized() * spd
		cam_vel = cam_vel.lerp(target_v, minf(1.0, delta * 14.0))
	else:
		cam_vel = cam_vel.lerp(Vector2.ZERO, minf(1.0, delta * 16.0))

	if cam_vel.length_squared() > 1.0:
		cam_center += cam_vel * delta
		_apply_camera()
	elif cam_follow and (zoom_factor > 1.02 or map_w > 1200):
		var c := _get_my_army_centroid()
		var desired := Vector2(c.x, float(map_h) - c.y)
		cam_center = cam_center.lerp(desired, minf(1.0, delta * 3.5))
		_apply_camera()

	if scoreboard_panel != null and scoreboard_panel.visible:
		_refresh_scoreboard_overlay()

func _apply_camera() -> void:
	if cam == null:
		return
	_recompute_base_zoom()
	var z := base_fit_zoom * zoom_factor
	cam.zoom = Vector2(z, z)
	if zoom_factor <= 1.01:
		cam_center = Vector2(float(map_w) * 0.5, float(map_h) * 0.5) if use_pc_16_9 else Vector2(float(map_w) * 0.5, float(map_h) * 0.5 - 8.0 / maxf(0.1, z))
	else:
		var vp := get_viewport_rect().size
		var half_w := minf(float(map_w) * 0.5, vp.x * 0.5 / z)
		var half_h := minf(float(map_h) * 0.5, vp.y * 0.5 / z)
		cam_center.x = clampf(cam_center.x, half_w, float(map_w) - half_w)
		cam_center.y = clampf(cam_center.y, half_h, float(map_h) - half_h)
	cam.position = cam_center

func _cycle_particle_scale() -> void:
	particle_scale_idx = (particle_scale_idx + 1) % particle_scales.size()
	App.prefs["particle_scale"] = particle_scales[particle_scale_idx]
	App.save_prefs()
	if btn_psize != null:
		btn_psize.text = GameData.t("液滴 %.1fx" % particle_scales[particle_scale_idx], "Fluid %.1fx" % particle_scales[particle_scale_idx])

func _toggle_pause() -> void:
	paused = not paused
	if btn_pause != null:
		btn_pause.text = GameData.t("继续 (P)" if paused else "暂停 (P)", "Resume (P)" if paused else "Pause (P)")

func _show_banner(text: String, duration_ms: int = 2800) -> void:
	banner_text = text
	banner_until_ms = Time.get_ticks_msec() + duration_ms

# ============================================================================
# Modals: Gene Picker, Pause Menu (with live PC Quality Selector), Result
# ============================================================================
func _open_modal_box(title: String, min_sz: Vector2) -> VBoxContainer:
	for c in modal_overlay.get_children():
		c.queue_free()
	modal_overlay.visible = true
	var dim := ColorRect.new()
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.color = Color(0.01, 0.04, 0.06, 0.76)
	modal_overlay.add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	modal_overlay.add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size = min_sz
	panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.06, 0.14, 0.18, 0.98), Color(0.48, 0.84, 0.72, 0.9), 14, 2, 24, 20))
	center.add_child(panel)
	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 14)
	panel.add_child(vbox)
	var lbl := Label.new()
	lbl.text = title
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.add_theme_font_override("font", GameData.get_bold_font())
	lbl.add_theme_font_size_override("font_size", 22)
	lbl.add_theme_color_override("font_color", Color(0.98, 0.92, 0.68))
	vbox.add_child(lbl)
	return vbox

func _close_modal() -> void:
	modal_overlay.visible = false
	for c in modal_overlay.get_children():
		c.queue_free()

func _show_gene_picker() -> void:
	if gene_modal_shown or not waiting_gene_choice:
		return
	gene_modal_shown = true
	var snap: PackedInt32Array = App.core.get_modes_snapshot()
	var offer: Array[int] = [1, 2, 3]
	if snap.size() >= 6 and snap[0] == 0x4c574d31:
		offer = [clampi(snap[3], 1, 5), clampi(snap[4], 1, 5), clampi(snap[5], 1, 5)]

	var body := _open_modal_box(GameData.t("选择本局液态基因（3 选 1）", "Choose Liquid Gene (Pick 1 of 3)"), Vector2(760, 310))
	var sub := Label.new()
	sub.text = GameData.t("仅本局生效，零额外操作按键 · AI 对手也会各自携带随机基因", "Active for this match only · AI armies also carry random genes")
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.add_theme_color_override("font_color", Color(0.72, 0.86, 0.82))
	body.add_child(sub)

	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(row)

	for g in offer:
		var col: Color = GameData.GENE_COLORS[g]
		var card := PanelContainer.new()
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		card.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.09, 0.19, 0.24, 0.96), col, 12, 2, 14, 14))
		row.add_child(card)
		var cv := VBoxContainer.new()
		cv.add_theme_constant_override("separation", 8)
		card.add_child(cv)
		var tag := Label.new()
		tag.text = GameData.gene_tag(g)
		tag.add_theme_font_size_override("font_size", 12)
		tag.add_theme_color_override("font_color", col)
		cv.add_child(tag)
		var nm := Label.new()
		nm.text = GameData.gene_name(g)
		nm.add_theme_font_override("font", GameData.get_bold_font())
		nm.add_theme_font_size_override("font_size", 19)
		cv.add_child(nm)
		var desc := Label.new()
		desc.text = GameData.gene_desc(g)
		desc.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY if GameData.is_zh else TextServer.AUTOWRAP_WORD_SMART
		desc.size_flags_vertical = Control.SIZE_EXPAND_FILL
		desc.add_theme_font_size_override("font_size", 13)
		desc.add_theme_color_override("font_color", Color(0.84, 0.91, 0.89))
		cv.add_child(desc)
		var pick_btn := Button.new()
		pick_btn.text = GameData.t("选择此基因", "Select")
		var chosen := g
		pick_btn.pressed.connect(func() -> void:
			App.core.select_gene(my_team, chosen)
			waiting_gene_choice = false
			_close_modal()
			_show_banner(GameData.t("已装载基因：%s" % GameData.gene_name(chosen), "Gene Active: %s" % GameData.gene_name(chosen)))
		)
		cv.add_child(pick_btn)

func _show_pause_menu() -> void:
	if waiting_gene_choice or game_finished:
		return
	var was_paused := paused
	if mode != "lan_host" and mode != "lan_client":
		paused = true
	var body := _open_modal_box(GameData.t("对局菜单 · 键鼠与画质设置", "Battle Menu · Controls & Graphics"), Vector2(760, 490))

	PcSettingsUI.populate_controls_and_graphics(body, func() -> void:
		_apply_quality_preset()
		if btn_amb != null:
			btn_amb.text = GameData.t("氛围：开" if vfx_2d.ambient_enabled else "氛围：关", "Ambience: On" if vfx_2d.ambient_enabled else "Ambience: Off")
	)

	var btn_row := HBoxContainer.new()
	btn_row.add_theme_constant_override("separation", 12)
	btn_row.alignment = BoxContainer.ALIGNMENT_CENTER
	body.add_child(btn_row)

	var btn_resume := Button.new()
	btn_resume.text = GameData.t("继续战斗", "Resume Battle")
	btn_resume.custom_minimum_size = Vector2(180, 42)
	btn_resume.pressed.connect(func() -> void:
		paused = was_paused
		_close_modal()
	)
	btn_row.add_child(btn_resume)

	if mode != "lan_host" and mode != "lan_client":
		var btn_restart := Button.new()
		btn_restart.text = GameData.t("重新开局", "Restart Match")
		btn_restart.custom_minimum_size = Vector2(160, 42)
		btn_restart.pressed.connect(func() -> void:
			cfg["seed"] = int(Time.get_ticks_usec() % 2000000000) + 1
			App.start_2d_match(cfg)
		)
		btn_row.add_child(btn_restart)

	var btn_back := Button.new()
	btn_back.text = GameData.t("返回局域网大厅", "Back to LAN Lobby") if (mode == "lan_host" or mode == "lan_client") else GameData.t("返回主菜单", "Back to Main Menu")
	btn_back.custom_minimum_size = Vector2(180, 42)
	btn_back.pressed.connect(_leave_match)
	btn_row.add_child(btn_back)

func _show_result_modal(title: String, details: String) -> void:
	var body := _open_modal_box(title, Vector2(480, 340))
	if not details.is_empty():
		var lbl := Label.new()
		lbl.text = details
		lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		lbl.add_theme_font_size_override("font_size", 15)
		body.add_child(lbl)

	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	body.add_child(row)

	if mode != "lan_host" and mode != "lan_client":
		var btn_again := Button.new()
		btn_again.text = GameData.t("再来一局", "Play Again")
		btn_again.custom_minimum_size = Vector2(150, 42)
		btn_again.pressed.connect(func() -> void:
			cfg["seed"] = int(Time.get_ticks_usec() % 2000000000) + 1
			App.start_2d_match(cfg)
		)
		row.add_child(btn_again)

	var btn_exit := Button.new()
	btn_exit.text = GameData.t("返回大厅", "Return")
	btn_exit.custom_minimum_size = Vector2(150, 42)
	btn_exit.pressed.connect(_leave_match)
	row.add_child(btn_exit)

func _leave_match() -> void:
	if mode == "lan_host" and App.lan_host != null:
		App.lan_host.send_to_all(PackedInt32Array([LanProtocol.BACK_TO_MENU if game_finished else LanProtocol.KILL_GAME, 0]))
		App.lan_host.start_advertising()
		App.open_lan_lobby()
	elif mode == "lan_client" and App.lan_client != null:
		App.lan_client.send(PackedInt32Array([LanProtocol.CLIENT_EXIT, 0]))
		App.open_lan_lobby()
	else:
		App.goto_menu()
