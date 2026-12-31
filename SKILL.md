---
name: rea-arteria
description: Read a local video, rebuild it as an editable Arteria motion-graphics scene, find footage/music/effects with blood-browser, measure the result frame by frame, and hand the analysis on as a VIDEO.md package.
---

# rea-arteria

One video in; a survey, a scene scaffold, licensed media, a measured MP4 and an
open analysis package out. `ffmpeg` reads the source, [Arteria](https://github.com/regueiroangel/arteria)
draws the remake, `blood-browser` finds real media where media is needed, and
`rea verify` reports SSIM and PSNR for every frame.

Original skill. It borrows the *shape* of rea-video's decompose loop and writes
the open VIDEO.md format; the measurements are implemented here.

## Use it when

- A reference clip is flat motion graphics: colour fields, type, bars, charts,
  maps, simple shapes, hard cuts.
- The deliverable must stay editable (timing, colours, copy), not pixels.
- The film needs real footage, music or effects, with licences that can be
  audited later.
- You need a number that says how close the remake is, per frame.

## Make it or fetch it

| Asset | Rule |
|---|---|
| Graphics, charts, maps, type, UI | **Draw it** with Arteria. Data and typography are ours to build |
| Footage, photos of real places/people | **Fetch it**, licensed. Never redraw a face with vector shapes |
| Music beds | **Fetch it**: bloodsynth is a sound-design instrument, not a composer |
| Sound effects, foley | **Generate** with bloodsynth when a build exists, else fetch CC0 |
| Voice | Synthesise, and disclose it. Cloning a person needs consent |
| Logos, brand marks | The real file or nothing |

Every file that enters a render is recorded with a licence and a source, or
`rea asset check` fails. No unlicensed grabs, ever.

## The loop

1. **Survey.** `./rea survey VIDEO -o work`. Read `survey.json`, open
   `storyboard.html`. Per shot: times, keyframe, palette, motion, flat-block and
   edge features, a **method hint** (`graphics` / `still` / `photo`), plus rhythm
   (cuts per minute, median shot, pace). Cuts are proposals — check both sides.

2. **Scaffold.** `./rea plan work -o plan`. `plan/scene.json` holds one Arteria
   scene per shot with the reference still and the real duration; render it once
   to prove the timeline. `plan/REBUILD.md` lists the order of work.

3. **Find what must be real.** For every `photo` shot decide: footage, still,
   or change the shot. Browsing is **blood-browser's job** — `rea` only records
   what you bring back.

   **Wikimedia Commons** (video, images, audio) renders server-side:

   ```sh
   blood-browser eval --wait-for 'a[href*="/wiki/File:"]' \
     --script "JSON.stringify([...document.querySelectorAll('a')]\
       .map(a=>a.href).filter(h=>h.includes('/wiki/File:')).slice(0,10))" \
     "https://commons.wikimedia.org/w/index.php?search=filetype%3Avideo+jakarta+traffic&title=Special%3ASearch&ns6=1"
   ```

   Commons sometimes returns `[]` while the page is still settling: run it again,
   or open the page with `render` and look.

   Read the licence off the file page, then take the original through the
   server-side redirect (works for `.webm`, `.ogv`, `.ogg`, images):

   ```sh
   blood-browser eval --script "JSON.stringify({t:document.title,x:(document.body.innerText||'').slice(0,3000)})" \
     "https://commons.wikimedia.org/wiki/File:NAME.webm"
   curl -L -o name.webm "https://commons.wikimedia.org/wiki/Special:Redirect/file/NAME.webm"
   ```

   **Free Music Archive** for beds:

   ```sh
   blood-browser eval --script "JSON.stringify([...document.querySelectorAll('a')]\
     .map(a=>a.href).filter(h=>/\/music\/[^/]+\/[^/]+\/[^/]+\/?$/.test(h)).slice(0,10))" \
     "https://freemusicarchive.org/search?quicksearch=dark+tension"
   ```

   `Pixabay`, `Freesound` and `Pexels` build their results in JavaScript. Drive
   them with the interactive browser, then record the file you got:

   ```sh
   blood-browser agent --no-llm        # /goto URL · /tree · /click · /fill
   blood-browser render --url URL --actions '[{"wait_for":"selector"}]'
   ```

   Run `./rea asset sources --type footage|image|music|sfx` for the full
   catalogue — 54 pools, each with its licence and a `mode`:

   | mode | how blood-browser gets at it |
   |---|---|
   | `server` | results render server-side: `eval`/`links` read them headlessly |
   | `js` | results need JavaScript: `agent --no-llm` or `render --actions` |
   | `account` | a login or paid tier gates the download |
   | `local` | nothing to browse; generated here |

   Pools behind an account (Freesound full downloads, Uppbeat free tier) are out
   of scope unless the user signs in: use the public preview or another pool.

   **Record every file before it touches a scene:**

   ```sh
   ./rea asset add FILE --kind footage --license "CC BY 4.0" --author "NAME" \
       --source "PAGE URL" --shot 3 -o assets
   ./rea asset fetch DIRECT_URL --kind music --license "CC0 1.0" --source "PAGE URL" -o assets
   ./rea asset check -o assets        # fails without a licence, a source or a file
   ```

4. **Design system, then draw.** One canvas and fps; one palette per shot (from
   `plan.json`, not from memory); one type scale. Replace stills with drawn
   layers shot by shot. Keyframe times are seconds from the shot's own zero.

5. **Look before rendering.** `arteria check` clean, then `arteria sheet` and
   open it; `arteria boxes` when something is clipped. `check` cannot see
   text-on-text collisions; the sheet can.

6. **Render.** `arteria render scene.json -o work/remake.mp4 --crf 18`.

7. **Verify.** `./rea verify SOURCE work/remake.mp4 -o work/verify --min-ssim 0.90`.
   Exit 0 is a pass. Read `mean_ssim`, `min_ssim`, `worst[]`; `verify.html` shows
   the six worst frames side by side.

8. **Hand it on.** `./rea videomd work -o pkg --name my-video --assets assets`
   writes the VIDEO.md package, including `video/material.md` with every file,
   its licence and origin. Check with `./rea videomd --check pkg`; `videomd
   check pkg` remains the authority.

## Commands

| Command | Does |
|---|---|
| `./rea doctor` | ffmpeg, ffprobe, arteria, curl, blood-browser |
| `./rea survey VIDEO -o DIR [--threshold 0.3] [--max-shots 40] [--width 480]` | cuts, keyframes, palette, features, method hint, rhythm |
| `./rea plan SURVEY -o DIR [--survey-frames]` | `scene.json` scaffold, `plan.json`, `REBUILD.md` |
| `blood-browser eval/render/agent` | **browse and fetch media** (recipes above) |
| `./rea asset fetch URL --kind ... --license ... --source ... [--author] [--shot N]` | download a direct URL and record it |
| `./rea asset add FILE ...` | record a file you already have |
| `./rea asset list\|check\|sources` | ledger, audit, pool list with licences |
| `./rea videomd SURVEY -o DIR [--assets DIR]` | VIDEO.md 1 package |
| `./rea verify ORIGINAL CANDIDATE -o DIR [--min-ssim 0.90]` | per-frame SSIM/PSNR, worst frames; exit 1 on fail |

## Reading the numbers

- **SSIM** is the headline. Matching flat graphics sit above 0.97; 0.90–0.95
  usually means a shape, a colour, or a few frames of timing are off.
- **PSNR** punishes colour that is close but not equal. Low PSNR with high SSIM
  means "same picture, different paint" — check the palette.
- **duration_delta** must be within one frame. A remake that drifts is wrong even
  if every frame scores well.
- **Method hints are priors.** `photo` covers live action, 3D and AI video alike
  and is always flagged; `graphics` can still contain a pasted photograph.

## Limits, stated up front

- No pixel-exact recovery, no residual stream. The best possible result is a
  close drawing, measured.
- No tracking, mattes or mesh warping; no OCR or speech recognition.
- Constant frame rate only; a 29.97/23.976 source is rounded in the scaffold.
- Built-in Latin fonts only; no emoji, no RTL, no `.otf`.
- Browsing is blood-browser's job, and only as good as the pages it can render.
  Server-rendered pools (Commons, FMA) work headlessly; JS-only catalogues need
  the interactive browser, and the licence is always read on the item page.

## A worked example

`examples/demo` generates a three-shot flat clip, renders an authored Arteria
scene, and verifies it: 135 frames, mean SSIM 0.9984, PSNR 41.3 dB. The scaffold
from `rea plan` verifies at 0.9807 — enough to prove timing, not to pass as the
remake. `bash examples/demo/run.sh` runs the whole chain offline.

## Reporting

Give the shot count, the method split, mean and minimum SSIM, PSNR, the duration
delta, the worst moments with their times, and the media used with licences.
Name the shots that carry the debt and what would fix them. Never call a drawn
approximation exact.
