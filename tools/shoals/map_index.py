#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write the player-facing chart list from the exact Android data.
Run after tools/shoals/verify_catalogue.py, which measures every chart."""
from pathlib import Path
import csv,json
root=Path(__file__).resolve().parents[2]
art=root/'art/source/shoals';docs=root/'docs/game/shoals';app=root/'app/fjord/shoals'
def write():
    decks=json.loads((app/'roster.gd').read_text().split('const ARENAS:=')[1].splitlines()[0])
    notes=json.loads((app/'field_notes.gd').read_text().split('const USES=')[1])
    with (docs/'atlas.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    assert len(rows)==50 and len(notes)==len(decks)==51
    for key in ('name','kit','trap'):assert len({x[key] for x in decks[1:]})==50
    link=lambda p,word:'['+word+'](../../../'+p.relative_to(root).as_posix()+')'
    md=['# 50 张战场与各自的机关','','全部场地在 2.20.0 重新做过：面积是旧图的 3 倍，1 倍视图一屏看到约三分之一。粒子可以沿坡道走上高台。每张都可以选 2 至 6 方，表里列出默认推荐人数。点击地图名打开整张地图，点击编号打开可编辑的 Blender 场景。地图道具和机关可在对战设置里关闭。','','| 编号 | 地图 | 推荐 | 场地 | 高地占比 | 最高 | 道具 | 陷阱 | 一个用法 |','|---:|---|---:|---|---:|---:|---|---|---|']
    for i,(a,b) in enumerate(zip(decks[1:],rows),1):
        tag=a['tag'];assert a['num']==i==int(b['number']) and a['name']==b['name'] and a['sides']==int(b['sides'])
        blend=art/'scenes'/(tag+'_wide.blend');whole=app/('earth'+tag+'.webp');assert blend.exists() and whole.exists()
        md.append('| '+' | '.join([link(blend,tag),link(whole,a['name']),str(a['sides']),b['width']+'×'+b['height'],'%d%%'%round(float(b['raised_share'])*100),str(int(b['top'])//36)+' 层',a['kit'],a['trap'],notes[i][0]])+' |')
    md+=['','## 高台规则','','- 每层高 36 单位。坡道能走，崖壁不能翻。','- 上坡速度为平地的 74%，下坡为 118%。','- 低处咬高处时，每四次有一次落空。高两档的电脑对手更愿意从高处往下攻。','','## 经典 2D','','首页的经典入口提供旧版编号 48 的紫晶洞盆和旧版编号 40 的枝珊瑚海。旧版编号与本表中的 3D 编号各自独立。','','[详细测量表](atlas.csv) 包含每张地图的面积、高地、开局路程差和文件校验值。表中的场景和贴图链接在运行 `python3 tools/restore_android.py --all` 之后才能打开。旧的平面版 50 张场景在 `art/source/shoals/scenes_v1/`，贴图和规则见 v2.18.2 标签。']
    (docs/'地图.md').write_text('\n'.join(md)+'\n');print('OK · 50 charts listed')
if __name__=='__main__':write()
