---
name: cornea
description: Read a local video, rebuild it as an editable Arteria scene, find real footage/music/effects with blood-browser, measure the result frame by frame, and write a VIDEO.md package. Recipes only — no wrapper CLI.
---

# Cornea

One video in; a measured remake and an open analysis out. The tools are the ones
that already exist: `ffmpeg` reads and measures, [Arteria](https://github.com/regueiroangel/arteria)
draws, [blood-browser](https://github.com/context-dot-dev/blood-browser) browses,
[`videomd`](https://github.com/videomd/videomd) checks the package.

There is no `rea` command. Every step below is a command you run and read.

## Before the first browse: check the tools

blood-browser ships often. Check the release tag **before browsing**, not after a
page fails:

```sh
gh release view -R context-dot-dev/blood-browser --json tagName --jq .tagName
blood-browser --version
which -a blood-browser     # a package-manager build may shadow ~/.local/bin
```

If the tag is newer than the version you have, install the release binary
(macOS arm64 here; Linux uses `blood-browser-linux-arm64.gz` or
`blood-browser-linux-x64.gz`):

```sh
tag=$(gh release view -R context-dot-dev/blood-browser --json tagName --jq .tagName)
tmp=$(mktemp -d)
base="https://github.com/context-dot-dev/blood-browser/releases/download/$tag"
curl -fL -o "$tmp/bb.gz" "$base/blood-browser-macos-arm64.gz"
curl -fL -o "$tmp/SHA256SUMS" "$base/SHA256SUMS"
(cd "$tmp" && grep macos-arm64 SHA256SUMS | shasum -a 256 -c -)
gunzip "$tmp/bb.gz"
install -m 755 "$tmp/bb" ~/.local/bin/blood-browser
hash -r && blood-browser --version
```

The checksum must say `OK`; never run a binary that did not verify. Linux:
`sha256sum -c -`. If `which -a` still lists Homebrew first, unlink the shadowing
build (`brew unlink blood-browser`) — do not edit its symlink. A wrong version is
the first thing to check when pages do not settle or selectors find nothing.

## Use it when

- The reference is flat motion graphics: colour fields, type, bars, charts,
  maps, simple shapes, hard cuts.
- The result must stay editable (timing, colour, copy), not be a pixel copy.
- The film needs real footage, music or effects, with licences you can audit.
- You need a number that says how close the remake is, per frame.

Do not use it for live action, faces, textures, or anything that must match
compressed source pixels. Draw what the scene *is*, not what the encoder left.

## Make it or fetch it

| Asset | Rule |
|---|---|
| Graphics, charts, maps, type, UI | **Draw it** with Arteria |
| Footage, photos of real places/people | **Fetch it**, licensed. Never redraw a face |
| Music beds | **Fetch it**: bloodsynth is a sound-design instrument, not a composer |
| Sound effects, foley | **Generate** with bloodsynth when a build exists, else fetch CC0 |
| Voice | Synthesise, and disclose it. Cloning a person needs consent |
| Logos, brand marks | The real file or nothing |

Every file that enters a render gets an entry in `assets/assets.json`; the audit
below fails otherwise.

## The loop

### 1. Read the source

```sh
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,r_frame_rate,nb_frames,codec_name,pix_fmt \
  -show_entries format=duration -of default=noprint_wrappers=1 SOURCE.mp4
```

Cuts (scene score above 0.30; raise it for flashes, lower it for dissolves):

```sh
ffmpeg -hide_banner -nostats -i SOURCE.mp4 -an \
  -vf "scale=320:-2,select='gt(scene,0.3)',metadata=print:file=-" -f null - 2>&1 \
  | grep -E "pts_time|scene_score" | paste - - \
  | sed -E 's/.*pts_time:([0-9.]+).*scene_score=([0-9.]+).*/\1 \2/'
```

How much the picture moves, per shot (mean change, 0..1):

```sh
ffmpeg -hide_banner -nostats -ss START -t DUR -i SOURCE.mp4 -an \
  -vf "scale=320:-2,select='gte(scene,0)',metadata=print:file=-" -f null - 2>&1 \
  | grep -o "scene_score=[0-9.]*" | cut -d= -f2 \
  | awk '{s+=$1; n++; if ($1 > 0.001) m++} END {printf "mean %.4f, %d of %d frames change\n", s/n, m, n}'
```

A keyframe and its palette (16 sampled colours, ranked):

```sh
ffmpeg -v error -y -ss 1.60 -i SOURCE.mp4 -frames:v 1 -vf scale=640:-2 work/shot-01.png
ffmpeg -v error -ss 1.60 -i SOURCE.mp4 -frames:v 1 -vf scale=4:4 \
  -f rawvideo -pix_fmt rgb24 - | xxd -p -c 3 | sort | uniq -c | sort -rn
```

**Look at the keyframe.** The method call is yours, not a threshold's:

| What you see | Call it | Route |
|---|---|---|
| Flat fields, few colours, crisp edges, text | `code_render` | draw with Arteria |
| The frame does not change | `static_hold` | one image, held |
| Gradients, noise, skin, depth of field, camera blur | `live_action` | needs footage or a full-frame image |
| A rectangle of perfectly stable pixels inside a moving frame | screen capture | real recording, not a drawing |

### 2. Draw

Start from `templates/scene.json`. One scene per shot, `duration` exactly the
shot's, background from the sampled palette. Then:

```sh
arteria check scene.json                 # must be clean
arteria sheet scene.json -o sheet.png --count 20
arteria boxes scene.json --at 2.5        # pixel boxes when something clips
arteria render scene.json -o work/remake.mp4 --crf 18
```

`check` cannot see text-on-text collisions. The sheet can — open it.

### 3. Find real material

Browsing is blood-browser's job. `SOURCES.md` lists 54 pools with their licences
and a `mode`: `server` reads headlessly, `js` needs the interactive browser,
`account` needs a login, `local` is generated.

Wikimedia Commons (video, images, audio) renders server-side:

```sh
blood-browser eval --wait-for 'a[href*="/wiki/File:"]' \
  --script "JSON.stringify([...document.querySelectorAll('a')]\
    .map(a=>a.href).filter(h=>h.includes('/wiki/File:')).slice(0,10))" \
  "https://commons.wikimedia.org/w/index.php?search=filetype%3Avideo+jakarta+traffic&title=Special%3ASearch&ns6=1"
```

Read the licence on the file page, then take the original through the redirect:

```sh
blood-browser eval --script "JSON.stringify({t:document.title,x:(document.body.innerText||'').slice(0,3000)})" \
  "https://commons.wikimedia.org/wiki/File:NAME.webm"
curl -L -o name.webm "https://commons.wikimedia.org/wiki/Special:Redirect/file/NAME.webm"
```

Free Music Archive for beds:

```sh
blood-browser eval --script "JSON.stringify([...document.querySelectorAll('a')]\
  .map(a=>a.href).filter(h=>/\/music\/[^/]+\/[^/]+\/[^/]+\/?$/.test(h)).slice(0,10))" \
  "https://freemusicarchive.org/search?quicksearch=dark+tension"
```

Sites that build results in JavaScript (Pixabay, Freesound, Pexels) are driven
with `blood-browser agent --no-llm` (`/goto`, `/tree`, `/click`) or
`blood-browser render --url URL --actions '[{"wait_for":"selector"}]'`.

### 4. Record provenance

`assets/assets.json` is the ledger — start from `templates/assets.json`:

```json
{"file":"footage/x.mp4","kind":"footage","title":"…","author":"…",
 "license":"CC BY 4.0","source":"https://…/item","sha256":"…",
 "bytes":123,"added":"2026-01-01","shot":3,
 "probe":{"width":1920,"height":1080,"fps":30,"duration":4.5}}
```

Hash it (`shasum -a 256 FILE` on macOS, `sha256sum FILE` on Linux) and audit:

```sh
jq -e 'all(.entries[];
  (.license|length>0) and (.source|length>0) and (.sha256|length==64))' \
  assets/assets.json
```

Exit 1 means something is unattributed: fix it before rendering. CC BY entries
need an author; footage needs a `shot` so it can be routed.

### 5. Measure

```sh
ffmpeg -v error -y -i SOURCE.mp4 -i work/remake.mp4 -lavfi \
  "[1:v]scale=W:H,setsar=1[r];[0:v]setsar=1[m];[m][r]ssim=stats_file=work/ssim.log" -f null -
awk -F'All:' '{s+=$2; if(n==0||$2<min)min=$2; n++} END{printf "mean SSIM %.4f  min %.4f  frames %d\n", s/n, min, n}' work/ssim.log
sed -E 's/.*n:([0-9]+).*All:([0-9.]+).*/\2 frame \1/' work/ssim.log | sort -n | head -5
```

PSNR, when colour is the question:

```sh
ffmpeg -v error -y -i SOURCE.mp4 -i work/remake.mp4 -lavfi \
  "[1:v]scale=W:H,setsar=1[r];[0:v]setsar=1[m];[m][r]psnr=stats_file=work/psnr.log" -f null -
awk -F'psnr_avg:' '{s+=$2;n++} END{printf "mean PSNR %.2f dB\n", s/n}' work/psnr.log
```

Durations, each on its own:

```sh
ffprobe -v error -show_entries format=duration -of csv=p=0 SOURCE.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 work/remake.mp4
```

Pass when **mean SSIM ≥ 0.90**, `|duration delta| ≤ 1.5 frames`, and the worst
frames are explainable. Read `min`, not just the mean.

### 6. Package

Fill `templates/VIDEO.md`, `templates/video/timeline.md` and one
`templates/video/shots/NN.md` per shot. Then check with the official validator:

```sh
uv run --with videomd --quiet videomd check PACKAGE     # or: pipx run videomd check PACKAGE
```

## Reading the numbers

- **SSIM** is the headline. Matching flat graphics sit above 0.97; 0.90–0.95
  usually means a shape, a colour or a few frames of timing are off.
- **PSNR** punishes colour that is close but not equal. Low PSNR with high SSIM
  means "same picture, different paint" — check the palette.
- **A drifting duration is a fail** even when every frame scores well.
- **You are the classifier.** The method call is a judgement from the keyframe;
  write down what you saw so the next person can disagree.

## Limits, stated up front

- No pixel-exact recovery and no residual stream. Arteria renders an MP4; the
  best result is a close drawing, measured.
- No tracking, mattes or mesh warping; no OCR or speech recognition.
- Constant frame rate; a 29.97/23.976 source is rounded, so say so.
- Built-in Latin fonts only; no emoji, no RTL, no `.otf`.
- Browsing is only as good as the pages blood-browser can render.

## A worked example

`examples/demo` generates a three-shot flat clip and walks the whole loop with
the recipes above: cuts at 1.2s and 2.4s, palette sampled per shot, an authored
Arteria scene, then SSIM. Run `bash examples/demo/run.sh` and read what it
prints.

## Reporting

Give the shot count, the method split, mean and minimum SSIM, PSNR, the duration
delta, the worst moments with their times, and the media used with licences.
Name the shots that carry the debt. Never call a drawn approximation exact.
