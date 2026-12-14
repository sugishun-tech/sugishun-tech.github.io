"""Optional re-build using Debian fonts-noto-cjk + fontTools."""
from fontTools import subset
from fontTools.ttLib import TTFont
from pathlib import Path
from string import ascii_letters,digits,punctuation
letters=set(''.join(s.read_text() for s in Path('.').glob('*.py'))+ascii_letters+digits+punctuation+'　 ')
letters={c for c in letters if c.isprintable() or c=='　'}
for filename,source in zip(['gothic','mincho','regular'],['NotoSansCJK-Bold','NotoSerifCJK-Bold','NotoSansCJK-Regular']):
    font=TTFont('/usr/share/fonts/opentype/noto/'+source+'.ttc',fontNumber=0)
    missing=letters-set(map(chr,font.getBestCmap()))
    print(filename, 'missing:',missing,flush=True)
    options=subset.Options()
    options.name_IDs=['*']
    options.name_languages=['*']
    options.layout_features=['kern','ccmp','locl']
    cutter=subset.Subsetter(options)
    cutter.populate(text=''.join(sorted(letters)))
    cutter.subset(font)
    font.save('assets/'+filename+'.otf')

