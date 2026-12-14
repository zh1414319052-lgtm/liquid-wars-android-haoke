# SPDX-License-Identifier: GPL-3.0-or-later
# High-polish PC Tactical 4-Slot Active Item Dock.
class_name ActiveSlotBar
extends Control

signal slot_activated(slot_idx: int)

const SLOT_W := 88.0
const SLOT_H := 82.0
const SLOT_GAP := 10.0

var icons: Array[Texture2D] = []
var counts: PackedInt32Array = PackedInt32Array([0, 0, 0, 0])
var cooldowns_ms: PackedInt32Array = PackedInt32Array([0, 0, 0, 0])
var max_cooldowns_ms: PackedInt32Array = PackedInt32Array([30000, 8000, 10000, 45000])
var frozen_ms: int = 0

var _hover_idx: int = -1
var _press_idx: int = -1
var _time_s: float = 0.0

const ACCENTS: Array[Color] = [
	Color(0.38, 0.86, 1.00), # 0 Freeze
	Color(0.36, 0.96, 0.72), # 1 Cleanse
	Color(0.76, 0.44, 1.00), # 2 Black Hole
	Color(1.00, 0.36, 0.46)  # 3 Half Evaporate
]

func _ready() -> void:
	custom_minimum_size = Vector2(SLOT_W * 4.0 + SLOT_GAP * 3.0, SLOT_H)
	mouse_filter = Control.MOUSE_FILTER_STOP
	icons = [
		App.load_external_texture("expedition/freeze.png"),
		App.load_external_texture("expedition/cleanse.png"),
		App.load_external_texture("expedition/black-hole.png"),
		App.load_external_texture("expedition/death.png")
	]

func update_state(c: PackedInt32Array, cd: PackedInt32Array, frz_ms: int) -> void:
	for k in range(4):
		counts[k] = c[k] if k < c.size() else 0
		cooldowns_ms[k] = cd[k] if k < cd.size() else 0
	frozen_ms = frz_ms
	queue_redraw()

func _process(delta: float) -> void:
	_time_s += delta
	# Animate breathing border when any slot is ready
	for k in range(4):
		if _is_ready(k):
			queue_redraw()
			return

func _is_ready(k: int) -> bool:
	return counts[k] > 0 and cooldowns_ms[k] <= 0 and (k == 1 or frozen_ms <= 0)

func _slot_rect(k: int) -> Rect2:
	return Rect2(float(k) * (SLOT_W + SLOT_GAP), 0.0, SLOT_W, SLOT_H)

func _hit(pos: Vector2) -> int:
	for k in range(4):
		if _slot_rect(k).has_point(pos):
			return k
	return -1

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var h := _hit(event.position)
		if h != _hover_idx:
			_hover_idx = h
			queue_redraw()
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		var h := _hit(event.position)
		if event.pressed:
			_press_idx = h
			queue_redraw()
			if h >= 0:
				accept_event()
		else:
			if _press_idx >= 0 and _press_idx == h:
				slot_activated.emit(h)
				accept_event()
			_press_idx = -1
			queue_redraw()

func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_hover_idx = -1
		_press_idx = -1
		queue_redraw()

func _draw() -> void:
	var font := GameData.get_font()
	var bold := GameData.get_bold_font()
	var keys := App.get_active_slot_key_labels()
	var names := [
		GameData.t("极寒冻结", "Freeze"),
		GameData.t("净化解冻", "Cleanse"),
		GameData.t("引力黑洞", "Black Hole"),
		GameData.t("半数蒸发", "Evaporate")
	]

	for k in range(4):
		var r := _slot_rect(k)
		var accent := ACCENTS[k]
		var ready := _is_ready(k)
		var hovered := (_hover_idx == k)
		var pressed := (_press_idx == k)
		var lift := -2.0 if (hovered and not pressed) else (1.5 if pressed else 0.0)
		var card := Rect2(r.position + Vector2(0.0, lift), r.size)

		# Drop shadow
		var sh := StyleBoxFlat.new()
		sh.bg_color = Color(0.01, 0.03, 0.05, 0.55)
		sh.set_corner_radius_all(12)
		draw_style_box(sh, Rect2(card.position + Vector2(0.0, 3.0), card.size))

		# Frosted tactical glass card
		var sb := StyleBoxFlat.new()
		if ready:
			var pulse := 0.55 + 0.45 * sin(_time_s * 4.2 + float(k))
			sb.bg_color = Color(accent.r * 0.24, accent.g * 0.24, accent.b * 0.24, 0.94)
			sb.border_color = accent.lerp(Color(1, 1, 1), 0.28 * pulse)
			sb.set_border_width_all(2)
		else:
			sb.bg_color = Color(0.06, 0.13, 0.17, 0.90) if not hovered else Color(0.09, 0.18, 0.23, 0.95)
			sb.border_color = Color(accent.r, accent.g, accent.b, 0.46 if hovered else 0.28)
			sb.set_border_width_all(1)
		sb.set_corner_radius_all(12)
		draw_style_box(sb, card)

		# Subtle top inner gloss line
		draw_line(card.position + Vector2(10, 1.5), card.position + Vector2(card.size.x - 10, 1.5), Color(1, 1, 1, 0.18 if ready else 0.08), 1.0)

		# Top-left hotkey pill (adapts cleanly to RTS [1..4] vs MOBA [1/Q..4/R])
		var pill_w := 24.0 if keys[k].length() <= 2 else 42.0
		var key_bg := Rect2(card.position + Vector2(6, 5), Vector2(pill_w, 17))
		var ksb := StyleBoxFlat.new()
		ksb.bg_color = Color(0.03, 0.07, 0.10, 0.86)
		ksb.set_corner_radius_all(5)
		draw_style_box(ksb, key_bg)
		draw_string(bold, key_bg.position + Vector2(0, 13), keys[k], HORIZONTAL_ALIGNMENT_CENTER, int(pill_w), 11, accent.lightened(0.30))

		# Top-right stock count badge
		var cnt_str := "×%d" % counts[k]
		var cnt_col := Color(1.0, 0.92, 0.50) if counts[k] > 0 else Color(0.56, 0.66, 0.68)
		draw_string(bold, card.position + Vector2(card.size.x - 32, 17), cnt_str, HORIZONTAL_ALIGNMENT_RIGHT, 26, 13, cnt_col)

		# Crisp high-resolution center icon
		var ic_rect := Rect2(card.position + Vector2((card.size.x - 38.0) * 0.5, 22.0), Vector2(38.0, 38.0))
		if k < icons.size() and icons[k] != null:
			var ic_mod := Color(1, 1, 1, 1.0) if ready else (Color(0.86, 0.92, 0.94, 0.86) if counts[k] > 0 else Color(0.76, 0.84, 0.86, 0.62))
			draw_texture_rect(icons[k], ic_rect, false, ic_mod)

		# Cooldown radial sweep + big countdown
		if cooldowns_ms[k] > 0:
			var frac := clampf(float(cooldowns_ms[k]) / float(maxi(1, max_cooldowns_ms[k])), 0.0, 1.0)
			var cd_box := StyleBoxFlat.new()
			cd_box.bg_color = Color(0.02, 0.05, 0.08, 0.72)
			cd_box.set_corner_radius_all(10)
			draw_style_box(cd_box, Rect2(card.position + Vector2(3, 21), Vector2(card.size.x - 6, 40)))
			draw_arc(ic_rect.get_center(), 17.0, -PI * 0.5, -PI * 0.5 + TAU * frac, 28, Color(1.0, 0.82, 0.42, 0.92), 2.6, true)
			var sec_str := "%ds" % int((cooldowns_ms[k] + 999) / 1000)
			draw_string(bold, card.position + Vector2(0, 47), sec_str, HORIZONTAL_ALIGNMENT_CENTER, int(card.size.x), 15, Color(1.0, 0.90, 0.56))

		# Bottom skill label
		var lbl_col := Color(0.98, 1.0, 0.97) if ready else Color(0.82, 0.90, 0.88)
		draw_string(font, card.position + Vector2(0, card.size.y - 7), names[k], HORIZONTAL_ALIGNMENT_CENTER, int(card.size.x), 12, lbl_col)
