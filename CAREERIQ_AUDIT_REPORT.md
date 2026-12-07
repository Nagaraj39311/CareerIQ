# CareerIQ Application Audit

## Executive summary

CareerIQ has a working end-to-end MVP structure: the frontend is a static HTML/CSS/JavaScript application, the API is FastAPI, and the backend includes SQLAlchemy models, external job search, and optional AI-provider integrations. The recent authentication animation and global theme work fit the existing architecture.

The MVP implementation has addressed the audit's core correctness and workflow findings. Public release still requires environment-specific hosting configuration and schema review for any pre-existing database.

## Scope reviewed

- Backend configuration, startup, database setup, ORM models, schemas, authentication, and API routes.
- Resume, job-provider, matching, and AI services; agent orchestration and interview evaluation.
- Frontend page scripts and shared API/theme code.
- SQL reference schema and seed data, Alembic setup, Docker/Render configuration, deployment guidance, and existing tests.

The local `.env`, local database contents, and uploaded resume files were not inspected.

## Findings

| Priority | Finding | Evidence and impact | Recommended action |
|---|---|---|---|
| **P1 — release gate (mitigated)** | Production could use a known default JWT signing key. | `backend/app/config.py` originally supplied `development-only-secret-change-in-production` without rejecting it in production. | **Implemented:** production settings now reject the development/sample secrets and keys shorter than 32 characters. |
| **P1 — release gate (mitigated)** | Resume uploads had no enforced byte limit or content check. | `backend/app/routes/resume.py` originally accepted a filename ending in `.pdf` and copied the entire request to disk before parsing it. | **Implemented:** an ASGI request-body limit runs before multipart parsing; uploads are streamed to permanent storage with a 10 MiB cap and PDF-header check. Malformed/oversized uploads return 400/413 and leave no stored file. |
| **P1 — privacy (mitigated)** | Account deletion did not reliably remove all associated data. | The original implementation left resume binaries on disk and SQLite foreign-key cascades were not enabled, so orphaned records could remain. | **Implemented:** SQLite foreign keys are enabled; deletion removes the user's database records, validates stored resume paths, removes resume files, and reports cleanup failures. Covered by an end-to-end deletion test. |
| **P2 — security (mitigated)** | Several pages inserted untrusted values into `innerHTML` without escaping. | The original issue affected application notes/status, resume analysis, roadmap tasks, skill names, projects, and API error messages. The frontend stores bearer tokens in `localStorage`, which increased the impact of script execution. | **Implemented in Phase 2:** shared HTML escaping is now used for dynamic markup in the affected pages; error-only content uses `textContent`. |
| **P2 — local development (mitigated)** | Login from port 5501 failed its CORS preflight. | The frontend was served from `http://127.0.0.1:5501`, while the configured origins allowed port 5500 only. The API returned `400 Disallowed CORS origin`, which the browser surfaced as “Failed to fetch.” | **Implemented:** allow ports 5501 for localhost/127.0.0.1 only outside production. Preflight and browser requests were verified after restarting the API. |
| **P2 — data integrity (mitigated)** | Schema management was not migration-driven. | Startup previously mutated schemas and the initial migration was tied to live ORM metadata. | **Implemented:** startup no longer mutates schema; the initial revision is a fixed snapshot and refuses downgrade. Existing databases still require a backup and schema comparison before stamping or reconciliation. |
| **P2 — correctness (improved)** | Job search combines two independently paginated sources. | External results are presented first, followed by local listings, with page slicing across the combined ordering. Provider-side work-mode and experience details remain limited by available provider data. | **Implemented and tested:** mixed-source pagination now has a regression test. Keep provider metadata limitations clear to users. |
| **P2 — correctness (mitigated)** | Dashboard metrics were labeled more strongly than their underlying data supported. | The original endpoint counted every active job as recommended and fabricated readiness in empty profiles. | **Implemented:** job recommendations use user-specific skills; missing resume/readiness inputs are returned as unavailable. |
| **P2 — reliability (partially mitigated)** | The built-in rate limiter is process-local. | State remains process-local and is not shared across workers. | **Implemented:** memory is bounded and stale clients are evicted. Use a shared/platform limiter for multi-worker production. |
| **P2 — reliability (mitigated)** | Health checks did not check database readiness. | `/health` is intentionally liveness-only. | **Implemented:** `/ready` executes a database probe and returns 503 when unavailable. |
| **P2 — product correctness (mitigated)** | Application tracking was create/list only. | The original API lacked edit/delete and displayed raw IDs. | **Implemented:** validated statuses, owner-scoped update/delete, and job/company labels in the tracker. |
| **P2 — product correctness (mitigated)** | Interview answers were not checked against the session's question set. | The endpoint previously accepted arbitrary questions and retained repeated answers. | **Implemented:** question membership is validated and later submissions replace the prior answer for that question. |
| **P2 — test safety (mitigated)** | Integration tests could use the local database and external providers. | The previous suite used persistent local state and could enable Adzuna when credentials were set. | **Implemented:** pytest uses temporary SQLite and disables provider credentials; mixed-source provider results are mocked in a regression test. |

## Lower-priority observations

- The process-local rate limiter is not shared across workers; configure a shared or platform limiter before scaling.
- Existing production databases require explicit schema reconciliation before adopting the initial migration.
- Add dedicated rate-limiter behavior tests before relying on its in-process limit as a security boundary.

## Recommended implementation order

1. **Environment-specific production release:** configure hosting, production secrets, database, exact CORS origins, persistent upload storage, and HTTPS.
2. **Existing-database adoption:** back up and compare any existing schema before stamping the fixed initial migration or preparing a reconciliation migration.
3. **Production scaling:** configure a shared/platform rate limiter when running multiple workers.

## Implemented audit fixes

- Production startup now rejects the development/sample JWT secrets and keys shorter than 32 characters.
- Resume uploads now have a request-body cap before multipart parsing, stream to disk with a 10 MiB file cap, require a PDF header within the first 1 KiB, return explicit 400/413 errors for invalid/oversized files, and remove temporary files when validation, parsing, or persistence fails.
- Account deletion now relies on enforced SQLite foreign keys, validates the path of each stored resume, removes resume files, and makes file-cleanup failures explicit. An end-to-end test checks both database cleanup and file removal.
- Dynamic user/API values in the identified frontend render paths are escaped with a shared helper; error-only output is assigned with `textContent`.
- Development CORS permits the alternate local frontend port 5501 without adding that origin in production.
- Focused tests cover production-secret validation and PDF upload/parser failure cases.
- Application startup no longer mutates the database schema; Alembic owns schema changes and the initial revision is a fixed, irreversible snapshot.
- The pytest environment uses a temporary SQLite database and disables external AI/job credentials by default.
- Job search now combines local and provider results with unified result slicing and dashboard recommendations use user-specific skill matches.
- Dashboard metrics no longer invent a resume score or fallback career readiness when inputs are unavailable.
- Application statuses are typed, and owner-scoped update/delete operations are available for tracked applications.
- Interview answers must reference a question from the active session, and repeated answers replace the earlier result for that question.
- The initial migration is a fixed Alembic snapshot; its downgrade is disabled to prevent accidental data loss.
- `/ready` probes database availability while `/health` remains a liveness endpoint.
- Request rate-limit state and the Adzuna result cache are bounded.
- Admin job updates use a typed allowlist; request payloads have explicit size limits.
- Project recommendations are deduplicated per user, and the resume page now exposes history and deletion.

## Validation status

Validation: **32 backend tests passed**, every frontend JavaScript file passed `node --check`, and the static initial migration upgraded a fresh temporary SQLite database to head. The migration downgrade safeguard was verified. The running local API returned 200 from `/health` and `/ready`, and its CORS preflight from port 5501 passed. Tests use temporary isolated SQLite databases and disable external provider credentials. Production deployment and adoption of any pre-existing database were not performed.
