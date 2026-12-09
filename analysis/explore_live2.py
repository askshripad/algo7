import sqlite3, pandas as pd
pd.set_option('display.width', 250)
c = sqlite3.connect(r'file:d:\practice\python\algo7\algo_logs\algo_trading_data.db?mode=ro', uri=True)
q = lambda s, p=(): pd.read_sql(s, c, params=p)
d = '2026-10-21'
x = q("select timestamp,symbol,strike,option_type,ltp,volume,volume_raw,volume_delta from options_data where date=? order by timestamp limit 40", (d,))
print(x.to_string())
print(q("select symbol, count(*) n, min(timestamp) a, max(timestamp) b from options_data where date=? group by symbol", (d,)).to_string())
print(q("select * from nifty_spot where date=? limit 5", (d,)))
print(q("select substr(date,1,7) m, count(distinct date) days, sum(volume_raw is not null) vr, sum(volume_delta is not null) vd, count(*) n from options_data group by m").to_string())
