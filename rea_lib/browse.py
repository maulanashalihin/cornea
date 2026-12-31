"""Find and fetch media through blood-browser, not through provider APIs.

Only sources whose result pages are server-rendered are wired in: the parser is
a small `eval` that reads anchors and media elements from the rendered DOM. When
a site needs real JavaScript the agent opens it in blood-browser and records what
it finds with `rea asset fetch`.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from urllib.parse import quote, unquote

from . import media

# type -> (label, search URL with {q}, href fragment that marks a result)
SITES = {
    "music": [
        ("freemusicarchive", "https://freemusicarchive.org/search?quicksearch={q}", "/music/"),
        ("openverse", "https://openverse.org/search/audio/?q={q}&license=cc0", "/audio/"),
    ],
    "sfx": [
        ("commons", "https://commons.wikimedia.org/w/index.php?search=filetype%3Aaudio+{q}"
                    "&title=Special%3ASearch&ns6=1", "/wiki/File:"),
        ("openverse", "https://openverse.org/search/audio/?q={q}&license=cc0", "/audio/"),
    ],
    "image": [
        ("openverse", "https://openverse.org/search/image/?q={q}&license=cc0", "/image/"),
        ("commons", "https://commons.wikimedia.org/w/index.php?search={q}&title=Special%3ASearch&ns6=1",
         "/wiki/File:"),
    ],
    "footage": [
        ("commons", "https://commons.wikimedia.org/w/index.php?search=filetype%3Avideo+{q}"
                    "&title=Special%3ASearch&ns6=1", "/wiki/File:"),
    ],
}

VALID = {
    "freemusicarchive": r"/music/[^/]+/[^/]+/[^/]+/?$",
    "openverse": r"/(audio|image)/[0-9a-f-]{20,}",
    "commons": r"/wiki/File:.+\.(webm|ogv|mp4|oga|ogg|jpg|jpeg|png)$",
}

ANCHORS_JS = ("JSON.stringify([...document.querySelectorAll('a')]"
              ".map(a=>({h:a.href,t:(a.innerText||'').trim()}))"
              ".filter(x=>x.h.includes('{frag}'))"
              ".slice(0,{limit}))")

RESOLVE_JS = """JSON.stringify({
  title: document.title || '',
  media: [...document.querySelectorAll('a')].map(a => a.href)
           .filter(h => /upload\\.wikimedia\\.org/.test(h)
                     || /\\.(mp3|wav|ogg|oga|m4a|mp4|webm)$/i.test(h.split('?')[0])),
  text: (document.body.innerText || '').slice(0, 4000)
})"""

LICENSES = [
    (r"\bCC0\b|creative commons zero|public domain", "CC0 1.0"),
    (r"CC[ -]?BY[ -]?SA", "CC BY-SA"),
    (r"CC[ -]?BY\b|creative commons attribution", "CC BY"),
    (r"Pexels licen[cs]e", "Pexels licence"),
    (r"Pixabay", "Pixabay licence"),
]


def have_browser() -> bool:
    import shutil
    return shutil.which("blood-browser") is not None


def browser_json(url: str, script: str, timeout: int = 90) -> object:
    proc = subprocess.run(["blood-browser", "eval", "--script", script, url],
                          capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise media.ToolError(f"blood-browser could not read {url}: "
                              f"{(proc.stderr or proc.stdout).strip()[:160]}")
    out = (proc.stdout or "").strip()
    # eval prints a JSON-encoded string holding the JSON
    try:
        inner = json.loads(out)
    except json.JSONDecodeError:
        return []
    if isinstance(inner, str):
        return json.loads(inner)
    return inner


def title_from_url(url: str) -> str:
    tail = url.rstrip("/").split("/")[-1]
    if "wiki/File:" in url:
        tail = unquote(url.split("wiki/File:")[1])
        tail = re.sub(r"\.[a-z0-9]{2,4}$", "", tail)
    return unquote(tail).replace("_", " ").strip()


def search(kind: str, intent: str, site: str | None = None, limit: int = 8) -> list[dict]:
    if not have_browser():
        raise media.ToolError("blood-browser is not on PATH; open the URLs from "
                              "`rea asset sources` yourself and record what you download")
    results: list[dict] = []
    for label, tpl, fragment in SITES.get(kind, []):
        if site and label != site:
            continue
        url = tpl.replace("{q}", quote(intent))
        script = ANCHORS_JS.replace("{frag}", fragment).replace("{limit}", str(limit))
        rows = browser_json(url, script)
        seen = set()
        valid = re.compile(VALID.get(label, ""), re.I)
        for row in rows if isinstance(rows, list) else []:
            href = row.get("h", "")
            if not valid.search(href):
                continue
            if href in seen:
                continue
            seen.add(href)
            results.append({"site": label, "title": (row.get("t") or title_from_url(href)).strip(),
                            "page": href, "type": kind, "search": url})
        if len(results) >= limit:
            break
    return results[:limit]


def resolve(page: str) -> dict:
    if not have_browser():
        raise media.ToolError("blood-browser is not on PATH")
    data = browser_json(page, RESOLVE_JS)
    if not isinstance(data, dict):
        data = {}
    text = data.get("text", "") or ""
    guess = next((name for pattern, name in LICENSES if re.search(pattern, text, re.I)), "")
    media_urls = []
    # Commons file pages hide the upload URL behind the player more often than
    # not; the server-side redirect resolves the same original file.
    if "commons.wikimedia.org/wiki/File:" in page:
        name = unquote(page.split("wiki/File:")[1]).split("?")[0]
        media_urls.append("https://commons.wikimedia.org/wiki/Special:Redirect/file/" + name)
    for u in data.get("media", []):
        clean = u.split("?")[0] if "upload.wikimedia.org" in u else u
        if clean and clean not in media_urls:
            media_urls.append(clean)
    return {"page": page, "title": data.get("title", ""),
            "media": media_urls[:6], "license_guess": guess,
            "excerpt": " ".join(text.split())[:400]}


def download(url: str, dest: Path, timeout: int = 180) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(["curl", "-L", "-sS", "--max-time", str(timeout),
                           "-o", str(dest), url], capture_output=True, text=True)
    if proc.returncode != 0 or not dest.exists() or dest.stat().st_size < 1024:
        raise media.ToolError(f"download failed: {(proc.stderr or '').strip()[:160]}")
    return dest


__all__ = ["SITES", "search", "resolve", "download", "have_browser", "title_from_url"]
