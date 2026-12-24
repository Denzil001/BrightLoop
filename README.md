# BrightLoop — Subscription Management System

BrightLoop helps companies manage recurring customer subscriptions, quotations, invoices and payments. Each company registers its own workspace, becomes its first administrator, provisions staff and operates an independent customer portal.

Built with Next.js, FastAPI and local PostgreSQL for the subscription management hackathon problem statement. The application contains **35 page templates** across public, administrative, staff and customer journeys.

## Features

- **Company workspaces:** public home, company registration, workspace-aware login, staff provisioning and company invoice settings.
- **Catalog and pricing:** products, variants, subscription plans, taxes, revisioned discounts and quotation templates.
- **Subscription lifecycle:** draft quotations, issue/revision/confirmation, activation, dated pause/resume, add-on changes, renewal and early closure.
- **Billing and documents:** bounded manual/scheduled billing, missed-period recovery, immutable invoice snapshots, PDF downloads and email delivery.
- **Payments and reporting:** manual partial/final payments, idempotent retries, immutable payment records, receipts, dashboards and filtered financial reports.
- **Security and usability:** Argon2id passwords, revocable sessions, CSRF protection, backend role/ownership checks, input validation, responsive layouts and accessible forms.

## Roles and access

| Role | Access | Responsibilities |
|---|---|---|
| Company administrator | `/app` | Configure company/catalog, provision staff, manage subscriptions and billing, view finance reports |
| Staff | `/app` | Manage customers, quotations, subscriptions, invoices and payments within company policies |
| Customer | `/portal` | View owned subscriptions/documents/payments, update profile and submit permitted change requests |

Start at [http://localhost:3000](http://localhost:3000), choose **Create company**, and enter the company name, unique workspace name and administrator details. Registration signs the new administrator into `/app`.

In **Company**, enter invoice issuer/contact details and obtain workspace-specific sign-in and customer registration links. In **Staff**, provision operational users. Administrators configure plans; staff use those plans to create customer subscriptions.

Sign-in requires **workspace name, email and password**. Existing project accounts use workspace **`brightloop`**. The same email can belong to independent companies. A browser has one active login at a time; an older tab retains its original company scope and must sign in again after another tab switches company.

Passwords require at least nine characters, one uppercase letter, one lowercase letter and one special character. New companies create their own administrator; there is no shared administrator credential for company signup.

## Stack and architecture

| Layer | Technology |
|---|---|
| Frontend | Next.js 15 App Router, React 19, TypeScript, Tailwind CSS, Lucide icons |
| Backend | FastAPI, Pydantic, SQLAlchemy 2.x, Alembic |
| Persistence | Native PostgreSQL 18 |
| Documents and email | ReportLab PDFs, SMTP, local Mailpit inbox |
| Verification | Pytest, Playwright with Google Chrome, axe-core, Biome |

One frontend and one backend serve one PostgreSQL database. A root workspace registry maps companies to generated schemas; each new company has its own domain tables, constraints and financial records. Existing root records remain in the `brightloop` workspace. Session validation, customer ownership, billing workers and document access retain company scope.

Financial calculations use backend `Decimal` and PostgreSQL `NUMERIC`; API monetary values are decimal strings. Invoice snapshots preserve agreed prices and issuer/customer details. Payment writes serialize per invoice and use unique request keys to prevent duplicate settlement. Payments are recorded manually; no external payment gateway is required.

Read the [company isolation design](docs/COMPANY_WORKSPACES.md), [database design](docs/database-design.md) and [API contract](docs/api-design.md) for details.

## Local setup — Windows / PowerShell

### Prerequisites

- Git and Python 3.14.
- Node.js 22.18 or newer with npm; the recorded verification used Node.js 26.
- PostgreSQL 18 running locally on `127.0.0.1:5432`. The provisioning helper expects `psql.exe` at `C:/Program Files/PostgreSQL/18/bin/psql.exe`.
- Docker Desktop for Mailpit. PostgreSQL runs natively, outside Docker.
- Google Chrome for browser verification.

Commands below run from the repository root unless a different directory is shown. For a new checkout:

```powershell
git clone git@github.com:Denzil001/BrightLoop.git
cd BrightLoop
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
```

### 1. Provision local databases and environment files

For a fresh installation, copy the provisioning example and enter the local PostgreSQL administrator password directly in the ignored `.env.setup` file:

```powershell
Copy-Item .env.setup.example .env.setup
# Edit .env.setup: PGADMIN_USER and PGADMIN_PASSWORD.
backend/.venv/Scripts/python.exe scripts/provision_local_db.py

$sessionKeyForSetup = backend/.venv/Scripts/python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
Add-Content -LiteralPath backend/.env -Value "SESSION_SECRET_KEY=$sessionKeyForSetup"
Remove-Variable sessionKeyForSetup
Copy-Item frontend/.env.example frontend/.env.local
```

The helper generates and saves application/test credentials, creates the databases below, verifies permissions and clears the temporary administrator password after success. It refuses conflicting existing objects instead of resetting their credentials. **Keep existing private environment files when updating a working checkout.**

| Database | Owner | Purpose |
|---|---|---|
| `brightloop_dev` | `brightloop_app` | Application data |
| `brightloop_test` | `brightloop_test` | Disposable automated test data |

`backend/.env` holds `DATABASE_URL`, `TEST_DATABASE_URL`, `SESSION_SECRET_KEY` and `FRONTEND_ORIGIN`. Consult [backend/.env.example](backend/.env.example) for optional settings; preserve generated database URLs. `frontend/.env.local` contains only the browser-visible `NEXT_PUBLIC_API_BASE_URL`, defaulting to `http://localhost:8000/api/v1`. Private environment files are ignored by Git.

Verify database configuration again without administrator credentials:

```powershell
backend/.venv/Scripts/python.exe scripts/provision_local_db.py --check
```

### 2. Start local email and apply migrations

Start Docker Desktop, then run:

```powershell
docker compose up -d mailpit
backend/.venv/Scripts/python.exe scripts/check_local_mail.py
backend/.venv/Scripts/python.exe scripts/migrate_workspaces.py
```

Mailpit captures local email at [http://127.0.0.1:8025](http://127.0.0.1:8025), with SMTP on `127.0.0.1:1025`. The default backend SMTP settings use this inbox without authentication/TLS on loopback. The email check sends and verifies a synthetic local message. Docker Compose runs only Mailpit, and its named volume retains captured messages.

The migration command upgrades and checks the platform root **and every registered company schema**. Stop API/scheduler processes before subsequent schema upgrades; a root-only Alembic upgrade does not upgrade all companies.

### 3. Start the backend

In a terminal at the repository root:

```powershell
$env:PYTHONPATH='backend'
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --no-access-log
```

### 4. Start the frontend

In another terminal:

```powershell
cd frontend
npm ci
npm run build
npm run start -- --hostname 127.0.0.1 --port 3000
```

For interactive frontend development, use `npm run dev -- --hostname 127.0.0.1` instead of the production build/start commands. If a Windows npm shim is broken, invoke npm through `& 'C:/Program Files/nodejs/node.exe' 'C:/Program Files/nodejs/node_modules/npm/bin/npm-cli.js'` followed by the same arguments.

| Service | Local URL |
|---|---|
| Public home and company signup | [localhost:3000](http://localhost:3000) |
| Workspace sign-in | [localhost:3000/login](http://localhost:3000/login) |
| API liveness | [localhost:8000/health](http://localhost:8000/health) |
| Database readiness | [localhost:8000/ready](http://localhost:8000/ready) |
| Development API documentation | [localhost:8000/api/docs](http://localhost:8000/api/docs) |
| Captured email | [127.0.0.1:8025](http://127.0.0.1:8025) |

Use `localhost` consistently for browser application/API URLs so cookies and the configured frontend origin match. `/api/v1/meta` requires authentication and returns the selected company's issuer details.

## Billing operation

Administrators can run billing from `/app/billing-runs`. For the same backend service through the CLI, run from the repository root:

```powershell
# One bounded batch for a company; replace acme with its workspace name.
backend/.venv/Scripts/python.exe scripts/run_billing.py --workspace acme

# Continue bounded batches until the scan finishes; stop on failures.
backend/.venv/Scripts/python.exe scripts/run_billing.py --workspace acme --drain

# Keep automatic billing running for every active company.
backend/.venv/Scripts/python.exe scripts/run_scheduler.py --interval-seconds 60
```

The manual CLI defaults to `brightloop` when no workspace is supplied. The scheduler refreshes active companies each cycle; add `--workspace acme` to select one company. It runs as a separate foreground process and must remain running for automatic billing. No reboot-persistent service is installed.

Billing creates **draft invoices** for operational review; it does not automatically confirm or email them. Staff/admin confirm and send invoices, record positive partial/final payments and issue receipts. Customer portals provide owned read-only financial history. The initial policy rejects overpayment and payment edits/deletions/refunds. Historical eligible periods remain recoverable after subscription closure/expiry.

See [operations and recovery](docs/OPERATIONS.md) for continuation, locks, heartbeat/status, uncertain email outcomes and backup requirements. Backups must include the root registry and every registered company schema.

## Verification

The latest recorded company-workspace verification is dated **23 December 2026**. These are recorded local results, with environment and limits in the linked reports.

| Check | Recorded result |
|---|---|
| PostgreSQL backend suite | 205 passed |
| Browser regression | 18 verification runners passed |
| Accessibility | 90 desktop/mobile observations, zero detected violations or page overflows; ten incomplete cases reviewed |
| Page-load performance | 900 observations below two seconds; maximum 760.91 ms over 5,000 subscriptions, 50,000 invoices and 100,000 payments |
| Frontend checks | Production and benchmark builds, 72-file lint and four exact-decimal tests passed |
| Database setup | Fresh-root/tenant migration parity and preservation of existing development records passed |

Run backend checks from the repository root:

```powershell
$env:PYTHONPATH='.;backend'
backend/.venv/Scripts/python.exe -m pytest backend/tests -q --tb=short
backend/.venv/Scripts/python.exe scripts/verify_fresh_setup.py
backend/.venv/Scripts/python.exe scripts/audit_route_security.py
```

Run fresh-setup verification separately from Pytest because its preservation checks require stable existing test records. For frontend checks, run `npm run lint`, `npm run test:decimal` and `npm run build` from `frontend`.

For the isolated browser regression, build the frontend, keep PostgreSQL/Mailpit running, and stop normal API/frontend/scheduler processes so ports 8000/3000 are free:

```powershell
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements-test.txt
backend/.venv/Scripts/python.exe -u scripts/verify_browser_release.py --output company-release
```

The runner starts temporary services against a disposable schema in `brightloop_test`, removes its own root/company schemas and stops its own services. Email checks require Mailpit. Authentication rate limits remain enabled; confirmed `Retry-After` waits can lengthen the run. Test output and browser artifacts stay in ignored `test-results/`.

Performance uses a separate `.next-benchmark` build and isolated benchmark schema. Follow [release reproduction instructions](docs/RELEASE_STATUS.md) and [performance evidence](docs/PERFORMANCE_VERIFICATION.md) for cache modes, concurrency, timing boundaries and environment. Local measurements do not establish remote-deployment or arbitrary company-count capacity.

## Security and deployment status

The recorded npm audit and Bandit checks passed. The combined Python dependency audit retains one unresolved Pillow advisory, documented in [current release status](docs/RELEASE_STATUS.md); the dependencies are not claimed to be vulnerability-free.

Local HTTP development uses the documented cookie/CSRF policy. Public deployment still needs HTTPS, exact allowed origins, protected SMTP/database transport, supervised processes, backup/restore verification and monitoring. Mailpit is a local testing inbox and must not be exposed publicly. See [security verification](docs/SECURITY_VERIFICATION.md).

## Repository guide

```text
backend/       FastAPI domains, SQLAlchemy models, Alembic migrations and Pytest tests
frontend/      Next.js application, shared UI, API client and frontend checks
scripts/       Provisioning, migrations, billing workers and browser verification
docs/         Architecture, business rules, user flows and verification reports
compose.yaml   Local Mailpit service
```

- [Company journeys and isolation](docs/COMPANY_WORKSPACES.md)
- [Page inventory and role flows](docs/USER_FLOWS.md)
- [Build sequence and accepted business defaults](BUILD_GUIDE.md)
- [Architecture](docs/architecture.md), [database schema](docs/database-design.md) and [API contract](docs/api-design.md)
- [Current release status and remaining work](docs/RELEASE_STATUS.md)
- [Evaluator walkthrough and team handoff](docs/EVALUATOR_DEMO.md)
- [Historical development checkpoints](docs/DEVELOPMENT_STATUS.md)
