"""Render the selected VFX in Pixelbolt and compare it at 1× and 4× scale."""
from argparse import ArgumentParser
from math import atan2, cos, hypot, pi, sin, tau
from pathlib import Path
from random import Random
import json
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps


NAME = 'purple-spiral-refined'
SIZE, CENTER, COUNT, FRAME_MS = 96, 48, 48, 60
PALETTE = {
    'k': '#090611', 'a': '#140d22', 'b': '#251438', 'c': '#3d215b',
    'd': '#553082', 'e': '#7444aa', 'f': '#9b62dc', 'g': '#bb7af3',
    'h': '#dca3ff', 'i': '#f7dcff', 'j': '#cc70c7', 'l': '#f0a4e2',
    'm': '#5750a0', 'n': '#938af1',
}


def angle_delta(angle):
    return (angle + pi) % tau - pi


def dot(canvas, x, y, tone):
    x, y = round(CENTER + x), round(CENTER + y)
    if 0 <= x < SIZE and 0 <= y < SIZE:
        canvas[y][x] = tone


def curve(radius):
    distance = radius - 12
    return distance * .079 + distance ** 2 * .0012


def glow_arc(angle, phase, width):
    return abs(angle_delta(angle - phase)) / width


def star_stream(canvas, phase, amount):
    random = Random(7301)
    for index in range(amount):
        seed = random.random()
        drift = random.uniform(-.88, .88)
        lane = random.choice((0, pi - .30))
        scatter = random.uniform(0, 7)
        age = (seed + phase / tau) % 1
        if not .09 < age < .92:
            continue
        radius = 12.9 + (28 + scatter) * (1 - age) ** .81
        angle = phase - curve(radius) + lane + drift + .25 * age
        x, y = radius * cos(angle), .91 * radius * sin(angle)
        front = sin(angle - .3) > .05
        if age > .80:
            tone = 'd' if front else 'c'
        elif index % 7 == 0 and front:
            tone = 'l' if index % 2 == 0 else 'h'
        else:
            tone = 'f' if front else 'e'
        if index % 4 == 0 and .30 < age < .80:
            trail_radius = radius + 1.35
            trail_angle = angle - .12
            dot(canvas, trail_radius * cos(trail_angle), .91 * trail_radius * sin(trail_angle), 'c')
            dot(canvas, (radius + .65) * cos(angle - .05), .91 * (radius + .65) * sin(angle - .05), 'e')
        dot(canvas, x, y, tone)
        if index % 13 == 0 and tone == 'l':
            dot(canvas, x + 1, y, 'g')
            dot(canvas, x, y + 1, 'f')


def draw_frame(frame, polished):
    phase = tau * frame / COUNT
    canvas = [['.'] * SIZE for _ in range(SIZE)]
    for y in range(-CENTER, CENTER):
        for x in range(-CENTER, CENTER):
            r = hypot(x, y / .91)
            if r > 45.8:
                continue
            theta = atan2(y / .91, x)
            turn = theta + curve(r) - phase
            edge = 12.8 + .6 * sin(3 * theta - phase) + .23 * cos(5 * theta + 2 * phase)
            if r < edge:
                dot(canvas, x, y, 'k' if r < edge - 1.5 else 'a')
                continue

            # The main arm has a wide foot and a narrow tip. The opposing arm bends sooner.
            primary = angle_delta(turn - .075 * sin(r * .31 - phase))
            secondary = angle_delta(turn - pi + .28 + .012 * (r - 21) + .11 * sin(r * .21 + phase))
            is_primary = abs(primary) < abs(secondary)
            offset = primary if is_primary else secondary
            limit = 40.8 + sin(phase) if is_primary else 34.5 + .8 * cos(phase)
            reach = max(0, 1 - (r - 13) / (limit - 13))
            width = .14 + reach ** .81 * (.57 if is_primary else .47)
            across = offset / width
            flow = sin(r * .71 + offset * 2.8 + phase * 2)
            braid = sin(r * .52 - 2 * offset + phase * 3 + (1.8 if is_primary else 0))
            gap = .29 + .12 * sin(.26 * r + phase)
            value = None

            if r < limit and abs(across) < 1.23:
                if abs(across) > .91:
                    value = 'c' if r < 35 or flow > .12 else 'b'
                elif gap < across < gap + .22 and r > 18 and braid < .60:
                    value = 'c' if braid > -.38 else 'b'
                elif -.45 < across < -.18:
                    # Packets of light travel along each strand as the arm rotates.
                    light = cos(.43 * r + phase * 3 + (0 if is_primary else 1.45))
                    value = 'h' if light > .48 and r < 32 else 'g' if light > -.38 else 'f'
                    if light > .89 and is_primary and r < 27 and across < -.29:
                        value = 'i' if not polished or flow > .2 else 'h'
                elif across > .52 and r > 17:
                    value = 'g' if braid > .42 and r < 31 else 'e'
                elif across < -.67:
                    value = 'd' if flow > -.30 else 'c'
                else:
                    value = 'g' if flow > .67 and reach > .26 else 'f' if reach > .46 else 'e'
                    if across > .05 and braid > .52 and is_primary and r < 28:
                        value = 'j'

            # Detached strands arc around the outside, then braid into the main arm.
            if polished and 21 < r < (39 if is_primary else 34):
                taper = max(0, sin(pi * (r - 21) / (18 if is_primary else 13)))
                ribbon_offset = -.68 + .10 * cos(r * .36 - phase)
                ribbon = abs(offset - ribbon_offset) * r
                if ribbon < 1.25 * taper and across < -1.15:
                    drift = cos(r * .53 + phase * 2 + (0 if is_primary else 1.31))
                    if drift > -.69:
                        value = 'j' if is_primary and drift > .78 else 'e' if drift > -.12 else 'c'
                trail = abs(offset - .59 - .05 * sin(r * .8 + phase)) * r
                if trail < .92 * taper and across > 1.17 and braid > (.21 if is_primary else -.13):
                    value = 'm' if flow < .33 else 'f'

            # A few longer filaments separate from the ribbon tips.
            filament = abs(offset + .53 - .005 * (r - 24)) * r
            if 24 < r < limit + 5 and filament < .70 and across < -.9:
                if flow > (-.09 if polished else -.48):
                    value = 'm' if flow < .54 else 'n'
            if 27 < r < 44 and abs(offset - .79 + .006 * (r - 23)) * r < .56:
                if cos(.43 * r + phase + 1.9 * (not is_primary)) > .25:
                    value = 'd'

            near = glow_arc(theta, phase + .95, 1.38)
            far = glow_arc(theta, phase + 4.0, .80)
            if r - edge < 1.27 and near < 1:
                value = 'i' if near < (.29 if polished else .37) else 'h' if near < .76 else 'f'
            elif r - edge < 1.02 and far < 1:
                value = 'n' if far < .55 else 'e'
            if value:
                dot(canvas, x, y, value)

    star_stream(canvas, phase, 55 if polished else 66)
    return [''.join(row) for row in canvas]


def build_recipe(out, polished):
    frames = [{'name': f'frame-{i:02}', 'duration': FRAME_MS,
               'ops': [{'op': 'grid', 'x': 0, 'y': 0, 'rows': draw_frame(i, polished)}]}
              for i in range(COUNT)]
    data = {'version': 1, 'name': NAME, 'width': SIZE, 'height': SIZE, 'anchor': [CENTER, CENTER],
            'palette': PALETTE, 'frames': frames, 'sheet': {'columns': 8, 'padding': 1, 'scale': 1},
            'animations': {'idle': {'frames': [f['name'] for f in frames], 'loop': True}}}
    path = out / f'{NAME}.json'
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), 'utf-8')
    return path


def pixelbolt(cli, *args):
    completed = subprocess.run(['node', str(cli), *map(str, args)], capture_output=True, encoding='utf-8')
    if completed.returncode:
        raise RuntimeError(completed.stdout + completed.stderr)
    return completed.stdout


def preview(root, map_path, old_atlas):
    face = Path('C:/Windows/Fonts/NotoSansSC-VF.ttf')
    if not face.is_file():
        raise FileNotFoundError('Noto Sans SC is required for the preview text')

    def text(size, weight):
        font = ImageFont.truetype(str(face), size)
        font.set_variation_by_axes([weight])
        return font

    palette = {'type': '#f4ebff', 'muted': '#b1a5c9', 'accent': '#c598ff', 'line': '#393047'}
    width, height = 1096, 547
    plate = Image.new('RGB', (width, height), '#131019')
    painter = ImageDraw.Draw(plate)
    painter.text((30, 19), '液态战争  /  黑洞特效', font=text(16, 500), fill=palette['accent'])
    painter.text((29, 46), '深紫螺旋', font=text(39, 670), fill=palette['type'])
    painter.text((251, 66), 'A 款精修', font=text(19, 500), fill=palette['muted'])
    painter.line((30, 106, 1065, 106), fill=palette['line'], width=1)
    painter.text((628, 146), '原始像素尺寸对比', font=text(23, 625), fill=palette['type'])
    painter.text((628, 419), '双旋臂内有细丝与流动亮脊', font=text(18, 500), fill=palette['muted'])
    painter.text((628, 452), '断续弧光贴着暗核，星尘沿旋臂回卷', font=text(18, 500), fill=palette['muted'])
    painter.text((36, 510), '战场预览 · 4× 放大', font=text(16, 500), fill=palette['muted'])
    painter.text((629, 378), '原版 A', font=text(17, 500), fill=palette['muted'])
    painter.text((855, 378), '精修 A', font=text(17, 620), fill=palette['accent'])

    world = Image.open(map_path).convert('RGB').crop((755, 188, 1360, 624))
    world = Image.blend(world, Image.new('RGB', world.size, '#1b1023'), .21)
    tiles = [ImageOps.fit(world, size, Image.Resampling.LANCZOS).convert('RGBA')
             for size in ((565, 368), (205, 164))]
    masks = []
    for tile in tiles:
        mask = Image.new('L', tile.size)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, tile.width - 1, tile.height - 1), radius=12, fill=255)
        masks.append(mask)

    old_data = json.loads(old_atlas.read_text('utf8'))
    old_sheet = Image.open(old_atlas.parent / 'purple-spiral.png').convert('RGBA')
    originals = []
    for f in old_data['frames'].values():
        g = f['frame']
        originals.append(old_sheet.crop((g['x'], g['y'], g['x'] + g['w'], g['y'] + g['h'])))

    def paste(frame, board, position, tile_index, scale):
        tile = tiles[tile_index].copy()
        sprite = frame.resize((SIZE * scale, SIZE * scale), Image.Resampling.NEAREST)
        # In the 4× crop only the asset's transparent canvas extends beyond the tile.
        tile.alpha_composite(sprite, ((tile.width - sprite.width) // 2, (tile.height - sprite.height) // 2))
        board.paste(tile, position, masks[tile_index])

    frames = []
    for i in range(COUNT):
        f = Image.open(root / 'export' / 'frames' / f'frame-{i:02}.png').convert('RGBA')
        board = plate.copy()
        paste(f, board, (30, 128), 0, 4)
        paste(originals[i * len(originals) // COUNT], board, (628, 199), 1, 1)
        paste(f, board, (853, 199), 1, 1)
        frames.append(board)

    frames[11].save(root / '深紫螺旋精修.png', optimize=True)
    sample = Image.new('RGB', (width, height * 4))
    for n, i in enumerate((0, 11, 23, 35)):
        sample.paste(frames[i], (0, height * n))
    reference = sample.quantize(colors=256)
    gif = [frame.quantize(palette=reference, dither=Image.Dither.NONE) for frame in frames]
    gif[0].save(root / '深紫螺旋精修.gif', save_all=True, append_images=gif[1:], duration=FRAME_MS,
                loop=0, optimize=True)


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--cli', required=True, type=Path)
    p.add_argument('--map', required=True, type=Path)
    p.add_argument('--old-atlas', required=True, type=Path)
    p.add_argument('--polished', action='store_true')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    recipe = build_recipe(a.out, a.polished)
    pixelbolt(a.cli, 'validate', recipe)
    print(pixelbolt(a.cli, 'render', recipe, '--out', a.out / 'export', '--look', '--gif',
                    '--expect', json.dumps({'width': SIZE, 'height': SIZE, 'frames': COUNT, 'loop': True})))
    preview(a.out, a.map, a.old_atlas)
