# rea-arteria

Read a video, rebuild it as an editable [Arteria](https://github.com/regueiroangel/arteria)
scene, and prove the result frame by frame. `ffmpeg` reads the source, Arteria
draws the remake, and `rea verify` prints SSIM and PSNR for every frame.

This is an original skill, not a port of anything. It follows the same shape as
rea-video's `decompose` loop — survey → rebuild → measure — and writes the open
[VIDEO.md](https://github.com/videomd/videomd) interchange package, so an agent
can hand the analysis to another tool. The measurements are reimplemented from
scratch; no code is copied.

```
source.mp4 ──survey──▶ shots · keyframes · palette · motion · method hint · rhythm
                          │
              ┌───────────┼────────────┐
        plan ─┘           │            └─ videomd
   scene.json scaffold    │         VIDEO.md package
   + REBUILD.md           │         (card, timeline, shots)
                          │
                    you author scene.json
                          │
                    arteria render ──▶ remake.mp4
                          │
                  rea verify ──▶ SSIM / PSNR per frame + worst frames
```

## Requirements

- `ffmpeg` and `ffprobe` on PATH
- [Arteria](https://github.com/regueiroangel/arteria#install) for rendering
- Python 3.10+ (standard library only — no pip install)

## Quickstart

```sh
git clone https://github.com/maulanashalihin/rea-arteria
cd rea-arteria
./rea doctor

bash examples/demo/run.sh      # survey → render → verify, offline
```

The demo writes `examples/demo/work/` with two reports:

- `survey/storyboard.html` — every shot, its palette, method hint and motion
- `verify/verify.html` — the six worst frames, side by side, with SSIM

## Commands

| Command | What it does |
|---|---|
| `./rea survey VIDEO -o DIR` | Cuts (ffmpeg scene score), keyframes, dominant palette, flat-block/edge/noise features, a method hint per shot, rhythm (cuts/min, shot lengths), SHA-256 of the source |
| `./rea plan SURVEY -o DIR` | `scene.json` scaffold: one Arteria scene per shot with the reference still and the real duration, plus `plan.json` and `REBUILD.md` |
| `./rea videomd SURVEY -o DIR` | A [VIDEO.md](https://github.com/videomd/videomd) package: card, timeline, per-shot files, remake routes |
| `./rea videomd --check DIR` | Structural check of a package (the official `videomd check` remains the authority) |
| `./rea verify ORIGINAL CANDIDATE -o DIR` | Per-frame SSIM and PSNR, worst six frames, duration and fps deltas; exit 1 on fail |
| `./rea doctor` | Checks the tools it needs |

Options: `--threshold` (cut sensitivity, default 0.30), `--max-shots`,
`--width` (keyframe width), `--min-ssim` (pass floor, default 0.90),
`--survey-frames`, `--name`, `--json`.

## Method hints

`survey` measures flat 8×8 blocks, the colours needed to cover 95% of pixels,
the share of axis-aligned edges, noise and repeated frames. From those it makes
exactly three calls:

| Hint | Meaning | Route |
|---|---|---|
| `graphics` | flat fields, small palette, axis-aligned edges | draw it with Arteria |
| `still` | the picture does not change | hold one image |
| `photo` | everything else — live action, 3D, AI video | needs footage or a full-frame image |

`photo` is deliberately blunt: pixels cannot separate a filmed room from a 3D
render or an AI clip. The hint is a prior for the agent, not a verdict, and
every `photo` shot is flagged `uncertain`.

## How a pass is decided

`verify` passes when all of these hold:

- mean SSIM ≥ `--min-ssim` (default 0.90)
- `|duration delta|` ≤ 1.5 frames
- fps matches within 0.01

The threshold is a floor for the *average*, not a promise about every frame —
read `min_ssim` and the worst-frame report too.

## VIDEO.md

`rea videomd` writes format version 1: a card with `made_mix`, `confidence`,
source digest and map; a `videomd-timeline` block with one line per shot; and
one file per shot under `video/shots/`. The demo package passes the official
validator:

```sh
videomd check work/videomd      # conforms to VIDEO.md 1
```

## What it is not

- **Not pixel-exact.** Arteria renders an MP4; there is no residual or recovery
  stream. A high score means the drawing is close, not identical.
- **Not automatic reconstruction.** You author the scene; the tools measure it.
- **No tracking, mattes, mesh warping, OCR or speech recognition.**
- **Constant frame rate, Latin text, no emoji or `.otf` fonts.**

## Repository layout

```
rea                 CLI (doctor, survey, plan, videomd, verify)
rea_lib/            ffmpeg helpers, features, survey, plan, videomd, verify
examples/demo/      generated source + authored scene + run.sh
tests/run.sh        survey, verify, a rejected candidate, the scaffold, the package
SKILL.md            agent playbook
```

## Tests

```sh
bash tests/run.sh
```

Runs offline on generated media: survey finds three cuts and calls all three
shots `graphics`, the authored scene passes at SSIM 0.998, a black candidate is
rejected, the scaffold keeps the source duration, and the VIDEO.md package
conforms.

## Credits

- [Arteria](https://github.com/regueiroangel/arteria) by regueiroangel (MIT) renders the scenes.
- The workflow and the VIDEO.md package follow [rea-video](https://github.com/JuneYaooo/rea-video)
  by JuneYaooo (Apache-2.0) and the [videomd](https://github.com/videomd/videomd)
  format. The measurement code here is independent.
- `ffmpeg` is LGPL/GPL depending on the build.

## License

MIT — see `LICENSE`.
