"""Cut detection and source survey."""
from __future__ import annotations

import base64
import json
import re
import statistics
from pathlib import Path

from . import features, media

SCORE = re.compile(r"lavfi\.scene_score=([0-9.]+)")
TIME = re.compile(r"pts_time:([0-9.]+)")


def detect_cuts(src: Path, threshold: float = 0.30, max_shots: int = 40) -> list[dict]:
    """Return candidate cuts as [{t, score}] using ffmpeg's scene score.

    The filter runs on a small greyscale copy so the cost stays low on long
    sources. Scores are kept so a caller can drop the weakest cuts.
    """
    proc = media.run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(src),
        "-an", "-vf",
        f"scale=320:-2,select='gt(scene,{threshold})',metadata=print:file=-",
        "-f", "null", "-",
    ])
    text = proc.stdout or ""
    cuts, last_time = [], None
    for line in text.splitlines():
        line = line.strip()
        m = TIME.search(line)
        if m:
            last_time = float(m.group(1))
            continue
        m = SCORE.search(line)
        if m and last_time is not None:
            cuts.append({"t": round(last_time, 3), "score": float(m.group(1))})
            last_time = None
    if len(cuts) > max_shots - 1:
        keep = sorted(cuts, key=lambda c: -c["score"])[: max_shots - 1]
        cuts = sorted(keep, key=lambda c: c["t"])
    return cuts


def rhythm(shots: list[dict], duration: float) -> dict:
    lengths = [s["duration"] for s in shots] or [duration]
    cuts = max(0, len(shots) - 1)
    per_min = (cuts / duration * 60) if duration else 0.0
    pace = "fast" if per_min >= 24 else "medium" if per_min >= 10 else "slow"
    return {
        "cuts": cuts,
        "cuts_per_min": round(per_min, 2),
        "shot_median": round(statistics.median(lengths), 3),
        "shot_shortest": round(min(lengths), 3),
        "shot_longest": round(max(lengths), 3),
        "pace": pace,
    }


def survey(src: Path, out_dir: Path, threshold: float, max_shots: int,
           width: int = 480) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "keyframes").mkdir(exist_ok=True)

    info = media.probe(src)
    cuts = detect_cuts(src, threshold, max_shots)
    marks = [0.0] + [c["t"] for c in cuts] + [info.duration]
    marks = sorted({round(t, 3) for t in marks if 0 <= t <= info.duration})

    fw, fh = 160, 90
    shots = []
    for i in range(len(marks) - 1):
        start, end = marks[i], marks[i + 1]
        span = max(0.04, end - start)
        key_at = min(end - 0.04, start + span * 0.4)
        key_path = out_dir / "keyframes" / f"shot-{i + 1:02d}.png"
        media.frame_png(src, key_at, key_path, width=width)

        frames = media.frames_raw(src, start, span, fw, fh, "rgb24", fps=8)
        mid = min(len(frames) // 2, len(frames) - 1)
        gray = [features.to_gray(f) for f in frames]
        motion = media.motion_score(gray)
        feat = features.measure(frames, fw, fh)
        method = features.hint(feat, motion)
        shots.append({
            "index": i + 1,
            "start": round(start, 3),
            "end": round(end, 3),
            "duration": round(end - start, 3),
            "frames": max(1, round((end - start) * info.fps)),
            "keyframe": str(key_path.relative_to(out_dir)),
            "keyframe_at": round(key_at, 3),
            "palette": media.palette(frames[mid]) if frames else [],
            "motion": motion,
            "features": feat,
            "method": method,
        })

    doc = {
        "schema": "rea-arteria.survey.2",
        "source": {
            "path": str(src.resolve()),
            "sha256": media.digest(src),
            "bytes": src.stat().st_size,
            "width": info.width,
            "height": info.height,
            "fps": info.fps,
            "duration": info.duration,
            "frames": info.frames,
            "codec": info.codec,
            "pix_fmt": info.pix_fmt,
        },
        "cut_threshold": threshold,
        "cuts": cuts,
        "rhythm": rhythm(shots, info.duration),
        "shots": shots,
    }
    (out_dir / "survey.json").write_text(json.dumps(doc, indent=2))
    (out_dir / "storyboard.html").write_text(storyboard_html(doc, out_dir))
    return doc


def storyboard_html(doc: dict, out_dir: Path) -> str:
    src = doc["source"]
    rh = doc["rhythm"]
    cards = []
    for shot in doc["shots"]:
        img = base64.b64encode((out_dir / shot["keyframe"]).read_bytes()).decode()
        swatches = "".join(
            f'<i style="background:{c["hex"]}" title="{c["hex"]} {c["share"]:.0%}"></i>'
            for c in shot["palette"])
        method = shot["method"]
        cards.append(f"""
      <figure>
        <img src="data:image/png;base64,{img}" alt="shot {shot['index']}">
        <figcaption>
          <b>Shot {shot['index']:02d}</b>
          <span>{shot['start']:.2f}s → {shot['end']:.2f}s · {shot['frames']} frames</span>
          <span>motion {shot['motion']:.3f} · flat {shot['features']['flat']:.0%} ·
                {shot['features']['palette95']} colours</span>
          <span class="m">{method['method']} p={method['p']:.2f}</span>
          <span class="sw">{swatches}</span>
        </figcaption>
      </figure>""")
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<title>rea-arteria survey — {Path(src['path']).name}</title>
<style>
  :root {{ color-scheme: dark }}
  body {{ margin:0; padding:40px; background:#07080a; color:#f3eee4;
         font:15px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace }}
  h1 {{ font-size:22px; letter-spacing:.02em; margin:0 0 6px }}
  p.meta {{ color:#8d939b; margin:0 0 6px }}
  p.rhythm {{ color:#8d939b; margin:0 0 28px }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:18px }}
  figure {{ margin:0; background:#0f1319; border:1px solid #1b222a }}
  img {{ display:block; width:100%; height:auto }}
  figcaption {{ display:flex; flex-direction:column; gap:2px; padding:10px 12px;
                font-size:12px; color:#8d939b }}
  figcaption b {{ color:#e2231a; letter-spacing:.06em }}
  figcaption .m {{ color:#f3eee4 }}
  .sw {{ display:flex; gap:4px; margin-top:6px }}
  .sw i {{ width:22px; height:10px; display:block }}
</style>
<h1>{Path(src['path']).name}</h1>
<p class="meta">{src['width']}×{src['height']} · {src['fps']:.3f} fps ·
{src['duration']:.2f}s · {src['codec']}/{src['pix_fmt']} ·
sha256 {src['sha256'][:16]}… · {len(doc['shots'])} shots</p>
<p class="rhythm">{rh['cuts']} cuts · {rh['cuts_per_min']:.1f} cuts/min ·
median shot {rh['shot_median']:.2f}s · pace {rh['pace']}</p>
<div class="grid">{"".join(cards)}
</div>
</html>
"""
