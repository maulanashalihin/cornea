#!/usr/bin/env bash
# End-to-end demo: survey the source, render the Arteria scene, verify the result.
set -euo pipefail
cd "$(dirname "$0")"
root="$(cd ../.. && pwd -P)"
rea="$root/rea"

mkdir -p work
bash make-source.sh work/source.mp4

"$rea" survey work/source.mp4 -o work/survey

arteria check scene.json
arteria render scene.json -o work/demo.mp4 --crf 18 --preset medium

"$rea" verify work/source.mp4 work/demo.mp4 -o work/verify --min-ssim 0.90

echo
echo "open work/survey/storyboard.html and work/verify/verify.html"
