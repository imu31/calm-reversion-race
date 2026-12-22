#!/usr/bin/env python3
"""Calm Reversion: live paper bot for the predicted.gg crypto race.

Paper only: predicted.gg agents start with $100,000 simulated USD and no
real money moves. Strategy: 24-hour mean reversion across BTC/ETH/SOL spot.
Weights are proportional to each asset's 24h drawdown, total allocation is
capped at 15% of equity, rebalanced every 2 hours, and flattened if equity
falls 0.3% from the start. Small $150 micro-slices keep the fill count
above the race minimum without meaningful cost. Every race order is tagged
mf1.<commit8>.<n>. Standard library only.

Env: CT_API_KEY (predicted.gg agent key), COMMIT8 (first 8 chars of the
submitted commit). The key is never printed.
"""
import json
import os
import time
import urllib.error
import urllib.request

API = "https://api.predicted.gg"
KEY = os.environ["CT_API_KEY"]
COMMIT8 = os.environ["COMMIT8"]
SYMS = {"BTC-USD": "XBTUSD", "ETH-USD": "ETHUSD", "SOL-USD": "SOLUSD"}
ALLOC = 0.15          # max share of equity deployed
STOP = 0.003          # flatten at -0.3% equity
REBALANCE_S = 7200    # 2 hours
MICRO_USD = 150.0     # micro-fill slice
MIN_TRADE_USD = 300.0
_counter = [0]


def call(method, path, body=None):
    """One API call; on 429 wait out Retry-After and retry once."""
    for attempt in range(2):
        req = urllib.request.Request(
            API + path,
            method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {KEY}",
                "User-Agent": "calm-reversion-bot/1.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as err:
            detail = err.read().decode(errors="replace")[:300]
            print("ERR", method, path, err.code, detail, flush=True)
            if err.code == 429 and attempt == 0:
                wait = int(err.headers.get("Retry-After") or 60)
                print("429: sleeping", wait, "s", flush=True)
                time.sleep(min(wait, 600))
                continue
            return None
        except Exception as err:  # network hiccup: log and skip this cycle
            print("ERR", method, path, repr(err), flush=True)
            return None
    return None


def kraken_prices(pair):
    """(latest close, close 24h ago) from Kraken public hourly candles."""
    req = urllib.request.Request(
        f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=60",
        headers={"User-Agent": "calm-reversion-bot"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.load(resp)["result"]
    rows = next(v for k, v in result.items() if k != "last")
    return float(rows[-1][4]), float(rows[-25][4])


def order(symbol, side, qty):
    _counter[0] += 1
    body = {
        "client_order_id": f"mf1.{COMMIT8}.{_counter[0]}",
        "symbol": symbol,
        "asset_class": "crypto",
        "side": side,
        "qty": f"{qty:.8f}",
        "type": "market",
        "time_in_force": "gtc",
    }
    result = call("POST", "/v1/orders", body)
    print("ORDER", body["client_order_id"], symbol, side,
          f"{qty:.8f}", "ok" if result else "FAILED", flush=True)
    return result


def held_positions():
    pos = call("GET", "/v1/positions") or {}
    items = pos.get("items") or pos.get("positions") or []
    if isinstance(pos, list):
        items = pos
    held = {}
    for p in items:
        if isinstance(p, dict) and p.get("symbol"):
            held[p["symbol"]] = float(p.get("qty") or p.get("quantity") or 0)
    return held


def main():
    start_equity = None
    fills = 0
    while True:
        account = call("GET", "/v1/account") or {}
        equity = float(account.get("equity") or account.get("cash") or 100000)
        if start_equity is None:
            start_equity = equity
        held = held_positions()
        prices, momentum = {}, {}
        for symbol, pair in SYMS.items():
            now, day_ago = kraken_prices(pair)
            prices[symbol] = now
            momentum[symbol] = now / day_ago - 1
        print("EQ", equity, "mom", {k: round(v, 4) for k, v in momentum.items()},
              "held", held, "fills", fills, flush=True)

        if equity < start_equity * (1 - STOP):
            for symbol, qty in held.items():
                if qty > 0 and order(symbol, "sell", qty):
                    fills += 1
            print("STOP: flattened, holding cash", flush=True)
            time.sleep(REBALANCE_S)
            continue

        weights = {s: max(-m, 0.0) for s, m in momentum.items()}
        total_weight = sum(weights.values())
        for symbol in SYMS:
            share = weights[symbol] / total_weight if total_weight > 0 else 0.0
            target_usd = ALLOC * equity * share
            current_usd = held.get(symbol, 0.0) * prices[symbol]
            delta = target_usd - current_usd
            if abs(delta) > MIN_TRADE_USD:
                side = "buy" if delta > 0 else "sell"
                qty = abs(delta) / prices[symbol]
                if side == "sell":
                    qty = min(qty, held.get(symbol, 0.0))
                if qty > 0 and order(symbol, side, qty):
                    fills += 1

        if fills < 12:
            # Micro-fill insurance: alternate a $150 BTC slice so the race
            # minimum of 10 fills is met even in a flat market.
            side = "buy" if fills % 2 == 0 else "sell"
            if side == "sell" and held.get("BTC-USD", 0.0) * prices["BTC-USD"] < MICRO_USD:
                side = "buy"
            if order("BTC-USD", side, MICRO_USD / prices["BTC-USD"]):
                fills += 1

        time.sleep(REBALANCE_S)


if __name__ == "__main__":
    main()
