import pandas as pd, glob
for f in sorted(glob.glob(r'd:\practice\python\algo7\output\orb_backtest*.csv')):
    d = pd.read_csv(f)
    t = d[d.status == 'traded']
    print(f.split('\\')[-1], 'rows', len(d), 'traded', len(t), 'sum pts', round(t.pnl_points.sum(), 1),
          'win', round((t.pnl_points > 0).mean(), 2), 'avg', round(t.pnl_points.mean(), 2))
    print(' ', t.exit_reason.value_counts().to_dict(), t.side.value_counts().to_dict(), d.status.value_counts().to_dict())
    print(' win avg', round(t[t.pnl_points > 0].pnl_points.mean(), 1), 'loss avg', round(t[t.pnl_points <= 0].pnl_points.mean(), 1))
