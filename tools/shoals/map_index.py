#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write the player-facing list from the exact Android data."""
from pathlib import Path
from collections import Counter
import csv, json
root=Path(__file__).resolve().parents[2]
art=root/'art/source/shoals'
docs=root/'docs/game/shoals'
app=root/'app/fjord/shoals'
def write():
    decks=json.loads((app/'roster.gd').read_text().split('const ARENAS:=')[1].splitlines()[0])
    notes=json.loads((app/'field_notes.gd').read_text().split('const USES=')[1])
    with (docs/'atlas.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    assert len(rows)==50 and len(notes)==len(decks)==51
    assert Counter(x['sides']for x in decks[1:])=={i:10 for i in range(2,7)}
    for key in ['name','kit','trap']:assert len({x[key]for x in decks[1:]})==50
    assert len({x[0]for x in notes[1:]})==50
    md=['# 50 张战场与各自的机关','','每张都可以选 2 至 6 方。表里列出默认推荐人数。点击地图名打开 Blender 导出的全景，点击编号打开可编辑场景。地图道具和机关可在对战设置里关闭。','','| 编号 | 地图 | 推荐 | 道具 | 陷阱 | 一个用法 |','|---:|---|---:|---|---|---|']
    for i,(a,b) in enumerate(zip(decks[1:],rows),1):
        tag=a['tag']
        assert a['num']==i and a['name']==b['name'] and a['kit']==b['kit'] and a['trap']==b['hazard'] and a['sides']==int(b['preferred'])
        blend=next((art/'scenes').glob(tag+'_*.blend'))
        whole=art/'build'/tag/'reference-full.png'
        assert whole.exists() and blend.stem==tag+'_'+a['name']
        def link(p,word):return '['+word+'](../../../'+p.relative_to(root).as_posix()+')'
        md.append('| '+' | '.join([link(blend,tag),link(whole,a['name']),str(a['sides']),a['kit'],a['trap'],notes[i][0]])+' |')
    md+=['','## 经典 2D','','首页的经典入口提供旧版编号 48 的紫晶洞盆和旧版编号 40 的枝珊瑚海。旧版编号与本表中的 3D 编号各自独立。','','[详细测量表](atlas.csv) 包含每张实景、模型、地图光照和碰撞数据的校验值。面积按可走的模拟格统计，表示能容纳多少粒子。格子密度随地图变化，面积比例不能直接换算成画面宽度或走完地图的时间。']
    (docs/'地图.md').write_text('\n'.join(md)+'\n')
    print('OK · 50 maps, artefacts, traps and cues')
if __name__=='__main__':write()
