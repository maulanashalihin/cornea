#!/usr/bin/env bash
# End-to-end checks: survey finds the cuts, the authored scene passes verify,
# and a wrong candidate is rejected. Runs offline against generated media.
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
assert d["schema"] == "rea-arteria.survey.1", d["schema"]
assert len(d["shots"]) == 3, f"expected 3 shots, got {len(d['shots'])}"
assert abs(d["shots"][0]["duration"] - 1.5) < 0.06, d["shots"][0]
assert d["shots"][0]["palette"], "palette is empty"
assert d["source"]["sha256"], "missing digest"
print("   survey ok:", len(d["shots"]), "shots")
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

echo "all tests passed"
