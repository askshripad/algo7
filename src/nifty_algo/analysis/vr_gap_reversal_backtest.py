"""
Which volume spike, after a close outside the first 5 minutes, marks a reversal?

The chart's volume bar is the running VR call volume minus VR put volume.
That level stays tall after a spike, so "higher than the last bar" keeps firing.
This compares that level with the volume actually added during the candle
(the increase in VR call volume plus VR put volume, and only while the
selected strikes did not change).

A reversal, for an upside close, is price trading back to the opening-range
high within the window. For a downside close, price trading back to the low.
The 09:15 candle is the range itself and is never a signal.

Research only. Not a trading recommendation.
"""
from __future__ import annotations

import statistics
import sys
from dataclasses import dataclass
from datetime import datetime

from nifty_algo.api.server import _build_nifty_historical_history_from_db


@dataclass
class Candle:
    start: datetime
    o: float
    h: float
    l: float
    c: float
    ce_vol: float
    pe_vol: float
    ce_strike: int | None
    pe_strike: int | None
    diff: float
    impulse: float | None  # shares added on the VR strikes during this candle


def _floor_5(ts: datetime) -> datetime:
    return ts.replace(minute=(ts.minute // 5) * 5, second=0, microsecond=0)


def _candles(history: list[dict]) -> list[Candle]:
    buckets: dict[datetime, dict] = {}
    for row in history:
        raw = row.get("timestamp")
        spot = row.get("spot_price")
        if not raw or spot is None:
            continue
        try:
            ts = datetime.fromisoformat(str(raw))
            px = float(spot)
        except (TypeError, ValueError):
            continue
        if px <= 1000:
            continue
        key = _floor_5(ts)
        bar = buckets.get(key)
        ce = float(row.get("vr_ce_volume") or 0)
        pe = float(row.get("vr_pe_volume") or 0)
        if bar is None:
            buckets[key] = {
                "o": px, "h": px, "l": px, "c": px, "t": ts,
                "ce": ce, "pe": pe,
                "ce_s": row.get("vr_ce_strike"), "pe_s": row.get("vr_pe_strike"),
            }
            continue
        if px > bar["h"]:
            bar["h"] = px
        if px < bar["l"]:
            bar["l"] = px
        if ts >= bar["t"]:
            bar["t"] = ts
            bar["c"] = px
            bar["ce"] = ce
            bar["pe"] = pe
            bar["ce_s"] = row.get("vr_ce_strike")
            bar["pe_s"] = row.get("vr_pe_strike")
    ordered = [buckets[k] | {"start": k} for k in sorted(buckets)]
    out: list[Candle] = []
    prev = None
    for bar in ordered:
        impulse = None
        if prev is not None and bar["ce_s"] and bar["pe_s"] and bar["ce_s"] == prev["ce_s"] and bar["pe_s"] == prev["pe_s"]:
            impulse = max(0.0, bar["ce"] - prev["ce"]) + max(0.0, bar["pe"] - prev["pe"])
        out.append(
            Candle(
                start=bar["start"],
                o=bar["o"], h=bar["h"], l=bar["l"], c=bar["c"],
                ce_vol=bar["ce"], pe_vol=bar["pe"],
                ce_strike=bar["ce_s"], pe_strike=bar["pe_s"],
                diff=bar["ce"] - bar["pe"],
                impulse=impulse,
            )
        )
        prev = bar
    return out


def _excursions(candles: list[Candle], i: int, side: int, n: int) -> tuple[float, float] | None:
    """Points back toward the range, and points of further extension, over the next n candles."""
    end = min(len(candles), i + 1 + n)
    window = candles[i + 1 : end]
    if len(window) < min(n, 3):
        return None
    if side > 0:
        pull = candles[i].c - min(c.l for c in window)
        extend = max(c.h for c in window) - candles[i].c
    else:
        pull = max(c.h for c in window) - candles[i].c
        extend = candles[i].c - min(c.l for c in window)
    return pull, extend


def _reversal(candles: list[Candle], i: int, side: int, or_high: float, or_low: float, n: int) -> bool | None:
    """side +1 broke the high, -1 broke the low. None if the window is incomplete."""
    end = min(len(candles), i + 1 + n)
    if end <= i + 1:
        return None
    window = candles[i + 1 : end]
    if len(window) < n and candles[-1].start.hour < 15:
        return None
    if side > 0:
        return any(c.l <= or_high for c in window)
    return any(c.h >= or_low for c in window)


def _prior_median(values: list[float], i: int, lookback: int) -> float | None:
    sample = [v for v in values[max(0, i - lookback) : i] if v is not None and v > 0]
    if len(sample) < 3:
        return None
    return statistics.median(sample)


def run_days(dates: list[str]) -> None:
    lookback = 6
    windows = (3, 6)  # 15 min, 30 min
    # name -> list of (hit, total) per window, and points of reversal-minus-extension
    rules = [
        "any outside close",
        "bar |CE-PE| >= 2x prior",
        "added vol >= 1.5x prior",
        "added vol >= 2x prior",
        "added vol >= 2.5x prior",
        "added vol >= 3x prior",
        "new high added vol + outside",
        "day's highest added vol, if outside",
    ]
    hits = {r: {n: [0, 0] for n in windows} for r in rules}
    detail_rules = ("any outside close", "added vol >= 2x prior", "bar |CE-PE| >= 2x prior")
    detail = {r: [] for r in detail_rules}
    examples: list[str] = []

    for trade_date in dates:
        payload = _build_nifty_historical_history_from_db(trade_date, 0)
        history = payload.get("history") or []
        levels = payload.get("or_levels") or {}
        or_high = levels.get("or_high")
        or_low = levels.get("or_low")
        if payload.get("status") != "ok" or not or_high or not or_low or or_high <= or_low:
            continue
        candles = _candles(history)
        if len(candles) < 12:
            continue
        impulses = [c.impulse for c in candles]
        abs_diff = [abs(c.diff) for c in candles]
        best_i = None
        best_imp = -1.0
        for i, c in enumerate(candles):
            if c.impulse is not None and c.impulse > best_imp and c.start.hour >= 9:
                # day's highest is hindsight; recorded after the loop via max
                pass
            side = 1 if c.c > or_high else -1 if c.c < or_low else 0
            if c.start.hour == 9 and c.start.minute < 20:
                side = 0  # the range candle
            imp_med = _prior_median([v or 0 for v in impulses], i, lookback)
            diff_med = _prior_median(abs_diff, i, lookback)
            prior_max = max((v for v in impulses[:i] if v), default=None)
            flags = {
                "any outside close": side != 0,
                "bar |CE-PE| >= 2x prior": side != 0 and diff_med and abs(c.diff) >= 2 * diff_med,
                "added vol >= 1.5x prior": side != 0 and c.impulse and imp_med and c.impulse >= 1.5 * imp_med,
                "added vol >= 2x prior": side != 0 and c.impulse and imp_med and c.impulse >= 2 * imp_med,
                "added vol >= 2.5x prior": side != 0 and c.impulse and imp_med and c.impulse >= 2.5 * imp_med,
                "added vol >= 3x prior": side != 0 and c.impulse and imp_med and c.impulse >= 3 * imp_med,
                "new high added vol + outside": side != 0 and c.impulse and prior_max is not None and c.impulse >= prior_max and c.impulse >= (imp_med or 0),
            }
            if c.impulse is not None and c.impulse > best_imp:
                best_imp = c.impulse
                best_i = i
            for name, on in flags.items():
                if not on:
                    continue
                for n in windows:
                    rev = _reversal(candles, i, side, or_high, or_low, n)
                    if rev is None:
                        continue
                    hits[name][n][1] += 1
                    hits[name][n][0] += int(rev)
                if name in detail:
                    move = _excursions(candles, i, side, 6)
                    if move:
                        dist = (c.c - or_high) if side > 0 else (or_low - c.c)
                        detail[name].append((c.start.hour * 60 + c.start.minute, dist, move[0], move[1]))
        if best_i is not None:
            c = candles[best_i]
            side = 1 if c.c > or_high else -1 if c.c < or_low else 0
            if side:
                for n in windows:
                    rev = _reversal(candles, best_i, side, or_high, or_low, n)
                    if rev is None:
                        continue
                    hits["day's highest added vol, if outside"][n][1] += 1
                    hits["day's highest added vol, if outside"][n][0] += int(rev)
                examples.append(
                    f"{trade_date} {c.start:%H:%M} close {c.c:.1f} OR {or_low:.1f}-{or_high:.1f} "
                    f"added {c.impulse/1e5:.1f}L {'above' if side > 0 else 'below'}"
                )

    print(f"sessions {len(dates)}  reversal = back inside the broken side within the window")
    print(f"{'rule':<40} {'15m':>14} {'30m':>14}")
    for name in rules:
        cells = []
        for n in windows:
            h, t = hits[name][n]
            cells.append(f"{h}/{t} {100*h/t:.0f}%" if t else "—")
        print(f"{name:<40} {cells[0]:>14} {cells[1]:>14}")
    print("30m after the close: median points back toward the range, vs further extension")
    for name in detail_rules:
        rows = detail[name]
        if not rows:
            continue
        back = statistics.median(r[2] for r in rows)
        ext = statistics.median(r[3] for r in rows)
        dist = statistics.median(r[1] for r in rows)
        mins = statistics.median(r[0] for r in rows)
        beat = sum(1 for r in rows if r[2] > r[3])
        print(
            f"  {name}: n={len(rows)} median time {int(mins)//60}:{int(mins)%60:02d} "
            f"extension beyond OR {dist:.0f}pt  pullback {back:.0f}pt  further {ext:.0f}pt  "
            f"pullback larger {100*beat/len(rows):.0f}%"
        )
    print("day high examples:")
    for line in examples[:12]:
        print(" ", line)


def main() -> None:
    import sqlite3
    from pathlib import Path

    db = Path("algo_logs/algo_trading_data.db")
    conn = sqlite3.connect(db)
    dates = [
        r[0]
        for r in conn.execute(
            "SELECT date FROM nifty_spot GROUP BY date ORDER BY date DESC LIMIT 24"
        )
    ]
    conn.close()
    dates = list(reversed(dates))
    run_days(dates)


if __name__ == "__main__":
    sys.exit(main())
