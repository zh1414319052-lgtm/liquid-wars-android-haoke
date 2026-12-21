# SPDX-License-Identifier: GPL-3.0-or-later
"""Keep the static PBR and contact lighting as a single sRGB atlas.
This does not include a single cell, drop, hazard or moving part."""
from roster import *
from PIL import Image
import hashlib
def coat(r):
 tag=r['tag'];src=OUTPUT/tag/'uv.png'
 tex=Image.open(src).convert('RGB')
 if tex.width*14!=tex.height*25:raise ValueError(tex.size)
 dest=GFX/('earth'+tag+'.webp')
 tex.save(dest,quality=95,method=5,exact=True)
 meta=SCENES/(tag+'.json')
 data=json.loads(meta.read_text());data.update(terrain_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),atlas_resolution=list(tex.size))
 meta.write_text(json.dumps(data,ensure_ascii=False,indent=2))
 print('LIGHTMAP',tag,tex.size,dest.stat().st_size,flush=True)
if __name__=='__main__':
 for row in selected():coat(row)
