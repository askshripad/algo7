import numpy as np, pandas as pd, itertools
from common import load, legs, sim

pd.set_option('display.width', 250)
o, i = load()
LG = [L for L in legs(o, i) if L['dte'] == 0]
print('expiry-day legs', len(LG), 'days', len({L['date'] for L in LG}))
out = []
for e, tp, sl, (pmin, pmax) in itertools.product((15, 30, 45, 60), (10, 12), (10, 15, 20, 30), ((15, 60), (20, 80))):
    pn = []
    for L in LG:
        if not (pmin <= L['o'][e] <= pmax): continue
        r = sim(L, e, -1, tp, sl, slip=1.0, last=345)
        pn.append((L['date'], r[0], r[2]))
    d = pd.DataFrame(pn, columns=['date', 'pnl', 'why'])
    q = len(d) // 2
    out.append(dict(e=e, tp=tp, sl=sl, pr=(pmin, pmax), n=len(d), win=(d.pnl > 0).mean(), tp_rate=(d.why == 'TP').mean(),
                    exp=d.pnl.mean(), tot=d.pnl.sum(), h1=d.pnl[:q].mean(), h2=d.pnl[q:].mean()))
r = pd.DataFrame(out).round(2)
print(r.to_string())
print('share of configs with exp>0:', (r.exp > 0).mean(), ' both halves >0:', ((r.h1 > 0) & (r.h2 > 0)).mean())
