# Where to browse

Part of [Cornea](SKILL.md).

Pools an agent may search, with the licence to record and how `blood-browser`
reaches them.

| mode | meaning |
|---|---|
| `server` | results render server-side: `blood-browser eval` / `links` read them headlessly |
| `js` | results need JavaScript: `blood-browser agent --no-llm` or `render --actions` |
| `account` | a login or a paid tier gates the download |
| `local` | nothing to browse; the file is generated on this machine |

`mode` is a starting point, not a guarantee. **The licence is always read on the
item page** — record what it says, not what this table suggests.

Replace `{q}` with your search words, URL-encoded.


## Footage (19)

| Pool | Search | Licence | Mode |
|---|---|---|---|
| Wikimedia Commons | `https://commons.wikimedia.org/w/index.php?search=filetype%3Avideo+\{q\}&title=Special%3ASearch&ns6=1` | CC BY / CC BY-SA / public domain per file | `server` |
| Internet Archive | `https://archive.org/search?query=\{q\}&and%5B%5D=mediatype%3A%22movies%22` | varies per item: read the item's rights field | `js` |
| Prelinger Archives | `https://archive.org/details/prelinger` | mostly public domain ephemeral films: check each item | `js` |
| NASA Image and Video Library | `https://images.nasa.gov/search?q=\{q\}&media=video` | public domain (NASA); no logo or endorsement use | `js` |
| ESA Multimedia | `https://www.esa.int/ESA_Multimedia/Search?q=\{q\}` | CC BY-SA 3.0 IGO unless stated | `server` |
| USGS Multimedia | `https://www.usgs.gov/search?keywords=\{q\}` | public domain (US government) | `server` |
| DVIDS | `https://www.dvidshub.net/search?q=\{q\}&view=grid` | public domain (US military); credit the unit | `js` |
| US National Archives | `https://catalog.archives.gov/search?q=\{q\}` | public domain (US government) unless noted | `js` |
| Library of Congress | `https://www.loc.gov/search/?q=\{q\}&fa=original-format:film,+video` | varies: many public domain, read the item | `server` |
| Pexels | `https://www.pexels.com/search/videos/\{q\}/` | Pexels licence: free, attribution not required | `js` |
| Pixabay | `https://pixabay.com/videos/search/\{q\}/` | Pixabay licence: free, check the item page | `js` |
| Coverr | `https://coverr.co/search?q=\{q\}` | Coverr licence: free, no attribution | `js` |
| Mixkit | `https://mixkit.co/free-stock-video/\{q\}/` | Mixkit licence: free for commercial use, no attribution | `js` |
| Videvo | `https://www.videvo.net/search/\{q\}/` | mixed: CC BY or Videvo licence per clip | `js` |
| Mazwai | `https://mazwai.com/#/grid/search?q=\{q\}` | CC BY 3.0: credit the author | `js` |
| Vidsplay | `https://www.vidsplay.com/?s=\{q\}` | free, credit appreciated; read the clip page | `js` |
| Life of Vids | `https://www.lifeofvids.com/all/` | free, no attribution; no resale of the clips | `js` |
| Vimeo (CC filter) | `https://vimeo.com/search?q=\{q\}&license=cc-by` | CC BY per video: credit the uploader | `js` |
| NOAA Fisheries media | `https://www.fisheries.noaa.gov/search?keys=\{q\}` | public domain (US government) | `server` |

## Images (13)

| Pool | Search | Licence | Mode |
|---|---|---|---|
| Wikimedia Commons | `https://commons.wikimedia.org/w/index.php?search=\{q\}&title=Special%3ASearch&ns6=1` | CC BY / CC BY-SA / public domain per file | `server` |
| Library of Congress | `https://www.loc.gov/search/?q=\{q\}&fa=original-format:photo,+print,+drawing` | varies: many public domain, read the item | `server` |
| Natural Earth | `https://www.naturalearthdata.com/downloads/` | public domain: coastlines, borders, relief | `server` |
| NASA Image and Video Library | `https://images.nasa.gov/search?q=\{q\}&media=image` | public domain (NASA) | `js` |
| Openverse | `https://openverse.org/search/image/?q=\{q\}&license=cc0` | CC0 filtered; item pages sit behind Cloudflare | `js` |
| Unsplash | `https://unsplash.com/s/photos/\{q\}` | Unsplash licence: free, check the photo page | `js` |
| Pexels | `https://www.pexels.com/search/\{q\}/` | Pexels licence | `js` |
| Pixabay | `https://pixabay.com/images/search/\{q\}/` | Pixabay licence | `js` |
| Rawpixel (CC0 filter) | `https://www.rawpixel.com/search/\{q\}?filter=freecc0` | CC0 for the filtered results | `js` |
| StockSnap | `https://stocksnap.io/search/\{q\}` | CC0 | `js` |
| Burst (Shopify) | `https://burst.shopify.com/photos/search?q=\{q\}` | Burst licence: free, no attribution | `js` |
| Kaboompics | `https://kaboompics.com/gallery?search=\{q\}` | Kaboompics licence: free, no attribution | `js` |
| Life of Pix | `https://www.lifeofpix.com/search/\{q\}` | CC0 | `js` |

## Music (12)

| Pool | Search | Licence | Mode |
|---|---|---|---|
| Free Music Archive | `https://freemusicarchive.org/search?quicksearch=\{q\}` | Creative Commons per track: read the track page | `server` |
| Musopen | `https://musopen.org/music/?search=\{q\}` | public domain and CC recordings: read the piece page | `server` |
| Incompetech | `https://incompetech.com/music/royalty-free/music.html` | CC BY 4.0: credit Kevin MacLeod | `server` |
| Chosic | `https://www.chosic.com/free-music/all/?keyword=\{q\}` | aggregates CC tracks: follow the track's own licence | `server` |
| Pixabay Music | `https://pixabay.com/music/search/\{q\}/` | Pixabay licence | `js` |
| ccMixter | `http://dig.ccmixter.org/free` | Creative Commons per track | `js` |
| Jamendo | `https://www.jamendo.com/search/tracks?qs=\{q\}` | CC per track: read the track page | `js` |
| Bensound | `https://www.bensound.com/royalty-free-music/search?q=\{q\}` | free tier needs the credit line on screen | `js` |
| Purple Planet | `https://www.purple-planet.com/` | free with credit; paid removes it | `js` |
| Uppbeat | `https://uppbeat.io/browse/music?search=\{q\}` | free tier needs credit and a link | `account` |
| YouTube Audio Library | `https://studio.youtube.com/channel/UC/music` | per track; some need attribution | `account` |
| Openverse audio | `https://openverse.org/search/audio/?q=\{q\}&license=cc0` | CC0 filtered; item pages sit behind Cloudflare | `js` |

## Sound effects (8)

| Pool | Search | Licence | Mode |
|---|---|---|---|
| Bloodsynth (local) | `bloodsynth` | generated on this machine: record 'generated locally' and the recipe | `local` |
| Wikimedia Commons audio | `https://commons.wikimedia.org/w/index.php?search=filetype%3Aaudio+\{q\}&title=Special%3ASearch&ns6=1` | CC BY / CC BY-SA / public domain per file | `server` |
| Mixkit sound effects | `https://mixkit.co/free-sound-effects/\{q\}/` | Mixkit licence: free, no attribution | `js` |
| Pixabay Sound Effects | `https://pixabay.com/sound-effects/search/\{q\}/` | Pixabay licence | `js` |
| Freesound (CC0 filter) | `https://freesound.org/search/?q=\{q\}&f=license%3A%22Creative+Commons+0%22` | CC0 for the filtered results; full downloads need an account | `account` |
| Openverse audio | `https://openverse.org/search/audio/?q=\{q\}&license=cc0` | CC0 filtered | `js` |
| Zapsplat | `https://www.zapsplat.com/?s=\{q\}` | free tier needs an account and a credit line | `account` |
| BBC Sound Effects | `https://sound-effects.bbcrewind.co.uk/search?q=\{q\}` | personal/education use only: not for monetised video | `js` |

## Voice (2)

| Pool | Search | Licence | Mode |
|---|---|---|---|
| ElevenLabs | `https://elevenlabs.io/voice-library` | generated: disclose synthetic speech; cloning a person needs consent | `account` |
| macOS say / edge-tts | `local` | generated: disclose synthetic speech | `local` |
