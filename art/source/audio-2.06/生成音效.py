"""Original procedural game sound effects. Run with Python, NumPy and SciPy."""
from pathlib import Path
import wave

import numpy as np
from scipy import signal


RATE = 48000
HERE = Path(__file__).resolve().parent
TAU = 2 * np.pi


def clock(seconds):
    return np.arange(round(seconds * RATE), dtype=np.float64) / RATE


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def gate(t, start, stop, attack, release):
    return smooth((t - start) / attack) * smooth((stop - t) / release)


def osc(t, hz, phase=0):
    p = hz * t if np.isscalar(hz) else np.cumsum(hz) / RATE
    return np.sin(TAU * p + phase)


def band(raw, low, high):
    sos = signal.butter(2, (low, high), "bandpass", fs=RATE, output="sos")
    return signal.sosfilt(sos, raw, axis=0)


def texture(t, low, high, rng):
    raw = band(rng.standard_normal(len(t)), low, high)
    return raw / np.sqrt(np.mean(raw**2) + 1e-12)


def planet(mono, pan=0):
    theta = np.pi / 4 * (np.broadcast_to(pan, mono.shape) + 1)
    return np.column_stack((mono * np.cos(theta), mono * np.sin(theta)))


def add(track, clip, seconds):
    at = round(seconds * RATE)
    n = min(len(clip), len(track) - at)
    if n > 0:
        track[at:at + n] += clip[:n]


def damped(t, tau, attack=.003):
    return smooth(t / attack) * np.exp(-t / tau)


def dark_vortex():
    rng = np.random.default_rng(714)
    t = clock(10.50)
    idle = gate(t, .045, 10.06, .64, .22)
    close = smooth((t - 8.8) / 1.18)
    pulse = .8 + .2 * np.cos(TAU * (.64 * t + .055 * t**2))
    f = 88 - 19 * close + 5 * np.sin(TAU * .14 * t)
    gravity = idle * pulse * (
        .62 * osc(t, f) + .24 * osc(t, 2.07 * f, .8)
        + .12 * osc(t, 3.13 * f) + .06 * osc(t, 4.3 * f, .2)
    )
    throat = texture(t, 150, 660, rng) * idle * (.15 + .06 * np.sin(TAU * .51 * t))
    wind = texture(t, 450, 1660, rng) * idle * (.035 + .038 * (1 - pulse))
    out = planet(gravity + throat) + planet(wind, .62 * np.sin(TAU * .56 * t))
    wind_in = texture(t, 120, 1180, rng) * gate(t, .02, .94, .15, .62)
    out += planet(.42 * wind_in)
    q = clock(.87)
    impact = damped(q, .20, .02) * (
        .84 * osc(q, 219 * np.exp(-q * 13) + 69)
        + .27 * osc(q, 338 * np.exp(-q * 11) + 143)
    )
    add(out, planet(impact), .04)
    for at in (1.32, 2.37, 3.26, 4.82, 5.43, 6.38, 7.51, 8.91, 9.37):
        q = clock(.49)
        fold = gate(q, 0, .485, .15, .19) * (
            .68 * texture(q, 340, 1400, rng)
            + .32 * osc(q, 720 * np.exp(-q * 6) + 290)
        )
        add(out, planet(.13 * fold, np.linspace(-.6, .4, len(q)) * rng.choice([-1, 1])), at)
    q = clock(.49)
    shutter = damped(q, .095, .011) * (
        .64 * osc(q, 450 * np.exp(-q * 26) + 94) + .25 * texture(q, 282, 1300, rng)
    )
    add(out, planet(shutter), 9.99)
    return out


def pixel_rift():
    rng = np.random.default_rng(355)
    t = clock(10.50)
    out = np.zeros((len(t), 2))
    bed = gate(t, .055, 10.02, .15, .16)
    ring = osc(t, 166.5) * osc(t, 24 + 12 * np.sin(TAU * .27 * t))
    magnet = .21 * osc(t, 247) + .16 * osc(t, 373, .8)
    out += planet(bed * (.4 * ring + magnet) * (.69 + .31 * np.sin(TAU * 1.4 * t)**2))
    for at, frequencies in [
        (.035, [784, 593, 443, 296, 196]),
        (1.06, [652, 779, 470]), (1.64, [870, 626, 361]), (2.14, [471, 404, 239]),
        (2.86, [792, 661, 526, 311]), (3.42, [568, 664, 399]), (4.03, [919, 716, 474, 293]),
        (4.74, [653, 1262, 470]), (5.33, [706, 528, 347]), (6.20, [911, 669, 489, 325]),
        (6.88, [912, 645, 553]), (7.40, [832, 717, 584, 374]), (8.11, [1009, 756, 533, 350]),
        (8.74, [517, 852, 416, 303]), (9.27, [923, 765, 523, 321]), (9.75, [558, 426, 287, 188]),
    ]:
        for step, hz in enumerate(frequencies):
            q = clock(.155)
            env = damped(q, .057, .006) * gate(q, 0, .155, .003, .036)
            chip = osc(q, hz) + .28 * osc(q, 2 * hz) + .21 * osc(q, 3 * hz, .4)
            packet = band(chip, 180, 4500) * env
            pan = rng.uniform(-.78, .78) * (1 - step / len(frequencies))
            add(out, planet(packet * (.61 if at < .1 else .28 + .075 * step), pan), at + step * (.058 if at < .1 else .037))
    q = clock(.42)
    switch = .75 * osc(q, np.where(q < .066, 412, np.where(q < .118, 247, 123)))
    switch += .18 * texture(q, 1750, 4060, rng)
    switch *= damped(q, .111, .006)
    add(out, planet(switch), 9.99)
    return out


def folded_echo():
    rng = np.random.default_rng(985)
    t = clock(10.50)
    out = np.zeros((len(t), 2))
    q = clock(1.30)
    inhalation = gate(q, .006, 1.29, .47, .62)
    plume = texture(q, 480, 2810, rng) * inhalation
    bright = osc(q, 733 + 560 * np.exp(-q * 3.4)) * inhalation
    add(out, planet(.6 * plume + .16 * bright, .37 * np.cos(3 * q)), 0)
    e = gate(t, .28, 10.04, 1.25, .61)
    body = .24 * osc(t, 221 + 11 * np.sin(TAU * .151 * t))
    body += .10 * osc(t, 326 + 16 * np.cos(TAU * .14 * t), 1.2)
    out += planet(body * e)
    for i, at in enumerate((.42, 1.71, 2.84, 3.62, 4.77, 5.91, 6.57, 7.82, 8.69, 9.31)):
        q = clock(1.32)
        f = (410 + (i % 4) * 108 + rng.uniform(-28, 28)) * (1 + .27 * np.exp(-q * 3.5))
        arc = .36 * osc(q, f) + .23 * osc(q, f * 1.497, .2) + .10 * osc(q, f * 2.681, 1)
        arc += .055 * texture(q, 980, 3400, rng)
        arc *= gate(q, 0, 1.30, .13 + (i % 3) * .05, .47) * (.65 + .35 * np.exp(-q * 1.1))
        pan = rng.choice([-1, 1]) * np.linspace(.73, .12, len(q))
        add(out, planet(arc, pan), at)
        add(out, planet(arc * .27, -pan), at + .192)
    q = clock(.49)
    close = damped(q, .118, .009) * (
        .46 * osc(q, 1080 * np.exp(-q * 25) + 493) + .26 * osc(q, 358)
        + .22 * texture(q, 492, 2142, rng)
    )
    add(out, planet(close, -.13), 10.0)
    return out


def liquid_pop():
    rng = np.random.default_rng(44)
    t = clock(.159)
    mouth = .59 * osc(t, 381 + 765 * (1 - np.exp(-t * 27))) * damped(t, .031, .004)
    swallow = .46 * osc(t, 199 + 245 * np.exp(-t * 86), 1.2) * damped(t, .045, .006)
    water = .14 * texture(t, 420, 1930, rng) * damped(t, .024, .003)
    q = clock(.105)
    second = .22 * osc(q, 889 - 400 * np.exp(-q * 50)) * damped(q, .023, .006)
    out = mouth + swallow + water
    add(out, second, .041)
    return out * gate(t, 0, .158, .003, .030)


def grit_bite():
    rng = np.random.default_rng(705)
    t = clock(.125)
    out = np.zeros_like(t)
    for at, strength, center, decay in [
        (0, .82, 1470, .008), (.016, .63, 2236, .009), (.034, .45, 1080, .017),
        (.048, .33, 1660, .009), (.069, .24, 910, .011)
    ]:
        q = clock(min(.075, .125 - at))
        thud = .28 * osc(q, 274 * np.exp(-q * 32) + 122)
        grit = texture(q, center * .4, center * 1.45, rng)
        add(out, strength * (grit * .72 + thud) * damped(q, decay, .0015), at)
    return np.tanh(1.2 * out) * gate(t, 0, .124, .002, .026)


def crystal_chip():
    rng = np.random.default_rng(210)
    t = clock(.181)
    bell = .56 * osc(t, 718, .4) * damped(t, .057, .003)
    bell += .21 * osc(t, 1262) * damped(t, .029, .003)
    bell += .11 * osc(t, 1930, .8) * damped(t, .024, .005)
    bell += .10 * texture(t, 1490, 3700, rng) * damped(t, .010, .002)
    q = clock(.121)
    peck = .52 * osc(q, 1051 + 325 * np.exp(-q * 150), .3) * damped(q, .033, .004)
    peck += .21 * osc(q, 542) * damped(q, .042, .004)
    add(bell, peck, .026)
    return bell * gate(t, 0, .180, .002, .043)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x))))


def match_level(x, db, peak_db):
    # Compare in a voice band that stays audible on a small phone speaker.
    indoor = band(x, 185, 5600)
    chunks = np.array_split(indoor, max(1, len(x) // (RATE // 12)))
    centre = np.percentile([rms(part) for part in chunks], 76)
    gain = (10 ** (db / 20)) / max(centre, 1e-12)
    ceiling = 10 ** (peak_db / 20)
    # Smooth saturation preserves energy in short transients without hard clipping.
    return ceiling * np.tanh(x * gain / ceiling)


def finish(x):
    t = clock(len(x) / RATE)
    edge = gate(t, 0, len(x) / RATE, .003, .012)
    return x * (edge[:, None] if x.ndim == 2 else edge)


def encode_wav(file, x):
    x = finish(x)
    pcm = np.rint(x * 32767).astype("<i2")
    with wave.open(str(file), "wb") as out:
        out.setnchannels(1 if x.ndim == 1 else x.shape[1])
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(pcm.tobytes())


def battle_preview(hit):
    # One isolated contact, then the same neutral combat timing for all three styles.
    out = np.zeros((round(3.16 * RATE), 2))
    add(out, planet(hit), .16)
    for at, rate, level, side in [
        (.85, .95, .72, -.37), (1.12, 1.10, .58, .23), (1.44, 1.01, .75, -.2),
        (1.55, 1.14, .51, .38), (1.64, .92, .65, -.44), (1.75, 1.03, .63, .15),
        (2.02, 1.12, .64, .42), (2.15, .96, .66, -.31), (2.24, 1.045, .54, .31),
        (2.38, .885, .74, .01), (2.66, 1.02, .53, -.23), (2.86, 1.15, .42, .31)
    ]:
        length = round(len(hit) / rate)
        altered = np.interp(np.arange(length) * rate, np.arange(len(hit)), hit, right=0)
        add(out, planet(level * altered, side), at)
    return out


def main():
    for title, recipe in [
        ("黑洞A_暗涡", dark_vortex), ("黑洞B_像素裂隙", pixel_rift), ("黑洞C_折叠回声", folded_echo)
    ]:
        encode_wav(HERE / f"{title}.wav", match_level(recipe(), -22, -3))
    single = HERE / "粒子吞噬_单次素材"
    single.mkdir(exist_ok=True)
    for title, recipe in [
        ("吞噬1_液滴啵", liquid_pop), ("吞噬2_砂砾咔嗒", grit_bite), ("吞噬3_晶屑叮", crystal_chip)
    ]:
        hit = match_level(recipe(), -20, -4)
        encode_wav(single / f"{title}.wav", hit)
        encode_wav(HERE / f"{title}_试听.wav", battle_preview(hit))


if __name__ == "__main__":
    main()
