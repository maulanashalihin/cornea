# Changelog

## 0.2.0 — 2026-12-31

Read the decomposition ideas in
[rea-video](https://github.com/JuneYaooo/rea-video) (Apache-2.0) and the
[VIDEO.md](https://github.com/videomd/videomd) format, then rebuilt the useful
parts here from scratch.

- **Method hint per shot** (`graphics` / `still` / `photo`) from flat 8×8 blocks,
  colours needed for 95% of pixels, axis-aligned edge share, noise and repeated
  frames. `photo` is flagged uncertain: pixels cannot separate live action, 3D
  and AI video.
- **Rhythm**: cuts, cuts per minute, median/shortest/longest shot, pace label.
- **`rea plan`**: Arteria `scene.json` scaffold — one scene per shot, reference
  still held for the real duration, sampled background — plus `plan.json` and
  `REBUILD.md`.
- **`rea videomd`**: writes a VIDEO.md 1 package (card with `made_mix`,
  `confidence`, source digest and map; timeline; per-shot files; remake routes).
  `--check` validates the structural subset; the demo package passes the
  official `videomd check`.
- Survey schema bumped to `rea-arteria.survey.2`; `storyboard.html` shows the
  method hint and rhythm.
- Tests extended: method calls, scaffold timing, package conformance.

## 0.1.0 — 2026-12-31

- `rea survey` (cuts, keyframes, palette, motion, storyboard), `rea verify`
  (per-frame SSIM/PSNR, worst frames, exit code), `rea doctor`.
- Offline demo and a negative test.
