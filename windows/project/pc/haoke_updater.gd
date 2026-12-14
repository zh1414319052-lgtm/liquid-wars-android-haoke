# SPDX-License-Identifier: GPL-3.0-or-later
# Haoke Signed Client Updates v2 for Windows (Godot 4 + native C++ Ed25519/WinHTTP/Authenticode).
# Faithful port of haoke-updates.mjs & 2026-10-12 foreground check/prompt lifecycle policy.
# No private keys, no telemetry, no background polling, no auto-download or auto-install.
class_name HaokeUpdater
extends Node

signal auto_offer_ready(release: Dictionary)
signal manual_check_finished(result: Dictionary)

const DAY_MS: int = 86400000
const AUTOMATIC_INTERVAL_MS: int = 60000
const CLOCK_SKEW_MS: int = 300000
const MAX_LIFETIME_MS: int = 2 * 86400000
const MAX_ENVELOPE_BYTES: int = 65536
const MAX_PAYLOAD_BYTES: int = 32768
const RETRY_DELAYS_MS: Array[int] = [60000, 300000]

const DEFAULT_SOFTWARE_ID := "f2a585b84fbf5b85"
const DEFAULT_APPLICATION_ID := "com.xenris.liquidwarsos.haoke"
const DEFAULT_PLATFORM := "Windows"
const DEFAULT_CHANNEL := "stable"
const DEFAULT_PUBLISHER := "CN=Haoke Tools"
const DEFAULT_CERT_SHA256 := "7b901b9abb66eb94a376de231ba1df28d421cbec23e7f129923de66826591620"
# Public notification verification key only (SPKI SHA-256: 000ef7a45a5a58d5cafce6acba5e0292cf0c11b1259f1c89b801bddfdadfe84f).
const DEFAULT_KEY_ID := "haoke-updates-000ef7a45a5a58d5"
const DEFAULT_PUBLIC_KEY_B64 := "+8cSV1C+t+6GipgPi3a2zjZ4T3W/Z+tZDKzzO4tQXOY="

const SUPPORTED_PLATFORMS: PackedStringArray = ["Android", "Windows", "macOS", "iOS"]
const ARCH_BY_PLATFORM: Dictionary = {
	"Android": ["arm64-v8a", "armeabi-v7a", "x86", "x86_64"],
	"Windows": ["x86", "x64", "arm64"],
	"macOS": ["x64", "arm64"],
	"iOS": ["arm64"],
}

var _core: Object = null
var _config: Dictionary = {}
var _device: Dictionary = {}
var _store_path: String = "user://haoke_updates_v2.json"
var _enforce_runtime_authenticode: bool = true
var _clock_fn: Callable = Callable()
var _custom_store: Object = null # Optional in-memory/test store with load_state(scope) / save_state(scope, data)
var _custom_fetcher: Callable = Callable() # Optional test fetcher(url) -> {ok, code, body}

var _scope: String = ""
var _window_focused: bool = true
var _route_ready: bool = false
var _disposed: bool = false
var _generation: int = 0
var _flight_active: bool = false
var _flight_manual: bool = false
var _flight_gen: int = 0
var _flight_fetch_id: int = 0
var _offer: Dictionary = {} # {release, expiresAt, generation}

var _retry_count: int = 0
var _retry_due_ms: int = 0

func configure_production(core: Object, store_path: String = "user://haoke_updates_v2.json") -> void:
	_core = core
	_store_path = store_path
	_enforce_runtime_authenticode = true
	var os_ver := "10.0.0"
	if _core != null and _core.has_method("get_windows_os_version"):
		os_ver = str(_core.get_windows_os_version())
	_config = {
		"softwareId": DEFAULT_SOFTWARE_ID,
		"applicationId": DEFAULT_APPLICATION_ID,
		"platform": DEFAULT_PLATFORM,
		"channel": DEFAULT_CHANNEL,
		"identity": {
			"kind": "authenticode",
			"publisher": DEFAULT_PUBLISHER,
			"certificateSha256": DEFAULT_CERT_SHA256,
		},
		"publicKeys": {
			DEFAULT_KEY_ID: DEFAULT_PUBLIC_KEY_B64,
		},
	}
	_device = {
		"versionCode": GameData.APP_VERSION_CODE,
		"architecture": "x64",
		"osVersion": os_ver,
	}
	_scope = compute_scope(_config)

func configure_for_test(core: Object, config: Dictionary, device: Dictionary, custom_store: Object = null, clock_fn: Callable = Callable(), custom_fetcher: Callable = Callable()) -> void:
	_core = core
	_config = config.duplicate(true)
	_device = device.duplicate(true)
	_custom_store = custom_store
	_clock_fn = clock_fn
	_custom_fetcher = custom_fetcher
	_enforce_runtime_authenticode = false
	_scope = compute_scope(_config)
	_window_focused = true
	_route_ready = false
	_disposed = false
	_retry_count = 0
	_retry_due_ms = 0
	_offer = {}

func _now_ms() -> int:
	if _clock_fn.is_valid():
		return int(_clock_fn.call())
	return int(round(Time.get_unix_time_from_system() * 1000.0))

func get_scope() -> String:
	return _scope

func get_feed_url() -> String:
	return update_feed_url(_config)

func set_window_focused(focused: bool) -> void:
	if _window_focused == focused:
		return
	_window_focused = focused
	if not _is_lifecycle_ready():
		cancel()

func set_route_ready(ready: bool) -> void:
	if _route_ready == ready:
		return
	_route_ready = ready
	if not _is_lifecycle_ready():
		cancel()

func _is_lifecycle_ready() -> bool:
	return (not _disposed) and _window_focused and _route_ready

func cancel() -> void:
	_generation += 1
	_retry_due_ms = 0
	if _flight_active:
		_flight_active = false
		_flight_fetch_id = 0
		if _core != null and _core.has_method("cancel_haoke_update_fetch"):
			_core.cancel_haoke_update_fetch()
	_offer = {}

func dispose() -> void:
	cancel()
	_disposed = true

func _process(_delta: float) -> void:
	if _disposed:
		return
	if _flight_active and _flight_fetch_id > 0 and _core != null:
		if not _is_lifecycle_ready() or _flight_gen != _generation:
			cancel()
			return
		var raw_json: String = str(_core.poll_haoke_update_fetch_json(_flight_fetch_id))
		var parsed = JSON.parse_string(raw_json)
		if parsed is Dictionary and bool(parsed.get("done", false)):
			var was_manual := _flight_manual
			var req_gen := _flight_gen
			_flight_active = false
			_flight_fetch_id = 0
			_finish_fetch_response(parsed, was_manual, req_gen)
	elif _retry_due_ms > 0 and _is_lifecycle_ready() and not _flight_active:
		if _now_ms() >= _retry_due_ms:
			_retry_due_ms = 0
			check(false)

func _verify_runtime_identity_gate() -> Dictionary:
	if not _enforce_runtime_authenticode:
		return {"ok": true}
	if _core == null or not _core.has_method("get_exe_authenticode_json"):
		return {"ok": false, "code": "UNSUPPORTED"}
	var info_raw = JSON.parse_string(str(_core.get_exe_authenticode_json("")))
	if not (info_raw is Dictionary):
		return {"ok": false, "code": "UNSUPPORTED"}
	if not bool(info_raw.get("signed", false)):
		return {"ok": false, "code": "UNSUPPORTED"}
	var pub := str(info_raw.get("publisher", ""))
	var sha := str(info_raw.get("certificateSha256", "")).to_lower()
	var id_cfg: Dictionary = _config.get("identity", {})
	if pub != str(id_cfg.get("publisher", "")) or sha != str(id_cfg.get("certificateSha256", "")).to_lower():
		return {"ok": false, "code": "IDENTITY_MISMATCH"}
	return {"ok": true}

# Starts a single-flight check. Returns immediate status dictionary if deferred/throttled/completed synchronously
# (in test mode with custom_fetcher), or {"kind": "pending"} when async WinHTTP fetch is in flight.
func check(manual: bool = false) -> Dictionary:
	if _disposed:
		return {"kind": "disposed"}
	if not _is_lifecycle_ready():
		return {"kind": "deferred"}
	if _flight_active:
		if manual:
			_flight_manual = true
		return {"kind": "pending"}

	var cfg_err := validate_config(_config, _device)
	if not cfg_err.is_empty():
		var r := {"kind": "error" if manual else "silent-error", "code": cfg_err}
		if manual:
			manual_check_finished.emit(r)
		return r

	var rt := _verify_runtime_identity_gate()
	if not bool(rt.get("ok", false)):
		var r := {"kind": "unsupported" if manual else "silent-error", "code": str(rt.get("code", "UNSUPPORTED"))}
		if manual:
			manual_check_finished.emit(r)
		return r

	var st_res := _load_state()
	if not bool(st_res.get("ok", false)):
		var r := {"kind": "error" if manual else "silent-error", "code": str(st_res.get("code", "INVALID_STORED_STATE"))}
		if manual:
			manual_check_finished.emit(r)
		return r
	var state: Dictionary = st_res["state"]

	var now := _now_ms()
	if not manual and state.has("lastCheckAt") and state["lastCheckAt"] != null:
		var elapsed := now - int(state["lastCheckAt"])
		if elapsed >= 0 and elapsed < AUTOMATIC_INTERVAL_MS:
			return {"kind": "throttled", "retryAfterMs": AUTOMATIC_INTERVAL_MS - elapsed}

	_offer = {}
	state["lastCheckAt"] = now
	if not _save_state(state):
		var r := {"kind": "error" if manual else "silent-error", "code": "STORAGE_FAILURE"}
		if manual:
			manual_check_finished.emit(r)
		return r

	var url := update_feed_url(_config)
	_flight_gen = _generation
	_flight_manual = manual

	# Synchronous test-fetcher path
	if _custom_fetcher.is_valid():
		var f_res = _custom_fetcher.call(url)
		if not (f_res is Dictionary):
			f_res = {"done": true, "ok": false, "code": "UNAVAILABLE", "body": ""}
		return _finish_fetch_response(f_res, manual, _flight_gen)

	if _core == null or not _core.has_method("start_haoke_update_fetch"):
		var r := {"kind": "error" if manual else "silent-error", "code": "UNAVAILABLE"}
		if manual:
			manual_check_finished.emit(r)
		return r

	var fid: int = int(_core.start_haoke_update_fetch(url, 12000))
	if fid <= 0:
		var r := {"kind": "error" if manual else "silent-error", "code": "UNTRUSTED_URL"}
		if manual:
			manual_check_finished.emit(r)
		return r
	_flight_active = true
	_flight_fetch_id = fid
	return {"kind": "pending"}

func _schedule_bounded_retry() -> void:
	if _retry_count < RETRY_DELAYS_MS.size() and _is_lifecycle_ready():
		_retry_due_ms = _now_ms() + RETRY_DELAYS_MS[_retry_count]
		_retry_count += 1

func _finish_fetch_response(resp: Dictionary, manual: bool, req_gen: int) -> Dictionary:
	if _disposed or req_gen != _generation or not _is_lifecycle_ready():
		return {"kind": "cancelled"}

	if not bool(resp.get("ok", false)):
		_offer = {}
		var code := str(resp.get("code", "UNAVAILABLE"))
		if code == "CANCELLED":
			return {"kind": "cancelled"}
		if not manual:
			_schedule_bounded_retry()
		var err_res := {"kind": ("unregistered" if code == "UNREGISTERED" else "error") if manual else "silent-error", "code": code}
		if manual:
			manual_check_finished.emit(err_res)
		return err_res

	var envelope_text := str(resp.get("body", ""))
	var st_res := _load_state()
	if not bool(st_res.get("ok", false)):
		_offer = {}
		var err_r := {"kind": "error" if manual else "silent-error", "code": "INVALID_STORED_STATE"}
		if manual:
			manual_check_finished.emit(err_r)
		return err_r
	var state: Dictionary = st_res["state"]
	var old_cp = state.get("checkpoint", null)

	var v := verify_envelope(_core, envelope_text, _config, _device, old_cp, _now_ms())
	if not bool(v.get("ok", false)):
		_offer = {}
		if not manual:
			_schedule_bounded_retry()
		var err_r := {"kind": "error" if manual else "silent-error", "code": str(v.get("code", "INVALID_ENVELOPE"))}
		if manual:
			manual_check_finished.emit(err_r)
		return err_r

	# Re-verify expiry & lifecycle before persisting checkpoint.
	if _disposed or req_gen != _generation or not _is_lifecycle_ready():
		return {"kind": "cancelled"}
	if int(v["expiresAtMs"]) <= _now_ms():
		_offer = {}
		var exp_r := {"kind": "error" if manual else "silent-error", "code": "EXPIRED_OR_FUTURE"}
		if manual:
			manual_check_finished.emit(exp_r)
		return exp_r

	state["checkpoint"] = v["checkpoint"]
	if not _save_state(state):
		_offer = {}
		var sf_r := {"kind": "error" if manual else "silent-error", "code": "STORAGE_FAILURE"}
		if manual:
			manual_check_finished.emit(sf_r)
		return sf_r

	# Successful verified check clears retry budget (no background polling after success!).
	_retry_count = 0
	_retry_due_ms = 0

	var avail := str(v["availability"])
	if avail != "available":
		_offer = {}
		var res := {"kind": avail}
		if manual:
			manual_check_finished.emit(res)
		return res

	var release: Dictionary = v["release"]
	if not manual and _is_suppressed(state, int(release["versionCode"])):
		_offer = {}
		return {"kind": "suppressed"}

	_offer = {
		"release": release.duplicate(true),
		"expiresAt": int(v["expiresAtMs"]),
		"generation": _generation,
	}
	var ok_res := {"kind": "available", "release": release.duplicate(true)}
	if manual:
		manual_check_finished.emit(ok_res)
	else:
		auto_offer_ready.emit(release.duplicate(true))
	return ok_res

func _valid_offer() -> Dictionary:
	if _offer.is_empty() or _disposed or not _is_lifecycle_ready():
		return {}
	if int(_offer.get("generation", -1)) != _generation:
		return {}
	if int(_offer.get("expiresAt", 0)) <= _now_ms():
		return {}
	return _offer

func _is_suppressed(state: Dictionary, version_code: int) -> bool:
	if state.get("ignoredVersionCode", null) != null and int(state["ignoredVersionCode"]) == version_code:
		return true
	var snoozed_until := int(state.get("snoozedUntil", 0))
	var has_snoozed_ver: bool = state.has("snoozedVersionCode") and state["snoozedVersionCode"] != null
	if (not has_snoozed_ver) or int(state["snoozedVersionCode"]) == version_code:
		if snoozed_until > _now_ms():
			return true
		if has_snoozed_ver and int(state["snoozedVersionCode"]) == version_code and snoozed_until > 0:
			return false
	if state.has("promptedVersionCode") and state["promptedVersionCode"] != null and int(state["promptedVersionCode"]) == version_code:
		return true
	return false

# Persists promptedVersionCode strictly at the modal-open boundary (2026-10-12 policy).
func present(show_fn: Callable, manual: bool = false) -> Dictionary:
	var offer := _valid_offer()
	if offer.is_empty():
		return {"shown": false, "code": "NO_CURRENT_OFFER"}
	var st_res := _load_state()
	if not bool(st_res.get("ok", false)):
		return {"shown": false, "code": "STORAGE_FAILURE"}
	var state: Dictionary = st_res["state"]
	var rel: Dictionary = offer["release"]
	var ver := int(rel["versionCode"])
	if (not manual) and _is_suppressed(state, ver):
		return {"shown": false, "code": "SUPPRESSED"}
	var prev := state.duplicate(true)
	state["promptedVersionCode"] = ver
	state.erase("snoozedVersionCode")
	state["snoozedUntil"] = 0
	if not _save_state(state):
		return {"shown": false, "code": "STORAGE_FAILURE"}
	if _valid_offer().is_empty():
		_save_state(prev)
		return {"shown": false, "code": "CANCELLED"}
	show_fn.call(rel.duplicate(true))
	return {"shown": true}

func ignore_current() -> bool:
	var offer := _valid_offer()
	if offer.is_empty():
		return false
	var st_res := _load_state()
	if not bool(st_res.get("ok", false)):
		return false
	var state: Dictionary = st_res["state"]
	state["ignoredVersionCode"] = int(offer["release"]["versionCode"])
	var ok := _save_state(state)
	if ok:
		_offer = {}
	return ok

func later_current() -> bool:
	var offer := _valid_offer()
	if offer.is_empty():
		return false
	var st_res := _load_state()
	if not bool(st_res.get("ok", false)):
		return false
	var state: Dictionary = st_res["state"]
	state["snoozedVersionCode"] = int(offer["release"]["versionCode"])
	state["snoozedUntil"] = _now_ms() + DAY_MS
	var ok := _save_state(state)
	if ok:
		_offer = {}
	return ok

func dismiss_current() -> void:
	_offer = {}

func open_from_user_gesture(open_fn: Callable, show_version_page: bool = false) -> bool:
	var offer := _valid_offer()
	if offer.is_empty() or not open_fn.is_valid():
		return false
	var rel: Dictionary = offer["release"]
	var url := str(rel["pageUrl"]) if show_version_page else str(rel["artifact"]["actionUrl"])
	if not url.begins_with("https://haoke.org/"):
		return false
	open_fn.call(url)
	return true

# ============================================================================
# Scoped State Persistence (Fail-Closed on corruption or write error)
# ============================================================================
func _default_state() -> Dictionary:
	return {
		"scope": _scope,
		"checkpoint": null,
		"lastAutomaticAt": null,
		"ignoredVersionCode": null,
		"snoozedUntil": 0,
	}

func _validate_stored_state(raw) -> Dictionary:
	if raw == null:
		return {"ok": true, "state": _default_state()}
	if not (raw is Dictionary):
		return {"ok": false, "code": "INVALID_STORED_STATE"}
	if str(raw.get("scope", "")) != _scope:
		return {"ok": false, "code": "INVALID_STORED_STATE"}
	var last_auto = raw.get("lastAutomaticAt", null)
	if last_auto != null and not _is_safe_int(last_auto, 0):
		return {"ok": false, "code": "INVALID_STORED_STATE"}
	var ign = raw.get("ignoredVersionCode", null)
	if ign != null and not _is_safe_int(ign, 0):
		return {"ok": false, "code": "INVALID_STORED_STATE"}
	if not _is_safe_int(raw.get("snoozedUntil", -1), 0):
		return {"ok": false, "code": "INVALID_STORED_STATE"}
	var cp = raw.get("checkpoint", null)
	if cp != null:
		if not (cp is Dictionary):
			return {"ok": false, "code": "INVALID_STORED_STATE"}
		if not (_is_safe_int(cp.get("revision", -1), 0) and _is_hex64(cp.get("digest", "")) and _is_safe_int(cp.get("maxVersionCode", -1), 0)):
			return {"ok": false, "code": "INVALID_STORED_STATE"}
	for opt_f in ["lastCheckAt", "promptedVersionCode", "snoozedVersionCode"]:
		if raw.has(opt_f) and raw[opt_f] != null and not _is_safe_int(raw[opt_f], 0):
			return {"ok": false, "code": "INVALID_STORED_STATE"}
	return {"ok": true, "state": raw.duplicate(true)}

func _load_state() -> Dictionary:
	if _custom_store != null:
		var r = _custom_store.load_state(_scope)
		if r is Dictionary and bool(r.get("_error", false)):
			return {"ok": false, "code": "STORAGE_FAILURE"}
		return _validate_stored_state(r)
	if not FileAccess.file_exists(_store_path):
		return {"ok": true, "state": _default_state()}
	var f := FileAccess.open(_store_path, FileAccess.READ)
	if f == null:
		return {"ok": false, "code": "STORAGE_FAILURE"}
	var txt := f.get_as_text()
	f.close()
	var root = JSON.parse_string(txt)
	if not (root is Dictionary):
		return {"ok": false, "code": "INVALID_STORED_STATE"}
	if not root.has(_scope):
		return {"ok": true, "state": _default_state()}
	return _validate_stored_state(root[_scope])

func _save_state(state: Dictionary) -> bool:
	if _custom_store != null:
		return bool(_custom_store.save_state(_scope, state.duplicate(true)))
	var root: Dictionary = {}
	if FileAccess.file_exists(_store_path):
		var rf := FileAccess.open(_store_path, FileAccess.READ)
		if rf != null:
			var parsed = JSON.parse_string(rf.get_as_text())
			rf.close()
			if parsed is Dictionary:
				root = parsed
	root[_scope] = state.duplicate(true)
	var tmp := _store_path + ".tmp"
	var wf := FileAccess.open(tmp, FileAccess.WRITE)
	if wf == null:
		return false
	wf.store_string(JSON.stringify(root))
	wf.flush()
	wf.close()
	var abs_tmp := ProjectSettings.globalize_path(tmp)
	var abs_dst := ProjectSettings.globalize_path(_store_path)
	var err := DirAccess.rename_absolute(abs_tmp, abs_dst)
	if err != OK:
		# Fallback overwrite on Windows when target exists
		var f2 := FileAccess.open(_store_path, FileAccess.WRITE)
		if f2 == null:
			return false
		f2.store_string(JSON.stringify(root))
		f2.flush()
		f2.close()
		DirAccess.remove_absolute(abs_tmp)
	return true

# ============================================================================
# Static v2 Cryptographic & Protocol Verification (1:1 with haoke-updates.mjs)
# ============================================================================
static func compute_scope(cfg: Dictionary) -> String:
	return "haoke-updates:v2:" + canonical_json({
		"softwareId": cfg.get("softwareId", ""),
		"applicationId": cfg.get("applicationId", ""),
		"platform": cfg.get("platform", ""),
		"channel": cfg.get("channel", ""),
		"identity": cfg.get("identity", {}),
	})

static func update_feed_url(cfg: Dictionary) -> String:
	return "https://haoke.org/api/client-updates/v2/%s/%s/%s" % [
		str(cfg["platform"]),
		str(cfg["applicationId"]).uri_encode(),
		str(cfg["channel"]),
	]

static func update_release_urls(cfg: Dictionary, release_id: String) -> Dictionary:
	var sw := str(cfg["softwareId"]).uri_encode()
	var plat := str(cfg["platform"]).uri_encode()
	var ch := str(cfg["channel"]).uri_encode()
	var rid := release_id.uri_encode()
	return {
		"pageUrl": "https://haoke.org/software/%s/releases/v2/%s/%s/%s" % [sw, plat, ch, rid],
		"actionUrl": "https://haoke.org/api/client-updates/v2/releases/%s/%s/%s/%s/download" % [sw, plat, ch, rid],
	}

static func canonical_json(value) -> String:
	if value == null:
		return "null"
	if value is bool:
		return "true" if value else "false"
	if value is int:
		return str(value)
	if value is float:
		if is_finite(value) and floor(value) == value and abs(value) <= 9007199254740991.0:
			return str(int(value))
		return JSON.stringify(value)
	if value is String:
		return JSON.stringify(value)
	if value is Array:
		var parts: PackedStringArray = []
		for item in value:
			parts.append(canonical_json(item))
		return "[" + ",".join(parts) + "]"
	if value is Dictionary:
		var ks: Array = value.keys()
		ks.sort()
		var parts: PackedStringArray = []
		for k in ks:
			parts.append(JSON.stringify(str(k)) + ":" + canonical_json(value[k]))
		return "{" + ",".join(parts) + "}"
	return JSON.stringify(value)

static func _is_safe_int(value, min_val: int = 0) -> bool:
	if value is int:
		return value >= min_val
	if value is float:
		return is_finite(value) and floor(value) == value and value >= float(min_val) and value <= 9007199254740991.0
	return false

static func _exact_keys(d, expected: PackedStringArray) -> bool:
	if not (d is Dictionary) or d.size() != expected.size():
		return false
	for k in expected:
		if not d.has(k):
			return false
	return true

static func _match_re(pattern: String, value) -> bool:
	if not (value is String):
		return false
	var rx := RegEx.new()
	rx.compile(pattern)
	return rx.search(value) != null

static func _is_hex64(value) -> bool:
	return _match_re("^[a-f0-9]{64}$", value)

static func _is_slug(value) -> bool:
	return _match_re("^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$", value)

static func _is_plain_text(value, max_len: int = 4000) -> bool:
	if not (value is String):
		return false
	var s: String = value
	if s.length() > max_len:
		return false
	for i in range(s.length()):
		var c: int = s.unicode_at(i)
		if (c <= 0x08) or c == 0x0B or c == 0x0C or (c >= 0x0E and c <= 0x1F) or c == 0x7F or c == 0x3C or c == 0x3E:
			return false
	return true

static func _valid_app_id(value, platform: String) -> bool:
	if not (value is String) or value.length() == 0 or value.length() > 128:
		return false
	if platform == "Android":
		return _match_re("^[a-z][a-z0-9_]*(?:\\.[a-z][a-z0-9_]*)+$", value)
	if platform == "Windows":
		return _match_re("^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$", value)
	return _match_re("^[A-Za-z0-9-]+(?:\\.[A-Za-z0-9-]+)+$", value)

static func _decode_base64_strict(value, exact_len: int, max_len: int) -> Dictionary:
	if not (value is String):
		return {"ok": false}
	var max_b64 := int(ceil(float(max_len) / 3.0)) * 4
	if value.length() > max_b64:
		return {"ok": false}
	if not _match_re("^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$", value):
		return {"ok": false}
	var raw: PackedByteArray = Marshalls.base64_to_raw(value)
	if raw.size() > max_len:
		return {"ok": false}
	if exact_len > 0 and raw.size() != exact_len:
		return {"ok": false}
	if Marshalls.raw_to_base64(raw) != value:
		return {"ok": false}
	return {"ok": true, "bytes": raw}

static func _parse_iso_utc_ms(value) -> Dictionary:
	if not _match_re("^\\d{4}-\\d\\d-\\d\\dT\\d\\d:\\d\\d:\\d\\d\\.\\d{3}Z$", value):
		return {"ok": false}
	var s := str(value)
	var yr := int(s.substr(0, 4))
	var mo := int(s.substr(5, 2))
	var dy := int(s.substr(8, 2))
	var hr := int(s.substr(11, 2))
	var mn := int(s.substr(14, 2))
	var sc := int(s.substr(17, 2))
	var ms := int(s.substr(20, 3))
	if mo < 1 or mo > 12 or hr > 23 or mn > 59 or sc > 59:
		return {"ok": false}
	var leap := (yr % 4 == 0 and yr % 100 != 0) or (yr % 400 == 0)
	var mdays := [0, 31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
	if dy < 1 or dy > mdays[mo]:
		return {"ok": false}
	# Exact civil-to-days since 1970-01-01 (Howard Hinnant algorithm)
	var y := yr - (1 if mo <= 2 else 0)
	var era := int(floor(float(y) / 400.0))
	var yoe := y - era * 400
	var doy := int((153 * (mo + (9 if mo <= 2 else -3)) + 2) / 5) + dy - 1
	var doe := yoe * 365 + int(yoe / 4) - int(yoe / 100) + doy
	var days := era * 146097 + doe - 719468
	var total_ms := ((days * 86400 + hr * 3600 + mn * 60 + sc) * 1000) + ms
	return {"ok": true, "ms": total_ms}

static func _validate_identity(val, platform: String, channel: String) -> bool:
	if not (val is Dictionary):
		return false
	var kind := str(val.get("kind", ""))
	var fields_map := {
		"android": PackedStringArray(["kind", "certificateSha256"]),
		"authenticode": PackedStringArray(["kind", "publisher", "certificateSha256"]),
		"website": PackedStringArray(["kind", "bundleId"]),
		"apple-developer-id": PackedStringArray(["kind", "teamId", "bundleId", "certificateSha256"]),
		"app-store": PackedStringArray(["kind", "teamId", "bundleId", "storeId"]),
		"testflight": PackedStringArray(["kind", "teamId", "bundleId", "joinCode"]),
	}
	if not fields_map.has(kind):
		return false
	if not _exact_keys(val, fields_map[kind]):
		return false
	if platform == "Android" and kind != "android":
		return false
	elif platform == "Windows" and kind != "authenticode":
		return false
	elif platform == "macOS" and not (kind in ["website", "apple-developer-id", "app-store"]):
		return false
	elif platform == "iOS" and not (kind in ["app-store", "testflight"]):
		return false
	if val.has("certificateSha256") and not _is_hex64(val["certificateSha256"]):
		return false
	if val.has("publisher") and (not _is_plain_text(val["publisher"], 500) or str(val["publisher"]).strip_edges().is_empty()):
		return false
	if val.has("bundleId") and not _valid_app_id(val["bundleId"], platform):
		return false
	if val.has("teamId") and not _match_re("^[A-Z0-9]{10}$", val["teamId"]):
		return false
	if val.has("storeId") and not _match_re("^\\d{1,20}$", val["storeId"]):
		return false
	if val.has("joinCode") and not (platform == "iOS" and channel == "qa" and _match_re("^[A-Za-z0-9]{8}$", val["joinCode"])):
		return false
	return true

static func _parse_os_version(value) -> Array[int]:
	if not _match_re("^\\d{1,5}(?:\\.\\d{1,5}){0,3}$", value):
		return []
	var out: Array[int] = []
	for p in str(value).split("."):
		out.append(int(p))
	return out

static func _supports_os(actual_str: String, min_str: String) -> bool:
	var a := _parse_os_version(actual_str)
	var b := _parse_os_version(min_str)
	if a.is_empty() or b.is_empty():
		return false
	var n := maxi(a.size(), b.size())
	for i in range(n):
		var av := a[i] if i < a.size() else 0
		var bv := b[i] if i < b.size() else 0
		if av != bv:
			return av > bv
	return true

static func validate_config(cfg: Dictionary, dev: Dictionary) -> String:
	var plat := str(cfg.get("platform", ""))
	var ch := str(cfg.get("channel", ""))
	if not _is_slug(cfg.get("softwareId", "")) or not (plat in SUPPORTED_PLATFORMS) or not (ch in ["stable", "qa"]):
		return "INVALID_CONFIGURATION"
	if not _valid_app_id(cfg.get("applicationId", ""), plat):
		return "INVALID_CONFIGURATION"
	if not _validate_identity(cfg.get("identity", null), plat, ch):
		return "INVALID_CONFIGURATION"
	var id_d: Dictionary = cfg["identity"]
	if id_d.has("bundleId") and str(id_d["bundleId"]) != str(cfg["applicationId"]):
		return "INVALID_CONFIGURATION"
	var pks = cfg.get("publicKeys", null)
	if not (pks is Dictionary) or pks.is_empty():
		return "MISSING_PIN"
	for k in pks.keys():
		var dec := _decode_base64_strict(pks[k], 32, 32)
		if not bool(dec["ok"]):
			return "INVALID_BASE64"
	if not _is_safe_int(dev.get("versionCode", -1), 0):
		return "INVALID_DEVICE"
	var arch_list: Array = ARCH_BY_PLATFORM.get(plat, [])
	if not (str(dev.get("architecture", "")) in arch_list):
		return "INVALID_DEVICE"
	if _parse_os_version(dev.get("osVersion", "")).is_empty():
		return "INVALID_DEVICE"
	if plat == "Android" and not _match_re("^\\d{1,3}$", dev.get("osVersion", "")):
		return "INVALID_DEVICE"
	return ""

static func verify_envelope(core: Object, envelope_text: String, cfg: Dictionary, dev: Dictionary, checkpoint = null, now_ms: int = 0) -> Dictionary:
	var cfg_err := validate_config(cfg, dev)
	if not cfg_err.is_empty():
		return {"ok": false, "code": cfg_err}
	if core == null or not core.has_method("verify_ed25519_raw") or not core.has_method("sha256_hex"):
		return {"ok": false, "code": "CRYPTO_UNAVAILABLE"}
	var env_utf8: PackedByteArray = envelope_text.to_utf8_buffer()
	if env_utf8.size() == 0 or env_utf8.size() > MAX_ENVELOPE_BYTES:
		return {"ok": false, "code": "INVALID_ENVELOPE"}
	var envelope = JSON.parse_string(envelope_text)
	if not _exact_keys(envelope, PackedStringArray(["algorithm", "keyId", "payload", "signature"])):
		return {"ok": false, "code": "INVALID_FIELDS"}
	if str(envelope["algorithm"]) != "Ed25519":
		return {"ok": false, "code": "UNTRUSTED_KEY"}
	var key_id = envelope["keyId"]
	var pks: Dictionary = cfg["publicKeys"]
	if not (key_id is String) or not pks.has(key_id):
		return {"ok": false, "code": "UNTRUSTED_KEY"}

	var pub_dec := _decode_base64_strict(pks[key_id], 32, 32)
	var pay_dec := _decode_base64_strict(envelope["payload"], 0, MAX_PAYLOAD_BYTES)
	var sig_dec := _decode_base64_strict(envelope["signature"], 64, 64)
	if not (bool(pub_dec["ok"]) and bool(pay_dec["ok"]) and bool(sig_dec["ok"])):
		return {"ok": false, "code": "INVALID_BASE64"}

	# Verify Ed25519 strictly over the EXACT decoded payload bytes BEFORE interpreting JSON!
	var pay_bytes: PackedByteArray = pay_dec["bytes"]
	var sig_ok: bool = bool(core.verify_ed25519_raw(pub_dec["bytes"], pay_bytes, sig_dec["bytes"]))
	if not sig_ok:
		return {"ok": false, "code": "INVALID_SIGNATURE"}

	var payload_str := pay_bytes.get_string_from_utf8()
	if payload_str.to_utf8_buffer() != pay_bytes:
		return {"ok": false, "code": "INVALID_PAYLOAD"}
	var payload = JSON.parse_string(payload_str)
	if not _exact_keys(payload, PackedStringArray([
		"schemaVersion", "platform", "softwareId", "applicationId", "channel",
		"identity", "revision", "issuedAt", "expiresAt", "status", "release"
	])):
		return {"ok": false, "code": "INVALID_FIELDS"}
	if not _is_safe_int(payload["schemaVersion"], 0) or int(payload["schemaVersion"]) != 2:
		return {"ok": false, "code": "UNKNOWN_SCHEMA"}
	for fld in ["softwareId", "applicationId", "platform", "channel"]:
		if not (payload[fld] is String) or str(payload[fld]) != str(cfg[fld]):
			return {"ok": false, "code": "IDENTITY_MISMATCH"}
	if not _validate_identity(payload["identity"], str(payload["platform"]), str(payload["channel"])):
		return {"ok": false, "code": "INVALID_IDENTITY"}
	if canonical_json(payload["identity"]) != canonical_json(cfg["identity"]):
		return {"ok": false, "code": "IDENTITY_MISMATCH"}
	var status := str(payload["status"])
	if not _is_safe_int(payload["revision"], 0) or not (status in ["none", "published", "withdrawn"]):
		return {"ok": false, "code": "INVALID_STATE"}
	var rev := int(payload["revision"])

	var issued_p := _parse_iso_utc_ms(payload["issuedAt"])
	var expires_p := _parse_iso_utc_ms(payload["expiresAt"])
	if not (bool(issued_p["ok"]) and bool(expires_p["ok"])):
		return {"ok": false, "code": "INVALID_TIME"}
	var issued_ms := int(issued_p["ms"])
	var expires_ms := int(expires_p["ms"])
	if issued_ms > now_ms + CLOCK_SKEW_MS or expires_ms <= now_ms or expires_ms <= issued_ms or (expires_ms - issued_ms) > MAX_LIFETIME_MS:
		return {"ok": false, "code": "EXPIRED_OR_FUTURE"}

	var availability := "none"
	var release = payload["release"]
	var rel_ver := 0
	if status != "published":
		if release != null or (status == "none" and rev != 0) or (status == "withdrawn" and rev <= 0):
			return {"ok": false, "code": "INVALID_STATE"}
		availability = status
	else:
		if rev <= 0:
			return {"ok": false, "code": "INVALID_STATE"}
		if not _exact_keys(release, PackedStringArray([
			"releaseId", "softwareId", "versionCode", "versionName",
			"publishedAt", "notes", "pageUrl", "artifact"
		])):
			return {"ok": false, "code": "INVALID_FIELDS"}
		if not _is_slug(release["releaseId"]) or str(release["softwareId"]) != str(cfg["softwareId"]):
			return {"ok": false, "code": "INVALID_RELEASE"}
		if not _is_safe_int(release["versionCode"], 1) or not _is_plain_text(release["versionName"], 80) or str(release["versionName"]).strip_edges().is_empty():
			return {"ok": false, "code": "INVALID_RELEASE"}
		rel_ver = int(release["versionCode"])
		var pub_p := _parse_iso_utc_ms(release["publishedAt"])
		if not bool(pub_p["ok"]) or int(pub_p["ms"]) > issued_ms + CLOCK_SKEW_MS:
			return {"ok": false, "code": "INVALID_TIME"}
		var notes = release["notes"]
		if not _exact_keys(notes, PackedStringArray(["zh", "en"])) or not (_is_plain_text(notes["zh"]) and _is_plain_text(notes["en"])):
			return {"ok": false, "code": "INVALID_NOTES"}
		var artifact = release["artifact"]
		if not _exact_keys(artifact, PackedStringArray(["distribution", "sha256", "sizeBytes", "minOS", "architectures", "actionUrl"])):
			return {"ok": false, "code": "INVALID_FIELDS"}
		var urls := update_release_urls(cfg, str(release["releaseId"]))
		if str(release["pageUrl"]) != urls["pageUrl"] or str(artifact["actionUrl"]) != urls["actionUrl"]:
			return {"ok": false, "code": "UNTRUSTED_URL"}
		var id_kind := str(cfg["identity"]["kind"])
		var expected_dist := id_kind if (id_kind in ["app-store", "testflight"]) else "direct"
		if str(artifact["distribution"]) != expected_dist:
			return {"ok": false, "code": "DISTRIBUTION_MISMATCH"}
		if expected_dist == "direct":
			if not (_is_hex64(artifact["sha256"]) and _is_safe_int(artifact["sizeBytes"], 1)):
				return {"ok": false, "code": "INVALID_ARTIFACT"}
		else:
			if artifact["sha256"] != null or artifact["sizeBytes"] != null:
				return {"ok": false, "code": "INVALID_ARTIFACT"}
		if _parse_os_version(artifact["minOS"]).is_empty():
			return {"ok": false, "code": "INVALID_OS_VERSION"}
		if str(cfg["platform"]) == "Android" and not _match_re("^\\d{1,3}$", artifact["minOS"]):
			return {"ok": false, "code": "INVALID_OS_VERSION"}
		var archs = artifact["architectures"]
		if not (archs is Array) or archs.is_empty():
			return {"ok": false, "code": "INVALID_ARCHITECTURE"}
		var seen_arch: Dictionary = {}
		var allowed_archs: Array = ARCH_BY_PLATFORM[str(cfg["platform"])]
		for a in archs:
			if not (a is String) or not (a in allowed_archs) or seen_arch.has(a):
				return {"ok": false, "code": "INVALID_ARCHITECTURE"}
			seen_arch[a] = true
		if rel_ver <= int(dev["versionCode"]):
			availability = "current"
		elif not seen_arch.has(str(dev["architecture"])) or not _supports_os(str(dev["osVersion"]), str(artifact["minOS"])):
			availability = "incompatible"
		else:
			availability = "available"

	# Hourly envelope renewal changes ONLY issuedAt & expiresAt; business fields digest must stay identical!
	var business: Dictionary = payload.duplicate(true)
	business.erase("issuedAt")
	business.erase("expiresAt")
	var digest: String = str(core.sha256_hex(canonical_json(business).to_utf8_buffer()))
	if not _is_hex64(digest):
		return {"ok": false, "code": "CRYPTO_UNAVAILABLE"}

	var prev_max_ver := 0
	if checkpoint != null:
		if not (checkpoint is Dictionary) or not (_is_safe_int(checkpoint.get("revision", -1), 0) and _is_hex64(checkpoint.get("digest", "")) and _is_safe_int(checkpoint.get("maxVersionCode", -1), 0)):
			return {"ok": false, "code": "INVALID_CHECKPOINT"}
		var cp_rev := int(checkpoint["revision"])
		prev_max_ver = int(checkpoint["maxVersionCode"])
		if rev < cp_rev:
			return {"ok": false, "code": "REVISION_ROLLBACK"}
		if rev == cp_rev and digest != str(checkpoint["digest"]):
			return {"ok": false, "code": "REVISION_CONTENT_CHANGED"}
		if release != null and rel_ver < prev_max_ver:
			return {"ok": false, "code": "VERSION_ROLLBACK"}

	var next_cp := {
		"revision": rev,
		"digest": digest,
		"maxVersionCode": maxi(prev_max_ver, rel_ver),
	}
	return {
		"ok": true,
		"payload": payload,
		"release": release,
		"availability": availability,
		"expiresAtMs": expires_ms,
		"checkpoint": next_cp,
	}
