"""Mux a contiguous score interval. Chapters and samples share a rational timeline."""
from score import *
import argparse,subprocess,tempfile,math,os
def assemble(folder,out,lo=0,hi=54):
    rows=[(0,'Prelude • 転倒の庭')]+[(x['start'],x['name'])for x in SCENES]+[(END,'Unison • 六重奏'),(DURATION,'')]
    assert 0<=lo<hi<=54
    start=rows[lo][0]
    length=rows[hi][0]-start
    with tempfile.TemporaryDirectory(dir=ROOT)as tmp:
        files=Path(tmp)/'shots.txt'
        files.write_text(''.join(f"file '{Path(folder).resolve()}/{j:02}.mp4'\n"for j in range(lo,hi)))
        meta=Path(tmp)/'score.ffmeta'
        meta.write_text(';FFMETADATA1\ntitle=転倒の庭  /  The Garden of Inversions\n'+''.join(
            f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={(rows[j][0]-start)*1000}\nEND={(rows[j+1][0]-start)*1000}\ntitle={rows[j][1]}\n'for j in range(lo,hi)))
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(files),'-ss',str(start),'-t',str(length),'-i','sound.wav','-i',str(meta),'-map','0:v','-map','1:a','-map_metadata','2','-map_chapters','2','-c:v','copy','-c:a','aac','-b:a','320k','-movflags','+faststart',out],check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder');p.add_argument('out')
    p.add_argument('--lo',type=int,default=0);p.add_argument('--hi',type=int,default=54)
    a=p.parse_args()
    assemble(a.folder,a.out,a.lo,a.hi)
