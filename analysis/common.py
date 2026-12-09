"""Shared loaders / simulator for intraday option research on db/strangle_data.db."""
from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd

DB = r'd:\practice\python\algo7\db\strangle_data.db'


def load():
    c = sqlite3.connect(DB)
    o = pd.read_sql('select * from strangle_history', c)
    i = pd.read_sql('select trade_date,timestamp,open,high,low,close from nifty_index_history', c)
    c.close()
    # dedupe (prefer breeze, which has full-day coverage)
    o['pri'] = (o.source != 'breeze').astype(int)
    o = (o.sort_values(['trade_date', 'expiry_date', 'option_side', 'strike', 'timestamp', 'pri'])
         .drop_duplicates(['trade_date', 'expiry_date', 'option_side', 'strike', 'timestamp']))
    i = i.drop_duplicates(['timestamp'])
    # only complete index days
    n = i.groupby('trade_date').size()
    full_days = n[n >= 370].index
    i = i[i.trade_date.isin(full_days)].copy()
    o = o[o.trade_date.isin(full_days)].copy()
    o['leg'] = (o.trade_date + '|' + o.expiry_date + '|' + o.option_side + '|' + o.strike.astype(str))
    cnt = o.groupby('leg').size()
    o = o[o.leg.isin(cnt[cnt >= 370].index)].copy()
    o['dte'] = (pd.to_datetime(o.expiry_date) - pd.to_datetime(o.trade_date)).dt.days
    return o.reset_index(drop=True), i.reset_index(drop=True)


def legs(o, i):
    """Yield dict per leg with aligned numpy arrays (option + index) on the index minute grid."""
    idx = i.set_index('timestamp')
    for leg, g in o.groupby('leg', sort=True):
        g = g.set_index('timestamp')
        td = g.trade_date.iloc[0]
        ix = idx[idx.trade_date == td]
        j = ix.join(g[['open', 'high', 'low', 'close', 'volume']], rsuffix='_o', how='inner')
        if len(j) < 370:
            continue
        yield dict(
            leg=leg, date=td, side=g.option_side.iloc[0], strike=int(g.strike.iloc[0]),
            dte=int(g.dte.iloc[0]), ts=j.index.values,
            o=j.open_o.values, h=j.high_o.values, l=j.low_o.values, c=j.close_o.values,
            v=j.volume.values.astype(float),
            io=j.open.values, ih=j.high.values, il=j.low.values, ic=j.close.values,
        )


def sim(L, e, direction, tp, sl, last=370, slip=0.0):
    """Enter at OPEN of bar e (signal was on bar e-1 close). direction +1 long / -1 short.
    SL assumed hit first when both in same bar. Returns (pnl_points, exit_bar, reason)."""
    o, h, l, c = L['o'], L['h'], L['l'], L['c']
    if e >= last or e >= len(o):
        return None
    ent = o[e]
    if direction > 0:
        tpp, slp = ent + tp, ent - sl
        for k in range(e, last):
            if l[k] <= slp:
                return -sl - slip, k, 'SL'
            if h[k] >= tpp:
                return tp - slip, k, 'TP'
        return c[last - 1] - ent - slip, last - 1, 'EOD'
    else:
        tpp, slp = ent - tp, ent + sl
        for k in range(e, last):
            if h[k] >= slp:
                return -sl - slip, k, 'SL'
            if l[k] <= tpp:
                return tp - slip, k, 'TP'
        return ent - c[last - 1] - slip, last - 1, 'EOD'
