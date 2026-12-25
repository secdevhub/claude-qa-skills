#!/usr/bin/env python3
"""Statistics helpers for a retention report build script (pure Python, no scipy): rank correlation, permutation tests, date-stratified
permutation test, retention-curve interpolation in absolute seconds, and a 95% interval for stayed %.
Curve points are (elapsedVideoTimeRatio 0.01..1.00, audienceWatchRatio, relativeRetentionPerformance); t seconds = ratio * duration."""
import math, random, statistics as st, collections


def rank(x):
    s = sorted(range(len(x)), key=lambda i: x[i])
    r = [0.0] * len(x)
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and x[s[j + 1]] == x[s[i]]:
            j += 1
        for k in range(i, j + 1):
            r[s[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spear(x, y):
    a, b = rank(x), rank(y)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    c = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    den = (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** .5
    return c / den if den else float("nan")


def perm(a, b, n=5000):
    """two-sided permutation p for the difference of medians (seed 1)"""
    rng = random.Random(1)
    obs = abs(st.median(a) - st.median(b))
    al, c = list(a) + list(b), 0
    for _ in range(n):
        rng.shuffle(al)
        c += abs(st.median(al[:len(a)]) - st.median(al[len(a):])) >= obs
    return (c + 1) / (n + 1)


def strat_perm(A, B, val, stratum, n=5000):
    """A, B: lists of rows. Statistic = mean(A)-mean(B) averaged over strata that contain both groups (weight = smaller group).
    Labels are shuffled only inside a stratum, so a gap that is only 'A is older than B' cannot produce a small p. Returns (diff, p)."""
    def stat(lab, rows):
        d = []
        for k in {stratum(r) for r in rows}:
            x = [val(r) for r, l in zip(rows, lab) if l and stratum(r) == k]
            y = [val(r) for r, l in zip(rows, lab) if not l and stratum(r) == k]
            if x and y:
                d.append((st.mean(x) - st.mean(y), min(len(x), len(y))))
        return sum(p * q for p, q in d) / sum(q for _, q in d) if d else 0.0
    rows = list(A) + list(B)
    lab = [1] * len(A) + [0] * len(B)
    obs = stat(lab, rows)
    rng = random.Random(1)
    groups = collections.defaultdict(list)
    for i, r in enumerate(rows):
        groups[stratum(r)].append(i)
    c = 0
    for _ in range(n):
        l = lab[:]
        for idx in groups.values():
            v = [lab[i] for i in idx]
            rng.shuffle(v)
            for i, x in zip(idx, v):
                l[i] = x
        c += abs(stat(l, rows)) >= abs(obs)
    return obs, (c + 1) / (n + 1)


def pm(stayed, views):
    """approximate 95% half-width in points of a stayed %, normal approximation (understates when stayed is near 0 or 100)"""
    p = float(stayed) / 100
    return 196 * math.sqrt(max(p * (1 - p), 1e-4) / int(views)) if int(views) else float("nan")


def interp(curve, dur, t):
    pts = [(x * dur, y) for x, y, *_ in curve]
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, y0), (t1, y1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            return y0 + (y1 - y0) * (t - t0) / (t1 - t0)
    return pts[-1][1]


def lost_between(curve, dur, a, b):
    """points of the curve's first value lost between second a and second b. Times before the first curve point (1% of runtime)
    read as the first point's value, so a window starting at second 0 is measured from that first point."""
    return 100 * (interp(curve, dur, a) - interp(curve, dur, b)) / curve[0][1]


def steepest(curve, dur, span=2.0, start_min=3.0, step=.5):
    """largest loss over any `span`-second window starting at >= start_min s: (start second, points of first value)"""
    best, t = None, start_min
    while t + span <= dur - 0.01:
        v = lost_between(curve, dur, t, t + span)
        if best is None or v > best[1]:
            best = (round(t, 1), round(v, 1))
        t += step
    return best


def second_matrix(rows, curves, secs=13):
    """rows: csv rows; curves: id -> raw curve. Median points lost in second k..k+1 (k = 0..secs-1), only videos long enough."""
    L = []
    for r in rows:
        c, d = curves.get(r["id"]), int(float(r["dur_s"]))
        if c and d >= secs:
            L.append([lost_between(c, d, k, k + 1) for k in range(secs)])
    if not L:
        return 0, [], collections.Counter()
    med = [st.median(l[k] for l in L) for k in range(secs)]
    mode = collections.Counter(max(range(secs), key=lambda k: l[k]) for l in L)
    return len(L), med, mode


if __name__ == "__main__":
    x = [3, 1, 4, 1, 5, 9, 2, 6]
    assert abs(spear(x, x) - 1.0) < 1e-9
    assert abs(spear(list(range(8)), list(range(8))[::-1]) + 1.0) < 1e-9
    assert math.isnan(spear(x, [1] * 8))
    assert abs(pm(50, 100) - 9.8) < 0.05
    assert strat_perm([{"v": 1, "s": 1}], [{"v": 2, "s": 2}], lambda r: r["v"], lambda r: r["s"]) == (0.0, 1.0)
    print("ok")
