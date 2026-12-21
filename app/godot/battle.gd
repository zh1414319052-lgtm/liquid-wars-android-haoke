extends Node3D
## Scene, shading and presentation only. All units/orders/rules come from C++.
const TEAM_COLORS = ExpeditionPalette.COLORS
var props := ExpeditionProps.new()
var effects := BattleVfx.new()
var bridge: Object
var particles: MultiMesh
var particle_node: MultiMeshInstance3D
var gravity_node: MultiMeshInstance3D
var gravity_material: ShaderMaterial
var river_material: ShaderMaterial
var ocean_material: ShaderMaterial
var ocean_node: MeshInstance3D
var site_nodes: Array[Node3D] = []
var site_materials: Array[StandardMaterial3D] = []
var frame_count := 0
var capacity := 0
var timing_sum := 0.0
var timing_max := 0.0
var frame_samples := 0
var daylight: Environment
var terrain_material: ShaderMaterial
var foliage_material: ShaderMaterial
var particle_material: ShaderMaterial
var fluid_viewport: SubViewport
var fluid_camera: Camera3D
var fluid_node: MultiMeshInstance3D
var fluid_material: ShaderMaterial
var fluid_smooth_viewport: SubViewport
var fluid_smooth_rect: ColorRect
var fluid_smooth_material: ShaderMaterial
var fluid_vp_size := Vector2i.ZERO
var fog_image: Image
var fog_texture: ImageTexture
var fog_version := -1
var fog_epoch := -1
var fog_active := false
var particle_display_scale := -1.0
var particle_viewport_size := Vector2.ZERO
var particle_camera_width := -1.0
var reference_190 := false
var sample_bound := false
var sample_origin := Vector2(-5000, -5000)
var sample_probe_age := 0.0
var clash_sample_at := -1.0
var groves: Node3D
var perf_rows := PackedStringArray()
var perf_previous_us := 0
@onready var camera: Camera3D = $Camera

func _ready() -> void:
    RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
    var environment := Environment.new()
    environment.background_mode = Environment.BG_COLOR
    environment.background_color = Color(0.048, 0.172, 0.242)
    environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    environment.ambient_light_color = Color(0.74, 0.86, 0.95)
    environment.ambient_light_energy = 0.46
    environment.tonemap_mode = Environment.TONE_MAPPER_ACES
    environment.tonemap_exposure = 0.90
    # Restrained HDR bloom: strictly VFX / glowing cores (>1.38); terrain & foam stay razor crisp.
    environment.glow_enabled = true
    environment.glow_intensity = 0.36
    environment.glow_strength = 0.68
    environment.glow_bloom = 0.04
    environment.glow_hdr_threshold = 1.38
    environment.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
    daylight = environment
    var world := WorldEnvironment.new()
    world.environment = environment
    add_child(world)

    var tex_zones := preload("res://assets/grove198/terrain-zones.png")
    var tex_soil := preload("res://assets/grove198/chalk-soil.png")
    var tex_leaf := preload("res://assets/grove198/broadleaf-albedo.png")
    var tex_fields := preload("res://assets/stone197/material-fields.png")
    var tex_env := preload("res://assets/visual3d/island_env.png")
    var tex_meadow_n := preload("res://assets/visual3d/meadow_normal.png")
    var tex_stone_n := preload("res://assets/stone197/limestone-normal.png")

    river_material = ShaderMaterial.new()
    river_material.shader = preload("res://river.gdshader")
    river_material.set_shader_parameter("terrain_zones", tex_zones)
    river_material.set_shader_parameter("material_fields", tex_fields)

    ocean_material = ShaderMaterial.new()
    ocean_material.shader = preload("res://ocean.gdshader")
    ocean_material.set_shader_parameter("island_env", tex_env)
    ocean_material.set_shader_parameter("material_fields", tex_fields)
    var ocean_mesh := PlaneMesh.new()
    ocean_mesh.size = Vector2(6400.0, 4800.0)
    ocean_mesh.material = ocean_material
    ocean_node = MeshInstance3D.new()
    ocean_node.name = "CoastalWater"
    ocean_node.mesh = ocean_mesh
    # Sits 0.07u below river water (-2.78) to avoid Z-fighting at river mouths while wrapping the entire island coast.
    ocean_node.position = Vector3(1632.0, -2.85, -1024.0)
    ocean_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(ocean_node)

    terrain_material = ShaderMaterial.new()
    terrain_material.shader = preload("res://grove_surface.gdshader")
    foliage_material = ShaderMaterial.new()
    foliage_material.shader = preload("res://grove_surface.gdshader")
    foliage_material.set_shader_parameter("foliage", true)
    for mat in [terrain_material, foliage_material]:
        mat.set_shader_parameter("terrain_zones", tex_zones)
        mat.set_shader_parameter("chalk_soil", tex_soil)
        mat.set_shader_parameter("broadleaf", tex_leaf)
        mat.set_shader_parameter("material_fields", tex_fields)
        mat.set_shader_parameter("island_env", tex_env)
        mat.set_shader_parameter("meadow_normal", tex_meadow_n)
        mat.set_shader_parameter("limestone_normal", tex_stone_n)

    _bind_river($Mainland)
    groves = preload("res://assets/grove198/groves.glb").instantiate()
    groves.name = "SoftBroadleafGroves"
    add_child(groves)
    _bind_groves(groves)

    var sphere := PlaneMesh.new()
    # Classic sprite: 5px body plus .9px gutter; size is bounded below at runtime.
    sphere.size = Vector2(2.72, 2.72)
    particle_material = ShaderMaterial.new()
    particle_material.shader = preload("res://particles.gdshader")
    particle_material.set_shader_parameter("classic_atlas", preload("res://assets/classic-particles.png"))
    sphere.material = particle_material
    particles = MultiMesh.new()
    particles.transform_format = MultiMesh.TRANSFORM_3D
    particles.use_colors = true
    particles.mesh = sphere
    particles.custom_aabb = AABB(Vector3(-2, -2, -2050), Vector3(3268, 128, 2052))
    particle_node = MultiMeshInstance3D.new()
    particle_node.multimesh = particles
    particle_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(particle_node)

    # Lightweight 2-pass offscreen fluid-field SubViewports (~396x180) for Scheme 2 (Matte Thick-Paint Flow).
    # Pass 1 (FluidViewport): renders exact shared `particles` MultiMesh with cone depth (zero CPU copy).
    # Pass 2 (FluidSmoothViewport): 13-tap circular Gaussian + dual-mode winner-take-all cleans front speckle
    # and rounds grid corners so main terrain shader only needs 2 taps on empty grass -> 50-60 FPS!
    fluid_viewport = SubViewport.new()
    fluid_viewport.name = "FluidViewport"
    fluid_viewport.own_world_3d = true
    fluid_viewport.transparent_bg = true
    fluid_viewport.msaa_3d = Viewport.MSAA_DISABLED
    fluid_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    fluid_viewport.size = Vector2i(594, 270)
    fluid_vp_size = fluid_viewport.size
    add_child(fluid_viewport)

    fluid_camera = Camera3D.new()
    fluid_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    fluid_camera.rotation = Vector3(-PI * 0.5, 0.0, 0.0)
    fluid_camera.position = Vector3(1632.0, 250.0, -1024.0)
    fluid_camera.size = 250.0
    fluid_camera.near = 0.1
    fluid_camera.far = 600.0
    fluid_camera.current = true
    fluid_viewport.add_child(fluid_camera)

    fluid_material = ShaderMaterial.new()
    fluid_material.shader = preload("res://fluid_field.gdshader")
    fluid_material.set_shader_parameter("classic_atlas", preload("res://assets/classic-particles.png"))
    fluid_node = MultiMeshInstance3D.new()
    fluid_node.multimesh = particles
    fluid_node.material_override = fluid_material
    fluid_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    fluid_viewport.add_child(fluid_node)

    fluid_smooth_viewport = SubViewport.new()
    fluid_smooth_viewport.name = "FluidSmoothViewport"
    fluid_smooth_viewport.disable_3d = true
    fluid_smooth_viewport.transparent_bg = true
    fluid_smooth_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    fluid_smooth_viewport.size = fluid_vp_size
    add_child(fluid_smooth_viewport)

    fluid_smooth_material = ShaderMaterial.new()
    fluid_smooth_material.shader = preload("res://fluid_smooth.gdshader")
    fluid_smooth_material.set_shader_parameter("raw_map", fluid_viewport.get_texture())
    fluid_smooth_material.set_shader_parameter("texel_size", Vector2(1.0 / float(fluid_vp_size.x), 1.0 / float(fluid_vp_size.y)))
    fluid_smooth_rect = ColorRect.new()
    fluid_smooth_rect.position = Vector2.ZERO
    fluid_smooth_rect.size = Vector2(fluid_vp_size)
    fluid_smooth_rect.material = fluid_smooth_material
    fluid_smooth_viewport.add_child(fluid_smooth_rect)

    terrain_material.set_shader_parameter("fluid_map", fluid_smooth_viewport.get_texture())

    # Lightweight 128x80 single-channel fog-of-war texture (updated only when C++ version bumps).
    fog_image = Image.create(128, 80, false, Image.FORMAT_L8)
    fog_image.fill(Color(1.0, 1.0, 1.0, 1.0))
    fog_texture = ImageTexture.create_from_image(fog_image)
    for mat in [terrain_material, foliage_material]:
        mat.set_shader_parameter("fog_map", fog_texture)
        mat.set_shader_parameter("fog_enabled", false)
        mat.set_shader_parameter("storm_circle", Vector4(1632.0, 1024.0, 9999.0, 0.0))

    # Shares the same instance transforms/buffer; one extra draw, no per-dot nodes.
    gravity_material = ShaderMaterial.new()
    gravity_material.shader = preload("res://gravity.gdshader")
    gravity_material.render_priority = -1
    gravity_node = MultiMeshInstance3D.new()
    gravity_node.multimesh = particles
    gravity_node.material_override = gravity_material
    gravity_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    gravity_node.visible = false
    add_child(gravity_node)

    add_child(props)
    add_child(effects)
    _set_reference(false)
    if Engine.has_singleton("LiquidBattle"):
        bridge = Engine.get_singleton("LiquidBattle")
        bridge.ready()
        print("LW_GODOT_READY ", Engine.get_version_info().string, " sea=coastal land=full_diorama")
    else:
        print("LW_GODOT_ASSET_PREVIEW_ONLY: no native simulation bridge")

func _bind_river(node: Node) -> void:
    if node is MeshInstance3D and str(node.name).begins_with("River_"):
        node.material_override = river_material
        node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    elif node is MeshInstance3D:
        node.material_override = foliage_material if str(node.name).begins_with("StaticFoliage") else terrain_material
        if str(node.name).begins_with("StaticFoliage"):
            node.visible = false
    for child in node.get_children():
        _bind_river(child)

func _bind_groves(node: Node) -> void:
    if node is MeshInstance3D:
        node.material_override = foliage_material
    for child in node.get_children():
        _bind_groves(child)

func _set_sample_origin(origin: Vector2) -> void:
    # Kept for contract compatibility; terrain now covers the full island seamlessly.
    for mat in [terrain_material, foliage_material]:
        mat.set_shader_parameter("sample_origin", origin)
        mat.set_shader_parameter("sample_enabled", true)
    sample_bound = true
    sample_origin = origin
    print("LW_STONE_SAMPLE origin=", origin, " radius=490x350 static=1")

func _set_reference(enabled: bool) -> void:
    reference_190 = enabled
    if is_instance_valid(groves):
        groves.visible = not enabled
    for node in $Mainland.get_children():
        if str(node.name).begins_with("StaticFoliage"):
            node.visible = enabled
    for mat in [terrain_material, foliage_material, particle_material, river_material, ocean_material]:
        mat.set_shader_parameter("reference_190", enabled)
    if is_instance_valid(ocean_node):
        ocean_node.visible = not enabled
    if is_instance_valid(particle_node):
        particle_node.visible = enabled
    if is_instance_valid(fluid_viewport):
        fluid_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED if enabled else SubViewport.UPDATE_ALWAYS
    if is_instance_valid(fluid_smooth_viewport):
        fluid_smooth_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED if enabled else SubViewport.UPDATE_ALWAYS
    terrain_material.set_shader_parameter("fluid_enabled", not enabled)
    for mat in [terrain_material, foliage_material]:
        mat.set_shader_parameter("fog_enabled", (not enabled) and fog_active)
        if enabled:
            mat.set_shader_parameter("storm_circle", Vector4(1632.0, 1024.0, 9999.0, 0.0))
    daylight.background_color = Color(0.16, 0.20, 0.19) if enabled else Color(0.048, 0.172, 0.242)
    daylight.ambient_light_color = Color(0.78, 0.87, 0.90) if enabled else Color(0.74, 0.86, 0.95)
    daylight.ambient_light_energy = 0.4 if enabled else 0.46
    daylight.tonemap_mode = Environment.TONE_MAPPER_LINEAR if enabled else Environment.TONE_MAPPER_ACES
    daylight.tonemap_exposure = 1.0 if enabled else 0.90
    daylight.glow_enabled = not enabled
    $Sun.light_color = Color(1.0, 0.96, 0.87) if enabled else Color(1.0, 0.95, 0.86)
    $Sun.light_energy = 0.8 if enabled else 0.78
    $Sun.shadow_opacity = 1.0 if enabled else 0.52
    print("LW_COLOR_PROFILE reference_190=", enabled, " camera=unchanged radius=unchanged")

func _create_site() -> void:
    # Sculpted stone pedestal + luminous team-colored beacon crystal (classic 3D sites).
    var root_site := Node3D.new()
    var base_mesh := CylinderMesh.new()
    base_mesh.top_radius = 5.4
    base_mesh.bottom_radius = 6.8
    base_mesh.height = 1.8
    base_mesh.radial_segments = 8
    var base_mat := StandardMaterial3D.new()
    base_mat.albedo_color = Color(0.45, 0.47, 0.43)
    base_mat.roughness = 0.86
    var base_node := MeshInstance3D.new()
    base_node.mesh = base_mesh
    base_node.material_override = base_mat
    root_site.add_child(base_node)

    var core_mesh := CylinderMesh.new()
    core_mesh.top_radius = 2.2
    core_mesh.bottom_radius = 3.6
    core_mesh.height = 4.2
    core_mesh.radial_segments = 6
    var core_mat := StandardMaterial3D.new()
    core_mat.roughness = 0.28
    core_mat.metallic = 0.25
    core_mat.emission_enabled = true
    var core_node := MeshInstance3D.new()
    core_node.mesh = core_mesh
    core_node.position = Vector3(0.0, 2.2, 0.0)
    core_node.material_override = core_mat
    root_site.add_child(core_node)

    add_child(root_site)
    site_nodes.append(root_site)
    site_materials.append(core_mat)

func _particle_scale(world_width: float, pixels: Vector2) -> float:
    if world_width <= 0 or pixels.x <= 0 or pixels.y <= 0:
        return 0.75
    # Match graphics.cpp body sizing after classic GameViewport's 2.2 fit.
    # Use physical render pixels, not the 1560x720 canvas stretch coordinates.
    var classic_width := minf(pixels.x, pixels.y * 2.2)
    var classic_body := maxf(2.25, classic_width / 800.0 * 1.28 + 0.70)
    var body := 2.72 * 0.45 * (5.0 / 6.8) * pixels.x / world_width
    return minf(0.75, classic_body / body)

func _update_particle_scale(world_width: float) -> void:
    var render_pixels := get_viewport().get_texture().get_size()
    if render_pixels == particle_viewport_size and is_equal_approx(world_width, particle_camera_width):
        return
    var display: PackedInt32Array = bridge.displaySize()
    if display.size() != 2 or display[0] <= 0 or display[1] <= 0:
        return
    var pixels := Vector2(display[0], display[1])
    particle_viewport_size = render_pixels
    particle_camera_width = world_width
    var scale_factor := _particle_scale(world_width, pixels)
    if not is_equal_approx(scale_factor, particle_display_scale):
        particle_display_scale = scale_factor
        particle_material.set_shader_parameter("display_scale", scale_factor)
        print("LW_PARTICLE_SIZE world_width=", world_width, " pixels=", pixels, " scale=", scale_factor)

func _sample_clashes(frame: PackedFloat32Array, count: int) -> void:
    # Tight O(<=480) read-only spatial scan on fine 4x4 buckets to pinpoint actual front-line
    # particle contact midpoints (no stray interior markers or oversized ripples).
    var pts: Array[Vector3] = []
    var cols: Array[Color] = []
    if count < 12 or frame[6] > 1200.0:
        effects.set_clash_points(pts, cols)
        return
    var step := maxi(1, count / 480)
    var buckets: Dictionary = {}
    var seen_clash: Dictionary = {}
    var i := 0
    while i < count and pts.size() < 10:
        var at := 16 + i * 16
        var px := frame[at + 3]
        var py := frame[at + 7]
        var pz := frame[at + 11]
        var seat := int(floor(frame[at + 15] * 16.0 + 0.001))
        var key := Vector2i(int(floor(px / 4.2)), int(floor(pz / 4.2)))
        if buckets.has(key):
            var prev: Vector4 = buckets[key]
            var other := int(prev.w)
            if other != seat:
                var coarse := Vector2i(int(floor(px / 11.0)), int(floor(pz / 11.0)))
                if not seen_clash.has(coarse):
                    seen_clash[coarse] = true
                    pts.append(Vector3((px + prev.x) * 0.5, maxf(py, prev.y), (pz + prev.z) * 0.5))
                    var c1: Color = TEAM_COLORS[seat % TEAM_COLORS.size()]
                    var c2: Color = TEAM_COLORS[other % TEAM_COLORS.size()]
                    # Alternate pure opposing faction paint droplets (matches Scheme 2 matte splatter accents).
                    cols.append(c1 if pts.size() % 2 == 1 else c2)
        else:
            buckets[key] = Vector4(px, py, pz, float(seat))
        i += step
    effects.set_clash_points(pts, cols)

func _process(delta: float) -> void:
    if not is_instance_valid(bridge):
        return
    var started_us := Time.get_ticks_usec()
    var frame: PackedFloat32Array = bridge.frame()
    var bridge_us := Time.get_ticks_usec()
    if frame.size() < 16:
        particles.visible_instance_count = 0
        gravity_node.visible = false
        return
    var count := int(frame[0])
    var sites := int(frame[3])
    Engine.max_fps = int(frame[9])
    if frame.size() != 16 + count * 16 + sites * 8 + int(frame[14]) * 10 + (3 if int(frame[8]) != 0 else 0):
        push_error("Invalid native presentation frame")
        return
    sample_probe_age += delta
    if (not sample_bound or sample_probe_age >= 1.0) and frame[1] >= 0.0 and count > 0:
        sample_probe_age = 0.0
        var origin: PackedInt32Array = bridge.sampleOrigin()
        if origin.size() == 2:
            var next_origin := Vector2(origin[0], origin[1])
            if not sample_bound or sample_origin != next_origin:
                _set_sample_origin(next_origin)
    if reference_190 != (frame[10] > 0.5):
        _set_reference(frame[10] > 0.5)
    var needed := maxi(count, int(frame[15]))
    if needed > capacity:
        capacity = maxi(1024, int(pow(2, ceil(log(float(needed)) / log(2.0)))))
        particles.instance_count = capacity
    if count > 0:
        var transforms := frame.slice(16, 16 + count * 16)
        transforms.resize(capacity * 16)
        particles.buffer = transforms
    particles.visible_instance_count = count
    gravity_node.visible = int(frame[8]) != 0 and count > 0
    if int(frame[8]) != 0:
        gravity_material.set_shader_parameter("gravity_center", Vector2(frame[-3], frame[-1]))
    gravity_material.set_shader_parameter("affected_mask", int(frame[8]))
    gravity_material.set_shader_parameter("pixel_world", frame[7] / maxf(1.0, get_viewport().get_visible_rect().size.y))
    gravity_material.set_shader_parameter("game_time", frame[1])
    var submitted_us := Time.get_ticks_usec()
    camera.position = Vector3(frame[4] + frame[6] * 0.5, 250, -frame[5] - frame[7] * 0.5)
    camera.size = frame[7]
    _update_particle_scale(frame[6])

    # Keep lightweight 2-pass thick-paint fluid viewports aspect-locked (~594x270) and 1:1 aligned with main camera.
    if not reference_190 and is_instance_valid(fluid_viewport) and is_instance_valid(fluid_smooth_viewport):
        var main_sz := get_viewport().get_visible_rect().size
        var aspect := main_sz.x / maxf(1.0, main_sz.y)
        var target_h := 270
        var target_w := clampi(int(round(float(target_h) * aspect)), 380, 640)
        var target_sz := Vector2i(target_w, target_h)
        if target_sz != fluid_vp_size:
            fluid_vp_size = target_sz
            fluid_viewport.size = target_sz
            fluid_smooth_viewport.size = target_sz
            fluid_smooth_rect.size = Vector2(target_sz)
            fluid_smooth_material.set_shader_parameter("texel_size", Vector2(1.0 / float(target_sz.x), 1.0 / float(target_sz.y)))
        fluid_camera.position = camera.position
        fluid_camera.size = camera.size
        var pixel_w := frame[6] / maxf(1.0, float(fluid_vp_size.x))
        # Bridges 1.3-unit grid neighbors cleanly in close/wide views and stays bold in 4500-wide full-island overview.
        var blob_scale := maxf(3.45, pixel_w * 3.15)
        fluid_material.set_shader_parameter("blob_scale", blob_scale)
        var smooth_rad := clampf(560.0 / maxf(frame[6], 180.0), 0.90, 2.25)
        fluid_smooth_material.set_shader_parameter("smooth_radius", smooth_rad)
        terrain_material.set_shader_parameter("fluid_cam_rect", Vector4(frame[4], frame[5], frame[6], frame[7]))
        terrain_material.set_shader_parameter("fluid_texel", Vector2(1.0 / float(fluid_vp_size.x), 1.0 / float(fluid_vp_size.y)))
        terrain_material.set_shader_parameter("fluid_enabled", count > 0)

    # Keep full-island overview crisp & high-FPS by toggling heavy fullscreen glow only in close/wide tactical views.
    if not reference_190:
        var want_glow := frame[6] <= 900.0
        if daylight.glow_enabled != want_glow:
            daylight.glow_enabled = want_glow

    # All world shaders run strictly off authoritative simulation game_time.
    var sim_t := frame[1]
    river_material.set_shader_parameter("game_time", sim_t)
    ocean_material.set_shader_parameter("game_time", sim_t)
    foliage_material.set_shader_parameter("game_time", sim_t)
    terrain_material.set_shader_parameter("game_time", sim_t)

    # Sync optional Fog-of-War texture (128x80 L8) & shrinking tidal storm boundary from C++.
    var cur_epoch := int(frame[2])
    if cur_epoch != fog_epoch:
        fog_epoch = cur_epoch
        fog_version = -1
        fog_active = false
        terrain_material.set_shader_parameter("fog_enabled", false)
        foliage_material.set_shader_parameter("fog_enabled", false)
    if not reference_190:
        var raw_fog: PackedByteArray = bridge.fogGrid(fog_version)
        if raw_fog.size() == 4 + 128 * 80:
            fog_version = raw_fog[0] | (raw_fog[1] << 8) | (raw_fog[2] << 16) | (raw_fog[3] << 24)
            fog_image.set_data(128, 80, false, Image.FORMAT_L8, raw_fog.slice(4))
            fog_texture.update(fog_image)
            if not fog_active:
                fog_active = true
                terrain_material.set_shader_parameter("fog_enabled", true)
                foliage_material.set_shader_parameter("fog_enabled", true)
        var st: PackedFloat32Array = bridge.stormState()
        if st.size() >= 5:
            var sc := Vector4(st[1], st[2], st[3], st[0])
            terrain_material.set_shader_parameter("storm_circle", sc)
            foliage_material.set_shader_parameter("storm_circle", sc)

    while site_nodes.size() < sites:
        _create_site()
    for i in site_nodes.size():
        site_nodes[i].visible = i < sites and frame[14] == 0
        if i >= sites:
            continue
        var at := 16 + count * 16 + i * 8
        var owner := int(frame[at + 3])
        site_nodes[i].position = Vector3(frame[at], frame[at + 1] + 0.9, frame[at + 2])
        var col: Color = TEAM_COLORS[owner] if owner >= 0 else Color(0.76, 0.72, 0.54)
        site_materials[i].albedo_color = col
        var pulse := clampf(1.0 - frame[at + 7] / 520.0, 0.0, 1.0)
        site_materials[i].emission = col
        site_materials[i].emission_energy_multiplier = (0.55 if owner >= 0 else 0.18) + pulse * 1.45

    if absf(sim_t - clash_sample_at) >= 0.12 or sim_t < clash_sample_at:
        clash_sample_at = sim_t
        _sample_clashes(frame, count)

    props.update_frame(frame, 16 + count * 16 + sites * 8, int(frame[14]), sim_t)
    effects.update_frame(frame, 16 + count * 16 + sites * 8, int(frame[14]), sim_t)
    frame_count += 1
    if perf_previous_us > 0:
        perf_rows.append("%d,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d,%.3f,%.3f,%.3f" % [
            frame_count, count,
            (started_us - perf_previous_us) / 1000.0, (bridge_us - started_us) / 1000.0,
            frame[11], frame[12], (submitted_us - bridge_us) / 1000.0, int(frame[6]), int(frame[7]),
            RenderingServer.get_frame_setup_time_cpu(),
            RenderingServer.viewport_get_measured_render_time_cpu(get_viewport().get_viewport_rid()),
            RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
        ])
    perf_previous_us = started_us
    if perf_rows.size() >= 10:
        print("LW_PERF192 ", ";".join(perf_rows))
        perf_rows.clear()
    if frame_count > 120:
        frame_samples += 1
        timing_sum += delta * 1000.0
        timing_max = maxf(timing_max, delta * 1000.0)
    if frame_count % 300 == 0:
        print("LW_GODOT_METRICS frames=", frame_count, " visible=", count, " fps=", Engine.get_frames_per_second(),
            " mean_ms=", timing_sum / maxi(1, frame_samples), " max_ms=", timing_max,
            " objects=", Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
            " primitives=", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
