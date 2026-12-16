"""Offline recorder. The script uses a fixed 24 Hz clock, never wall time."""
from pathlib import Path
from argparse import ArgumentParser
import time, subprocess, tempfile
from concurrent.futures import ProcessPoolExecutor
from gui import W, H, Canvas
from score import events, DURATION
from film import frame, scene, overlay, wallpaper

FPS=24

def frames(start,end):
    """Cache the framebuffer when only the hardware pointer changes."""
    old=None
    for i in range(start,end):
        t=i/FPS
        # Firmware, playback, gaze and the final collapse have continuous motion.
        rate=1 if (t<22 or 69<t<73 or 121<=t<134 or 160<=t<165 or 207<=t<236 or 255<=t<257 or 366<t<396 or 594<=t) else 2
        ts=(i//rate*rate)/FPS
        if ts!=old:
            bg=scene(ts)
            old=ts
        c=Canvas(bg)
        overlay(c,t)
        yield c.im

def encode(filename, start, stop, threads):
    # Raw frames stream to FFmpeg without a folder of individual PNG files.
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}',
         '-framerate',str(FPS),'-i','pipe:0']
    cmd+=['-filter_threads','1','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
          '-c:v','libx264','-threads',str(threads),'-preset','veryfast','-crf','15','-g','144',
          '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
          '-movflags','+faststart','-metadata','title=汀 4.1  —  夜勤  |  存在しないOSの操作記録',str(filename)]
    now=time.monotonic()
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
        for j,im in enumerate(frames(start,stop),1):
            ff.stdin.write(im.tobytes())
            if j%240==0 or j==stop-start:
                print(f'{(j+start)/FPS:.1f} / {stop/FPS:.1f} s   {j/(time.monotonic()-now):.1f} fps',flush=True)
        ff.stdin.close()
        if ff.wait():raise RuntimeError('FFmpeg failed')

def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('-o','--output',type=Path,default=Path('Migiwa.mp4'))
    ap.add_argument('--start',type=float,default=0)
    ap.add_argument('--end',type=float,default=DURATION)
    ap.add_argument('--still',type=float,help='Save a single PNG at this timestamp and exit.')
    ap.add_argument('--wav',type=Path,help='Reuse an existing full-length PCM track')
    ap.add_argument('--silent',action='store_true')
    ap.add_argument('-j','--jobs',type=int,default=4,choices=range(1,9))
    a=ap.parse_args()
    if a.still is not None:
        if not 0<=a.still<DURATION:ap.error('still time must be in [0, 600)')
        frame(a.still).save(a.output.with_suffix('.png'))
        return
    start,end=round(a.start*FPS),round(a.end*FPS)
    if not 0<=start<end<=DURATION*FPS:ap.error('Invalid time span')
    with tempfile.TemporaryDirectory() as d:
        wav=a.wav
        if a.silent:wav=None
        elif not wav:
            from audio import make_audio
            wav=Path(d)/'room.wav'
            print('Synthesizing stereo…',flush=True)
            make_audio(wav,DURATION,events)
        wallpaper()
        # Interior cuts lie on six-second GOP boundaries. Timestamps stay exact.
        cuts=sorted({start,end}|{k for j in range(1,a.jobs)
                 if start<(k:=144*round((start+(end-start)*j/a.jobs)/144))<end})
        parts=[Path(d)/f'part{i}.mp4' for i in range(len(cuts)-1)]
        with ProcessPoolExecutor(a.jobs) as pool:
            jobs=[pool.submit(encode,f,x,y,max(2,6//a.jobs)) for f,x,y in zip(parts,cuts,cuts[1:])]
            for job in jobs:job.result()
        playlist=Path(d)/'concat.txt'
        playlist.write_text(''.join(f'file {f.name}\n' for f in parts))
        cmd=['ffmpeg','-v','error','-y','-f','concat','-i',str(playlist)]
        if wav:
            cmd+=['-ss',str(start/FPS),'-t',str((end-start)/FPS),'-i',str(wav),
                  '-af','volume=7dB,alimiter=limit=0.8:level=false:latency=true:release=125',
                  '-c:a','aac','-b:a','192k','-metadata:s:a:0','language=jpn']
        subprocess.run(cmd+['-c:v','copy','-movflags','+faststart',str(a.output)],check=True)
if __name__=='__main__':main()
