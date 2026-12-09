import sqlite3
import pandas as pd

c = sqlite3.connect('db/strangle_data.db')
o = pd.read_sql("select * from strangle_history", c)
i = pd.read_sql("select trade_date,timestamp,open,high,low,close from nifty_index_history", c)
print(o.source.value_counts())
print(o.volume_delta.notna().sum(), o.volume_raw.notna().sum())
print(o.groupby(['trade_date', 'expiry_date', 'option_side', 'strike']).size().groupby('trade_date').size().describe())
o0 = o[o.timestamp.str.endswith('09:15:00')].merge(
    i[i.timestamp.str.endswith('09:15:00')][['trade_date', 'open']].rename(columns={'open': 'spot'}), on='trade_date')
o0['dist'] = o0.strike - o0.spot
o0['dte'] = (pd.to_datetime(o0.expiry_date) - pd.to_datetime(o0.trade_date)).dt.days
print(o0[['trade_date', 'expiry_date', 'option_side', 'strike', 'spot', 'dist', 'open', 'dte']].iloc[::7].to_string())
print(o0.groupby('option_side')[['open', 'dist']].describe().T)
# counts of bars per leg
g = o.groupby(['trade_date', 'expiry_date', 'option_side', 'strike']).size()
print(g.value_counts())
