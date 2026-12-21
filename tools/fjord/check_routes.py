#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the actual shipped binary arena without rewriting the level."""
from pathlib import Path
import struct
import numpy as np
from scipy import ndimage

arena=Path(__file__).resolve().parents[2]/'app/src/main/assets/fjord/arena.bin'
raw=arena.read_bytes()
assert struct.unpack('<4sII',raw[:12])==(b'FJD1',1200,720)
wall=np.unpackbits(np.frombuffer(raw[12:],dtype=np.uint8),bitorder='little').reshape(720,1200).astype(bool)
assert wall[[0,-1]].all() and wall[:,[0,-1]].all()
for broken in [False,True]:
    water=~wall
    if broken:water[188:297,448:633]=False
    assert water[245,357] and water[481,478] and water[546,688]
    assert bool(water[242,540])!=broken
    dist=ndimage.distance_transform_edt(water)
    routes,n=ndimage.label(dist>20)
    spawn=routes[305,177]
    assert spawn and all(routes[z,x]==spawn for x,z in [(968,337),(357,245),(478,481),(688,546)])
    print('broken' if broken else 'open',int(water.sum()),'navigable cells',
          f'{100*water.mean():.3f}%', '40-cell passage to beacon + pickups + vortex OK')
