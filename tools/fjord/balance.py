#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import sys,itertools,subprocess as sub,concurrent.futures as fut,statistics as st,json
from pathlib import Path
dest=Path("build/fjord")
dest.mkdir(parents=True,exist_ok=True)
tag=Path(sys.argv[1]).name
n=int(sys.argv[2])
modes=[int(x) for x in (sys.argv[3] if len(sys.argv)>3 else '02345')]
def evaluate(job):
    side,level,mode,seed=job
    result=sub.check_output(['build/fjord/probe',str(side),str(mode),str(level),str(seed)],text=True)
    line=result.splitlines()[-1].split()
    return [*job,dict(zip(line[::2],map(int,line[1::2])))]
jobs=list(itertools.product(range(2),range(3),modes,range(21701,21701+n)))
with fut.ThreadPoolExecutor(4) as pool:
    records=list(pool.map(evaluate,jobs))
(dest/(tag+'-balance.json')).write_text(json.dumps(records,ensure_ascii=False))
print(len(records),'rounds')
for side in range(2):
 for level in range(3):
    print('ATK' if not side else 'DEF',level,'wins and mean duration')
    for mode in modes:
        a=[s[-1] for s in records if s[:3]==[side,level,mode]]
        print(mode,n-sum(s['winner'] for s in a), '/',n,round(st.mean(s['time'] for s in a)/1000,1),'s ; causes', ''.join(str(s['reason']) for s in a),';items',sum(s['used'] for s in a))
