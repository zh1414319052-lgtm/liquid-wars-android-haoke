"""Generate original procedural 3D visual assets for Liquid Wars OS (Godot 4.7.2).
Produces:
  1. app/godot/assets/visual3d/island_env.png (1024x640 RGBA):
     R = seaward coast distance (0 at shoreline -> 1 deep ocean, 260 cells)
     G = landward coast distance (0 at shoreline -> 1 inland meadow, 120 cells)
     B = baked subtle relief AO & ridge shading (0.5 flat, <0.5 crevice/foot, >0.5 ridge)
     A = bridge shadow & river-mouth blend mask
  2. app/godot/assets/visual3d/vfx_atlas.png (512x512 RGBA, 4x4 procedural VFX tiles)
License: GPL-3.0-or-later (original project-generated assets).
"""
from pathlib import Path
import struct
import math
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app/src/main/assets/garden3d"
OUT = ROOT / "app/godot/assets/visual3d"
OUT.mkdir(parents=True, exist_ok=True)


def smoothstep(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / max(1e-6, b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def build_island_env() -> None:
    raw = (ASSETS / "height.bin").read_bytes()
    magic, w, h = struct.unpack("<4sII", raw[:12])
    assert magic == b"LWH1" and w == 3264 and h == 2048, f"Unexpected height.bin header {magic} {w}x{h}"
    elev = np.frombuffer(raw[12:], dtype=np.float32).reshape(h, w)

    # Check alignment with grove198/terrain-zones.png (row 0 = world y=0, matching Godot UV.y = -z / 2048).
    zones = np.asarray(Image.open(ROOT / "app/godot/assets/grove198/terrain-zones.png"))
    # Downsample to 1024x640 (exact aspect 3264/2048 = 1.59375 -> 1020x640; use 1024x640 with exact coordinate mapping).
    tw, th = 1024, 640
    ys = np.clip((np.arange(th) + 0.5) * h / th, 0, h - 1).astype(np.int32)
    xs = np.clip((np.arange(tw) + 0.5) * w / tw, 0, w - 1).astype(np.int32)
    e = elev[np.ix_(ys, xs)]

    # Sea is -100.0; river is ~ -10.5 .. -1.0; land is >= -1.0 (mostly 4.0 .. 67.0).
    is_sea = e < -50.0
    is_river = (e >= -50.0) & (e < -1.0)
    is_land = ~is_sea

    # Verify river channel alignment against terrain-zones.png blue channel
    zy = np.clip((np.arange(th) + 0.5) * zones.shape[0] / th, 0, zones.shape[0] - 1).astype(np.int32)
    zx = np.clip((np.arange(tw) + 0.5) * zones.shape[1] / tw, 0, zones.shape[1] - 1).astype(np.int32)
    z_blue = zones[np.ix_(zy, zx, [2])][..., 0].astype(np.float32) / 255.0
    z_red = zones[np.ix_(zy, zx, [0])][..., 0].astype(np.float32) / 255.0
    overlap_direct = float((is_river & (z_blue > 0.3)).sum())
    overlap_flip = float((is_river[::-1] & (z_blue > 0.3)).sum())
    print(f"River alignment check: direct={overlap_direct:.0f}, flipped={overlap_flip:.0f}")
    if overlap_flip > overlap_direct * 1.5:
        e = e[::-1].copy()
        is_sea = e < -50.0
        is_river = (e >= -50.0) & (e < -1.0)
        is_land = ~is_sea
        print("Flipped height.bin vertically to match terrain-zones.png UV orientation")

    # Also include offshore sea rocks/islets from meshes.bin so surf foam wraps every islet naturally.
    mesh_path = ASSETS / "live/meshes.bin"
    if mesh_path.is_file():
        mesh = mesh_path.read_bytes()
        chunks = struct.unpack_from("<I", mesh, 4)[0]
        off = 8
        islet_mask = np.zeros((th, tw), dtype=bool)
        for _ in range(chunks):
            cnt, kind = struct.unpack_from("<II", mesh, off)
            off += 32
            data = np.frombuffer(mesh, np.float32, count=cnt * 11, offset=off).reshape(cnt, 11)
            off += cnt * 44
            if kind != 2:
                # Vertices above water level (z > -2.6 in native Z-up meshes.bin) belong to exposed islands/rocks
                above = data[data[:, 2] > -2.6]
                if len(above) > 0:
                    ix = np.clip((above[:, 0] * tw / w).astype(np.int32), 0, tw - 1)
                    iy = np.clip((above[:, 1] * th / h).astype(np.int32), 0, th - 1)
                    islet_mask[iy, ix] = True
        if overlap_flip > overlap_direct * 1.5:
            islet_mask = islet_mask[::-1]
        # Dilate vertex hits slightly so solid islet footprints are closed cleanly
        islet_solid = distance_transform_edt(~islet_mask, sampling=(h / float(th), w / float(tw))) < 7.5
        is_sea = is_sea & (~islet_solid)
        is_land = ~is_sea

    scale_x = w / float(tw)  # ~3.1875 world units per pixel
    scale_y = h / float(th)  # 3.2 world units per pixel

    # R: seaward distance from coast (0 on land/shore -> 1 at 260 world units out at sea)
    sea_dist_world = distance_transform_edt(is_sea, sampling=(scale_y, scale_x))
    r_chan = np.clip(sea_dist_world / 260.0, 0.0, 1.0)
    r_chan = gaussian_filter(r_chan, sigma=0.75)

    # G: landward distance from open sea (0 on sea/shore -> 1 at 115 world units inland)
    land_dist_world = distance_transform_edt(~is_sea, sampling=(scale_y, scale_x))
    g_chan = np.clip(land_dist_world / 115.0, 0.0, 1.0)
    g_chan = gaussian_filter(g_chan, sigma=0.8)

    # B: baked subtle terrain AO & ridge shading from land elevation (0.5 = neutral)
    land_e = np.where(is_land & ~is_river, e, 4.2)
    blur_near = gaussian_filter(land_e, sigma=3.5)
    blur_wide = gaussian_filter(land_e, sigma=14.0)
    # Local concavity/convexity + cliff foot darkening
    diff_near = np.clip((land_e - blur_near) / 8.0, -1.0, 1.0)
    diff_wide = np.clip((land_e - blur_wide) / 14.0, -1.0, 1.0)
    gy, gx = np.gradient(blur_near)
    slope = np.hypot(gx, gy) / 3.2
    # High slopes (rock faces) cast gentle base shadows; ridges lift slightly
    ao = 0.52 + diff_near * 0.16 + diff_wide * 0.12 - np.clip(slope * 0.18, 0.0, 0.22)
    # Slightly darken right next to solid rocks/trees using terrain-zones green channel
    z_green = zones[np.ix_(zy, zx, [1])][..., 0].astype(np.float32) / 255.0
    ao -= z_green * 0.10
    b_chan = np.clip(gaussian_filter(ao, sigma=0.9), 0.0, 1.0)

    # Save as opaque RGB (avoids Godot alpha-border bleeding into R/G/B data channels).
    rgb = np.stack([r_chan, g_chan, b_chan], axis=-1)
    img = Image.fromarray(np.uint8(np.clip(rgb * 255.0 + 0.5, 0, 255)), mode="RGB")
    out_path = OUT / "island_env.png"
    img.save(out_path, optimize=True)
    print(f"Saved {out_path} ({out_path.stat().st_size} bytes, RGB)")


def build_vfx_atlas() -> None:
    tile = 128
    grid = 4
    size = tile * grid
    atlas = np.zeros((size, size, 4), dtype=np.float32)

    def put(idx: int, rgb: np.ndarray, alpha: np.ndarray) -> None:
        gx, gy = idx % grid, idx // grid
        y0, x0 = gy * tile, gx * tile
        # 4px transparent margin prevents mip bleed across tiles
        yy, xx = np.mgrid[0:tile, 0:tile].astype(np.float32)
        margin = np.minimum(np.minimum(xx, tile - 1 - xx), np.minimum(yy, tile - 1 - yy))
        guard = smoothstep(1.5, 5.5, margin)
        atlas[y0:y0 + tile, x0:x0 + tile, :3] = np.clip(rgb, 0.0, 1.0)
        atlas[y0:y0 + tile, x0:x0 + tile, 3] = np.clip(alpha * guard, 0.0, 1.0)

    yy, xx = np.mgrid[0:tile, 0:tile].astype(np.float32)
    u = (xx + 0.5) / tile * 2.0 - 1.0
    v = (yy + 0.5) / tile * 2.0 - 1.0
    r = np.hypot(u, v)
    ang = np.arctan2(v, u)
    white = np.ones((tile, tile, 3), dtype=np.float32)

    # Tile 0: Soft radial core glow (bright hot core + smooth falloff)
    core0 = np.exp(-r * r * 6.5) * 0.75 + np.exp(-r * r * 2.4) * 0.35
    alpha0 = np.clip(core0 * (1.0 - smoothstep(0.72, 0.96, r)), 0.0, 1.0)
    put(0, white, alpha0)

    # Tile 1: Crisp shockwave ring (sharp outer edge, soft inner trail)
    ring_outer = 1.0 - smoothstep(0.84, 0.94, r)
    ring_inner = smoothstep(0.56, 0.85, r)
    ring_peak = np.exp(-((r - 0.84) / 0.055) ** 2)
    alpha1 = np.clip(ring_outer * (ring_inner * 0.65 + ring_peak * 0.85), 0.0, 1.0)
    put(1, white, alpha1)

    # Tile 2: Hexagonal crystalline ice snowflake (6-fold symmetric crystal + facets)
    sec = ((ang + math.pi) % (math.pi / 3.0)) - math.pi / 6.0
    px = r * np.cos(sec)
    py = np.abs(r * np.sin(sec))
    main_arm = (1.0 - smoothstep(0.035, 0.085, py)) * (1.0 - smoothstep(0.75, 0.92, px)) * smoothstep(0.0, 0.05, px)
    # Two V-barbs along each arm
    barb1 = (1.0 - smoothstep(0.025, 0.070, np.abs(py - np.maximum(0.0, px - 0.34) * 0.85))) * (1.0 - smoothstep(0.32, 0.68, r)) * smoothstep(0.34, 0.38, px)
    barb2 = (1.0 - smoothstep(0.020, 0.060, np.abs(py - np.maximum(0.0, px - 0.56) * 0.85))) * (1.0 - smoothstep(0.54, 0.84, r)) * smoothstep(0.56, 0.60, px)
    hex_core = 1.0 - smoothstep(0.18, 0.28, r * np.cos(sec) / math.cos(math.pi / 6.0))
    alpha2 = np.clip(np.maximum.reduce([main_arm, barb1 * 0.9, barb2 * 0.85, hex_core * 0.85]), 0.0, 1.0)
    put(2, white, alpha2)

    # Tile 3: Crisp 4-point star spark with hot center
    star_h = np.exp(-np.abs(v) * 14.0) * (1.0 - smoothstep(0.0, 0.92, np.abs(u)))
    star_v = np.exp(-np.abs(u) * 14.0) * (1.0 - smoothstep(0.0, 0.92, np.abs(v)))
    diag1 = np.exp(-np.abs(u - v) * 16.0) * (1.0 - smoothstep(0.0, 0.55, r)) * 0.55
    diag2 = np.exp(-np.abs(u + v) * 16.0) * (1.0 - smoothstep(0.0, 0.55, r)) * 0.55
    center3 = np.exp(-r * r * 14.0)
    alpha3 = np.clip(np.maximum.reduce([star_h, star_v, diag1, diag2, center3]), 0.0, 1.0)
    put(3, white, alpha3)

    # Tile 4: Comet streak / luminous energy ribbon (head at +u, tapered tail to -u)
    head_u = smoothstep(-0.92, 0.72, u) * (1.0 - smoothstep(0.72, 0.94, u))
    width_v = 0.08 + 0.26 * smoothstep(-0.92, 0.68, u)
    ribbon = np.exp(-((v / np.maximum(0.03, width_v)) ** 2) * 2.8)
    head_ball = np.exp(-((u - 0.64) ** 2 * 18.0 + v * v * 18.0))
    alpha4 = np.clip(head_u * ribbon * 0.95 + head_ball * 0.75, 0.0, 1.0)
    put(4, white, alpha4)

    # Tile 5: Tactical outpost segmented rune ring (outer thin ring + 12 subtle ticks + inner soft ring)
    outer_r = np.exp(-((r - 0.86) / 0.035) ** 2)
    inner_r = np.exp(-((r - 0.73) / 0.025) ** 2) * 0.55
    ticks = (0.5 + 0.5 * np.cos(ang * 12.0))
    tick_ring = np.exp(-((r - 0.80) / 0.065) ** 2) * smoothstep(0.68, 0.90, ticks) * 0.75
    gap_mask = smoothstep(-0.1, 0.25, np.cos(ang * 4.0) + 0.55)
    alpha5 = np.clip((outer_r * gap_mask + inner_r + tick_ring) * (1.0 - smoothstep(0.91, 0.96, r)), 0.0, 1.0)
    put(5, white, alpha5)

    # Tile 6: Swirling vortex accretion arc (for black hole disk & teleport vortex)
    spiral = np.sin(ang * 3.0 - r * 10.5) * 0.5 + 0.5
    spiral2 = np.sin(ang * 5.0 - r * 14.0 + 1.2) * 0.5 + 0.5
    band = smoothstep(0.24, 0.42, r) * (1.0 - smoothstep(0.68, 0.95, r))
    core_ring = np.exp(-((r - 0.34) / 0.06) ** 2) * 0.95
    alpha6 = np.clip(band * (0.28 + 0.72 * (spiral * 0.65 + spiral2 * 0.35)) + core_ring, 0.0, 1.0)
    put(6, white, alpha6)

    # Tile 7: Soft concentric fluid ripple (for production pulse & ambient motes)
    rip1 = np.exp(-((r - 0.82) / 0.07) ** 2) * 0.85
    rip2 = np.exp(-((r - 0.55) / 0.06) ** 2) * 0.45
    alpha7 = np.clip((rip1 + rip2) * (1.0 - smoothstep(0.88, 0.96, r)), 0.0, 1.0)
    put(7, white, alpha7)

    # Tile 8: Ground frost fracture decal (jagged radial ice veins)
    vein_ang = ((ang + math.pi) % (math.pi / 4.0)) - math.pi / 8.0
    wobble = 0.045 * np.sin(r * 19.0) + 0.025 * np.cos(r * 31.0)
    vein = (1.0 - smoothstep(0.015, 0.055, np.abs(r * np.sin(vein_ang) - wobble))) * smoothstep(0.12, 0.25, r) * (1.0 - smoothstep(0.68, 0.92, r))
    frost_halo = (1.0 - smoothstep(0.30, 0.90, r)) * 0.22
    alpha8 = np.clip(vein * 0.92 + frost_halo, 0.0, 1.0)
    put(8, white, alpha8)

    # Tile 9: Hexagonal shield ring (for invincibility / cleanse immunity)
    hex_r = r * np.cos(((ang + math.pi) % (math.pi / 3.0)) - math.pi / 6.0) / math.cos(math.pi / 6.0)
    hex_edge = np.exp(-((hex_r - 0.82) / 0.045) ** 2)
    hex_fill = (1.0 - smoothstep(0.76, 0.86, hex_r)) * 0.16
    alpha9 = np.clip((hex_edge * 0.95 + hex_fill) * (1.0 - smoothstep(0.88, 0.95, hex_r)), 0.0, 1.0)
    put(9, white, alpha9)

    # Tile 10: Clean rounded pill bar (for HP bars & capture progress segments)
    capsule_d = np.hypot(np.maximum(0.0, np.abs(u) - 0.68), v * 2.2)
    alpha10 = 1.0 - smoothstep(0.22, 0.34, capsule_d)
    put(10, white, alpha10)

    # Tile 11: Sharp luminous crystal diamond shard (for shatter/bursts)
    diamond = np.abs(u) * 1.15 + np.abs(v) * 2.35
    alpha11 = (1.0 - smoothstep(0.62, 0.90, diamond)) * (0.65 + 0.35 * (1.0 - smoothstep(0.0, 0.45, diamond)))
    put(11, white, alpha11)

    # Tile 12: Dark event horizon core with glowing rim (for 3D black hole singularity)
    rim = np.exp(-((r - 0.56) / 0.075) ** 2) * 1.0
    void_mask = 1.0 - smoothstep(0.50, 0.58, r)
    outer_glow = np.exp(-((r - 0.62) / 0.16) ** 2) * 0.45 * smoothstep(0.48, 0.60, r)
    # Dark center encoded via RGB=0 inside void_mask, bright white rim outside
    rgb12 = np.ones((tile, tile, 3), dtype=np.float32) * (1.0 - void_mask * 0.96)[..., None]
    alpha12 = np.clip(np.maximum.reduce([void_mask * 0.96, rim, outer_glow]), 0.0, 1.0)
    put(12, rgb12, alpha12)

    # Tile 13: Soft crescent arc segment (for smooth circular capture progress arcs)
    arc_band = np.exp(-((r - 0.82) / 0.065) ** 2)
    arc_ang = (1.0 - smoothstep(0.28, 0.42, np.abs(ang)))
    alpha13 = np.clip(arc_band * arc_ang, 0.0, 1.0)
    put(13, white, alpha13)

    # Tile 14: Subtle ground shadow / contact glow disc
    alpha14 = np.clip((1.0 - smoothstep(0.15, 0.92, r)) ** 1.6, 0.0, 1.0)
    put(14, white, alpha14)

    # Tile 15: Soft radial burst petal (for item pickup / conquest celebration)
    petals = 0.55 + 0.45 * np.cos(ang * 8.0)
    alpha15 = np.clip((1.0 - smoothstep(0.10, 0.92, r)) * petals * smoothstep(0.0, 0.25, r), 0.0, 1.0)
    put(15, white, alpha15)

    img = Image.fromarray(np.uint8(np.clip(atlas * 255.0 + 0.5, 0, 255)), mode="RGBA")
    out_path = OUT / "vfx_atlas.png"
    img.save(out_path, optimize=True)
    print(f"Saved {out_path} ({out_path.stat().st_size} bytes)")


def build_meadow_normal() -> None:
    """Generate a compact 256x256 seamless tangent-space meadow normal map (~40KB vs 10.5MB source)."""
    n = 256
    rng = np.random.default_rng(20261127)
    # Periodic multi-octave smooth noise via FFT band-limiting for guaranteed seamless tiling.
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    freq = np.hypot(fx, fy)
    spec = (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n)))
    band = np.exp(-((freq - 0.055) / 0.045) ** 2) * 1.0 + np.exp(-((freq - 0.16) / 0.08) ** 2) * 0.45
    band[0, 0] = 0.0
    h = np.fft.ifft2(spec * band).real
    h = (h - h.mean()) / (h.std() + 1e-6)
    # Periodic central-difference slopes -> tangent-space normal (OpenGL +Y up)
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.55
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.55
    nx = -dx
    ny = -dy
    nz = np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([(nx * inv * 0.5 + 0.5), (ny * inv * 0.5 + 0.5), (nz * inv * 0.5 + 0.5)], axis=-1)
    img = Image.fromarray(np.uint8(np.clip(rgb * 255.0 + 0.5, 0, 255)), mode="RGB")
    out_path = OUT / "meadow_normal.png"
    img.save(out_path, optimize=True)
    print(f"Saved {out_path} ({out_path.stat().st_size} bytes, RGB)")


if __name__ == "__main__":
    build_island_env()
    build_vfx_atlas()
    build_meadow_normal()
