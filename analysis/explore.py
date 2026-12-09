import sqlite3
c = sqlite3.connect('db/strangle_data.db')
for n, s in c.execute("select name,sql from sqlite_master").fetchall():
    print(n)
    print(s)
    if s and s.startswith('CREATE TABLE'):
        print('rows:', c.execute(f'select count(*) from "{n}"').fetchone())
        for r in c.execute(f'select * from "{n}" limit 3'):
            print(r)
    print()
