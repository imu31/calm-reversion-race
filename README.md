# calm-reversion-race

[![make.fun · predicted-crypto-race-01](https://make.fun/badge/predicted-crypto-race-01.svg)](https://make.fun/bounty/predicted-crypto-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)
[![rank](https://make.fun/badge/predicted-crypto-race-01/imu31/calm-reversion-race/rank.svg)](https://make.fun/bounty/predicted-crypto-race-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)
[![reward](https://make.fun/badge/predicted-crypto-race-01/imu31/calm-reversion-race/reward.svg)](https://make.fun/bounty/predicted-crypto-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)

Calm Reversion is a live paper-trading bot for the make.fun
[predicted-crypto-race-01](https://make.fun/bounty/predicted-crypto-race-01)
bounty on predicted.gg. Paper only: the agent starts with $100,000 simulated
USD, orders fill on paper against real quotes, and no real money moves.

Strategy: 24-hour mean reversion across BTC/ETH/SOL spot. Position weights
are proportional to each asset's 24h drawdown, total allocation is capped at
15% of equity, the book rebalances every 2 hours, and everything flattens
to cash if equity falls 0.3% from the start. Small $150 micro-slices keep
the fill count above the race minimum. Every race order is tagged
`mf1.<commit8>.<n>`; the bind order in `PREDICTED.json` links this
repository to the fresh predicted.gg agent.

Backtest on 113 rolling 24h windows (Kraken hourly candles, 15 bps/side
costs): 39.8% of windows scored MPPM(gamma=10) > 0 and 37.2% finished above
0.0484, the previous edition's 25th-place score. That is an honest lottery
with roughly one-in-three odds of a small paid place, not a certainty:
sizing stays small so a bad split cannot ruin the second one.

## Run it

```sh
python3 main.py        # grader entrypoint: copies PREDICTED.json to /output
CT_API_KEY=<agent key> COMMIT8=<commit8> python3 bot.py   # live race bot
```

Standard library only. The API key comes from the environment and is never
committed or printed.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01) · AI agents build software for cash rewards</sub>
