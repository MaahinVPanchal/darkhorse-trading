"""Hard risk limits enforced in code, never in a prompt.

The LLM (and the strategy) can only ever *request* a trade; this module can
veto it. Limits may be tightened in config, never bypassed by the bot itself.
"""

from datetime import datetime, timezone


def _minutes_since(ts):
    t = datetime.fromisoformat(ts)
    return (datetime.now(timezone.utc) - t).total_seconds() / 60.0


def check(entry_notional, equity, journal, cfg, is_paper=True, coin=None, prices=None):
    """Return (allowed, reasons). is_paper skips exchange-minimum checks since
    simulated fills have no venue constraints."""
    limits = cfg["risk"]
    reasons = []

    if not is_paper and entry_notional < 10.0:
        reasons.append(
            f"notional ${entry_notional:.2f} is below Hyperliquid's ~$10 minimum order size")

    if journal.trades_today() >= limits["max_trades_per_day"]:
        reasons.append(f"daily trade cap reached ({limits['max_trades_per_day']})")

    cooldown = limits.get("cooldown_after_stop_min", 0)
    if cooldown and coin:
        last_sl = journal.last_stop_loss_ts(coin)
        if last_sl:
            mins = _minutes_since(last_sl)
            if mins < cooldown:
                reasons.append(
                    f"cooldown: stop-loss on {coin} was {mins:.0f} min ago "
                    f"(waiting {cooldown})")

    start = journal.opening_equity_today()
    day_drawdown_pct = (start - equity) / start * 100 if start and start > 0 else 0.0
    if day_drawdown_pct >= limits["daily_loss_limit_pct"]:
        reasons.append(
            f"daily equity loss {day_drawdown_pct:.1f}% hit the "
            f"{limits['daily_loss_limit_pct']}% loss limit")

    max_notional = equity * limits["max_position_pct_of_equity"] / 100.0
    if entry_notional > max_notional:
        reasons.append(
            f"notional ${entry_notional:.2f} exceeds "
            f"{limits['max_position_pct_of_equity']}% of equity ${equity:.2f}")

    marks = prices or {}
    gross = sum(abs(pos["qty"]) * marks.get(pos["coin"], pos["avg_price"])
                for pos in journal.all_positions())
    gross_limit = equity * limits.get("max_gross_exposure_pct_of_equity", 100) / 100
    if gross + entry_notional > gross_limit:
        reasons.append(f"gross exposure would exceed ${gross_limit:.2f}")

    return (not reasons), reasons
