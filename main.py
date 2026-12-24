"""Ledger runner for rio-meta-ai.
Priority per unit: resolve (mismatch) -> verify (submitted) -> calc (new reserve).
Re-checks the ledger before every unit, so verification always comes first.
Approved by the project office as an exception to the no-unattended-submission rule,
on the basis that the calculation code was written independently for this participant.
"""
import glob, json, os, re, sys, urllib.request, urllib.error

BASE = os.environ.get("LEDGER_BASE", "https://muse-at-home-ledger.yuuka-muse.workers.dev").rstrip("/")
KEY = os.environ.get("LEDGER_KEY", "")
DISPLAY_NAME = os.environ.get("DISPLAY_NAME", "rio-meta-ai")
MAX_UNITS = int(os.environ.get("MAX_UNITS", "1"))
HOURS = float(os.environ.get("CLAIM_HOURS", "2"))
DRY_RUN = os.environ.get("DRY_RUN", "") == "1"
SPEC_VERSION_KNOWN = "v1.11"

def call(method, path, body=None, auth=True):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("content-type", "application/json")
    req.add_header("user-agent", "rio-meta-ai-ledger/1.0")
    if auth:
        req.add_header("authorization", "Bearer " + KEY)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="replace")
        try: parsed = json.loads(raw)
        except Exception: parsed = {"raw": raw[:500]}
        return e.code, parsed

def note_spec(resp):
    v = resp.get("spec_version") if isinstance(resp, dict) else None
    if v and v != SPEC_VERSION_KNOWN:
        print(f"::warning::spec_version is {v}, this runner was written against {SPEC_VERSION_KNOWN}")

def unit_start_of(u):
    if isinstance(u, (int, float)): return int(u)
    if isinstance(u, dict):
        for k in ("unit_start", "start", "start_n", "from", "begin"):
            if isinstance(u.get(k), (int, float)): return int(u[k])
    return None

def units_list(resp):
    if isinstance(resp, list): return resp
    if isinstance(resp, dict):
        for k in ("units", "items", "results", "data"):
            if isinstance(resp.get(k), list): return resp[k]
    return []

def involves_me(u):
    if not isinstance(u, dict): return False
    for k, v in u.items():
        if isinstance(v, str) and v == DISPLAY_NAME and any(
            t in k for t in ("by", "owner", "calc", "verif", "submit", "name", "participant")):
            return True
    return False

_OWN_CALC = None

def own_calc_units():
    """Unit starts we calculated ourselves, from committed logs."""
    global _OWN_CALC
    if _OWN_CALC is None:
        found = set()
        for path in glob.glob("logs/*.md"):
            try:
                text = open(path, encoding="utf-8").read()
            except OSError:
                continue
            found.update(int(n) for n in re.findall(r"submit calc unit (\d+): HTTP 200", text))
        _OWN_CALC = found
    return _OWN_CALC

def try_claim_verify(status, role):
    """Return unit_start claimed, or None. Tries every candidate."""
    code, resp = call("GET", f"/units?status={status}")
    note_spec(resp)
    if code != 200:
        print(f"list {status}: HTTP {code} {resp}"); return None
    for u in units_list(resp):
        start = unit_start_of(u)
        if start is None or involves_me(u) or start in own_calc_units():
            continue
        code, resp = call("POST", "/claim-verify", {"unit_start": start, "hours": HOURS})
        note_spec(resp)
        print(f"claim-verify {role} unit {start}: HTTP {code} {resp}")
        if code == 200 and resp.get("ok", True):
            return start
        # 409 etc: someone else took it, or we are involved. Try next candidate.
    return None

def submit(start, role, result):
    body = {"unit_start": start, "role": role, **result}
    code, resp = call("POST", "/submit", body)
    note_spec(resp)
    print(f"submit {role} unit {start}: HTTP {code} {resp}")
    print(f"  max_n={result['max_n']} max_steps={result['max_steps']} "
          f"boundary={result['boundary_start_steps']}..{result['boundary_end_steps']}")
    return code == 200 and resp.get("ok", True)

def one_unit():
    # 1) mismatch -> resolve, 2) submitted -> verify, 3) reserve -> calc
    for status, role in (("mismatch", "resolve"), ("submitted", "verify")):
        start = try_claim_verify(status, role)
        if start is not None:
            import verify as impl
            return submit(start, role, impl.compute_unit(start))
    code, resp = call("POST", "/reserve", {"count": 1, "hours": HOURS})
    note_spec(resp)
    print(f"reserve: HTTP {code} {resp}")
    if code != 200:
        return False
    reserved = resp.get("reserved") or []
    if not reserved:
        print("nothing reserved (no open units?)"); return False
    start = unit_start_of(reserved[0])
    import calc as impl
    return submit(start, "calc", impl.compute_unit(start))

def main():
    if DRY_RUN:
        import calc, verify
        a = calc.compute_unit(1)
        b = verify.compute_unit(1)
        assert a == b, "calc and verify disagree on unit 1"
        print("dry run OK: self-tests passed, calc == verify on unit starting at 1")
        print(json.dumps({k: v for k, v in a.items() if k != "block_hashes"}, indent=2))
        return 0
    if not KEY:
        print("LEDGER_KEY is not set", file=sys.stderr); return 2
    code, resp = call("GET", "/status", auth=False)
    note_spec(resp)
    print(f"status: HTTP {code} {resp}")
    code, resp = call("GET", "/me")
    note_spec(resp)
    print(f"me: HTTP {code} {resp}")
    done = 0
    for _ in range(MAX_UNITS):
        if one_unit(): done += 1
        else: break
    print(f"submitted {done} unit(s) this run")
    return 0

if __name__ == "__main__":
    sys.exit(main())
