"""Asset provenance: every file used in a film gets a licence and a source.

The rule this enforces: nothing enters a render without a recorded origin. A
model or an agent can fetch footage, music or effects, but it must say where the
file came from and under what licence — or `rea asset check` fails the run.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import date
from pathlib import Path

from . import media

KINDS = ("footage", "image", "music", "sfx", "voice")
MEDIA_KINDS = ("footage", "music", "sfx", "voice")
LEDGER = "assets.json"

# Pools an agent may browse. `mode` says how blood-browser gets at it:
#   server  — results render server-side; `eval`/`links` read them headlessly
#   js      — results need JavaScript; drive it with `agent --no-llm` or `render --actions`
#   account — a login or a paid tier gates the download
#   local   — nothing to browse; the file is generated here
# The licence note is what must be recorded, not a guarantee about every item.
SOURCES: dict[str, list[dict]] = {
    "footage": [
        {"name": "Wikimedia Commons",
         "url": "https://commons.wikimedia.org/w/index.php?search=filetype%3Avideo+{q}&title=Special%3ASearch&ns6=1",
         "license": "CC BY / CC BY-SA / public domain per file", "mode": "server"},
        {"name": "Internet Archive",
         "url": "https://archive.org/search?query={q}&and%5B%5D=mediatype%3A%22movies%22",
         "license": "varies per item: read the item's rights field", "mode": "js"},
        {"name": "Prelinger Archives",
         "url": "https://archive.org/details/prelinger",
         "license": "mostly public domain ephemeral films: check each item", "mode": "js"},
        {"name": "NASA Image and Video Library",
         "url": "https://images.nasa.gov/search?q={q}&media=video",
         "license": "public domain (NASA); no logo or endorsement use", "mode": "js"},
        {"name": "ESA Multimedia",
         "url": "https://www.esa.int/ESA_Multimedia/Search?q={q}",
         "license": "CC BY-SA 3.0 IGO unless stated", "mode": "server"},
        {"name": "USGS Multimedia",
         "url": "https://www.usgs.gov/search?keywords={q}",
         "license": "public domain (US government)", "mode": "server"},
        {"name": "DVIDS",
         "url": "https://www.dvidshub.net/search?q={q}&view=grid",
         "license": "public domain (US military); credit the unit", "mode": "js"},
        {"name": "US National Archives",
         "url": "https://catalog.archives.gov/search?q={q}",
         "license": "public domain (US government) unless noted", "mode": "js"},
        {"name": "Library of Congress",
         "url": "https://www.loc.gov/search/?q={q}&fa=original-format:film,+video",
         "license": "varies: many public domain, read the item", "mode": "server"},
        {"name": "Pexels",
         "url": "https://www.pexels.com/search/videos/{q}/",
         "license": "Pexels licence: free, attribution not required", "mode": "js"},
        {"name": "Pixabay",
         "url": "https://pixabay.com/videos/search/{q}/",
         "license": "Pixabay licence: free, check the item page", "mode": "js"},
        {"name": "Coverr",
         "url": "https://coverr.co/search?q={q}",
         "license": "Coverr licence: free, no attribution", "mode": "js"},
        {"name": "Mixkit",
         "url": "https://mixkit.co/free-stock-video/{q}/",
         "license": "Mixkit licence: free for commercial use, no attribution", "mode": "js"},
        {"name": "Videvo",
         "url": "https://www.videvo.net/search/{q}/",
         "license": "mixed: CC BY or Videvo licence per clip", "mode": "js"},
        {"name": "Mazwai",
         "url": "https://mazwai.com/#/grid/search?q={q}",
         "license": "CC BY 3.0: credit the author", "mode": "js"},
        {"name": "Vidsplay",
         "url": "https://www.vidsplay.com/?s={q}",
         "license": "free, credit appreciated; read the clip page", "mode": "js"},
        {"name": "Life of Vids",
         "url": "https://www.lifeofvids.com/all/",
         "license": "free, no attribution; no resale of the clips", "mode": "js"},
        {"name": "Vimeo (CC filter)",
         "url": "https://vimeo.com/search?q={q}&license=cc-by",
         "license": "CC BY per video: credit the uploader", "mode": "js"},
        {"name": "NOAA Fisheries media",
         "url": "https://www.fisheries.noaa.gov/search?keys={q}",
         "license": "public domain (US government)", "mode": "server"},
    ],
    "image": [
        {"name": "Wikimedia Commons",
         "url": "https://commons.wikimedia.org/w/index.php?search={q}&title=Special%3ASearch&ns6=1",
         "license": "CC BY / CC BY-SA / public domain per file", "mode": "server"},
        {"name": "Library of Congress",
         "url": "https://www.loc.gov/search/?q={q}&fa=original-format:photo,+print,+drawing",
         "license": "varies: many public domain, read the item", "mode": "server"},
        {"name": "Natural Earth",
         "url": "https://www.naturalearthdata.com/downloads/",
         "license": "public domain: coastlines, borders, relief", "mode": "server"},
        {"name": "NASA Image and Video Library",
         "url": "https://images.nasa.gov/search?q={q}&media=image",
         "license": "public domain (NASA)", "mode": "js"},
        {"name": "Openverse",
         "url": "https://openverse.org/search/image/?q={q}&license=cc0",
         "license": "CC0 filtered; item pages sit behind Cloudflare", "mode": "js"},
        {"name": "Unsplash",
         "url": "https://unsplash.com/s/photos/{q}",
         "license": "Unsplash licence: free, check the photo page", "mode": "js"},
        {"name": "Pexels",
         "url": "https://www.pexels.com/search/{q}/",
         "license": "Pexels licence", "mode": "js"},
        {"name": "Pixabay",
         "url": "https://pixabay.com/images/search/{q}/",
         "license": "Pixabay licence", "mode": "js"},
        {"name": "Rawpixel (CC0 filter)",
         "url": "https://www.rawpixel.com/search/{q}?filter=freecc0",
         "license": "CC0 for the filtered results", "mode": "js"},
        {"name": "StockSnap",
         "url": "https://stocksnap.io/search/{q}",
         "license": "CC0", "mode": "js"},
        {"name": "Burst (Shopify)",
         "url": "https://burst.shopify.com/photos/search?q={q}",
         "license": "Burst licence: free, no attribution", "mode": "js"},
        {"name": "Kaboompics",
         "url": "https://kaboompics.com/gallery?search={q}",
         "license": "Kaboompics licence: free, no attribution", "mode": "js"},
        {"name": "Life of Pix",
         "url": "https://www.lifeofpix.com/search/{q}",
         "license": "CC0", "mode": "js"},
    ],
    "music": [
        {"name": "Free Music Archive",
         "url": "https://freemusicarchive.org/search?quicksearch={q}",
         "license": "Creative Commons per track: read the track page", "mode": "server"},
        {"name": "Musopen",
         "url": "https://musopen.org/music/?search={q}",
         "license": "public domain and CC recordings: read the piece page", "mode": "server"},
        {"name": "Incompetech",
         "url": "https://incompetech.com/music/royalty-free/music.html",
         "license": "CC BY 4.0: credit Kevin MacLeod", "mode": "server"},
        {"name": "Chosic",
         "url": "https://www.chosic.com/free-music/all/?keyword={q}",
         "license": "aggregates CC tracks: follow the track's own licence", "mode": "server"},
        {"name": "Pixabay Music",
         "url": "https://pixabay.com/music/search/{q}/",
         "license": "Pixabay licence", "mode": "js"},
        {"name": "ccMixter",
         "url": "http://dig.ccmixter.org/free",
         "license": "Creative Commons per track", "mode": "js"},
        {"name": "Jamendo",
         "url": "https://www.jamendo.com/search/tracks?qs={q}",
         "license": "CC per track: read the track page", "mode": "js"},
        {"name": "Bensound",
         "url": "https://www.bensound.com/royalty-free-music/search?q={q}",
         "license": "free tier needs the credit line on screen", "mode": "js"},
        {"name": "Purple Planet",
         "url": "https://www.purple-planet.com/",
         "license": "free with credit; paid removes it", "mode": "js"},
        {"name": "Uppbeat",
         "url": "https://uppbeat.io/browse/music?search={q}",
         "license": "free tier needs credit and a link", "mode": "account"},
        {"name": "YouTube Audio Library",
         "url": "https://studio.youtube.com/channel/UC/music",
         "license": "per track; some need attribution", "mode": "account"},
        {"name": "Openverse audio",
         "url": "https://openverse.org/search/audio/?q={q}&license=cc0",
         "license": "CC0 filtered; item pages sit behind Cloudflare", "mode": "js"},
    ],
    "sfx": [
        {"name": "Bloodsynth (local)",
         "url": "bloodsynth",
         "license": "generated on this machine: record 'generated locally' and the recipe",
         "mode": "local"},
        {"name": "Wikimedia Commons audio",
         "url": "https://commons.wikimedia.org/w/index.php?search=filetype%3Aaudio+{q}&title=Special%3ASearch&ns6=1",
         "license": "CC BY / CC BY-SA / public domain per file", "mode": "server"},
        {"name": "Mixkit sound effects",
         "url": "https://mixkit.co/free-sound-effects/{q}/",
         "license": "Mixkit licence: free, no attribution", "mode": "js"},
        {"name": "Pixabay Sound Effects",
         "url": "https://pixabay.com/sound-effects/search/{q}/",
         "license": "Pixabay licence", "mode": "js"},
        {"name": "Freesound (CC0 filter)",
         "url": "https://freesound.org/search/?q={q}&f=license%3A%22Creative+Commons+0%22",
         "license": "CC0 for the filtered results; full downloads need an account",
         "mode": "account"},
        {"name": "Openverse audio",
         "url": "https://openverse.org/search/audio/?q={q}&license=cc0",
         "license": "CC0 filtered", "mode": "js"},
        {"name": "Zapsplat",
         "url": "https://www.zapsplat.com/?s={q}",
         "license": "free tier needs an account and a credit line", "mode": "account"},
        {"name": "BBC Sound Effects",
         "url": "https://sound-effects.bbcrewind.co.uk/search?q={q}",
         "license": "personal/education use only: not for monetised video", "mode": "js"},
    ],
    "voice": [
        {"name": "ElevenLabs",
         "url": "https://elevenlabs.io/voice-library",
         "license": "generated: disclose synthetic speech; cloning a person needs consent",
         "mode": "account"},
        {"name": "macOS say / edge-tts",
         "url": "local",
         "license": "generated: disclose synthetic speech", "mode": "local"},
    ],
}


def ledger_path(root: Path) -> Path:
    return root / LEDGER


def load(root: Path) -> dict:
    p = ledger_path(root)
    if not p.exists():
        return {"schema": "rea-arteria.assets.1", "entries": []}
    return json.loads(p.read_text())


def save(root: Path, doc: dict) -> None:
    ledger_path(root).write_text(json.dumps(doc, indent=2))


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s or "asset")[:48]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def add(root: Path, src: Path, kind: str, license: str, source: str,
        title: str = "", author: str = "", shot: int | None = None) -> dict:
    if kind not in KINDS:
        raise media.ToolError(f"unknown kind {kind!r}; use one of {', '.join(KINDS)}")
    if not license.strip() or not source.strip():
        raise media.ToolError("a licence and a source are required for every asset")

    dig = digest(src)
    doc = load(root)
    for entry in doc["entries"]:
        if entry.get("sha256") == dig:
            return entry  # already recorded; keep the first provenance

    dest_dir = root / kind
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{slug(title or src.stem)}{src.suffix.lower()}"
    n = 2
    while dest.exists():
        dest = dest_dir / f"{slug(title or src.stem)}-{n}{src.suffix.lower()}"
        n += 1
    if src.resolve() != dest.resolve():
        shutil.copyfile(src, dest)

    probe = None
    if kind in MEDIA_KINDS:
        try:
            info = media.probe(dest)
            probe = {"width": info.width, "height": info.height,
                     "fps": info.fps, "duration": info.duration,
                     "codec": info.codec, "pix_fmt": info.pix_fmt}
        except media.ToolError:
            probe = None

    entry = {
        "file": str(dest.relative_to(root)),
        "kind": kind,
        "title": title or src.stem,
        "author": author,
        "license": license,
        "source": source,
        "sha256": dig,
        "bytes": dest.stat().st_size,
        "added": date.today().isoformat(),
        "shot": shot,
        "probe": probe,
    }
    doc["entries"].append(entry)
    save(root, doc)
    return entry


def check(root: Path) -> list[str]:
    errs: list[str] = []
    doc = load(root)
    seen: dict[str, str] = {}
    for e in doc["entries"]:
        f = e.get("file", "?")
        for key in ("kind", "license", "source", "sha256"):
            if not str(e.get(key, "")).strip():
                errs.append(f"{f}: missing {key}")
        if e.get("kind") not in KINDS:
            errs.append(f"{f}: kind {e.get('kind')!r} is not one of {', '.join(KINDS)}")
        if not (root / f).exists():
            errs.append(f"{f}: listed but not on disk")
        if e.get("sha256") in seen:
            errs.append(f"{f}: same bytes as {seen[e['sha256']]}")
        seen[e.get("sha256", f)] = f
        if str(e.get("license", "")).upper().startswith("CC BY"):
            if not e.get("author"):
                errs.append(f"{f}: {e['license']} needs an author credit")
        if e.get("kind") == "footage" and e.get("shot") is None:
            errs.append(f"{f}: footage without --shot cannot be routed to a shot")
    return errs


def summary(root: Path) -> str:
    doc = load(root)
    if not doc["entries"]:
        return "no assets recorded"
    lines = []
    for e in doc["entries"]:
        shot = f"shot {e['shot']:02d}" if e.get("shot") else "unassigned"
        dur = f" · {e['probe']['duration']:.1f}s" if e.get("probe") else ""
        lines.append(f"  {e['kind']:8s} {e['file']:38s} {shot:12s} "
                     f"{e['license'][:34]}{dur}")
    return "\n".join(lines)


def for_shot(root: Path, shot: int) -> list[dict]:
    return [e for e in load(root)["entries"] if e.get("shot") == shot]



def title_from_url(url: str) -> str:
    """A human title from a media URL or a Commons File: page."""
    from urllib.parse import unquote
    tail = url.rstrip("/").split("/")[-1].split("?")[0]
    if "wiki/File:" in url:
        tail = unquote(url.split("wiki/File:")[1]).split("?")[0]
    tail = re.sub(r"\.[a-z0-9]{2,4}$", "", tail)
    return unquote(tail).replace("_", " ").strip()


def download(url: str, dest: Path, timeout: int = 180) -> Path:
    """Fetch a direct media URL. The caller records provenance separately."""
    import subprocess
    dest.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(["curl", "-L", "-sS", "--max-time", str(timeout),
                           "-o", str(dest), url], capture_output=True, text=True)
    if proc.returncode != 0 or not dest.exists() or dest.stat().st_size < 1024:
        raise media.ToolError(f"download failed: {(proc.stderr or '').strip()[:160]}")
    return dest


__all__ = ["add", "check", "for_shot", "load", "save", "summary", "SOURCES",
           "KINDS", "title_from_url", "download"]
