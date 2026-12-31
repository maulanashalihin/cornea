#!/usr/bin/env bash
# End-to-end checks: survey finds the cuts and methods, the authored scene
# passes verify, a wrong candidate is rejected, the scaffold keeps timing, and
# the VIDEO.md package conforms (with the official validator when installed).
set -euo pipefail
cd "$(dirname "$0")"
root="$(cd .. && pwd -P)"
work="$root/tests/work"
rm -rf "$work"
mkdir -p "$work"

"$root/rea" doctor >/dev/null

echo "1. survey"
bash "$root/examples/demo/make-source.sh" "$work/src.mp4" >/dev/null
"$root/rea" survey "$work/src.mp4" -o "$work/survey" --json > "$work/survey.json"
python3 - "$work/survey.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["schema"] == "rea-arteria.survey.2", d["schema"]
assert len(d["shots"]) == 3, f"expected 3 shots, got {len(d['shots'])}"
assert abs(d["shots"][0]["duration"] - 1.5) < 0.06, d["shots"][0]
assert d["shots"][0]["palette"], "palette is empty"
assert d["source"]["sha256"], "missing digest"
assert d["rhythm"]["cuts"] == 2, d["rhythm"]
methods = [s["method"]["method"] for s in d["shots"]]
assert methods == ["graphics"] * 3, methods
assert all(s["method"]["p"] >= 0.6 for s in d["shots"]), methods
print("   survey ok:", len(d["shots"]), "shots,", methods)
PY

echo "2. render + verify"
(cd "$root/examples/demo" && arteria render scene.json -o "$work/demo.mp4" --crf 18 >/dev/null)
"$root/rea" verify "$work/src.mp4" "$work/demo.mp4" -o "$work/verify" --min-ssim 0.90 >/dev/null
python3 - "$work/verify/verify.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["passed"], d
assert d["mean_ssim"] >= 0.90, d["mean_ssim"]
assert d["duration_delta"] <= 0.05, d["duration_delta"]
print("   verify ok:", d["mean_ssim"], "SSIM")
PY

echo "3. a wrong candidate must fail"
ffmpeg -hide_banner -v error -y -f lavfi -i "color=c=black:s=1280x720:r=30:d=4.5" \
  -c:v libx264 -pix_fmt yuv420p "$work/black.mp4"
if "$root/rea" verify "$work/src.mp4" "$work/black.mp4" -o "$work/verify-bad" \
     --min-ssim 0.90 >/dev/null 2>&1; then
  echo "   expected a black candidate to fail" >&2
  exit 1
fi
python3 - "$work/verify-bad/verify.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
assert not d["passed"], "bad candidate reported a pass"
print("   rejection ok:", d["mean_ssim"], "SSIM")
PY

echo "4. plan scaffold keeps the timeline"
"$root/rea" plan "$work/survey" -o "$work/plan" >/dev/null
python3 - "$work/plan/scene.json" "$work/survey.json" <<'PY'
import json, sys
scene = json.load(open(sys.argv[1]))
survey = json.load(open(sys.argv[2]))
assert len(scene["scenes"]) == len(survey["shots"])
total_scene = sum(s["duration"] for s in scene["scenes"])
total_src = survey["source"]["duration"]
assert abs(total_scene - total_src) < 0.05, (total_scene, total_src)
assert all(s["layers"][0]["type"] == "image" for s in scene["scenes"])
print("   plan ok:", len(scene["scenes"]), "scenes")
PY
arteria check "$work/plan/scene.json" >/dev/null
arteria render "$work/plan/scene.json" -o "$work/scaffold.mp4" --crf 18 >/dev/null
"$root/rea" verify "$work/src.mp4" "$work/scaffold.mp4" -o "$work/verify-scaffold" \
  --min-ssim 0.90 >/dev/null

echo "5. VIDEO.md package"
"$root/rea" videomd "$work/survey" -o "$work/pkg" --name test-package >/dev/null
"$root/rea" videomd --check "$work/pkg"
if command -v videomd >/dev/null; then
  videomd check "$work/pkg"
else
  echo "   (official videomd CLI not installed; structural check only)"
fi

echo "6. source catalogue"
python3 - "$root" <<'CHECK'
import sys
sys.path.insert(0, sys.argv[1])
from rea_lib import assets
allowed = {"server", "js", "account", "local"}
total = 0
for kind, rows in assets.SOURCES.items():
    assert len(rows) >= 2, kind
    for row in rows:
        assert set(row) == {"name", "url", "license", "mode"}, row
        assert row["mode"] in allowed, row
        total += 1
assert len(assets.SOURCES["footage"]) >= 15, len(assets.SOURCES["footage"])
print("   catalogue ok:", total, "pools")
CHECK

echo "7. assets and material"
mkdir -p "$work/assets"
ffmpeg -hide_banner -v error -y -f lavfi -i "sine=frequency=220:duration=2" \
  -c:a pcm_s16le "$work/bed.wav"
"$root/rea" asset add "$work/bed.wav" --kind music --license "Pixabay licence" \
  --source "https://pixabay.com/music/" -o "$work/assets" >/dev/null
"$root/rea" asset add "$work/src.mp4" --kind footage --license "Pexels licence" \
  --source "https://www.pexels.com/" --shot 1 -o "$work/assets" >/dev/null
"$root/rea" asset check -o "$work/assets"
if "$root/rea" asset add "$work/bed.wav" --kind music --license "" --source "" \
     -o "$work/assets" >/dev/null 2>&1; then
  echo "   expected an asset without licence to be refused" >&2
  exit 1
fi
python3 - "$work/assets/assets.json" <<'PY'
import json, sys
doc = json.load(open(sys.argv[1]))
assert len(doc["entries"]) == 2, doc["entries"]
assert {e["kind"] for e in doc["entries"]} == {"music", "footage"}
print("   ledger ok:", len(doc["entries"]), "assets")
PY
"$root/rea" videomd "$work/survey" -o "$work/pkg-assets" --name assets-demo \
  --assets "$work/assets" >/dev/null
grep -q "material~ footage" "$work/pkg-assets/video/timeline.md"
test -f "$work/pkg-assets/video/material.md"
"$root/rea" videomd --check "$work/pkg-assets" >/dev/null
if command -v videomd >/dev/null; then videomd check "$work/pkg-assets"; fi
echo "   material ok: ledger reaches VIDEO.md"

echo "all tests passed"
