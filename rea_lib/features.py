"""Deterministic shot features and a conservative method hint.

The measurements here are the ones rea-video's decompose notes list as offline
signals: flat colour blocks, colours needed to cover 95% of pixels, share of
axis-aligned edges, sensor-style noise, and repeated frames. The thresholds are
ours and are only a hint — the skill tells the agent to look at the frames.
"""
from __future__ import annotations

import math

# 3x3 Sobel
GX = ((-1, 0, 1), (-2, 0, 2), (-1, 0, 1))
GY = ((-1, -2, -1), (0, 0, 0), (1, 2, 1))
LAPLACE = ((1, -2, 1), (-2, 4, -2), (1, -2, 1))


def to_gray(rgb: bytes) -> bytes:
    out = bytearray(len(rgb) // 3)
    for i in range(len(out)):
        j = i * 3
        out[i] = (rgb[j] * 299 + rgb[j + 1] * 587 + rgb[j + 2] * 114) // 1000
    return bytes(out)


def flat_ratio(gray: bytes, w: int, h: int, block: int = 8, std_max: float = 6.0) -> float:
    blocks = flat = 0
    for by in range(0, h - block + 1, block):
        for bx in range(0, w - block + 1, block):
            total = total_sq = 0
            for y in range(by, by + block):
                row = y * w
                for x in range(bx, bx + block):
                    v = gray[row + x]
                    total += v
                    total_sq += v * v
            n = block * block
            mean = total / n
            var = max(0.0, total_sq / n - mean * mean)
            blocks += 1
            if math.sqrt(var) < std_max:
                flat += 1
    return flat / blocks if blocks else 0.0


def palette95(rgb: bytes, k: int = 5) -> int:
    counts: dict[int, int] = {}
    for i in range(0, len(rgb) - 2, 3):
        key = ((rgb[i] >> k) << 10) | ((rgb[i + 1] >> k) << 5) | (rgb[i + 2] >> k)
        counts[key] = counts.get(key, 0) + 1
    total = max(1, len(rgb) // 3)
    need = total * 0.95
    running = 0
    for i, n in enumerate(sorted(counts.values(), reverse=True), start=1):
        running += n
        if running >= need:
            return i
    return len(counts)


def axis_edge_ratio(gray: bytes, w: int, h: int, strong: float = 48.0) -> float:
    axis = edges = 0
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            i = y * w + x
            gx = gy = 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    v = gray[i + dy * w + dx]
                    gx += v * GX[dy + 1][dx + 1]
                    gy += v * GY[dy + 1][dx + 1]
            mag = max(abs(gx), abs(gy))
            if mag >= strong:
                edges += 1
                if min(abs(gx), abs(gy)) <= 0.35 * mag:
                    axis += 1
    return axis / edges if edges else 0.0


def noise(gray: bytes, w: int, h: int) -> float:
    total = 0
    n = 0
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            i = y * w + x
            acc = 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    acc += gray[i + dy * w + dx] * LAPLACE[dy + 1][dx + 1]
            total += abs(acc)
            n += 1
    return (total / n / 255.0) if n else 0.0


def repeated_ratio(frames: list[bytes]) -> float:
    if len(frames) < 2:
        return 0.0
    same = sum(1 for a, b in zip(frames, frames[1:]) if a == b)
    return same / (len(frames) - 1)


def measure(frames_rgb: list[bytes], w: int, h: int) -> dict:
    if not frames_rgb:
        return {"flat": 0.0, "palette95": 0, "axis": 0.0, "noise": 0.0, "repeat": 0.0}
    grays = [to_gray(f) for f in frames_rgb]
    mid = min(len(frames_rgb) // 2, len(frames_rgb) - 1)
    flats = [flat_ratio(g, w, h) for g in grays[:: max(1, len(grays) // 3)]]
    noises = [noise(g, w, h) for g in grays[:: max(1, len(grays) // 3)]]
    return {
        "flat": round(sum(flats) / len(flats), 4),
        "palette95": palette95(frames_rgb[mid]),
        "axis": round(axis_edge_ratio(grays[mid], w, h), 4),
        "noise": round(sum(noises) / len(noises), 4),
        "repeat": round(repeated_ratio(grays), 4),
    }


def hint(feat: dict, motion: float) -> dict:
    """Conservative method hint: graphics | still | photo.

    Only two calls are made with confidence (flat graphics and frozen frames).
    Everything else is 'photo' — which covers live action, 3D renders and AI
    video alike. The tool cannot separate those; the agent must look.
    """
    flat, pal, axis, noise = feat["flat"], feat["palette95"], feat["axis"], feat["noise"]
    repeat = feat["repeat"]

    if repeat >= 0.8 and motion <= 0.004:
        p = min(0.95, 0.6 + repeat * 0.4)
        return {"method": "still", "p": round(p, 2), "decided_by": "tools",
                "why": [f"{repeat:.0%} of sampled frames repeat the previous one",
                        f"mean frame change {motion:.4f}"]}

    graphic = (0.5 * _step((flat - 0.20) / 0.05)
               + 0.3 * _step((70 - pal) / 15)
               + 0.2 * _step((axis - 0.30) / 0.05))
    if graphic >= 0.62:
        return {"method": "graphics", "p": round(min(0.95, graphic), 2), "decided_by": "tools",
                "why": [f"{flat:.0%} flat 8x8 blocks",
                        f"95% of pixels use {pal} colours",
                        f"{axis:.0%} of strong edges are axis-aligned"]}

    return {"method": "photo", "p": 0.45, "decided_by": "tools",
            "why": [f"{flat:.0%} flat blocks", f"{pal} colours for 95%",
                    f"noise {noise:.3f}", "live action, 3D and AI video are not separable here"],
            "uncertain": True}


def _step(x: float) -> float:
    return max(0.0, min(1.0, x))
