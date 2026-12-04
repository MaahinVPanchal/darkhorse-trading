"""MAINNET adapter: real money, real risk. Triple-gated.

Refuses to initialize unless ALL of:
  1. config live.enabled == true
  2. config live.acknowledgement == "I-ACCEPT-REAL-MONEY-RISK" (exact string)
  3. the pre-registered promotion criteria PASS (computed from the journal,
     not from the log file -- see promotion.py)
  4. HYPERLIQUID_MAINNET_KEY is set, and MUST belong to a trade-only API
     wallet (cannot withdraw). Never your seed phrase.

Even then: start with an amount you are completely fine losing.
"""

import os
import math

from eth_account import Account
from hyperliquid.exchange import Exchange
from hyperliquid.info import Info

from .guards import is_halted
from .promotion import check as promotion_check
from .testnet_broker import TestnetBroker
from .utils_urls import MAINNET_URL


def mainnet_account_address():
    address = os.environ.get("HYPERLIQUID_MAINNET_ACCOUNT_ADDRESS", "").lower()
    if len(address) != 42 or not address.startswith("0x") or any(
            char not in "0123456789abcdef" for char in address[2:]):
        raise RuntimeError("Set HYPERLIQUID_MAINNET_ACCOUNT_ADDRESS to the funded account's public address")
    return address


class MainnetBroker(TestnetBroker):
    """Identical mechanics to the testnet adapter -- only the venue URL,
    the key, and the gates differ."""

    def __init__(self, journal, cfg, *, emergency=False):
        live = cfg.get("live", {})
        if not emergency and not live.get("enabled"):
            raise RuntimeError("live.enabled is false in config.json")
        if not emergency and live.get("acknowledgement") != "I-ACCEPT-REAL-MONEY-RISK":
            raise RuntimeError('live.acknowledgement must be exactly '
                               '"I-ACCEPT-REAL-MONEY-RISK"')
        if not emergency:
            from .journal import Journal
            paper = Journal()
            try:
                ok, checks = promotion_check(paper, cfg)
            finally:
                paper.conn.close()
            if not ok:
                failed = "; ".join(n for n, passed, _ in checks if not passed)
                raise RuntimeError(
                    "promotion criteria NOT met -- live trading locked: " + failed)
        key = os.environ.get("HYPERLIQUID_MAINNET_KEY", "")
        if not key:
            raise RuntimeError("HYPERLIQUID_MAINNET_KEY not set. It must be a "
                               "TRADE-ONLY mainnet API wallet key (cannot "
                               "withdraw) -- never your seed phrase.")
        self.j = journal
        self.cfg = cfg
        self.emergency = emergency
        self.wallet = Account.from_key(key)
        self.address = mainnet_account_address()
        if self.address == self.wallet.address.lower():
            raise RuntimeError("Use a separate trading agent key for the funded account")
        self.info = Info(MAINNET_URL, skip_ws=True, timeout=15)
        self.exchange = Exchange(self.wallet, MAINNET_URL,
                                 account_address=self.address, timeout=15)
        meta = self.info.meta()
        self.sz_decimals = {u["name"]: u["szDecimals"] for u in meta["universe"]}
        self.slippage = cfg.get("live", {}).get("slippage", 0.03)
        self.url = MAINNET_URL

    def venue_positions(self):
        positions = {}
        for row in self._user_state()["assetPositions"]:
            position = row["position"]
            size = float(position["szi"])
            if size:
                positions[position["coin"]] = size
        return positions

    def verify_positions(self):
        venue = self.venue_positions()
        local = {position["coin"]: position["qty"] for position in self.j.all_positions()}
        if venue.keys() != local.keys() or any(
                not math.isclose(size, local[coin], rel_tol=0, abs_tol=1e-12)
                for coin, size in venue.items()):
            raise RuntimeError("Mainnet position mismatch. Reconcile before entering new trades.")

    def open_position(self, coin, price, notional, reason, analyst_note=None):
        if self.emergency:
            raise RuntimeError("The emergency broker cannot open positions")
        self.verify_positions()
        if is_halted(self.j):
            raise RuntimeError("Mainnet account is halted")
        return super().open_position(coin, price, notional, reason, analyst_note)

    def close_position(self, coin, price, kind, reason=None):
        position = self.j.get_position(coin)
        if position is None:
            return None
        size = self.venue_positions().get(coin, 0.0)
        if not math.isclose(size, position["qty"], rel_tol=0, abs_tol=1e-12):
            raise RuntimeError(f"Mainnet position mismatch for {coin}. Use venue reconciliation or panic.")
        return super().close_position(coin, price, kind, reason)

    def emergency_flatten(self):
        failures = []
        for coin, size in self.venue_positions().items():
            try:
                response = self.exchange.market_close(coin, abs(size), None, self.slippage)
                self._parse_fill(response, coin, "close", "panic-exit", "manual kill switch")
            except Exception as exc:
                failures.append(f"{coin}: {exc}")
        remaining = self.venue_positions()
        if remaining:
            raise RuntimeError(f"Mainnet positions remain: {remaining}. Close errors: {failures}")
        for order in self.info.open_orders(self.address):
            self.exchange.cancel(order["coin"], order["oid"])
        if self.info.open_orders(self.address) or self.venue_positions():
            raise RuntimeError("Mainnet positions or open orders remain")
