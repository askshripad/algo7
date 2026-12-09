import numpy as np, pandas as pd, itertools
from vr_lib import load_days, sim_leg
pd.set_option('display.width', 250)
days = load_days()
rows = []
for day in days:
    sec, D = day['sec'], day['D']
    n = len(sec)
    for th in (30, 60, 100):
        fired = None
        for i in range(0, n - 3):
            if sec[i] < 15 * 60 or sec[i] > 75 * 60: continue
            ces, pes = day['ces'][i], day['pes'][i]
            if not (np.isfinite(ces) and np.isfinite(pes)): continue
            j = max(int(np.searchsorted(sec, sec[i] - 300, 'right') - 1), 0)
            if day['ces'][j] != ces or day['pes'][j] != pes: continue
            if D[j] > 10 and D[i] - D[j] >= th:
                fired = i; break
        if fired is None: continue
        i = fired
        for sl in (10, 15, 20):
            for a, (side, dr) in {'sellCE': ('CE', -1), 'buyPE': ('PE', 1)}.items():
                k = day['ces'][i] if side == 'CE' else day['pes'][i]
                r = sim_leg(day, i, k, side, dr, 10, sl)
                if r:
                    rows.append(dict(date=day['date'], th=th, sl=sl, act=a, time=str(day['ts'][i].time()), D_prev=round(D[max(int(np.searchsorted(sec, sec[i] - 300, 'right') - 1), 0)]), D=round(D[i]), pnl=r[0], why=r[1], ent=day['pxa'][i + 1, day['cols'][(k, side)]]))
d = pd.DataFrame(rows)
g = d.groupby(['th', 'act', 'sl']).agg(trades=('pnl', 'size'), win=('pnl', lambda s: (s > 0).mean()), exp=('pnl', 'mean'), tot=('pnl', 'sum'), worst=('pnl', 'min')).round(2)
print(g)
print(d[(d.th == 60) & (d.sl == 15) & (d.act == 'sellCE')].to_string(index=False))
