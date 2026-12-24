# BrightLoop current release status

This document supersedes present-tense completion statements in older phase reports. BrightLoop now provides independent company workspaces with ADMIN, STAFF and CUSTOMER roles, across 35 page templates. `/` is the public product home.

## Delivered features

- Public home, company registration and automatic first-admin sign-in; workspace-aware team/customer login and registration links.
- Independent company schemas in one PostgreSQL database, with company-bound sessions, issuer settings and per-company billing. Existing records remain in the `brightloop` workspace.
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

## Company workspace verification

- Full PostgreSQL regression: **205 passed**, one external Starlette/httpx warning, 81.75 seconds. Six company tests cover isolated same-email accounts, foreign resource rejection, issuer snapshots, payment/report separation, immutable ledger triggers, tenant migration parity, scoped scheduler replay, staff permissions, atomic onboarding rollback, concurrent duplicate signup and company-bound reset/session revocation. A real subprocess test verifies all-company migrations/scheduling and selected-company manual billing without changing the private environment files.
- Fresh setup passes at migration head `f14b90c23e81`: 38 initially empty business tables, seeded platform workspace, no model drift, initial authenticated API use and own-schema cleanup.
- Existing development counts before/after migration match: 138 users, 101 customers, 74 subscriptions, 103 invoices and 26 payments. No business records were moved or deleted.
- Production build `ZLkWrvIHQC5pkfYNJEzW0` and benchmark build `zNLDC9iykVScPE1-D7nbi` pass on Next.js 15.5.29; lint checks 72 files without findings, and four exact-decimal tests pass.
- Focused company browser verification passes public home at desktop/mobile sizes, company A/B signup with the same email, duplicate-slug feedback/input preservation, issuer editing, admin staff provisioning, customer signup/login, staff quotation activation, own-company PDF contents and foreign document denial. An old tab retains its original company header and receives 401 after another tab switches company. Two temporary company schemas and the runner's root were removed.
- Route declaration audit: **72 protected routes, 39 mutations, zero missing identity/CSRF/Origin declarations**. Runtime isolation is separately covered by backend/browser tests.
- Npm audit, Bandit and pip requirement consistency checks pass. Combined Python auditing covers 47 packages and retains the same one unpatched Pillow advisory described below. Private-value/local-link checks report no findings.
- Complete **18-runner** browser regression passes on the expanded scope, including real Mailpit reset/linking and invoice delivery, payment settlement/receipts, full lifecycle/rehearsal, company onboarding, discount history, reports, large collections, form/keyboard protection and hardening. The disposable root and two registered company schemas are removed. Source SHA-256 `b6e0f5ad0169b5850da39de6ef0e922f79ea054c776b5402eea0f3940b6e8c67` remained unchanged during the run.
- All-page accessibility: **90 desktop/mobile observations**, zero detected rule violations and zero page overflows. Ten incomplete observations were reviewed, covering 85 contrast targets; no axe rules were disabled. This is scoped automated/manual verification, not universal accessibility certification.
- Expanded page-load measurement: **900/900 observations and 180/180 page/concurrency gates pass** across all 35 templates and ten staff variants, concurrency 1/5 and cold/warm clients. Cold maximum 760.91 ms; warm maximum 675.61 ms over 5,000 subscriptions / 50,000 invoices / 100,000 payments. Three final navigation journeys also pass. See PERFORMANCE_VERIFICATION.md for the local boundary and limits.

## Historical single-company corrective verification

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
backend/.venv/Scripts/python.exe -u scripts/verify_browser_release.py --output company-release
```

From frontend, `npm run lint`, `npm run test:decimal`, `npm run build`, and `npm audit` verify local tooling. For performance, first build with `BRIGHTLOOP_BUILD_DIR=.next-benchmark` and `NEXT_PUBLIC_API_BASE_URL=http://localhost:8001/api/v1`, then run `backend/.venv/Scripts/python.exe -u scripts/verify_performance_release.py` from the root. This reuses the guarded synthetic benchmark schema, checks navigation and measures both cache modes; it stops only its own servers.

Current ignored artifacts include `test-results/company-release/`, `company-backend-tests.log`, `company-performance.log`, `company-file-audit.json`, `company-bandit.json` and `company-npm-audit.json`. Historical artifacts include `test-results/release-verification/` (full regression), `final-verification/` (final lifecycle/rehearsal plus fixture-precondition failure), `release-final/` (final UI/identity/reporting/accessibility), `release-cold.json`, `release-warm.json`, `release-bandit.json`, `release-npm-audit.json`, `pip-audit-test.json` and `release-file-audit.json`.

The initial add-on regression exposed a second validation path in request pricing; both paths were corrected. During verification, a targeted-run argument was accidentally shadowed by a process argument list; the harness was fixed. A new browser fixture initially omitted required billing as_of_date; the fixture was corrected. A selected accessibility subset lacked its required payment/catalog data; the runner now ensures those prerequisites. None of these failures was counted as a pass or hidden by disabling checks. Authentication Retry-After waits are honored, not bypassed.

## Residual security and operational scope

Pillow 13.0.0 is transitively required by ReportLab and has advisory GHSA-rr9w-vmjp-9cg9, with no patched version listed at this checkpoint. Application PDFs render text/tables; the application does not accept uploaded images or call ImageMath. This limits the exercised exposure but is not a universal non-exploitability guarantee. Retain the advisory as a documented residual risk and repeat the audit when a patch becomes available. Do not suppress it or describe all dependencies as vulnerability-free.

Normal local operation needs PostgreSQL, API/frontend, Mailpit for email and the separately started scheduler for automatic billing. Browser verification uses temporary services/schema; no reboot-persistent worker is installed. Public deployment, HTTPS/proxy/SMTP configuration, backup/restore and monitoring require an explicit deployment environment and are not certified by local tests. Team presentation and shared code understanding remain human responsibilities.


## Handoff

**Implemented:** Public home and company registration, automatic first-admin login, workspace-aware team/customer authentication, company issuer settings and share links, independent catalogs/customer subscriptions/invoices/payments/reports, and company-aware CLI/scheduled billing. Earlier audit corrections remain in place.

**Files changed:** Workspace ORM/schema/service/router and migration; session/authentication and billing/email/scheduler context; frontend home, onboarding, login/recovery and company settings/navigation; permanent isolation/CLI/browser tests; migration/verification tools; README, architecture/database/API/user-flow/operating guides and verification reports.

**Design decisions:** One application and PostgreSQL database, with a root registry and generated schema per new company. Preserve the legacy root records as `brightloop`. Bind sessions and reset/link tokens to a company; allow the same email in separate companies. Reapply scope for every transaction and pin frontend scope in protected tabs. Provision DDL, migrations, first admin and registry atomically. Keep historical issuer snapshots immutable. Migrate each registered schema, and refresh company context for each worker cycle.

**Commands run / test results:** Full PostgreSQL suite 205 pass; two production builds, 72-file lint and four decimal tests pass; fresh-root and tenant migration/model parity pass; real all-company migration/scheduler and selected-company billing CLI checks pass; all 18 browser verification runners pass; 90-observation accessibility and ten incomplete-case reviews pass. Route declarations, npm audit, Bandit, requirement consistency, private-value/local-link checks pass. All 900 expanded cold/warm page-load observations pass (maximum 760.91 ms), together with three completion-navigation journeys. The Python audit retains the Pillow advisory; the single external Starlette/httpx test warning remains.

**Manual actions remaining:** Create the actual company and its staff accounts from the home page; prepare company catalog and issuer details. Team code understanding/presentation remains human-owned. Automatic normal-operation billing requires starting the documented foreground scheduler. No public deployment or reboot-persistent service installation was performed.

**Known issues:** One unpatched upstream Pillow advisory, detailed above. Public deployment/restore/monitoring and high company-count DDL/migration capacity remain unverified. The page-load benchmark is a local large-record workload, not proof of arbitrary company count or network/deployment conditions.

**Gate status:** Local functionality, regression and measured large-record performance PASS. Zero-advisory dependency acceptance remains OPEN for Pillow. Public production operations are outside local verification.
