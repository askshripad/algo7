"""Replay VR (volume-range) CE/PE strikes for each saved day from the live snapshot DB, using the project's own tracker."""
import sys, sqlite3
sys.path.insert(0, r'd:\practice\python\algo7\src')
from datetime import datetime
import pandas as pd
from nifty_algo.core.nifty_chart_tracker import NiftyChartTracker

LIVE = r'file:d:\practice\python\algo7\algo_logs\algo_trading_data.db?mode=ro'
OUT = r'd:\practice\python\algo7\output\vr_replay.pkl'
START = '2026-03-17'


def replay_day(c, d):
    spots = c.execute("select timestamp, coalesce(nifty_spot,spot_price) from nifty_spot where date=? order by timestamp", (d,)).fetchall()
    spot_by = {t: s for t, s in spots if s}
    rows = c.execute("select timestamp,strike,option_type,ltp,volume_raw from options_data where date=? order by timestamp,id", (d,)).fetchall()
    chain = {}
    for t, k, ot, ltp, v in rows:
        chain.setdefault(t, []).append(dict(strike=k, option_type=ot, ltp=ltp, LTP=ltp, volume=v, Volume=v))
    tr = NiftyChartTracker(atm_offset_points=100, strike_interval=50, lot_size=75)
    tr.reset()
    out = []
    last_spot = None
    for t in sorted(chain):
        s = spot_by.get(t, last_spot)
        if s is None: continue
        last_spot = s
        now = datetime.fromisoformat(f'{d}T{t}')
        snap = tr.update(chain[t], s, record_history=False, now=now)
        if snap is None: continue
        r = tr.snapshot_to_dict(snap)
        r['ts'] = now
        r['n_chain'] = len(chain[t])
        out.append(r)
    return out


if __name__ == '__main__':
    c = sqlite3.connect(LIVE, uri=True)
    dates = [r[0] for r in c.execute("select distinct date from options_data where date>=? order by date", (START,))]
    allr = []
    for d in dates:
        try:
            rr = replay_day(c, d)
        except Exception as e:
            print('fail', d, e); continue
        for r in rr: r['date'] = d
        allr += rr
        print(d, len(rr), flush=True)
    df = pd.DataFrame(allr)
    df.to_pickle(OUT)
    print(df.shape, df.columns.tolist())
