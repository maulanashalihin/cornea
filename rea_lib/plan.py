"""Turn a survey into an Arteria scene scaffold and a rebuild brief."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import media

ROUTES = {
    "graphics": ("code_render", "draw it: rect / path / text on the sampled background"),
    "still": ("static_hold", "one image layer, held for the whole shot"),
    "photo": ("live_action", "cannot be drawn — supply the frame as an image layer or replace with footage"),
}


def even(n: int) -> int:
    return n - (n % 2)


def build(survey_dir: Path, out_dir: Path, full_frames: bool = True) -> dict:
    survey = json.loads((survey_dir / "survey.json").read_text())
    src = survey["source"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "frames").mkdir(exist_ok=True)

    w, h = even(src["width"]), even(src["height"])
    fps = max(1, round(src["fps"]))
    scenes, shots_out = [], []

    for shot in survey["shots"]:
        name = f"shot-{shot['index']:02d}.png"
        dst = out_dir / "frames" / name
        if full_frames and Path(src["path"]).exists():
            media.frame_png(Path(src["path"]), shot["keyframe_at"], dst, width=w)
        else:
            shutil.copyfile(survey_dir / shot["keyframe"], dst)

        bg = shot["palette"][0]["hex"] if shot["palette"] else "#07080a"
        method = shot["method"]["method"]
        taxonomy, route = ROUTES[method]
        scenes.append({
            "id": f"shot-{shot['index']:02d}",
            "duration": shot["duration"],
            "background": bg,
            "note": f"{method} p={shot['method']['p']:.2f} · replace the reference still with drawn layers",
            "layers": [{
                "type": "image", "src": f"frames/{name}",
                "x": w / 2, "y": h / 2, "w": w, "h": h, "fit": "cover",
                "note": "reference still — draw over this and delete it",
            }],
        })
        shots_out.append({
            "index": shot["index"],
            "start": shot["start"], "end": shot["end"], "duration": shot["duration"],
            "method": method, "taxonomy": taxonomy, "p": shot["method"]["p"],
            "route": route,
            "palette": shot["palette"],
            "keyframe": f"frames/{name}",
            "features": shot["features"],
        })

    scene = {
        "size": [w, h], "fps": fps, "background": "#07080a",
        "colors": {"ink": "#07080a", "paper": "#f3eee4", "red": "#e2231a"},
        "scenes": scenes,
    }
    (out_dir / "scene.json").write_text(json.dumps(scene, indent=2))

    plan = {
        "schema": "rea-arteria.plan.1",
        "source": {"path": src["path"], "width": w, "height": h,
                   "fps": fps, "source_fps": src["fps"], "duration": src["duration"]},
        "rhythm": survey["rhythm"],
        "shots": shots_out,
    }
    (out_dir / "plan.json").write_text(json.dumps(plan, indent=2))
    (out_dir / "REBUILD.md").write_text(brief(plan))
    return plan


def brief(plan: dict) -> str:
    src = plan["source"]
    rows = []
    for s in plan["shots"]:
        cols = " ".join(c["hex"] for c in s["palette"][:3])
        rows.append(f"| {s['index']:02d} | {s['start']:.2f}–{s['end']:.2f}s | "
                    f"{s['method']} p={s['p']:.2f} | {cols} | {s['route']} |")
    return f"""# Rebuild brief

Source: `{Path(src['path']).name}` · {src['width']}×{src['height']} ·
{src['source_fps']:.3f} fps → scene {src['fps']} fps ·
{src['duration']:.2f}s · cuts/min {plan['rhythm']['cuts_per_min']:.1f}

`scene.json` is a scaffold: every shot is the reference still, held for the
shot's real duration. Run `arteria check scene.json` and render it once to
confirm the timing, then replace stills with drawn layers shot by shot.

| Shot | Time | Method | Palette | Route |
|---|---|---|---|---|
{chr(10).join(rows)}

## Order of work

1. Keep the timeline: do not change `duration` per scene. If the source is
   29.97/23.976 fps the scaffold rounds to a whole rate; say so in the report.
2. Start with the shots marked `graphics`: they are drawable with rect, path
   and text. Sample colours from `plan.json`, do not guess them.
3. `still` shots need one image and a hold; `photo` shots need real footage or
   a full-frame image — do not redraw a face with vector shapes.
4. Render and measure after each pass:
   `./rea verify SOURCE work/remake.mp4 -o work/verify --min-ssim 0.90`
5. Report mean and minimum SSIM, the worst frames, and which shots carry the
   error.
"""


__all__ = ["build", "brief", "even"]
