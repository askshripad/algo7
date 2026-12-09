import sqlite3
import pandas as pd

c = sqlite3.connect('db/strangle_data.db')
q = lambda s: pd.read_sql(s, c)
print(q("select trade_date, count(*) n, min(timestamp) a, max(timestamp) b from nifty_index_history group by trade_date").to_string())
print(q("select expiry_date, count(distinct trade_date) days, count(distinct strike) strikes, min(strike) mn, max(strike) mx, count(*) n from strangle_history group by expiry_date").to_string())
print(q("select trade_date, expiry_date, count(distinct strike) k, count(*) n from strangle_history group by trade_date, expiry_date limit 400").to_string())
