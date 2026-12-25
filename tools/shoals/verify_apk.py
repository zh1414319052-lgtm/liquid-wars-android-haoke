#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify a universal release package against the files it was built from.
Run after tools/fjord/pack.sh and :fjordLite:assembleRelease. The content
checks use only Python's standard library. Android build tools check the
signature, package id and permissions separately.
"""
from pathlib import Path
import json, hashlib, io, zipfile, struct, sys, re
from pack_receipt import RECEIPT, source_files
root=Path(__file__).resolve().parents[2]
apk=Path(sys.argv[1])
def digest(b):return hashlib.sha256(b).hexdigest()
def valid(v,what):
 if not v:raise ValueError(what)
ABIS={'arm64-v8a':(2,183),'x86_64':(2,62),'armeabi-v7a':(1,40),'x86':(1,3)}
def load_elf(name,blob):
 abi=name.split('/')[1]
 valid(abi in ABIS and blob.startswith(b'\x7fELF') and blob[5]==1,name+' format')
 word,machine=ABIS[abi]
 valid(blob[4]==word and struct.unpack_from('<H',blob,18)[0]==machine,name+' architecture')
 wide=word==2
 offset=struct.unpack_from('<Q' if wide else '<I',blob,32 if wide else 28)[0]
 size,n=struct.unpack_from('<HH',blob,54 if wide else 42)
 seg=[]
 for i in range(n):
  entry=struct.unpack_from('<IIQQQQQQ' if wide else '<IIIIIIII',blob,offset+i*size)
  if entry[0]!=1:continue
  where,virt=entry[2:4] if wide else entry[1:3]
  align=entry[-1]
  pagesize=16384 if wide else 4096
  valid(align>=pagesize and (virt-where)%pagesize==0,name+' PT_LOAD alignment')
  seg.append(align)
 valid(bool(seg),name+' no loadable segments')
 return {'sha256':digest(blob),'align':seg}
def inspect_pack(raw):
 v,major,minor,patch,flags,base,index=struct.unpack_from('<IIIIIQQ',raw,4)
 valid(raw[:4]==b'GDPC' and (v,major,minor,patch)==(4,4,7,2) and flags==2,'expected installed Godot binary format')
 src=io.BytesIO(raw);src.seek(index)
 paths={}
 for i in range(struct.unpack('<I',src.read(4))[0]):
  size=struct.unpack('<I',src.read(4))[0]
  valid(size<2048,'engine path length')
  name=src.read(size).rstrip(b'\0').decode()
  offset,count,_,mode=struct.unpack('<QQ16sI',src.read(36))
  valid(name not in paths and mode==0 and count>0 and base+offset+count<=index,name)
  paths[name]=memoryview(raw)[base+offset:base+offset+count]
 valid(not any(k.startswith(('preview/','worlds/','build/','scripts/')) for k in paths),'old or developer content')
 valid(all('shoals/'+name+'.gdc' in paths for name in ('match','waters','hud','fireworks','vault','roster','field_notes','glimpse','relief')),'missing game code')
 valid(all('shoals/'+name+'.gdshader' in paths for name in ('terrain','electro','edge','flare','streamer','sigil','spark_gap','prism')),'missing effects')
 for name,item in paths.items():
  if name.startswith('shoals/') and name.endswith('.gdshader'):
   valid((root/'app/fjord'/name).read_bytes()==item,'shader mismatch '+name)
  if name.endswith('.import'):
   targets=re.findall(r'path(?:\.\w+)?="res://([^"]+)"',item.tobytes().decode(),flags=re.M)
   valid(targets and all(p in paths for p in targets),name+' missing import')
 cargo='shoals/cargo.glb'
 valid(cargo+'.import' in paths,'missing model cabinet')
 route=re.search(r'path="res://([^"]+)"',paths[cargo+'.import'].tobytes().decode()).group(1)
 scn=root/'app/fjord'/route
 receipt=json.loads(RECEIPT.read_text())
 valid(digest(raw)==receipt['pack'],'export hash mismatch. Run tools/fjord/pack.sh after edits')
 valid(dict(source_files())==receipt['source'],'Godot sources differ from export')
 valid(digest(paths[route])==receipt['imported'][route],'different model cabinet')
 if scn.is_file():valid(digest(scn.read_bytes())==digest(paths[route]),'different model in local cache')
 glb=(root/'app/fjord'/cargo).read_bytes()
 gltf=json.loads(glb[20:20+struct.unpack_from('<I',glb,12)[0]])
 meshes={n['name']:n['mesh'] for n in gltf['nodes'] if 'mesh' in n}
 valid(set(meshes)=={f'Drop{i:02d}' for i in range(23)} and set(meshes.values())==set(range(23)) and len(gltf['meshes'])==23,'model roster')
 fields={name:digest(blob) for name,blob in paths.items() if name.startswith('mobile/')}
 valid(set(fields)=={f'mobile/field{n:02d}.scn' for n in range(1,51)},'field count')
 valid(len(set(fields.values()))==50,'duplicated field')
 for name,value in fields.items():
  valid(digest((root/'app/fjord'/name).read_bytes())==value,name+' does not match mobile scene')
 for name,extension,series in [('tools','png',range(1,51)),('cards','webp',range(1,51)),('radar','png',range(1,51)),('icons','png',range(23))]:
  folder='shoals/'+name+'/'
  valid({p for p in paths if p.startswith(folder)}=={f'{folder}{n:02d}.{extension}.import' for n in series},folder)
 cues=sorted(p for p in paths if p.startswith('audio/circuit/') and p.endswith('.import'))
 valid(len(cues)==36,'effect cue count')
 return dict(engine='4.7.2',sha256=digest(raw),files=len(paths),models=len(meshes),cargo=digest(paths[route]),cues=len(cues),fields=fields)
def validate():
 with zipfile.ZipFile(apk)as z:
  valid(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'invalid zip')
  files=set(z.namelist())
  catalog={'assets/maps/blank-map.png','assets/maps/random-map.png'}
  catalog.update(f'assets/maps/{i}-{j}.png'for i in range(1,60)for j in ['image','map'])
  catalog.update(f'assets/maps/{i}-tile{j}.png'for i in range(50,60)for j in range(4))
  valid({p for p in files if p.startswith('assets/maps/')}==catalog,'conquest maps and classic pair')
  expedition={str(p.relative_to(root/'app/src/main')) for d in ('expedition','garden3d')
              for p in (root/'app/src/main/assets'/d).rglob('*') if p.is_file() and not p.name.startswith('.')}
  valid({'assets/garden3d/arena-map.png','assets/garden3d/height.bin','assets/expedition/black-hole.png'}<=expedition,'expedition source assets')
  valid({p for p in files if p.startswith(('assets/garden3d/','assets/expedition/'))}==expedition,'expedition data')
  expedition.add('assets/battle.pck')
  valid(z.getinfo('assets/battle.pck').compress_type==zipfile.ZIP_STORED,'expedition pack is not seekable')
  battle=z.read('assets/battle.pck')
  valid(battle.startswith(b'GDPC') and all(p in battle for p in [b'battle.gdc',b'battle_vfx.gdc',b'gravity.gdshader',b'mainland.glb.import']) and b'tests/' not in battle,'expedition render resources')
  valid({p for p in files if p.startswith('assets/shoals/')}==
        {f'assets/shoals/bay{n:02d}.bin'for n in range(1,51)},'terrain payloads')
  valid(not any(p.endswith(('.jks','.keystore','.pem','.p12','.blend')) for p in files),'building material in APK')
  valid({'assets/licenses/LICENSE','assets/licenses/NotoSansSC-OFL.txt','assets/licenses/Godot-MIT.txt'}<=files,'missing license')
  cards={f'assets/room-cards/{i:02}.webp' for i in range(1,51)}
  valid({p for p in files if p.startswith('assets/room-cards/')}==cards,'multiplayer lobby maps')
  for file in cards:
   valid(z.read(file)==(root/'app/fjord/shoals/cards'/Path(file).name).read_bytes(),file+' source mismatch')
  support='assets/support/wechat-appreciation.jpg'
  valid(support in files and z.read(support)==(root/'app/src/main'/support).read_bytes(),'legacy support screen')
  images={}
  for name in sorted(files):
   if not name.startswith(('assets/shoals/','assets/maps/')) and name not in expedition:continue
   raw=z.read(name)
   valid((root/'app/src/main'/name).read_bytes()==raw,name+' source mismatch')
   images[name]=digest(raw)
  valid(len({v for k,v in images.items() if k.startswith('assets/shoals/')})==50,'installed bays are not distinct')
  valid(len({images['assets/maps/%d-map.png'%i] for i in range(1,60)})==59,'installed conquest maps are not distinct')
  pck='assets/fjord.pck'
  valid(z.getinfo(pck).compress_type==zipfile.ZIP_STORED,'PCK should be seekable')
  raw=z.read(pck)
  valid(digest(raw)==digest((root/'app/src/main'/pck).read_bytes()),'package differs from current engine build')
  engine=inspect_pack(raw)
  native={n:load_elf(n,z.read(n))for n in sorted(files) if n.startswith('lib/') and n.endswith('.so')}
  valid({n.split('/')[1] for n in native}==set(ABIS),'ABI coverage')
  for abi in ABIS:
   valid(all('lib/'+abi+'/lib'+s+'.so'in native for s in ['godot_android','nativeinterface','c++_shared','ode']),'missing runtime '+abi)
 return dict(apk=digest(apk.read_bytes()),bytes=apk.stat().st_size,native=native,assets=images,engine=engine)
if __name__=='__main__':
 data=validate()
 if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(data,indent=2)+'\n')
 print('OK · 50 distinct 3D scenes and collision pairs · expedition, 59 conquest maps and 2 originals · 23 models, 36 audio cues · four ABIs, 16K aligned 64-bit code ·',data['apk'])
