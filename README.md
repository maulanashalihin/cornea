# Cornea

Read a video, remake or redesign it as an editable [Arteria](https://github.com/regueiroangel/arteria)
scene, find real footage/music/effects with [blood-browser](https://github.com/context-dot-dev/blood-browser),
and measure the result frame by frame.

**Recipes only.** There is no wrapper CLI: `ffmpeg` reads and measures, Arteria
draws, blood-browser browses, [`videomd`](https://github.com/videomd/videomd)
checks the analysis package. Every step is a command in `SKILL.md` you can run
and read.

```
SKILL.md      the loop: read → draw → fetch → record → measure → package
SOURCES.md    54 media pools with licences and how to reach each one
LESSONS.md    case study from a real rebuild + delivery checklist
INSTALL.md    wire it into any agent: requirements, symlink, verify, update
templates/    scene.json, assets.json, VIDEO.md, timeline and shot files
examples/demo generates a clip and walks the whole loop
```

## Install

Cornea is a folder, not a binary. Any agent that can read files and run shell
commands can use it.

```sh
git clone https://github.com/maulanashalihin/cornea.git
cd cornea
bash examples/demo/run.sh     # proves ffmpeg + arteria are wired
```

Point the agent at `SKILL.md` — symlink it into its skills directory, or
reference the path from `AGENTS.md`/`CLAUDE.md`. Requirements, the agent matrix,
update and uninstall are in [INSTALL.md](INSTALL.md).

## Two contracts

A **remake** is measured against the reference: SSIM, PSNR, duration. A
**redesign** keeps the script and timing but replaces the visual system; SSIM is
not a score there — scene durations, cut times, audio (if preserved), legibility
and provenance are. Write the contract first; `LESSONS.md` has the traps and the
delivery checklist.

## What it does, in five commands

```sh
# 1. read the source: size, fps, cuts, colours
ffprobe -v error -show_entries format=duration -of csv=p=0 source.mp4

# 2. find the cuts
ffmpeg -hide_banner -nostats -i source.mp4 -an \
  -vf "scale=320:-2,select='gt(scene,0.3)',metadata=print:file=-" -f null - 2>&1 \
  | grep -E "pts_time|scene_score" | paste - - \
  | sed -E 's/.*pts_time:([0-9.]+).*scene_score=([0-9.]+).*/\1 \2/'

# 3. sample a keyframe and its palette
ffmpeg -v error -y -ss 1.6 -i source.mp4 -frames:v 1 shot-01.png
ffmpeg -v error -ss 1.6 -i source.mp4 -frames:v 1 -vf scale=4:4 \
  -f rawvideo -pix_fmt rgb24 - | xxd -p -c 3 | sort | uniq -c | sort -rn

# 4. draw it
arteria check scene.json && arteria render scene.json -o remake.mp4 --crf 18

# 5. measure it
ffmpeg -v error -y -i source.mp4 -i remake.mp4 -lavfi \
  "[1:v]scale=W:H,setsar=1[r];[0:v]setsar=1[m];[m][r]ssim=stats_file=ssim.log" -f null -
awk -F'All:' '{s+=$2;n++} END{printf "mean SSIM %.4f\n", s/n}' ssim.log
```

For a **redesign**, stop before the SSIM step: the read/draw commands are the
same, but the proof is scene durations, cut times, audio (if kept) and
legibility. Full details, including the worst-frame pass and the provenance
audit, are in `SKILL.md`.

## Before you browse

blood-browser releases often. Check the tag and the version on PATH first:

```sh
gh release view -R context-dot-dev/blood-browser --json tagName --jq .tagName
blood-browser --version
which -a blood-browser
```

If the tag is newer, download `blood-browser-macos-arm64.gz` (or
`linux-arm64` / `linux-x64`) from the release, verify it against `SHA256SUMS`,
and install it to `~/.local/bin`. The full commands, including the shadowing
check, are at the top of [`SKILL.md`](SKILL.md).

## Demo

```sh
bash examples/demo/run.sh
```

Generates a three-shot flat clip, finds its cuts (1.2s, 2.4s), samples palettes,
renders the authored Arteria scene, then prints mean/min SSIM, worst frames,
PSNR and both durations. Needs `ffmpeg`, `arteria` and bash.

## Media

`SOURCES.md` lists 54 pools — 19 footage, 13 image, 12 music, 8 effects, 2 voice
— each with the licence to record and a `mode`: `server` (read headlessly with
`blood-browser eval`), `js` (drive with `agent --no-llm` or `render --actions`),
`account` (login or paid tier), `local` (generated, e.g. bloodsynth).

Nothing enters a render unattributed. `assets/assets.json` keeps licence, source,
author and SHA-256 per file, and this must pass:

```sh
jq -e 'all(.entries[]; (.license|length>0) and (.source|length>0) and (.sha256|length==64))' \
  assets/assets.json
```

## Analysis package

`templates/` holds the VIDEO.md card, the timeline and a shot file; fill them and
check with the official validator:

```sh
uv run --with videomd --quiet videomd check PACKAGE
```

## What it is not

- Not pixel-exact: Arteria renders an MP4, so a high SSIM means "close", never
  "identical".
- Not automatic: you read the keyframes and author the scene.
- No tracking, mattes, OCR or speech recognition; constant frame rate; Latin
  fonts only.

## Credits

- [Arteria](https://github.com/regueiroangel/arteria) (MIT) draws.
- The workflow follows [rea-video](https://github.com/JuneYaooo/rea-video)
  (Apache-2.0); the [VIDEO.md](https://github.com/videomd/videomd) format is an
  open spec. No code is copied.
- Browsing runs on [blood-browser](https://github.com/context-dot-dev/blood-browser).

## License

MIT — see `LICENSE`.
