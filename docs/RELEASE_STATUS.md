# BrightLoop current release status

This document supersedes present-tense completion statements in older phase reports. The application provides 32 feature page templates for ADMIN, STAFF and CUSTOMER, plus a role redirect at `/`.

## Delivered features

- Customer registration/linking, emailed reset, expiring/revocable sessions, profile management and admin-only staff provisioning.
- Products/variants, plan entitlements and lifecycle policies, taxes, revisioned discounts and quotation templates.
- Quotation issue/revision/confirmation/activation with immutable commercial snapshots; customer change requests and operational review.
- Dated pause/resume, add-on changes, renewal and early closure with backend policy validation.
- Bounded automatic/manual billing, historical recovery and retry, invoice confirmation/cancellation, PDF/print and email attachment delivery.
- Partial/final payments with idempotent request keys and immutable PostgreSQL ledger, owned receipts and customer history.
- Role dashboards, filtered financial reporting and a separately operated scheduler.

## Independent audit corrections

- Real stable paginated discount-redemption history with invoice links; admin rule name/cap editing, version-conflict rejection and row-locked validation against committed usage.
- Discount eligibility badges respect validity, usage exhaustion and scheduled deactivation; failure feedback is inline. Configuration revisions remain separate from global rule edits.
- Customer names and links are escaped in account emails; outbound links use one validated primary allowed origin, with URL-encoded tokens.
- Ending-subscription cards exclude expired historical terms after renewal.
- Existing-term add-on changes are independent of the new-sales availability window. New sales/renewals retain availability checks; previews, requests and accepted versions share the rule.
- Report selectors restore the actual selected customer/plan label outside current search results.
- Next.js updated to 15.5.29 and affected npm transitives patched. Pypdf 7.2.0 is a test dependency. Combined Python auditing explicitly includes both runtime and browser manifests.
- A guarded disposable browser verification runner and portable operational lifecycle fixture replace the prior isolated-audit blocker.

## Verified local delivery

- Final full PostgreSQL suite: **199 passed**, one external Starlette/httpx test-client warning, 57.81 seconds. Five permanent corrective regressions supplement the original 194 tests.
- Production build `7rVirJz5_sIZ_K20VhRNP` and benchmark build `3LcyfCeFzOb23MYEAMSto` passed on Next.js 15.5.29. Frontend lint checks 70 files without findings; four native exact-decimal tests pass. Standard and benchmark builds preserve the normal tracked declaration reference.
- The complete 16-runner regression passed in a disposable schema. Subsequent final-source checks passed registration/reset, payment/receipt, large selectors, new discount administration, reporting and accessibility. The final-source lifecycle and linked evaluator rehearsal also passed before the final history-error-state refinement. The latter UI refinement has its own live failure/retry regression.
- Discount browser verification creates 12 genuine historical redemptions through scoped billing, verifies invoice links and paging, injects one failed history request, checks stale rows disappear and retry works, saves a cap and verifies the future cutoff badge. The open dialog passes a WCAG A/AA scan.
- Final all-page accessibility: 84 desktop/mobile observations, zero detected violations and zero overflows. Eight incomplete cases are explicitly reviewed; no axe rules are disabled. Completion navigation passes three journeys on the final benchmark build.
- Fresh empty-schema setup passed: 38 application tables, current migration head `e90c51fa2b73`, no model drift, initial authenticated API use and own-schema cleanup. No schema migration was needed for these code/configuration fixes.
- Route declaration audit: 69 protected routes, 38 mutations, no missing identity/CSRF/Origin declarations. Ownership/role behavior is separately covered by integration/browser tests.
- Npm audit reports zero vulnerabilities; Bandit reports zero findings. Corrected combined Python coverage includes 47 packages and reports one known Pillow advisory. Pip check reports no broken requirements. This is not a clean Python vulnerability scan.
- Cold/warm-client performance: all 840 observations / 168 page-concurrency gates pass. Cold maximum 753.59 ms; warm maximum 665.62 ms. All sampled designated page loads are below two seconds on the recorded local environment.
- Final browser source fingerprint is `bbd2c8dc9027a2e6647f3d9d625a3ac5882ec3cce693f16a13cba827b10070be`; its report confirms no source drift during the run. Temporary services and own audit schemas were removed. Development subscription count 74 predates this verification (all creation dates are in November); benchmark seeding verifies it is unchanged.

## Reproduce and retained failures

Run from the repository root, with the production frontend built and Mailpit available:

```powershell
$env:PYTHONPATH='.;backend'
backend/.venv/Scripts/python.exe -m pytest backend/tests -q --tb=short
backend/.venv/Scripts/python.exe scripts/verify_fresh_setup.py
backend/.venv/Scripts/python.exe scripts/audit_route_security.py
backend/.venv/Scripts/python.exe scripts/audit_backend_dependencies.py --include-test
backend/.venv/Scripts/python.exe -u scripts/verify_browser_release.py
```

From frontend, `npm run lint`, `npm run test:decimal`, `npm run build`, and `npm audit` verify local tooling. For performance, first build with `BRIGHTLOOP_BUILD_DIR=.next-benchmark` and `NEXT_PUBLIC_API_BASE_URL=http://localhost:8001/api/v1`, then run `backend/.venv/Scripts/python.exe -u scripts/verify_performance_release.py` from the root. This reuses the guarded synthetic benchmark schema, checks navigation and measures both cache modes; it stops only its own servers.

Ignored artifacts include `test-results/release-verification/` (full regression), `final-verification/` (final lifecycle/rehearsal plus fixture-precondition failure), `release-final/` (final UI/identity/reporting/accessibility), `release-cold.json`, `release-warm.json`, `release-bandit.json`, `release-npm-audit.json`, `pip-audit-test.json` and `release-file-audit.json`.

The initial add-on regression exposed a second validation path in request pricing; both paths were corrected. During verification, a targeted-run argument was accidentally shadowed by a process argument list; the harness was fixed. A new browser fixture initially omitted required billing as_of_date; the fixture was corrected. A selected accessibility subset lacked its required payment/catalog data; the runner now ensures those prerequisites. None of these failures was counted as a pass or hidden by disabling checks. Authentication Retry-After waits are honored, not bypassed.

## Residual security and operational scope

Pillow 13.0.0 is transitively required by ReportLab and has advisory GHSA-rr9w-vmjp-9cg9, with no patched version listed at this checkpoint. Application PDFs render text/tables; the application does not accept uploaded images or call ImageMath. This limits the exercised exposure but is not a universal non-exploitability guarantee. Retain the advisory as a documented residual risk and repeat the audit when a patch becomes available. Do not suppress it or describe all dependencies as vulnerability-free.

Normal local operation needs PostgreSQL, API/frontend, Mailpit for email and the separately started scheduler for automatic billing. Browser verification uses temporary services/schema; no reboot-persistent worker is installed. Public deployment, HTTPS/proxy/SMTP configuration, backup/restore and monitoring require an explicit deployment environment and are not certified by local tests. Team presentation and shared code understanding remain human responsibilities.


## Handoff

**Implemented:** The confirmed discount, email, term-dashboard, sales-window and fixture-portability gaps are corrected. All initially blocked local email/lifecycle/rehearsal checks now have fresh passing evidence.

**Files changed:** Backend discount schemas/routes, shared pricing/lifecycle/request services, account email and dashboard query; frontend discount/report controls and build configuration; pinned dependency manifests; permanent backend/browser regressions; isolated verification tooling; README and current/historical guide annotations. No database model/storage change was needed.

**Design decisions:** Usage caps remain global across revisions and serialize with invoice redemption; null explicitly means unlimited and an omitted cap is preserved. Add-on changes within existing terms bypass only sales-window dates, not active-plan/ownership/term-boundary validation. Retained catalog references remain safe for historical agreements while newly attached references must be active.

**Commands run / test results:** Commands and actual results are recorded above. Full PostgreSQL 199 pass; frontend builds/lint/decimal checks pass; full browser regression plus focused final checks/rehearsal pass; final 84-observation accessibility and 840-observation performance gates pass. Secret-value/local-link/whitespace checks have no findings. The single Starlette/httpx external test warning remains.

**Manual actions remaining:** Team review, code understanding and presentation rehearsal. Normal automatic billing requires starting the documented scheduler; test workers stop after scoped verification. No public deployment or reboot-persistent service installation was performed.

**Known issues:** One unpatched upstream Pillow advisory, as described in the residual-security section; Python scans intentionally continue to report it. Public production operations remain unverified. Lower-priority future hardening such as consistent optional catalog optimistic concurrency is separate from these functional corrections.

**Gate status:** Local functional/regression delivery PASS. Zero-advisory dependency acceptance remains OPEN for Pillow; public deployment is outside this local verification. This is not a blanket vulnerability-free or production-readiness claim.
