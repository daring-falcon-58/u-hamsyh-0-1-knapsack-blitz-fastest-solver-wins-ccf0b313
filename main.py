#!/usr/bin/env python3
"""0/1 Knapsack Blitz — exact solver, file I/O (/input/<id>.in -> /output/<id>.out).

Method (per case, after dropping unusable w > W and value-0 items):
  * n == 0 -> 0; total weight <= W -> sum of values (all fit).
  * n <= 2 -> direct.
  * n <= 30 and both DP costs > 1M cells -> meet-in-the-middle with
    incremental Pareto pruning (falls back to raw doubling if a frontier
    explodes past 2048 entries, so worst case ~= plain MITM).
  * otherwise the cheaper of DP-over-capacity / DP-over-value, each with a
    weight/value-class grouping variant when grouping clearly wins
    (many items sharing one weight / one value).
DP-over-capacity uses a one-slice list comprehension (fastest measured
pure-Python form for W >= 300, explicit reverse loop below that);
DP-over-value uses the explicit reverse loop with an int INF.
Stdlib only, no network, deterministic.
"""
import os
import sys
from bisect import bisect_right

INF = 10 ** 19
_MITM_CELL_LIMIT = 1_000_000
_GROUP_MIN_N = 100
_GROUP_WIN_W = 0.7
_GROUP_WIN_V = 0.95


def _dpw_loop(items, W):
    dp = [0] * (W + 1)
    for w, v in items:
        for c in range(W, w - 1, -1):
            nv = dp[c - w] + v
            if nv > dp[c]:
                dp[c] = nv
    return dp[W]


def _dpw_lc(items, W):
    dp = [0] * (W + 1)
    for w, v in items:
        # RHS is fully built before the slice assignment, so dp on the
        # right is the pre-item table: exact 0/1 semantics.
        dp[w:] = [a if a >= b + v else b + v for a, b in zip(dp[w:], dp)]
    return dp[W]


def _dpw_grouped(classes, W):
    # classes: {weight: [values desc]}. Per class take the k best values
    # (prefix sums); the class contributes options (k*w, pref[k]).
    dp = [0] * (W + 1)
    for w, pref in classes.items():
        K = len(pref) - 1
        old = dp
        new = old[:]
        for k in range(1, K + 1):
            kw = k * w
            pv = pref[k]
            new[kw:] = [a if a >= b + pv else b + pv
                        for a, b in zip(new[kw:], old)]
        dp = new
    return dp[W]


def _dpv_loop(items, V, W):
    dp = [INF] * (V + 1)
    dp[0] = 0
    for w, v in items:
        for c in range(V, v - 1, -1):
            nw = dp[c - v] + w
            if nw < dp[c]:
                dp[c] = nw
    for c in range(V, -1, -1):
        if dp[c] <= W:
            return c
    return 0


def _dpv_grouped(classes, V, W):
    # classes: {value: [weights asc]}. Per class take the k lightest
    # weights (prefix sums); options (k*v, wsum[k]), min-weight DP.
    dp = [INF] * (V + 1)
    dp[0] = 0
    for v, wsum in classes.items():
        K = len(wsum) - 1
        old = dp
        new = old[:]
        for k in range(1, K + 1):
            kv = k * v
            ws = wsum[k]
            new[kv:] = [a if a <= b + ws else b + ws
                        for a, b in zip(new[kv:], old)]
        dp = new
    for c in range(V, -1, -1):
        if dp[c] <= W:
            return c
    return 0


def _prune_sorted(pts):
    out = []
    best = -1
    for a, b in pts:
        if b > best:
            best = b
            out.append((a, b))
    return out


def _mitm_half(half):
    pts = [(0, 0)]
    raw = False
    for w, v in half:
        pts += [(a + w, b + v) for a, b in pts]
        if raw:
            continue
        pts.sort()
        pts = _prune_sorted(pts)
        if len(pts) > 2048:
            raw = True  # frontier exploded: finish raw, prune once below
    if raw:
        pts.sort()
        pts = _prune_sorted(pts)
    return pts


def _mitm(items, W):
    n = len(items)
    h = n // 2
    A = _mitm_half(items[:h])
    B = _mitm_half(items[h:])
    if len(A) > len(B):
        A, B = B, A
    bw = [w for w, _ in B]
    bv = [v for _, v in B]
    ans = 0
    for w, v in A:
        if w > W:
            continue
        i = bisect_right(bw, W - w) - 1
        if i >= 0 and v + bv[i] > ans:
            ans = v + bv[i]
    return ans


def _frontier(items, W):
    # Last-resort exact method (Pareto frontier); also a test reference.
    pts = [(0, 0)]
    for w, v in items:
        pts += [(a + w, b + v) for a, b in pts if a + w <= W]
        pts.sort()
        pts = _prune_sorted(pts)
    return pts[-1][1] if pts else 0


def solve_case(items, W):
    n = len(items)
    if n == 0:
        return 0
    if n == 1:
        return items[0][1]
    if n == 2:
        (w1, v1), (w2, v2) = items
        if w1 + w2 <= W:
            return v1 + v2
        return v1 if v1 >= v2 else v2
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    cost_w = n * W
    cost_v = n * total_v
    if n <= 30 and cost_w > _MITM_CELL_LIMIT and cost_v > _MITM_CELL_LIMIT:
        return _mitm(items, W)
    if cost_w > 20_000_000 and cost_v > 20_000_000:
        # Out-of-spec input (no bound met): Pareto frontier instead of
        # allocating a giant DP table.
        return _frontier(items, W)
    if cost_w * 60 <= cost_v * 100:
        # DP over capacity.
        if n >= _GROUP_MIN_N and W <= 5000:
            classes = {}
            for w, v in items:
                if w in classes:
                    classes[w].append(v)
                else:
                    classes[w] = [v]
            ksum = 0
            grouped = {}
            for w, vals in classes.items():
                vals.sort(reverse=True)
                pref = [0]
                s = 0
                for v in vals:
                    s += v
                    pref.append(s)
                k = len(vals)
                if k > W // w:
                    k = W // w
                ksum += k
                grouped[w] = pref[:k + 1]
            if ksum < _GROUP_WIN_W * n:
                return _dpw_grouped(grouped, W)
        return _dpw_lc(items, W) if W >= 300 else _dpw_loop(items, W)
    # DP over value.
    if n >= _GROUP_MIN_N:
        classes = {}
        for w, v in items:
            if v in classes:
                classes[v].append(w)
            else:
                classes[v] = [w]
        gwork = 0
        grouped = {}
        for v, ws in classes.items():
            ws.sort()
            wsum = [0]
            s = 0
            for w in ws:
                s += w
                wsum.append(s)
            k = len(ws)
            if k > total_v // v:
                k = total_v // v
            gwork += k * total_v - v * k * (k + 1) // 2
            grouped[v] = wsum[:k + 1]
        if gwork < _GROUP_WIN_V * cost_v:
            return _dpv_grouped(grouped, total_v, W)
    return _dpv_loop(items, total_v, W)


def main(argv):
    if len(argv) >= 3:
        in_path, out_path = argv[1], argv[2]
    else:
        names = os.listdir('/input')
        in_path = '/input/' + names[0]
        out_name = names[0]
        if out_name.endswith('.in'):
            out_name = out_name[:-3] + '.out'
        else:
            out_name += '.out'
        out_path = '/output/' + out_name
        os.makedirs('/output', exist_ok=True)
    data = open(in_path, 'rb').read().split()
    nums = list(map(int, data))
    i = 0
    T = nums[0]
    i = 1
    out = []
    for _ in range(T):
        N = nums[i]
        W = nums[i + 1]
        i += 2
        blk = nums[i:i + 2 * N]
        i += 2 * N
        items = [(w, v) for w, v in zip(blk[0::2], blk[1::2])
                 if w <= W and v]
        out.append(str(solve_case(items, W)))
    with open(out_path, 'wb') as f:
        f.write(('\n'.join(out) + '\n').encode())


if __name__ == '__main__':
    main(sys.argv)
