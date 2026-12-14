# SPDX-License-Identifier: GPL-3.0-or-later
# 1:1 port of Android 2.15 AiController.java (supports Relaxed/Standard/Hard/Master + active-item pass-through).
class_name AiRunner
extends RefCounted

const MODEL_IDLE := -2

var level: int = 1
var operations_mode: int = 0
var _planned: PackedInt32Array = PackedInt32Array()
var _tick: int = 0
var _ready_mask: int = 0
var _replan_mask: int = 0

func _init(ai_level: int = 1, op_mode: int = 0) -> void:
	level = clampi(ai_level, 0, 3)
	operations_mode = op_mode
	_planned.resize(60)
	_planned.fill(-1)

func reset() -> void:
	_tick = 0
	_ready_mask = 0
	_replan_mask = 0
	_planned.fill(-1)

static func _is_valid_planned_slot(x0: int, y0: int) -> bool:
	return (x0 >= 0 and y0 >= 0) or x0 == -5

func update(core: Object, xs: Array, ys: Array, controlled_mask: int) -> void:
	var local := controlled_mask & 0x3F
	if local == 0:
		return
	var strategic := (level != 0) or (operations_mode == 1)
	_ready_mask &= local
	var cadence := 1 if level >= 3 else (2 if level >= 2 else 4)
	var due := _replan_mask & local
	for p in range(6):
		if (p % cadence) == (_tick % cadence):
			due |= local & (1 << p)
	_replan_mask &= ~due

	if strategic and due != 0:
		var refreshed: PackedInt32Array = core.update_ai_targets(due, maxi(1, level))
		if refreshed.size() == 60:
			for p in range(6):
				if (due & (1 << p)) != 0:
					for k in range(10):
						_planned[p * 10 + k] = refreshed[p * 10 + k]
			_ready_mask |= due
		else:
			_ready_mask &= ~due

	for team in range(6):
		if (local & (1 << team)) == 0:
			continue
		var nearest: int = core.get_nearest_dot(team, xs[team][0], ys[team][0])
		if not strategic and (_tick < 64 or (_tick % 12) != 0):
			continue
		var p_base := team * 10
		var valid_plan := ((_ready_mask & (1 << team)) != 0) and _is_valid_planned_slot(_planned[p_base], _planned[p_base + 5])
		if strategic and valid_plan:
			for k in range(5):
				xs[team][k] = _planned[p_base + k]
				ys[team][k] = _planned[p_base + 5 + k]
			if _planned[p_base] == -5:
				# Active-item packets are one-shot; immediately replan movement next tick so AI never stalls.
				_replan_mask |= (1 << team)
		else:
			if not strategic:
				xs[team][0] = (nearest >> 16) & 0xFFFF
				ys[team][0] = nearest & 0xFFFF
			elif (_ready_mask & (1 << team)) != 0:
				xs[team][0] = MODEL_IDLE
				ys[team][0] = MODEL_IDLE
			for slot in range(1, 5):
				xs[team][slot] = -1
				ys[team][slot] = -1

	if not strategic:
		_choose_local_items(core, xs, ys, local)

	_tick = 64 if _tick >= 2000000000 else (_tick + 1)

func _choose_local_items(core: Object, xs: Array, ys: Array, local: int) -> void:
	var s: PackedInt32Array = core.get_item_snapshot()
	if s.size() < 209:
		return
	var walls: PackedByteArray = PackedByteArray()
	for t in range(6):
		if (local & (1 << t)) == 0 or s[13 + t] <= 0:
			continue
		var at := 147 + t * 10
		var kind := s[at]
		if kind != 3 and kind != 7 and kind != 8:
			continue
		var target := -1
		var best := -1
		for e in range(6):
			if s[13 + e] > 0 and s[147 + e * 10 + 8] != s[at + 8]:
				if kind == 7 and (s[25 + e * 20 + 6] > 0 or s[25 + e * 20 + 16] > 0):
					continue
				if kind == 8 and s[25 + e * 20 + 17] > 0:
					continue
				if s[13 + e] > best:
					best = s[13 + e]
					target = e
		if target < 0:
			continue
		var tx := target
		var ty := 0
		if kind == 3:
			if walls.is_empty():
				walls = core.get_model_terrain()
			if walls.is_empty():
				continue
			var ww := 1600 if walls.size() > 500000 else 800
			var hh := walls.size() / ww
			var gx: int = xs[t][0] if xs[t][0] >= 0 else s[147 + target * 10 + 2]
			var gy: int = ys[t][0] if ys[t][0] >= 0 else s[147 + target * 10 + 3]
			var found := false
			for radius in [12, 20, 28, 36, 44, 52, 60]:
				if found:
					break
				for k in range(16):
					var a := float(k) * PI / 8.0
					var xx := gx + int(cos(a) * radius)
					var yy := gy + int(sin(a) * radius)
					if xx >= 16 and xx < (ww - 16) and yy >= 4 and yy < (hh - 4) and walls[yy * ww + xx] == 0:
						tx = xx
						ty = yy
						found = true
						break
			if not found:
				continue
		xs[t][3] = tx
		ys[t][3] = ty
		xs[t][4] = -3
		ys[t][4] = s[at + 1]
