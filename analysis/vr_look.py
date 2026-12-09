import pandas as pd
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
df = pd.read_pickle(r'd:\practice\python\algo7\output\vr_replay.pkl')
print(df.date.min(), df.date.max(), df.date.nunique())
d = df[df.date == '2026-11-05']
print(d[['ts', 'spot_price', 'vr_ce_strike', 'vr_pe_strike', 'vr_ce_price', 'vr_pe_price', 'vr_ce_volume', 'vr_pe_volume', 'vr_volume_diff', 'call_volume_range', 'put_volume_range']].iloc[::25].to_string())
x = df[df.date >= '2026-10-01']
print(x.groupby('date').agg(n=('ts', 'size'), ce_strikes=('vr_ce_strike', 'nunique'), pe_strikes=('vr_pe_strike', 'nunique'),
                            dmin=('vr_volume_diff', 'min'), dmax=('vr_volume_diff', 'max')).to_string())
