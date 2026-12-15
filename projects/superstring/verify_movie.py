"""Decode the result, verify media parameters and chapter boundaries."""
import json,subprocess,pathlib,sys,hashlib
from PIL import Image
p=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else 'Superstring.mp4')
def run(*args):
 return subprocess.check_output(args)
meta=json.loads(run("ffprobe","-v","error","-show_streams","-show_chapters","-show_format","-of","json",p))
v,a=meta['streams'][:2]
print(meta['format']['duration'],v['width'],v['height'],v['r_frame_rate'],v['nb_frames'],a['sample_rate'],a['channels'],v['codec_name'],a['codec_name'])
assert float(meta['format']['duration'])==600
assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1920,1080,'24/1',14400)
assert a['sample_rate']=='48000' and a['channels']==2
assert float(a['duration'])==float(v['duration'])==600
starts=[0,40,90,150,200,250,300,360,420,500,550]
assert [float(c['start_time']) for c in meta['chapters']]==starts
for c in meta['chapters']:print(c['start_time'],c['tags']['title'])
pathlib.Path('build').mkdir(exist_ok=True)
subprocess.run(['ffmpeg','-xerror','-v','error','-i',p,'-map','0:v:0','-map','0:a:0','-vf','select=eq(mod(n\\,240)\\,120),scale=384:216,tile=5x12','-fps_mode','vfr','-c:v','png','-c:a','pcm_s16le','-y','-f','matroska','build/audit.mkv'],check=True)
subprocess.run(['ffmpeg','-v','error','-i','build/audit.mkv','-frames:v','1','-y','build/sheet.png'],check=True)
sheet=Image.open('build/sheet.png')
for j in range(12):
 for i in range(5):
  assert sheet.crop((384*i,216*j,384*(i+1),216*(j+1))).convert('L').getextrema()[1]>100
with p.open('rb') as f:print('sha256',hashlib.file_digest(f,'sha256').hexdigest())
