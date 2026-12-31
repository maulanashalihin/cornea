"""ffmpeg/ffprobe helpers for rea-arteria (stdlib only)."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


class ToolError(RuntimeError):
    pass


def need(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise ToolError(f"{name} is not on PATH")
    return path


def run(args: list[str], *, capture: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(args, capture_output=capture, text=True)
    if proc.returncode != 0:
        tail = (proc.stderr or "").strip().splitlines()[-3:]
        raise ToolError(f"{args[0]} failed: " + " | ".join(tail))
    return proc


def run_bytes(args: list[str]) -> bytes:
    proc = subprocess.run(args, capture_output=True)
    if proc.returncode != 0:
        raise ToolError(f"{args[0]} failed: {proc.stderr[-300:]!r}")
    return proc.stdout


@dataclass
class Video:
    path: Path
    width: int
    height: int
    fps: float
    duration: float
    frames: int | None
    codec: str
    pix_fmt: str

    @property
    def aspect(self) -> float:
        return self.width / self.height


def probe(path: Path) -> Video:
    out = run(["ffprobe", "-v", "error", "-print_format", "json",
               "-show_streams", "-show_format", str(path)]).stdout
    doc = json.loads(out)
    video = next((s for s in doc["streams"] if s.get("codec_type") == "video"), None)
    if video is None:
        raise ToolError(f"{path} has no video stream")
    num, _, den = (video.get("avg_frame_rate") or "0/1").partition("/")
    try:
        fps = float(num) / float(den or 1)
    except ZeroDivisionError:
        fps = 0.0
    duration = float(doc["format"].get("duration") or video.get("duration") or 0.0)
    frames = video.get("nb_frames")
    return Video(
        path=path,
        width=int(video["width"]),
        height=int(video["height"]),
        fps=round(fps, 6),
        duration=round(duration, 6),
        frames=int(frames) if frames else None,
        codec=video.get("codec_name", "?"),
        pix_fmt=video.get("pix_fmt", "?"),
    )


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def frame_png(src: Path, at: float, out: Path, width: int = 480) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-hide_banner", "-v", "error", "-y",
         "-ss", f"{max(0.0, at):.3f}", "-i", str(src), "-frames:v", "1",
         "-vf", f"scale={width}:-2:flags=lanczos", str(out)])
    return out


def frames_raw(src: Path, start: float, dur: float, w: int, h: int,
               pix: str = "rgb24", fps: float = 8.0) -> list[bytes]:
    """Decode a range into small raw frames (for palette and motion)."""
    data = run_bytes(["ffmpeg", "-hide_banner", "-v", "error",
                      "-ss", f"{max(0.0, start):.3f}", "-t", f"{max(0.02, dur):.3f}",
                      "-i", str(src), "-vf", f"scale={w}:{h}:flags=area,fps={fps}",
                      "-an", "-f", "rawvideo", "-pix_fmt", pix, "-"])
    size = w * h * (3 if pix == "rgb24" else 1)
    return [data[i:i + size] for i in range(0, len(data) - size + 1, size)]


def palette(frame: bytes, k: int = 4) -> list[dict]:
    """Top colours of one rgb24 frame, coarse 5-bit buckets, with shares."""
    buckets: dict[tuple, list[int]] = {}
    for i in range(0, len(frame) - 2, 3):
        key = (frame[i] >> 3, frame[i + 1] >> 3, frame[i + 2] >> 3)
        slot = buckets.get(key)
        if slot is None:
            buckets[key] = [1, frame[i], frame[i + 1], frame[i + 2]]
        else:
            slot[0] += 1
            slot[1] += frame[i]
            slot[2] += frame[i + 1]
            slot[3] += frame[i + 2]
    total = max(1, len(frame) // 3)
    top = sorted(buckets.values(), key=lambda v: -v[0])[:k]
    out = []
    for count, r, g, b in top:
        out.append({"hex": "#%02x%02x%02x" % (r // count, g // count, b // count),
                    "share": round(count / total, 4)})
    return out


def motion_score(frames: list[bytes]) -> float:
    """Mean absolute luma difference between consecutive frames, 0..1."""
    if len(frames) < 2:
        return 0.0
    total = 0.0
    for a, b in zip(frames, frames[1:]):
        total += sum(abs(x - y) for x, y in zip(a, b)) / (len(a) * 255.0)
    return round(total / (len(frames) - 1), 4)
