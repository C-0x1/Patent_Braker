# Source, Schema, Endpoint, Dependency, and Test Catalog

## Release source summary

- Regular files: **60**.
- Python symbols inventoried: **363**.
- Front-end functions inventoried: **112**.
- Local HTTP routes inventoried: **38**.
- Pydantic schemas exported: **29**.
- Runtime dependency pins: **18**.
- Top-level test functions inventoried: **129**; parametrization expands the collected suite.

## Python modules

| Module | Lines | Primary role | Symbol count |
|---|---:|---|---:|
| `patent_braker/__init__.py` | 5 | Package version/export surface. | 0 |
| `patent_braker/__main__.py` | 9 | `python -m patent_braker` entry point. | 0 |
| `patent_braker/ai_service.py` | 1473 | All OpenAI client creation, structured requests, status-aware parsing, mapping, candidate, strategy, prior-art, filing, and friendly error logic. | 48 |
| `patent_braker/application.py` | 196 | CLI processing, single-instance startup, loopback server lifecycle, browser opening, and shutdown. | 8 |
| `patent_braker/config.py` | 163 | XDG paths, settings validation/persistence, model validation, and API-key loading. | 16 |
| `patent_braker/constants.py` | 29 | Product identity, version, limits, hosts, timing defaults, and legal notice. | 0 |
| `patent_braker/html_render.py` | 28 | Deterministic candidate-claim reconstruction for display/export. | 1 |
| `patent_braker/jobs.py` | 268 | Bounded background job execution, progress, cancellation, expiry, public state, and cleanup. | 14 |
| `patent_braker/logging_setup.py` | 26 | Private rotating operational logging configuration. | 1 |
| `patent_braker/maintenance.py` | 220 | Recent-project discovery, deletion guardrails, active-instance refusal, and CLI. | 13 |
| `patent_braker/patent_source.py` | 615 | HTTPS patent fetch, redirect/content limits, provider/generic parsing, complete claim reconstruction, metadata, and dependencies. | 25 |
| `patent_braker/project_logic.py` | 520 | Component selection, exact edit alignment, candidate normalization/similarity, immutable record construction, and conflict-aware assembly. | 19 |
| `patent_braker/prompts.py` | 461 | Exact internal prompt constructors; untrusted-data delimiters and operation instructions. | 16 |
| `patent_braker/quality.py` | 92 | Mapping quality metrics and candidate similarity tokenization. | 5 |
| `patent_braker/schemas.py` | 576 | Pydantic domain, generated-output, project, evidence, assembly, and filing models plus validators. | 42 |
| `patent_braker/secure_io.py` | 65 | Private-directory creation and crash-resistant atomic text writes. | 2 |
| `patent_braker/session_store.py` | 193 | Safe project filename/path handling, bounded JSON read/write, migration entry points, and source URL filtering. | 9 |
| `patent_braker/state.py` | 1570 | Canonical in-memory case model, offline demo, mutation methods, autosave, public/persisted representations, recent-project operations. | 65 |
| `patent_braker/text_utils.py` | 280 | Claim normalization/validation, exact component alignment, patent URL normalization, word counts, and contiguous segment splitting. | 10 |
| `patent_braker/verify.py` | 676 | Package/runtime/manifest/parser/local-service/UI/diagnostic verification implementation. | 15 |
| `patent_braker/web_server.py` | 1340 | Loopback HTTP server, auth/CSRF/Host/security headers, route dispatch, job orchestration, exports, and asset serving. | 54 |

## Web assets

| Asset | Lines | Bytes | Purpose |
|---|---:|---:|---|
| `patent_braker/web/app.css` | 551 | 44,549 | Complete visual system, responsive layouts, component states, accessibility focus, and reduced motion. |
| `patent_braker/web/app.js` | 1505 | 99,643 | All browser-side rendering, navigation, forms, API client, jobs, dialogs, workstreams, history, assembly, intelligence, evidence, filing, and settings. |
| `patent_braker/web/index.html` | 26 | 991 | Minimal authenticated SPA shell and accessibility landmarks. |

## Schema index

| Schema | Properties | JSON schema file |
|---|---:|---|
| `ActivityEvent` | 9 | `machine_readable/schemas/ActivityEvent.schema.json` |
| `AssemblyConflict` | 9 | `machine_readable/schemas/AssemblyConflict.schema.json` |
| `AssemblyConflictOption` | 3 | `machine_readable/schemas/AssemblyConflictOption.schema.json` |
| `CandidateRecord` | 14 | `machine_readable/schemas/CandidateRecord.schema.json` |
| `ClaimAnalysis` | 10 | `machine_readable/schemas/ClaimAnalysis.schema.json` |
| `ClaimAssembly` | 10 | `machine_readable/schemas/ClaimAssembly.schema.json` |
| `ClaimComponent` | 9 | `machine_readable/schemas/ClaimComponent.schema.json` |
| `CrossPatentPattern` | 4 | `machine_readable/schemas/CrossPatentPattern.schema.json` |
| `DeepExplanation` | 12 | `machine_readable/schemas/DeepExplanation.schema.json` |
| `FilingClaimDraft` | 4 | `machine_readable/schemas/FilingClaimDraft.schema.json` |
| `FilingPackage` | 24 | `machine_readable/schemas/FilingPackage.schema.json` |
| `FilingPackageRecord` | 8 | `machine_readable/schemas/FilingPackageRecord.schema.json` |
| `GeneratedAtomicMap` | 2 | `machine_readable/schemas/GeneratedAtomicMap.schema.json` |
| `GeneratedClaimAnalysis` | 8 | `machine_readable/schemas/GeneratedClaimAnalysis.schema.json` |
| `GeneratedClaimComponent` | 7 | `machine_readable/schemas/GeneratedClaimComponent.schema.json` |
| `GeneratedOverviewBroadMap` | 7 | `machine_readable/schemas/GeneratedOverviewBroadMap.schema.json` |
| `MultiWorkaroundProposal` | 19 | `machine_readable/schemas/MultiWorkaroundProposal.schema.json` |
| `PriorArtReference` | 12 | `machine_readable/schemas/PriorArtReference.schema.json` |
| `PriorArtReport` | 8 | `machine_readable/schemas/PriorArtReport.schema.json` |
| `PriorArtReportRecord` | 7 | `machine_readable/schemas/PriorArtReportRecord.schema.json` |
| `RecommendedWorkstream` | 6 | `machine_readable/schemas/RecommendedWorkstream.schema.json` |
| `StrategicIntelligenceReport` | 12 | `machine_readable/schemas/StrategicIntelligenceReport.schema.json` |
| `StrategicPatentAssessment` | 8 | `machine_readable/schemas/StrategicPatentAssessment.schema.json` |
| `StrategicReportRecord` | 10 | `machine_readable/schemas/StrategicReportRecord.schema.json` |
| `SupportMatrixRow` | 4 | `machine_readable/schemas/SupportMatrixRow.schema.json` |
| `Tradeoff` | 3 | `machine_readable/schemas/Tradeoff.schema.json` |
| `WorkaroundEdit` | 6 | `machine_readable/schemas/WorkaroundEdit.schema.json` |
| `WorkaroundProposal` | 18 | `machine_readable/schemas/WorkaroundProposal.schema.json` |
| `Workstream` | 10 | `machine_readable/schemas/Workstream.schema.json` |

## Endpoint index

| Method | Route | Auth | CSRF | Purpose |
|---|---|---|---|---|
| `GET` | `/health` | No | No | Health and version |
| `GET` | `/?token={bootstrap_token}` | Bootstrap token | No | Exchange one-time launch URL for HttpOnly pb_auth cookie |
| `GET` | `/` | Cookie | No | Application shell |
| `GET` | `/assets/{path}` | Cookie | No | Packaged CSS/JS assets |
| `GET` | `/api/status` | Cookie | No | Public application and API-key status |
| `GET` | `/api/settings` | Cookie | No | Current owner-local settings |
| `GET` | `/api/recent-sessions` | Cookie | No | Bounded recent-project list |
| `GET` | `/api/jobs/{job_id}` | Cookie | No | Background job state/progress/result/error |
| `GET` | `/api/cases/{case_id}` | Cookie | No | Complete public project state |
| `GET` | `/api/cases/{case_id}/export.json` | Cookie | No | Download engineering record JSON |
| `GET` | `/api/cases/{case_id}/export.md` | Cookie | No | Download Markdown engineering record |
| `POST` | `/api/patents/load` | Cookie | Yes | Fetch and parse Google Patents/Justia document |
| `POST` | `/api/strategic/start` | Cookie | Yes | Start Strategic Patent Intelligence for 1–8 patents |
| `POST` | `/api/cases/manual` | Cookie | Yes | Create case from pasted claim text |
| `POST` | `/api/cases/demo` | Cookie | Yes | Create complete offline demonstration project |
| `POST` | `/api/cases/recent` | Cookie | Yes | Load one saved recent project by safe filename |
| `POST` | `/api/recent-sessions/clear` | Cookie | Yes | Delete regular JSON project files from owner-local sessions |
| `POST` | `/api/connection-test` | Cookie | Yes | Start small live OpenAI connection test |
| `POST` | `/api/settings` | Cookie | Yes | Validate and save owner-local settings |
| `POST` | `/api/shutdown` | Cookie | Yes | Stop local service |
| `POST` | `/api/jobs/{job_id}/cancel` | Cookie | Yes | Request cancellation |
| `POST` | `/api/cases/{case_id}/select-claim` | Cookie | Yes | Select complete reconstructed claim and start analysis |
| `POST` | `/api/cases/{case_id}/analyze` | Cookie | Yes | Start/reuse claim mapping |
| `POST` | `/api/cases/{case_id}/workarounds` | Cookie | Yes | Legacy single-lever candidate generation |
| `POST` | `/api/cases/{case_id}/explanations` | Cookie | Yes | Legacy single-candidate deep explanation |
| `POST` | `/api/cases/{case_id}/workstreams` | Cookie | Yes | Create mixed atomic/broad design plan |
| `POST` | `/api/cases/{case_id}/workstreams/{workstream_id}/update` | Cookie | Yes | Edit plan name/levers/objective/constraints/status |
| `POST` | `/api/cases/{case_id}/workstreams/{workstream_id}/generate` | Cookie | Yes | Start/reuse coordinated candidate generation |
| `POST` | `/api/cases/{case_id}/candidates/{candidate_id}/review` | Cookie | Yes | Set review/accepted/rejected and notes |
| `POST` | `/api/cases/{case_id}/candidates/{candidate_id}/explain` | Cookie | Yes | Start/cached coordinated deep explanation |
| `POST` | `/api/cases/{case_id}/assemblies` | Cookie | Yes | Create claim assembly from candidates |
| `POST` | `/api/cases/{case_id}/assemblies/{assembly_id}/resolve` | Cookie | Yes | Resolve overlap by candidate/custom/original |
| `POST` | `/api/cases/{case_id}/assemblies/{assembly_id}/accept` | Cookie | Yes | Accept conflict-free assembly |
| `POST` | `/api/cases/{case_id}/strategic/{report_id}/workstream` | Cookie | Yes | Create design plan from strategy recommendation |
| `POST` | `/api/cases/{case_id}/prior-art/discover` | Cookie | Yes | Start quick/standard/deep evidence search |
| `POST` | `/api/cases/{case_id}/prior-art/{report_id}/references` | Cookie | Yes | Add validated manual prior-art reference |
| `POST` | `/api/cases/{case_id}/filing/build` | Cookie | Yes | Build filing-readiness package from accepted assembly |
| `POST` | `/api/cases/{case_id}/filing/{package_id}/revise` | Cookie | Yes | Create immutable revised filing package |

## Runtime dependencies

| Package | Exact version |
|---|---:|
| `openai` | `2.53.0` |
| `pydantic` | `2.13.4` |
| `pydantic-core` | `2.46.4` |
| `httpx` | `0.28.1` |
| `httpcore` | `1.0.9` |
| `beautifulsoup4` | `4.14.3` |
| `soupsieve` | `2.8.4` |
| `anyio` | `4.14.2` |
| `annotated-types` | `0.8.0` |
| `certifi` | `2026.7.22` |
| `distro` | `1.9.0` |
| `h11` | `0.16.0` |
| `idna` | `3.18` |
| `jiter` | `0.16.0` |
| `sniffio` | `1.3.1` |
| `tqdm` | `4.70.0` |
| `typing-extensions` | `4.16.0` |
| `typing-inspection` | `0.4.2` |

## Test files

| File | Test-function count |
|---|---:|
| `test_ai_service.py` | 26 |
| `test_application.py` | 3 |
| `test_jobs_quality_render.py` | 10 |
| `test_maintenance.py` | 9 |
| `test_patent_source.py` | 11 |
| `test_production_workflows.py` | 11 |
| `test_release_ui_contract.py` | 16 |
| `test_state_session.py` | 13 |
| `test_text_config.py` | 11 |
| `test_visual_ui.py` | 8 |
| `test_web_server.py` | 11 |

## Machine-readable companions

- `machine_readable/source_file_inventory.csv|json`
- `machine_readable/python_symbol_inventory.csv|json`
- `machine_readable/frontend_function_inventory.csv|json`
- `machine_readable/http_endpoints.csv|json`
- `machine_readable/schema_index.json` and `machine_readable/schemas/`
- `machine_readable/dependencies.csv|json`
- `machine_readable/test_inventory.csv|json`
- `machine_readable/design_tokens.json`
- `machine_readable/internal_prompt_inventory.json`
