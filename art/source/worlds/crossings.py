# SPDX-License-Identifier: GPL-3.0-or-later
"""Pack the local daily calendar. No network, progress gate or remote expiry."""
from catalogue import ALL,GAME
from collections import Counter
import random
from pathlib import Path

def compatible(u,v):
    a,b=ALL[u],ALL[v]
    return a['mission']!=b['mission'] and a['family']!=b['family']

def schedule():
    # Two passes over 49 regular maps, one XL finish each day. The dates
    # at either side of a cycle boundary must meet the same spacing rule.
    rng=random.Random(21807)
    routes=[];seen=set()
    recent=[]
    for edition in range(10):
        offset=edition*49
        large=[50+(d*7)%10 for d in range(offset,offset+49)]
        def visit(p,d):
            return (p[2*d%49],p[(2*d+1)%49],large[d])
        def quality(p):
            conflicts=[]
            for d in range(49):
                a,b,c=visit(p,d)
                if not compatible(a,b) or not compatible(a,c) or not compatible(b,c) or (min(a,b),max(a,b),c) in seen:
                    conflicts.extend([2*d%49,(2*d+1)%49])
            for j in range(16):
                if p[j] in recent[len(recent)-16+j:] and recent:
                    conflicts.append(j)
                if edition==9 and p[48-j] in [k for pair in routes[:8-j//2] for k in pair[:2]]:
                    conflicts.append(48-j)
            return conflicts
        for attempt in range(96):
            p=list(range(1,50));rng.shuffle(p)
            bad=quality(p)
            for iteration in range(1420):
                if not bad:break
                j,k=rng.choice(bad),rng.randrange(49)
                p[j],p[k]=p[k],p[j]
                criterion=quality(p)
                if len(criterion)<=len(bad) or rng.random()<.012:
                    bad=criterion
                else:
                    p[j],p[k]=p[k],p[j]
            if not bad:break
        assert not bad,(edition,bad)
        for d in range(49):
            row=visit(p,d)
            routes.append(row)
            a,b,c=row;seen.add((min(a,b),max(a,b),c))
        recent=p[-16:]
    assert len(seen)==len(routes)==490
    use=Counter(i for row in routes for i in row)
    assert all(use[i]==(20 if i<=49 else 49) for i in range(1,60))
    for day,row in enumerate(routes):
        assert len({ALL[i]['mission'] for i in row})==len({ALL[i]['family'] for i in row})==3
        for back in range(1,8):
            assert set(row).isdisjoint(routes[day-back])
    return routes

if __name__=='__main__':
    calendar=schedule()
    content='# SPDX-License-Identifier: GPL-3.0-or-later\nextends RefCounted\n# Made by art/source/worlds/crossings.py\nconst DAYS:=[\n'
    content+=''.join(f'    [{a},{b},{c}],\n' for a,b,c in calendar)+']\n'
    (GAME/'crossings.gd').write_text(content)
    print(f'{len(calendar)} different days, three mission types per day, all 59 fields visited')
