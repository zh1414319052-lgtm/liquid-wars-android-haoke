extends SceneTree

func _init() -> void:
	print("=== GDExt Smoke Test Start ===")
	if not ClassDB.class_exists(&"LiquidWarsCore"):
		push_error("LiquidWarsCore class not registered!")
		quit(1)
		return
	var core = ClassDB.instantiate(&"LiquidWarsCore")
	if core == null:
		push_error("Failed to instantiate LiquidWarsCore")
		quit(1)
		return
	var assets_dir := "D:/浩科软件优化/液态战争重制版_Liquid Wars OS/源码/app/src/main/assets"
	var ok_assets: bool = core.init_assets(assets_dir)
	var ok_garden: bool = core.is_garden_valid()
	print("init_assets=", ok_assets, " is_garden_valid=", ok_garden)
	if not ok_assets or not ok_garden:
		push_error("Assets or garden3d invalid!")
		quit(2)
		return

	# 2D Classic + Master AI test
	var ok_2d: bool = core.create_2d(0, 1, 20261210, 400)
	core.set_ai_difficulty(3)
	core.configure_modes(5, -1)
	var map_info: PackedInt32Array = core.get_map_info()
	var init_pos: PackedInt32Array = core.get_initial_positions()
	core.step_dots(20)
	var ai_targets: PackedInt32Array = core.update_ai_targets(62, 3)
	var pbuf: PackedFloat32Array = core.get_2d_particles_buffer(0, false, 1.0, 4096)
	var visible_dots: int = core.get_last_visible_dots()
	var scores: PackedInt32Array = core.get_team_scores()
	var modes: PackedInt32Array = core.get_modes_snapshot()
	print("2D ok=", ok_2d, " map=", map_info, " init_pos_len=", init_pos.size(),
		" ai_len=", ai_targets.size(), " pbuf=", pbuf.size(), " visible=", visible_dots,
		" scores=", scores, " modes_len=", modes.size())
	core.destroy_game()

	# 3D Expedition test
	var ok_3d: bool = core.create_expedition(0, 6, 20261210)
	core.set_ai_difficulty(3)
	core.configure_modes(15, -1)
	core.step_dots(15)
	var gframe: PackedFloat32Array = core.godot_frame(900.0, 600.0, 800.0, 450.0, false)
	var fog: PackedByteArray = core.godot_fog(-1)
	var storm: PackedFloat32Array = core.godot_storm()
	var exp_snap: PackedInt32Array = core.get_expedition_snapshot()
	var origin: PackedInt32Array = core.godot_sample_origin()
	print("3D ok=", ok_3d, " gframe_len=", gframe.size(), " gframe_count=", (int(gframe[0]) if gframe.size() > 0 else -1),
		" fog_len=", fog.size(), " storm=", storm, " exp_snap_len=", exp_snap.size(), " origin=", origin)
	core.destroy_game()
	print("=== GDExt Smoke Test PASSED ===")
	quit(0)
