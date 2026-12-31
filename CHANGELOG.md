# Changelog

## 1.4.0 — 2026-12-31

- **INSTALL.md**: a vendor-neutral install guide. Cornea is a folder of Markdown
  and shell recipes, not a CLI or an SDK; any agent that can read files and run
  commands can use it.
- Requirements and check commands (ffmpeg, Arteria, blood-browser, jq, optional
  videomd), plus the blood-browser version rule.
- Wiring patterns for skills directories (OpenCode, Claude Code), project-local
  `.claude/skills`, instruction-file agents (AGENTS.md / CLAUDE.md / Cursor
  rules), and one-off use.
- Verify, update, uninstall, and the three things "installed" actually means.
- README now has an Install section; SKILL.md points at INSTALL.md.

## 1.3.1 — 2026-12-31

- **No house style.** SKILL.md now says the visual system comes from the
  reference or the brief. The paper/duotone system is one example, not a default;
  a flat reference can stay flat.
- Photo plates are conditional ("only when the shot needs real material"), not a
  requirement.
- `LESSONS.md` is marked as a case study with a scope note; its collision, timing,
  mux and provenance rules still apply to every job.
- Removed the last `rea` naming remnant: "there is no wrapper CLI".

## 1.3.0 — 2026-12-31

Field notes from a real 3:25, 18-scene rebuild: same narration, new visual
system, seven licensed photo plates.

- **Two contracts.** A remake is scored with SSIM; a redesign is not. SKILL.md
  now says which proof belongs to which job, and reporting names the contract.
- **Photo plates are first-class.** Plan one real visual per major beat before
  sizing type; read the file page (watermark, no-FoP, licence), crop, duotone,
  and hash the rendered derivative.
- **Duotone recipe** (ink-on-paper via `format=gray,eq,lutrgb`) and the rule that
  plate borders start with the image.
- **QA `check` cannot do:** text-on-text / text-on-image collisions, transitions
  at +0.06s, phone-width legibility, `blackdetect`, cut mapping.
- **Audio-preservation mux:** trim picture in its own pass, then copy both
  streams; never `-frames:v` or `-shortest` on the mux, and prove it with MD5.
- `LESSONS.md`: contracts, plate cropping, typography metrics, timing, contact
  sheet traps, provenance, delivery checklist.
- Verified on the rebuild: 0 warnings, 6,146 picture frames / 204.97s audio,
  audio MD5 and loudness unchanged.

## 1.2.0 — 2026-12-31

- **Tool versions are part of the recipe.** SKILL.md now opens with a
  blood-browser check: read the latest release tag, compare it with
  `blood-browser --version`, verify `SHA256SUMS`, install to `~/.local/bin`, and
  unlink a package-manager build that shadows it.
- Repository link follows the move to `context-dot-dev/blood-browser`.
- Verified against v0.1.14 (`blood-browser-macos-arm64.gz`, checksum OK).

## 1.1.0 — 2026-12-31

- **Renamed to Cornea.** `rea` was a bad brand: generic, easy to confuse with a
  coding command, and tied to a project that is not ours. The skill is now
  `cornea`, the repository `cornea`.
- No functional change: the recipes, `SOURCES.md`, templates and demo are the
  same; only names moved (`cornea.assets.1`, generator `cornea`).

## 1.0.0 — 2026-12-31

The skill is the product now: **recipes, not a CLI**.

- **Removed** `rea` and `rea_lib`. Survey, plan, verify, videomd and the asset
  ledger are now commands in `SKILL.md` you run directly with `ffmpeg`,
  `arteria`, `blood-browser`, `jq` and the official `videomd` validator.
- `SOURCES.md` carries the 54-pool catalogue (19 footage, 13 image, 12 music,
  8 effects, 2 voice) with licences and modes (`server`, `js`, `account`,
  `local`).
- `templates/` holds `scene.json`, `assets.json`, the VIDEO.md card, timeline and
  a shot file.
- `examples/demo/run.sh` walks the whole loop with the same recipes: cuts at
  1.2s and 2.4s, palettes, render, mean SSIM 0.9984, PSNR 41.31 dB, equal
  durations.
- The method call is now a judgement from the keyframe (a table in SKILL.md),
  not a threshold in code.

### Earlier


## 0.5.0 — 2026-12-31

- Source catalogue grown from 9 to **54 pools**: 19 footage, 13 image, 12 music,
  8 effects, 2 voice — Wikimedia Commons, Internet Archive, Prelinger, NASA,
  ESA, USGS, DVIDS, US National Archives, Library of Congress, Pexels, Pixabay,
  Coverr, Mixkit, Videvo, Mazwai, Vidsplay, Life of Vids, Vimeo CC, NOAA,
  Unsplash, Rawpixel, StockSnap, Burst, Kaboompics, Life of Pix, FMA, Musopen,
  Incompetech, Chosic, ccMixter, Jamendo, Bensound, Purple Planet, Uppbeat,
  YouTube Audio Library, Openverse, Freesound, Zapsplat, BBC, bloodsynth.
- Every pool now carries a `mode`: `server` (headless), `js` (interactive
  browser), `account` (login or paid tier), `local` (generated).
- `rea asset sources` prints the mode and the licence for each pool.
- Tests assert the catalogue shape and that footage has at least 15 pools.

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
