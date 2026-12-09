import pandas as pd
vr = pd.read_pickle(r'd:\practice\python\algo7\output\vr_replay.pkl')
tot_all = 0
for d in sorted(vr.date.unique()):
    if d < '2026-10-19':
        continue
    g = vr[vr.date == d].sort_values('ts').copy()
    g['c5'] = g.ts.dt.floor('5min')
    c = g.groupby('c5').agg(D=('vr_volume_diff', 'last'))
    c['D'] /= 1e5
    c['prev'] = c.D.shift()
    hit = c[(c.D.abs() >= 100) & (c.prev.abs() > 0) & (c.D.abs() > c.prev.abs())
            & ((c.D - c.prev).abs() / c.prev.abs() > 0.5)]
    tot_all += len(hit)
    if len(hit):
        h = hit.iloc[0]
        print(d, 'n=%d' % len(hit), 'first start %s end %s  %.1f -> %.1f' % (
            hit.index[0].strftime('%H:%M'), (hit.index[0] + pd.Timedelta(minutes=5)).strftime('%H:%M'), h.prev, h.D))
    else:
        print(d, '-')
print('total', tot_all)
