# Lessons from a real rebuild

Written after rebuilding a 3:25, 18-scene episode with Cornea: same narration and
same audio, a completely new visual system, and seven licensed photo plates.
These are the things that cost time or nearly shipped broken. They are rules, not
a diary.

**Scope.** This is a case study, not a required workflow. Use it for a full
editorial rebuild; a 15-second flat remake needs almost none of it. The rules for
collisions, timing, muxing and provenance apply everywhere. The paper, photo and
duotone choices are one example of a visual system, not Cornea's house style.

## 1. Write the contract before you draw

A Cornea job is one of two things:

| Job | What "done" means | How you prove it |
|---|---|---|
| **Remake** | the reference is the target | SSIM/PSNR, duration, worst frames |
| **Redesign** | same script and timing, new visual system | scene durations, cut list, audio (if kept), legibility, provenance |

A low SSIM in a redesign is not a failure — it is the point. Reporting it as a
quality number is a category error. Say which contract you are running before the
first frame.

If the audio is fixed, **stream-copy it**. Do not remix "just in case": a remix
changes the waveform, the loudness, and the sync. Prove the copy with MD5, not by
listening.

## 2. Keep the clock, change the picture

When the brief is "new visuals, same voice":

- Copy scene durations from the previous `scene.json`; do not recompute them.
- Reuse the same word-timing helper and the same cue words.
- Leave the anticipation lead alone. If graphics land 0.28s before the word,
  that is a decision, not a bug to fix.
- Reuse the old SFX/music cues. New graphics on the same words keep the hits
  landing on the same beats.

Sync is then free: identical durations + identical audio = identical timeline.
Only the drawing changed.

## 3. Preserve audio without truncating it

The safe sequence is two passes. Trim the picture first, then mux:

```sh
# 1. picture only — no audio stream in this file
ffmpeg -i picture.mp4 -map 0:v:0 -c copy -frames:v 6146 picture-trim.mp4

# 2. mux; copy both streams, no -shortest, no -frames
ffmpeg -i picture-trim.mp4 -i master.mp4 \
  -map 0:v:0 -map 1:a:0 -c copy -movflags +faststart out.mp4

# 3. prove the audio is untouched
ffmpeg -v error -i master.mp4 -map 0:a:0 -c copy -f md5 -
ffmpeg -v error -i out.mp4    -map 0:a:0 -c copy -f md5 -
```

**Never put `-frames:v` or `-shortest` on the mux.** With stream copy, the muxer
stops writing at the video cut and truncates the interleaved audio, so the MD5
changes even though you never touched the audio filter graph. This happened; the
first mux looked fine and failed the hash.

`-shortest` is fine for a rough cut, not for a delivery where audio is the
contract. If the video is one frame longer than the audio, trim the picture, not
the sound.

## 4. Real material changes the layout

A paper-and-type system without photographs is still a slide deck. Plan the real
visual **before** sizing the type:

- full-bleed cover (title)
- wide banner (a factory, a port)
- portrait inset (a jetty, a person at work)
- split (photo left, number right)
- small inset (a map plus a patrol photo)

Seven plates across eighteen scenes were enough to carry every data-heavy beat.
One real visual per major beat; the rest can be type, maps and charts.

**Check the subject at the final crop, not in the thumbnail.** A jetty photo
cropped to water reads as a lake. A wide industrial park cropped to buildings
loses the cranes that make it a port. Render the frame and look.

**Crop camera watermarks out before duotone.** A phone stamp in the corner
survives every colour treatment and looks like a mistake. Crop and re-check.

**Read the file page, not the search snippet.** Commons hosts images with a
"no freedom of panorama" warning; the licence line is not enough. Prefer public
domain or CC BY. CC BY-SA is usable when the adaptation is disclosed: crop and
duotone are adaptations, so the plate stays BY-SA, the author is credited, and
the licence is named on screen and in the ledger.

## 5. Duotone is the glue

Heterogeneous sources — phone photos, a government aerial, a navy shot, a lab
photo — only look like one film after a common treatment. Map shadows to ink and
highlights to paper:

```sh
ffmpeg -i in.jpg -vf "\
crop=W:H:X:Y,scale=1920:1080,format=gray,\
eq=contrast=1.10:brightness=-0.01:gamma=1.0,\
lutrgb=r='val*(233-25)/255+25':g='val*(225-21)/255+21':b='val*(208-16)/255+16'" \
  -q:v 3 out.jpg
```

- `233/225/208` is the paper; `25/21/16` is the ink. Change both ends, not one.
- Raise contrast for a hazy skyline; raise gamma for a dark interior.
- 1280px is fine for a plate that renders at 800px. Do not full-bleed a 640px
  source; it will look soft next to type.
- Save the derivative under `assets/` and render **that** file. The ledger hashes
  the derivative, not the download.

Start the plate border at the same time as the image. A border that appears one
frame before its photo reads as an empty frame.

## 6. Typography and collisions

- **`y` is the vertical centre by default**, even with `"anchor": "left"`. A
  360px number centred on `y: 220` starts at the top of the frame and crosses the
  header rule. Plan with centres or measure with `boxes`.
- **`display` is wider than it looks.** A 104px line of 22 characters overflowed
  1920; an `AMERIKA` at 90 overflowed a 500px card by 10px. `arteria boxes --at T`
  gives the exact box; use it when a line is close to an edge.
- **`check` does not see text-on-text or text-on-image.** It caught small text,
  off-frame text, and a panel covering a row (which was intentional). It did not
  catch a headline running under a photo, a name crossing a card border, or a
  number touching a rule. Render the busiest frame of each scene and look.
- **30px mono is the phone floor at 1080p.** 26–28px credits are acceptable as
  small print, but mark them `"check": false` and know they are marginal.
- **Dim to 0.45, not 0.3.** At 0.3 the setup lines read as disabled, not as
  "already said".
- **One document label per page.** `chrome(doc, ...)` plus a right-hand
  `EPISODE 01` is fine; passing `EPISODE 01` as `doc` duplicates it.
- **Inversions should respect the chrome.** A full-bleed panel drawn after the
  header hides it. Inset the panel (for example `y: 150 … 970`) so the header and
  footer survive, or draw a second chrome on top deliberately.
- **A full-width rule through a headline is a collision, not a style.** The
  150px `32%` and the invoice rule needed 20px of air; the strike line over the
  number was intentional and marked `check: false`.

## 7. Timing and motion

- **Enumerations reveal early; punchlines land on the word.** Three names
  revealed at 0.25/0.55/0.85s kept a scene alive while the narration introduced
  them at 3.3/4.2/5.0s. Using the exact word times left the screen empty for
  three seconds.
- **A giant counter starts at zero.** `{value}` renders `0` before the animation.
  Hide it, start after the cut, or accept the count-up. Do not let a 400px `0`
  sit alone for half a second by accident.
- **Decimals use a comma here.** `{value}` with `decimals: 1` produced `23,2`.
  For an exact `9,07`, split the integer and the decimal into two layers; a
  single counter is not a typography tool.
- **Sample after the transition.** A `push-up` still shows the outgoing scene at
  +0.06s. QA at +0.6s, or after the transition duration.
- **Do not leave an empty card for six seconds.** The second membership card was
  an outline from the start and filled when the narration introduced the other
  side; the composition never looked unfinished.

## 8. The contact sheet has traps

- `while read` **skips the last line when the file has no trailing newline**.
  Two contact sheets were missing the CTA because of this. Write `printf '\n'`
  or handle the last line explicitly.
- **Midpoints miss the moment.** The hook's red band lands at 5.71s; the midpoint
  was 5.66s, so the sheet showed a text-only frame. Sample story beats as well as
  midpoints.
- **Downscale to phone width and read the smallest line.** A frame that is fine
  at 1920 can be unreadable at 480.
- **Run `blackdetect`** and a cut list. Map each hard cut to a scene start; soft
  paper-to-paper cuts can sit below the 0.3 threshold without being missing.

## 9. Provenance is state

The ledger must point at the file that rendered:

```json
{"file":"plates/final/jetty.jpg","kind":"image","title":"…","author":"…",
 "license":"CC BY-SA 4.0","license_url":"https://creativecommons.org/licenses/by-sa/4.0/",
 "source":"https://commons.wikimedia.org/wiki/File:…","sha256":"…","bytes":123,
 "added":"2026-12-31","scenes":["nikel"],"adapted":"crop + duotone",
 "probe":{"width":1920,"height":1080}}
```

- Hash the derivative, not the download.
- `scenes` routes the plate; `adapted` records the transformation.
- Public domain still gets a credit line for the institution.
- Keep unused downloads out of the ledger. Only rendered files belong in it.
- Audit before the render, not after:

```sh
jq -e 'all(.entries[]; (.license|length>0) and (.source|length>0) and (.sha256|length==64))' \
  assets/assets.json
```

## 10. Delivery checklist

- [ ] Contract written: remake or redesign.
- [ ] If timing is preserved: every scene duration matches the old scene file.
- [ ] If audio is preserved: audio MD5 and loudness match, not just duration.
- [ ] `arteria check` is clean, or every warning is intentional and explained.
- [ ] The busiest frame of every scene has been looked at, full size.
- [ ] A phone-width sheet is readable.
- [ ] No black frames; hard cuts map to scene starts.
- [ ] Ledger audit passes; credits are on screen and in the ledger.
- [ ] The contact sheet includes the last scene.
- [ ] The old master is still on disk; the new deliverable has its own name.

## Numbers from the run

Eighteen scenes, 6,158 rendered frames, 38.8s at 1080p; seven plates; 0 warnings;
14.5 MB. Picture 6,146 frames / 204.87s, audio 204.97s, audio MD5 and loudness
unchanged. These are illustrative, not a promise.
