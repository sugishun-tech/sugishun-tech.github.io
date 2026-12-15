from PIL import Image
import sys,subprocess
n=int(sys.argv[1])
frames=sys.argv[2:]
subprocess.run(['./film','still']+frames,check=True)
out=Image.new('RGB',(480*n,270*((len(frames)+n-1)//n)))
for i,v in enumerate(frames):
 out.paste(Image.open('build/'+v+'.ppm').resize((480,270)),(480*(i%n),270*(i//n)))
out.save('build/view.jpg',quality=93)
