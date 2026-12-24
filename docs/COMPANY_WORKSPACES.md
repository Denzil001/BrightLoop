# Company workspace expansion

The user's clarified product requirement supersedes the original single-company interpretation: companies register their own administrators, add their own staff, and operate independent catalogs, customers and subscriptions. This is an authorized extension across the existing phases, not a change to historical verification results.

## User journeys

- `/`: public BrightLoop home with Create company, Sign in, Customer access and, when signed in, Open workspace.
- `/company/register`: company name, unique workspace slug, administrator name/email/password/confirmation. One transaction creates its isolated records and administrator, followed by sign-in to `/app`.
- `/login`: workspace slug plus email/password. ADMIN/STAFF enter their company's `/app`; CUSTOMER enters its `/portal`. A URL may prefill `?workspace=acme`.
- `/register?workspace=acme`: customers register/link records in that company. Reset/verification links retain workspace scope.
- `/app/company`: ADMIN edits its own issuer/contact/address details. Future invoices snapshot these details; previously issued documents do not change.
- Admin adds staff using the existing staff page. Every existing business page operates in the selected company's scope.

The inventory becomes 35 page templates: six public (including home and company registration), ten shared operational, twelve admin-only (including company settings), seven customer. Existing dialogs remain dialogs.

## Data and authorization decisions

Use one PostgreSQL database and one application deployment, with an explicit workspace registry and one schema per registered company. The existing schema becomes the `brightloop` workspace, preserving all existing users and financial records. Independent company accounts may use the same email; uniqueness and roles apply inside each workspace. No platform-superadmin capability is introduced.

Schema names are generated UUID identifiers, never constructed from user input. Requests resolve the public workspace slug through the registry. A transaction-local search_path is set on every company database transaction and reset by PostgreSQL at commit/rollback. There is no fallback to another company's schema. A session is valid only in the schema containing its hashed token; changing the workspace selector does not grant access. All relationships, money constraints, invoice identities and payment triggers are retained inside each company schema.

Onboarding executes schema creation, all financial migrations, administrator creation and registry insertion in one PostgreSQL transaction. Failure/slug races roll back the entire company, without orphan schemas. Provisioning is rate-limited globally. New schemas omit the platform-only registry table. Shared connection pools remain bounded; company scope is reapplied on each transaction, not left on pooled connections.

Company issuer details are copied into invoice snapshots. API billing factories and scheduled/CLI work retain the same company context. Schema migrations must be applied to every workspace using the workspace migration CLI. Large numbers of schemas and onboarding DDL require operational capacity planning; this is not a claim of unlimited tenant count or a substitute for public deployment verification.

## Required verification

Migrate existing records without loss; empty-root and empty-company migration parity; atomic signup/rollback and duplicate-slug races; same email across companies; company-bound login/reset/verification and role checks; cross-company catalog/customer/subscription/invoice/payment/document/report denials; direct foreign IDs rejected; issuer snapshots and staff provisioning; repeated transactions/pooled connection reuse; per-company manual/scheduled billing; existing financial tests; public home/onboarding/company settings browser workflows and responsive/accessibility checks. Historical single-company benchmark results are not evidence for the expanded scope.

## Verified delivery

Local functionality, regression and measured large-record performance: **PASS**. Full backend suite: 205 passed, including six company/isolation/CLI tests. All 18 browser verification runners pass, including onboarding through a staff-operated customer subscription and own-company invoice PDF. Accessibility: 90 observations without detected violations or page overflows; ten incomplete cases reviewed. Large-record page loads: all 900 samples under two seconds, maximum 760.91 ms. Both production builds, lint, decimal checks, fresh-root/tenant migration parity and route guards pass. Existing development business record counts are unchanged; temporary company/root test schemas were removed.

See [RELEASE_STATUS.md](RELEASE_STATUS.md) for commands, the eight-field handoff and residual limits, and [PERFORMANCE_VERIFICATION.md](PERFORMANCE_VERIFICATION.md) for timings/environment. One existing unpatched Pillow advisory remains open. Public deployment/backup restoration and capacity at large company counts are not certified by these local tests.
