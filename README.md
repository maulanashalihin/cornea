# rea-arteria

Read a video, rebuild it as an editable [Arteria](https://github.com/regueiroangel/arteria)
scene, and prove the result frame by frame. `ffmpeg` reads the source, Arteria
draws the remake, and `rea verify` prints SSIM and PSNR for every frame.

This is an original skill, not a fork. It follows the same shape as
survey → rebuild → measure, and shares no code with any other project.

```
source.mp4 ──survey──▶ shots, keyframes, palettes, motion
                          │
                     you author scene.json
                          │
                    arteria render ──▶ remake.mp4
                          │
                  rea verify ──▶ SSIM / PSNR per frame + worst-frame report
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

- `survey/storyboard.html` — every shot, its palette and motion score
- `verify/verify.html` — the six worst frames, side by side, with SSIM

## Commands

| Command | What it does |
|---|---|
| `./rea survey VIDEO -o DIR` | Cuts (ffmpeg scene score), one keyframe per shot, dominant palette, motion score, SHA-256 of the source |
| `./rea verify ORIGINAL CANDIDATE -o DIR` | Per-frame SSIM and PSNR, worst six frames, duration and fps deltas; exit code 1 when it fails |
| `./rea doctor` | Checks the tools it needs |

Options: `--threshold` (cut sensitivity, default 0.30), `--max-shots`,
`--width` (keyframe width), `--min-ssim` (pass floor, default 0.90), `--json`.

## How a pass is decided

`verify` passes when all of these hold:

- mean SSIM ≥ `--min-ssim` (default 0.90)
- `|duration delta|` ≤ 1.5 frames
- fps matches within 0.01

The threshold is a floor for the *average*, not a promise about every frame —
read `min_ssim` and the worst-frame report too.

## What it is not

- **Not pixel-exact.** Arteria renders an MP4; there is no residual or recovery
  stream. A high score means the drawing is close, not identical.
- **Not automatic reconstruction.** You author the scene; the tools measure it.
  Automatic fitting of arbitrary footage is out of scope.
- **No tracking, mattes or mesh warping.** A moving camera becomes a group
  transform; a warp becomes baked frames and loses editability.
- **Constant frame rate, Latin text, no emoji or `.otf` fonts.**

These limits are the same ones Arteria has. The skill does not hide them.

## Repository layout

```
rea                 CLI (survey, verify, doctor)
rea_lib/            ffmpeg helpers, survey, verify
examples/demo/      generated source + authored scene + run.sh
tests/run.sh        survey, render+verify, and a negative case
SKILL.md            agent playbook
```

## Tests

```sh
bash tests/run.sh
```

Runs offline on generated media: survey finds three cuts, the authored scene
passes, and a black candidate is rejected.

## License

MIT — see `LICENSE`. Arteria is MIT by regueiroangel; ffmpeg is LGPL/GPL
depending on the build.
