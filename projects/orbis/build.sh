#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
g++ -fPIC -shared -O3 -ffast-math -march=native draw.cpp -o draw.so
if [ ! -s score.wav ]; then
    python3 score.py
fi
if [ "$#" -eq 0 ]; then
    set -- 0 150 300 450
fi
for start in "$@"; do
    case "$start" in
        0|150|300|450) python3 film.py render "$start" "$((start+150))" ;;
        mux) ;;
        *) echo 'Use 0, 150, 300, 450 or mux' >&2; exit 1 ;;
    esac
done
for t in 0 150 300 450; do
    if [ ! -s "clip$t.mp4" ]; then
        echo "To build the full film also render section $t."
        exit 0
    fi
    test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "clip$t.mp4")" = 4500
done
printf "file 'clip%s.mp4'\n" 0 150 300 450 > clips.txt
ffmpeg -loglevel error -y -f concat -safe 0 -i clips.txt -i score.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -ar 48000 -movflags +faststart -metadata title='オルビス・アエテルナ ― 仕様外の男 ―' Orbis-Aeterna.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,duration,nb_frames,sample_rate,channels,avg_frame_rate:format=duration,size -of json Orbis-Aeterna.mp4
