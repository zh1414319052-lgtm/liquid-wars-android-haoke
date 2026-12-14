# SPDX-License-Identifier: GPL-3.0-or-later
# Cross-platform Wi-Fi LAN TCP (GameWire) & UDP (LegacyLanDiscovery) compatible with Android 2.15.
class_name LanProtocol
extends RefCounted

const PORT_TCP := 51055
const PORT_UDP := 51056
const VERSION_CODE := 33

const RESEND_STEPS := 0x70
const PLAYER_POSITION_DATA := 0x71
const STEP_GAME := 0x72
const REGULATED_STEP := 0x73
const FAST_STEP := 0x74
const CLIENT_CURRENT_GAMESTEP := 0x75
const CLIENT_READY := 0x76
const CLIENT_READY_QUERY := 0x77
const KILL_GAME := 0x78
const CLIENT_EXIT := 0x79
const BACK_TO_MENU := 0x7A
const OUT_OF_TIME := 0x7B
const TIME_DIFF := 0x7C
const UPDATE_SERVER_NAME := 0x7D
const SET_TEAM := 0x7E
const SET_TIME_LIMIT := 0x7F
const SET_MAP := 0x80
const START_GAME := 0x81
const SEND_VERSION_CODE := 0x82
const SET_TEAM_SIZE := 0x83
const SET_OPERATIONS_MODE := 0x84

const UDP_QUERY := "9287349213846"
const UDP_RESPONSE := "2138479287348"

static func local_ipv4_addresses() -> PackedStringArray:
	var out := PackedStringArray()
	for ip in IP.get_local_addresses():
		if ":" in ip:
			continue
		if ip.begins_with("127.") or ip.begins_with("169.254.") or ip == "0.0.0.0":
			continue
		if not out.has(ip):
			out.append(ip)
	return out

static func primary_ip() -> String:
	var ips := local_ipv4_addresses()
	if ips.is_empty():
		return "127.0.0.1"
	for ip in ips:
		if ip.begins_with("192.168.") or ip.begins_with("10.") or ip.begins_with("172."):
			return ip
	return ips[0]

static func broadcast_targets() -> PackedStringArray:
	var out := PackedStringArray(["255.255.255.255"])
	for ip in local_ipv4_addresses():
		var parts := ip.split(".")
		if parts.size() == 4:
			var b := "%s.%s.%s.255" % [parts[0], parts[1], parts[2]]
			if not out.has(b):
				out.append(b)
	return out

static func send_frame(peer: StreamPeerTCP, args: PackedInt32Array) -> bool:
	if peer == null or peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		return false
	var argc := args.size()
	if argc <= 0 or argc > 63:
		return false
	var byte_len := argc * 4
	var buf := PackedByteArray()
	buf.resize(1 + byte_len)
	buf[0] = byte_len
	for i in range(argc):
		var v: int = args[i]
		var off := 1 + i * 4
		buf[off] = (v >> 24) & 0xFF
		buf[off + 1] = (v >> 16) & 0xFF
		buf[off + 2] = (v >> 8) & 0xFF
		buf[off + 3] = v & 0xFF
	return peer.put_data(buf) == OK

# Incremental non-blocking TCP wire reader for GameWire frames
class WireReader:
	var buffer: PackedByteArray = PackedByteArray()

	func feed(peer: StreamPeerTCP) -> void:
		if peer == null:
			return
		var avail := peer.get_available_bytes()
		if avail <= 0:
			return
		var res := peer.get_data(avail)
		if res[0] == OK:
			buffer.append_array(res[1])

	func pop_frame() -> PackedInt32Array:
		if buffer.size() < 1:
			return PackedInt32Array()
		var payload_len := int(buffer[0])
		if payload_len <= 0 or (payload_len % 4) != 0 or payload_len > 252:
			buffer.clear()
			return PackedInt32Array()
		if buffer.size() < 1 + payload_len:
			return PackedInt32Array()
		var argc := payload_len / 4
		var out := PackedInt32Array()
		out.resize(argc)
		for i in range(argc):
			var off := 1 + i * 4
			var u: int = (int(buffer[off]) << 24) | (int(buffer[off + 1]) << 16) | (int(buffer[off + 2]) << 8) | int(buffer[off + 3])
			if u >= 0x80000000:
				u -= 0x100000000
			out[i] = u
		buffer = buffer.slice(1 + payload_len)
		return out

# ============================================================================
# LAN Host (TCP Server on 51055 + UDP Discovery Responder on 51056)
# ============================================================================
class HostSession:
	extends RefCounted

	signal peers_changed()
	signal peer_message(peer_id: int, args: PackedInt32Array)
	signal peer_disconnected(peer_id: int)

	var server: TCPServer = null
	var udp_pub: PacketPeerUDP = null
	var active: bool = false
	var advertising: bool = false
	var room_name: String = ""
	var next_id: int = 1
	var peers: Dictionary = {} # peer_id -> { peer: StreamPeerTCP, reader: WireReader, version_ok: bool }
	var teams: PackedInt32Array = PackedInt32Array([0, -1, -1, -1, -1, -1]) # 0=host, >0=peer_id, -1=AI

	# Room settings mirrored to connecting clients
	var map_selection: int = 0
	var timeout_idx: int = 3
	var dots_per_team: int = 400
	var operations_mode: int = 0
	var ai_difficulty: int = 1
	var alliances: PackedInt32Array = PackedInt32Array([0, 1, 2, 3, 4, 5])

	func start(name_str: String) -> bool:
		stop()
		room_name = name_str.strip_edges()
		if room_name.is_empty():
			room_name = GameData.t("液态战争 PC 房间", "Liquid Wars PC Room")
		server = TCPServer.new()
		if server.listen(PORT_TCP) != OK:
			server = null
			return false
		active = true
		teams = PackedInt32Array([0, -1, -1, -1, -1, -1])
		start_advertising()
		return true

	func start_advertising() -> void:
		stop_advertising()
		udp_pub = PacketPeerUDP.new()
		if udp_pub.bind(PORT_UDP) == OK:
			advertising = true
		else:
			udp_pub = null
			advertising = false

	func stop_advertising() -> void:
		advertising = false
		if udp_pub != null:
			udp_pub.close()
			udp_pub = null

	func stop() -> void:
		stop_advertising()
		active = false
		for pid in peers.keys():
			var p: StreamPeerTCP = peers[pid].peer
			if p != null:
				p.disconnect_from_host()
		peers.clear()
		if server != null:
			server.stop()
			server = null
		teams = PackedInt32Array([0, -1, -1, -1, -1, -1])

	func connected_count() -> int:
		return peers.size()

	func formatted_room_name() -> String:
		var ai_tag := GameData.ai_name(ai_difficulty)
		return "%s [%s]" % [room_name, ai_tag]

	func send_to_one(pid: int, args: PackedInt32Array) -> void:
		if not peers.has(pid):
			return
		LanProtocol.send_frame(peers[pid].peer, args)

	func send_to_all(args: PackedInt32Array) -> void:
		for pid in peers.keys():
			LanProtocol.send_frame(peers[pid].peer, args)

	func send_name_to_one(pid: int) -> void:
		var utf8 := formatted_room_name().to_utf8_buffer()
		var msg := PackedInt32Array()
		msg.resize(1 + utf8.size())
		msg[0] = UPDATE_SERVER_NAME
		for i in range(utf8.size()):
			msg[1 + i] = int(utf8[i])
		send_to_one(pid, msg)

	func broadcast_room_settings() -> void:
		var utf8 := formatted_room_name().to_utf8_buffer()
		var name_msg := PackedInt32Array()
		name_msg.resize(1 + utf8.size())
		name_msg[0] = UPDATE_SERVER_NAME
		for i in range(utf8.size()):
			name_msg[1 + i] = int(utf8[i])
		send_to_all(name_msg)
		send_to_all(PackedInt32Array([SET_TIME_LIMIT, timeout_idx]))
		send_to_all(PackedInt32Array([SET_MAP, map_selection]))
		send_to_all(PackedInt32Array([SET_TEAM_SIZE, dots_per_team]))
		send_to_all(PackedInt32Array([SET_OPERATIONS_MODE, operations_mode]))

	func broadcast_start_game(seed_val: int, map_id: int) -> void:
		stop_advertising()
		var msg := PackedInt32Array([
			START_GAME, seed_val, map_id, dots_per_team,
			alliances[0], alliances[1], alliances[2], alliances[3], alliances[4], alliances[5],
			operations_mode
		])
		send_to_all(msg)

	func team_of_peer(pid: int) -> int:
		for i in range(6):
			if teams[i] == pid:
				return i
		return -1

	func poll() -> void:
		if not active:
			return
		# 1. UDP discovery responses
		if advertising and udp_pub != null:
			while udp_pub.get_available_packet_count() > 0:
				var pkt := udp_pub.get_packet()
				var src_ip := udp_pub.get_packet_ip()
				var src_port := udp_pub.get_packet_port()
				if pkt.get_string_from_ascii() == UDP_QUERY:
					var reply := (UDP_RESPONSE + formatted_room_name()).to_utf8_buffer()
					udp_pub.set_dest_address(src_ip, src_port)
					udp_pub.put_packet(reply)

		# 2. Accept new TCP clients (only while advertising / lobby open and slots < 5)
		if server != null and server.is_connection_available():
			var conn := server.take_connection()
			if conn != null:
				if not advertising or peers.size() >= 5:
					conn.disconnect_from_host()
				else:
					conn.set_no_delay(true)
					var pid := _alloc_id()
					# Handshake: immediately send 1 byte clientId
					conn.put_u8(pid)
					peers[pid] = { "peer": conn, "reader": WireReader.new(), "version_ok": false }
					# Assign first free AI team slot
					var assigned := -1
					for i in range(6):
						if teams[i] == -1:
							teams[i] = pid
							assigned = i
							break
					if assigned >= 0:
						send_to_one(pid, PackedInt32Array([SET_TEAM, assigned]))
						send_to_one(pid, PackedInt32Array([SEND_VERSION_CODE, VERSION_CODE]))
						send_name_to_one(pid)
						send_to_one(pid, PackedInt32Array([SET_TIME_LIMIT, timeout_idx]))
						send_to_one(pid, PackedInt32Array([SET_MAP, map_selection]))
						send_to_all(PackedInt32Array([SET_TEAM_SIZE, dots_per_team]))
						send_to_all(PackedInt32Array([SET_OPERATIONS_MODE, operations_mode]))
					peers_changed.emit()

		# 3. Poll connected peers
		var dead_ids: Array[int] = []
		for pid in peers.keys():
			var entry: Dictionary = peers[pid]
			var p: StreamPeerTCP = entry.peer
			p.poll()
			var st := p.get_status()
			if st == StreamPeerTCP.STATUS_NONE or st == StreamPeerTCP.STATUS_ERROR:
				dead_ids.append(pid)
				continue
			var r: WireReader = entry.reader
			r.feed(p)
			while true:
				var frame := r.pop_frame()
				if frame.is_empty():
					break
				if frame[0] == SEND_VERSION_CODE and frame.size() >= 2:
					if frame[1] != VERSION_CODE:
						dead_ids.append(pid)
						break
					entry.version_ok = true
				else:
					peer_message.emit(pid, frame)

		for pid in dead_ids:
			if peers.has(pid):
				var p: StreamPeerTCP = peers[pid].peer
				if p != null:
					p.disconnect_from_host()
				peers.erase(pid)
				for i in range(6):
					if teams[i] == pid:
						teams[i] = -1
				peer_disconnected.emit(pid)
				peers_changed.emit()

	func _alloc_id() -> int:
		for _i in range(255):
			var c := next_id
			next_id = 1 if c >= 255 else c + 1
			if not peers.has(c):
				return c
		return 1

# ============================================================================
# LAN Client (UDP Room Browser + TCP Client on 51055)
# ============================================================================
class ClientSession:
	extends RefCounted

	signal rooms_updated(rooms: Array)
	signal connected_ready(my_id: int)
	signal disconnected(reason: String)
	signal lobby_updated()
	signal match_started(cfg: Dictionary)
	signal server_message(args: PackedInt32Array)

	var udp_browser: PacketPeerUDP = null
	var browsing: bool = false
	var _last_query_ms: int = 0
	var discovered_rooms: Dictionary = {} # ip -> { name, ip, port, seen_ms }

	var tcp: StreamPeerTCP = null
	var reader: WireReader = WireReader.new()
	var handshake_done: bool = false
	var my_id: int = 0
	var connected_ip: String = ""
	var room_name: String = ""

	var my_team: int = 1
	var map_selection: int = 0
	var map_id: int = -1
	var timeout_idx: int = 3
	var time_limit: int = 180
	var dots_per_team: int = 400
	var operations_mode: int = 0
	var alliances: PackedInt32Array = PackedInt32Array([0, 1, 2, 3, 4, 5])

	func start_browsing() -> void:
		stop_browsing()
		udp_browser = PacketPeerUDP.new()
		udp_browser.set_broadcast_enabled(true)
		if udp_browser.bind(0) == OK:
			browsing = true
			_last_query_ms = 0
			discovered_rooms.clear()

	func stop_browsing() -> void:
		browsing = false
		if udp_browser != null:
			udp_browser.close()
			udp_browser = null

	func connect_to(ip: String, port: int = PORT_TCP, label: String = "") -> bool:
		disconnect_tcp(false)
		connected_ip = ip.strip_edges()
		room_name = label if not label.is_empty() else connected_ip
		tcp = StreamPeerTCP.new()
		reader = WireReader.new()
		handshake_done = false
		my_id = 0
		if tcp.connect_to_host(connected_ip, port) != OK:
			tcp = null
			return false
		return true

	func disconnect_tcp(notify: bool = true, reason: String = "") -> void:
		if tcp != null:
			tcp.disconnect_from_host()
			tcp = null
		handshake_done = false
		my_id = 0
		reader = WireReader.new()
		if notify:
			disconnected.emit(reason)

	func is_connected_peer() -> bool:
		return tcp != null and tcp.get_status() == StreamPeerTCP.STATUS_CONNECTED and handshake_done

	func send(args: PackedInt32Array) -> void:
		if tcp != null and handshake_done:
			LanProtocol.send_frame(tcp, args)

	func poll() -> void:
		var now := Time.get_ticks_msec()
		# 1. UDP discovery polling
		if browsing and udp_browser != null:
			if now - _last_query_ms >= 1000:
				_last_query_ms = now
				var q := UDP_QUERY.to_ascii_buffer()
				for dst in LanProtocol.broadcast_targets():
					udp_browser.set_dest_address(dst, PORT_UDP)
					udp_browser.put_packet(q)
			var dirty := false
			while udp_browser.get_available_packet_count() > 0:
				var pkt := udp_browser.get_packet()
				var src_ip := udp_browser.get_packet_ip()
				if pkt.size() > UDP_RESPONSE.length():
					var prefix := pkt.slice(0, UDP_RESPONSE.length()).get_string_from_ascii()
					if prefix == UDP_RESPONSE:
						var rname := pkt.slice(UDP_RESPONSE.length()).get_string_from_utf8()
						discovered_rooms[src_ip] = {
							"name": rname,
							"ip": src_ip,
							"port": PORT_TCP,
							"seen_ms": now
						}
						dirty = true
			for k in discovered_rooms.keys():
				if now - int(discovered_rooms[k].seen_ms) > 4500:
					discovered_rooms.erase(k)
					dirty = true
			if dirty:
				rooms_updated.emit(discovered_rooms.values())

		# 2. TCP client polling
		if tcp == null:
			return
		tcp.poll()
		var st := tcp.get_status()
		if st == StreamPeerTCP.STATUS_ERROR or st == StreamPeerTCP.STATUS_NONE:
			disconnect_tcp(true, GameData.t("连接已断开或无法连接房主", "Connection lost or failed"))
			return
		if st != StreamPeerTCP.STATUS_CONNECTED:
			return
		if not handshake_done:
			if tcp.get_available_bytes() >= 1:
				var res := tcp.get_data(1)
				if res[0] == OK and res[1].size() == 1:
					my_id = int(res[1][0])
					if my_id >= 1:
						tcp.set_no_delay(true)
						handshake_done = true
						LanProtocol.send_frame(tcp, PackedInt32Array([SEND_VERSION_CODE, VERSION_CODE]))
						connected_ready.emit(my_id)
					else:
						disconnect_tcp(true, GameData.t("握手失败", "Handshake failed"))
						return
			return

		reader.feed(tcp)
		while true:
			var frame := reader.pop_frame()
			if frame.is_empty():
				break
			_handle_frame(frame)

	func _handle_frame(args: PackedInt32Array) -> void:
		var cmd := args[0]
		if cmd == UPDATE_SERVER_NAME and args.size() > 1:
			var raw := PackedByteArray()
			raw.resize(args.size() - 1)
			for i in range(1, args.size()):
				raw[i - 1] = args[i] & 0xFF
			room_name = raw.get_string_from_utf8()
			lobby_updated.emit()
		elif cmd == SET_TEAM and args.size() >= 2:
			my_team = args[1]
			lobby_updated.emit()
		elif cmd == SET_TIME_LIMIT and args.size() >= 2:
			timeout_idx = clampi(args[1], 0, GameData.TIMEOUT_SECONDS.size() - 1)
			time_limit = GameData.TIMEOUT_SECONDS[timeout_idx]
			lobby_updated.emit()
		elif cmd == SET_MAP and args.size() >= 2:
			map_selection = clampi(args[1], 0, GameData.MAPS_ZH.size() - 1)
			map_id = -1 if map_selection == 0 else map_selection
			lobby_updated.emit()
		elif cmd == SET_TEAM_SIZE and args.size() >= 2:
			dots_per_team = args[1]
			lobby_updated.emit()
		elif cmd == SET_OPERATIONS_MODE and args.size() >= 2:
			operations_mode = clampi(args[1], 0, 1)
			lobby_updated.emit()
		elif cmd == SEND_VERSION_CODE and args.size() >= 2:
			if args[1] != VERSION_CODE:
				disconnect_tcp(true, GameData.t("联机版本不兼容，请确保双方均为 2.15 版", "Incompatible protocol version (requires 2.15)"))
		elif cmd == START_GAME and args.size() == 11:
			var cfg := {
				"mode": "lan_client",
				"team": my_team,
				"seed": args[1],
				"map_id": args[2],
				"dots_per_team": args[3],
				"alliances": PackedInt32Array([args[4], args[5], args[6], args[7], args[8], args[9]]),
				"operations_mode": args[10],
				"time_limit": time_limit,
				"ai_difficulty": 1,
				"tactical_flags": 0
			}
			match_started.emit(cfg)
		else:
			server_message.emit(args)
