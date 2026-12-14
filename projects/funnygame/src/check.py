"""Full decode and comparison of one final-output frame for every cut."""
from pathlib import Path
import json,subprocess as sp
import numpy as np
from story import clock,cuts,marks
from movie import render,audit
def test(path='../Shobenjars.mp4'):
    audit()
    args=['ffprobe','-v','error','-show_streams','-show_format','-show_chapters','-of','json',path]
    info=json.loads(sp.check_output(args))
    v,a=info['streams'][:2]
    assert (v['codec_name'],v['pix_fmt'],v['width'],v['height'],v['r_frame_rate'])==('h264','yuv420p',1920,1080,'30/1')
    assert int(v['nb_frames'])==clock
    assert (a['codec_name'],int(a['sample_rate']),a['channels'])==('aac',48000,2)
    assert abs(float(a['duration'])-clock/30)<.04
    assert abs(float(v['duration'])-clock/30)<.01
    assert len(info['chapters'])==len(marks)
    assert [c['tags']['title'] for c in info['chapters']]==list(marks)
    print('duration',info['format']['duration'],'frames',v['nb_frames'],'size',info['format']['size'],'bytes')
    print('video',v['codec_name'],v['profile'],v['pix_fmt'],v['r_frame_rate'],v['color_space'])
    print('audio',a['codec_name'],a['profile'],a['sample_rate'],a['channels'],a['duration'])
    print('chapters',[(i['start_time'],i['tags']['title']) for i in info['chapters']])
    indices=[int(.71*c.n) for c in cuts]
    nums=[c.at+i for c,i in zip(cuts,indices)]
    predicates=[f'eq(n\\,{n})' for n in nums]
    select='+'.join('('+'+'.join(predicates[n:n+16])+')' for n in range(0,len(predicates),16))
    filt=f'select={select},scale=480:270:flags=neighbor:in_color_matrix=bt709,format=rgb24'
    args=['ffmpeg','-v','error','-xerror','-i',path,'-vf',filt,'-an','-fps_mode','passthrough','-f','rawvideo','-']
    scores=[]
    with sp.Popen(args,stdout=sp.PIPE) as p:
        for c,i in zip(cuts,indices):
            b=np.frombuffer(p.stdout.read(480*270*3),np.uint8).reshape(270,480,3)
            ref=np.asarray(render(c,i))
            scores.append(float(np.abs(b.astype('int16')-ref).mean()))
        assert not p.stdout.read()
        assert p.wait()==0
    print('mean absolute RGB differences per cut',len(scores),'avg',round(np.mean(scores),4),'max',round(max(scores),4),'at',np.argmax(scores))
    assert max(scores)<9
    sp.run(['ffmpeg','-v','error','-xerror','-i',path,'-vn','-f','null','-'],check=True)
    print('OK')
if __name__=='__main__':test()

