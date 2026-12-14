"""Measure the exported media, rather than encoder settings."""
import hashlib, subprocess, sys, json, re, wave
from fractions import Fraction
from pathlib import Path
import numpy as np
from score import SCENES,END,DURATION
def run(*args):
    return subprocess.check_output(list(map(str,args)),text=True)
def probe(name,lo,hi,width,decode=True):
    name=Path(name)
    offsets=[0]+[x['start'] for x in SCENES]+[END,DURATION]
    seconds=offsets[hi]-offsets[lo]
    data=json.loads(run('ffprobe','-v','error','-show_format','-show_streams','-show_chapters','-of','json',name))
    video,audio=data['streams'][:2]
    fps=Fraction(video['avg_frame_rate'])
    frames=int(video['nb_frames'])
    assert int(video['width'])==width and int(video['height'])==width*9//16
    assert frames==seconds*fps and int(audio['sample_rate'])==48000 and int(audio['channels'])==2
    assert float(video['start_time'])==float(audio['start_time'])==0
    assert float(video['duration'])==float(audio['duration'])==seconds
    chapters=data['chapters']
    assert len(chapters)==hi-lo
    for idx,ch in enumerate(chapters,lo):
        for key,delta in (('start_time',0),('end_time',1)):
            assert float(ch[key])==offsets[idx+delta]-offsets[lo]
    pts=run('ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts','-of','csv=p=0',name)
    pts=sorted(int(x) for x in pts.splitlines())
    tb=Fraction(video['time_base'])
    assert len(pts)==frames and all(p*tb==i/fps for i,p in enumerate(pts))
    with name.open('rb')as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    res={'file':name.name,'sha256':digest,'bytes':name.stat().st_size,'seconds':seconds,'chapters':hi-lo,
        'frames':frames,'width':width,'height':video['height'],'fps':int(fps),'video_codec':video['codec_name'],
        'audio_codec':audio['codec_name'],'sample_rate':int(audio['sample_rate']),'channels':int(audio['channels']),
        'aac_bps':int(audio['bit_rate']),'pts_all_frames':'PASS','chapter_times':'PASS','A_V_duration_difference':0}
    if decode:
        cmd=['ffmpeg','-xerror','-v','error','-threads','2','-i',str(name),'-an','-filter_threads','1','-vf','scale=144:80:flags=fast_bilinear,format=gray','-pix_fmt','gray','-f','rawvideo','-']
        with subprocess.Popen(cmd,stdout=subprocess.PIPE)as proc:
            vals=[]
            while True:
                block=proc.stdout.read(144*80*60)
                if not block:break
                vals.extend(np.frombuffer(block,dtype='u1').reshape(-1,144*80).mean(axis=1))
            assert not proc.wait() and len(vals)==frames
        res['decoded_frames']=len(vals)
        res['max_change_in_mean_luma_8bit']=round(float(np.abs(np.diff(vals)).max()),4)
        cmd=['ffmpeg','-nostats','-v','info','-i',str(name),'-vn','-af','ebur128=peak=true:framelog=verbose','-f','null','-']
        m=subprocess.run(cmd,check=True,capture_output=True,text=True).stderr
        res['loudness_LUFS']=float(re.findall(r'I:\s+([-\d.]+) LUFS',m)[-1])
        res['true_peak_dBTP']=float(re.findall(r'Peak:\s+([-\d.]+) dBFS',m)[-1])
        res['loudness_range_LU']=float(re.findall(r'LRA:\s+([-\d.]+) LU',m)[-1])
    out=json.dumps(res,indent=2)+'\n'
    Path(name.stem+'-probe.json').write_text(out)
    print(out,flush=True)
    return res
if __name__=='__main__':
    probe(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),'--quick' not in sys.argv)
