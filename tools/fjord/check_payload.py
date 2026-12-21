#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare terrain, release PCK, ABI set, notices and Android arm64 code.
Usage: python3 tools/fjord/check_payload.py full.apk lite.apk
No SDK required. Use apksigner/zipalign separately for signature and alignment.
"""
import argparse, hashlib, struct
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[2]
def digest(data):
    return hashlib.sha256(data).hexdigest()

def arm_code(data):
    """Read the executable text section for comparison without using NDK tools."""
    assert data[:6]==b'\x7fELF\x02\x01'
    shoff=struct.unpack_from('<Q',data,40)[0]
    size,n,index=struct.unpack_from('<HHH',data,58)
    headers=[struct.unpack_from('<IIQQQQIIQQ',data,shoff+size*i) for i in range(n)]
    def part(h):
        return data[h[4]:h[4]+h[5]]
    ns=part(headers[index])
    return next(part(h) for h in headers if ns[h[0]:h[0]+6]==b'.text\0')
def read(apk,full):
    with ZipFile(apk) as z:
        assert z.testzip() is None,apk.name
        names=z.namelist()
        assert len(names)==len(set(names))
        assert z.getinfo("assets/fjord.pck").compress_type==0
        expected={f"assets/fjord/world{k:02}.bin" for k in range(1,60) if k!=2}
        packed={s for s in names if s.startswith("assets/fjord/world") and s.endswith(".bin")}
        assert packed==expected,(apk.name,sorted(expected-packed),sorted(packed-expected))
        hashes=set()
        for item in sorted(packed):
            data=z.read(item)
            assert data==(ROOT/"app/src/main"/item).read_bytes()
            assert data[:4]==b'ATW2' and struct.unpack_from('<i',data,12)[0]==int(item[-6:-4]),item
            hashes.add(digest(data))
        assert len(hashes)==58
        print("58 unique region payloads plus Icebreak Fjord")
        classic={f"assets/maps/{k}-{kind}.png" for k in (range(1,60) if full else (40,48))
                 for kind in ("map","image")}
        if full:classic.update(f"assets/maps/{k}-tile{i}.png" for k in range(50,60) for i in range(4))
        maps={s for s in names if s.startswith("assets/maps/") and s.split("/")[-1][0].isdigit()}
        assert maps==classic,(apk.name,sorted(classic-maps),sorted(maps-classic))
        for name in sorted(classic):
            original=(ROOT/"app/src/main"/name).read_bytes()
            assert z.read(name)==original,name
            if name.split("/")[-1].startswith(("40-","48-")):print(name,digest(original))
        print(59 if full else 2,"original classic map pairs")
        for name in ('assets/fjord/arena.bin','assets/fjord.pck'):
            raw=z.read(name)
            assert raw==(ROOT/'app/src/main'/name).read_bytes(),name
            print(name,len(raw),digest(raw))
        for name in ['NotoSansSC-OFL.txt','GPL-3.0.txt','Godot-MIT.txt','Godot-third-party.txt']:
            assert z.read('assets/licenses/'+name)
        wanted={'arm64-v8a','armeabi-v7a','x86','x86_64'} if full else {'arm64-v8a'}
        for suffix in ('/libnativeinterface.so','/libgodot_android.so'):
            assert {n.split('/')[1] for n in names if n.endswith(suffix)}==wanted
        text=arm_code(z.read('lib/arm64-v8a/libnativeinterface.so'))
        print('arm64-v8a JNI .text',len(text),digest(text))
        return digest(text)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('full',type=Path)
    parser.add_argument('lite',type=Path)
    a=parser.parse_args()
    assert read(a.full,True)==read(a.lite,False)
    print('OK - same 59 arenas, PCK and arm64 native code')
