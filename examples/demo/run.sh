#!/usr/bin/env bash
# The whole loop with the recipes from SKILL.md — no wrapper, no helper API.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p work

bash make-source.sh work/source.mp4

echo "== probe"
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,r_frame_rate,nb_frames,codec_name,pix_fmt \
  -show_entries format=duration -of default=noprint_wrappers=1 work/source.mp4

echo
echo "== cuts (scene score above 0.30)"
ffmpeg -hide_banner -nostats -i work/source.mp4 -an \
  -vf "scale=320:-2,select='gt(scene,0.3)',metadata=print:file=-" -f null - 2>&1 \
  | grep -E "pts_time|scene_score" | paste - - \
  | sed -E 's/.*pts_time:([0-9.]+).*scene_score=([0-9.]+).*/\1 \2/' | tee work/cuts.txt

echo
echo "== keyframes and palettes"
for spec in "0.40 shot-01" "1.90 shot-02" "3.40 shot-03"; do
  set -- $spec
  ffmpeg -v error -y -ss "$1" -i work/source.mp4 -frames:v 1 -vf scale=640:-2 "work/$2.png"
  echo "$2 at $1s:"
  ffmpeg -v error -ss "$1" -i work/source.mp4 -frames:v 1 -vf scale=4:4 \
    -f rawvideo -pix_fmt rgb24 - | xxd -p -c 3 | sort | uniq -c | sort -rn | head -3
done

echo
echo "== render"
arteria check scene.json
arteria render scene.json -o work/remake.mp4 --crf 18

echo
echo "== measure"
ffmpeg -v error -y -i work/source.mp4 -i work/remake.mp4 -lavfi \
  "[1:v]scale=1280:720,setsar=1[r];[0:v]setsar=1[m];[m][r]ssim=stats_file=work/ssim.log" -f null -
awk -F'All:' '{s+=$2; if(n==0||$2<min)min=$2; n++} END{printf "mean SSIM %.4f  min %.4f  frames %d\n", s/n, min, n}' work/ssim.log
echo "worst frames:"
sed -E 's/.*n:([0-9]+).*All:([0-9.]+).*/\2 frame \1/' work/ssim.log | sort -n | head -3

ffmpeg -v error -y -i work/source.mp4 -i work/remake.mp4 -lavfi \
  "[1:v]scale=1280:720,setsar=1[r];[0:v]setsar=1[m];[m][r]psnr=stats_file=work/psnr.log" -f null -
awk -F'psnr_avg:' '{s+=$2;n++} END{printf "mean PSNR %.2f dB\n", s/n}' work/psnr.log

echo
echo "durations: source $(ffprobe -v error -show_entries format=duration -of csv=p=0 work/source.mp4), remake $(ffprobe -v error -show_entries format=duration -of csv=p=0 work/remake.mp4)"
echo "open work/shot-01.png and work/remake.mp4"
