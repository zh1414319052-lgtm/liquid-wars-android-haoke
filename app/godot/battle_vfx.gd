class_name BattleVfx extends Node3D
## Read-only, bounded instancing using a 4x4 procedural VFX atlas + HDR bloom accents.
## All motion is driven strictly by simulation game time so pause freezes every effect.
const LIMIT := 2560
const STRIDE := 20 # 12 transform + 4 color + 4 custom_data
const COLORS := [
    Color("ffd780"), Color("d8b184"), Color("65c9f0"), Color("c2abff"),
    Color("c9c1ee"), Color("c6a8ed"), Color("ffe2a2"), Color("ff8795"),
    Color("91dcc0"), Color("efb486"), Color("91b9d1"), Color("ffcf9d"),
    Color("91d9dc"), Color("c7c1e6"), Color("9ea9e1"), Color("f6b19b"),
    Color("edd6a5"), Color("b9dfce"), Color("b2c0e1"), Color("f3d4a0"),
    Color("65c9f0"), Color("4ce3b2")
]

# Tile indices in res://assets/visual3d/vfx_atlas.png
const T_GLOW := 0
const T_RING := 1
const T_SNOW := 2
const T_SPARK := 3
const T_COMET := 4
const T_RUNE := 5
const T_VORTEX := 6
const T_RIPPLE := 7
const T_FROST := 8
const T_HEX := 9
const T_BAR := 10
const T_SHARD := 11
const T_HORIZON := 12
const T_ARC := 13
const T_DISC := 14
const T_PETAL := 15

var mesh := MultiMesh.new()
var buffer := PackedFloat32Array()
var used := 0
var last_epoch := -1
var previous: Dictionary = {}
var births: Dictionary = {}
var site_owners: Dictionary = {}
var events: Dictionary = {}
var bursts: Array[Dictionary] = []
var armies: Dictionary = {}
var clash_points: Array[Vector3] = []
var clash_colors: Array[Color] = []
var clock := 0.0
var bounds := Rect2()
var initialized := false
var center_elevation := 6.0

func _ready() -> void:
    var plane := PlaneMesh.new()
    plane.size = Vector2.ONE
    var material := ShaderMaterial.new()
    material.shader = preload("res://vfx.gdshader")
    material.set_shader_parameter("vfx_atlas", preload("res://assets/visual3d/vfx_atlas.png"))
    plane.material = material
    mesh.transform_format = MultiMesh.TRANSFORM_3D
    mesh.use_colors = true
    mesh.use_custom_data = true
    mesh.mesh = plane
    mesh.instance_count = LIMIT
    mesh.visible_instance_count = 0
    mesh.custom_aabb = AABB(Vector3(-40, -10, -2100), Vector3(3340, 180, 2140))
    var node := MultiMeshInstance3D.new()
    node.multimesh = mesh
    node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(node)
    buffer.resize(LIMIT * STRIDE)

func set_clash_points(points: Array[Vector3], colors: Array[Color]) -> void:
    clash_points = points
    clash_colors = colors

func _emit(p: Vector3, sx: float, sz: float, angle: float, color: Color, tile: int = T_GLOW, hdr: float = 1.15) -> void:
    if used >= LIMIT or color.a <= 0.005 or not bounds.has_point(Vector2(p.x, -p.z)):
        return
    var ca := cos(angle)
    var sa := sin(angle)
    var at := used * STRIDE
    buffer[at] = ca * sx;      buffer[at + 1] = 0.0;  buffer[at + 2] = -sa * sz; buffer[at + 3] = p.x
    buffer[at + 4] = 0.0;      buffer[at + 5] = 1.0;  buffer[at + 6] = 0.0;      buffer[at + 7] = p.y
    buffer[at + 8] = sa * sx;  buffer[at + 9] = 0.0;  buffer[at + 10] = ca * sz; buffer[at + 11] = p.z
    buffer[at + 12] = color.r; buffer[at + 13] = color.g; buffer[at + 14] = color.b; buffer[at + 15] = color.a
    buffer[at + 16] = float(tile) / 16.0
    buffer[at + 17] = clampf(hdr / 3.0, 0.2, 1.0)
    buffer[at + 18] = 0.0
    buffer[at + 19] = 0.0
    used += 1

func _bar(a: Vector3, b: Vector3, width: float, color: Color, hdr: float = 1.0) -> void:
    var d := b - a
    _emit((a + b) * 0.5, maxf(0.15, d.length()), width, atan2(d.z, d.x), color, T_BAR, hdr)

func _burst(kind: int, p: Vector3, owner: int, amount: int = 1) -> void:
    if bursts.size() >= 72:
        bursts.pop_front()
    bursts.append({"kind": kind, "p": p, "owner": owner, "at": clock, "amount": amount})

func _team_color(owner: int) -> Color:
    if owner >= 0 and owner < ExpeditionPalette.COLORS.size():
        return ExpeditionPalette.COLORS[owner]
    return Color("e8d9a6")

func _persistent(kind: int, p: Vector3, radius: float) -> void:
    var base_col: Color = COLORS[mini(kind, 21)]
    if kind == 2:
        # Frozen army: crisp icy frost fracture + clear translucent ring + sharp snowflakes (zero glaring white bloom!).
        var frost := Color(0.50, 0.86, 1.0, 0.28)
        _emit(p + Vector3(0, 0.12, 0), radius * 2.10, radius * 2.10, 0.2, frost, T_FROST, 1.05)
        _emit(p + Vector3(0, 0.22, 0), radius * 2.04, radius * 2.04, clock * 0.06, Color(0.58, 0.90, 1.0, 0.36), T_RING, 1.15)
        for j in 6:
            var a := float(j) * TAU / 6.0 + 0.25 + clock * 0.12
            var q := p + Vector3(cos(a), 0.35, sin(a)) * (radius * 0.94)
            _emit(q, 4.8, 4.8, -a * 1.4, Color(0.76, 0.96, 1.0, 0.78), T_SNOW, 1.38)
    elif kind == 6 or kind == 16:
        # Invincible / shield: crisp golden hexagonal barrier without blinding blowout.
        var gold := Color(0.98, 0.86, 0.44, 0.44)
        _emit(p + Vector3(0, 0.24, 0), radius * 2.14, radius * 2.14, clock * 0.24, gold, T_HEX, 1.24)
        _emit(p + Vector3(0, 0.28, 0), radius * 2.00, radius * 2.00, -clock * 0.18, Color(1.0, 0.94, 0.70, 0.30), T_RUNE, 1.15)
        for j in 6:
            var a := float(j) * TAU / 6.0 + clock * 0.45
            _emit(p + Vector3(cos(a), 0.35, sin(a)) * radius, 3.8, 3.8, a, Color(1.0, 0.92, 0.62, 0.72), T_SPARK, 1.42)
    elif kind == 5 or kind == 18:
        # Phase / invisible: subtle ethereal swirling aura + soft motes.
        var alpha := 0.22 if kind == 18 else 0.38
        _emit(p + Vector3(0, 0.2, 0), radius * 1.95, radius * 1.95, clock * 0.32, Color(base_col.r, base_col.g, base_col.b, alpha * 0.7), T_VORTEX, 1.15)
        for j in 7:
            var a := float(j) * 2.399 + clock * 0.26
            var r := radius * (0.62 + 0.28 * sin(clock * 1.4 + j))
            _emit(p + Vector3(cos(a), 0.3, sin(a)) * r, 3.4, 2.0, a, Color(base_col.r, base_col.g, base_col.b, alpha), T_COMET, 1.25)
    elif kind == 21 or kind == 11:
        # Cleanse immunity: serene emerald-cyan hex shield + rising luminous feathers (keeps paint crisp underneath).
        var mint := Color(0.32, 0.92, 0.74, 0.46)
        _emit(p + Vector3(0, 0.22, 0), radius * 2.08, radius * 2.08, -clock * 0.22, mint, T_HEX, 1.22)
        for j in 8:
            var a := float(j) * TAU / 8.0 - clock * 0.35
            var f := fmod(clock * 0.55 + float(j) * 0.125, 1.0)
            var r := radius * (0.86 + f * 0.22)
            _emit(p + Vector3(cos(a) * r, 0.3 + f * 1.6, sin(a) * r), 3.8, 1.6, a + PI * 0.5, Color(0.56, 0.98, 0.84, (1.0 - f) * 0.74), T_COMET, 1.38)
    elif kind == 1:
        # Speed boost: crisp trailing comet arcs around the army.
        for j in 8:
            var a := float(j) * TAU / 8.0 + clock * 1.15
            _emit(p + Vector3(cos(a), 0.25, sin(a)) * (radius * 0.86), 5.2, 1.8, a + PI * 0.5, Color(1.0, 0.84, 0.50, 0.68), T_COMET, 1.32)
    elif kind == 7:
        # Death / danger mark: pulsing crimson tactical warning ring.
        var pulse := 0.55 + 0.45 * sin(clock * 5.0)
        _emit(p + Vector3(0, 0.22, 0), radius * 2.12, radius * 2.12, -clock * 0.4, Color(0.98, 0.40, 0.44, 0.42 + pulse * 0.24), T_RUNE, 1.28)
    elif kind >= 9:
        # Counter / buff families: crisp clean segmented tactical halo.
        var c := Color(base_col.r, base_col.g, base_col.b, 0.48)
        _emit(p + Vector3(0, 0.2, 0), radius * 2.04, radius * 2.04, clock * 0.2 + float(kind) * 0.4, c, T_RUNE, 1.18)

func _draw_sites(frame: PackedFloat32Array) -> void:
    var site_count := int(frame[3])
    var site_offset := 16 + int(frame[0]) * 16
    if site_count <= 0 or site_offset + site_count * 8 > frame.size():
        return
    for i in site_count:
        var a := site_offset + i * 8
        var p := Vector3(frame[a], frame[a + 1] + 0.45, frame[a + 2])
        var owner := int(frame[a + 3])
        var progress := clampf(frame[a + 4] / 4000.0, 0.0, 1.0)
        var contested := frame[a + 5] > 0.5
        var born := int(frame[a + 6])
        var pulse_ms := frame[a + 7]

        # Detect ownership change & spawn bursts cleanly on simulation clock.
        if site_owners.has(i) and int(site_owners[i]) != owner:
            _burst(-3, p + Vector3(0, 0.3, 0), owner)
        site_owners[i] = owner
        if births.has(i) and born > int(births[i]):
            _burst(0, p + Vector3(0, 0.4, 0), owner, born - int(births[i]))
        births[i] = born

        var col := _team_color(owner)
        var ring_r := 39.0 # Matches Operations::RADIUS = 38 closely
        # Crisp, eye-friendly tactical boundary (kept below Bloom blowout so fighting armies stay razor clear).
        _emit(p, ring_r * 1.92, ring_r * 1.92, 0.0, Color(col.r, col.g, col.b, 0.05 if owner >= 0 else 0.03), T_DISC, 0.85)
        var rot := clock * (0.24 if owner >= 0 else 0.12) * (1.0 if i % 2 == 0 else -1.0)
        _emit(p + Vector3(0, 0.08, 0), ring_r * 2.02, ring_r * 2.02, rot, Color(col.r, col.g, col.b, 0.34 if owner >= 0 else 0.24), T_RUNE, 0.95)
        # Subtle inner beacon glow under the outpost core.
        var breath := 0.78 + 0.22 * sin(clock * 2.2 + float(i) * 1.7)
        _emit(p + Vector3(0, 0.14, 0), 14.5 * breath, 14.5 * breath, 0.0, Color(col.r, col.g, col.b, 0.28), T_GLOW, 1.05)

        # Restrained capture progress arc (clean thin segments, never blinding white halo).
        if progress > 0.01:
            var segs := maxi(1, int(ceil(progress * 16.0)))
            var prog_col := Color(0.92, 0.78, 0.38, 0.44) if owner < 0 else Color(0.92, 0.44, 0.34, 0.46)
            for s in segs:
                var ang := -PI * 0.5 + (float(s) + 0.5) * (TAU / 16.0)
                _emit(p + Vector3(0, 0.18, 0), ring_r * 2.12, ring_r * 2.12, ang, prog_col, T_ARC, 1.05)

        # Contested warning: crisp thin coral pulse (no foggy glare covering battling armies).
        if contested:
            var warn_f := fmod(clock * 1.15 + float(i) * 0.3, 1.0)
            var warn_col := Color(0.94, 0.40, 0.30, (1.0 - warn_f) * 0.32)
            _emit(p + Vector3(0, 0.22, 0), (16.0 + warn_f * ring_r * 1.75) * 2.0, (16.0 + warn_f * ring_r * 1.75) * 2.0, clock * 0.6, warn_col, T_RING, 1.06)
            for k in 4:
                var ka := float(k) * TAU / 4.0 + clock * 1.6
                var kp := p + Vector3(cos(ka) * ring_r * 0.92, 0.30, sin(ka) * ring_r * 0.92)
                _emit(kp, 3.2, 3.2, ka, Color(1.0, 0.72, 0.42, 0.46), T_SPARK, 1.12)

        # Live production fluid ripple driven by authoritative pulseAgeMs (0..950ms).
        if pulse_ms >= 0.0 and pulse_ms < 950.0:
            var pf := pulse_ms / 950.0
            var pr := (8.0 + pf * ring_r * 1.05) * 2.0
            _emit(p + Vector3(0, 0.2, 0), pr, pr, pf * 0.9, Color(col.r, col.g, col.b, (1.0 - pf) * 0.52), T_RIPPLE, 1.22)

func _draw_black_hole(frame: PackedFloat32Array) -> void:
    if int(frame[8]) == 0:
        return
    # Map center 3D event horizon: deep void singularity (T_HORIZON) + violet-amber accretion disk + gravity comets.
    var center := Vector3(1632.0, center_elevation + 1.2, -1024.0)
    var pulse := 1.0 + 0.05 * sin(clock * 4.2)
    _emit(center + Vector3(0, 0.1, 0), 118.0 * pulse, 118.0 * pulse, 0.0, Color(0.20, 0.06, 0.38, 0.28), T_GLOW, 0.90)
    _emit(center + Vector3(0, 0.2, 0), 88.0 * pulse, 88.0 * pulse, -clock * 1.45, Color(0.56, 0.22, 0.94, 0.50), T_VORTEX, 1.20)
    _emit(center + Vector3(0, 0.28, 0), 58.0, 58.0, clock * 2.25, Color(0.96, 0.56, 0.18, 0.46), T_VORTEX, 1.26)
    _emit(center + Vector3(0, 0.35, 0), 34.0 * pulse, 34.0 * pulse, -clock * 0.65, Color(0.86, 0.58, 1.0, 0.96), T_HORIZON, 1.28)
    _emit(center + Vector3(0, 0.40, 0), 38.0 * pulse, 38.0 * pulse, -clock * 0.9, Color(0.95, 0.66, 0.32, 0.44), T_RING, 1.32)
    for j in 16:
        var f := fmod(clock * 0.88 + float(j) / 16.0, 1.0)
        var radius := (1.0 - f * f) * 76.0 + 13.0
        var ang := float(j) * 2.39996 + f * f * 4.4 + clock * 0.65
        var q := center + Vector3(cos(ang) * radius, 0.44, sin(ang) * radius)
        var fade_in_out := clampf(1.0 - absf(f - 0.48) * 1.9, 0.0, 1.0) * 0.82
        var scol := Color(1.0, 0.72, 0.32, fade_in_out) if j % 3 == 0 else Color(0.72, 0.42, 1.0, fade_in_out)
        _emit(q, 8.0 * (1.0 - f * 0.42), 2.1, ang + 2.35, scol, T_COMET, 1.42)

func _draw_clashes() -> void:
    if clash_points.is_empty():
        return
    # Scheme 2 matching clash accents: crisp matte pure-faction paint droplets hopping gently off the seam.
    for i in clash_points.size():
        var p := clash_points[i]
        var col := clash_colors[i] if i < clash_colors.size() else Color(0.95, 0.86, 0.65)
        for s in 3:
            var sf := fmod(clock * 2.8 + float(i * 3 + s) * 0.33, 1.0)
            var ang := float(i * 5 + s) * 2.399 + clock * 0.45
            var dist := 2.2 + sf * 6.8
            var sp := p + Vector3(cos(ang) * dist, 0.48 + sin(sf * PI) * 1.4, sin(ang) * dist)
            var sz := (3.1 - sf * 1.5)
            _emit(sp, sz, sz, ang, Color(col.r, col.g, col.b, (1.0 - sf) * 0.85), T_DISC, 0.94)

func _draw_ambient_motes(frame: PackedFloat32Array) -> void:
    # Subtle sunlit pollen/dust motes drifting slowly across the camera viewport; freezes on pause.
    var vw := frame[6]
    var vh := frame[7]
    if vw <= 1.0 or vh <= 1.0 or vw > 1800.0:
        return
    var left := frame[4]
    var bottom := frame[5]
    for i in 16:
        var fi := float(i)
        var sx := fmod(fi * 0.6180339 + clock * (0.011 + fmod(fi * 0.13, 0.012)), 1.0)
        var sy := fmod(fi * 0.3819660 + sin(clock * 0.35 + fi * 1.7) * 0.04 + clock * 0.006, 1.0)
        var wx := left + sx * vw
        var wy := bottom + sy * vh
        var alpha := (0.06 + 0.08 * (0.5 + 0.5 * sin(clock * 1.1 + fi * 2.3)))
        var sz := (1.8 + fmod(fi * 0.7, 1.6)) * clampf(vw / 420.0, 0.65, 1.5)
        _emit(Vector3(wx, 18.0 + fmod(fi, 4.0) * 2.0, -wy), sz, sz, 0.0, Color(1.0, 0.97, 0.84, alpha), T_GLOW, 1.2)

func update_frame(frame: PackedFloat32Array, offset: int, count: int, seconds: float) -> void:
    var epoch := int(frame[2])
    if epoch != last_epoch or seconds < clock:
        previous.clear()
        births.clear()
        site_owners.clear()
        events.clear()
        bursts.clear()
        clash_points.clear()
        clash_colors.clear()
        initialized = false
        last_epoch = epoch
    clock = seconds
    used = 0
    armies.clear()
    bounds = Rect2(frame[4] - 50.0, frame[5] - 50.0, frame[6] + 100.0, frame[7] + 100.0)

    var current: Dictionary = {}
    for i in count:
        var a := offset + i * 10
        if int(frame[a]) == 50:
            armies[int(frame[a + 6])] = Vector3(frame[a + 2], frame[a + 3] + 0.6, frame[a + 4])

    for i in count:
        var a := offset + i * 10
        var kind := int(frame[a])
        var id := int(frame[a + 1])
        var owner := int(frame[a + 6])
        var p := Vector3(frame[a + 2], frame[a + 3] + 0.75, frame[a + 4])
        if kind < 2 or kind == 6 or kind == 8 or (kind >= 20 and kind < 40):
            var hp := clampf(frame[a + 8], 0.0, 1.0)
            var eating := frame[a + 7] > 0.5
            current[id] = {"kind": kind, "hp": hp, "p": p, "eating": eating, "owner": owner}
            var color: Color = Color("f6ce68") if kind == 8 else Color("ff7a88") if kind == 6 else COLORS[kind - 20 if kind >= 20 else (20 if kind == 0 else 21)]
            # Grounded soft contact shadow + crisp non-glaring pickup rune halo beneath floating item.
            var pulse := 0.88 + 0.12 * sin(clock * 2.6 + float(id))
            _emit(p + Vector3(0.9, -0.60, 0.9), 11.2, 11.2, 0.0, Color(0.05, 0.08, 0.06, 0.30), T_DISC, 0.68)
            _emit(p + Vector3(0, -0.54, 0), 12.8 * pulse, 12.8 * pulse, 0.0, Color(color.r, color.g, color.b, 0.22 if eating else 0.14), T_DISC, 1.05)
            _emit(p + Vector3(0, -0.48, 0), 11.0 * sqrt(maxf(hp, 0.2)), 11.0 * sqrt(maxf(hp, 0.2)), clock * (1.2 if eating else 0.35) + float(id), Color(color.r, color.g, color.b, 0.62 if eating else 0.44), T_RUNE, 1.28 if eating else 1.12)
            if hp < 0.999:
                var bar := p + Vector3(0, 2.5, -7.2)
                _bar(bar + Vector3(-4.2, 0, 0), bar + Vector3(4.2, 0, 0), 1.05, Color(0.06, 0.13, 0.16, 0.88), 0.95)
                _bar(bar + Vector3(-4.0, 0.05, 0), bar + Vector3(-4.0 + 8.0 * hp, 0.05, 0), 0.65, color, 1.22)
            if eating:
                # Curved swirling energy comet trails siphoned from the pickup into the devouring army.
                var goal: Vector3 = armies.get(owner, p + Vector3(8, 0, 0))
                var direction := goal - p
                direction.y = 0.0
                if direction.length() > 36.0:
                    direction = direction.normalized() * 36.0
                var perp := Vector3(-direction.z, 0.0, direction.x).normalized() if direction.length() > 0.1 else Vector3(0, 0, 1)
                for j in 10:
                    var f := fmod(clock * 1.55 + float(j) * 0.1, 1.0)
                    var ang := float(j) * 2.399 + float(id)
                    var start := p + Vector3(cos(ang), 0.4, sin(ang)) * (4.4 * sqrt(maxf(hp, 0.15)))
                    var side_arc := sin(f * PI) * (5.5 if j % 2 == 0 else -5.5)
                    var q := start.lerp(p + direction, f) + perp * side_arc
                    q.y += sin(f * PI) * 2.2
                    var next_q := start.lerp(p + direction, minf(1.0, f + 0.06)) + perp * (sin(minf(1.0, f + 0.06) * PI) * (5.5 if j % 2 == 0 else -5.5))
                    var dir_ang := atan2(next_q.z - q.z, next_q.x - q.x)
                    var c := Color(color.r, color.g, color.b, (1.0 - f) * 0.82)
                    _emit(q, 3.4 + (1.0 - f) * 2.4, 1.25, dir_ang, c, T_COMET, 1.36)
                # Crisp erosion shards right around the item body.
                for k in 4:
                    var sf := fmod(clock * 2.2 + float(k) * 0.25 + float(id) * 0.13, 1.0)
                    var sa := float(k) * TAU / 4.0 + clock * 2.1
                    var sp := p + Vector3(cos(sa) * (2.5 + sf * 5.0), 0.9, sin(sa) * (2.5 + sf * 5.0))
                    _emit(sp, 2.8 * (1.0 - sf * 0.5), 2.8 * (1.0 - sf * 0.5), sa, Color(1.0, 0.94, 0.78, (1.0 - sf) * 0.78), T_SPARK, 1.42)
            elif initialized and not previous.has(id):
                _burst(-2, p, owner)
        elif kind >= 60 and kind < 82:
            _persistent(kind - 60, p, frame[a + 5])
        elif kind >= 100 and kind < 122:
            if not events.has(id) and clock - frame[a + 7] < 1.8:
                events[id] = clock
                _burst(kind - 100, p, owner, int(frame[a + 8]))
        elif kind == 130:
            # 3D King Core (王核): distinct elevated golden-crowned core + pulsing guard halo + crisp HP bar.
            var kcol := _team_color(owner)
            var is_own := frame[a + 7] > 0.5
            var khp := clampf(frame[a + 8], 0.0, 1.0)
            var crown_col := Color(1.0, 0.86, 0.34, 0.88) if is_own else Color(1.0, 0.56, 0.28, 0.86)
            var kpulse := 1.0 + 0.08 * sin(clock * 3.4 + float(owner))
            _emit(p + Vector3(0.8, -0.35, 0.8), 11.5, 11.5, 0.0, Color(0.04, 0.06, 0.06, 0.40), T_DISC, 0.70)
            _emit(p + Vector3(0.0, -0.15, 0.0), 14.5 * kpulse, 14.5 * kpulse, clock * 0.45, Color(crown_col.r, crown_col.g, crown_col.b, 0.46), T_HEX, 1.24)
            _emit(p + Vector3(0.0, 0.05, 0.0), 10.6, 10.6, -clock * 0.7, crown_col, T_RING, 1.32)
            _emit(p + Vector3(0.0, 0.16, 0.0), 7.8, 7.8, 0.0, Color(kcol.r, kcol.g, kcol.b, 0.96), T_DISC, 1.10)
            _emit(p + Vector3(0.0, 0.24, 0.0), 4.0 * kpulse, 4.0 * kpulse, clock * 0.9, Color(1.0, 0.95, 0.72, 0.85), T_PETAL, 1.36)
            for k in 4:
                var ka := float(k) * TAU / 4.0 + clock * 1.1
                var kp := p + Vector3(cos(ka) * 6.8, 0.32, sin(ka) * 6.8)
                _emit(kp, 3.0, 3.0, ka, crown_col, T_SPARK, 1.38)
            var bar := p + Vector3(0.0, 2.7, -9.2)
            _bar(bar + Vector3(-6.8, 0.0, 0.0), bar + Vector3(6.8, 0.0, 0.0), 2.2, Color(0.05, 0.11, 0.14, 0.94), 0.95)
            _bar(bar + Vector3(-6.3, 0.08, 0.0), bar + Vector3(-6.3 + 12.6 * khp, 0.08, 0.0), 1.35, crown_col, 1.32)
        elif kind == 131:
            # King Captured triumphant golden shockwave!
            if not events.has(id) and clock - frame[a + 7] < 2.2:
                events[id] = clock
                _burst(-10, p, owner, int(frame[a + 8]))

    for id in previous:
        if not current.has(id):
            var old: Dictionary = previous[id]
            if old.hp < 0.22 and old.eating:
                _burst(-1 if old.kind == 8 else -2, old.p, old.owner)
    previous = current
    initialized = true

    for id in events.keys():
        if clock - float(events[id]) > 4.0:
            events.erase(id)

    _draw_sites(frame)
    _draw_black_hole(frame)
    _draw_clashes()

    for index in range(bursts.size() - 1, -1, -1):
        var burst: Dictionary = bursts[index]
        var age := clock - float(burst.at)
        if age > 1.35:
            bursts.remove_at(index)
            continue
        var f := clampf(age / 1.35, 0.0, 1.0)
        var ease_out := 1.0 - pow(1.0 - f, 2.4)
        var kind: int = burst.kind
        var p: Vector3 = burst.p
        var col: Color
        if kind == -10:
            col = Color("ffdb58")
        elif kind == -3:
            col = _team_color(int(burst.owner))
        elif kind == -1:
            col = Color("ffd976")
        elif kind == -2:
            col = Color("8af0cf")
        else:
            col = COLORS[mini(kind, 21)]
        var fade := (1.0 - f) * 0.82

        # Restrained center accent at burst start (crisp colored pulse, zero blinding white flashbang).
        if f < 0.30:
            var flash_a := (1.0 - f / 0.30) * 0.48
            _emit(p + Vector3(0, 0.5, 0), 13.5 * (0.45 + f * 1.6), 13.5 * (0.45 + f * 1.6), f * 2.0, Color(col.r, col.g, col.b, flash_a), T_PETAL, 1.24)

        if kind == 2 or kind == 20:
            # Time Freeze: crisp icy shockwave + ground frost cracks + flying snowflakes (no whiteout).
            _emit(p + Vector3(0, 0.35, 0), (8.0 + ease_out * 48.0), (8.0 + ease_out * 48.0), f * 0.6, Color(0.50, 0.88, 1.0, fade * 0.72), T_RING, 1.28)
            _emit(p + Vector3(0, 0.2, 0), (14.0 + ease_out * 32.0), (14.0 + ease_out * 32.0), 0.3, Color(0.66, 0.92, 1.0, fade * 0.52), T_FROST, 1.12)
            for j in 8:
                var ang := float(j) * TAU / 8.0 + 0.2
                var r := 6.0 + ease_out * (20.0 + float(j % 3) * 5.5)
                _emit(p + Vector3(cos(ang) * r, 0.6, sin(ang) * r), 5.6 * (1.0 - f * 0.4), 5.6 * (1.0 - f * 0.4), ang + f * 2.2, Color(0.76, 0.96, 1.0, fade * 0.88), T_SNOW, 1.42)
        elif kind == 11 or kind == 21:
            # Cleanse: crisp dual turquoise shockwave + rising cleansing comet feathers.
            _emit(p + Vector3(0, 0.38, 0), 10.0 + ease_out * 44.0, 10.0 + ease_out * 44.0, -f, Color(0.36, 0.95, 0.78, fade * 0.75), T_RING, 1.30)
            _emit(p + Vector3(0, 0.32, 0), 6.0 + ease_out * 30.0, 6.0 + ease_out * 30.0, f * 1.4, Color(0.78, 1.0, 0.92, fade * 0.58), T_HEX, 1.24)
            for j in 12:
                var ang := float(j) * TAU / 12.0 + f * 0.9
                var r := 5.0 + ease_out * (19.0 + float(j % 3) * 3.8)
                _emit(p + Vector3(cos(ang) * r, 0.5 + sin(f * PI) * 3.0, sin(ang) * r), 5.0 * (1.0 - f * 0.35), 1.9, ang, Color(0.62, 0.98, 0.86, fade * 0.88), T_COMET, 1.40)
        elif kind == 3:
            # Teleport: swirling violet portal vortex + crisp dual ring.
            var portal_s := 12.0 + sin(f * PI) * 26.0
            _emit(p + Vector3(0, 0.3, 0), portal_s, portal_s, f * 5.2, Color(0.72, 0.50, 1.0, fade * 0.78), T_VORTEX, 1.34)
            _emit(p + Vector3(0, 0.4, 0), 8.0 + ease_out * 34.0, 8.0 + ease_out * 34.0, -f * 2.5, Color(0.86, 0.76, 1.0, fade * 0.65), T_RING, 1.28)
            for j in 10:
                var ang := float(j) * 2.399 + f * 4.0
                var r := (1.0 - f) * 22.0 + 3.0
                _emit(p + Vector3(cos(ang) * r, 0.6, sin(ang) * r), 4.2, 4.2, ang, Color(0.86, 0.74, 1.0, fade * 0.85), T_SPARK, 1.44)
        elif kind == -10:
            # King Captured celebration: majestic double golden ring + 18 radiant comets + team sparks.
            var gold := Color(1.0, 0.86, 0.36, fade * 0.88)
            var tcol := _team_color(int(burst.owner))
            _emit(p + Vector3(0, 0.42, 0), 16.0 + ease_out * 92.0, 16.0 + ease_out * 92.0, f * 1.1, gold, T_RING, 1.38)
            _emit(p + Vector3(0, 0.36, 0), 12.0 + ease_out * 64.0, 12.0 + ease_out * 64.0, -f * 1.4, Color(tcol.r, tcol.g, tcol.b, fade * 0.72), T_HEX, 1.30)
            for j in 18:
                var ang := float(j) * TAU / 18.0 + f * 0.35
                var r := 8.0 + ease_out * (34.0 + float(j % 3) * 10.0)
                var q := p + Vector3(cos(ang) * r, 0.8 + sin(f * PI) * 4.0, sin(ang) * r)
                _emit(q, 6.2 * (1.0 - f * 0.45), 2.4, ang, gold if j % 2 == 0 else Color(tcol.r, tcol.g, tcol.b, fade * 0.86), T_COMET, 1.42)
        elif kind == -3:
            # Outpost capture celebration: rich team-colored shockwave + 12 stars (stays vivid, never whiteout).
            var c_ring := Color(col.r, col.g, col.b, fade * 0.78)
            _emit(p + Vector3(0, 0.35, 0), 18.0 + ease_out * 68.0, 18.0 + ease_out * 68.0, f * 0.8, c_ring, T_RING, 1.30)
            _emit(p + Vector3(0, 0.3, 0), 14.0 + ease_out * 48.0, 14.0 + ease_out * 48.0, -f * 1.1, Color(1.0, 0.94, 0.76, fade * 0.52), T_RIPPLE, 1.20)
            for j in 12:
                var ang := float(j) * TAU / 12.0 + 0.15
                var r := 10.0 + ease_out * 32.0
                _emit(p + Vector3(cos(ang) * r, 0.65, sin(ang) * r), 5.2 * (1.0 - f * 0.5), 5.2 * (1.0 - f * 0.5), ang, c_ring, T_SPARK, 1.42)
        elif kind == 0:
            # Production pulse: crisp upward glowing motes + gentle expanding fluid ripple.
            var c_prod := Color(_team_color(int(burst.owner)).r, _team_color(int(burst.owner)).g, _team_color(int(burst.owner)).b, fade * 0.76)
            _emit(p + Vector3(0, 0.25, 0), 12.0 + ease_out * 32.0, 12.0 + ease_out * 32.0, f, c_prod, T_RIPPLE, 1.22)
            for j in 8:
                var ang := float(j) * 2.399 + 0.4
                var r := 5.0 + ease_out * 17.0
                _emit(p + Vector3(cos(ang) * r, 0.4 + sin(f * PI) * 2.8, sin(ang) * r), 3.2 * (1.0 - f * 0.4), 3.2 * (1.0 - f * 0.4), ang, c_prod, T_GLOW, 1.36)
        else:
            # Pickup / death / general tactical burst: crisp colored shockwave + crystal shards + sparks.
            var c_gen := Color(col.r, col.g, col.b, fade * 0.76)
            _emit(p + Vector3(0, 0.32, 0), 7.0 + ease_out * 28.0, 7.0 + ease_out * 28.0, f * 1.2, c_gen, T_RING, 1.26)
            var inward := kind == 4 or kind == 7
            var rays := 14 if kind == 7 else 10
            for j in rays:
                var ang := float(j) * 2.399 + (f * 2.4 if kind == 4 else 0.2)
                var radius := (1.0 - f if inward else ease_out) * (16.0 + float(j % 4) * 3.2) + 2.5
                var q := p + Vector3(cos(ang) * radius, 0.45 + sin(f * PI) * (1.8 + float(j % 3) * 0.6), sin(ang) * radius)
                var tile := T_SHARD if (j % 2 == 0) else T_SPARK
                _emit(q, (1.0 - f * 0.45) * 3.8 + 0.9, (1.0 - f * 0.45) * 2.3 + 0.7, ang, c_gen, tile, 1.38)

    if seconds > 0.01 and (count > 0 or int(frame[3]) > 0):
        _draw_ambient_motes(frame)

    mesh.buffer = buffer
    mesh.visible_instance_count = used
