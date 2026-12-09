import sqlite3
c = sqlite3.connect(r'file:d:\practice\python\algo7\algo_logs\algo_trading_data.db?mode=ro', uri=True)
for n, s in c.execute("select name,sql from sqlite_master where type in ('table','index')").fetchall():
    print(n); print(s)
    if s and s.startswith('CREATE TABLE'):
        print('rows', c.execute(f'select count(*) from "{n}"').fetchone())
        for r in c.execute(f'select * from "{n}" limit 2'): print(r)
    print()
print(c.execute("select date, count(*), min(timestamp), max(timestamp), count(distinct strike) from options_data group by date").fetchall())
print(c.execute("select date, count(*), min(timestamp), max(timestamp) from nifty_spot group by date").fetchall())
