# SPDX-License-Identifier: GPL-3.0-or-later
"""A small seamless grain: fine sand in red, broader mottling in green. The game
lays it over the ground picture so a close view stays crisp."""
import numpy as np
from pathlib import Path
from PIL import Image
N=256;rng=np.random.default_rng(731);f=np.hypot(*np.meshgrid(np.fft.fftfreq(N)*N,np.fft.fftfreq(N)*N))
def band(lo,hi,p):
    a=np.fft.fft2(rng.normal(size=(N,N)))*np.exp(-(f/hi)**2)*(1-np.exp(-(f/lo)**2))/np.maximum(f,1)**p;a=np.fft.ifft2(a).real;return np.clip(.5+a/a.std()*.17,0,1)
a=np.dstack([band(22,96,.25),band(5,34,.7),np.full((N,N),.5)]);Image.fromarray(np.rint(a*255).astype('u1')).save(Path(__file__).resolve().parents[3]/'app/fjord/shoals/grain.png',optimize=True)
