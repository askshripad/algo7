import pandas as pd
vr = pd.read_pickle(r'd:\practice\python\algo7\output\vr_replay.pkl')


def first_hit(d):
    g = vr[vr.date == d].sort_values('ts').copy()
    g['c5'] = g.ts.dt.floor('5min')
    c = g.groupby('c5').agg(D=('vr_volume_diff', 'last'))
    c['D'] /= 1e5
    c['prev'] = c.D.shift()
    hit = c[(c.D >= 100) & (c.prev > 0) & ((c.D - c.prev) / c.prev > 0.5)]
    return hit


tot = 0
for d in sorted(vr[vr.date >= '2026-10-19'].date.unique()):
    h = first_hit(d)
    tot += len(h)
    if d in ('2026-11-26', '2026-11-27', '2026-11-30') or True:
        print(d, 'qualifying candles:', len(h), '| first:', (h.index[0].strftime('%H:%M') + f'  {h.prev.iloc[0]:.1f} -> {h.D.iloc[0]:.1f}') if len(h) else '-')
print('total qualifying (all, not first-only):', tot)
