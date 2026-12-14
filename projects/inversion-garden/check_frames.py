"""Reference-frame reproducibility check. No encoder or external images."""
from film import Light, shotframes, compile_engine, read
import hashlib, json
def take(doc):
    l=Light(1920)
    h=hashlib.sha256()
    for pixels in shotframes(1,l,doc,60):
        h.update(pixels)
    return h.hexdigest()
if __name__=='__main__':
    compile_engine()
    doc=read()
    a,b=take(doc),take(doc)
    assert a==b
    print(a,b)
    open('raw-frames.json','w').write(json.dumps(dict(scene='Bubble Sort',format='1920x1080 yuv420p',frames=480,tests=2,sha256=a),indent=2)+'\n')
