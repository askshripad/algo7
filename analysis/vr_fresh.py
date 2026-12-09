import sqlite3, pandas as pd, numpy as np
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
c = sqlite3.connect(r'file:d:\practice\python\algo7\algo_logs\algo_trading_data.db?mode=ro', uri=True)
x = pd.read_sql("select timestamp,strike,option_type,ltp,volume_raw from options_data where date='2026-11-05' and timestamp between '12:45:00' and '13:10:00' order by timestamp,id", c)
print(x.head(60).to_string())
df = pd.read_pickle(r'd:\practice\python\algo7\output\vr_replay.pkl')
df = df[df.date >= '2026-10-01'].copy()
# freshness: did the VR price or volume change vs previous snapshot
df = df.sort_values(['date', 'ts'])
g = df.groupby('date')
df['ce_chg'] = (g.vr_ce_price.diff().fillna(1) != 0) | (g.vr_ce_volume.diff().fillna(1) != 0)
df['pe_chg'] = (g.vr_pe_price.diff().fillna(1) != 0) | (g.vr_pe_volume.diff().fillna(1) != 0)
df['last_t'] = df.ts.dt.hour * 60 + df.ts.dt.minute
def frozen_from(d):
    ch = d[d.ce_chg | d.pe_chg]
    return ch.ts.max().strftime('%H:%M') if len(ch) else None
print(df.groupby('date').apply(lambda d: pd.Series(dict(n=len(d), ce_fresh=d.ce_chg.mean(), pe_fresh=d.pe_chg.mean(), last_change=frozen_from(d)))).round(2).to_string())
