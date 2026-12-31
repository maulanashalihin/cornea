---
name: rea-arteria
description: Read a local video, rebuild it as an editable Arteria motion-graphics scene, and measure the result frame by frame. Use for reference breakdowns, shot-accurate remakes, and honest side-by-side comparisons.
---

# rea-arteria

One video in, one scene file out, one measured MP4 back. The source is read with
`ffmpeg`; the remake is drawn by [Arteria](https://github.com/regueiroangel/arteria)
from a `scene.json` you author; `rea verify` reports SSIM and PSNR for every frame
so nobody has to take your word for it.

This is an original skill, not a port: it borrows the shape of the
survey → rebuild → measure loop, not any code.

## Use it when

- A reference clip is flat motion graphics: colour fields, type, bars, charts,
  maps, simple shapes, hard cuts.
- The deliverable must be editable later (timing, colours, copy) rather than a
  pixel copy.
- You need a number that says how close the remake is, per frame.

Do not use it for live action, faces, textures, particles filmed in camera, or
anything that must match compressed source pixels exactly. Draw what the scene
*is*, not what the encoder left behind.

## The loop

1. **Survey.** ` ./rea survey VIDEO -o work` gives you `survey.json`,
   `keyframes/`, and `storyboard.html`. Read the shot list, then open the
   storyboard. Cuts are proposals, not truth: check the two frames either side of
   every boundary before you trust it.

2. **Fix a design system before any layer.** One canvas size and fps from the
   survey, one palette per shot, one type scale. Reuse values; do not invent a
   new colour per scene. The survey's `palette` entries are ranked by area share.

3. **Author `scene.json`** for Arteria, one scene per shot. Match shot durations
   first, then geometry, then motion. Time every keyframe from the shot's own
   zero. Keep the source's pacing: a bar that arrives at 0.8 s must arrive at
   0.8 s.

4. **Look before rendering.** `arteria check scene.json` must be clean, then
   `arteria sheet scene.json -o sheet.png --count 20` and open it. Use
   `arteria boxes scene.json --at T` when a box is clipped or two layers collide.
   `check` cannot see text-on-text collisions; the sheet can.

5. **Render.** `arteria render scene.json -o work/remake.mp4 --crf 18`.

6. **Verify.** `./rea verify SOURCE work/remake.mp4 -o work/verify --min-ssim 0.90`.
   Exit 0 is a pass. Read `verify.json`: `mean_ssim`, `min_ssim`, `worst[]`.
   `verify.html` puts the six worst frames side by side.

7. **Report what is true.** Quote the numbers from `verify.json`. Say which
   shots carry the error. Never call a drawn approximation "exact"; the only
   exact thing here is the measurement.

## Commands

| Command | Does |
|---|---|
| `./rea doctor` | ffmpeg, ffprobe, arteria on PATH |
| `./rea survey VIDEO -o DIR [--threshold 0.3] [--max-shots 40] [--width 480]` | cuts, keyframes, palette, motion, `storyboard.html` |
| `./rea verify ORIGINAL CANDIDATE -o DIR [--min-ssim 0.90]` | per-frame SSIM/PSNR, worst frames, `verify.html`; exit 1 on fail |
| `arteria check/sheet/boxes/render` | validate, contact sheet, pixel boxes, MP4 |

Both `rea` commands accept `--json` for the full document.

## How the numbers behave

- **SSIM** is the headline. Flat graphics with matching geometry sit above 0.97;
  0.90–0.95 usually means a shape, colour or a few frames of timing are off.
  Text and thin lines cost the most.
- **PSNR** punishes colour that is close but not equal. Low PSNR with high SSIM
  means "same picture, slightly different paint" — check the palette.
- **duration_delta** must be within one frame. A remake that drifts is wrong even
  if every frame scores well.
- Compare like with like: same canvas, same fps, same duration. `verify` rescales
  the candidate to the source's size, but it cannot invent missing frames.

## Limits, stated up front

- No pixel-exact recovery, no residual/detail stream. Arteria outputs an MP4, so
  the best possible result is a close drawing, measured.
- No tracking, mattes or mesh warping. A moving camera becomes a group
  transform, a puppet-warp becomes baked frames — and both lose editability.
- Constant frame rate only. Variable-rate sources are compared after `verify`
  normalises the candidate, but do not expect frame-exact timing.
- Built-in Latin fonts only; no emoji, no RTL, no `.otf`.
- Audio is not synthesised. Mix existing files with `ffmpeg` after the render.

## A worked example

`examples/demo` generates a three-shot flat clip, renders an authored Arteria
scene, and verifies it: 135 frames, mean SSIM 0.9984, PSNR 41.3 dB. Run
`bash examples/demo/run.sh` and open the two HTML reports it writes.

## Reporting

Give the shot count, the mean and minimum SSIM, the PSNR, the duration delta,
and the worst moments with their times. Name the shots that carry the debt and
what would fix them (a colour, a font weight, a timing). A remake nobody can
argue with is one with numbers attached.
