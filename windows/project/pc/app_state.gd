# SPDX-License-Identifier: GPL-3.0-or-later
# Global Autoload "App": manages native LiquidWarsCore, AudioHub, LAN & scene routing.
extends Node

var core: Object = null
var audio: AudioHub = null
var updater: HaokeUpdater = null
var data_dir: String = ""
var pc_maps_dir: String = ""
var assets_ready: bool = false

var lan_host: LanProtocol.HostSession = null
var lan_client: LanProtocol.ClientSession = null

# Active match configuration passed between menu/lobby and battle scenes
var match_cfg: Dictionary = {
	"mode": "classic", # classic | large | watch | sandbox | lan_host | lan_client
	"team": 0,
	"map_id": 1,
	"seed": 20261210,
	"dots_per_team": 400,
	"time_limit": 240,
	"ai_difficulty": 1,
	"operations_mode": 0,
	"alliances": PackedInt32Array([0, 1, 2, 3, 4, 5]),
	"tactical_flags": GameData.DEFAULT_CLASSIC_FLAGS,
	"sandbox_item": -1,
	"spectator": false
}

# Saved user preferences
var prefs: Dictionary = {
	"team": 0,
	"map_sel": 0,
	"large_map_sel": 0,
	"timeout_idx": 3,
	"dots_idx": 2,
	"ai_difficulty": 1,
	"operations_mode": 0,
	"alliance_paired": false,
	"classic_flags": GameData.DEFAULT_CLASSIC_FLAGS,
	"particle_scale": 1.10,
	"quality_preset": 2, # 0=Balanced, 1=High, 2=Ultra (PC default)
	"ambient_fx": true,
	"control_mode": 0,   # 0=RTS Point-Click + Drag (default), 1=Classic PC Hover-Follow
	"keybind_scheme": 0, # 0=RTS Zero-Conflict (1/2/3/4 + WASD), 1=MOBA (QWER/1234 + Arrows/EdgePan)
	"edge_pan": true,
	"edge_pan_speed": 1.0,
	"cam_speed": 1.0,
	"zoom_sens": 1.0,
	"dblclick_merge": true,
	"muted": false,
	"room_name": ""
}

var _qa_shot_mode: String = ""
var _qa_shot_out: String = ""
var _qa_lang_override: String = ""
var _qa_shot_frames: int = 0
var _qa_shot_taken: bool = false

func _ready() -> void:
	GameData.detect_locale()
	_load_prefs()
	_parse_cli_qa()

	audio = AudioHub.new()
	add_child(audio)
	audio.muted = bool(prefs.get("muted", false))

	data_dir = _resolve_data_dir()
	pc_maps_dir = _resolve_pc_maps_dir()
	if ClassDB.class_exists(&"LiquidWarsCore"):
		core = ClassDB.instantiate(&"LiquidWarsCore")
		if core != null:
			GameData.detect_locale(core)
			if not data_dir.is_empty():
				assets_ready = core.init_assets(data_dir)
				if not pc_maps_dir.is_empty():
					core.set_pc_maps_dir(pc_maps_dir)
					core.set_pc_map_mode(true)
				audio.load_from_dir(data_dir)
				print("LW_PC_INIT data_dir=", data_dir, " pc_maps=", pc_maps_dir, " assets=", assets_ready)
	else:
		push_error("LiquidWarsCore GDExtension not loaded!")

	if _qa_lang_override == "zh":
		GameData.is_zh = true
	elif _qa_lang_override == "en":
		GameData.is_zh = false

	updater = HaokeUpdater.new()
	updater.configure_production(core)
	add_child(updater)

	get_window().title = GameData.window_title_text()

	# Optional QA screenshot runner (used strictly when --qa-shot=... is passed on CLI)
	if not _qa_shot_mode.is_empty():
		call_deferred("_run_qa_shot_route")

func _notification(what: int) -> void:
	if updater == null:
		return
	if what == NOTIFICATION_APPLICATION_FOCUS_IN:
		updater.set_window_focused(true)
	elif what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		updater.set_window_focused(false)

func _exit_tree() -> void:
	if updater != null:
		updater.dispose()
	if lan_host != null:
		lan_host.stop()
	if lan_client != null:
		lan_client.stop_browsing()
		lan_client.disconnect_tcp(false)
	if core != null:
		core.destroy_game()

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_F11:
			toggle_fullscreen()
			get_viewport().set_input_as_handled()

func toggle_fullscreen() -> void:
	var mode := DisplayServer.window_get_mode()
	if mode == DisplayServer.WINDOW_MODE_FULLSCREEN or mode == DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	else:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)

func _resolve_data_dir() -> String:
	var candidates: Array[String] = []
	var exe_dir := OS.get_executable_path().get_base_dir()
	candidates.append(exe_dir.path_join("data"))
	candidates.append(exe_dir.path_join("assets"))
	var res_dir := ProjectSettings.globalize_path("res://")
	candidates.append(res_dir.path_join("data"))
	candidates.append(res_dir.path_join("../../app/src/main/assets"))
	for c in candidates:
		var clean := c.simplify_path()
		if FileAccess.file_exists(clean.path_join("maps/blank-map.png")):
			return clean
	return ""

func _resolve_pc_maps_dir() -> String:
	var candidates: Array[String] = []
	var exe_dir := OS.get_executable_path().get_base_dir()
	candidates.append(exe_dir.path_join("data/maps_pc"))
	if not data_dir.is_empty():
		candidates.append(data_dir.path_join("maps_pc"))
	var res_dir := ProjectSettings.globalize_path("res://")
	candidates.append(res_dir.path_join("../pc_maps"))
	candidates.append(res_dir.path_join("data/maps_pc"))
	for c in candidates:
		var clean := c.simplify_path()
		if FileAccess.file_exists(clean.path_join("1-map.png")) or FileAccess.file_exists(clean.path_join("2-map.png")):
			return clean
	return ""

func resolve_map_path(file_name: String, use_pc_16_9: bool = true) -> String:
	if use_pc_16_9 and not pc_maps_dir.is_empty():
		var pc_path := pc_maps_dir.path_join(file_name)
		if FileAccess.file_exists(pc_path):
			return pc_path
	if not data_dir.is_empty():
		return data_dir.path_join("maps/" + file_name)
	return ""

func get_active_slot_key_labels() -> PackedStringArray:
	if int(prefs.get("keybind_scheme", 0)) == 1:
		return PackedStringArray(["1 / Q", "2 / W", "3 / E", "4 / R"])
	return PackedStringArray(["1", "2", "3", "4"])

func load_external_texture(rel_path: String) -> ImageTexture:
	if data_dir.is_empty():
		return null
	var full := data_dir.path_join(rel_path)
	if not FileAccess.file_exists(full):
		return null
	var img := Image.new()
	if img.load(full) != OK:
		return null
	return ImageTexture.create_from_image(img)

func load_map_preview(map_id: int) -> ImageTexture:
	if map_id <= 0:
		return load_external_texture("maps/random-map.png")
	var pc_img_path := resolve_map_path("%d-image.png" % map_id, true)
	if not pc_img_path.is_empty() and FileAccess.file_exists(pc_img_path):
		var img := Image.new()
		if img.load(pc_img_path) == OK:
			return ImageTexture.create_from_image(img)
	var tex := load_external_texture("maps/%d-image.png" % map_id)
	if tex != null:
		return tex
	return load_external_texture("maps/%d-map.png" % map_id)

func save_prefs() -> void:
	var cfg := ConfigFile.new()
	for k in prefs.keys():
		cfg.set_value("prefs", k, prefs[k])
	cfg.save("user://settings.cfg")

func _load_prefs() -> void:
	var cfg := ConfigFile.new()
	if cfg.load("user://settings.cfg") != OK:
		return
	for k in prefs.keys():
		if cfg.has_section_key("prefs", k):
			prefs[k] = cfg.get_value("prefs", k, prefs[k])

func ensure_lan_sessions() -> void:
	if lan_host == null:
		lan_host = LanProtocol.HostSession.new()
	if lan_client == null:
		lan_client = LanProtocol.ClientSession.new()

func goto_menu() -> void:
	if updater != null:
		updater.set_route_ready(false)
	if core != null:
		core.destroy_game()
	get_tree().change_scene_to_file("res://pc/main_menu.tscn")

func open_lan_lobby() -> void:
	if updater != null:
		updater.set_route_ready(false)
	ensure_lan_sessions()
	if core != null:
		core.destroy_game()
	get_tree().change_scene_to_file("res://pc/lan_lobby.tscn")

func start_2d_match(cfg: Dictionary) -> void:
	if updater != null:
		updater.set_route_ready(false)
	match_cfg = cfg.duplicate(true)
	get_tree().change_scene_to_file("res://pc/battle_2d.tscn")

# --- Automated QA screenshot hook (inert in normal runs) ---
func _parse_cli_qa() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--qa-shot="):
			_qa_shot_mode = a.substr(10)
		elif a.begins_with("--qa-out="):
			_qa_shot_out = a.substr(9)
		elif a.begins_with("--qa-lang="):
			_qa_lang_override = a.substr(10).to_lower()

func _run_qa_shot_route() -> void:
	if _qa_shot_mode == "menu" or _qa_shot_mode == "menu_en":
		_qa_shot_frames = 24
	elif _qa_shot_mode == "menu_settings":
		_qa_shot_frames = 24
	elif _qa_shot_mode == "menu_update":
		_qa_shot_frames = 180
	elif _qa_shot_mode == "2d":
		start_2d_match({
			"mode": "classic",
			"team": 0,
			"map_id": 2, # 02 Glacial Fjord (2K 16:9 full-screen zero-border showcase!)
			"seed": 20261210,
			"dots_per_team": 1000,
			"time_limit": 240,
			"ai_difficulty": 3,
			"operations_mode": 0,
			"alliances": PackedInt32Array([0, 1, 2, 3, 4, 5]),
			"tactical_flags": GameData.FLAG_KING,
			"sandbox_item": -1,
			"spectator": false,
			"qa_demo_split": true
		})
		_qa_shot_frames = 60
	elif _qa_shot_mode == "2d_large":
		start_2d_match({
			"mode": "large",
			"team": 0,
			"map_id": 55, # 55 Shipwreck Shoals (4K 4-tile 16:9 zoomed-in + minimap + Black Hole FX!)
			"seed": 20261215,
			"dots_per_team": 1500,
			"time_limit": 240,
			"ai_difficulty": 3,
			"operations_mode": 1,
			"alliances": PackedInt32Array([0, 1, 2, 3, 4, 5]),
			"tactical_flags": GameData.FLAG_KING,
			"sandbox_item": -1,
			"spectator": false,
			"qa_demo_fx": true
		})
		_qa_shot_frames = 65
	elif _qa_shot_mode == "2d_fx":
		start_2d_match({
			"mode": "sandbox",
			"team": 0,
			"map_id": 3, # 03 Basalt Lava Field
			"seed": 20261211,
			"dots_per_team": 1000,
			"time_limit": 240,
			"ai_difficulty": 3,
			"operations_mode": 1, # Conquest sites + items + black hole showcase
			"alliances": PackedInt32Array([0, 1, 2, 3, 4, 5]),
			"tactical_flags": GameData.FLAG_KING | GameData.FLAG_SANDBOX,
			"sandbox_item": 2,
			"spectator": false,
			"qa_demo_fx": true
		})
		_qa_shot_frames = 70
	elif _qa_shot_mode == "lan":
		open_lan_lobby()
		_qa_shot_frames = 30
	elif _qa_shot_mode == "2d_v216":
		start_2d_match({
			"mode": "classic",
			"team": 0,
			"map_id": 2,
			"seed": 20261217,
			"dots_per_team": 1000,
			"time_limit": 240,
			"ai_difficulty": 2,
			"operations_mode": 1,
			"alliances": PackedInt32Array([0, 1, 2, 3, 4, 5]),
			"tactical_flags": GameData.FLAG_KING | GameData.FLAG_FOG | GameData.FLAG_TERRAIN_STORM | GameData.FLAG_ENDGAME_FAIR,
			"sandbox_item": -1,
			"spectator": false,
			"qa_demo_split": true
		})
		_qa_shot_frames = 60

func _process(_delta: float) -> void:
	if _qa_shot_mode.is_empty() or _qa_shot_taken:
		return
	_qa_shot_frames -= 1
	if _qa_shot_frames <= 0:
		_qa_shot_taken = true
		call_deferred("_capture_qa_png")

func _capture_qa_png() -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	if not _qa_shot_out.is_empty() and img != null:
		var err := img.save_png(_qa_shot_out)
		print("LW_QA_SHOT mode=", _qa_shot_mode, " path=", _qa_shot_out, " err=", err, " size=", img.get_size())
	get_tree().quit(0)
