import numpy as np, pandas as pd
pd.set_option('display.width', 250)
vr = pd.read_pickle(r'd:\practice\python\algo7\output\vr_replay.pkl')


def candles(d):
    g = vr[vr.date == d].sort_values('ts').copy()
    g['c5'] = g.ts.dt.floor('5min')
    last = g.groupby('c5').agg(D=('vr_volume_diff', 'last'), ce=('vr_ce_volume', 'last'), pe=('vr_pe_volume', 'last'),
                               ces=('vr_ce_strike', 'last'), pes=('vr_pe_strike', 'last'), spot=('spot_price', 'last'),
                               n=('ts', 'size'))
    last['D'] = last.D / 1e5
    last['dD'] = last.D.diff()
    return last


for d in ('2026-11-26', '2026-11-27'):
    c = candles(d)
    print(d)
    print(c.round(1).head(24).to_string())
    print()
# how often would "second candle diff >= 100 and it is the biggest jump" fire, across all days Oct19+
rows = []
for d in sorted(vr[vr.date >= '2026-10-19'].date.unique()):
    c = candles(d).dropna(subset=['dD'])
    c = c[c.index.time <= pd.Timestamp('2000-01-01 15:25').time()]
    if c.empty: continue
    cand = c[c.D >= 100]
    if cand.empty:
        rows.append(dict(date=d, fired=False)); continue
    mx_t = c.dD.idxmax()
    first_big = c[(c.D >= 100) & (c.dD >= 50)]
    rows.append(dict(date=d, fired=True, max_jump_time=mx_t.strftime('%H:%M'), max_jump=round(c.dD.max(), 0), D_at=round(c.D[mx_t], 0),
                     max_jump_has_D100=bool(c.D[mx_t] >= 100), first_cross_time=first_big.index[0].strftime('%H:%M') if len(first_big) else None,
                     n_candles_D100=len(cand), n_jump50_D100=len(first_big)))
r = pd.DataFrame(rows)
print(r.to_string(index=False))
