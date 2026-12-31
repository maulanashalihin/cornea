# Changelog

## 0.4.0 — 2026-12-31

Browsing is blood-browser's job, full stop.

- **Removed** `rea asset search` and `rea asset resolve`. They wrapped
  blood-browser in a three-site shortcut and hid the parts that matter: waiting
  for JavaScript, clicking through to the file, reading the licence on the item
  page.
- `SKILL.md` and `README.md` now carry copy-paste blood-browser recipes for
  Wikimedia Commons (headless, server-rendered), Free Music Archive (search) and
  the JS catalogues (Pixabay, Freesound, Pexels) through `agent --no-llm` or
  `render --actions`.
- `rea asset` keeps only what a browser cannot do: `fetch`, `add`, `list`,
  `check`, `sources` — licence, source, author, SHA-256, probe, audit.

## 0.3.0 — 2026-12-31

Added the media half of the workflow, using blood-browser instead of provider
APIs.

- **`rea asset search`** — searches licensed media through `blood-browser` on
  pages that render server-side (Wikimedia Commons for video, images and audio;
  Free Music Archive for music). No API keys, no provider endpoints.
- **`rea asset resolve`** — reads a result page for direct media URLs (including
  Commons' `Special:Redirect/file` route) and guesses the licence from the page
  text.
- **`rea asset fetch` / `add` / `list` / `check` / `sources`** — an asset ledger:
  licence, source, author, SHA-256, probe data. A file without a licence or a
  source is refused, and CC BY entries need an author credit.
- **`rea videomd --assets`** — writes `video/material.md` and a `material~` field
  per shot, so licences travel with the analysis.
- `rea doctor` now reports curl and blood-browser.
- Tests cover the ledger, the refusal, and material reaching VIDEO.md.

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
