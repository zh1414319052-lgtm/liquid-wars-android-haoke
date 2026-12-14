extends SceneTree

var host: LanProtocol.HostSession
var client: LanProtocol.ClientSession
var got_start := false
var got_step := false
var frames := 0

func _init() -> void:
	host = LanProtocol.HostSession.new()
	client = LanProtocol.ClientSession.new()
	client.match_started.connect(func(cfg: Dictionary) -> void:
		got_start = (int(cfg.map_id) == 7 and int(cfg.dots_per_team) == 800)
		print("LAN_TEST client received START_GAME map=", cfg.map_id, " dots=", cfg.dots_per_team)
		var step_pkt := PackedInt32Array()
		step_pkt.resize(63)
		step_pkt[0] = LanProtocol.STEP_GAME
		step_pkt[1] = LanProtocol.REGULATED_STEP
		step_pkt[2] = 0
		host.send_to_all(step_pkt)
	)
	client.server_message.connect(func(args: PackedInt32Array) -> void:
		if args.size() == 63 and args[0] == LanProtocol.STEP_GAME:
			got_step = true
			print("LAN_TEST client received STEP_GAME len=", args.size(), " step=", args[2])
	)
	if not host.start("QA_Loopback_Room"):
		push_error("LAN_TEST host failed to bind 51055")
		quit(1)
		return
	host.map_selection = 7
	host.dots_per_team = 800
	client.connect_to("127.0.0.1", LanProtocol.PORT_TCP, "Loopback")

func _process(_delta: float) -> bool:
	frames += 1
	host.poll()
	client.poll()
	if client.is_connected_peer() and host.connected_count() == 1 and not got_start and frames > 5:
		host.broadcast_start_game(998877, 7)
	if got_start and got_step:
		print("LAN_TEST_PASSED team=", client.my_team, " room=", client.room_name)
		client.disconnect_tcp(false)
		host.stop()
		quit(0)
		return true
	if frames > 180:
		push_error("LAN_TEST timeout connected=" + str(client.is_connected_peer()) + " start=" + str(got_start) + " step=" + str(got_step))
		client.disconnect_tcp(false)
		host.stop()
		quit(2)
		return true
	return false
