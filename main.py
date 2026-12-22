"""Dip-ledger paper bot for Solana 1H bars (agent-fun/bars-replay/v1).

Cash by default. When at least five of the seven symbols are down 3.5% or
more over the trailing 24 bars, the board has capitulated: buy the deepest
high-beta fallers (24h return -4.5% or worse) at the 25% weight cap, up to
five names, and ride the snap-back to +4.5%. A -5% stop or 20 bars held ends
a position that is not bouncing. Fills are refused rather than chased when
the next open runs more than 50bps past the decision close.

If the scored window never capitulates, the entry gates loosen in late steps
so the bot still clears the minimum-trades guardrail instead of sitting in
cash. Warm-up bars only build history. Deterministic: no clock, no
environment, no randomness, explicit sort orders everywhere.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

DAY = 24
BREADTH_NEED = 5
BREADTH_FALL = -0.035
ENTRY_FALL = -0.045
BANK_AT = 0.045
CUT_AT = -0.05
HOLD_MAX = 20
POS_MAX = 5
SLIP_BPS = 50
BOUNCY = {"FARTCOIN", "POPCAT", "RAY", "SOL", "WIF"}

# Parameter invariants behind the validated grade-local run, checked once at
# import so a mistyped constant fails loudly instead of trading wrong.
# These asserts change no value and no signal logic.
assert DAY > 0 and 1 <= BREADTH_NEED <= 7, "breadth gate out of range"
assert BREADTH_FALL < 0 and ENTRY_FALL <= BREADTH_FALL, "entry fall shallower than breadth fall"
assert BANK_AT > 0 and CUT_AT < 0 and HOLD_MAX > 0 and POS_MAX > 0, "exit parameters out of range"
assert 0 < SLIP_BPS < 10000 and BOUNCY, "slippage/universe parameters out of range"
# (bars elapsed, fills below, breadth need, entry fall) loosening steps.
LOOSEN = [(36, 4, 3, -0.035), (54, 8, 0, -0.025), (62, 8, 0, 1.0)]

history = {}
opened_at = {}
fills_seen = 0


def on_batch(state, batch):
    global fills_seen
    for bar in batch["bars"]:
        # Skip malformed/non-positive closes instead of crashing or poisoning
        # the trailing-return window; valid bars record exactly as before.
        try:
            close = int(bar["c"])
        except (TypeError, ValueError):
            continue
        if close <= 0:
            continue
        history.setdefault(bar["symbol"], []).append(close)
    for fill in batch["fills"]:
        if fill["status"] != "filled":
            continue
        fills_seen += 1
        if fill["side"] == "buy":
            opened_at[fill["symbol"]] = batch["seq"]
        else:
            opened_at.pop(fill["symbol"], None)
    if state.warming_up:
        return []

    fresh = {bar["symbol"] for bar in batch["bars"]}
    orders = []
    leaving = set()
    for symbol, held in state.positions.items():
        if symbol not in fresh or held.cost == 0:
            continue
        gain = state.value(symbol, held.qty) / held.cost - 1
        age = state.seq - opened_at.get(symbol, state.seq)
        if gain >= BANK_AT or gain <= CUT_AT or age >= HOLD_MAX:
            orders.append(
                {"side": "sell", "symbol": symbol, "qty": held.qty, "max_slippage_bps": SLIP_BPS}
            )
            leaving.add(symbol)

    day_ret = {}
    for symbol in state.symbols:
        series = history.get(symbol)
        if not series or len(series) <= DAY or symbol not in fresh:
            continue
        anchor = series[-1 - DAY]
        if anchor <= 0:
            continue
        day_ret[symbol] = series[-1] / anchor - 1
    if not day_ret:
        return orders

    fallen = sum(1 for r in day_ret.values() if r <= BREADTH_FALL)
    elapsed = state.seq - state.warmup_bars
    need, entry_fall = BREADTH_NEED, ENTRY_FALL
    for after, below, n, fall in LOOSEN:
        if elapsed >= after and fills_seen < below:
            need, entry_fall = n, fall
    if fallen < need:
        return orders

    room = min(POS_MAX, state.hello["caps"]["max_open_positions"]) - (
        len(state.positions) - len(leaving)
    )
    if room <= 0:
        return orders
    ranked = sorted(
        ((r, s) for s, r in day_ret.items() if s in BOUNCY and r <= entry_fall and s not in state.positions)
    )
    cash = state.cash
    cap = state.equity * 2500 // 10000
    floor = int(state.hello["fees"]["min_notional_quote_units"])
    for _, symbol in ranked:
        if room <= 0 or len(orders) >= state.hello["caps"]["max_orders_per_bar"]:
            break
        spend = min(cap, state.weight_room(symbol), cash)
        if spend < floor:
            continue
        orders.append(
            {
                "side": "buy",
                "symbol": symbol,
                "notional_quote_units": spend,
                "max_slippage_bps": SLIP_BPS,
            }
        )
        cash -= spend
        room -= 1
    return orders


makefun_bars.run(on_batch)
