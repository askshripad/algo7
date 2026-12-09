import numpy as np, pandas as pd
from common import load, legs, sim

o, i = load()
print('legs', o.leg.nunique(), 'days', o.trade_date.nunique())
LG = list(legs(o, i))
print(len(LG))
dates = sorted({L['date'] for L in LG})
print(dates[0], dates[-1], len(dates))
# per-leg stats: day range of option in points; max favourable move after 9:30
rows = []
for L in LG:
    c = L['c']
    rows.append(dict(date=L['date'], side=L['side'], dte=L['dte'], open=L['o'][0], rng=L['h'].max() - L['l'].min(),
                     up_from_low=(L['h'][15:] - np.minimum.accumulate(L['l'])[15:]).max(),
                     ))
d = pd.DataFrame(rows)
print(d.describe())
print(d.groupby('dte')[['open', 'rng']].median())

# unconditional baseline: entry every 10 min 9:30-14:30 for TP10 and various SL
res = []
for sl in (5, 8, 10, 15, 20):
    for direction in (1, -1):
        pn = []
        for L in LG:
            for e in range(15, 330, 10):
                r = sim(L, e, direction, 10, sl)
                if r: pn.append(r[0])
        pn = np.array(pn)
        res.append(dict(sl=sl, dir=direction, n=len(pn), win=(pn > 0).mean(), tp=(pn == 10).mean(), exp=pn.mean()))
print(pd.DataFrame(res))
