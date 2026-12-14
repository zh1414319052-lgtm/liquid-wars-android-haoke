# SPDX-License-Identifier: GPL-3.0-or-later
# PC 16:9 2K/4K AI-Painted Battlemap Finalizer & 1:1 Precision Collision Extractor
# for Liquid Wars OS 2.15 Windows Edition.

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from scipy import ndimage as ndi

OUT_DIR = Path("D:/浩科软件优化/液态战争重制版_Liquid Wars OS/源码/windows/pc_maps")
DEFAULT_STATE = Path("C:/Users/Administrator/.gemini/antigravity/brain/0b6817ba-ef3a-44a3-b65d-f6bba813281b/scratch/pc_ai_raw_map_paths.json")
PROMPTS_PATH = Path("C:/Users/Administrator/.gemini/antigravity/brain/0b6817ba-ef3a-44a3-b65d-f6bba813281b/scratch/pc_maps_prompts_59.json")
OVERLAY_DIR = Path("C:/Users/Administrator/.gemini/antigravity/brain/0b6817ba-ef3a-44a3-b65d-f6bba813281b/scratch/ai_overlays")


def _disk(r: int) -> np.ndarray:
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    return (xx * xx + yy * yy) <= (r * r)


def _crop_exact_16_9(img: Image.Image, shift_frac: float = 0.5) -> Image.Image:
    w, h = img.size
    target = 16.0 / 9.0
    cur = w / float(h)
    if abs(cur - target) < 0.004:
        return img
    if cur > target:
        nw = int(round(h * target))
        max_x0 = max(0, w - nw)
        x0 = int(round(max_x0 * max(0.0, min(1.0, shift_frac))))
        return img.crop((x0, 0, x0 + nw, h))
    else:
        nh = int(round(w / target))
        max_y0 = max(0, h - nh)
        y0 = int(round(max_y0 * max(0.0, min(1.0, shift_frac))))
        return img.crop((0, y0, w, y0 + nh))


def _shift_salt_palette(img: Image.Image) -> Image.Image:
    """Shift rose-violet salt flat source to authentic deep muted teal-slate brine + crisp warm ivory salt crust."""
    arr = np.asarray(img, dtype=np.float32) / 255.0
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    # Bright salt crystal caps -> crisp warm ivory/cream mineral white; dark brine floor -> deep muted olive-teal
    cap_w = np.clip((lum - 0.42) / 0.24, 0.0, 1.0)
    # Neutralize purple/pink tint on salt caps -> warm ivory
    cap_r = lum * 1.03 + 0.015
    cap_g = lum * 1.01 + 0.010
    cap_b = lum * 0.94
    # Shift dark slate-plum brine floor -> unique deep muted mineral olive-teal (distinct from navy ice & blue coral)
    flr_r = lum * 0.62
    flr_g = lum * 0.92 + 0.025
    flr_b = lum * 0.86 + 0.020
    out = np.empty_like(arr)
    out[:, :, 0] = flr_r * (1.0 - cap_w) + cap_r * cap_w
    out[:, :, 1] = flr_g * (1.0 - cap_w) + cap_g * cap_w
    out[:, :, 2] = flr_b * (1.0 - cap_w) + cap_b * cap_w
    return Image.fromarray(np.clip(out * 255.0, 0.0, 255.0).astype(np.uint8), mode="RGB")


def _otsu(gray: np.ndarray) -> float:
    hist, _ = np.histogram(gray.ravel(), bins=256, range=(0, 256))
    p = hist.astype(np.float64) / max(1.0, float(hist.sum()))
    omega = np.cumsum(p)
    mu = np.cumsum(p * np.arange(256, dtype=np.float64))
    mu_t = mu[-1]
    denom = omega * (1.0 - omega)
    sb2 = np.where(denom > 1e-12, ((mu_t * omega - mu) ** 2) / np.maximum(denom, 1e-12), 0.0)
    return float(np.argmax(sb2))


def _eval_mask_at_threshold(smooth: np.ndarray, grad: np.ndarray, thr: float, is_large: bool) -> dict:
    min_fleck = 240 if is_large else 75
    close_sz = 5 if is_large else 3
    erode_r = 9 if is_large else 6
    grid_h, grid_w = smooth.shape

    wall = smooth > thr
    lab, _ = ndi.label(wall)
    sz = np.bincount(lab.ravel())
    wall &= sz[lab] >= min_fleck
    wall = ndi.binary_closing(wall, structure=np.ones((close_sz, close_sz), dtype=bool))
    # Keep single largest connected walkable network; seal dark decorative hollows inside obstacles
    lab_w, n_w = ndi.label(~wall)
    if n_w == 0:
        return {"ok": False, "floor": 0.0, "wide": 0.0, "min_q": 0, "edge_grad": 0.0, "wall": wall}
    sz_w = np.bincount(lab_w.ravel())
    sz_w[0] = 0
    main_lbl = int(sz_w.argmax())
    walk = lab_w == main_lbl
    wall = ~walk

    floor_ratio = float(walk.mean())
    er = ndi.binary_erosion(walk, structure=_disk(erode_r))
    el, en = ndi.label(er)
    if en > 0:
        es = np.bincount(el.ravel())
        es[0] = 0
        emain = el == int(es.argmax())
        wide = float(emain.sum()) / max(1.0, float(walk.sum()))
        qh, qw = grid_h // 2, grid_w // 2
        min_q = min(
            int(emain[:qh, :qw].sum()),
            int(emain[:qh, qw:].sum()),
            int(emain[qh:, :qw].sum()),
            int(emain[qh:, qw:].sum()),
        )
    else:
        wide = 0.0
        min_q = 0

    boundary = wall ^ ndi.binary_erosion(wall, structure=np.ones((3, 3), dtype=bool))
    edge_grad = float(grad[boundary].mean()) if boundary.any() else 0.0
    min_q_req = 5000 if is_large else 1500
    ok = (0.42 <= floor_ratio <= 0.92) and (wide >= 0.62) and (min_q >= min_q_req)
    return {
        "ok": ok,
        "thr": thr,
        "floor": floor_ratio,
        "wide": wide,
        "min_q": min_q,
        "edge_grad": edge_grad,
        "wall": wall,
    }


def extract_precision_collision(img: Image.Image, grid_w: int, grid_h: int, is_large: bool) -> dict:
    small = np.asarray(img.resize((grid_w, grid_h), Image.Resampling.LANCZOS), dtype=np.float32)
    gray = 0.299 * small[:, :, 0] + 0.587 * small[:, :, 1] + 0.114 * small[:, :, 2]
    # Compute local texture roughness (separates lush foliage/bamboo tufts from smooth dark-green woodland paths!)
    loc_mean = ndi.uniform_filter(gray, size=9)
    loc_sq = ndi.uniform_filter(gray * gray, size=9)
    loc_std = np.sqrt(np.maximum(0.0, loc_sq - loc_mean * loc_mean))
    # Auto-detect foliage/low-luma-contrast maps where luminance bimodal separation is weak
    base_smooth = ndi.gaussian_filter(gray, sigma=1.6 if is_large else 1.2)
    base_thr_luma = _otsu(base_smooth)
    hi_mean = float(base_smooth[base_smooth > base_thr_luma].mean()) if (base_smooth > base_thr_luma).any() else 128.0
    lo_mean = float(base_smooth[base_smooth <= base_thr_luma].mean()) if (base_smooth <= base_thr_luma).any() else 64.0
    if (hi_mean - lo_mean) < 42.0:
        # Low luminance gap (e.g., lush bamboo/forest canopy vs mossy trail): fuse luminance + texture detail!
        fused = np.clip(0.62 * gray + 2.2 * loc_std, 0.0, 255.0)
        smooth = ndi.gaussian_filter(fused, sigma=1.8 if is_large else 1.4)
    else:
        smooth = base_smooth
    gx = ndi.sobel(smooth, axis=1)
    gy = ndi.sobel(smooth, axis=0)
    grad = np.hypot(gx, gy)

    base_thr = _otsu(smooth)
    best = _eval_mask_at_threshold(smooth, grad, base_thr, is_large)

    candidates = [best]
    for delta in (-14, -10, -6, -3, 3, 6, 10, 14, 18, -18):
        t = float(np.clip(base_thr + delta, 25.0, 230.0))
        candidates.append(_eval_mask_at_threshold(smooth, grad, t, is_large))

    def _score(c: dict) -> float:
        s = 0.0
        if c["ok"]:
            s += 100.0
        s += c["edge_grad"] * 0.45
        s -= abs(c["thr"] - base_thr) * 0.65
        if 0.46 <= c["floor"] <= 0.88:
            s += 25.0 - abs(c["floor"] - 0.62) * 20.0
        else:
            s -= abs(c["floor"] - 0.62) * 120.0
        s += c["wide"] * 35.0
        return s

    best = max(candidates, key=_score)
    best["otsu_thr"] = base_thr
    best["small_rgb"] = small.astype(np.uint8)
    return best


def save_collision_png(wall: np.ndarray, out_path: Path) -> None:
    h, w = wall.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[wall, 0] = 220
    rgba[wall, 1] = 225
    rgba[wall, 2] = 235
    rgba[wall, 3] = 255
    Image.fromarray(rgba, mode="RGBA").save(out_path, optimize=True)


def process_one(map_id: int, raw_path: Path, name_zh: str, out_dir: Path, overlay_dir: Path) -> dict:
    t0 = time.perf_counter()
    is_large = map_id >= 50
    grid_w, grid_h = (1920, 1080) if is_large else (960, 540)
    art_w, art_h = (3840, 2160) if is_large else (2560, 1440)

    src_full = Image.open(raw_path).convert("RGB")
    if map_id == 5 and "05-blind-v1" in str(raw_path):
        src_full = _shift_salt_palette(src_full)

    # For wide panoramic masters (>1.85:1), pick the best-balanced 16:9 crop window (prefer center, shift if needed for full connectivity)
    w0, h0 = src_full.size
    if (w0 / float(h0)) > 1.85:
        best_crop = None
        best_col = None
        best_score = -1e9
        for sh in (0.50, 0.35, 0.65, 0.18, 0.82, 0.0, 1.0):
            cand_img = _crop_exact_16_9(src_full, sh)
            cand_col = extract_precision_collision(cand_img, grid_w, grid_h, is_large)
            sc = (120.0 if cand_col["ok"] else 0.0) + cand_col["wide"] * 50.0 + min(cand_col["min_q"], 40000) / 1000.0 - abs(sh - 0.5) * 8.0
            if sc > best_score:
                best_score = sc
                best_crop = cand_img
                best_col = cand_col
        src = best_crop
        col = best_col
    else:
        src = _crop_exact_16_9(src_full, 0.5)
        col = extract_precision_collision(src, grid_w, grid_h, is_large)

    wall = col["wall"]
    # For Map 03 original (glowing bottom-left lava pool), ensure ONLY the large molten lake (area>=2500px) is impassable wall,
    # keeping delicate decorative floor fissures cleanly walkable!
    if map_id == 3 and "biomes-1.62" in str(raw_path):
        sm = col["small_rgb"].astype(np.float32)
        lava_px = (sm[:, :, 0] > 145.0) & ((sm[:, :, 0] - sm[:, :, 2]) > 75.0)
        lava_closed = ndi.binary_closing(lava_px, structure=np.ones((9, 9), dtype=bool))
        ll, ln = ndi.label(lava_closed)
        if ln > 0:
            lsz = np.bincount(ll.ravel())
            lsz[0] = 0
            big_lava = (lsz[ll] >= 2500)
            if big_lava.any():
                wall = wall | ndi.binary_dilation(big_lava, structure=np.ones((5, 5), dtype=bool))
                lab_w, _ = ndi.label(~wall)
                sz_w = np.bincount(lab_w.ravel())
                sz_w[0] = 0
                walk = lab_w == int(sz_w.argmax())
                wall = ~walk
                col["floor"] = float(walk.mean())
                col["wall"] = wall

    save_collision_png(wall, out_dir / f"{map_id}-map.png")

    # Gentle RTS visual polish: crisp 2K/4K Lanczos upscale + subtle detail unsharp mask (preserves 100% 24-bit painting!)
    hi = src.resize((art_w, art_h), Image.Resampling.LANCZOS)
    hi = hi.filter(ImageFilter.UnsharpMask(radius=1.15 if is_large else 1.05, percent=42, threshold=2))
    hi = ImageEnhance.Contrast(hi).enhance(1.03)

    # Subtle RTS readability protection strictly on walkable floor (~wall):
    # gently calm noisy floor grit & shift overly green forest paths (like map 21) slightly toward neutral dark umber-slate
    # so vivid Green/Purple/White/Yellow/Red/Blue armies ALWAYS pop sharply without touching obstacle brushwork!
    wall_hi = np.asarray(
        Image.fromarray((wall.astype(np.uint8) * 255), mode="L").resize((art_w, art_h), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    floor_w = np.clip(1.0 - ndi.gaussian_filter(wall_hi, sigma=2.2), 0.0, 1.0)[:, :, None]
    arr = np.asarray(hi, dtype=np.float32)
    # Soften high-frequency floor noise subtly (~18%) while keeping full obstacle sharpness
    blurred_floor = np.asarray(hi.filter(ImageFilter.GaussianBlur(radius=1.35)), dtype=np.float32)
    arr = arr * (1.0 - floor_w * 0.18) + blurred_floor * (floor_w * 0.18)
    # If walkable floor is predominantly green-tinted (e.g. bamboo/jungle paths), gently neutralize green cast for green-army clarity
    f_mask = ~wall
    if f_mask.any():
        sm_f = col["small_rgb"][f_mask].astype(np.float32)
        mr, mg, mb = float(sm_f[:, 0].mean()), float(sm_f[:, 1].mean()), float(sm_f[:, 2].mean())
        if mg > mr + 6.0 and mg > mb + 6.0:
            # Pull green channel slightly toward warm dark slate-umber on floor only
            arr[:, :, 0] = arr[:, :, 0] * (1.0 + floor_w[:, :, 0] * 0.06)
            arr[:, :, 1] = arr[:, :, 1] * (1.0 - floor_w[:, :, 0] * 0.14)
            arr[:, :, 2] = arr[:, :, 2] * (1.0 - floor_w[:, :, 0] * 0.04)
        elif map_id in (48, 58):
            # Desaturate Map 48/58's dark cavern floor toward cool charcoal-slate so vivid purple liquid armies pop clearly!
            flum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
            desat = floor_w[:, :, 0] * 0.45
            arr[:, :, 0] = arr[:, :, 0] * (1.0 - desat) + (flum * 0.92) * desat
            arr[:, :, 1] = arr[:, :, 1] * (1.0 - desat) + (flum * 0.96) * desat
            arr[:, :, 2] = arr[:, :, 2] * (1.0 - desat) + (flum * 1.04) * desat
    hi = Image.fromarray(np.clip(arr, 0.0, 255.0).astype(np.uint8), mode="RGB")

    if is_large:
        hi.resize((2560, 1440), Image.Resampling.LANCZOS).save(out_dir / f"{map_id}-image.png", compress_level=6)
        full_arr = np.asarray(hi)
        gutter = 8
        padded = np.pad(full_arr, ((gutter, gutter), (gutter, gutter), (0, 0)), mode="edge")
        tw, th = art_w // 2, art_h // 2
        for k in range(4):
            col_i, row_i = k % 2, k // 2
            x0, y0 = col_i * tw, row_i * th
            tile_arr = padded[y0:y0 + th + gutter * 2, x0:x0 + tw + gutter * 2]
            Image.fromarray(tile_arr, mode="RGB").save(out_dir / f"{map_id}-tile{k}.png", compress_level=6)
    else:
        hi.save(out_dir / f"{map_id}-image.png", compress_level=6)

    # Save collision alignment overlay preview
    overlay_dir.mkdir(parents=True, exist_ok=True)
    ov = col["small_rgb"].copy()
    edges = wall ^ ndi.binary_erosion(wall, structure=np.ones((3, 3), dtype=bool))
    ov[edges] = [255, 42, 72]
    Image.fromarray(ov).resize((960, 540), Image.Resampling.LANCZOS).save(overlay_dir / f"{map_id:02d}_overlay.jpg", quality=86)

    return {
        "id": map_id,
        "name": name_zh,
        "raw_src": str(raw_path),
        "raw_size": f"{src.size[0]}x{src.size[1]}",
        "grid": f"{grid_w}x{grid_h}",
        "art": f"{art_w}x{art_h}" + (" (4x 1936x1096 tiles + 2560x1440 preview)" if is_large else ""),
        "floor_ratio": round(col["floor"], 4),
        "wide_corridor_ratio": round(col["wide"], 4),
        "min_quadrant_px": int(col["min_q"]),
        "threshold": round(col["thr"], 1),
        "otsu_thr": round(col["otsu_thr"], 1),
        "single_connected": True,
        "ok": bool(col["ok"]),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Finalize AI-painted 16:9 2K/4K PC Maps + 1:1 Precision Collision")
    parser.add_argument("--ids", type=str, default="1-59")
    parser.add_argument("--state", type=str, default=str(DEFAULT_STATE))
    parser.add_argument("--out", type=str, default=str(OUT_DIR))
    args = parser.parse_args()

    state = json.loads(Path(args.state).read_text(encoding="utf-8"))
    prompts = json.loads(PROMPTS_PATH.read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    ids = []
    for part in args.ids.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            ids.extend(range(int(a), int(b) + 1))
        elif part:
            ids.append(int(part))

    results = []
    needs_regen = []
    for idx, mid in enumerate(ids, 1):
        sid = str(mid)
        if sid not in state or not Path(state[sid]).exists():
            print(f"[{idx:02d}/{len(ids):02d}] Map {mid:02d} MISSING raw AI image!")
            needs_regen.append(mid)
            continue
        name_zh = prompts.get(sid, {}).get("name", f"Map{mid}")
        res = process_one(mid, Path(state[sid]), name_zh, out_dir, OVERLAY_DIR)
        results.append(res)
        tag = "OK" if res["ok"] else "WARN_REGEN"
        if not res["ok"]:
            needs_regen.append(mid)
        print(
            f"[{idx:02d}/{len(ids):02d}] Map {mid:02d} {name_zh} | {tag} | floor={res['floor_ratio']*100:.1f}% "
            f"wide={res['wide_corridor_ratio']*100:.1f}% minQ={res['min_quadrant_px']} "
            f"thr={res['threshold']}/{res['otsu_thr']} ({res['elapsed_s']:.2f}s)",
            flush=True,
        )

    if len(ids) == 59 and len(results) == 59:
        (out_dir / "pc_maps_manifest.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"FINALIZE DONE: processed={len(results)}/{len(ids)} needs_regen={needs_regen}")
    return 0 if not needs_regen else 2


if __name__ == "__main__":
    sys.exit(main())
