import numpy as np, pandas as pd, itertools
from common import load, legs, sim

pd.set_option('display.width', 220)
o, i = load()
LG = list(legs(o, i))
print('dte dist of legs', pd.Series([L['dte'] for L in LG]).value_counts().sort_index().to_dict())
rows = []
for L in LG:
    if L['dte'] > 1: continue
    for e in (15, 45, 75, 105, 135, 165, 195, 225, 255):
        prem = L['o'][e]
        if prem < 12: continue
        for sl in (8, 10, 15):
            r = sim(L, e, -1, 10, sl, slip=1.0)
            rows.append(dict(date=L['date'], side=L['side'], dte=L['dte'], e=e, prem=prem, sl=sl, pnl=r[0], reason=r[2]))
d = pd.DataFrame(rows)
dates = sorted(d.date.unique()); cut = dates[len(dates) // 2]
d['half'] = np.where(d.date < cut, 'h1', 'h2')
print(d.groupby(['dte', 'sl', 'half']).agg(n=('pnl', 'size'), win=('pnl', lambda s: (s > 0).mean()), tp=('reason', lambda s: (s == 'TP').mean()), exp=('pnl', 'mean')).round(2).unstack('half'))
print(d[d.sl == 10].groupby(['dte', 'e']).agg(n=('pnl', 'size'), tp=('reason', lambda s: (s == 'TP').mean()), exp=('pnl', 'mean')).round(2))
print(d[(d.sl == 10)].groupby(['dte', pd.cut(d.prem, [12, 20, 30, 50, 100, 500])], observed=True).agg(n=('pnl', 'size'), tp=('reason', lambda s: (s == 'TP').mean()), exp=('pnl', 'mean')).round(2))
