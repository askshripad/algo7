"""Nearest Nifty expiry and session spot from smarttrade.nifty_optionchain."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OptionChainSession:
    """One cash session as stored in nifty_optionchain."""

    expiry: date | None
    first_spot: float | None
    created_at: datetime | None


def _connect():
    from nifty_algo.config import config

    host = (getattr(config, "DB_HOST", "") or "").strip()
    name = (getattr(config, "DB_NAME", "") or "").strip()
    user = (getattr(config, "DB_USER", "") or "").strip()
    if not host or not name or not user:
        return None
    try:
        import psycopg2
    except ImportError:
        logger.warning("psycopg2 is not installed; nifty_optionchain lookup skipped")
        return None
    try:
        return psycopg2.connect(
            host=host,
            port=int(getattr(config, "DB_PORT", 5432) or 5432),
            dbname=name,
            user=user,
            password=getattr(config, "DB_PASSWORD", "") or "",
            sslmode=(getattr(config, "DB_SSLMODE", "") or "prefer"),
            connect_timeout=5,
            options="-c statement_timeout=4000",
        )
    except Exception as e:
        logger.warning("nifty_optionchain connect failed: %s", e)
        return None


def list_session_expiries(trade_date: date) -> list[date]:
    """Expiry dates listed in the option chain for this session, nearest first."""
    conn = _connect()
    if conn is None:
        return []
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT expiry_date
            FROM smarttrade.nifty_optionchain
            WHERE date = %s
              AND expiry_date >= %s
            ORDER BY expiry_date
            """,
            (trade_date, trade_date),
        )
        return [row[0] for row in cur.fetchall() if row[0] is not None]
    except Exception as e:
        logger.warning("nifty_optionchain expiries failed for %s: %s", trade_date.isoformat(), e)
        return []
    finally:
        conn.close()


def lookup_optionchain_session(trade_date: date) -> OptionChainSession | None:
    """
    Nearest expiry on or after ``trade_date``, and the first ``spot_close`` that day.

    Rows are selected by the indexed ``date`` column (the session). ``created_at``
    orders the first print — the chain usually lands between 09:18 and 09:20.
    """
    conn = _connect()
    if conn is None:
        return None
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT MIN(expiry_date)
            FROM smarttrade.nifty_optionchain
            WHERE date = %s
              AND expiry_date >= %s
            """,
            (trade_date, trade_date),
        )
        exp_row = cur.fetchone()
        expiry = exp_row[0] if exp_row and exp_row[0] is not None else None

        cur.execute(
            """
            SELECT spot_close, created_at
            FROM smarttrade.nifty_optionchain
            WHERE date = %s
              AND spot_close IS NOT NULL
              AND spot_close > 0
              AND created_at >= %s
              AND created_at < %s
            ORDER BY created_at ASC
            LIMIT 1
            """,
            (trade_date, datetime.combine(trade_date, datetime.min.time()), datetime.combine(trade_date + timedelta(days=1), datetime.min.time())),
        )
        spot_row = cur.fetchone()
        first_spot = float(spot_row[0]) if spot_row and spot_row[0] is not None else None
        created_at = spot_row[1] if spot_row else None
        if expiry is None and first_spot is None:
            return None
        return OptionChainSession(expiry=expiry, first_spot=first_spot, created_at=created_at)
    except Exception as e:
        logger.warning("nifty_optionchain lookup failed for %s: %s", trade_date.isoformat(), e)
        return None
    finally:
        conn.close()
