# Requirements Traceability Matrix

This matrix connects the user’s major requirements to the 5.2.0 implementation areas, evidence, and acceptance checks. It is a navigation aid, not a replacement for source review.

| ID | Requirement | Principal implementation | Primary verification/evidence |
|---|---|---|---|
| R-001 | Ubuntu-first installation with automatic prerequisites | `run_patent_braker.sh`, installer aliases, `application.py`, `verify.py` | Launcher/installer contract tests, Bash syntax, release attestation |
| R-002 | API key read only from `OpenAI_API_Key` | `config.load_api_key` | key-format, size, permission, secret-scan tests |
| R-003 | Google Patents and Justia URL input | `text_utils.normalize_patent_url`, `patent_source.fetch_patent_document` | supported-host and URL-security tests |
| R-004 | Select the complete numbered claim | `patent_source._extract_claims`, provider/generic parsers | Google-like/Justia-like continuation fixtures |
| R-005 | Manual claim fallback | `/api/cases/manual`, home composer | validation and rendered-flow tests |
| R-006 | First-principles decomposition | `AIService.analyze_claim`, prompt constructors | compact/staged structured-response tests |
| R-007 | Atomic granular variables | atomic segment prompts, quality gates, `ClaimComponent.level` | phrase length/alignment/coverage tests |
| R-008 | Broad architectural variables | overview/broad prompt and broad component display | analysis/schema/UI tests |
| R-009 | Distinct visual treatment | `app.css`, `renderInteractiveClaim`, `renderLeverCard` | rendered color/label contract tests |
| R-010 | Select multiple atomic and broad levers simultaneously | front-end selection state, `Workstream.selected_component_ids` plus the create-route `component_ids` payload | mixed/high-numbered selection tests |
| R-011 | Carry selections into plan | `openWorkstreamModal`, selected ID handoff | browser workflow regression for carried-forward chips |
| R-012 | Save and generate without nonexistent plan error | workstream create API then actual ID generation route | full Save-and-generate browser and server tests |
| R-013 | Candidate addresses every selected lever | `MultiWorkaroundProposal` validator, normalization | schema and multi-target proposal tests |
| R-014 | Green removals and blue additions | `alignEdits`, candidate compare renderer/CSS | rendered comparison checks |
| R-015 | Detailed honest better/worse explanation | multi explanation prompt/model and candidate tabs | mocked explanation and UI tests |
| R-016 | Preserve all alternatives | `CandidateRecord`, `CaseStore.add_candidate` | five-plus history and round-trip tests |
| R-017 | Asynchronous independent workstreams | `JobManager`, per-plan active job tracking | concurrency/deduplication tests |
| R-018 | Assemble separately generated changes | `build_claim_assembly` | non-overlap and multi-candidate assembly tests |
| R-019 | Explicitly resolve overlapping edits | conflict models and resolution API/UI | partial/full overlap/custom resolution tests |
| R-020 | Multi-patent professional strategy mode | Strategic Patent Intelligence service, report models/UI | mocked strategic report and persistence tests |
| R-021 | Thorough prior-art evidence organization | prior-art prompt, web-search option, reference models/UI | mocked discovery/manual reference tests |
| R-022 | Build filing-readiness package | filing package prompt/models/UI | build/persistence/export tests |
| R-023 | One-click and free-English filing revisions | revision API and immutable records | revision parent/history tests |
| R-024 | Do not claim guaranteed issuance | UI/legal notice/prompt constraints/docs | copy/source contract checks |
| R-025 | Robust output-token recovery | status-aware structured path, expanded ceiling, staged segments | output-limit/provider-cap/subdivision tests |
| R-026 | ETA and verbose progress | `Job.report`, progress cards, launcher stages | job public-state and rendered progress tests |
| R-027 | Minimal intuitive UI | prompt-first SPA, progressive disclosure, seven work areas | viewport/text-scale/browser interaction suite |
| R-028 | Avoid Qt/VMware graphics failure | normal browser + loopback service architecture | dependency/source scans and local-service tests |
| R-029 | Private localhost-only operation | `create_server`, bootstrap/cookie/CSRF controls | bind/auth/Host/CSRF tests |
| R-030 | Owner-local autosave and recent projects | `session_store`, `CaseStore`, XDG paths | persistence/migration/recent-list tests |
| R-031 | Clear recent projects safely | `maintenance.py`, `clear_recent_projects.sh`, UI action | dry-run/delete/symlink/active-instance tests |
| R-032 | Export project work product | JSON and Markdown endpoints | export and escaping tests |
| R-033 | Production release reproducibility | verification, manifests, archive scripts/process | canonical/ZIP/TAR evidence and attestation |
| R-034 | Maintainable, traceable engineering documentation | documentation suite, decision record, reconstruction blueprint | documentation validator, link checks, and archive checks |

## Traceability rules for future changes

Every new feature or defect correction should add:

1. A uniquely numbered requirement.
2. Source modules and public routes affected.
3. One or more deterministic tests.
4. A rendered interaction test if visible behavior changes.
5. Migration/compatibility notes if stored data changes.
6. Security/privacy review if data crosses a new boundary.
7. Release-note and documentation updates.

Do not mark a requirement “done” solely because a model prompt mentions it. Model-output requirements need local schema validation, normalization, display handling, failure recovery, and tests.
