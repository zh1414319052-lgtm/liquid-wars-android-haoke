# SPDX-License-Identifier: GPL-3.0-or-later
# Shared PC Controls, Keybinds & Graphics Settings UI Builder (used by Main Menu & 2D Battle).
class_name PcSettingsUI
extends RefCounted

static func _app() -> Node:
	var ml := Engine.get_main_loop()
	if ml is SceneTree:
		return (ml as SceneTree).root.get_node_or_null("/root/App")
	return null

static func populate_controls_and_graphics(parent: VBoxContainer, on_changed: Callable = Callable()) -> void:
	var app := _app()
	if app == null:
		return
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 18)
	grid.add_theme_constant_override("v_separation", 10)
	parent.add_child(grid)

	# 1. Mouse Command Mode
	_add_label(grid, GameData.t("鼠标指挥模式", "Mouse Command Mode"))
	var opt_ctrl := OptionButton.new()
	opt_ctrl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	opt_ctrl.add_item(GameData.t("RTS 精准点控 + 拖拽微调（推荐，松手继续进军）", "RTS Point-Click + Drag (Recommended)"))
	opt_ctrl.add_item(GameData.t("经典 PC 自由悬停跟随（指针滑到哪兵流跟到哪）", "Classic PC Hover-Follow (Zero-Click Steer)"))
	opt_ctrl.selected = clampi(int(app.prefs.get("control_mode", 0)), 0, 1)
	opt_ctrl.item_selected.connect(func(idx: int) -> void:
		app.prefs["control_mode"] = idx
		app.save_prefs()
		if on_changed.is_valid(): on_changed.call()
	)
	grid.add_child(opt_ctrl)

	# 2. Hotkey Scheme (Zero-Conflict RTS vs MOBA QWER)
	_add_label(grid, GameData.t("键盘热键方案", "Hotkey Scheme"))
	var opt_key := OptionButton.new()
	opt_key.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	opt_key.add_item(GameData.t("RTS 零冲突方案（WASD 移镜 · 1/2/3/4 主动道具）", "RTS Zero-Conflict (WASD Pan · 1/2/3/4 Items)"))
	opt_key.add_item(GameData.t("MOBA 技能方案（Q/W/E/R + 1~4 道具 · 方向键/边缘移镜）", "MOBA Scheme (Q/W/E/R Items · Arrows/Edge Pan)"))
	opt_key.selected = clampi(int(app.prefs.get("keybind_scheme", 0)), 0, 1)
	opt_key.item_selected.connect(func(idx: int) -> void:
		app.prefs["keybind_scheme"] = idx
		app.save_prefs()
		if on_changed.is_valid(): on_changed.call()
	)
	grid.add_child(opt_key)

	# 3. Graphics Quality Preset
	_add_label(grid, GameData.t("PC 画质档位", "PC Graphics Preset"))
	var opt_q := OptionButton.new()
	opt_q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	opt_q.add_item(GameData.t("均衡画质（核显省电）", "Balanced (iGPU)"))
	opt_q.add_item(GameData.t("高画质（1280×720 流体）", "High (720p Fluid)"))
	opt_q.add_item(GameData.t("极致画质（2K/4K 全清 + 极致流体）", "Ultra (2K/4K + Ultra Fluid)"))
	opt_q.selected = clampi(int(app.prefs.get("quality_preset", 2)), 0, 2)
	opt_q.item_selected.connect(func(idx: int) -> void:
		app.prefs["quality_preset"] = idx
		app.save_prefs()
		if on_changed.is_valid(): on_changed.call()
	)
	grid.add_child(opt_q)

	# 4. Camera Pan Speed
	_add_label(grid, GameData.t("镜头平移灵敏度", "Camera Pan Speed"))
	var opt_cam := OptionButton.new()
	opt_cam.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var cam_vals := [0.7, 1.0, 1.4]
	opt_cam.add_item(GameData.t("温和 (0.7x)", "Gentle (0.7x)"))
	opt_cam.add_item(GameData.t("标准 (1.0x)", "Standard (1.0x)"))
	opt_cam.add_item(GameData.t("迅捷 (1.4x)", "Fast (1.4x)"))
	opt_cam.selected = _nearest_idx(cam_vals, float(app.prefs.get("cam_speed", 1.0)))
	opt_cam.item_selected.connect(func(idx: int) -> void:
		app.prefs["cam_speed"] = cam_vals[idx]
		app.save_prefs()
		if on_changed.is_valid(): on_changed.call()
	)
	grid.add_child(opt_cam)

	# 5. Wheel Zoom Sensitivity
	_add_label(grid, GameData.t("滚轮缩放灵敏度", "Wheel Zoom Sensitivity"))
	var opt_zoom := OptionButton.new()
	opt_zoom.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var z_vals := [0.8, 1.0, 1.3]
	opt_zoom.add_item(GameData.t("精细 (0.8x)", "Fine (0.8x)"))
	opt_zoom.add_item(GameData.t("标准 (1.0x)", "Standard (1.0x)"))
	opt_zoom.add_item(GameData.t("快速 (1.3x)", "Rapid (1.3x)"))
	opt_zoom.selected = _nearest_idx(z_vals, float(app.prefs.get("zoom_sens", 1.0)))
	opt_zoom.item_selected.connect(func(idx: int) -> void:
		app.prefs["zoom_sens"] = z_vals[idx]
		app.save_prefs()
		if on_changed.is_valid(): on_changed.call()
	)
	grid.add_child(opt_zoom)

	# 6. Toggles Row (Edge Panning, Double-Click Merge, Biome Ambience)
	var toggles := HBoxContainer.new()
	toggles.add_theme_constant_override("separation", 18)
	parent.add_child(toggles)

	var chk_edge := CheckBox.new()
	chk_edge.text = GameData.t("屏幕边缘滚屏（4倍大图/放大时）", "Edge Panning")
	chk_edge.button_pressed = bool(app.prefs.get("edge_pan", true))
	chk_edge.toggled.connect(func(v: bool) -> void:
		app.prefs["edge_pan"] = v
		app.save_prefs()
		if on_changed.is_valid(): on_changed.call()
	)
	toggles.add_child(chk_edge)

	var chk_dbl := CheckBox.new()
	chk_dbl.text = GameData.t("左键双击一键合兵", "Double-Click Merge")
	chk_dbl.button_pressed = bool(app.prefs.get("dblclick_merge", true))
	chk_dbl.toggled.connect(func(v: bool) -> void:
		app.prefs["dblclick_merge"] = v
		app.save_prefs()
		if on_changed.is_valid(): on_changed.call()
	)
	toggles.add_child(chk_dbl)

	var chk_amb := CheckBox.new()
	chk_amb.text = GameData.t("地形动态氛围粒子", "Biome Ambience")
	chk_amb.button_pressed = bool(app.prefs.get("ambient_fx", true))
	chk_amb.toggled.connect(func(v: bool) -> void:
		app.prefs["ambient_fx"] = v
		app.save_prefs()
		if on_changed.is_valid(): on_changed.call()
	)
	toggles.add_child(chk_amb)

static func build_keymap_summary_text() -> String:
	var app := _app()
	var is_moba := (int(app.prefs.get("keybind_scheme", 0)) == 1) if app != null else false
	if is_moba:
		return GameData.t(
			"【当前：MOBA 技能方案】\n" +
			"• 左键单击/拖动：下达持续行军点或微调；右键单击：添加/移除 2~5 点功率图均分锚点；F 切换悬停跟随\n" +
			"• Space：一键合兵至光标  • S：原地收缩驻守  • X：光标处展开 3/5 点包抄阵型  • F1~F5：定锚点 1~5\n" +
			"• Q / W / E / R（或 1~4）：极寒冻结 / 净化解冻 / 引力黑洞 / 半数蒸发\n" +
			"• 方向键 / 中键拖拽 / 边缘滚屏：平移镜头  • 滚轮：光标中心缩放  • H 回城聚焦  • C 镜头跟随\n" +
			"• 小地图：左键瞬移镜头，右键直接下令行军/分兵  • Tab（按住）：战况记分板  • P 暂停 · F11 全屏 · Esc 菜单",
			"[Active: MOBA Scheme]\n" +
			"• Left Click/Drag: Rally & Steer  • Right Click: 2-5 Equal Split Anchors  • F: Toggle Hover-Follow\n" +
			"• Space: Merge to Cursor  • S: Hold/Regroup  • X: 3/5-Point Flanking Spread  • F1-F5: Place Anchor 1-5\n" +
			"• Q/W/E/R (or 1-4): Freeze / Cleanse / Black Hole / Half Evaporate\n" +
			"• Arrows / Middle-Drag / Edge-Pan: Camera Pan  • Wheel: Cursor Zoom  • H: Home  • C: Follow\n" +
			"• Minimap: Left Jump, Right Direct Command  • Tab (Hold): Live Scoreboard  • P Pause / F11 Fullscreen / Esc Menu"
		)
	return GameData.t(
		"【当前：RTS 零冲突方案（推荐）】\n" +
		"• 左键单击/拖动：下达持续行军点（松手继续进军不累手）；右键单击：添加/移除 2~5 枚均分锚点；F 切换悬停跟随\n" +
		"• Space：一键合兵至光标  • G（经典全览亦可用 S / Shift+S）：原地收缩驻守  • X：光标处 3/5 点包抄阵型  • F1~F5：定位锚点 1~5\n" +
		"• 1 / 2 / 3 / 4（小键盘 1~4 / 鼠标侧键）：极寒冻结 / 净化解冻 / 引力黑洞 / 半数蒸发（绝不与 WASD 冲突！）\n" +
		"• WASD / 方向键 / 中键拖拽 / 边缘滚屏：平移镜头  • 滚轮：光标中心无级缩放  • H 回城聚焦  • C 镜头跟随\n" +
		"• Q：快捷瞬移瞄准/响应待选卡牌  • 小地图：左键瞬移镜头，右键直接下令行军/分兵  • Tab（按住）：高清战况记分板\n" +
		"• 系统控制：P 暂停对局 · F11 全屏切换 · Esc 取消瞄准或打开菜单",
		"[Active: RTS Zero-Conflict Scheme (Recommended)]\n" +
		"• Left Click/Drag: Persistent Rally & Steer  • Right Click: 2-5 Equal Split Anchors  • F: Toggle Hover-Follow\n" +
		"• Space: Merge to Cursor  • G (or S in full-view / Shift+S): Hold/Regroup  • X: 3/5-Point Spread  • F1-F5: Anchor 1-5\n" +
		"• 1 / 2 / 3 / 4 (Numpad / Mouse Side): Freeze / Cleanse / Black Hole / Evaporate (Zero WASD conflict!)\n" +
		"• WASD / Arrows / Middle-Drag / Edge-Pan: Camera Pan  • Wheel: Cursor Zoom  • H: Center Army  • C: Follow\n" +
		"• Q: Quick Blink Aim  • Minimap: Left Jump, Right Command  • Tab (Hold): Scoreboard  • P Pause / F11 / Esc Menu"
	)

static func _add_label(parent: Control, text: String) -> void:
	var lbl := Label.new()
	lbl.text = text
	lbl.add_theme_font_override("font", GameData.get_bold_font())
	lbl.add_theme_font_size_override("font_size", 14)
	lbl.add_theme_color_override("font_color", Color(0.88, 0.95, 0.92))
	parent.add_child(lbl)

static func _nearest_idx(vals: Array, cur: float) -> int:
	var best := 1
	var best_d := 999.0
	for i in range(vals.size()):
		var d := absf(float(vals[i]) - cur)
		if d < best_d:
			best_d = d
			best = i
	return best
