---
name: rea-arteria
description: Read a local video, rebuild it as an editable Arteria motion-graphics scene, measure the result frame by frame, and hand the analysis on as a VIDEO.md package. Use for reference breakdowns, shot-accurate remakes, and honest comparisons.
---

# rea-arteria

One video in; a survey, a scene scaffold, an open analysis package and a
measured MP4 out. `ffmpeg` reads the source, [Arteria](https://github.com/regueiroangel/arteria)
draws the remake, `rea verify` reports SSIM and PSNR for every frame so nobody
has to take your word for it.

This is an original skill. It borrows the *shape* of rea-video's decompose loop
and writes the open VIDEO.md format; the measurements are implemented here.

## Use it when

- A reference clip is flat motion graphics: colour fields, type, bars, charts,
  maps, simple shapes, hard cuts.
- The deliverable must stay editable (timing, colours, copy), not pixels.
- You need a number that says how close the remake is, per frame.
- An analysis has to travel: VIDEO.md is readable by other agents and tools.

Do not use it for live action, faces, textures or anything that must match
compressed source pixels. Draw what the scene *is*, not what the encoder left.

## The loop

1. **Survey.**

   ```sh
   ./rea survey VIDEO -o work
   ```

   Read `survey.json` and open `storyboard.html`. You get per shot: times,
   keyframe, palette, motion, flat-block/edge/noise features, a **method hint**
   (`graphics` / `still` / `photo`), plus the whole clip's rhythm (cuts per
   minute, median shot length, pace). Cuts are proposals, not truth: check both
   sides of every boundary.

2. **Scaffold.**

   ```sh
   ./rea plan work -o plan
   ```

   `plan/scene.json` is one Arteria scene per shot: the reference still held for
   the shot's real duration, on the sampled background. Render it once to prove
   the timeline before you draw anything. `plan/REBUILD.md` lists the order of
   work and which shots need footage instead of drawing.

3. **Fix a design system before any layer.** One canvas and fps from the
   survey; one palette per shot (values in `plan.json`, do not eyeball them);
   one type scale. Reuse values.

4. **Draw, shot by shot.** Replace the still with rect/path/text layers. Match
   shot durations first, then geometry, then motion. Keyframe times are seconds
   from the shot's own zero.

5. **Look before rendering.** `arteria check scene.json` clean, then
   `arteria sheet scene.json -o sheet.png --count 20` and open it. `arteria
   boxes scene.json --at T` when something is clipped. `check` cannot see
   text-on-text collisions; the sheet can.

6. **Render.** `arteria render scene.json -o work/remake.mp4 --crf 18`.

7. **Verify.** `./rea verify SOURCE work/remake.mp4 -o work/verify --min-ssim 0.90`.
   Exit 0 is a pass. Read `mean_ssim`, `min_ssim`, `worst[]`; `verify.html` puts
   the six worst frames side by side.

8. **Hand it on.** `./rea videomd work -o pkg --name my-video` writes the
   VIDEO.md package (card, timeline, per-shot files, remake routes). Check it
   with `./rea videomd --check pkg` and, when installed, `videomd check pkg`.

## Commands

| Command | Does |
|---|---|
| `./rea doctor` | ffmpeg, ffprobe, arteria on PATH |
| `./rea survey VIDEO -o DIR [--threshold 0.3] [--max-shots 40] [--width 480]` | cuts, keyframes, palette, features, method hint, rhythm, `storyboard.html` |
| `./rea plan SURVEY -o DIR [--survey-frames]` | `scene.json` scaffold, `plan.json`, `REBUILD.md` |
| `./rea videomd SURVEY -o DIR [--name N]` | VIDEO.md 1 package |
| `./rea videomd --check DIR` | structural check of a package |
| `./rea verify ORIGINAL CANDIDATE -o DIR [--min-ssim 0.90]` | per-frame SSIM/PSNR, worst frames, `verify.html`; exit 1 on fail |

All read commands accept `--json`.

## Reading the numbers

- **SSIM** is the headline. Matching flat graphics sit above 0.97; 0.90–0.95
  usually means a shape, a colour, or a few frames of timing are off. Text and
  thin lines cost most.
- **PSNR** punishes colour that is close but not equal. Low PSNR with high SSIM
  means "same picture, different paint" — check the palette.
- **duration_delta** must be within one frame. A remake that drifts is wrong
  even if every frame scores well.
- **Method hints are priors.** `photo` covers live action, 3D and AI video
  alike and is always flagged; `graphics` can still contain a photograph pasted
  in. Look before routing.

## Limits, stated up front

- No pixel-exact recovery, no residual stream. Arteria outputs an MP4; the best
  possible result is a close drawing, measured.
- No tracking, mattes or mesh warping. A moving camera becomes a group
  transform; a warp becomes baked frames and loses editability.
- Constant frame rate only; a 29.97/23.976 source is rounded in the scaffold —
  say so in the report.
- Built-in Latin fonts only; no emoji, no RTL, no `.otf`.
- No OCR, no speech recognition, no audio synthesis. Mix existing audio with
  `ffmpeg` after the render.

## A worked example

`examples/demo` generates a three-shot flat clip, renders an authored Arteria
scene, and verifies it: 135 frames, mean SSIM 0.9984, PSNR 41.3 dB. The scaffold
from `rea plan` verifies at 0.9807 — good enough to prove timing, not to pass as
the remake. `bash examples/demo/run.sh` runs the whole chain.

## Reporting

Give the shot count, the method split, mean and minimum SSIM, PSNR, the duration
delta, and the worst moments with their times. Name the shots that carry the
debt and what would fix them (a colour, a font weight, a timing). Never call a
drawn approximation exact.
