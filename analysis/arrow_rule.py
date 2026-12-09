import numpy as np, pandas as pd
pd.set_option('display.width', 250)
vr = pd.read_pickle(r'd:\practice\python\algo7\output\vr_replay.pkl')


def candles(d):
    g = vr[vr.date == d].sort_values('ts').copy()
    g['c5'] = g.ts.dt.floor('5min')
    c = g.groupby('c5').agg(D=('vr_volume_diff', 'last'), ces=('vr_ce_strike', 'last'), pes=('vr_pe_strike', 'last'),
                            spot=('spot_price', 'last'), hi=('spot_price', 'max'), lo=('spot_price', 'min'))
    c['D'] /= 1e5
    c['dD'] = c.D.diff()
    c['strike_chg'] = (c.ces != c.ces.shift()) | (c.pes != c.pes.shift())
    return c


rows = []
for d in sorted(vr.date.unique()):
    if d < '2026-10-19': continue          # same period you are charting
    c = candles(d).dropna(subset=['dD'])
    # RULE: first candle of the day whose D >= 100 AND whose jump vs previous candle >= 100 (previous candle D < 100)
    prev = c.D.shift()
    hit = c[(c.D >= 100) & (c.dD >= 100) & (prev < 100)]
    hit_neg = c[(c.D <= -100) & (c.dD <= -100) & (prev > -100)]
    for side, h in (('+', hit), ('-', hit_neg)):
        if h.empty: continue
        t = h.index[0]
        i = c.index.get_loc(t)
        r = dict(date=d, side=side, candle_start=t.strftime('%H:%M'), D_prev=round(float(prev[t]), 1), D=round(float(c.D[t]), 1),
                 strike_changed=bool(c.strike_chg[t]), spot=c.spot[t])
        for k in (1, 3, 6):                    # candles after (5/15/30 min)
            r[f'spot+{k*5}m'] = round(float(c.spot.iloc[i + k] - c.spot[t]), 1) if i + k < len(c) else np.nan
        rows.append(r)
r = pd.DataFrame(rows)
print(r.to_string(index=False))
p = r[r.side == '+']
print('\nbullish-D (+) arrows:', len(p), ' days w/o any:', vr[vr.date >= '2026-10-19'].date.nunique() - len(p))
print('  strike changed on arrow candle:', int(p.strike_changed.sum()), 'of', len(p))
print('  fired before 10:00:', int((p.candle_start < '10:00').sum()), ' | 10:00-12:00:', int(((p.candle_start >= '10:00') & (p.candle_start < '12:00')).sum()), ' | after 12:00:', int((p.candle_start >= '12:00').sum()))
print(p[['spot+5m', 'spot+15m', 'spot+30m']].describe().round(1).loc[['count', 'mean', '50%']])
print('  P(spot lower after 15m):', round((p['spot+15m'] < 0).mean(), 2), ' after 30m:', round((p['spot+30m'] < 0).mean(), 2))
n = r[r.side == '-']
print('\nbearish-D (-) arrows:', len(n)); print(n[['spot+5m', 'spot+15m', 'spot+30m']].describe().round(1).loc[['count', 'mean', '50%']])
