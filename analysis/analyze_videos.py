import json
import math
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WORK_DIR = Path(r"e:\teste 2 d\analysis")
VIDEO_DIR = WORK_DIR / "videos"
FRAMES_DIR = WORK_DIR / "frames"
OUT_JSON = WORK_DIR / "metrics_all.json"

SAMPLE_FPS = 4.0  # 4 fps => 0.25s resolution across entire 40-55 min documentaries
FLOW_W, FLOW_H = 192, 108  # Fast, clean resolution for dense optical flow + color/light stats


def probe_video(video_path: Path) -> dict:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size,bit_rate",
        "-show_entries", "stream=width,height,r_frame_rate,nb_frames,codec_name",
        "-of", "json",
        str(video_path),
    ]
    out = subprocess.check_output(cmd, text=True)
    data = json.loads(out)
    vstream = next((s for s in data.get("streams", []) if s.get("width")), {})
    fmt = data.get("format", {})
    fps_str = vstream.get("r_frame_rate", "30/1")
    num, den = fps_str.split("/") if "/" in fps_str else (fps_str, "1")
    fps = float(num) / max(float(den), 1.0)
    return {
        "duration_s": float(fmt.get("duration", 0)),
        "size_mb": round(float(fmt.get("size", 0)) / (1024 * 1024), 2),
        "width": int(vstream.get("width", 0)),
        "height": int(vstream.get("height", 0)),
        "fps": round(fps, 3),
        "codec": vstream.get("codec_name", ""),
    }


def extract_contact_sheet_and_keyframes(video_path: Path, vid_id: str, duration_s: float):
    out_dir = FRAMES_DIR / vid_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # 25 frames distributed evenly from 2% to 96% of video -> 5x5 contact sheet (1920x1080 sheet)
    n_grid = 25
    times = [duration_s * (0.02 + 0.94 * i / (n_grid - 1)) for i in range(n_grid)]
    tiles = []
    tw, th = 384, 216

    for idx, t in enumerate(times):
        out_jpg = out_dir / f"sample_{idx:02d}_{int(t)}s.jpg"
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-ss", f"{t:.2f}",
                "-i", str(video_path),
                "-frames:v", "1",
                "-q:v", "3",
                str(out_jpg),
            ],
            check=True,
        )
        img = Image.open(out_jpg).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(img)
        mins = int(t // 60)
        secs = int(t % 60)
        label = f"#{idx+1:02d} {mins:02d}:{secs:02d}"
        draw.rectangle([4, 4, 118, 26], fill=(0, 0, 0))
        draw.text((10, 8), label, fill=(255, 240, 180))
        tiles.append(img)

    sheet = Image.new("RGB", (tw * 5, th * 5), (10, 10, 10))
    for idx, tile in enumerate(tiles):
        r, c = divmod(idx, 5)
        sheet.paste(tile, (c * tw, r * th))
    sheet_path = out_dir / f"{vid_id}_sheet_5x5.jpg"
    sheet.save(sheet_path, quality=90)
    return str(sheet_path)


def fit_camera_motion(flow: np.ndarray):
    """
    Fits a 4-DOF similarity motion model to dense optical flow (dx, dy):
      dx = tx + s * xn - r * yn
      dy = ty + s * yn + r * xn
    where xn = (x - cx) / (W/2), yn = (y - cy) / (H/2), using IRLS / trimmed LS
    so foreground moving objects don't corrupt camera motion estimation.
    Returns (tx_pct_per_frame, ty_pct_per_frame, zoom_pct_per_frame, rot_deg_per_frame, residual, mean_mag).
    """
    h, w = flow.shape[:2]
    # Subsample grid 4x4 for speed
    step = 4
    ys, xs = np.mgrid[step // 2:h:step, step // 2:w:step]
    fx = flow[ys, xs, 0].ravel()
    fy = flow[ys, xs, 1].ravel()

    cx, cy = w * 0.5, h * 0.5
    xn = (xs.ravel() - cx) / (w * 0.5)
    yn = (ys.ravel() - cy) / (h * 0.5)
    # Normalize flow to frame-fraction units
    fx_n = fx / w
    fy_n = fy / h

    n = xn.size
    # Design matrix [tx, ty, s, r] for stacked [fx_n; fy_n]
    # dx/W = tx + s*(x-cx)/W - r*(y-cy)/W = tx + 0.5*s*xn - 0.5*r*yn*(H/W)
    aspect = h / w
    A = np.zeros((2 * n, 4), dtype=np.float32)
    A[:n, 0] = 1.0
    A[:n, 2] = 0.5 * xn
    A[:n, 3] = -0.5 * yn * aspect
    A[n:, 1] = 1.0
    A[n:, 2] = 0.5 * yn
    A[n:, 3] = 0.5 * xn / aspect
    b = np.concatenate([fx_n, fy_n]).astype(np.float32)

    # 2-pass Huber-like trimmed least squares
    params, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
    res = np.abs(A @ params - b)
    med = np.median(res) + 1e-6
    mask = res < max(2.5 * med, 0.004)
    if mask.sum() >= 40:
        params, _, _, _ = np.linalg.lstsq(A[mask], b[mask], rcond=None)

    pred = A @ params
    residual = float(np.median(np.abs(pred - b)))
    mean_mag = float(np.mean(np.hypot(fx_n, fy_n)))

    tx, ty, s, r = [float(v) for v in params]
    rot_deg = math.degrees(r)
    return tx, ty, s, rot_deg, residual, mean_mag


def rgb_to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def estimate_cct_kelvin(r: float, g: float, b: float) -> float:
    # McCamy's approximation from linear sRGB -> CIE XYZ -> xy
    def srgb_to_lin(c):
        c = max(0.0, min(1.0, c / 255.0))
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    rl, gl, bl = srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b)
    X = 0.4124564 * rl + 0.3575761 * gl + 0.1804375 * bl
    Y = 0.2126729 * rl + 0.7151522 * gl + 0.0721750 * bl
    Z = 0.0193339 * rl + 0.1191920 * gl + 0.9503041 * bl
    denom = X + Y + Z
    if denom < 1e-6:
        return 6500.0
    x = X / denom
    y = Y / denom
    n = (x - 0.3320) / (0.1858 - y + 1e-6)
    cct = 449.0 * (n ** 3) + 3525.0 * (n ** 2) + 6823.3 * n + 5520.33
    return float(max(1800.0, min(15000.0, cct)))


def analyze_video(video_path: Path, vid_id: str) -> dict:
    meta = probe_video(video_path)
    duration_s = meta["duration_s"]
    print(f"[{vid_id}] Probed: {meta['width']}x{meta['height']} @ {meta['fps']}fps, {duration_s:.1f}s ({meta['size_mb']} MB)", flush=True)

    # Stream resized frames from ffmpeg at SAMPLE_FPS
    cmd = [
        "ffmpeg", "-v", "error",
        "-i", str(video_path),
        "-vf", f"fps={SAMPLE_FPS},scale={FLOW_W}:{FLOW_H}:flags=area",
        "-f", "rawvideo",
        "-pix_fmt", "bgr24",
        "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    frame_bytes = FLOW_W * FLOW_H * 3

    # Precompute center vs border mask for vignetting
    yy, xx = np.mgrid[0:FLOW_H, 0:FLOW_W]
    rn = np.hypot((xx - FLOW_W / 2) / (FLOW_W / 2), (yy - FLOW_H / 2) / (FLOW_H / 2))
    center_mask = rn <= 0.45
    border_mask = rn >= 0.85

    # Accumulators
    hist_diffs = []
    pixel_diffs = []
    frame_luma = []
    frame_black = []

    # Per-pair camera motion (length = n_frames - 1)
    cam_tx = []
    cam_ty = []
    cam_zoom = []
    cam_rot = []
    cam_res = []
    cam_mag = []

    # Color & lighting samples (every 4th sampled frame = 1 frame/sec)
    sample_pixels = []
    shadow_pixels = []
    mid_pixels = []
    high_pixels = []
    luma_means = []
    luma_stds = []
    dyn_ranges = []
    sat_means = []
    sat_p90s = []
    lab_a_means = []
    lab_b_means = []
    cct_vals = []
    vignette_ratios = []
    top_bot_ratios = []
    left_right_diffs = []
    dark_channel_means = []
    zone_counts = np.zeros(5, dtype=np.float64)
    hue_hist = np.zeros(12, dtype=np.float64)
    key_counts = {"low_key": 0, "mid_key": 0, "high_key": 0}
    temp_counts = {"warm": 0, "neutral": 0, "cool": 0}

    prev_gray = None
    prev_hist = None
    frame_idx = 0

    while True:
        raw = proc.stdout.read(frame_bytes)
        if len(raw) < frame_bytes:
            break
        bgr = np.frombuffer(raw, dtype=np.uint8).reshape((FLOW_H, FLOW_W, 3))
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

        # 3D HSV histogram for robust shot boundary detection
        hist = cv2.calcHist([hsv], [0, 1, 2], None, [12, 6, 4], [0, 180, 0, 256, 0, 256])
        cv2.normalize(hist, hist)
        l_mean = float(gray.mean())
        frame_luma.append(l_mean)
        frame_black.append(l_mean < 12.0)

        if prev_gray is not None:
            hdiff = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA))
            pdiff = float(np.mean(np.abs(gray.astype(np.float32) - prev_gray.astype(np.float32))) / 255.0)
            hist_diffs.append(hdiff)
            pixel_diffs.append(pdiff)

            # Optical flow (skip likely cut transitions to save time and keep clean)
            if hdiff < 0.38 and pdiff < 0.22:
                flow = cv2.calcOpticalFlowFarneback(
                    prev_gray, gray, None,
                    pyr_scale=0.5, levels=3, winsize=13,
                    iterations=2, poly_n=5, poly_sigma=1.1, flags=0
                )
                tx, ty, s, rot_deg, res, mag = fit_camera_motion(flow)
                # Convert per-step (1/SAMPLE_FPS s) to per-second units (% per second)
                cam_tx.append(tx * SAMPLE_FPS * 100.0)
                cam_ty.append(ty * SAMPLE_FPS * 100.0)
                cam_zoom.append(s * SAMPLE_FPS * 100.0)
                cam_rot.append(rot_deg * SAMPLE_FPS)
                cam_res.append(res * SAMPLE_FPS * 100.0)
                cam_mag.append(mag * SAMPLE_FPS * 100.0)
            else:
                cam_tx.append(np.nan)
                cam_ty.append(np.nan)
                cam_zoom.append(np.nan)
                cam_rot.append(np.nan)
                cam_res.append(np.nan)
                cam_mag.append(np.nan)

        # Detailed Color & Lighting analysis every 4 frames (= 1 fps)
        if frame_idx % int(SAMPLE_FPS) == 0 and l_mean >= 10.0:
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)

            # Luminance & contrast
            l_std = float(gray.std())
            p05, p95 = np.percentile(gray, [5, 95])
            luma_means.append(l_mean)
            luma_stds.append(l_std)
            dyn_ranges.append(float(p95 - p05))

            if l_mean < 75:
                key_counts["low_key"] += 1
            elif l_mean <= 140:
                key_counts["mid_key"] += 1
            else:
                key_counts["high_key"] += 1

            # 5 tonal zones
            zone_counts[0] += np.mean(gray < 40)
            zone_counts[1] += np.mean((gray >= 40) & (gray < 95))
            zone_counts[2] += np.mean((gray >= 95) & (gray < 165))
            zone_counts[3] += np.mean((gray >= 165) & (gray < 220))
            zone_counts[4] += np.mean(gray >= 220)

            # Vignette & Light directionality
            c_l = float(gray[center_mask].mean())
            b_l = float(gray[border_mask].mean())
            if c_l > 8.0:
                vignette_ratios.append(b_l / c_l)

            top_l = float(gray[:FLOW_H // 2, :].mean())
            bot_l = float(gray[FLOW_H // 2:, :].mean())
            if bot_l > 5.0:
                top_bot_ratios.append(top_l / bot_l)

            left_l = float(gray[:, :FLOW_W // 2].mean())
            right_l = float(gray[:, FLOW_W // 2:].mean())
            left_right_diffs.append(abs(left_l - right_l) / max(l_mean, 1.0))

            # Atmospheric haze proxy: mean of per-pixel min(R,G,B) (dark channel)
            dark_ch = np.min(rgb, axis=2)
            dark_channel_means.append(float(np.percentile(dark_ch, 25)))

            # Saturation & Hue (only pixels with decent saturation & brightness)
            sat = hsv[:, :, 1].astype(np.float32) / 255.0 * 100.0
            sat_means.append(float(sat.mean()))
            sat_p90s.append(float(np.percentile(sat, 90)))

            chromatic = (hsv[:, :, 1] > 35) & (hsv[:, :, 2] > 30)
            if chromatic.any():
                h_vals = hsv[:, :, 0][chromatic]  # 0..179 -> 12 bins of 15
                h_bins, _ = np.histogram(h_vals, bins=12, range=(0, 180))
                hue_hist += h_bins / max(h_bins.sum(), 1)

            # CIE Lab a* (green-magenta) and b* (blue-yellow)
            a_mean = float(lab[:, :, 1].mean() - 128.0)
            b_mean = float(lab[:, :, 2].mean() - 128.0)
            lab_a_means.append(a_mean)
            lab_b_means.append(b_mean)
            if b_mean > 4.0:
                temp_counts["warm"] += 1
            elif b_mean < -4.0:
                temp_counts["cool"] += 1
            else:
                temp_counts["neutral"] += 1

            rgb_mean = rgb.reshape(-1, 3).mean(axis=0)
            cct_vals.append(estimate_cct_kelvin(rgb_mean[0], rgb_mean[1], rgb_mean[2]))

            # Subsample pixels for global K-means palette & split-toning
            flat_rgb = rgb[::6, ::6].reshape(-1, 3)
            flat_g = gray[::6, ::6].ravel()
            sample_pixels.append(flat_rgb)
            sh = flat_rgb[flat_g < 60]
            md = flat_rgb[(flat_g >= 75) & (flat_g <= 165)]
            hi = flat_rgb[flat_g > 180]
            if len(sh) > 0:
                shadow_pixels.append(sh[::max(1, len(sh) // 25)])
            if len(md) > 0:
                mid_pixels.append(md[::max(1, len(md) // 25)])
            if len(hi) > 0:
                high_pixels.append(hi[::max(1, len(hi) // 25)])

        prev_gray = gray
        prev_hist = hist
        frame_idx += 1

    proc.stdout.close()
    proc.wait()

    n_frames = frame_idx
    print(f"[{vid_id}] Decoded {n_frames} frames @ {SAMPLE_FPS}fps", flush=True)

    # --- SHOT BOUNDARY DETECTION ---
    hdiffs = np.array(hist_diffs, dtype=np.float32)
    pdiffs = np.array(pixel_diffs, dtype=np.float32)
    score = 0.65 * hdiffs + 0.35 * np.clip(pdiffs * 3.0, 0, 1)

    # Local adaptive peak detection (window +/- 6 frames = +/- 1.5s)
    cuts = [0]
    cut_types = []
    min_gap = int(round(0.6 * SAMPLE_FPS))  # minimum shot ~0.75s (3 samples)
    for i in range(1, len(score) - 1):
        lo = max(0, i - 6)
        hi = min(len(score), i + 7)
        local_med = float(np.median(score[lo:hi]))
        is_peak = score[i] >= score[i - 1] and score[i] >= score[i + 1]
        is_hard_cut = (hdiffs[i] > 0.36 and (score[i] - local_med) > 0.16) or (hdiffs[i] > 0.48)
        if is_peak and is_hard_cut and (i + 1 - cuts[-1]) >= min_gap:
            cuts.append(i + 1)
            # Check if dip-to-black nearby
            near_black = any(frame_black[max(0, i - 2):min(n_frames, i + 3)])
            cut_types.append("fade_black" if near_black else "hard_cut")
    cuts.append(n_frames)

    # Per-shot statistics + camera motion classification
    cam_tx_a = np.array(cam_tx, dtype=np.float32)
    cam_ty_a = np.array(cam_ty, dtype=np.float32)
    cam_zoom_a = np.array(cam_zoom, dtype=np.float32)
    cam_rot_a = np.array(cam_rot, dtype=np.float32)
    cam_res_a = np.array(cam_res, dtype=np.float32)
    cam_mag_a = np.array(cam_mag, dtype=np.float32)

    shots = []
    motion_counts = {
        "static": 0,
        "push_in": 0,
        "pull_out": 0,
        "pan": 0,
        "tilt": 0,
        "compound_orbit_drone": 0,
    }
    pan_speeds = []
    tilt_speeds = []
    zoom_in_speeds = []
    zoom_out_speeds = []
    rot_speeds = []

    for s_idx in range(len(cuts) - 1):
        f0, f1 = cuts[s_idx], cuts[s_idx + 1]
        dur = (f1 - f0) / SAMPLE_FPS
        if dur < 0.5:
            continue
        t0, t1 = f0 / SAMPLE_FPS, f1 / SAMPLE_FPS

        # Trim 1 step from each boundary to avoid cut contamination
        p0, p1 = min(f0 + 1, len(cam_tx_a)), max(f0 + 1, min(f1 - 1, len(cam_tx_a)))
        if p1 > p0:
            tx_seg = cam_tx_a[p0:p1]
            ty_seg = cam_ty_a[p0:p1]
            zm_seg = cam_zoom_a[p0:p1]
            rt_seg = cam_rot_a[p0:p1]
            valid = ~np.isnan(tx_seg)
        else:
            valid = np.array([], dtype=bool)

        if valid.any():
            m_tx = float(np.median(tx_seg[valid]))
            m_ty = float(np.median(ty_seg[valid]))
            m_zm = float(np.median(zm_seg[valid]))
            m_rt = float(np.median(rt_seg[valid]))
            a_tx, a_ty, a_zm = abs(m_tx), abs(m_ty), abs(m_zm)

            # Thresholds (% of frame dimension per second)
            has_pan = a_tx >= 1.2
            has_tilt = a_ty >= 1.2
            has_zoom = a_zm >= 1.4

            active_axes = int(has_pan) + int(has_tilt) + int(has_zoom)
            if active_axes == 0:
                mtype = "static"
            elif active_axes >= 2 and (a_tx + a_ty + a_zm) >= 4.0:
                mtype = "compound_orbit_drone"
            elif has_zoom and a_zm >= max(a_tx, a_ty) * 0.9:
                mtype = "push_in" if m_zm > 0 else "pull_out"
            elif has_pan and a_tx >= a_ty:
                mtype = "pan"
            elif has_tilt:
                mtype = "tilt"
            else:
                mtype = "push_in" if m_zm > 0 else "pull_out"

            motion_counts[mtype] += 1
            if has_pan:
                pan_speeds.append(a_tx)
            if has_tilt:
                tilt_speeds.append(a_ty)
            if m_zm >= 1.4:
                zoom_in_speeds.append(m_zm)
            elif m_zm <= -1.4:
                zoom_out_speeds.append(abs(m_zm))
            if abs(m_rt) >= 0.3:
                rot_speeds.append(abs(m_rt))
        else:
            m_tx = m_ty = m_zm = m_rt = 0.0
            mtype = "static"
            motion_counts["static"] += 1

        shots.append({
            "t0": round(t0, 2),
            "t1": round(t1, 2),
            "dur": round(dur, 2),
            "motion": mtype,
            "tx": round(m_tx, 2),
            "ty": round(m_ty, 2),
            "zoom": round(m_zm, 2),
        })

    durs = np.array([s["dur"] for s in shots], dtype=np.float32)

    # Pacing by act (0-25%, 25-75%, 75-100%)
    act_stats = {}
    for name, a0, a1 in [("intro_0_25", 0.0, 0.25), ("middle_25_75", 0.25, 0.75), ("outro_75_100", 0.75, 1.0)]:
        seg = [s["dur"] for s in shots if a0 * duration_s <= s["t0"] < a1 * duration_s]
        if seg:
            act_stats[name] = {
                "count": len(seg),
                "mean_s": round(float(np.mean(seg)), 2),
                "median_s": round(float(np.median(seg)), 2),
                "cpm": round(len(seg) / (((a1 - a0) * duration_s) / 60.0), 1),
            }

    # Duration distribution buckets
    dur_buckets = {
        "<2s": round(float(np.mean(durs < 2.0) * 100), 1),
        "2-4s": round(float(np.mean((durs >= 2.0) & (durs < 4.0)) * 100), 1),
        "4-6s": round(float(np.mean((durs >= 4.0) & (durs < 6.0)) * 100), 1),
        "6-10s": round(float(np.mean((durs >= 6.0) & (durs < 10.0)) * 100), 1),
        ">10s": round(float(np.mean(durs >= 10.0) * 100), 1),
    }

    # Global K-Means palette (8 dominant colors)
    all_px = np.vstack(sample_pixels).astype(np.float32)
    if len(all_px) > 60000:
        idx_sub = np.linspace(0, len(all_px) - 1, 60000, dtype=int)
        all_px = all_px[idx_sub]
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 25, 1.0)
    _, labels, centers = cv2.kmeans(all_px, 8, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.ravel(), minlength=8)
    order = np.argsort(-counts)
    palette = []
    for k in order:
        c = centers[k]
        pct = round(float(counts[k] / len(labels) * 100), 1)
        hsv_c = cv2.cvtColor(np.uint8([[c[::-1]]]), cv2.COLOR_BGR2HSV)[0, 0]
        palette.append({
            "hex": rgb_to_hex(c),
            "rgb": [int(round(c[0])), int(round(c[1])), int(round(c[2]))],
            "pct": pct,
            "hue_deg": int(round(hsv_c[0] * 2)),
            "sat_pct": int(round(hsv_c[1] / 255.0 * 100)),
            "val_pct": int(round(hsv_c[2] / 255.0 * 100)),
        })

    # Split-toning averages (Shadows / Midtones / Highlights)
    def region_avg(px_list):
        if not px_list:
            return {"hex": "#000000", "rgb": [0, 0, 0], "b_star": 0.0, "a_star": 0.0}
        arr = np.vstack(px_list)
        mean_rgb = arr.mean(axis=0)
        lab_c = cv2.cvtColor(np.uint8([[mean_rgb[::-1]]]), cv2.COLOR_BGR2LAB)[0, 0].astype(float)
        return {
            "hex": rgb_to_hex(mean_rgb),
            "rgb": [int(round(v)) for v in mean_rgb],
            "a_star": round(lab_c[1] - 128.0, 1),
            "b_star": round(lab_c[2] - 128.0, 1),
        }

    # Hue sector breakdown
    hue_names = [
        "Vermelho (0-30°)", "Laranja/Âmbar (30-60°)", "Amarelo/Ouro (60-90°)",
        "Verde-Amarelo (90-120°)", "Verde (120-150°)", "Ciano-Verde (150-180°)",
        "Ciano/Teal (180-210°)", "Azul (210-240°)", "Índigo (240-270°)",
        "Violeta (270-300°)", "Magenta (300-330°)", "Carmesim (330-360°)",
    ]
    hue_norm = (hue_hist / max(hue_hist.sum(), 1e-6)) * 100.0
    hue_sectors = {hue_names[i]: round(float(hue_norm[i]), 1) for i in range(12)}

    n_samples = max(len(luma_means), 1)
    n_shots = max(len(shots), 1)
    total_cuts = max(len(cut_types), 1)

    sheet_path = extract_contact_sheet_and_keyframes(video_path, vid_id, duration_s)

    return {
        "id": vid_id,
        "meta": meta,
        "contact_sheet": sheet_path,
        "shots": {
            "total_shots": len(shots),
            "cuts_per_min": round(len(shots) / (duration_s / 60.0), 2),
            "mean_s": round(float(durs.mean()), 2),
            "median_s": round(float(np.median(durs)), 2),
            "std_s": round(float(durs.std()), 2),
            "p10_s": round(float(np.percentile(durs, 10)), 2),
            "p25_s": round(float(np.percentile(durs, 25)), 2),
            "p75_s": round(float(np.percentile(durs, 75)), 2),
            "p90_s": round(float(np.percentile(durs, 90)), 2),
            "min_s": round(float(durs.min()), 2),
            "max_s": round(float(durs.max()), 2),
            "buckets_pct": dur_buckets,
            "hard_cut_pct": round(cut_types.count("hard_cut") / total_cuts * 100.0, 1),
            "fade_black_pct": round(cut_types.count("fade_black") / total_cuts * 100.0, 1),
            "by_act": act_stats,
        },
        "color": {
            "palette_top8": palette,
            "split_toning": {
                "shadows": region_avg(shadow_pixels),
                "midtones": region_avg(mid_pixels),
                "highlights": region_avg(high_pixels),
            },
            "saturation_mean_pct": round(float(np.mean(sat_means)), 1),
            "saturation_median_pct": round(float(np.median(sat_means)), 1),
            "saturation_p90_pct": round(float(np.mean(sat_p90s)), 1),
            "lab_a_mean": round(float(np.mean(lab_a_means)), 2),
            "lab_b_mean": round(float(np.mean(lab_b_means)), 2),
            "cct_kelvin_median": int(round(float(np.median(cct_vals)))),
            "cct_kelvin_p25": int(round(float(np.percentile(cct_vals, 25)))),
            "cct_kelvin_p75": int(round(float(np.percentile(cct_vals, 75)))),
            "temperature_pct": {
                k: round(v / n_samples * 100.0, 1) for k, v in temp_counts.items()
            },
            "hue_sectors_pct": hue_sectors,
        },
        "lighting": {
            "luma_mean_255": round(float(np.mean(luma_means)), 1),
            "luma_mean_pct": round(float(np.mean(luma_means) / 255.0 * 100.0), 1),
            "luma_median_255": round(float(np.median(luma_means)), 1),
            "contrast_rms_255": round(float(np.mean(luma_stds)), 1),
            "dynamic_range_p95_p05": round(float(np.mean(dyn_ranges)), 1),
            "key_distribution_pct": {
                k: round(v / n_samples * 100.0, 1) for k, v in key_counts.items()
            },
            "tonal_zones_pct": {
                "deep_shadows_0_40": round(float(zone_counts[0] / n_samples * 100.0), 1),
                "dark_mids_40_95": round(float(zone_counts[1] / n_samples * 100.0), 1),
                "midtones_95_165": round(float(zone_counts[2] / n_samples * 100.0), 1),
                "bright_mids_165_220": round(float(zone_counts[3] / n_samples * 100.0), 1),
                "highlights_220_255": round(float(zone_counts[4] / n_samples * 100.0), 1),
            },
            "vignette_border_to_center": round(float(np.median(vignette_ratios)), 3) if vignette_ratios else 1.0,
            "vignette_falloff_pct": round((1.0 - float(np.median(vignette_ratios))) * 100.0, 1) if vignette_ratios else 0.0,
            "top_to_bottom_luma_ratio": round(float(np.median(top_bot_ratios)), 3) if top_bot_ratios else 1.0,
            "lateral_asymmetry_pct": round(float(np.median(left_right_diffs) * 100.0), 1) if left_right_diffs else 0.0,
            "haze_dark_channel_p25": round(float(np.median(dark_channel_means)), 1) if dark_channel_means else 0.0,
        },
        "camera": {
            "motion_distribution_pct": {
                k: round(v / n_shots * 100.0, 1) for k, v in motion_counts.items()
            },
            "moving_shots_pct": round((1.0 - motion_counts["static"] / n_shots) * 100.0, 1),
            "pan_speed_median_pct_per_s": round(float(np.median(pan_speeds)), 2) if pan_speeds else 0.0,
            "pan_speed_p75_pct_per_s": round(float(np.percentile(pan_speeds, 75)), 2) if pan_speeds else 0.0,
            "tilt_speed_median_pct_per_s": round(float(np.median(tilt_speeds)), 2) if tilt_speeds else 0.0,
            "zoom_in_median_pct_per_s": round(float(np.median(zoom_in_speeds)), 2) if zoom_in_speeds else 0.0,
            "zoom_out_median_pct_per_s": round(float(np.median(zoom_out_speeds)), 2) if zoom_out_speeds else 0.0,
            "roll_median_deg_per_s": round(float(np.median(rot_speeds)), 2) if rot_speeds else 0.0,
        },
    }


def main():
    ids = sys.argv[1:] if len(sys.argv) > 1 else ["p16jrOQSq3A", "oepc-ZoBlWo", "cmGmJLC-CNo"]
    results = {}
    for vid_id in ids:
        mp4 = VIDEO_DIR / f"{vid_id}.mp4"
        if not mp4.exists():
            print(f"SKIP missing {mp4}", flush=True)
            continue
        res = analyze_video(mp4, vid_id)
        results[vid_id] = res
        per_file = WORK_DIR / f"metrics_{vid_id}.json"
        per_file.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Saved per-video metrics -> {per_file}", flush=True)

    if len(ids) > 1:
        OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        OUT_JSON.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Saved combined metrics -> {OUT_JSON}")


if __name__ == "__main__":
    main()
