import numpy as np, pandas as pd, itertools
from vr_lib import load_days, sim_leg
pd.set_option('display.width', 250)
days = load_days()
dates = [d['date'] for d in days]; cut = dates[int(len(dates) * 0.55)]
rows = []
for day in days:
    sec = day['sec']
    for hh, mm in [(9, 45), (10, 15), (10, 45), (11, 15), (11, 45), (12, 15), (12, 45)]:
        t = (hh - 9) * 3600 + (mm - 15) * 60
        i = int(np.searchsorted(sec, t))
        if i >= len(sec) - 3: continue
        ces, pes = day['ces'][i], day['pes'][i]
        if not (np.isfinite(ces) and np.isfinite(pes)): continue
        for sl in (10, 15, 20, 30):
            for side, k in (('CE', ces), ('PE', pes)):
                r = sim_leg(day, i, k, side, -1, 10, sl)
                if r: rows.append(dict(date=day['date'], t=f'{hh}:{mm:02d}', side=side, sl=sl, pnl=r[0], why=r[1], D=day['D'][i]))
d = pd.DataFrame(rows)
d['set'] = np.where(d.date < cut, 'train', 'test')
g = d.groupby(['side', 'sl']).apply(lambda x: pd.Series(dict(n=len(x), win=(x.pnl > 0).mean(), tp=(x.why == 'TP').mean(), exp=x.pnl.mean(),
                                                           train=x[x.set == 'train'].pnl.mean(), test=x[x.set == 'test'].pnl.mean())), include_groups=False)
print('SELL a VR leg, TP10, entries on a 30-min grid 09:45-12:45'); print(g.round(2))
g = d[d.sl == 15].groupby(['side', 't']).apply(lambda x: pd.Series(dict(n=len(x), win=(x.pnl > 0).mean(), exp=x.pnl.mean(), train=x[x.set == 'train'].pnl.mean(), test=x[x.set == 'test'].pnl.mean())), include_groups=False)
print('\nby entry time (SL15)'); print(g.round(2))
x = d[(d.sl == 15)].copy(); x['Dpos'] = x.D > 0
g = x.groupby(['side', 'Dpos']).apply(lambda x: pd.Series(dict(n=len(x), win=(x.pnl > 0).mean(), exp=x.pnl.mean(), train=x[x.set == 'train'].pnl.mean(), test=x[x.set == 'test'].pnl.mean())), include_groups=False)
print('\nby sign of D at entry (SL15)'); print(g.round(2))
