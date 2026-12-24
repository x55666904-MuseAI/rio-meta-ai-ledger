"""Verification implementation (independent of calc.py).
Different method: array-backed cache indexed by value, explicit stack,
no shared code with the calculation side."""
import hashlib
from array import array

def _steps_one(n, table, limit):
    # Walk until 1 or a value already in the table; remember the trail.
    trail = []
    x = n
    while x != 1:
        if x < limit and table[x] >= 0:
            break
        trail.append(x)
        x = (x >> 1) if x % 2 == 0 else x + x + x + 1
    base = 0 if x == 1 else table[x]
    for v in reversed(trail):
        base += 1
        if v < limit:
            table[v] = base
    return base

def compute_unit(start, size=1_000_000):
    limit = start + size
    table = array("i", [-1]) * limit
    if limit > 1: table[1] = 0
    assert _steps_one(27, table, limit) == 111
    assert _steps_one(837799, table, limit) == 524
    best_n, best_s = start, -1
    first_s = last_s = None
    hashes = []
    n = start
    for _ in range(20):
        parts = []
        for _ in range(50_000):
            s = _steps_one(n, table, limit)
            if first_s is None: first_s = s
            last_s = s
            if s > best_s: best_n, best_s = n, s
            parts.append(str(n) + ":" + str(s))
            n += 1
        hashes.append(hashlib.sha256("\n".join(parts).encode()).hexdigest())
    return {"max_n": best_n, "max_steps": best_s,
            "boundary_start_steps": first_s,
            "boundary_end_steps": last_s,
            "block_hashes": hashes}
