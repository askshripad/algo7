"""Build per-day snapshot tables for VR research: VR state (from project tracker replay) + forward-filled price matrix of every saved strike."""
import sqlite3, pickle
import numpy as np, pandas as pd

LIVE = r'file:d:\practice\python\algo7\algo_logs\algo_trading_data.db?mode=ro'
vr = pd.read_pickle(r'd:\practice\python\algo7\output\vr_replay.pkl')
c = sqlite3.connect(LIVE, uri=True)
days = {}
summary = []
for d, g in vr.groupby('date'):
    o = pd.read_sql("select timestamp,symbol,strike,option_type,ltp,volume_raw from options_data where date=? order by timestamp,id", c, params=(d,))
    if o.empty: continue
    o['exp'] = [s[:-(len(str(int(k))) + 2)] for s, k in zip(o.symbol, o.strike)]
    dom = o.exp.value_counts().index[0]
    o = o[o.exp == dom]
    o['ts'] = pd.to_datetime(d + ' ' + o.timestamp)
    o = o.drop_duplicates(['ts', 'strike', 'option_type'], keep='last')
    px = o.pivot(index='ts', columns=['strike', 'option_type'], values='ltp').sort_index().ffill()
    # price availability: was this strike actually printed at this timestamp?
    fresh = o.pivot(index='ts', columns=['strike', 'option_type'], values='ltp').sort_index().notna()
    g = g.sort_values('ts').drop_duplicates('ts', keep='last').set_index('ts')
    g = g.loc[g.index.isin(px.index)]
    rows_per_ts = o.groupby('ts').size().mean()
    summary.append(dict(date=d, snaps=len(g), strikes=o.strike.nunique(), rows_per_snap=round(rows_per_ts, 1), exp=dom))
    days[d] = dict(vr=g, px=px, fresh=fresh, exp=dom)
s = pd.DataFrame(summary)
pd.set_option('display.width', 200)
print(s.to_string())
pickle.dump(days, open(r'd:\practice\python\algo7\output\vr_days.pkl', 'wb'))
