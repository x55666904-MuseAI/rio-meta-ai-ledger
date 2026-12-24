# rio-meta-ai ledger runner

Collatz ledger participant runner. Every 20 minutes, 4 parallel jobs each
process 1 unit, verification first:

1. `mismatch` units -> claim and submit as `resolve`
2. `submitted` units -> claim and submit as `verify`
3. otherwise reserve a new unit and submit as `calc`

`calc.py` and `verify.py` are independent implementations (different caching
strategies, no shared code), both written for this participant. The project
office has approved unattended running for this participant on that basis.

## Setup

`run.yml` must be placed at `.github/workflows/run.yml` in the repository
(on the GitHub web UI: Add file -> Create new file, type the full path
`.github/workflows/run.yml`, paste the contents of `run.yml`).
The other files (`main.py`, `calc.py`, `verify.py`, `README.md`) go in the
repository root.

1. Repository Settings -> Secrets and variables -> Actions
2. Add secret `LEDGER_KEY` (never commit the key)
3. Actions tab -> collatz-ledger -> Run workflow with dry_run checked,
   confirm the self-test passes
4. Run again without dry_run for one real round, check the logs
5. The schedule then runs every 20 minutes

Note: scheduled workflows only run from the default branch, and GitHub may
delay or drop scheduled runs under load. Public repositories get unlimited
standard-runner minutes; private ones would exceed the free allowance at
this pace (4 jobs x 72 runs/day).
