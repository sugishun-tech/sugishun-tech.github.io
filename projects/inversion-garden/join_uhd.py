"""Create a single 4K MP4 without re-encoding. Requires only Python and FFmpeg.
Usage: python3 join_uhd.py /path/to/four/movies
"""
from pathlib import Path
import tempfile, sys, subprocess,json
def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',str(path)]))
def join(folder):
    folder=Path(folder).resolve()
    source=Path(__file__).resolve().with_name('score.m4a')
    if not source.exists():source=folder/'Inversion-Garden.mp4'
    assert len(probe(source)['chapters'])==54
    out=folder/'Inversion-Garden-4K.mp4'
    assert not out.exists(),f'File already exists: {out}'
    files=[folder/f'Inversion-Garden-UHD-{i}.mp4'for i in range(1,5)]
    for f,duration in zip(files,[95,86,124,99]):
        data=probe(f);s=data['streams'][0]
        assert int(s['nb_frames'])==duration*60 and float(s['duration'])==duration
        assert s['width']==3840
    # Keep a continuous audio track to avoid AAC filter-bank boundaries.
    text=''.join("file '"+p.name+"'\n"for p in files)
    with tempfile.NamedTemporaryFile('w',suffix='.txt',dir=folder,delete=False)as f:
        f.write(text)
    try:
        subprocess.run(['ffmpeg','-v','error','-n','-copyts','-f','concat','-safe','0','-i',f.name,
            '-i',str(source),'-map','0:v:0','-map','1:a:0','-map_metadata','1','-map_chapters','1',
            '-c','copy','-video_track_timescale','60000','-movflags','+faststart',str(out)],check=True)
    finally:Path(f.name).unlink()
    data=probe(out)
    assert len(data['chapters'])==54 and int(data['streams'][0]['nb_frames'])==24240
    assert all(float(s['duration'])==404.0 and float(s['start_time'])==0.0 for s in data['streams'][:2])
    print(out)
if __name__=='__main__':join(sys.argv[1] if len(sys.argv)>1 else '.')
