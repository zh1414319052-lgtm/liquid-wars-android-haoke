# SPDX-License-Identifier: GPL-3.0-or-later
# Windows PC Main Menu: Live particle backdrop, 5 balanced 2D/LAN/Sandbox mode cards, match setup modal & controls dialog.
extends Control

class LiveBackdrop extends Control:
	var _pts: Array[Vector2] = []
	var _vels: Array[Vector2] = []
	var _cols: Array[Color] = []
	var _time: float = 0.0

	var _bg_shader_rect: ColorRect = null
	var _bg_shader_mat: ShaderMaterial = null

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		_bg_shader_rect = ColorRect.new()
		_bg_shader_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
		_bg_shader_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_bg_shader_mat = ShaderMaterial.new()
		_bg_shader_mat.shader = preload("res://pc/shaders/menu_fluid_bg.gdshader")
		_bg_shader_rect.material = _bg_shader_mat
		add_child(_bg_shader_rect)

		var rng := RandomNumberGenerator.new()
		rng.seed = 20261210
		for i in range(110):
			_pts.append(Vector2(rng.randf_range(0.0, 1600.0), rng.randf_range(0.0, 900.0)))
			var ang := rng.randf_range(0.0, TAU)
			var spd := rng.randf_range(10.0, 28.0)
			_vels.append(Vector2(cos(ang), sin(ang)) * spd)
			var c: Color = GameData.TEAM_COLORS[i % 6]
			_cols.append(Color(c.r, c.g, c.b, rng.randf_range(0.14, 0.30)))

	func _process(delta: float) -> void:
		_time += delta
		if _bg_shader_mat != null:
			_bg_shader_mat.set_shader_parameter("time_sec", _time)
		var sz := size
		if sz.x < 10.0 or sz.y < 10.0:
			return
		var attractors := [
			Vector2(sz.x * (0.22 + 0.08 * sin(_time * 0.45)), sz.y * (0.30 + 0.12 * cos(_time * 0.35))),
			Vector2(sz.x * (0.78 + 0.09 * cos(_time * 0.38)), sz.y * (0.68 + 0.10 * sin(_time * 0.42))),
			Vector2(sz.x * (0.52 + 0.12 * sin(_time * 0.28 + 1.4)), sz.y * (0.48 + 0.14 * cos(_time * 0.31)))
		]
		for i in range(_pts.size()):
			var target: Vector2 = attractors[i % 3]
			var to_t := (target - _pts[i]).normalized()
			_vels[i] = (_vels[i] + to_t * (24.0 * delta)).limit_length(42.0)
			_pts[i] += _vels[i] * delta
			if _pts[i].x < -20.0: _pts[i].x = sz.x + 20.0
			elif _pts[i].x > sz.x + 20.0: _pts[i].x = -20.0
			if _pts[i].y < -20.0: _pts[i].y = sz.y + 20.0
			elif _pts[i].y > sz.y + 20.0: _pts[i].y = -20.0
		queue_redraw()

	func _draw() -> void:
		for i in range(_pts.size()):
			draw_circle(_pts[i], 2.4 + float(i % 4) * 0.9, _cols[i])

var _modal_layer: Control = null
var _setup_preview: TextureRect = null
var _modal_is_update: bool = false
var _auto_update_started: bool = false

func _ready() -> void:
	theme = GameData.get_theme()
	if App.updater != null:
		if not App.updater.auto_offer_ready.is_connected(_on_auto_update_offer):
			App.updater.auto_offer_ready.connect(_on_auto_update_offer)
		if not App.updater.manual_check_finished.is_connected(_on_manual_update_finished):
			App.updater.manual_check_finished.connect(_on_manual_update_finished)
	_rebuild_ui()
	if App._qa_shot_mode == "menu_settings":
		call_deferred("_show_controls_modal")
	elif App._qa_shot_mode == "menu_update":
		call_deferred("_run_qa_manual_update_check")
	elif App._qa_shot_mode.is_empty():
		call_deferred("_start_menu_update_lifecycle")

func _exit_tree() -> void:
	if App.updater != null:
		App.updater.set_route_ready(false)
		if App.updater.auto_offer_ready.is_connected(_on_auto_update_offer):
			App.updater.auto_offer_ready.disconnect(_on_auto_update_offer)
		if App.updater.manual_check_finished.is_connected(_on_manual_update_finished):
			App.updater.manual_check_finished.disconnect(_on_manual_update_finished)

func _start_menu_update_lifecycle() -> void:
	if _auto_update_started or App.updater == null:
		return
	_auto_update_started = true
	if _modal_layer == null or not _modal_layer.visible:
		App.updater.set_route_ready(true)
		App.updater.check(false)

func _run_qa_manual_update_check() -> void:
	if App.core != null and App.core.has_method("get_exe_authenticode_json"):
		print("LW_QA_AUTHENTICODE ", App.core.get_exe_authenticode_json(""))
	if App.updater != null:
		App.updater.set_window_focused(true)
		App.updater.set_route_ready(true)
	_on_manual_update_check()

func _rebuild_ui() -> void:
	for c in get_children():
		c.queue_free()

	var bg := LiveBackdrop.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 42)
	margin.add_theme_constant_override("margin_right", 42)
	margin.add_theme_constant_override("margin_top", 28)
	margin.add_theme_constant_override("margin_bottom", 24)
	add_child(margin)

	var root_box := VBoxContainer.new()
	root_box.add_theme_constant_override("separation", 20)
	margin.add_child(root_box)

	# --- Top Brand Header ---
	var header := HBoxContainer.new()
	header.add_theme_constant_override("separation", 16)
	root_box.add_child(header)

	var icon_tex = load("res://pc/icon.png")
	if icon_tex is Texture2D:
		var icon_rect := TextureRect.new()
		icon_rect.texture = icon_tex
		icon_rect.custom_minimum_size = Vector2(58, 58)
		icon_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		header.add_child(icon_rect)

	var title_col := VBoxContainer.new()
	title_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title_col)

	var lbl_title := Label.new()
	lbl_title.text = GameData.app_display_name()
	lbl_title.add_theme_font_override("font", GameData.get_bold_font())
	lbl_title.add_theme_font_size_override("font_size", 30)
	lbl_title.add_theme_color_override("font_color", Color(0.97, 0.99, 0.95))
	title_col.add_child(lbl_title)

	var lbl_sub := Label.new()
	lbl_sub.text = GameData.t(
		"Windows PC 电脑版 v%s · 2K/4K 16:9 满屏地图 · 镜面液态水银 · 键鼠 2~5 点均分 · 宗师级 AI · 跨平台 Wi-Fi 联机" % GameData.APP_VERSION,
		"Windows PC Edition v%s · 2K/4K 16:9 Maps · Liquid Chrome · 2-5 Point Split · Master AI · Cross-Platform LAN" % GameData.APP_VERSION
	)
	lbl_sub.add_theme_font_size_override("font_size", 14)
	lbl_sub.add_theme_color_override("font_color", Color(0.64, 0.84, 0.78))
	title_col.add_child(lbl_sub)

	var top_btns := HBoxContainer.new()
	top_btns.add_theme_constant_override("separation", 10)
	top_btns.alignment = BoxContainer.ALIGNMENT_END
	header.add_child(top_btns)

	var btn_qual := Button.new()
	var q_labels := [GameData.t("画质：均衡", "GFX: Med"), GameData.t("画质：高", "GFX: High"), GameData.t("画质：极致", "GFX: Ultra")]
	btn_qual.text = q_labels[clampi(int(App.prefs.get("quality_preset", 2)), 0, 2)]
	btn_qual.pressed.connect(func() -> void:
		var next_q := (int(App.prefs.get("quality_preset", 2)) + 1) % 3
		App.prefs["quality_preset"] = next_q
		App.save_prefs()
		btn_qual.text = q_labels[next_q]
	)
	top_btns.add_child(btn_qual)

	var btn_controls := Button.new()
	btn_controls.text = GameData.t("键鼠与设置", "Controls & Settings")
	btn_controls.pressed.connect(_show_controls_modal)
	top_btns.add_child(btn_controls)

	var btn_mute := Button.new()
	btn_mute.text = GameData.t("音效：关" if App.audio.muted else "音效：开", "SFX: Off" if App.audio.muted else "SFX: On")
	btn_mute.pressed.connect(func() -> void:
		App.audio.muted = not App.audio.muted
		App.prefs["muted"] = App.audio.muted
		App.save_prefs()
		btn_mute.text = GameData.t("音效：关" if App.audio.muted else "音效：开", "SFX: Off" if App.audio.muted else "SFX: On")
	)
	top_btns.add_child(btn_mute)

	var btn_lang := Button.new()
	btn_lang.text = "EN / 中"
	btn_lang.pressed.connect(func() -> void:
		GameData.is_zh = not GameData.is_zh
		get_window().title = GameData.window_title_text()
		_rebuild_ui()
	)
	top_btns.add_child(btn_lang)

	var btn_full := Button.new()
	btn_full.text = GameData.t("全屏 (F11)", "Fullscreen (F11)")
	btn_full.pressed.connect(App.toggle_fullscreen)
	top_btns.add_child(btn_full)

	# --- Balanced 2 + 3 Mode Cards Layout (Top 2 Hero Cards + Bottom 3 Utility Cards, Zero Empty Slot!) ---
	var cards_wrap := VBoxContainer.new()
	cards_wrap.size_flags_vertical = Control.SIZE_EXPAND_FILL
	cards_wrap.add_theme_constant_override("separation", 20)
	root_box.add_child(cards_wrap)

	var top_cards := HBoxContainer.new()
	top_cards.size_flags_vertical = Control.SIZE_EXPAND_FILL
	top_cards.size_flags_stretch_ratio = 1.08
	top_cards.add_theme_constant_override("separation", 20)
	cards_wrap.add_child(top_cards)

	_add_mode_card(top_cards,
		GameData.t("经典对战", "Classic Battle"),
		GameData.t("59 张 2K 16:9 电脑版地图", "59 × 2K 16:9 Maps"),
		GameData.t("全新 2560×1440 真 16:9 满屏零黑边立体沙盘地图 + 镜面液态水银流场！支持 RTS 单击行军、右键 2~5 点均分、X 快捷包抄、F 悬停跟随与 1~4 零冲突热键。",
			"Fresh 2560×1440 true 16:9 borderless diorama maps + Liquid Chrome fluid! RTS point-click rally, Right-click 2-5 split, X spread, F hover-follow & 1-4 hotkeys."),
		Color(0.32, 0.86, 0.56),
		GameData.t("开始配置 / 开战", "Configure & Play"),
		func() -> void: _show_classic_setup("classic")
	)

	_add_mode_card(top_cards,
		GameData.t("据点争夺", "Conquest Mode"),
		GameData.t("占点产兵 · 180 分制胜", "Capture & Produce"),
		GameData.t("直达据点争夺玩法！占领地图战略据点可持续产兵（上限初始 2 倍）并累计控点分，率先达 180 分或全歼敌军获胜；支持搭配 2D 迷雾与风暴圈。",
			"Jump straight into Conquest! Hold strategic sites to grow troops (up to 2x start) and earn control points. First to 180 or elimination wins."),
		Color(0.32, 0.82, 0.94),
		GameData.t("进入据点争夺", "Play Conquest"),
		func() -> void: _show_classic_setup("conquest")
	)

	_add_mode_card(top_cards,
		GameData.t("4 倍超大地图", "4x Large Maps"),
		GameData.t("10 张 4K 16:9 宏大战场", "10 × 4K 16:9 Maps"),
		GameData.t("3840×2160 四瓦片超清 16:9 宏大战场（1920×1080 逻辑网格），支持光标中心无级缩放、WASD / 中键 / 边缘滚屏与小地图右键直接下令！",
			"3840×2160 4K tiled 16:9 terrain (1920×1080 grid) with cursor zoom, WASD/middle/edge panning & RTS minimap right-click orders."),
		Color(0.95, 0.76, 0.34),
		GameData.t("选择 4 倍大图", "Choose Large Map"),
		func() -> void: _show_classic_setup("large")
	)

	var bot_cards := HBoxContainer.new()
	bot_cards.size_flags_vertical = Control.SIZE_EXPAND_FILL
	bot_cards.size_flags_stretch_ratio = 0.92
	bot_cards.add_theme_constant_override("separation", 20)
	cards_wrap.add_child(bot_cards)

	_add_mode_card(bot_cards,
		GameData.t("Wi-Fi 局域网联机", "Wi-Fi LAN Multiplayer"),
		GameData.t("兼容安卓 2.15/2.16 同局", "Android 2.15/2.16 LAN"),
		GameData.t("同 Wi-Fi 下电脑建房手机加入，或电脑自动发现 / IP 直连手机房间（TCP 51055 + UDP 51056，协议 33），零账号纯本地低延迟联机。",
			"Host or join rooms across Windows PC & Android 2.15/2.16 on the same LAN (TCP 51055 + UDP 51056, proto 33) with zero account required."),
		Color(0.98, 0.54, 0.44),
		GameData.t("进入局域网大厅", "Open LAN Lobby"),
		func() -> void: App.open_lan_lobby()
	)

	_add_mode_card(bot_cards,
		GameData.t("道具图鉴与沙盒", "Item Guide & Sandbox"),
		GameData.t("23 种道具 · 一键召唤试玩", "23 Items · Instant Tryout"),
		GameData.t("查阅全部 20 种地图道具与黑洞 / 冻结 / 净化 / 蒸发机制，并可直接启动沙盒战场，在右侧面板无限召唤任意道具实战测试。",
			"Browse all 20 map items & active abilities, or launch the Sandbox arena to spawn any item on demand."),
		Color(0.56, 0.90, 0.78),
		GameData.t("打开图鉴 / 沙盒", "Open Guide & Sandbox"),
		func() -> void: _show_item_guide_modal()
	)

	_add_mode_card(bot_cards,
		GameData.t("观战 AI 混战", "Watch AI Battle"),
		GameData.t("宗师 AI 全图对抗", "Master AI Spectate"),
		GameData.t("纯观战上帝视角，可查看全图隐身与各方阵型，支持自由切换 0.5x~2x 推演倍速，检验宗师级 AI 博弈与道具对抗。",
			"Pure spectator camera with full vision and speed controls to watch Master AI armies clash and counter each other."),
		Color(0.76, 0.54, 0.98),
		GameData.t("开启观战", "Watch Match"),
		func() -> void: _show_classic_setup("watch")
	)

	# --- Bottom Status & Links Bar ---
	var footer_panel := PanelContainer.new()
	footer_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.06, 0.13, 0.16, 0.88), Color(0.18, 0.34, 0.36, 0.7), 10, 1, 16, 10))
	root_box.add_child(footer_panel)

	var footer := HBoxContainer.new()
	footer.add_theme_constant_override("separation", 16)
	footer_panel.add_child(footer)

	var status_lbl := Label.new()
	status_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var core_ok := App.core != null and App.assets_ready
	status_lbl.text = GameData.t(
		"● 本地游玩 · 原生 C++ 核心：%s · 59 张 2K/4K 16:9 电脑端地图就绪 · GPL-3.0 开源免费" % ("就绪" if core_ok else "未找到资源"),
		"● Offline Ready · Native C++ Core: %s · 59 × 2K/4K 16:9 PC Maps Ready · GPL-3.0" % ("OK" if core_ok else "Missing")
	)
	status_lbl.add_theme_font_size_override("font_size", 13)
	status_lbl.add_theme_color_override("font_color", Color(0.58, 0.88, 0.72) if core_ok else Color(0.98, 0.56, 0.44))
	footer.add_child(status_lbl)

	var btn_update := Button.new()
	btn_update.text = GameData.t("检查更新", "Check for Updates")
	btn_update.pressed.connect(_on_manual_update_check)
	footer.add_child(btn_update)

	var btn_whats_new := Button.new()
	btn_whats_new.text = GameData.t("关于与 2.16", "About & 2.16")
	btn_whats_new.pressed.connect(_show_changelog_modal)
	footer.add_child(btn_whats_new)

	var btn_site := Button.new()
	btn_site.text = GameData.t("浩科工具站", "Haoke Tools")
	btn_site.pressed.connect(func() -> void: OS.shell_open(GameData.HAOKE_HOME_URL))
	footer.add_child(btn_site)

	var btn_quit := Button.new()
	btn_quit.text = GameData.t("退出游戏", "Exit")
	btn_quit.pressed.connect(func() -> void: get_tree().quit(0))
	footer.add_child(btn_quit)

	# Overlay layer for modals
	_modal_layer = Control.new()
	_modal_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	_modal_layer.visible = false
	add_child(_modal_layer)

func _add_mode_card(parent: Control, title: String, badge: String, desc: String, accent: Color, btn_text: String, on_click: Callable, enabled: bool = true) -> void:
	var panel := PanelContainer.new()
	panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	panel.add_theme_stylebox_override("panel", GameData.make_stylebox(
		Color(0.08, 0.17, 0.21, 0.90),
		Color(accent.r, accent.g, accent.b, 0.55),
		14, 1, 20, 18
	))
	parent.add_child(panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 10)
	panel.add_child(vbox)

	var top_row := HBoxContainer.new()
	vbox.add_child(top_row)

	var bar := ColorRect.new()
	bar.color = accent
	bar.custom_minimum_size = Vector2(5, 24)
	top_row.add_child(bar)

	var sp := Control.new()
	sp.custom_minimum_size = Vector2(8, 0)
	top_row.add_child(sp)

	var lbl_t := Label.new()
	lbl_t.text = title
	lbl_t.add_theme_font_override("font", GameData.get_bold_font())
	lbl_t.add_theme_font_size_override("font_size", 21)
	lbl_t.add_theme_color_override("font_color", Color(0.98, 1.0, 0.96))
	lbl_t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top_row.add_child(lbl_t)

	var badge_lbl := Label.new()
	badge_lbl.text = badge
	badge_lbl.add_theme_font_size_override("font_size", 12)
	badge_lbl.add_theme_color_override("font_color", accent.lightened(0.15))
	top_row.add_child(badge_lbl)

	var lbl_d := Label.new()
	lbl_d.text = desc
	lbl_d.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY if GameData.is_zh else TextServer.AUTOWRAP_WORD_SMART
	lbl_d.size_flags_vertical = Control.SIZE_EXPAND_FILL
	lbl_d.add_theme_font_size_override("font_size", 14)
	lbl_d.add_theme_color_override("font_color", Color(0.84, 0.92, 0.90))
	vbox.add_child(lbl_d)

	var btn := Button.new()
	btn.text = btn_text
	btn.disabled = not enabled
	btn.custom_minimum_size = Vector2(0, 40)
	btn.add_theme_stylebox_override("normal", GameData.make_stylebox(Color(accent.r * 0.34, accent.g * 0.34, accent.b * 0.34, 0.92), accent, 9, 1, 14, 8))
	btn.add_theme_stylebox_override("hover", GameData.make_stylebox(Color(accent.r * 0.50, accent.g * 0.50, accent.b * 0.50, 0.98), Color(1, 1, 1, 0.95), 9, 1, 14, 8))
	btn.pressed.connect(on_click)
	vbox.add_child(btn)

func _open_modal(title: String, min_size: Vector2 = Vector2(780, 560), is_update_modal: bool = false) -> VBoxContainer:
	for c in _modal_layer.get_children():
		c.queue_free()
	_modal_is_update = is_update_modal
	if App.updater != null and not is_update_modal:
		App.updater.set_route_ready(false)
	_modal_layer.visible = true

	var dim := ColorRect.new()
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.color = Color(0.01, 0.04, 0.05, 0.78)
	_modal_layer.add_child(dim)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	_modal_layer.add_child(center)

	var card := PanelContainer.new()
	card.custom_minimum_size = min_size
	card.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.07, 0.15, 0.19, 0.98), Color(0.42, 0.78, 0.64, 0.85), 14, 2, 24, 20))
	center.add_child(card)

	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", 14)
	card.add_child(outer)

	var hdr := HBoxContainer.new()
	outer.add_child(hdr)
	var lbl := Label.new()
	lbl.text = title
	lbl.add_theme_font_size_override("font_size", 22)
	lbl.add_theme_color_override("font_color", Color(0.95, 0.92, 0.74))
	lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hdr.add_child(lbl)

	var close_btn := Button.new()
	close_btn.text = GameData.t("关闭 (Esc)", "Close")
	close_btn.pressed.connect(_close_modal)
	hdr.add_child(close_btn)

	var sep := HSeparator.new()
	outer.add_child(sep)
	return outer

func _close_modal() -> void:
	var was_update := _modal_is_update
	_modal_is_update = false
	_modal_layer.visible = false
	for c in _modal_layer.get_children():
		c.queue_free()
	if App.updater != null:
		if was_update:
			App.updater.dismiss_current()
		App.updater.set_route_ready(true)

func _unhandled_input(event: InputEvent) -> void:
	if _modal_layer != null and _modal_layer.visible and event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		_close_modal()
		get_viewport().set_input_as_handled()

# ============================================================================
# Classic / Large / Watch Setup Modal
# ============================================================================
func _show_classic_setup(mode_kind: String) -> void:
	var heading := GameData.t("经典对战配置 (2K 16:9)", "Classic Match Setup (2K 16:9)")
	if mode_kind == "conquest":
		heading = GameData.t("据点争夺配置 (2K 16:9)", "Conquest Match Setup (2K 16:9)")
	elif mode_kind == "large":
		heading = GameData.t("4 倍超大地图配置 (4K 16:9)", "4x Large Map Setup (4K 16:9)")
	elif mode_kind == "watch":
		heading = GameData.t("观战 AI 混战配置", "AI Spectator Match Setup")

	var body := _open_modal(heading, Vector2(890, 635))

	var split := HBoxContainer.new()
	split.add_theme_constant_override("separation", 24)
	split.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(split)

	# Left: Map preview & quick switches
	var left := VBoxContainer.new()
	left.custom_minimum_size = Vector2(360, 0)
	left.add_theme_constant_override("separation", 10)
	split.add_child(left)

	var preview_frame := PanelContainer.new()
	preview_frame.custom_minimum_size = Vector2(350, 220)
	preview_frame.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.03, 0.08, 0.10, 1.0), Color(0.28, 0.50, 0.50, 0.8), 10, 1, 6, 6))
	left.add_child(preview_frame)

	_setup_preview = TextureRect.new()
	_setup_preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_setup_preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	preview_frame.add_child(_setup_preview)

	var map_opt := OptionButton.new()
	var map_ids: Array[int] = []
	if mode_kind == "large":
		for mid in range(50, 60):
			map_opt.add_item(GameData.map_name(mid))
			map_ids.append(mid)
		map_opt.selected = clampi(int(App.prefs.get("large_map_sel", 0)), 0, map_ids.size() - 1)
	else:
		for idx in range(GameData.MAPS_ZH.size()):
			map_opt.add_item(GameData.map_name(idx))
			map_ids.append(-1 if idx == 0 else idx)
		map_opt.selected = clampi(int(App.prefs.get("map_sel", 0)), 0, map_ids.size() - 1)
	left.add_child(map_opt)

	var map_nav := HBoxContainer.new()
	map_nav.add_theme_constant_override("separation", 10)
	left.add_child(map_nav)
	var btn_prev := Button.new()
	btn_prev.text = GameData.t("◀ 上一张", "◀ Prev")
	btn_prev.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var btn_next := Button.new()
	btn_next.text = GameData.t("下一张 ▶", "Next ▶")
	btn_next.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	map_nav.add_child(btn_prev)
	map_nav.add_child(btn_next)

	var update_preview := func() -> void:
		var mid: int = map_ids[map_opt.selected]
		_setup_preview.texture = App.load_map_preview(mid)
	update_preview.call()
	map_opt.item_selected.connect(func(_i: int) -> void: update_preview.call())
	btn_prev.pressed.connect(func() -> void:
		map_opt.selected = (map_opt.selected - 1 + map_ids.size()) % map_ids.size()
		update_preview.call()
	)
	btn_next.pressed.connect(func() -> void:
		map_opt.selected = (map_opt.selected + 1) % map_ids.size()
		update_preview.call()
	)

	var tip := Label.new()
	tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tip.add_theme_font_size_override("font_size", 13)
	tip.add_theme_color_override("font_color", Color(0.66, 0.82, 0.78))
	tip.text = GameData.t(
		"键鼠操作提示：\n• 左键拖动：主力实时跟随  • 右键：2~5 枚均分锚点\n• Space：合兵  • X：切换钳形/凹阵/围剿  • P：战术暂停布阵\n• [ / ]：0.5x~2x 倍速  • 1/2/3/4 或 Q/W/E/R：主动道具",
		"PC Controls:\n• Left Drag: Steer  • Right Click: 2-5 balanced split anchors\n• Space: Merge  • X: Pincer/Concave/Surround  • P: Tactical pause\n• [ / ]: 0.5x-2x speed  • 1-4 / QWER: Active items"
	)
	left.add_child(tip)

	# Right: Form controls
	var form := VBoxContainer.new()
	form.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	form.add_theme_constant_override("separation", 10)
	split.add_child(form)

	var team_opt := _add_option_row(form, GameData.t("己方阵营：", "Your Team:"))
	for t_idx in range(6):
		team_opt.add_item(GameData.team_name(t_idx))
	team_opt.selected = clampi(int(App.prefs.get("team", 0)), 0, 5)
	if mode_kind == "watch":
		team_opt.disabled = true

	var ai_opt := _add_option_row(form, GameData.t("人机难度：", "AI Difficulty:"))
	for lvl in range(4):
		ai_opt.add_item("%s — %s" % [GameData.ai_name(lvl), GameData.ai_desc(lvl)])
	ai_opt.selected = 3 if mode_kind == "watch" else clampi(int(App.prefs.get("ai_difficulty", 1)), 0, 3)

	var dots_opt := _add_option_row(form, GameData.t("每队粒子数：", "Troops / Team:"))
	for d in GameData.DOTS_OPTIONS:
		dots_opt.add_item(str(d))
	dots_opt.selected = 4 if mode_kind == "large" else clampi(int(App.prefs.get("dots_idx", 2)), 0, GameData.DOTS_OPTIONS.size() - 1)

	var time_opt := _add_option_row(form, GameData.t("对局时限：", "Time Limit:"))
	for idx in range(GameData.TIMEOUT_SECONDS.size()):
		time_opt.add_item(GameData.TIMEOUT_ZH[idx] if GameData.is_zh else GameData.TIMEOUT_EN[idx])
	time_opt.selected = clampi(int(App.prefs.get("timeout_idx", 3)), 0, GameData.TIMEOUT_SECONDS.size() - 1)

	var mode_opt := _add_option_row(form, GameData.t("胜利规则：", "Ruleset:"))
	mode_opt.add_item(GameData.t("经典歼灭（全部转化获胜）", "Classic Elimination"))
	mode_opt.add_item(GameData.t("据点争夺（占领据点产兵计分）", "Conquest (Capture Sites)"))
	mode_opt.selected = 1 if mode_kind == "conquest" else clampi(int(App.prefs.get("operations_mode", 0)), 0, 1)

	var chk_ally := CheckBox.new()
	chk_ally.text = GameData.t("2v2v2 阵营结盟（绿蓝 / 红白 / 黄紫 两两组队）", "2v2v2 Alliances (G+B / R+W / Y+P)")
	chk_ally.button_pressed = bool(App.prefs.get("alliance_paired", false))
	form.add_child(chk_ally)

	var classic_flags: int = int(App.prefs.get("classic_flags", GameData.DEFAULT_CLASSIC_FLAGS))
	var item_opt := _add_option_row(form, GameData.t("道具模式：", "Item Mode:"))
	item_opt.add_item(GameData.t("标准全道具（默认）", "Standard (All items)"))
	item_opt.add_item(GameData.t("平衡竞技（禁蒸发与回溯）", "Balanced (No Evap/Rewind)"))
	item_opt.add_item(GameData.t("无道具纯净对抗", "No Items (Pure)"))
	if (classic_flags & GameData.FLAG_NO_ITEMS) != 0:
		item_opt.selected = 2
	elif (classic_flags & GameData.FLAG_BALANCED_ITEMS) != 0:
		item_opt.selected = 1
	else:
		item_opt.selected = 0

	var chk_king := CheckBox.new()
	chk_king.text = GameData.t("启用「王核」机制（斩首敌方王核瞬间转化大片敌军）", "Enable King Core (Eliminate enemy King for massive flip)")
	chk_king.button_pressed = (classic_flags & GameData.FLAG_KING) != 0
	form.add_child(chk_king)

	var chk_gene := CheckBox.new()
	chk_gene.text = GameData.t("启用「液态基因」（开局 3 选 1 局内天赋）", "Enable Liquid Genes (Pick 1 of 3 at match start)")
	chk_gene.button_pressed = (classic_flags & GameData.FLAG_GENE) != 0 and mode_kind != "watch"
	if mode_kind == "watch":
		chk_gene.button_pressed = false
	form.add_child(chk_gene)

	var chk_fog := CheckBox.new()
	chk_fog.text = GameData.t("启用「2D 战争迷雾」（视野外笼罩暗雾，强化侦察伏击）", "Enable 2D Fog of War (Shrouds unseen enemies & items)")
	chk_fog.button_pressed = (classic_flags & GameData.FLAG_FOG) != 0 and mode_kind != "watch"
	if mode_kind == "watch":
		chk_fog.button_pressed = false
		chk_fog.disabled = true
	form.add_child(chk_fog)

	var chk_storm := CheckBox.new()
	chk_storm.text = GameData.t("启用「风暴收缩圈」（30 秒后向随机安全区持续收缩）", "Enable Shrinking Storm Ring (Closes after 30s)")
	chk_storm.button_pressed = (classic_flags & GameData.FLAG_TERRAIN_STORM) != 0
	form.add_child(chk_storm)

	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	form.add_child(spacer)

	var btn_go := Button.new()
	btn_go.text = GameData.t("立即开战", "Start Battle")
	btn_go.custom_minimum_size = Vector2(0, 48)
	btn_go.add_theme_font_size_override("font_size", 18)
	btn_go.add_theme_stylebox_override("normal", GameData.make_stylebox(Color(0.18, 0.48, 0.34, 0.96), Color(0.65, 0.95, 0.62, 1.0), 10, 2, 16, 10))
	btn_go.add_theme_stylebox_override("hover", GameData.make_stylebox(Color(0.24, 0.60, 0.42, 1.0), Color(0.86, 1.0, 0.72, 1.0), 10, 2, 16, 10))
	btn_go.pressed.connect(func() -> void:
		var chosen_map: int = map_ids[map_opt.selected]
		if chosen_map <= 0:
			var rng := RandomNumberGenerator.new()
			rng.randomize()
			chosen_map = rng.randi_range(1, 59)
		var flags := 0
		if chk_king.button_pressed: flags |= GameData.FLAG_KING
		if chk_gene.button_pressed: flags |= GameData.FLAG_GENE
		if chk_fog.button_pressed: flags |= GameData.FLAG_FOG
		if chk_storm.button_pressed: flags |= GameData.FLAG_TERRAIN_STORM
		if item_opt.selected == 1: flags |= GameData.FLAG_BALANCED_ITEMS
		elif item_opt.selected == 2: flags |= GameData.FLAG_NO_ITEMS
		App.prefs["team"] = team_opt.selected
		if mode_kind == "large":
			App.prefs["large_map_sel"] = map_opt.selected
		else:
			App.prefs["map_sel"] = map_opt.selected
		App.prefs["ai_difficulty"] = ai_opt.selected
		App.prefs["dots_idx"] = dots_opt.selected
		App.prefs["timeout_idx"] = time_opt.selected
		App.prefs["operations_mode"] = mode_opt.selected
		App.prefs["alliance_paired"] = chk_ally.button_pressed
		App.prefs["classic_flags"] = flags
		App.save_prefs()

		var alliances := PackedInt32Array([0, 0, 1, 1, 2, 2]) if chk_ally.button_pressed else PackedInt32Array([0, 1, 2, 3, 4, 5])
		var seed_val := int(Time.get_ticks_usec() % 2000000000) + 1
		App.start_2d_match({
			"mode": "classic" if mode_kind == "conquest" else mode_kind,
			"team": team_opt.selected,
			"map_id": chosen_map,
			"seed": seed_val,
			"dots_per_team": int(GameData.DOTS_OPTIONS[dots_opt.selected]),
			"time_limit": int(GameData.TIMEOUT_SECONDS[time_opt.selected]),
			"ai_difficulty": ai_opt.selected,
			"operations_mode": mode_opt.selected,
			"alliances": alliances,
			"tactical_flags": flags,
			"sandbox_item": -1,
			"spectator": (mode_kind == "watch")
		})
	)
	form.add_child(btn_go)

# ============================================================================
# Item Guide & Sandbox Launcher Modal
# ============================================================================
func _show_item_guide_modal() -> void:
	var body := _open_modal(GameData.t("道具图鉴与沙盒试玩（共 23 种）", "Item Guide & Sandbox (23 Items)"), Vector2(960, 640))

	var top_bar := HBoxContainer.new()
	top_bar.add_theme_constant_override("separation", 12)
	body.add_child(top_bar)

	var intro := Label.new()
	intro.text = GameData.t("点击任意道具右侧「进沙盒试玩」即可开局并在右侧无限召唤体验！", "Click 'Try in Sandbox' on any item to test it immediately.")
	intro.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	intro.add_theme_color_override("font_color", Color(0.72, 0.88, 0.82))
	top_bar.add_child(intro)

	var btn_free_sb := Button.new()
	btn_free_sb.text = GameData.t("直接进入自由沙盒", "Open Free Sandbox")
	btn_free_sb.pressed.connect(func() -> void: _launch_sandbox(0))
	top_bar.add_child(btn_free_sb)

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)

	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 8)
	scroll.add_child(list)

	for kind in range(GameData.ITEM_NAMES_ZH.size()):
		var row_panel := PanelContainer.new()
		row_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.09, 0.19, 0.23, 0.92), Color(0.22, 0.38, 0.42, 0.7), 10, 1, 14, 10))
		list.add_child(row_panel)

		var hbox := HBoxContainer.new()
		hbox.add_theme_constant_override("separation", 14)
		row_panel.add_child(hbox)

		var badge := PanelContainer.new()
		badge.custom_minimum_size = Vector2(46, 46)
		var c: Color = GameData.ITEM_COLORS[kind]
		badge.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(c.r * 0.28, c.g * 0.28, c.b * 0.28, 0.95), c, 10, 2, 5, 5))
		hbox.add_child(badge)
		var icon_tex: Texture2D = null
		if kind < 20:
			var loaded = load("res://assets/classic-items/item_%02d.svg" % kind)
			if loaded is Texture2D: icon_tex = loaded
		elif kind == 20:
			icon_tex = App.load_external_texture("expedition/freeze.png")
		elif kind == 21:
			icon_tex = App.load_external_texture("expedition/cleanse.png")
		elif kind == 22:
			icon_tex = App.load_external_texture("expedition/black-hole.png")
		if icon_tex != null:
			var tr := TextureRect.new()
			tr.texture = icon_tex
			tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			badge.add_child(tr)
		else:
			var bl := Label.new()
			bl.text = GameData.ITEM_SHORT_ZH[kind]
			bl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			bl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			bl.add_theme_font_size_override("font_size", 18)
			badge.add_child(bl)

		var text_col := VBoxContainer.new()
		text_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hbox.add_child(text_col)
		var l_name := Label.new()
		l_name.text = "%02d · %s" % [kind + 1, GameData.item_name(kind)]
		l_name.add_theme_font_size_override("font_size", 16)
		l_name.add_theme_color_override("font_color", c.lightened(0.25))
		text_col.add_child(l_name)

		var l_desc := Label.new()
		l_desc.text = GameData.item_desc(kind)
		l_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l_desc.add_theme_font_size_override("font_size", 13)
		l_desc.add_theme_color_override("font_color", Color(0.80, 0.88, 0.86))
		text_col.add_child(l_desc)

		var btn_try := Button.new()
		btn_try.text = GameData.t("进沙盒试玩", "Try in Sandbox")
		btn_try.custom_minimum_size = Vector2(118, 36)
		var k_cap := kind
		btn_try.pressed.connect(func() -> void: _launch_sandbox(k_cap))
		hbox.add_child(btn_try)

func _launch_sandbox(item_kind: int) -> void:
	App.start_2d_match({
		"mode": "sandbox",
		"team": 0,
		"map_id": 1,
		"seed": int(Time.get_ticks_usec() % 2000000000) + 1,
		"dots_per_team": 600,
		"time_limit": 1987200,
		"ai_difficulty": 1,
		"operations_mode": 0,
		"alliances": PackedInt32Array([0, 1, 2, 3, 4, 5]),
		"tactical_flags": GameData.FLAG_SANDBOX | GameData.FLAG_KING,
		"sandbox_item": item_kind,
		"spectator": false
	})

# ============================================================================
# Controls & Settings Modal + Changelog Modal
# ============================================================================
func _show_controls_modal() -> void:
	var body := _open_modal(GameData.t("PC 键鼠操控与画质设置", "PC Controls, Keybinds & Graphics"), Vector2(820, 590))
	var keymap_lbl := Label.new()
	keymap_lbl.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY if GameData.is_zh else TextServer.AUTOWRAP_WORD_SMART
	keymap_lbl.add_theme_font_size_override("font_size", 13)
	keymap_lbl.add_theme_color_override("font_color", Color(0.82, 0.92, 0.88))

	PcSettingsUI.populate_controls_and_graphics(body, func() -> void:
		keymap_lbl.text = PcSettingsUI.build_keymap_summary_text()
	)

	var sep := HSeparator.new()
	body.add_child(sep)

	var guide_panel := PanelContainer.new()
	guide_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	guide_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.04, 0.10, 0.14, 0.90), Color(0.28, 0.56, 0.58, 0.65), 10, 1, 14, 12))
	body.add_child(guide_panel)
	keymap_lbl.text = PcSettingsUI.build_keymap_summary_text()
	guide_panel.add_child(keymap_lbl)

func _show_changelog_modal() -> void:
	var body := _open_modal(GameData.t("关于液态战争重制版 2.16（玩法与开源说明）", "About Liquid Wars OS 2.16 (Rules & License)"), Vector2(820, 560))
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)
	var txt := Label.new()
	txt.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY if GameData.is_zh else TextServer.AUTOWRAP_WORD_SMART
	txt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	txt.add_theme_font_size_override("font_size", 14)
	txt.text = GameData.t(
		"当前版本：v%s (build %d · Windows x64 浩科优化版，非上游官方发布)\n" % [GameData.APP_VERSION, GameData.APP_VERSION_CODE] +
		"上游开源项目：xenris/liquid-wars-android（Copyright (C) 2013 Henry Shepperd · GNU GPL-3.0-or-later），原名称与商标归原权利人所有。\n" +
		"对应修改版源码仓库：https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke（自最后一次分发起至少 3 年内可免费获取完整对应源码）。\n" +
		"界面字体：Noto Sans SC Variable Font（SIL OFL 1.1 免费可商用）。安装目录附 LICENSE 与 THIRD_PARTY.md 原文。同签名覆盖安装保留用户配置。\n\n" +
		"【真实吞噬规则（并非 1:1 互换）】\n" +
		"• 每接触敌方 4 次造成 3 点伤害，血量归零后转为己方并恢复一半初始血量。\n" +
		"• 后排贴近前排伤兵的友军会持续为其回血（每步约 4% 概率）。因此拉开接触面、用两翼钳形或半月凹阵包抄，远比直冲硬碰更能以少胜多！\n\n" +
		"【v2.16 双端同步更新亮点】\n" +
		"1. 主菜单新增「据点争夺」直达卡片；2D 对局开局可选「战争迷雾」「风暴收缩圈」与三档道具模式（标准 / 平衡竞技禁蒸发与回溯 / 无道具纯净）。\n" +
		"2. 地面道具新增分类光环与两字简称，一眼辨识道具类型；残局低于 5% 残兵禁止偷大招（单机），低于 3% 雷达高亮，低于 1.5% 且 ≤40 颗持续 10 秒自动溃散归降。\n" +
		"3. 阵型与战术节奏升级：X 键循环切换「两翼钳形(2) / 半月凹阵(3) / 环形围剿(5)」，底栏新增鼠标快捷阵型按钮；单机支持 0.5x~2x 倍速（[ / ]）与 P 键非遮挡战术暂停布阵。\n" +
		"4. 交战反馈增强：多面夹击转化触发金色加强火花与「夹击! / 围杀!」浮字，顶栏显示近 3 秒净胜负变化；同步修复小地图单位点渲染偏移。\n" +
		"5. 完整兼容安卓 2.15/2.16 Wi-Fi 局域网联机（TCP 51055 / UDP 51056，协议 33，联机自动锁定 1x 与经典规则）。",
		"Version: v%s (build %d · Windows x64 Haoke Edition, unofficial modification)\n" % [GameData.APP_VERSION, GameData.APP_VERSION_CODE] +
		"Upstream: xenris/liquid-wars-android (Copyright (C) 2013 Henry Shepperd · GNU GPL-3.0-or-later).\n" +
		"Modified Source Repo: https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke (written offer valid for at least 3 years).\n" +
		"UI Font: Noto Sans SC Variable Font (SIL OFL 1.1). LICENSE & THIRD_PARTY.md are included in the install folder. Overwrite installs preserve settings.\n\n" +
		"[REAL CAPTURE RULE (NOT 1:1)]\n" +
		"• Every 4 hostile contacts deal 3 HP; at 0 HP a droplet converts with half HP.\n" +
		"• Trailing allies adjacent to injured front-line teammates continuously heal them (~4% per step). Wide concave arcs and flanking outperform raw straight-line numbers!\n\n" +
		"[v2.16 HIGHLIGHTS]\n" +
		"1. Prominent Conquest card on the main menu; optional 2D Fog of War, Shrinking Storm Ring, and 3 item modes (Standard / Balanced / No Items).\n" +
		"2. Category-colored pickup halos & short labels; solo endgame anti-steal (<5%), straggler radar (<3%), and auto-rout (<1.5% & <=40 for 10s).\n" +
		"3. Formations & pacing: X cycles Pincer (2) / Concave Arc (3) / Surround (5) plus HUD quick buttons; solo 0.5x–2x speed ([ / ]) & non-blocking P tactical pause.\n" +
		"4. Flank/crush burst callouts, boosted sparks, rolling 3s net delta chip, and minimap dot parsing fix.\n" +
		"5. Wire-compatible Wi-Fi LAN (TCP 51055 / UDP 51056, proto 33) with Android 2.15/2.16 (locked to 1x)."
	)
	scroll.add_child(txt)

	var btn_row := HBoxContainer.new()
	btn_row.add_theme_constant_override("separation", 12)
	body.add_child(btn_row)

	var btn_chk := Button.new()
	btn_chk.text = GameData.t("检查浩科版更新", "Check for Updates")
	btn_chk.pressed.connect(func() -> void:
		_close_modal()
		_on_manual_update_check()
	)
	btn_row.add_child(btn_chk)

	var btn_home := Button.new()
	btn_home.text = GameData.t("访问浩科工具站 (haoke.org)", "Visit Haoke Tools (haoke.org)")
	btn_home.pressed.connect(func() -> void: OS.shell_open(GameData.HAOKE_HOME_URL))
	btn_row.add_child(btn_home)

# ============================================================================
# Haoke Signed Client Updates v2 (Foreground Check & Explicit User Consent)
# ============================================================================
func _on_manual_update_check() -> void:
	if App.updater == null:
		return
	App.updater.set_route_ready(true)
	var body := _open_modal(GameData.t("检查更新", "Check for Updates"), Vector2(540, 220), true)
	var lbl := Label.new()
	lbl.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY if GameData.is_zh else TextServer.AUTOWRAP_WORD_SMART
	lbl.add_theme_font_size_override("font_size", 15)
	lbl.text = GameData.t(
		"正在安全核验浩科官方签名版本清单，请稍候……",
		"Verifying the signed release notice from Haoke Tools, please wait..."
	)
	body.add_child(lbl)
	App.updater.check(true)

func _on_auto_update_offer(_release: Dictionary) -> void:
	if App.updater == null:
		return
	if _modal_layer != null and _modal_layer.visible:
		return
	App.updater.present(func(rel: Dictionary) -> void:
		_show_update_available_modal(rel, false)
	, false)

func _on_manual_update_finished(result: Dictionary) -> void:
	var kind := str(result.get("kind", "error"))
	if App._qa_shot_mode == "menu_update":
		print("LW_QA_UPDATE_RESULT ", JSON.stringify(result))
	if kind == "available" and App.updater != null:
		var pres := App.updater.present(func(rel: Dictionary) -> void:
			_show_update_available_modal(rel, true)
		, true)
		if bool(pres.get("shown", false)):
			return
	_show_manual_status_modal(result)

func _show_update_available_modal(release: Dictionary, manual: bool) -> void:
	var ver_name := str(release.get("versionName", ""))
	var ver_code := int(release.get("versionCode", 0))
	var notes_dict = release.get("notes", {})
	var notes_text := ""
	if notes_dict is Dictionary:
		notes_text = str(notes_dict.get("zh" if GameData.is_zh else "en", "")).strip_edges()
		if notes_text.is_empty():
			notes_text = str(notes_dict.get("en" if GameData.is_zh else "zh", "")).strip_edges()
	var title := GameData.t(
		"发现新版本 %s" % ver_name,
		"New Version Available: %s" % ver_name
	)
	var body := _open_modal(title, Vector2(640, 380), true)

	var sub := Label.new()
	sub.add_theme_font_size_override("font_size", 14)
	sub.add_theme_color_override("font_color", Color(0.64, 0.88, 0.78))
	sub.text = GameData.t(
		"当前版本：v%s (build %d)  →  最新官方签名版本：%s (build %d)" % [GameData.APP_VERSION, GameData.APP_VERSION_CODE, ver_name, ver_code],
		"Current: v%s (build %d)  ->  Verified release: %s (build %d)" % [GameData.APP_VERSION, GameData.APP_VERSION_CODE, ver_name, ver_code]
	)
	body.add_child(sub)

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)

	var notes_lbl := Label.new()
	notes_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	notes_lbl.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY if GameData.is_zh else TextServer.AUTOWRAP_WORD_SMART
	notes_lbl.add_theme_font_size_override("font_size", 15)
	notes_lbl.text = notes_text if not notes_text.is_empty() else GameData.t("包含功能优化与问题修复，可前往浩科官网查看详情。", "Includes improvements and fixes. Open Haoke.org to view release details.")
	scroll.add_child(notes_lbl)

	var btn_row := HBoxContainer.new()
	btn_row.add_theme_constant_override("separation", 10)
	body.add_child(btn_row)

	var btn_open := Button.new()
	btn_open.text = GameData.t("前往浩科官网查看", "Open on Haoke.org")
	btn_open.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn_open.add_theme_stylebox_override("normal", GameData.make_stylebox(Color(0.18, 0.48, 0.34, 0.96), Color(0.65, 0.95, 0.62, 1.0), 9, 2, 14, 8))
	btn_open.pressed.connect(func() -> void:
		if App.updater != null:
			App.updater.open_from_user_gesture(OS.shell_open, false)
	)
	btn_row.add_child(btn_open)

	var btn_later := Button.new()
	btn_later.text = GameData.t("稍后（24小时）", "Later (24h)")
	btn_later.pressed.connect(func() -> void:
		if App.updater != null:
			App.updater.later_current()
		_close_modal()
	)
	btn_row.add_child(btn_later)

	var btn_ignore := Button.new()
	btn_ignore.text = GameData.t("忽略此版本", "Ignore Version")
	btn_ignore.pressed.connect(func() -> void:
		if App.updater != null:
			App.updater.ignore_current()
		_close_modal()
	)
	btn_row.add_child(btn_ignore)

	if manual:
		var btn_page := Button.new()
		btn_page.text = GameData.t("版本详情页", "Release Page")
		btn_page.pressed.connect(func() -> void:
			if App.updater != null:
				App.updater.open_from_user_gesture(OS.shell_open, true)
		)
		btn_row.add_child(btn_page)

func _show_manual_status_modal(result: Dictionary) -> void:
	var kind := str(result.get("kind", "error"))
	var heading := GameData.t("检查更新", "Check for Updates")
	var msg := ""
	match kind:
		"current":
			msg = GameData.t(
				"当前已是最新浩科正式版（v%s，build %d）。" % [GameData.APP_VERSION, GameData.APP_VERSION_CODE],
				"You are already on the latest Haoke release (v%s, build %d)." % [GameData.APP_VERSION, GameData.APP_VERSION_CODE]
			)
		"none", "withdrawn":
			msg = GameData.t(
				"当前暂无新的正式更新通知（当前版本 v%s）。" % GameData.APP_VERSION,
				"No new official release notice is currently published (current v%s)." % GameData.APP_VERSION
			)
		"unregistered":
			msg = GameData.t(
				"当前 Windows 正式版尚未在浩科更新通道登记发布，待正式上线后即可自动接收安全更新通知（当前版本 v%s）。" % GameData.APP_VERSION,
				"This Windows edition has not been published on the Haoke update channel yet (current v%s)." % GameData.APP_VERSION
			)
		"incompatible":
			msg = GameData.t(
				"检测到新版本，但与当前系统版本或架构不兼容，请前往浩科官网查看适配说明。",
				"A newer release exists, but it requires a different OS version or architecture. Check Haoke.org for details."
			)
		"unsupported":
			msg = GameData.t(
				"当前运行实例未携带匹配的浩科正式发布签名，已按安全策略禁用应用内更新核验。",
				"This build does not carry a matching Haoke release signature, so in-app update verification is disabled."
			)
		_:
			msg = GameData.t(
				"暂时无法连接到浩科更新服务，请稍后重试，或直接访问浩科工具站（haoke.org）查看最新版本。",
				"Could not reach the Haoke update service right now. Please try again later or visit haoke.org."
			)

	var body := _open_modal(heading, Vector2(560, 250), true)
	var lbl := Label.new()
	lbl.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY if GameData.is_zh else TextServer.AUTOWRAP_WORD_SMART
	lbl.size_flags_vertical = Control.SIZE_EXPAND_FILL
	lbl.add_theme_font_size_override("font_size", 15)
	lbl.text = msg
	body.add_child(lbl)

	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	body.add_child(row)

	var btn_web := Button.new()
	btn_web.text = GameData.t("访问浩科工具站", "Open Haoke Tools")
	btn_web.pressed.connect(func() -> void: OS.shell_open(GameData.HAOKE_HOME_URL))
	row.add_child(btn_web)

	var btn_ok := Button.new()
	btn_ok.text = GameData.t("确定", "OK")
	btn_ok.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn_ok.pressed.connect(_close_modal)
	row.add_child(btn_ok)

func _add_option_row(parent: VBoxContainer, label_text: String) -> OptionButton:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	parent.add_child(row)
	var lbl := Label.new()
	lbl.text = label_text
	lbl.custom_minimum_size = Vector2(126, 0)
	lbl.add_theme_font_size_override("font_size", 15)
	row.add_child(lbl)
	var opt := OptionButton.new()
	opt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(opt)
	return opt
