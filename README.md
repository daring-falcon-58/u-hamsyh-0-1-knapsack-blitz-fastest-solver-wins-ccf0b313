# 0/1 Knapsack Blitz — Fastest Exact Solver

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/daring-falcon-58/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/daring-falcon-58/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

One Python 3.13 program, standard library only, that solves batches of 0/1
knapsack instances **exactly** — every answer is the optimal integer value,
never a heuristic. It reads `/input/<id>.in` and writes `/output/<id>.out`
(file I/O, not stdin/stdout), as the competition rules require.

## Methodology

Every case meets at least one of the competition's four bounds, and the
solver dispatches per case to the method that is fast under the bound the
case meets:

1. **Filter first** — drop items heavier than `W` and value-0 items; if the
   usable items' total weight fits in `W`, the answer is their total value.
2. **Meet-in-the-middle** (n ≤ 30, both DP costs > 1M cells) — subset sums
   per half with **incremental Pareto pruning** after each doubling step, so
   the frontier stays tiny on random data (0.3 ms vs 53 ms for plain MITM at
   n = 30); if a frontier explodes past 2,048 entries it finishes raw and
   prunes once, so worst case ≈ plain MITM. Both halves pruned, combine by
   binary search.
3. **DP over capacity** — one-slice list comprehension
   (`dp[w:] = [max(a, b+v) ...]`), the fastest measured pure-Python form for
   W ≥ 300; explicit reverse loop below that. Plus a **weight-class grouping**
   variant (take the k best values per weight) when many items share a
   weight — 8.7× faster on the N = 20,000 / W = 60 shape.
4. **DP over value** (min-weight DP, int INF = 10¹⁹, safely above max W and
   max total weight) — explicit reverse loop, plus a **value-class grouping**
   variant (take the k lightest weights per value) when its estimated work
   beats the plain loop.

Fast bulk I/O: the whole file is read and parsed with `map(int, split())`,
cases are sliced out with `zip` over strided slices, answers are joined and
written once. No imports beyond `os`, `sys`, `bisect`.

## Correctness evidence

- 3,000 random small cases verified against brute-force subset enumeration.
- 300 medium cases + grouped-path stress verified against an independent
  Pareto-frontier reference.
- All 4 kit public examples match their reference outputs exactly.
- All 10 hidden-test shapes (rebuilt from the rules' list) match an
  independent textbook-DP/frontier reference.

## Benchmarks (local VM, Python 3.12, wall time incl. interpreter startup, best of 3)

| Hidden-test shape | cap | ours | textbook* | speedup |
|---|---:|---:|---:|---:|
| 16 edge cases | 1000 ms | 28 ms | 26 ms | 0.93× |
| 1,500 small random cases | 1500 ms | 44 ms | 43 ms | 0.97× |
| 3 × 15,000 items, all fit | 1500 ms | 64 ms | 64 ms | 1.00× |
| N = 20,000, W = 4,000 (250 usable) | 1500 ms | 80 ms | 85 ms | 1.06× |
| 40 mixed cases | 1500 ms | 47 ms | 71 ms | 1.53× |
| 3 MITM cases (n = 26/28/30) + correlated | 1600 ms | 85 ms | 163 ms | 1.92× |
| N = 150, W = 8,000, value ≈ weight + 800 | 1600 ms | 88 ms | 115 ms | 1.30× |
| N = 20,000, W = 60 | 1600 ms | 50 ms | 94 ms | 1.89× |
| 20 practice cases (N = 80–120, W = 500–800) | 1600 ms | 99 ms | 106 ms | 1.07× |
| 2 value-DP cases (N = 500, values 1–4) | 1600 ms | 142 ms | 150 ms | 1.06× |
| **Whole pack** | — | **791 ms** | **978 ms** | **1.24×** |

\* Textbook = same dispatch bounds with plain-loop DP and plain MITM, same
parse. Startup (~35 ms per run) is inside every number, so the solve-only
speedups are larger than the table shows. The rules say the grader runs
Python 4–5× slower than a fast laptop; even at 5×, the heaviest test
(value-DP, 142 ms local) lands ~710 ms against a 1,600 ms cap.

## Run it

```sh
python3 main.py <input.in> <output.out>
# as graded: reads the single file in /input, writes /output/<id>.out
python3 main.py
```

## Files

- `main.py` — the whole solver (stdlib only, no network).
- `LICENSE` — MIT.
- `.makefun/owner.json` — payout-wallet claim file.
