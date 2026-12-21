#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Audit a soak.py run from raw timestamps. No adb or third-party packages."""
import json, statistics, sys
from pathlib import Path
from present_times import report,pct

def summarize(folder):
    d=json.loads((folder/'series.json').read_text())
    rows=d['rows']
    intervals=[]
    pss=[]
    total=0
    for k,row in enumerate(rows,1):
        assert row['round']==k and row['player']+row['rival']==4800
        assert 0<row['ms']<=90000 and row['winner'] in (0,1)
        stamps=json.loads((folder/f'frames-{k:02}.json').read_text())
        assert stamps==sorted(set(stamps))
        assert row['timing']==report(stamps)
        total+=stamps[-1]-stamps[0]
        intervals.extend((b-a)*1e-6 for a,b in zip(stamps,stamps[1:]))
        pss.append(row['memory_kb']['TOTAL PSS']/1024.)
    assert len(intervals)==sum(r['timing']['frames']-1 for r in rows)
    average=lambda s:round(statistics.mean(s),3)
    f=[r['timing']['presented_fps'] for r in rows]
    return {
        'rounds':len(rows), 'wall_seconds':d['wall_s'],
        'attack_rounds':sum(r['role']==0 for r in rows),
        'tier_counts':[sum(r['tier']==i for r in rows) for i in range(3)],
        'breaks':sum(r['breaks'] for r in rows),
        'reasons':[sum(r['reason']==i for r in rows) for i in range(1,5)],
        'duration_range_s':[min(r['ms'] for r in rows)/1000,max(r['ms'] for r in rows)/1000],
        'total_sampled_s':round(total*1e-9,3),
        'presentation_intervals':len(intervals),
        'weighted_fps':round(1e9*len(intervals)/total,3),'fps_range':[min(f),max(f)],
        'p50_ms':round(pct(intervals,50),3), 'p95_ms':round(pct(intervals,95),3),
        'p99_ms':round(pct(intervals,99),3),'max_ms':round(max(intervals),3),
        'over_25ms':sum(t>25 for t in intervals), 'over_50ms':sum(t>50 for t in intervals),
        'pss_mib':[round(t,3) for t in (pss[0],min(pss),max(pss),pss[-1])],
        'pss_block_means_mib':[average(pss[i:i+6]) for i in range(0,len(pss),6)]
    }
if __name__=='__main__':
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
