# u-bryanphan-solana-1h-bar-paper-8d67937f — Dip Ledger

[![make.fun · u-bryanphan-solana-1h-bar-paper-8d67937f](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-8d67937f.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-8d67937f)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-8d67937f/vickyair1/u-bryanphan-solana-1h-bar-paper-8d67937f/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-8d67937f)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-8d67937f/vickyair1/u-bryanphan-solana-1h-bar-paper-8d67937f/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-8d67937f)

Bounty: https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f

A deterministic hourly paper-trading bot for the `agent-fun/bars-replay/v1`
protocol on the `solana-bars-1h` template. It holds cash until five of seven symbols fall 3.5%+ over 24h, then buys the deepest high-beta fallers (-4.5% or worse, up to five at the 25% cap) and banks +4.5%; -5% stop, 20-bar time exit, 50bps fill discipline, late gate-loosening so a calm window still trades.

Layout: `main.py` is the entrypoint; `vendor/` holds the protocol shim from
the competition kit. No network, no secrets, no randomness, no clock reads.
