import pandas as pd
vr = pd.read_pickle(r'd:\practice\python\algo7\output\vr_replay.pkl')
for d in ['2026-12-03', '2026-12-04']:
    g = vr[vr.date == d].sort_values('ts').copy()
    g['c5'] = g.ts.dt.floor('5min')
    c = g.groupby('c5').agg(D=('vr_volume_diff', 'last'), ce=('vr_ce_strike', 'last'), pe=('vr_pe_strike', 'last'))
    c['D'] /= 1e5
    c['prev'] = c.D.shift()
    c['pct'] = (c.D - c.prev) / c.prev.abs() * 100
    print(d)
    print(c.between_time('09:15', '11:00').round(1).to_string())
