"""Build from any working directory, using the included mix or composing it again."""
import argparse,subprocess as sp,sys,os
from pathlib import Path
from story import cuts,cast,marks
def timecode(frame):
    s,f=divmod(frame,30)
    return f'{s//60:02d}:{s%60:02d}.{f:02d}'
def index():
    table=['開始(MM:SS.FF)\t終了(MM:SS.FF)\t章\t背景\t演出\t発言者\t本文']
    chapters={v:k for k,v in marks.items()}
    chapter=''
    for c in cuts:
        if c.at in chapters:chapter=chapters[c.at]
        table.append('\t'.join([timecode(c.at),timecode(c.at+c.n),chapter,c.stage,c.fx,cast.get(c.actor,'システム' if c.actor else ''),c.line.replace('|',' ／ ')]))
    Path('../cuts.tsv').write_text('\n'.join(table)+'\n',encoding='utf-8-sig')
if __name__=='__main__':
    os.chdir(Path(__file__).resolve().parent)
    cli=argparse.ArgumentParser()
    cli.add_argument('--compose',action='store_true',help='Rebuild the soundtrack with FluidSynth')
    cli.add_argument('--check',action='store_true',help='Verify the completed MP4')
    cli.add_argument('--index-only',action='store_true',help='Write the cut list without encoding')
    cli.add_argument('--preview',action='store_true',help='Generate seven proof sheets without encoding')
    opt=cli.parse_args()
    index()
    if opt.index_only:sys.exit()
    if opt.preview:
        sp.run([sys.executable,'movie.py','--preview'],check=True);sys.exit()
    if opt.compose:sp.run([sys.executable,'audio.py'],check=True)
    else:sp.run(['ffmpeg','-loglevel','error','-y','-i','assets/mix.flac','-c:a','pcm_s16le','../audio.wav'],check=True)
    sp.run([sys.executable,'movie.py'],check=True)
    if opt.check:sp.run([sys.executable,'check.py'],check=True)

