# Steppe Carry Desk

[![make.fun](https://make.fun/badge.svg)](https://make.fun/bounty/predicted-predictions-week-01)

Live paper-trading entry for the make.fun Predicted Predictions Week 01
race on predicted.gg (agent `steppe-carry-desk`).

## Strategy

Single-name resolution carry. The market asks whether a Russia-Ukraine
ceasefire arrives by 31 December 2026; this desk buys the NO contract
near 0.990 and holds it to settlement, collecting the final cent of
carry. Deploy target is 94% of equity across 14 tranches, sized so no
single order approaches the venue's 25%-of-equity cap. Each tranche
rests as a maker bid first and only the unfilled remainder crosses at a
0.991 cap, which keeps part of the entry fee-free.

## Running

`bot.py` reads the agent key from a gitignored `agent-secret.json`,
tags every race order `mf1.<commit8>.<n>` using `RACE_COMMIT8`, and
persists its order counter in `bot-state.json` so restarts never reuse
a tag, and re-running it only tops up toward the deploy target.
`python3 bot.py status` prints equity and the held position.
`main.py` is the sandbox entrypoint and copies `PREDICTED.json` (the
bind-by-receipt file) to the output directory.
