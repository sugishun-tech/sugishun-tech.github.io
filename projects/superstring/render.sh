#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
build(){
 mkdir -p build
 python3 type.py
 g++ -std=c++17 -O3 -march=native -ffast-math film.cpp -o film
}
part(){
 echo "$(date -u +%T) start $1"
 ./film "$1" "$2" | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -framerate 24 -i - -filter_threads 1 -vf scale=out_color_matrix=bt709,format=yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -threads 2 -preset veryfast -crf 16 -g 120 -an -movflags faststart "build/$1.mp4"
 echo "$(date -u +%T) done $1"
}
join(){
 for i in 0 40 90 150 200 250 300 360 420 500 550; do echo "file '$i.mp4'"; done >build/list
 ffmpeg -loglevel error -y -f concat -safe 0 -i build/list -i score.wav -i chapters.ffmeta -map 0:v -map 1:a -map_metadata 2 -map_chapters 2 -c:v copy -c:a aac -b:a 256k -movflags faststart Superstring.mp4
}
case "${1:-all}" in
 build) build;;
 part) part "$2" "$3";;
 join) join;;
 all) build; python3 score.py score.wav
 for pair in '0 40' '40 90' '90 150' '150 200' '200 250' '250 300' '300 360' '360 420' '420 500' '500 550' '550 600';do part $pair;done
 join;;
 *) exit 1;;
esac
