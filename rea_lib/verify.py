"""Frame-by-frame measurement between a source and a reconstruction."""
from __future__ import annotations

import base64
import json
import re
from pathlib import Path

from . import media

SSIM_LINE = re.compile(r"n:(\d+).*All:([0-9.]+)")
PSNR_LINE = re.compile(r"n:(\d+).*psnr_avg:([0-9.]+)")


def compare(original: Path, candidate: Path, out_dir: Path, min_ssim: float) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    a, b = media.probe(original), media.probe(candidate)
    w, h = a.width, a.height

    ssim_log = out_dir / "ssim.log"
    psnr_log = out_dir / "psnr.log"

    prep = f"[0:v]setsar=1,fps={a.fps}[m];[1:v]scale={w}:{h},setsar=1,fps={a.fps}[r]"
    media.run(["ffmpeg", "-hide_banner", "-v", "error", "-y",
               "-i", str(original), "-i", str(candidate),
               "-lavfi", prep + f";[m][r]ssim=stats_file={ssim_log}",
               "-f", "null", "-"])
    media.run(["ffmpeg", "-hide_banner", "-v", "error", "-y",
               "-i", str(original), "-i", str(candidate),
               "-lavfi", prep + f";[m][r]psnr=stats_file={psnr_log}",
               "-f", "null", "-"])

    ssim = [(int(m.group(1)), float(m.group(2)))
            for m in SSIM_LINE.finditer(ssim_log.read_text(errors="ignore"))]
    psnr = [(int(m.group(1)), float(m.group(2)))
            for m in PSNR_LINE.finditer(psnr_log.read_text(errors="ignore"))]

    if not ssim:
        raise media.ToolError("SSIM produced no frames; check the two files decode")

    values = [v for _, v in ssim]
    mean_ssim = sum(values) / len(values)
    min_ssim_value = min(values)
    mean_psnr = (sum(v for _, v in psnr) / len(psnr)) if psnr else 0.0
    duration_delta = round(abs(a.duration - b.duration), 3)
    fps_delta = round(abs(a.fps - b.fps), 4)

    worst = sorted(ssim, key=lambda kv: kv[1])[:6]
    worst_doc = []
    for frame, value in worst:
        # SSIM stats count from 1 and the last frame sits on the end of the file
        t = (frame - 1) / a.fps if a.fps else 0.0
        t = max(0.0, min(t, max(0.0, a.duration - 1.5 / max(a.fps, 1))))
        name = f"worst-{frame:05d}"
        left = out_dir / f"{name}-original.png"
        right = out_dir / f"{name}-candidate.png"
        try:
            media.frame_png(original, t, left, 420)
            media.frame_png(candidate, t, right, 420)
        except media.ToolError:
            continue
        if not (left.exists() and right.exists()):
            continue
        worst_doc.append({"frame": frame, "time": round(t, 3), "ssim": round(value, 4),
                          "original": left.name, "candidate": right.name})

    passed = (mean_ssim >= min_ssim and duration_delta <= max(0.05, 1.5 / max(a.fps, 1))
              and fps_delta <= 0.01)
    doc = {
        "schema": "rea-arteria.verify.1",
        "original": {"path": str(original.resolve()), "width": a.width, "height": a.height,
                     "fps": a.fps, "duration": a.duration, "frames": a.frames},
        "candidate": {"path": str(candidate.resolve()), "width": b.width, "height": b.height,
                      "fps": b.fps, "duration": b.duration, "frames": b.frames},
        "compared_frames": len(values),
        "mean_ssim": round(mean_ssim, 5),
        "min_ssim": round(min_ssim_value, 5),
        "mean_psnr_db": round(mean_psnr, 3),
        "duration_delta": duration_delta,
        "fps_delta": fps_delta,
        "threshold": {"min_ssim": min_ssim},
        "passed": bool(passed),
        "worst": worst_doc,
    }
    (out_dir / "verify.json").write_text(json.dumps(doc, indent=2))
    (out_dir / "verify.html").write_text(report_html(doc, out_dir))
    return doc


def report_html(doc: dict, out_dir: Path) -> str:
    def b64(name: str) -> str:
        return base64.b64encode((out_dir / name).read_bytes()).decode()

    rows = "".join(f"""
      <section>
        <h2>frame {w['frame']} · {w['time']:.2f}s · SSIM {w['ssim']:.4f}</h2>
        <div class="pair">
          <figure><img src="data:image/png;base64,{b64(w['original'])}" alt="original"><figcaption>original</figcaption></figure>
          <figure><img src="data:image/png;base64,{b64(w['candidate'])}" alt="candidate"><figcaption>candidate</figcaption></figure>
        </div>
      </section>""" for w in doc["worst"])

    verdict = "PASS" if doc["passed"] else "FAIL"
    colour = "#1f9d55" if doc["passed"] else "#e2231a"
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<title>rea-arteria verify</title>
<style>
  :root {{ color-scheme: dark }}
  body {{ margin:0; padding:40px; background:#07080a; color:#f3eee4;
         font:15px/1.55 ui-monospace,SFMono-Regular,Menlo,monospace }}
  h1 {{ font-size:22px; margin:0 0 4px }}
  .verdict {{ display:inline-block; margin:0 0 18px; padding:4px 10px;
              background:{colour}; color:#07080a; font-weight:700; letter-spacing:.08em }}
  table {{ border-collapse:collapse; margin:0 0 28px }}
  td {{ padding:3px 18px 3px 0; color:#8d939b }}
  td.v {{ color:#f3eee4 }}
  .pair {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; max-width:1100px }}
  figure {{ margin:0; background:#0f1319; border:1px solid #1b222a }}
  img {{ display:block; width:100% }}
  figcaption {{ padding:6px 10px; font-size:12px; color:#8d939b }}
  h2 {{ font-size:13px; font-weight:400; color:#8d939b; margin:22px 0 8px }}
</style>
<h1>verify</h1>
<div class="verdict">{verdict}</div>
<table>
  <tr><td>original</td><td class="v">{Path(doc['original']['path']).name}
      · {doc['original']['width']}×{doc['original']['height']} ·
      {doc['original']['fps']:.3f} fps · {doc['original']['duration']:.2f}s</td></tr>
  <tr><td>candidate</td><td class="v">{Path(doc['candidate']['path']).name}
      · {doc['candidate']['width']}×{doc['candidate']['height']} ·
      {doc['candidate']['fps']:.3f} fps · {doc['candidate']['duration']:.2f}s</td></tr>
  <tr><td>frames compared</td><td class="v">{doc['compared_frames']}</td></tr>
  <tr><td>mean SSIM</td><td class="v">{doc['mean_ssim']:.4f} (floor {doc['threshold']['min_ssim']:.2f})</td></tr>
  <tr><td>min SSIM</td><td class="v">{doc['min_ssim']:.4f}</td></tr>
  <tr><td>mean PSNR</td><td class="v">{doc['mean_psnr_db']:.2f} dB</td></tr>
  <tr><td>duration delta</td><td class="v">{doc['duration_delta']:.3f}s</td></tr>
</table>
{rows}
</html>
"""
