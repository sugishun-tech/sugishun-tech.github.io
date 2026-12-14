"""Build the offline trace reader from the very same JSON records."""
from score import *
def atlas():
    doc=read()
    tracks=[]
    for sc,t in zip(SCENES,doc['scenes']):
        tracks.append(dict(**t,meta=sc,stable=sc['fn'] in STABLE,ms=[round(x*1000)for x in timing(t,sc['dur'])]))
    for i,t in enumerate(doc['end']):
        sc=dict(start=END,name='終曲  /  '+NAMES[t['fn']],jp='同じ32要素から始まる六重奏。',ch=8)
        tracks.append(dict(**t,meta=sc,stable=t['fn']in STABLE,ms=[round(1500+x*1000)for x in timing(t,23)]))
    page=Path('reader.in').read_text().replace('/*DATA*/',json.dumps(tracks,ensure_ascii=False,separators=(',',':')))
    Path('Trace-Atlas.html').write_text(page)
if __name__=='__main__':atlas()
