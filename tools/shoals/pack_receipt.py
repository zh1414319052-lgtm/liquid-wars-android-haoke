#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Store the Godot input and output hashes. Build caches are never distributed."""
from pathlib import Path
import hashlib, json, re, unicodedata
ROOT=Path(__file__).resolve().parents[2]
G=ROOT/'app/fjord'
RECEIPT=ROOT/'docs/game/shoals/export-hashes.json'
def digest_file(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def source_files():
 for p in sorted(G.rglob('*')):
  key=p.relative_to(G)
  if any(k.startswith('.') for k in key.parts) or not p.is_file():continue
  if p.suffix in ('.tmp','.bak','.old','.log','.pyc') or p.name.endswith(('-m.png','-med.png','-small.png')):continue
  yield unicodedata.normalize('NFC',key.as_posix()),digest_file(p)
def capture():
 model=G/'shoals/cargo.glb.import'
 path=re.search(r'path="res://(\.godot/imported/cargo\.glb-[a-f0-9]+\.scn)"',model.read_text()).group(1)
 data={'pack':digest_file(ROOT/'app/src/main/assets/fjord.pck'),'imported':{path:digest_file(G/path)},'source':dict(source_files())}
 RECEIPT.parent.mkdir(exist_ok=True,parents=True)
 tmp=RECEIPT.with_suffix('.tmp')
 tmp.write_text(json.dumps(data,ensure_ascii=False,indent=1,sort_keys=True)+'\n')
 tmp.replace(RECEIPT)
 print('Source and PCK receipt',len(data['source']),data['pack'])
if __name__=='__main__':capture()
