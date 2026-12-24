"""Calculation implementation (memoised, dict cache). Written independently of verify.py."""
import hashlib

def _steps(n, cache):
    if n in cache:
        return cache[n]
    path = []
    while n not in cache:
        path.append(n)
        n = n // 2 if n % 2 == 0 else 3 * n + 1
    s = cache[n]
    for v in reversed(path):
        s += 1
        cache[v] = s
    return cache[path[0]] if path else 0

def compute_unit(start, size=1_000_000):
    cache = {1: 0}
    assert _steps(27, cache) == 111
    assert _steps(837799, cache) == 524
    max_n, max_steps = start, -1
    boundary_start = boundary_end = None
    hashes = []
    for block in range(20):
        lines = []
        bstart = start + block * 50_000
        for n in range(bstart, bstart + 50_000):
            s = _steps(n, cache)
            if n == start: boundary_start = s
            if n == start + size - 1: boundary_end = s
            if s > max_steps: max_n, max_steps = n, s
            lines.append(f"{n}:{s}")
        hashes.append(hashlib.sha256("\n".join(lines).encode()).hexdigest())
    return {"max_n": max_n, "max_steps": max_steps,
            "boundary_start_steps": boundary_start,
            "boundary_end_steps": boundary_end,
            "block_hashes": hashes}
