import sqlite3, pandas as pd
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
c = sqlite3.connect(r'd:\practice\python\algo7\db\strangle_data.db')
q = lambda s, p=(): pd.read_sql(s, c, params=p)
print(q("select trade_date, expiry_date, option_side, strike, source, count(*) n, sum(volume_raw is not null) vr, sum(volume_delta is not null) vd from strangle_history where trade_date>='2026-09-01' group by 1,2,3,4,5").to_string())
x = q("select timestamp, option_side, strike, expiry_date, open,close, volume, volume_raw, volume_delta, source from strangle_history where trade_date='2026-10-05' and timestamp between '2026-10-05 09:30:00' and '2026-10-05 09:50:00' order by timestamp, option_side")
print(x.to_string())
