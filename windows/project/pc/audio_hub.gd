# SPDX-License-Identifier: GPL-3.0-or-later
# Lightweight WAV sound hub reading directly from data/audio/*.wav.
class_name AudioHub
extends Node

var muted: bool = false
var _streams: Dictionary = {}
var _players: Array[AudioStreamPlayer] = []
var _next_player: int = 0
var _last_play_ms: Dictionary = {}
var _last_audio_snap: PackedInt32Array = PackedInt32Array()

func _ready() -> void:
	for i in range(8):
		var p := AudioStreamPlayer.new()
		p.volume_db = -6.0
		add_child(p)
		_players.append(p)

func load_from_dir(assets_root: String) -> void:
	_streams.clear()
	var names := ["alert", "black_hole_dark", "capture", "devour", "item", "order", "produce", "rewind", "route"]
	for n in names:
		var path := assets_root.path_join("audio/" + n + ".wav")
		var s := _load_wav_file(path)
		if s != null:
			_streams[n] = s

func _load_wav_file(path: String) -> AudioStreamWAV:
	if not FileAccess.file_exists(path):
		return null
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return null
	var raw := f.get_buffer(f.get_length())
	f.close()
	if raw.size() < 44:
		return null
	if raw.slice(0, 4).get_string_from_ascii() != "RIFF" or raw.slice(8, 12).get_string_from_ascii() != "WAVE":
		return null
	var pos := 12
	var channels := 1
	var sample_rate := 22050
	var bits := 16
	var pcm := PackedByteArray()
	while pos + 8 <= raw.size():
		var chunk_id := raw.slice(pos, pos + 4).get_string_from_ascii()
		var chunk_sz := raw.decode_u32(pos + 4)
		pos += 8
		if pos + chunk_sz > raw.size():
			break
		if chunk_id == "fmt " and chunk_sz >= 16:
			channels = raw.decode_u16(pos + 2)
			sample_rate = raw.decode_u32(pos + 4)
			bits = raw.decode_u16(pos + 14)
		elif chunk_id == "data":
			pcm = raw.slice(pos, pos + chunk_sz)
		pos += chunk_sz + (chunk_sz & 1)
	if pcm.is_empty():
		return null
	var wav := AudioStreamWAV.new()
	wav.data = pcm
	wav.mix_rate = sample_rate
	wav.stereo = (channels >= 2)
	wav.format = AudioStreamWAV.FORMAT_16_BITS if bits == 16 else AudioStreamWAV.FORMAT_8_BITS
	return wav

func play(name: String, min_gap_ms: int = 80, vol_db: float = -6.0) -> void:
	if muted or not _streams.has(name) or _players.is_empty():
		return
	var now := Time.get_ticks_msec()
	var prev: int = _last_play_ms.get(name, 0)
	if now - prev < min_gap_ms:
		return
	_last_play_ms[name] = now
	var p := _players[_next_player % _players.size()]
	_next_player += 1
	p.stream = _streams[name]
	p.volume_db = vol_db
	p.play()

func reset_match() -> void:
	_last_audio_snap = PackedInt32Array()

func consume_audio_snapshot(snap: PackedInt32Array) -> void:
	if snap.size() < 8:
		return
	if _last_audio_snap.size() != snap.size():
		_last_audio_snap = snap.duplicate()
		return
	# Detect captures / item pickups / black hole / rewind deltas cleanly
	var delta_sum := 0
	for i in range(mini(snap.size(), 6)):
		if snap[i] > _last_audio_snap[i]:
			delta_sum += snap[i] - _last_audio_snap[i]
	if delta_sum >= 6:
		play("devour", 140, -11.0)
	if snap.size() > 6 and snap[6] != _last_audio_snap[6]:
		play("item", 180, -5.0)
	if snap.size() > 7 and snap[7] != _last_audio_snap[7]:
		play("black_hole_dark", 500, -4.0)
	_last_audio_snap = snap.duplicate()
