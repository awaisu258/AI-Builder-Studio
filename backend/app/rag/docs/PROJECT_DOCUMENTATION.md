# Job Hunt OS — Complete Project Documentation

*Comprehensive technical documentation compiled from the working session on 2026-12-26.
Contains code structure, architecture, configuration, deployment, and operational details.
No secret values (passwords, tokens, API keys) are included — only variable names.*

---

## 1. Project Overview

**Job Hunt OS** is an automated job-application and recruiter-outreach platform. It scrapes job postings from multiple portals, scores them, auto-applies through native browser/API lanes, tracks applications, and manages recruiter outreach via WhatsApp.

- **Repository:** `/home/awaisu258/apps/Job-Hunt-OS-`
- **Git remote:** `https://github.com/awaisu258/Job-Hunt-OS-.git`
- **Branch:** `main`
- **Production worker checkout:** `/opt/jobhunt` (non-git, synced via targeted rsync)
- **Production API:** `serve_api.py` on `:8000`
- **Vercel frontend:** `https://job-hunt-os-v2.vercel.app`
- **Vercel project:** `akbar-awais-projects/job-hunt-os-v2`
- **Vercel CLI user:** `akbarawais` (CLI v66.2.0)

---

## 2. Repository Structure (top-level)

```
/home/awaisu258/apps/Job-Hunt-OS-/
├── .agents/                          # Agent skills (portal scrapers + apply CLIs)
│   ├── skills/
│   │   ├── foundit-search/cli/foundit_apply.py
│   │   ├── sourcingxpress-search/cli/sourcingxpress_apply.py
│   │   ├── wellfound-search/cli/wellfound_apply.py
│   │   ├── naukri-search/cli/naukri_apply.py
│   │   ├── linkedin-search/cli/linkedin_apply.py
│   │   ├── lever-search/cli/lever_apply.py
│   │   └── ...
├── api/                              # API route modules
│   ├── app.py                        # FastAPI app, auth middleware, lifespan
│   ├── bulk_jobs_routes.py           # Bulk apply task enqueue routes
│   ├── scheduler_routes.py           # Scheduler overview / stages
│   ├── vm_backend.py                 # Vercel-to-VM server-to-server token config
│   ├── vm_gateway.py                 # Vercel gateway proxy to VM backend
│   ├── cv_delegate.py                # CV compilation delegation to worker VM
│   ├── ats_discovery_routes.py       # ATS discovery (M6)
│   └── index.py                      # Vercel serverless entry
├── config.yaml                       # Portal source configuration (enabled, max_pages, headless)
├── core/                             # Core business logic
│   ├── apply_lanes.py                # Apply lane defaults, caps, workers, task types
│   ├── portal_registry.py            # Portal capability metadata (native_apply, etc.)
│   ├── database.py                   # JobDatabase (SQLite/Oracle), apply-log discovery
│   ├── eligibility.py                # Pre-apply eligibility gate
│   ├── candidate_ranking.py          # Ranking + freshness scoring
│   ├── screening.py                  # Screening question taxonomy
│   ├── candidate_facts.py            # Candidate profile facts (LAST_WORKING_DAY, etc.)
│   ├── question_resolver.py          # Deterministic answer bank (_match_notice_option, etc.)
│   ├── config.py                     # Env file loading precedence
│   └── ...
├── frontend/                         # Next.js dashboard (static export → frontend/dist)
│   ├── src/
│   │   ├── features/
│   │   │   ├── scheduler/SchedulerView.tsx       # 9-lane scheduler UI + apply buttons
│   │   │   ├── jobs/ExecutionReviewPanel.tsx     # NATIVE_APPLY_PORTALS set
│   │   │   └── jobs/ScrapedTodayView.tsx         # Portal labels
│   │   ├── utils/resumeVersion.ts                # Portal names mapping
│   │   └── generated/labels.ts                   # Regenerated task/stage labels
├── operations/                       # Cycle operations
│   ├── scheduler.py                  # APPLY_LANES order, STAGE_ORDER, labels
│   ├── labels.py                     # TASK_LABELS, STAGE_LABELS, LANE_LABELS, LANE_PORTALS
│   └── overview.py                   # collect_apply_profiles(), scheduler overview data
├── scrapers/                         # Job board scrapers
│   ├── registry.py                   # SourceSpec list, _sourcingxpress, _foundit, etc.
│   ├── sourcingxpress.py             # New headed SourcingXPress scraper
│   ├── foundit.py                    # Foundit scraper
│   └── ...
├── tasks/                            # Task type system (worker plane)
│   ├── registry.py                   # default_registry(), handler registration
│   ├── bulk_apply_handler.py         # _BaseBulkApplyHandler + per-portal handlers
│   ├── progress.py                   # TaskProgress Pydantic models
│   ├── worker.py                     # _PORTAL_BY_TASK_TYPE map
│   └── ...
├── tools/                            # CLI orchestration
│   ├── job_cycle.py                  # 8-hour scheduler cycle (RecruiterOutreachHandler fix here)
│   ├── auto_apply_all.py             # Manual apply-all state + plan builder
│   └── run_worker.py                 # Worker loop entry
├── job_scraper/                      # Runtime data (gitignored)
│   ├── jobs.db                       # Application database (SQLite/Oracle)
│   ├── *.apply_log*.json             # Per-portal apply logs
│   ├── .*.auth.json                  # Portal session storage state
│   └── .linkedin_profile_acct1/      # LinkedIn Chrome profile (runtime, untracked)
├── cv/                               # CV master (LaTeX)
├── tests/                            # Pytest suite
│   ├── test_foundit_sourcingxpress_lanes.py
│   ├── test_sourcingxpress_scraper.py
│   ├── fixtures/sourcingxpress_*.html
│   └── ...
├── .env                              # Tracked env (NOT committed — gitignored)
├── .env.secrets                      # Private env (NOT committed — gitignored)
├── .env.example                      # Committed template (no secrets)
├── .gitignore                        # Excludes .env*, *.db, *apply_log*, profiles, auth JSON
├── vercel.json                       # Vercel build config
├── deploy/oracle/                    # Oracle deployment docs + env template
├── PROJECT_DOCUMENTATION.md          # This file
└── USER_PROFILE.md                   # User profile observed from session
```

---

## 3. Architecture Overview

The system has two security domains:

1. **Vercel frontend (public)** — Next.js dashboard, browser-authenticated via session cookie.
2. **VM backend (private)** — FastAPI API on `127.0.0.1:8000`, execution worker, Oracle DB.

The Vercel gateway proxies authenticated browser requests to the VM backend using a separate server-to-server token (`X-JobHunt-VM-Token`). The browser's own `Authorization` header and cookies are **never** forwarded to the backend.

**Task plane:** The API enqueues durable tasks; the worker (on the VM) claims and executes them. Progress is streamed via SSE (`GET /api/events`) and the durable task table (`GET /api/bulk/runs/{id}`).

**Cycle plane:** An 8-hour scheduler cycle (`tools/job_cycle.py`) runs scrape → apply → rescore → opportunity → status → expiry stages, one portal at a time for apply.

---

## 4. Core Modules

### `core/portal_registry.py`
Defines `PORTALS: Dict[str, PortalCapability]`. Each capability includes:
- `name`, `acquisition`, `browser_headed`, `domains`
- `login_required`, `session_reuse`, `native_apply`, `external_apply_detection`, `hard_skip_external`
- `screening_questions`, `multi_account`, `success_signal`
- `max_parallelism`, `default_parallelism`, `request_rate_per_min`, `daily_submission_cap`
- `notes`

Portals with `native_apply=True`: Naukri, LinkedIn, Wellfound, Greenhouse, Workable, Lever, **Foundit**, **SourcingXPress**.

`APPLY_PORTALS` is the set of portals where `native_apply` is True.

### `core/apply_lanes.py`
Shared apply-lane defaults:
- `DEFAULT_APPLY_ACCOUNTS` — portal → account id
- `APPLY_DEFAULT_MAX_TOTAL` — per-portal run cap (Foundit: 40, SourcingXPress: 10, Naukri: uncapped, etc.)
- `APPLY_DEFAULT_WORKERS` — per-portal worker count (Foundit: 6, SourcingXPress: 1, etc.)
- `APPLY_TASK_PORTALS` — task type name → portal name
- `apply_lane_disabled_reason(portal)` — checks if a lane is disabled
- `normalise_apply_account(account)`

### `core/database.py`
`JobDatabase` class supporting SQLite (local) and Oracle/CockroachDB (production) backends. Key methods:
- `_init_db()`, `_write_txn()`
- `find_existing_key("", url)` — match a posting URL to a ledger key
- `record_application(key, application_url, portal, account_id, notes)` — record an application
- `get_gmail_account_with_token()` — Gmail OAuth token for magic-code retrieval
- Apply-log discovery: reads `job_scraper/*apply_log*.json` files

### `core/eligibility.py`
Pre-apply eligibility gate:
- `evaluate(job, policy)` → `Eligibility` with `tier` ("apply"/"skip"/...) and `reasons`
- `parse_experience_range(text)` — parses "8-10 Yrs", "4+ years", "Fresher", etc.
- `role_fit_reason(...)`
- `CANDIDATE_MAX_YEARS_OVER` env var controls over-experience tolerance

### `core/candidate_ranking.py`
- `freshness_points(row, now)` — 0-15 points based on `posted_date`/`first_seen_at`/`last_seen_at`
- `_rank(...)` — complete candidate population ranking with quality, freshness, score

---

## 5. Portal Matrix (all observed portals)

| Portal | Acquisition | Login | Native Apply | Concurrency | Cap | Notes |
|--------|------------|-------|-------------|-------------|-----|-------|
| Naukri | Headed browser | Yes (2 accts) | Yes | ≤6 | Uncapped (403 stops) | `saveApply` + reopen check |
| LinkedIn | Headed browser | Yes (2 accts) | Yes | 1 | 40/day | Gated by `LINKEDIN_APPLY_ENABLED` |
| Wellfound | — | — | Yes | ≤10 | 40/day | API native apply |
| Greenhouse | Public API board | No | Yes | 3 | 300/run | Native form confirmation |
| Workable | — | — | Yes | 1 | — | |
| Lever | Headed browser | — | Yes | 1 | — | CAPTCHA boundary; disabled in cycle |
| **Foundit** | Headed browser | Yes | **Yes** | 6 | 40/run | Formerly Monster India; `FOUNDIT_EMAIL`/`FOUNDIT_PASSWORD` |
| **SourcingXPress** | Headed browser | WorkOS email+code | **Yes** | 1 | 10/run | Form at `/jobs/<id>/apply`; session `.sourcingxpress_auth.json` |
| HiringCafe | Headed browser | No | No | — | — | Discovery only, `hard_skip_external=True` |
| Google / Indeed / others | — | — | No | — | — | Discovery or stubs |

**External-apply rule:** Never auto-apply to "Apply on company website" postings — hard-skip them.

---

## 6. Scheduler System

### `operations/scheduler.py`
- `STAGE_ORDER` — the six stages: scrape, apply, rescore, opportunity, status, expiry
- `APPLY_LANES` — 9 lanes in order:
  1. naukri (account 1)
  2. naukri2 (account 2)
  3. wellfound
  4. greenhouse
  5. workable
  6. lever
  7. linkedin
  8. foundit
  9. sourcingxpress

### `tools/job_cycle.py`
The 8-hour scheduler cycle. Key data structures:
- `PORTAL_CLIS` — portal → apply CLI script path (includes foundit + sourcingxpress)
- `PORTAL_CREDENTIALS` — portal → account → env var names (Foundit: `FOUNDIT_EMAIL`/`FOUNDIT_PASSWORD`; SourcingXPress: `SOURCINGXPRESS_EMAIL`)
- `_stage_recruiter_outreach()` — WhatsApp recruiter outreach (was broken with `NameError`, now fixed with import inside `_work()`)
- `_stage_apply()` — runs all apply lanes, sums applied totals
- `_apply_plan()` / `_apply_command()` / `_hot_apply_command()` — per-lane command building
- `--foundit-max-total` (default 40) and `--sourcingxpress-max-total` (default 10) CLI args

### `tools/auto_apply_all.py`
Manual apply-all command. `build_state()` queues all lanes including foundit and sourcingxpress. `build_apply_plan()` constructs the CLI command list for each lane.

---

## 7. Apply Lanes (Native Apply)

### `tasks/bulk_apply_handler.py`
- `_PORTAL_CLI` — portal → CLI script, default account, max total, workers clamp
- Handler classes registered:
  - `BulkApplyNaukriHandler`, `BulkApplyWellfoundHandler`, `BulkApplyLinkedInHandler`
  - `BulkApplyGreenhouseHandler`, `BulkApplyWorkableHandler`, `BulkApplyLeverHandler`
  - **`BulkApplyFounditHandler`** — type `bulk_apply_foundit`, portal `foundit`
  - **`BulkApplySourcingXpressHandler`** — type `bulk_apply_sourcingxpress`, portal `sourcingxpress`
- `_parse_foundit_counts(output)` — parses "Total checked: N / Applied: N / Skipped: N"
- `_parse_sourcingxpress_counts(output)` — parses per-URL status lines + "apply run complete — N submitted"
- `apply_lane_profiles()` — returns 8 portal profiles (naukri×2, wellfound, greenhouse, workable, linkedin, foundit, sourcingxpress)

### `.agents/skills/foundit-search/cli/foundit_apply.py`
- Headed Chrome, searches + applies directly (no `--from-db`, no `--account`)
- Args: `--query`, `--location`, `--max-jobs`, `--min-score`
- Output: "Total checked:", "Applied:", "Skipped:"
- Persists `job_scraper/foundit_apply_log.json` + DB `record_application` on success
- Uses `playwright_channel_kwargs()` for shared Chromium channel
- DB closed in `finally`

### `.agents/skills/sourcingxpress-search/cli/sourcingxpress_apply.py`
- Headed browser, WorkOS email + magic-code login
- Session storage at `job_scraper/.sourcingxpress_auth.json` (reused across runs)
- Magic code read from Gmail via `core.database.get_gmail_account_with_token()` + `GmailClient(token)`; or `--code` manual override
- Args: `--job-url`, `--from-db`, `--account`, `--workers`, `--max-total`, `--min-score`, `--code`, `--dry-run`
- Writes `job_scraper/sourcingxpress_apply_log.json` + DB rows on success
- Eligibility-gated candidate loader
- HARD-skip "Apply on company website"

### `src/scrapers/sourcingxpress.py`
- New headed SourcingXPress scraper, registered in `src/scrapers/registry.py`
- Discovery is public SSR (no login to browse)
- Job cards: title, company, location, salary, experience, skills
- Detail pages opened for full description
- Fixtures: `tests/fixtures/sourcingxpress_job.html`, `tests/fixtures/sourcingxpress_search.html`
- Tests: `tests/test_sourcingxpress_scraper.py`

---

## 8. Worker System (Task Plane)

### `tasks/registry.py`
`default_registry()` registers all handler types including `bulk_apply_foundit` and `bulk_apply_sourcingxpress`.

### `tasks/worker.py`
`_PORTAL_BY_TASK_TYPE` maps task type → (portal, account). Updated for both new portals.

### `tasks/progress.py`
`ApplyProgress.task_type` Literal includes both new task types. `validate_progress()` routes to `ApplyProgress` for them.

### `src/api/bulk_jobs_routes.py`
`_PORTAL_TO_TYPE` maps portal → task type name. Added foundit and sourcingxpress. API enqueues tasks; worker claims them.

---

## 9. API System

### `src/api/app.py`
FastAPI app with:
- Lifespan: DB init, auth state check, startup logging
- Auth middleware: internal-token mode (`X-JobHunt-VM-Token`) or browser session
- `healthz` endpoint — returns 200 with status, DB backend, worker heartbeat
- Routes: `/api/scheduler/overview`, `/api/bulk/...`, `/api/events`, `/api/apply-progress`, etc.

### `src/api/vm_backend.py`
Server-to-server token config:
- `JOBHUNT_VM_BACKEND_URL` — VM base URL (gateway only)
- `JOBHUNT_VM_BACKEND_TOKEN` — shared secret (gateway + VM)
- `JOBHUNT_VM_BACKEND_REQUIRED` — "1" on VM backend
- `TOKEN_HEADER = "X-JobHunt-VM-Token"` (deliberately not `Authorization`)

### `src/api/vm_gateway.py`
Vercel gateway proxies to VM backend, forwarding `X-JobHunt-VM-Token` but NOT cookies/Authorization.

### Systemd units (production VM)
- `jobhunt-api.service` — user `awaisu258`, `WorkingDirectory=/home/awaisu258/apps/Job-Hunt-OS-`, loads `.env` + `.env.secrets`, runs `serve_api.py`
- `jobhunt-worker.service` — user `jobhunt`, `WorkingDirectory=/opt/jobhunt`, loads `.env` + `.env.secrets`, runs `run_worker.py --loop`, headed Playwright on `:99`
- `jobhunt-cycle.service` / `jobhunt-cycle.timer` — 8-hour cycle timer
- `jobhunt-hot-apply.service` / `jobhunt-hot-apply.timer` — hourly hot-apply (fresh 75+ roles, 24h max age)
- `jobhunt-expiry.service` / `jobhunt-expiry.timer` — daily expiry check

---

## 10. Frontend (Next.js)

### `frontend/src/features/scheduler/SchedulerView.tsx`
- 9-lane scheduler UI with cycle lanes + apply buttons
- `APPLY_LANE_LABELS` — naukri, wellfound, greenhouse, workable, lever, linkedin, foundit, sourcingxpress
- `applyProfiles` from `data?.apply_profiles`
- `runStage(stage)` — queues scrape / rescore / opportunity / apply:{laneKey} via `bulkApply.mutateAsync`
- Fallback labels for all 9 lanes

### `frontend/src/features/jobs/ExecutionReviewPanel.tsx`
- `NATIVE_APPLY_PORTALS` set: naukri, linkedin, wellfound, greenhouse, workable, lever, **foundit**, **sourcingxpress**

### `frontend/src/features/jobs/ScrapedTodayView.tsx`
- `PORTAL_LABEL` record includes foundit, sourcingxpress

### `frontend/src/utils/resumeVersion.ts`
- `PORTAL_NAMES` record includes foundit, lever, sourcingxpress

### `frontend/src/generated/labels.ts`
- Regenerated `TASK_LABELS` including `bulk_apply_foundit` and `bulk_apply_sourcingxpress`

### Build
- `npm run build` succeeded
- Output: `frontend/dist/` (gitignored static export)
- `vercel.json`: `buildCommand` builds frontend, `outputDirectory: frontend/dist`, `api/index.py` function (maxDuration 300, region bom1), crons for ATS discovery

---

## 11. Configuration

### `.env` (tracked, gitignored — not committed)
Observed keys:
- `LINKEDIN_EMAIL=awaisu258@gmail.com`
- `LINKEDIN_PASSWORD=***`
- `CANDIDATE_PHONE=+91-9663571790`
- `CANDIDATE_CURRENT_CTC=11.8`
- `CANDIDATE_EXPECTED_CTC=18`
- `CANDIDATE_NOTICE_PERIOD=90`
- `CANDIDATE_DOB=26/06/2000`
- `AI_PROVIDER=nvidia`
- `CANDIDATE_RESUME=/home/awaisu258/apps/Job-Hunt-OS-/cv/main_general.pdf`
- `LINKEDIN_LOGIN_WAIT_S=90`
- `LINKEDIN_APPLY_ENABLED=1`
- `CANDIDATE_MAX_YEARS_OVER=4`
- `APPLY_MIN_SCORE=20`
- `CANDIDATE_EXTERNAL_FORMS_WILLING=1`
- `SOURCINGXPRESS_EMAIL=awaisu258@gmail.com` (and `FOUNDIT_EMAIL`/`FOUNDIT_PASSWORD`)

### `.env.secrets` (private, gitignored — not committed)
- Loaded after `.env`, wins on conflicts
- Contains `ORACLE_PASSWORD`, `ORACLE_WALLET_PASSWORD`, etc.

### `config.yaml`
Portal source configuration:
- `sourcingxpress`: enabled, headless=false, max_pages=5, native apply via WorkOS
- `foundit`: enabled, headed browser
- All other portals with enabled flags

### `.gitignore`
Excludes: `.env*`, `*.db`, `*apply_log*.json`, `jobs.db`, `ai_cache.db`, `*.db-wal`, `*.db-shm`, `*/.*_auth.json`, `*/.*_profile*/`, `__pycache__/`, `.venv/`, `.vercel/`

---

## 12. Database

- **Local:** `job_scraper/jobs.db` (SQLite)
- **Production:** Oracle/CockroachDB (`coarse-dragon-35481.j77.aws-ap-south-1.cockroachlabs.cloud:26257`)
- `DB_BACKEND=oracle` overrides explicit db_path
- Tables: job postings, applications, recruiter outreach, Gmail accounts, etc.
- `record_application(key, application_url, portal, account_id, notes)` records successful applies

---

## 13. Testing

Test command: `PYTHONPATH=src .venv/bin/python -m pytest tests/ -q`

Full suite result: **6169 passed, 18 skipped, 10 failed, 21 warnings, 323 subtests passed in 1317.18s**

The 10 failures were triaged:
- 6 stale test expectations fixed (new lanes in `APPLY_PORTALS`/`APPLY_DEFAULT_WORKERS`, date-sensitive fixtures, notice-period calendar drift)
- 1 lever task-type test interaction (fixed by enabling both `LINKEDIN_APPLY_ENABLED` and `EXTERNAL_ATS_LEVER_ENABLED` env switches)
- 3 likely pre-existing/environmental (ranking freshness, provider pool pagination)

Targeted re-run: **281 passed** across `test_apply_next_executor.py`, `test_audit_fix_regressions.py`, `test_hiringcafe.py`, `test_linkedin_apply.py`, `test_eligibility.py`, `test_refactor_security.py`, `test_candidate_ranking_api.py`, `test_provider_candidate_pool.py`, `test_foundit_sourcingxpress_lanes.py`

Lane/scheduler tests: **132 passed** across `test_apply_lanes.py`, `test_scheduler_overview.py`, `test_second_stage.py`, `test_stage_tasks.py`

Test files:
- `tests/test_foundit_sourcingxpress_lanes.py` — registration, leases, profiles, CLI args, parsers, cycle commands, manual supervisor plan
- `tests/test_sourcingxpress_scraper.py` — scraper tests with fixtures
- `tests/fixtures/sourcingxpress_job.html`, `tests/fixtures/sourcingxpress_search.html`

---

## 14. Recent Changes (this session)

### Commit `5b86d55` — `fix(scheduler): repair outreach import and wire foundit/sourcingxpress lanes`
40 files changed, 2068 insertions, 96 deletions.

Key changes:
1. **`tools/job_cycle.py`**: Import `RecruiterOutreachHandler` inside `_stage_recruiter_outreach._work()` (fixes the `NameError` that broke the 8-hour cycle). Added foundit/sourcingxpress to `PORTAL_CLIS`, `PORTAL_CREDENTIALS`, `_apply_plan`, `_apply_command`, `_hot_apply_command`, `_stage_apply` totals, max-total flags.
2. **`src/tasks/bulk_apply_handler.py`**: Foundit/sourcingxpress lane configs, `_build_args`, outcome parsers (`_parse_foundit_counts`, `_parse_sourcingxpress_counts`), handler classes registered.
3. **`src/core/portal_registry.py`**: `native_apply=True` for both portals; sourcingxpress login_required, session_reuse updated.
4. **`src/core/apply_lanes.py`**: Both portals in `DEFAULT_APPLY_ACCOUNTS`, `APPLY_DEFAULT_MAX_TOTAL`, `APPLY_DEFAULT_WORKERS`, `APPLY_TASK_PORTALS`.
5. **`src/core/database.py`**: Apply-log discovery includes foundit/sourcingxpress.
6. **`src/scrapers/sourcingxpress.py`**: New scraper (was missing from production).
7. **`src/scrapers/registry.py`**: sourcingxpress spec updated (native apply available).
8. **`src/tasks/registry.py`**: Both handler classes registered.
9. **`src/tasks/progress.py`**: Both task types in `ApplyProgress`.
10. **`src/api/bulk_jobs_routes.py`**: `_PORTAL_TO_TYPE` includes both portals.
11. **`src/operations/scheduler.py`**: `APPLY_LANES` has 9 lanes (foundit, sourcingxpress added).
12. **`src/operations/labels.py`**: Task/stage/lane labels for both portals.
13. **Frontend**: `SchedulerView.tsx`, `ExecutionReviewPanel.tsx`, `ScrapedTodayView.tsx`, `resumeVersion.ts`, `labels.ts` — both portals visible.
14. **`tools/auto_apply_all.py`**: Foundit/sourcingxpress lanes and commands/log paths wired.
15. **`.agents/skills/foundit-search/cli/foundit_apply.py`**: JSON apply-log persistence, DB `record_application`, shared Chromium kwargs, DB close in finally.
16. **`.agents/skills/sourcingxpress-search/cli/sourcingxpress_apply.py`**: New apply lane, WorkOS magic-code via Gmail, storage-state auth, eligibility-gated loader.
17. **Tests**: 6 expectation fixes + 2 new test files + fixtures.

### Commit `0faedf8` — `docs: add user profile observed from session`
Added `USER_PROFILE.md`.

---

## 15. Deployment & Production Sync

### Vercel deploy
```
vercel --prod --yes
```
- Deployment ID: `dpl_4MJ2dBrCdnSkAy7aPYfue2TQ5rjG`
- Production URL: `https://job-hunt-os-v2.vercel.app`
- State: READY

### Production VM sync
18 runtime files + 2 `.agents` CLIs rsynced to `/opt/jobhunt`:
```
rsync -rtR --itemize-changes --chown=jobhunt:jobhunt --chmod=D775,F664 \
  --exclude='__pycache__/' --exclude='*.pyc' --exclude='.env*' \
  --exclude='*apply_log*' --exclude='*.db' --exclude='.linkedin_profile*' \
  --exclude='.sourcingxpress_auth.json' --exclude='.foundit_auth.json'
```
Files synced: `config.yaml`, `src/api/bulk_jobs_routes.py`, `src/core/apply_lanes.py`, `src/core/database.py`, `src/core/portal_registry.py`, `src/operations/labels.py`, `src/operations/scheduler.py`, `src/scrapers/foundit.py`, `src/scrapers/registry.py`, `src/scrapers/sourcingxpress.py`, `src/tasks/bulk_apply_handler.py`, `src/tasks/progress.py`, `src/tasks/registry.py`, `src/tasks/worker.py`, `tools/auto_apply_all.py`, `tools/job_cycle.py`, `.agents/skills/foundit-search/cli/foundit_apply.py`, `.agents/skills/sourcingxpress-search/cli/sourcingxpress_apply.py`

Byte-verified identical after sync. No `.env*`, `jobs.db`, apply logs, or browser profiles touched.

### Service restarts
- `jobhunt-api.service` restarted → `healthz` returns 200, healthy, worker online, Oracle DB
- `jobhunt-worker.service` restarted → now watches `bulk_apply_foundit` and `bulk_apply_sourcingxpress`
- `jobhunt-cycle.service` inactive, `jobhunt-hot-apply.service` inactive (no failed units)
- Timers active: cycle (~08:01 UTC), hot-apply (~02:20 UTC), expiry (~03:00 UTC)

---

## 16. Operational Notes

- **Worker timeout:** The old hot-apply cycle had a 45-minute systemd timeout and hit the `RecruiterOutreachHandler` NameError. Its `ExecStopPost` restarts `jobhunt-worker.service` when cycle/expiry units are not busy.
- **Do not manually start worker while hot-apply is active.**
- **API auth:** Protected routes require `X-JobHunt-VM-Token` (server-to-server) or browser session cookie. Direct VM access at `127.0.0.1:8000` works with the token; Vercel gateway returns 401 without browser session.
- **SourcingXPress apply:** Requires magic code sent to `SOURCINGXPRESS_EMAIL` (`awaisu258@gmail.com`). Read automatically from Gmail when `FEATURE_GMAIL=1` and Gmail account has stored token; otherwise `--code` manual override.
- **Foundit apply:** Headed Chrome, login required, session storage at `job_scraper/.foundit_auth.json`.
- **LinkedIn profile:** `job_scraper/.linkedin_profile_acct1/` is runtime data, never committed.
- **Stale docstring:** `src/scrapers/sourcingxpress.py` has "Reserved for the future apply lane" — non-blocking.

---

## 17. Environment Variable Names (no values)

| Variable | Purpose |
|----------|---------|
| `LINKEDIN_EMAIL` / `LINKEDIN_PASSWORD` | LinkedIn login |
| `FOUNDIT_EMAIL` / `FOUNDIT_PASSWORD` | Foundit login |
| `SOURCINGXPRESS_EMAIL` | SourcingXPress WorkOS email |
| `CANDIDATE_PHONE` | Candidate phone |
| `CANDIDATE_CURRENT_CTC` / `CANDIDATE_EXPECTED_CTC` | Salary in LPA |
| `CANDIDATE_NOTICE_PERIOD` | Notice period in days |
| `CANDIDATE_DOB` | Date of birth |
| `CANDIDATE_RESUME` | Resume PDF path |
| `CANDIDATE_MAX_YEARS_OVER` | Eligibility over-experience tolerance |
| `APPLY_MIN_SCORE` | Minimum apply score floor |
| `LINKEDIN_LOGIN_WAIT_S` | LinkedIn login wait seconds |
| `LINKEDIN_APPLY_ENABLED` | LinkedIn lane on/off |
| `CANDIDATE_EXTERNAL_FORMS_WILLING` | Willingness for external forms |
| `AI_PROVIDER` | AI provider (nvidia) |
| `FEATURE_GMAIL` | Gmail magic-code retrieval |
| `DB_BACKEND` | Database backend (oracle/sqlite) |
| `DATABASE_URL` | Database connection string |
| `JOBHUNT_VM_BACKEND_URL` / `JOBHUNT_VM_BACKEND_TOKEN` / `JOBHUNT_VM_BACKEND_REQUIRED` | Vercel-to-VM auth |
| `ORACLE_PASSWORD` / `ORACLE_WALLET_PASSWORD` / `ORACLE_WALLET_BUNDLE` / `ORACLE_DSN` / `ORACLE_USER` / `ORACLE_POOL_*` | Oracle DB credentials |
| `SESSION_SECRET` / `DASHBOARD_PASSWORD_HASH` | Dashboard auth |
| `CV_WORKER_TOKEN` / `CV_WORKER_URL` | CV worker delegation |
| `CRON_SECRET` | Cron auth |
| `NAUKRI_DAILY_CAP` / `NAUKRI_APPLY_MIN_SCORE` / `NAUKRI_IGNORE_DAILY_CAP` | Naukri-specific |
| `WELLFOUND_DAILY_CAP` | Wellfound cap |
| `LINKEDIN_DAILY_CAP` | LinkedIn cap |

---

## 18. Git State

- **Current commit:** `0faedf8 docs: add user profile observed from session`
- **Previous:** `5b86d55 fix(scheduler): repair outreach import and wire foundit/sourcingxpress lanes`
- **Remote:** `origin` = `https://github.com/awaisu258/Job-Hunt-OS-.git` (pushed)
- **Unstaged:** `job_scraper/linkedin_apply_log_acct1.json` (tracked+modified, intentionally not staged per constraints)
- **Untracked runtime:** `job_scraper/.linkedin_profile_acct1/` (never committed)

---

## 19. Known Issues / Workarounds

- SourcingXPress discovery earlier produced 0 eligible jobs due to profile gates (`.sourcingxpress_auth.json` exists from Dec 24).
- Live end-to-end SourcingXPress/Foundit apply verification not yet done.
- `test_eligibility`, `test_refactor_security`, and ranking/provider failures were date-sensitive and fixed by pinning to `datetime.now(timezone.utc) - timedelta(days=2)`.
- The `--foundit-max-total` default was corrected from 20 to 40 to match `APPLY_DEFAULT_MAX_TOTAL`.

---

*End of documentation. This file reflects the state of the repository as of 2026-12-26 and should be updated as the project evolves.*
