"""Sanity checks for the complete 10-minute cut. Pass a movie as argument."""
from pathlib import Path
import json
import subprocess
import sys

from film import frame
from score import DURATION, events, moves
from render import FPS
from audio import COMMANDS, KEYS, MOUSE


def check_project():
    assert all(0 <= t < DURATION and cue in COMMANDS + KEYS + MOUSE + ('disk',) for t, cue in events)
    assert events == sorted(events)
    assert all(p[0] <= q[3] <= q[0] for p, q in zip(moves, moves[1:]))
    for t in (0, 5, 17, 28, 36, 48, 73, 104, 125, 155, 201, 228, 247, 288,
              318, 354, 382, 402, 421, 454, 480, 502, 521, 550, 566, 589, 599):
        assert frame(t).size == (1920, 1080)
    print('Project OK')


def check_movie(path):
    data = subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path)
    ])
    streams = json.loads(data)['streams']
    v, a = streams
    assert (v['codec_name'], v['width'], v['height']) == ('h264', 1920, 1080)
    assert int(v['nb_frames']) == FPS * DURATION
    assert (a['codec_name'], a['channels'], a['sample_rate']) == ('aac', 2, '48000')
    for stream in streams:
        assert abs(float(stream['duration']) - DURATION) < 1 / FPS
        assert abs(float(stream['start_time'])) < 1 / FPS
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(path),
                    '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], check=True)
    print('Full decode OK')


if __name__ == '__main__':
    check_project()
    if len(sys.argv) > 1:
        check_movie(Path(sys.argv[1]))
