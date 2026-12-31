#!/usr/bin/env bash
# Build the demo source: three flat shots, 1.5 s each, 1280x720 at 30 fps.
# Per-pixel expressions (geq) with T are used because this ffmpeg build does
# not expose frame variables inside drawbox.
set -euo pipefail
cd "$(dirname "$0")"
out="${1:-source.mp4}"

ffmpeg -hide_banner -v error -y -filter_complex "
  color=c=black:s=1280x720:r=30:d=1.5,format=gbrp,
  geq=r='if(between(X,-200+T*500,-200+T*500+240)*between(Y,300,420),226,16)':
      g='if(between(X,-200+T*500,-200+T*500+240)*between(Y,300,420),35,20)':
      b='if(between(X,-200+T*500,-200+T*500+240)*between(Y,300,420),26,24)'[v1];

  color=c=black:s=1280x720:r=30:d=1.5,format=gbrp,
  geq=r='if(between(X,880,1140)*between(Y,620-T*300,620-T*300+140),15,243)':
      g='if(between(X,880,1140)*between(Y,620-T*300,620-T*300+140),19,238)':
      b='if(between(X,880,1140)*between(Y,620-T*300,620-T*300+140),25,228)'[v2];

  color=c=black:s=1280x720:r=30:d=1.5,format=gbrp,
  geq=r='if(between(X,140,140+900*T/1.5)*between(Y,340,380),243,226)':
      g='if(between(X,140,140+900*T/1.5)*between(Y,340,380),238,35)':
      b='if(between(X,140,140+900*T/1.5)*between(Y,340,380),228,26)'[v3];

  [v1][v2][v3]concat=n=3:v=1:a=0,format=yuv420p[v]" -map "[v]" \
  -c:v libx264 -crf 18 -movflags +faststart "$out"

echo "wrote $out"
