# SPDX-License-Identifier: GPL-3.0-or-later
# Cross-Platform Wi-Fi LAN Lobby (100% compatible with Android 2.15 TCP 51055 & UDP 51056).
extends Control

var host_status_lbl: Label = null
var host_slots_box: VBoxContainer = null
var btn_toggle_host: Button = null
var btn_start_lan: Button = null
var edit_room_name: LineEdit = null
var opt_map: OptionButton = null
var opt_time: OptionButton = null
var opt_dots: OptionButton = null
var opt_ai: OptionButton = null
var opt_ops: OptionButton = null
var chk_ally: CheckBox = null
var preview_rect: TextureRect = null

var client_status_lbl: Label = null
var rooms_list_box: VBoxContainer = null
var edit_ip: LineEdit = null
var btn_connect_ip: Button = null
var btn_disconnect_client: Button = null
var client_wait_lbl: Label = null

func _ready() -> void:
	theme = GameData.get_theme()
	App.ensure_lan_sessions()
	_connect_signals()
	_build_ui()
	App.lan_client.start_browsing()
	_refresh_host_ui()
	_refresh_client_ui()

func _exit_tree() -> void:
	if App.lan_client != null:
		App.lan_client.stop_browsing()
		if App.lan_client.rooms_updated.is_connected(_on_rooms_updated):
			App.lan_client.rooms_updated.disconnect(_on_rooms_updated)
		if App.lan_client.connected_ready.is_connected(_on_client_connected):
			App.lan_client.connected_ready.disconnect(_on_client_connected)
		if App.lan_client.disconnected.is_connected(_on_client_disconnected):
			App.lan_client.disconnected.disconnect(_on_client_disconnected)
		if App.lan_client.lobby_updated.is_connected(_refresh_client_ui):
			App.lan_client.lobby_updated.disconnect(_refresh_client_ui)
		if App.lan_client.match_started.is_connected(_on_client_match_started):
			App.lan_client.match_started.disconnect(_on_client_match_started)
	if App.lan_host != null:
		if App.lan_host.peers_changed.is_connected(_refresh_host_ui):
			App.lan_host.peers_changed.disconnect(_refresh_host_ui)

func _connect_signals() -> void:
	App.lan_host.peers_changed.connect(_refresh_host_ui)
	App.lan_client.rooms_updated.connect(_on_rooms_updated)
	App.lan_client.connected_ready.connect(_on_client_connected)
	App.lan_client.disconnected.connect(_on_client_disconnected)
	App.lan_client.lobby_updated.connect(_refresh_client_ui)
	App.lan_client.match_started.connect(_on_client_match_started)

func _process(_delta: float) -> void:
	if App.lan_host != null:
		App.lan_host.poll()
	if App.lan_client != null:
		App.lan_client.poll()

func _build_ui() -> void:
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.043, 0.094, 0.112)
	add_child(bg)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 36)
	margin.add_theme_constant_override("margin_right", 36)
	margin.add_theme_constant_override("margin_top", 24)
	margin.add_theme_constant_override("margin_bottom", 24)
	add_child(margin)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 16)
	margin.add_child(root)

	# Header
	var hdr := HBoxContainer.new()
	hdr.add_theme_constant_override("separation", 14)
	root.add_child(hdr)

	var btn_back := Button.new()
	btn_back.text = GameData.t("◀ 返回主菜单", "◀ Main Menu")
	btn_back.pressed.connect(func() -> void:
		if App.lan_host != null: App.lan_host.stop()
		if App.lan_client != null: App.lan_client.disconnect_tcp(false)
		App.goto_menu()
	)
	hdr.add_child(btn_back)

	var title := Label.new()
	title.text = GameData.t("Wi-Fi 局域网联机大厅 · 跨平台兼容安卓 2.15（端口 TCP 51055 / UDP 51056）",
		"Wi-Fi LAN Multiplayer Lobby · Cross-Play with Android 2.15 (TCP 51055 / UDP 51056)")
	title.add_theme_font_override("font", GameData.get_bold_font())
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color(0.96, 0.95, 0.80))
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hdr.add_child(title)

	var ip_lbl := Label.new()
	ip_lbl.text = GameData.t("本机局域网 IP：%s" % LanProtocol.primary_ip(), "Local IP: %s" % LanProtocol.primary_ip())
	ip_lbl.add_theme_font_size_override("font_size", 15)
	ip_lbl.add_theme_color_override("font_color", Color(0.56, 0.90, 0.76))
	hdr.add_child(ip_lbl)

	# Main two columns: Left = Host Room, Right = Join Room
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 24)
	cols.size_flags_vertical = Control.SIZE_EXPAND_FILL
	root.add_child(cols)

	# --- LEFT: Host a Room ---
	var host_panel := PanelContainer.new()
	host_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	host_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.07, 0.15, 0.19, 0.94), Color(0.35, 0.74, 0.58, 0.8), 14, 1, 20, 18))
	cols.add_child(host_panel)

	var hv := VBoxContainer.new()
	hv.add_theme_constant_override("separation", 10)
	host_panel.add_child(hv)

	var h_title := Label.new()
	h_title.text = GameData.t("一、创建房间（作为房主）", "1. Host a LAN Room")
	h_title.add_theme_font_size_override("font_size", 20)
	h_title.add_theme_color_override("font_color", Color(0.62, 0.94, 0.74))
	hv.add_child(h_title)

	var name_row := HBoxContainer.new()
	name_row.add_theme_constant_override("separation", 10)
	hv.add_child(name_row)
	var nl := Label.new()
	nl.text = GameData.t("房间名称：", "Room Name:")
	nl.custom_minimum_size = Vector2(96, 0)
	name_row.add_child(nl)
	edit_room_name = LineEdit.new()
	edit_room_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var saved_room := str(App.prefs.get("room_name", "")).strip_edges()
	edit_room_name.text = saved_room if not saved_room.is_empty() else GameData.t("液态战争 PC 房间", "Liquid Wars PC Room")
	name_row.add_child(edit_room_name)

	btn_toggle_host = Button.new()
	btn_toggle_host.text = GameData.t("开放局域网房间", "Open LAN Room")
	btn_toggle_host.custom_minimum_size = Vector2(150, 38)
	btn_toggle_host.pressed.connect(_on_toggle_host)
	name_row.add_child(btn_toggle_host)

	host_status_lbl = Label.new()
	host_status_lbl.add_theme_font_size_override("font_size", 14)
	host_status_lbl.add_theme_color_override("font_color", Color(0.75, 0.88, 0.86))
	hv.add_child(host_status_lbl)

	# Room settings + map preview
	var set_split := HBoxContainer.new()
	set_split.add_theme_constant_override("separation", 14)
	hv.add_child(set_split)

	var prev_box := PanelContainer.new()
	prev_box.custom_minimum_size = Vector2(210, 140)
	prev_box.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.03, 0.08, 0.10, 1.0), Color(0.26, 0.48, 0.48, 0.7), 8, 1, 4, 4))
	set_split.add_child(prev_box)
	preview_rect = TextureRect.new()
	preview_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	preview_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	prev_box.add_child(preview_rect)

	var sform := VBoxContainer.new()
	sform.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sform.add_theme_constant_override("separation", 7)
	set_split.add_child(sform)

	opt_map = _opt_row(sform, GameData.t("地图：", "Map:"))
	for i in range(GameData.MAPS_ZH.size()):
		opt_map.add_item(GameData.map_name(i))
	opt_map.selected = App.lan_host.map_selection
	opt_map.item_selected.connect(func(idx: int) -> void:
		App.lan_host.map_selection = idx
		preview_rect.texture = App.load_map_preview(-1 if idx == 0 else idx)
		App.lan_host.broadcast_room_settings()
	)
	preview_rect.texture = App.load_map_preview(-1 if opt_map.selected == 0 else opt_map.selected)

	opt_time = _opt_row(sform, GameData.t("时限：", "Time:"))
	for i in range(GameData.TIMEOUT_SECONDS.size()):
		opt_time.add_item(GameData.TIMEOUT_ZH[i] if GameData.is_zh else GameData.TIMEOUT_EN[i])
	opt_time.selected = App.lan_host.timeout_idx
	opt_time.item_selected.connect(func(idx: int) -> void:
		App.lan_host.timeout_idx = idx
		App.lan_host.broadcast_room_settings()
	)

	opt_dots = _opt_row(sform, GameData.t("兵力：", "Troops:"))
	for d in GameData.DOTS_OPTIONS:
		opt_dots.add_item(str(d))
	opt_dots.selected = 2
	opt_dots.item_selected.connect(func(idx: int) -> void:
		App.lan_host.dots_per_team = int(GameData.DOTS_OPTIONS[idx])
		App.lan_host.broadcast_room_settings()
	)

	opt_ai = _opt_row(sform, GameData.t("空位 AI：", "Bot AI:"))
	for lvl in range(4):
		opt_ai.add_item(GameData.ai_name(lvl))
	opt_ai.selected = App.lan_host.ai_difficulty
	opt_ai.item_selected.connect(func(idx: int) -> void:
		App.lan_host.ai_difficulty = idx
		App.lan_host.broadcast_room_settings()
	)

	opt_ops = _opt_row(sform, GameData.t("规则：", "Mode:"))
	opt_ops.add_item(GameData.t("经典歼灭", "Classic"))
	opt_ops.add_item(GameData.t("据点争夺", "Conquest"))
	opt_ops.selected = App.lan_host.operations_mode
	opt_ops.item_selected.connect(func(idx: int) -> void:
		App.lan_host.operations_mode = idx
		App.lan_host.broadcast_room_settings()
	)

	chk_ally = CheckBox.new()
	chk_ally.text = GameData.t("2v2v2 阵营结盟（绿蓝 / 红白 / 黄紫）", "2v2v2 Alliances")
	chk_ally.toggled.connect(func(on: bool) -> void:
		App.lan_host.alliances = PackedInt32Array([0, 0, 1, 1, 2, 2]) if on else PackedInt32Array([0, 1, 2, 3, 4, 5])
	)
	hv.add_child(chk_ally)

	var seats_lbl := Label.new()
	seats_lbl.text = GameData.t("房间 6 队席位状态：", "Room 6-Team Seats:")
	seats_lbl.add_theme_font_size_override("font_size", 14)
	hv.add_child(seats_lbl)

	host_slots_box = VBoxContainer.new()
	host_slots_box.size_flags_vertical = Control.SIZE_EXPAND_FILL
	host_slots_box.add_theme_constant_override("separation", 5)
	hv.add_child(host_slots_box)

	btn_start_lan = Button.new()
	btn_start_lan.text = GameData.t("房主开始联机对局", "Start LAN Match")
	btn_start_lan.custom_minimum_size = Vector2(0, 46)
	btn_start_lan.add_theme_font_size_override("font_size", 17)
	btn_start_lan.add_theme_stylebox_override("normal", GameData.make_stylebox(Color(0.18, 0.48, 0.34, 0.96), Color(0.65, 0.95, 0.62, 1.0), 10, 2, 14, 8))
	btn_start_lan.pressed.connect(_on_host_start_match)
	hv.add_child(btn_start_lan)

	# --- RIGHT: Join a Room ---
	var join_panel := PanelContainer.new()
	join_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	join_panel.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.07, 0.15, 0.19, 0.94), Color(0.38, 0.68, 0.92, 0.8), 14, 1, 20, 18))
	cols.add_child(join_panel)

	var jv := VBoxContainer.new()
	jv.add_theme_constant_override("separation", 12)
	join_panel.add_child(jv)

	var j_title := Label.new()
	j_title.text = GameData.t("二、加入局域网房间（手机 / 电脑均可）", "2. Join a LAN Room (Android / PC)")
	j_title.add_theme_font_size_override("font_size", 20)
	j_title.add_theme_color_override("font_color", Color(0.58, 0.86, 1.0))
	jv.add_child(j_title)

	var ip_row := HBoxContainer.new()
	ip_row.add_theme_constant_override("separation", 10)
	jv.add_child(ip_row)
	edit_ip = LineEdit.new()
	edit_ip.placeholder_text = GameData.t("手动输入房主 IP（例如 192.168.1.105）", "Enter Host IP (e.g. 192.168.1.105)")
	edit_ip.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ip_row.add_child(edit_ip)

	btn_connect_ip = Button.new()
	btn_connect_ip.text = GameData.t("直连加入", "Connect")
	btn_connect_ip.custom_minimum_size = Vector2(110, 38)
	btn_connect_ip.pressed.connect(func() -> void:
		var ip := edit_ip.text.strip_edges()
		if not ip.is_empty():
			if App.lan_host.active:
				App.lan_host.stop()
				_refresh_host_ui()
			App.lan_client.connect_to(ip, LanProtocol.PORT_TCP, ip)
			client_status_lbl.text = GameData.t("正在连接 %s ..." % ip, "Connecting to %s ..." % ip)
	)
	ip_row.add_child(btn_connect_ip)

	client_status_lbl = Label.new()
	client_status_lbl.text = GameData.t("正在自动搜索同 Wi-Fi 下的安卓/电脑房间（UDP 51056）…", "Scanning local Wi-Fi for Android/PC rooms (UDP 51056)...")
	client_status_lbl.add_theme_font_size_override("font_size", 14)
	client_status_lbl.add_theme_color_override("font_color", Color(0.74, 0.88, 0.90))
	jv.add_child(client_status_lbl)

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	jv.add_child(scroll)

	rooms_list_box = VBoxContainer.new()
	rooms_list_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	rooms_list_box.add_theme_constant_override("separation", 8)
	scroll.add_child(rooms_list_box)

	client_wait_lbl = Label.new()
	client_wait_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	client_wait_lbl.add_theme_font_size_override("font_size", 14)
	client_wait_lbl.add_theme_color_override("font_color", Color(0.95, 0.92, 0.64))
	jv.add_child(client_wait_lbl)

	btn_disconnect_client = Button.new()
	btn_disconnect_client.text = GameData.t("离开已连接的房间", "Leave Connected Room")
	btn_disconnect_client.visible = false
	btn_disconnect_client.pressed.connect(func() -> void:
		App.lan_client.disconnect_tcp(false)
		_refresh_client_ui()
	)
	jv.add_child(btn_disconnect_client)

func _opt_row(parent: VBoxContainer, lbl_txt: String) -> OptionButton:
	var r := HBoxContainer.new()
	r.add_theme_constant_override("separation", 8)
	parent.add_child(r)
	var l := Label.new()
	l.text = lbl_txt
	l.custom_minimum_size = Vector2(76, 0)
	l.add_theme_font_size_override("font_size", 14)
	r.add_child(l)
	var o := OptionButton.new()
	o.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	r.add_child(o)
	return o

func _on_toggle_host() -> void:
	if App.lan_host.active:
		App.lan_host.stop()
	else:
		if App.lan_client.is_connected_peer():
			App.lan_client.disconnect_tcp(false)
		var rname := edit_room_name.text.strip_edges()
		if rname.is_empty():
			rname = "液态战争 PC 房间"
		App.prefs["room_name"] = rname
		App.save_prefs()
		if not App.lan_host.start(rname):
			host_status_lbl.text = GameData.t("端口 51055 启动失败，请检查防火墙或是否已开房间", "Failed to bind TCP 51055")
			return
	_refresh_host_ui()
	_refresh_client_ui()

func _refresh_host_ui() -> void:
	if host_status_lbl == null:
		return
	var active := App.lan_host.active
	btn_toggle_host.text = GameData.t("关闭房间", "Close Room") if active else GameData.t("开放局域网房间", "Open LAN Room")
	btn_start_lan.disabled = not active
	if active:
		host_status_lbl.text = GameData.t(
			"● 房间已开放：%s · IP %s · 在线 %d/6 人（安卓手机可直接搜到或输入此 IP 加入）" % [App.lan_host.formatted_room_name(), LanProtocol.primary_ip(), App.lan_host.connected_count() + 1],
			"● Room Open: %s · IP %s · Players %d/6 (Android & PC can auto-discover or join via IP)" % [App.lan_host.formatted_room_name(), LanProtocol.primary_ip(), App.lan_host.connected_count() + 1]
		)
		host_status_lbl.add_theme_color_override("font_color", Color(0.56, 0.94, 0.72))
	else:
		host_status_lbl.text = GameData.t("尚未开放房间。点击「开放局域网房间」后，同 Wi-Fi 的手机和电脑即可加入。", "Room closed. Click 'Open LAN Room' so phones/PCs on Wi-Fi can join.")
		host_status_lbl.add_theme_color_override("font_color", Color(0.70, 0.80, 0.80))

	for c in host_slots_box.get_children():
		c.queue_free()
	for t in range(6):
		var seat_val := App.lan_host.teams[t]
		var who := GameData.t("房主（你）", "Host (You)") if seat_val == 0 else (GameData.t("电脑 AI（%s）" % GameData.ai_name(App.lan_host.ai_difficulty), "Bot AI") if seat_val == -1 else GameData.t("局域网玩家 #%d" % seat_val, "LAN Player #%d" % seat_val))
		var lbl := Label.new()
		lbl.text = "  ■ %s — %s" % [GameData.team_name(t), who]
		lbl.add_theme_font_size_override("font_size", 14)
		lbl.add_theme_color_override("font_color", GameData.TEAM_COLORS[t] if seat_val >= 0 else Color(0.68, 0.76, 0.76))
		host_slots_box.add_child(lbl)

func _on_host_start_match() -> void:
	if not App.lan_host.active:
		return
	var map_id := App.lan_host.map_selection
	if map_id <= 0:
		var rng := RandomNumberGenerator.new()
		rng.randomize()
		map_id = rng.randi_range(1, 59)
	var seed_val := int(Time.get_ticks_usec() % 2000000000) + 1
	App.lan_host.broadcast_start_game(seed_val, map_id)
	App.start_2d_match({
		"mode": "lan_host",
		"team": 0,
		"map_id": map_id,
		"seed": seed_val,
		"dots_per_team": App.lan_host.dots_per_team,
		"time_limit": int(GameData.TIMEOUT_SECONDS[App.lan_host.timeout_idx]),
		"ai_difficulty": App.lan_host.ai_difficulty,
		"operations_mode": App.lan_host.operations_mode,
		"alliances": App.lan_host.alliances.duplicate(),
		"tactical_flags": 0,
		"spectator": false
	})

func _on_rooms_updated(rooms: Array) -> void:
	if rooms_list_box == null:
		return
	for c in rooms_list_box.get_children():
		c.queue_free()
	if rooms.is_empty():
		var empty := Label.new()
		empty.text = GameData.t("暂未发现其他局域网房间。请确认对方已打开「局域网联机 → 创建房间」且连在同一路由器下，或在上方手动输入 IP 直连。",
			"No rooms discovered yet. Ensure host is on the same Wi-Fi or enter IP above.")
		empty.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		empty.add_theme_color_override("font_color", Color(0.62, 0.74, 0.76))
		rooms_list_box.add_child(empty)
		return
	for r in rooms:
		var card := PanelContainer.new()
		card.add_theme_stylebox_override("panel", GameData.make_stylebox(Color(0.10, 0.21, 0.26, 0.94), Color(0.45, 0.78, 0.95, 0.78), 10, 1, 14, 10))
		rooms_list_box.add_child(card)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 12)
		card.add_child(row)
		var info := Label.new()
		info.text = "%s\n%s:%d" % [str(r.name), str(r.ip), int(r.port)]
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(info)
		var btn_j := Button.new()
		btn_j.text = GameData.t("加入房间", "Join")
		var target_ip := str(r.ip)
		var target_name := str(r.name)
		btn_j.pressed.connect(func() -> void:
			if App.lan_host.active:
				App.lan_host.stop()
				_refresh_host_ui()
			App.lan_client.connect_to(target_ip, LanProtocol.PORT_TCP, target_name)
			client_status_lbl.text = GameData.t("正在连接 %s ..." % target_name, "Connecting to %s ..." % target_name)
		)
		row.add_child(btn_j)

func _on_client_connected(_my_id: int) -> void:
	_refresh_client_ui()

func _on_client_disconnected(reason: String) -> void:
	if client_status_lbl != null:
		client_status_lbl.text = reason if not reason.is_empty() else GameData.t("已断开连接", "Disconnected")
	_refresh_client_ui()

func _refresh_client_ui() -> void:
	if client_wait_lbl == null:
		return
	var conn := App.lan_client.is_connected_peer()
	btn_disconnect_client.visible = conn
	if conn:
		client_status_lbl.text = GameData.t("● 已连接房间：%s (%s)" % [App.lan_client.room_name, App.lan_client.connected_ip],
			"● Connected to: %s (%s)" % [App.lan_client.room_name, App.lan_client.connected_ip])
		client_status_lbl.add_theme_color_override("font_color", Color(0.56, 0.94, 0.72))
		client_wait_lbl.text = GameData.t(
			"已分配阵营：%s  |  地图：%s  |  每队兵力：%d  |  规则：%s\n等待房主点击「开始对局」即可自动进入战场…" % [
				GameData.team_name(App.lan_client.my_team),
				GameData.map_name(App.lan_client.map_selection),
				App.lan_client.dots_per_team,
				GameData.t("据点争夺", "Conquest") if App.lan_client.operations_mode == 1 else GameData.t("经典歼灭", "Classic")
			],
			"Assigned Team: %s | Map: %s | Troops: %d\nWaiting for host to start..." % [
				GameData.team_name(App.lan_client.my_team),
				GameData.map_name(App.lan_client.map_selection),
				App.lan_client.dots_per_team
			]
		)
	else:
		client_wait_lbl.text = ""

func _on_client_match_started(cfg: Dictionary) -> void:
	App.start_2d_match(cfg)
