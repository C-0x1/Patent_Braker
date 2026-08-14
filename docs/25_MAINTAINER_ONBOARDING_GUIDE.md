# Maintainer Onboarding Guide

This guide brings a new maintainer from repository orientation to a reviewable first change without requiring undocumented context.

## 1. Establish the product boundary

Read, in order:

1. [Executive Summary](00_EXECUTIVE_SUMMARY.md)
2. [Known Limitations and Professional Boundaries](27_KNOWN_LIMITATIONS_AND_PROFESSIONAL_BOUNDARIES.md)
3. [System Architecture](04_SYSTEM_ARCHITECTURE.md)
4. [Engineering Decision Record](22_ENGINEERING_DECISION_RECORD.md)
5. [Security, Privacy, and Threat Model](13_SECURITY_PRIVACY_THREAT_MODEL.md)

You should be able to explain why the service is loopback-only, why claims are reconstructed before selection, why there are two component levels, why candidates are immutable, and why assembly conflicts cannot resolve silently.

## 2. Create an isolated environment

```bash
python3 -m venv .venv-dev
. .venv-dev/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
cp OpenAI_API_Key.example OpenAI_API_Key
chmod 600 OpenAI_API_Key
```

Leave the key file empty for deterministic development. Use a separate, budget-constrained development key only when intentionally running a live provider check.

## 3. Prove the baseline

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. pytest -q -m 'not visual'
node --check patent_braker/web/app.js
for script in ./*.sh docs/tools/*.sh; do bash -n "$script"; done
python3 docs/tools/validate_documentation.py --root docs
```

Record the exact results before changing code. An existing failure is not a reason to weaken a gate; isolate and document it.

## 4. Build the mental model

```mermaid
flowchart TD
    L["Launcher and environment"] --> A["Application and instance lock"]
    A --> H["Authenticated localhost API"]
    H --> S["Case state and persistence"]
    H --> J["Background jobs"]
    J --> N["Patent and model boundaries"]
    H --> U["Browser interface"]
```

### Critical files

| Area | Files | Review question |
|---|---|---|
| Process lifecycle | `run_patent_braker.sh`, `application.py` | Does startup remain bounded, single-instance, recoverable, and understandable? |
| API/security | `web_server.py` | Are authentication, CSRF, Host, size, and path checks applied before work? |
| Domain state | `state.py`, `schemas.py` | Are invariants checked before mutation and preserved in public/persisted forms? |
| Persistence | `session_store.py`, `secure_io.py`, `config.py` | Are paths private, data bounded, load untrusted, and writes atomic? |
| Patent boundary | `patent_source.py`, `text_utils.py` | Are URLs/redirects bounded and complete claims preserved? |
| Model boundary | `ai_service.py`, `prompts.py`, `quality.py` | Is output structured, untrusted, bounded, aligned, and failure-visible? |
| Candidate assembly | `project_logic.py` | Are exact source spans and overlap decisions deterministic? |
| Concurrency | `jobs.py` | Are terminal transitions, timeout, cancellation, and hooks idempotent? |
| Browser UI | `web/app.js`, `app.css`, `index.html` | Is untrusted text rendered safely and interaction state preserved? |
| Release verification | `verify.py`, `tests/` | Does each behavior claim have a reproducible check? |

The [File-by-File Code Walkthrough](20_FILE_BY_FILE_CODE_WALKTHROUGH.md) and [Source, Schema, and Test Catalog](35_SOURCE_SCHEMA_AND_TEST_CATALOG.md) provide deeper coverage.

## 5. Make the first change safely

Choose a bounded documentation, test, or low-coupling defect fix. Before editing:

1. Identify the requirement and current invariant.
2. Locate the state/API/schema/UI surfaces affected.
3. Write the smallest regression test that fails for the right reason.
4. Decide whether persistence migration or backward compatibility is involved.
5. Review security and privacy consequences.
6. Update documentation in the same change.

After editing, rerun the focused test, the full deterministic suite, static checks, documentation validation, and rendered tests when UI behavior changed.

## 6. Change recipes

### Add a route

- Define authentication/CSRF behavior.
- Validate types and bounds before submitting background work.
- Snapshot case revision and settings.
- Return bounded public data.
- Add unauthorized, CSRF, malformed, happy-path, failure, cancellation, and stale-result tests.
- Update API reference, OpenAPI, SDK, endpoint inventory, and examples.

### Add a persistent field

- Classify it as provider-generated, user-supplied, transient, public, or private.
- Add schema bounds and compatibility defaults.
- Update `to_public`, `to_persisted`, and legacy migration as applicable.
- Test malformed input and round-trip behavior.
- Update JSON schemas, data reference, project examples, and capacity limits.

### Add a model-backed operation

- Define a strict result schema.
- Delimit user/patent text as untrusted data.
- Set explicit timeouts, token ceilings, progress stages, and finite recovery.
- Inspect response status before content parsing.
- Normalize and validate all source references locally.
- Mock success, incomplete output, refusal, malformed output, auth, quota, timeout, and capability differences.
- Update runtime prompt, error, limits, privacy, and provider-boundary documentation.

### Change browser behavior

- Use the existing safe node/text helpers.
- Preserve keyboard/focus behavior and selected state.
- Test narrow widths, zoom, long text, repeated clicks, and rerendering.
- Do not introduce `innerHTML`, `eval`, dynamic functions, remote analytics, or browser storage.

## 7. Evidence standards

A reviewable change includes:

- Problem statement and user impact.
- Source and trust boundaries affected.
- Tests added or changed.
- Exact commands and results.
- Untested live-account, patent-site, platform, or browser boundaries.
- Migration/rollback implications.
- Updated screenshots only when they materially document current behavior.

Never use unsupported claims about maturity, security, accessibility, performance, legal effect, or professional expertise. Let architecture, tests, traceability, careful limits, and reproducible evidence demonstrate quality.

## 8. Release handoff

Before releasing, follow:

1. [Change Management and Versioning](39_CHANGE_MANAGEMENT_AND_VERSIONING.md)
2. [Build, Release, and Documentation Automation](40_BUILD_RELEASE_AND_DOCUMENTATION_AUTOMATION.md)
3. [Release Packaging Checklist](21_RELEASE_PACKAGING_CHECKLIST.md)
4. [Repository Packaging Guide](REPOSITORY_PACKAGING_GUIDE.md)
5. [Release Signoff Checklist](RELEASE_SIGNOFF_CHECKLIST.md)

Do not publish an archive until its top-level folder, file set, modes, manifests, tests, screenshots, and extraction behavior have been checked against the final bytes.
