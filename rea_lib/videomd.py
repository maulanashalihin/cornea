"""Write and check a VIDEO.md package (format 1) from a survey.

Format: https://github.com/videomd/videomd — the package is the open interchange
format; this producer only fills the parts it can measure.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

ID = {"graphics": "code_render", "still": "static_hold", "photo": "live_action"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def tokens(text: str) -> int:
    ascii_n = sum(1 for c in text if ord(c) < 128)
    other = len(text) - ascii_n
    return max(1, round(ascii_n / 4 + other * 0.75))


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s or "video")[:64]


def safe(value: str) -> str:
    return " ".join(value.replace("|", "/").split())


def motion_word(m: float, repeat: float) -> str:
    if repeat >= 0.8:
        return "frozen"
    return "little motion" if m <= 0.006 else "drifting" if m <= 0.02 else "moving"


def colours_phrase(n: int) -> str:
    return "one colour covers 95%" if n <= 1 else f"{n} colours cover 95%"


def seen_text(shot: dict) -> str:
    f = shot["features"]
    return (f"{motion_word(shot['motion'], f['repeat'])}, {f['flat']:.0%} flat blocks, "
            f"{colours_phrase(f['palette95'])}, {len(shot['palette'])} sampled swatches")


def route_text(method: str) -> str:
    return {
        "graphics": "draw with Arteria: rect/path/text on the sampled background",
        "still": "hold one image for the shot",
        "photo": "needs real footage or a full-frame image; do not redraw",
    }[method]


def card(survey: dict, name: str) -> str:
    src = survey["source"]
    shots = survey["shots"]
    mix: dict[str, float] = {}
    for s in shots:
        key = ID[s["method"]["method"]]
        mix[key] = mix.get(key, 0.0) + s["duration"]
    total = sum(mix.values()) or 1.0
    mix_line = ", ".join(f"{k}: {v / total:.2f}" for k, v in sorted(mix.items()))
    conf = sum(s["method"]["p"] for s in shots) / max(1, len(shots))
    g = math.gcd(src["width"], src["height"])
    aspect = f"{src['width'] // g}:{src['height'] // g}"
    kinds = ", ".join(sorted({s["method"]["method"] for s in shots}))
    desc = (f"{len(shots)} shots in {src['duration']:.1f}s ({kinds}), read by tool "
            f"measurements only: cut detection, palette, flat-block and edge features.")
    return f"""---
videomd: 1
name: {name}
description: >-
  {safe(desc)}
source:
  file: {safe(Path(src['path']).name)}
  sha256: {src['sha256']}
  duration: {src['duration']}
  size: {src['width']}x{src['height']}
  fps: {src['fps']}
  aspect: '{aspect}'
shots: {len(shots)}
lang: en
made_mix: {{{mix_line}}}
confidence: {conf:.2f}
readers: [tools]
open_questions: {sum(1 for s in shots if s['method'].get('uncertain'))}
generator: {{name: rea-arteria, version: 0.2.0}}
---
"""


def overview(name: str, survey: dict) -> str:
    src = survey["source"]
    rh = survey["rhythm"]
    shots = survey["shots"]
    graphics = sum(1 for s in shots if s["method"]["method"] == "graphics")
    still = sum(1 for s in shots if s["method"]["method"] == "still")
    photo = len(shots) - graphics - still
    body = f"""# {name}

{len(shots)} shots over {src['duration']:.2f}s at {src['fps']:.3f} fps, {rh['cuts_per_min']:.1f}
cuts per minute (pace: {rh['pace']}). The tool measured the picture only: no
transcript, no OCR, no model looked at a frame.

**Verdict.** {graphics} shot(s) read as flat graphics and can be rebuilt with
Arteria; {still} as held frames; {photo} as photographic-looking material where
the tool cannot separate live action, 3D and AI video. Treat the second group as
"needs eyes".

**Open questions.** {sum(1 for s in shots if s['method'].get('uncertain'))} shot(s)
are marked uncertain — open them and look before planning a rebuild.

## Map

"""
    return body


MATERIAL = {"footage": "footage", "image": "still image", "music": "music bed",
            "sfx": "sound effect", "voice": "synthetic voice"}


def material_text(entries: list[dict]) -> str:
    if not entries:
        return ""
    names = []
    for e in entries:
        label = MATERIAL.get(e["kind"], e["kind"])
        if label not in names:
            names.append(label)
    return ", ".join(names)


def timeline(survey: dict, by_shot: dict[int, list[dict]] | None = None) -> str:
    by_shot = by_shot or {}
    lines = []
    for s in survey["shots"]:
        made = ID[s["method"]["method"]]
        parts = [
            f"seen {safe(seen_text(s))}",
            f"made~ {made} {s['method']['p']:.2f}",
            f"remake {safe(route_text(s['method']['method']))}",
        ]
        if s["method"].get("uncertain"):
            parts.append("flag method needs eyes")
        mt = material_text(by_shot.get(s["index"], []))
        if mt:
            parts.append(f"material~ {safe(mt)}")
        lines.append(f"#{s['index']:02d} {s['start']:.2f}-{s['end']:.2f} | "
                     + " | ".join(parts))
    block = "\n".join(lines)
    head = f"""---
videomd: 1
part: timeline
shots: {len(survey['shots'])}
tokens: {tokens(block)}
---

```videomd-timeline
{block}
```
"""
    return head


def shot_file(survey: dict, shot: dict, name: str,
              entries: list[dict] | None = None) -> str:
    m = shot["method"]
    f = shot["features"]
    entries = entries or []
    real = any(e["kind"] in ("footage", "image") for e in entries)
    flags = "[uncertain, low_confidence]" if m.get("uncertain") else "[uncertain]"
    body = f"""## Seen

- keyframe at {shot['keyframe_at']:.2f}s; sampled swatches: {', '.join(c['hex'] for c in shot['palette']) or 'none'}
- {f['flat']:.0%} of 8x8 blocks are flat; {colours_phrase(f['palette95'])}
- {f['axis']:.0%} of strong edges are axis-aligned; noise {f['noise']:.3f}
- mean frame change {shot['motion']:.4f}; {f['repeat']:.0%} repeated frames

## Inferred

- `{m['method']}` → `{ID[m['method']]}` with p={m['p']:.2f}, decided by tools
- because: {'; '.join(m['why'])}
- confidence is a hint from pixels alone. Nobody looked at this frame.

## Remake

{route_text(m['method'])}. Timing: {shot['duration']:.2f}s starting at
{shot['start']:.2f}s in the source. Verify with
`./rea verify SOURCE REMAKE.mp4 -o verify --min-ssim 0.90`.
"""
    return f"""---
videomd: 1
part: shot
shot: {shot['index']}
time: [{shot['start']}, {shot['end']}]
inferred:
  made: {ID[m['method']]}
  p: {m['p']}
  decided_by: tools
  real_material: {'true' if (real or m['method'] == 'photo') else 'false'}
flags: {flags}
tokens: {tokens(body)}
---

{body}"""


def material_file(all_assets: list[dict]) -> str:
    rows = []
    for e in all_assets:
        shot = f"{e['shot']:02d}" if e.get("shot") else "—"
        rows.append(f"| {shot} | {e['kind']} | {Path(e['file']).name} | {e['license']} | {e['source']} |")
    body = f"""# Material

Every file below is recorded in the asset ledger with its licence and origin.
Nothing in the package is unattributed; CC BY entries carry an author credit.

| Shot | Kind | File | Licence | Source |
|---|---|---|---|---|
{chr(10).join(rows)}

Music and sound effects are not synthesised by this tool. Footage and stills are
sourced or supplied; generated media is labelled as such.
"""
    return f"""---
videomd: 1
part: x-material
tokens: {tokens(body)}
---

{body}"""


def remake_file(survey: dict) -> str:
    rows = []
    for s in survey["shots"]:
        rows.append(f"| {s['index']:02d} | {s['method']['method']} p={s['method']['p']:.2f} "
                    f"| {route_text(s['method']['method'])} |")
    body = f"""# Remake

Drawable shots are rebuilt as an Arteria `scene.json`; the rest need footage or a
full-frame image. `rea plan SURVEY -o PLAN` writes a scaffold with the reference
stills and the real durations, and `REBUILD.md` in that directory is the working
brief.

| Shot | Method | Route |
|---|---|---|
{chr(10).join(rows)}

Measure every pass with `rea verify`; report mean and minimum SSIM and the worst
frames rather than calling a drawing exact.
"""
    return f"""---
videomd: 1
part: remake
tokens: {tokens(body)}
---

{body}"""


def write(survey_dir: Path, out_dir: Path, name: str | None = None,
          assets: Path | None = None) -> dict:
    survey = json.loads((survey_dir / "survey.json").read_text())
    name = slug(name or Path(survey["source"]["path"]).stem)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "video" / "shots").mkdir(parents=True, exist_ok=True)

    entries: list[dict] = []
    if assets is not None:
        from . import assets as assets_lib
        entries = assets_lib.load(assets)["entries"]
    by_shot: dict[int, list[dict]] = {}
    for e in entries:
        if e.get("shot"):
            by_shot.setdefault(int(e["shot"]), []).append(e)

    tl = timeline(survey, by_shot)
    shot_files = {f"{s['index']:02d}.md": shot_file(survey, s, name, by_shot.get(s["index"]))
                  for s in survey["shots"]}
    rm = remake_file(survey)

    map_lines = [
        f"video/timeline.md | {tokens(tl)} | Timeline: one line per shot · what the tool measured",
        f"video/remake.md | {tokens(rm)} | Remake routes · how each shot can be rebuilt",
        f"video/shots/*.md | {tokens(next(iter(shot_files.values())))} | Per-shot detail · checking one shot",
    ]
    mat = ""
    if entries:
        mat = material_file(entries)
        map_lines.append(f"video/material.md | {tokens(mat)} | Material · every file, its licence and origin")
    doc = (card(survey, name) + overview(name, survey) + "```videomd-map\n"
           + "\n".join(map_lines) + "\n```\n")
    (out_dir / "VIDEO.md").write_text(doc)
    (out_dir / "video" / "timeline.md").write_text(tl)
    (out_dir / "video" / "remake.md").write_text(rm)
    if mat:
        (out_dir / "video" / "material.md").write_text(mat)
    for fname, text in shot_files.items():
        (out_dir / "video" / "shots" / fname).write_text(text)
    return {"package": str(out_dir), "name": name, "shots": len(shot_files)}


# --------------------------------------------------------------------------
# structural check (the official validator remains the authority)
# --------------------------------------------------------------------------
def front_matter(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    block = text[3:end].strip("\n")
    doc, current = {}, None
    for raw in block.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith(" ") and current:
            k, _, v = raw.strip().partition(":")
            if v:
                doc[current][k] = v.strip()
            continue
        k, _, v = raw.partition(":")
        k, v = k.strip(), v.strip()
        if not v:
            doc[k] = {}
            current = k
        else:
            doc[k] = v
            current = None
    return doc


def check(root: Path) -> list[str]:
    errs: list[str] = []
    video_md = root / "VIDEO.md"
    if not video_md.exists():
        return [f"missing {video_md}"]
    text = video_md.read_text()
    fm = front_matter(text)
    if fm.get("videomd") != "1":
        errs.append("VIDEO.md: videomd must be 1")
    name = str(fm.get("name", ""))
    if not NAME_RE.match(name) or len(name) > 64:
        errs.append(f"VIDEO.md: bad name {name!r}")
    for key in ("description", "source", "shots", "lang"):
        if key not in fm:
            errs.append(f"VIDEO.md: missing {key}")
    try:
        shots = int(fm.get("shots", 0))
    except ValueError:
        errs.append("VIDEO.md: shots is not a number")
        shots = 0
    if isinstance(fm.get("source"), dict) and "duration" not in fm["source"]:
        errs.append("VIDEO.md: source.duration is required")

    timeline_md = root / "video" / "timeline.md"
    if not timeline_md.exists():
        errs.append("missing video/timeline.md")
    else:
        tl = timeline_md.read_text()
        tmf = front_matter(tl)
        if tmf.get("part") != "timeline":
            errs.append("video/timeline.md: part must be timeline")
        m = re.search(r"```videomd-timeline\n(.*?)\n```", tl, re.S)
        if not m:
            errs.append("video/timeline.md: no videomd-timeline block")
        else:
            lines = [ln for ln in m.group(1).splitlines() if ln.strip()]
            if len(lines) != shots:
                errs.append(f"timeline has {len(lines)} lines, card says {shots}")
            last = -1.0
            for ln in lines:
                head = re.match(r"^#(\d+) ([\d.]+)-([\d.]+)( |$)", ln)
                if not head:
                    errs.append(f"bad timeline line: {ln[:48]}")
                    continue
                start, end = float(head.group(2)), float(head.group(3))
                if start < last:
                    errs.append(f"timeline out of order at {start}")
                if end < start:
                    errs.append(f"end before start at {start}")
                last = start

    block = re.search(r"```videomd-map\n(.*?)\n```", text, re.S)
    if not block:
        errs.append("VIDEO.md: no videomd-map block")
    else:
        covered = set()
        for line in block.group(1).splitlines():
            if not line.strip():
                continue
            bits = [b.strip() for b in line.split("|")]
            if len(bits) < 3:
                errs.append(f"bad map line: {line[:48]}")
                continue
            path = bits[0]
            if path.startswith("/") or ".." in Path(path).parts:
                errs.append(f"map path must be relative: {path}")
            if "*" in path:
                matches = [str(p.relative_to(root)) for p in root.glob(path)]
                if not matches:
                    errs.append(f"map pattern matches nothing: {path}")
                covered.update(matches)
            elif (root / path).exists():
                covered.add(path)
            else:
                errs.append(f"map path missing: {path}")
        for p in (root / "video").rglob("*.md"):
            rel = str(p.relative_to(root))
            if "shots/" in rel:
                continue
            if rel not in covered:
                errs.append(f"video/{p.name} is not listed in the map")

    for i in range(1, shots + 1):
        f = root / "video" / "shots" / f"{i:02d}.md"
        if not f.exists():
            errs.append(f"missing {f.relative_to(root)}")
            continue
        sfm = front_matter(f.read_text())
        if sfm.get("part") != "shot":
            errs.append(f"{f.name}: part must be shot")
        if str(sfm.get("shot")) != str(i):
            errs.append(f"{f.name}: shot must be {i}")
        if "time" not in sfm:
            errs.append(f"{f.name}: missing time")
    return errs


__all__ = ["write", "check", "front_matter", "tokens", "slug"]
