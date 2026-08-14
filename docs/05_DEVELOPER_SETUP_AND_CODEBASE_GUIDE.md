# Developer Setup and Codebase Guide

## 1. Baseline

Begin from a clean checkout or freshly extracted `Patent_Braker` release tree. Do not reuse an installed `.venv` copied from another machine.

## 2. Developer environment

```bash
cd Patent_Braker
python3 -m venv .venv-dev
. .venv-dev/bin/activate
python -m pip install --upgrade 'pip>=25.1,<27' 'setuptools>=78,<84' 'wheel>=0.45,<0.48'
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

For the exact customer path, use `./run_patent_braker.sh --prepare-only` instead.

## 3. Run from source

```bash
export PATENT_BRAKER_ROOT="$PWD"
export PYTHONDONTWRITEBYTECODE=1
python -m patent_braker --no-open --print-url
```

Open the printed URL on the same machine. Keep the process running.

## 4. Test commands

```bash
PYTHONPATH=. pytest -q -m 'not visual'
PATENT_BRAKER_RUN_VISUAL=1 PYTHONPATH=. pytest -q -m visual
python -m patent_braker.verify
node --check patent_braker/web/app.js
bash -n run_patent_braker.sh
```

Visual tests need Playwright plus a usable Chromium that can reach localhost. Do not call a network policy failure a product failure or a passing visual result.

## 5. Source layout

```text
patent_braker/
├── application.py       process bootstrap and instance lock
├── web_server.py        local HTTP API, auth, exports, job submission
├── web/                  browser UI
├── state.py             case/workspace state and mutation rules
├── schemas.py           Pydantic domain/provider models
├── ai_service.py        OpenAI integration and recovery
├── prompts.py           exact internal prompt constructors
├── patent_source.py     fetch and complete-claim parser
├── project_logic.py     candidate normalization and assembly
├── jobs.py              bounded background jobs
├── session_store.py     project persistence and migration
├── secure_io.py         private directories and atomic writes
├── config.py            settings, paths, key loading
├── text_utils.py        normalization, URL validation, segmentation/spans
├── quality.py           local map/candidate similarity scoring
├── verify.py            customer release verifier
├── maintenance.py       safe recent-project cleanup
├── html_render.py       legacy candidate text reconstruction
└── constants.py         product limits and identity
```

Exact symbols and line ranges are in `machine_readable/python_symbol_inventory.csv`.

## 6. Coding conventions

- Python type hints and small explicit helpers.
- Pydantic validation at provider and persistence boundaries.
- No unbounded provider or file input.
- No untrusted HTML interpolation.
- No raw request/provider bodies in logs.
- Errors translated into user-actionable text.
- Immutable snapshots for asynchronous work.
- Deterministic local validation before persistence.
- Compatibility aliases retain prior Breaker/Braker launcher spelling where harmless.

## 7. Adding a data field

1. Decide whether the field is provider-generated, project-persisted, public-only, or transient.
2. Add it to the appropriate Pydantic model with limits.
3. Update prompt requirements if provider-generated.
4. Update normalization/validation.
5. Update `CaseState.to_public` and/or `to_persisted`.
6. Update legacy migration with an allowlisted default.
7. Update UI rendering and form input.
8. Add round-trip, malformed-input, and UI tests.
9. Update schema docs and product documentation.

Never serialize active job IDs as durable project truth.

## 8. Adding a route

1. Add dispatch branch in `web_server.py`.
2. Require authentication and CSRF for mutation.
3. Validate all payload types and bounds before background submission.
4. Snapshot settings and case revision.
5. Use `JobManager` for provider/network work.
6. Register/clear case job pointers using hooks.
7. Return only IDs or bounded public data.
8. Add unauthenticated, CSRF, malformed payload, happy path, failure, cancellation, stale-result, and persistence tests.
9. Update `07_LOCAL_HTTP_API_REFERENCE.md`, OpenAPI, endpoint inventories, and SDK.

## 9. Adding an AI operation

1. Define a Pydantic result schema.
2. Build a prompt that labels external text as `UNTRUSTED_DATA`.
3. Add a method in `AIService` using `_structured_request`.
4. Use `store=False` and current settings snapshot.
5. Define token floor, progress range, and terminal/recoverable errors.
6. Normalize and validate exact source references locally.
7. Avoid hidden SDK retry behavior.
8. Add mocked complete, truncated, refused, malformed, auth, quota, timeout, and compatibility tests.

## 10. Front-end changes

`app.js` deliberately avoids a framework. Use `node()` and `textContent` semantics. Do not add `innerHTML`, `eval`, `Function`, third-party analytics, or browser storage.

For commands, use the shared `button()` helper without expecting a DOM event argument. The 5.1 regression was caused by treating a forwarded click event as a workstream record.

When modifying selection behavior:

- Preserve `ui.selectedLeverIds`.
- Preserve `ui.leverSearch.granular` and `.broad`.
- Synchronize claim phrases, cards, chips, and counts.
- Test high-numbered IDs.
- Test dialog handoff and save/generate.

## 11. Persistence changes

Project files are untrusted on load. Enforce:

- File-size limit.
- Regular-file-only path.
- Safe filename and directory containment.
- JSON object shape.
- Pydantic validation.
- Legacy allowlist/migration.
- URL sanitization.
- Bounded collection sizes.
- Transient job removal.

## 12. Release version update

Change together:

- `patent_braker/constants.py` `APP_VERSION`.
- `pyproject.toml` version.
- `run_patent_braker.sh` `APP_VERSION`.
- README, Usage Instructions, Technical Notes, Security/Privacy where versioned.
- Release notes and validation report.
- Archive names and checksums.
- Any tests asserting branding/version.

## 13. Release workflow

1. Clean canonical source.
2. Run all nonvisual tests.
3. Run rendered tests where permitted.
4. Run parser/security/local-service smoke checks.
5. Build wheel and inspect assets.
6. Generate internal SHA256 manifest.
7. Validate empty key and modes.
8. Package ZIP and TAR.GZ into one top-level folder.
9. Extract each independently.
10. Rerun tests and static checks in both.
11. Compare path, bytes, and modes.
12. Generate checksums/attestation.
13. Verify exact artifact paths exist before publishing links.

## 14. Documentation regeneration

When source changes, regenerate or update:

- Source/file/symbol inventories.
- Pydantic schemas.
- API route inventory/OpenAPI/SDK.
- Prompt reference.
- Requirements traceability.
- Test inventory.
- Version-lock hashes.
- Engineering decision record, reconstruction blueprint, and maintainer onboarding guide when architecture or product behavior changes.
