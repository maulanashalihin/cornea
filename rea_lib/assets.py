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

# Pools an agent may browse. Search URLs take {q}; the licence column is what
# must be recorded, not a guarantee about every file inside.
SOURCES: dict[str, list[tuple[str, str, str]]] = {
    "footage": [
        ("Pexels", "https://www.pexels.com/search/videos/{q}/",
         "Pexels licence: free to use, attribution not required"),
        ("Pixabay", "https://pixabay.com/videos/search/{q}/",
         "Pixabay licence: free to use, check the item page"),
        ("Wikimedia Commons",
         "https://commons.wikimedia.org/w/index.php?search={q}&title=Special:MediaSearch&type=video",
         "CC BY / CC BY-SA / public domain per file: attribution usually required"),
        ("Archive.org",
         "https://archive.org/search?query={q}&and%5B%5D=mediatype%3A%22movies%22",
         "varies per item: check the item's rights field"),
        ("NASA Image and Video Library", "https://images.nasa.gov/search?q={q}&media=video",
         "public domain (NASA), no attribution required"),
    ],
    "music": [
        ("Free Music Archive", "https://freemusicarchive.org/search?quicksearch={q}",
         "Creative Commons per track: read the track page before use"),
        ("Pixabay Music", "https://pixabay.com/music/search/{q}/",
         "Pixabay licence: free to use, check the item page"),
        ("Incompetech", "https://incompetech.com/music/royalty-free/music.html",
         "CC BY 4.0: credit Kevin MacLeod"),
        ("ccMixter", "http://dig.ccmixter.org/free",
         "Creative Commons per track: read the track page"),
    ],
    "sfx": [
        ("Bloodsynth (local)", "bloodsynth",
         "generated on this machine: record 'generated locally' and the recipe"),
        ("Pixabay Sound Effects", "https://pixabay.com/sound-effects/search/{q}/",
         "Pixabay licence: free to use, check the item page"),
        ("Freesound (CC0 only)",
         "https://freesound.org/search/?q={q}&f=license%3A%22Creative+Commons+0%22",
         "CC0: no attribution required"),
    ],
    "image": [
        ("Wikimedia Commons",
         "https://commons.wikimedia.org/w/index.php?search={q}&title=Special:MediaSearch&type=image",
         "CC BY / CC BY-SA / public domain per file"),
        ("Natural Earth", "https://www.naturalearthdata.com/downloads/",
         "public domain: maps and coastlines"),
        ("Unsplash", "https://unsplash.com/s/photos/{q}",
         "Unsplash licence: free to use, check the photo page"),
    ],
    "voice": [
        ("ElevenLabs", "https://elevenlabs.io/voice-library",
         "generated: disclose synthetic speech; cloning a person needs consent"),
        ("macOS say / edge-tts", "local",
         "generated: disclose synthetic speech"),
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
