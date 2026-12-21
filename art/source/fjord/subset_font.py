#!/usr/bin/env python3
"""Build the offline UI family. Supply a Noto Sans SC variable TTF (SIL OFL 1.1)."""
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[3]
project=root/'app'/'fjord'
dest=project/'fonts'
dest.mkdir(exist_ok=True)
s=''.join(p.read_text(encoding='utf-8') for p in (project/'shoals').rglob('*.gd'))
codepoints=set(range(32,127))|{ord(c) for c in s if ord(c)>=160}
src=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('NotoSansSC[wght].ttf')
for w in [450,740]:
    f=TTFont(src,recalcTimestamp=False)
    missing=codepoints-set(f.getBestCmap())
    if missing:raise ValueError('Missing '+''.join(chr(c) for c in missing))
    options=subset.Options()
    options.layout_features=['kern','liga']
    options.name_IDs=['*']
    sub=subset.Subsetter(options)
    sub.populate(unicodes=codepoints)
    sub.subset(f)
    instantiateVariableFont(f,{'wght':w},inplace=True,overlap=False,updateFontNames=False)
    for n in f['name'].names:
        if n.nameID in (1,3,4,6,16,17):
            n.string=('FjordSC'+str(w)).encode(n.getEncoding())
    f.save(dest/f'FjordSC{w}.ttf')
    print(w,len(codepoints),'code points')
