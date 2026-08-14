# File-by-File Code Walkthrough

This catalog walks through the Patent Braker 5.2.0 application source and its primary release artifacts. Use the current `machine_readable/source_file_inventory.*` records for automation and `SHA256SUMS.txt` for repository-integrity hashes. Symbol line ranges are version-specific.

## Reading source safely

- Begin with `constants.py`, `config.py`, `schemas.py`, and `04_SYSTEM_ARCHITECTURE.md`.
- Follow state mutations through `web_server.py` → `jobs.py`/`ai_service.py` → `state.py` → `session_store.py`.
- Treat front-end IDs and route payloads as a coupled API; change both sides and add tests.
- Preserve the exact professional boundaries and security controls when refactoring.

## `LICENSE`

MIT license grant and disclaimer for the packaged software.


## `OpenAI_API_Key`

Published empty secret placeholder. Customer inserts one API key; file mode must be 0600.


## `PRIVACY.md`

Customer-facing privacy and local/provider data-handling summary.


## `README.md`

Product overview, install path, workflows, verification, and professional boundaries.


## `RELEASE_NOTES_5.2.0.md`

Release-specific changes, especially safe recent-project cleanup and verifier behavior.


## `SECURITY.md`

Security model, private vulnerability-reporting process, local deployment controls, and operator duties.


## `SHA256SUMS.txt`

Internal integrity manifest for immutable packaged regular files.


## `TECHNICAL_NOTES.md`

Architecture and engineering notes shipped with the application.


## `Usage_Instructions.md`

Primary customer installation and operating guide.


## `Usage_Instructions.txt`

Plain-text companion instructions.


## `VALIDATION_REPORT.txt`

Compatibility summary that directs maintainers to the current repository validation report and states external boundaries.


## `assets/patent_braker.svg`

Product icon used by shortcuts/branding.


## `clear_recent_projects.sh`

Safe CLI wrapper for owner-local project-history cleanup.


## `create_desktop_shortcut.sh`

Creates a desktop launcher for supported Linux environments.


## `install_patent_braker.sh`

Installer alias/entry for branded spelling.


## `install_patent_breaker.sh`

Compatibility installer alias for earlier spelling.


## `patent_braker/__init__.py`

Package version/export surface.


## `patent_braker/__main__.py`

`python -m patent_braker` entry point.


## `patent_braker/ai_service.py`

All OpenAI client creation, structured requests, status-aware parsing, mapping, candidate, strategy, prior-art, filing, and friendly error logic.


Important Python symbols:
- `_progress` (function, lines 69–71)
- `AIServiceError` (class, lines 74–75) — User-presentable failure from configuration, transport, API, or validation.
- `TerminalAIServiceError` (class, lines 78–79) — Failure that should not be retried through a compatibility path.
- `OutputLimitExceeded` (class, lines 82–91) — A completed provider call stopped because its combined reasoning/output budget ended.
- `OutputLimitExceeded.__init__` (function, lines 85–91)
- `StructuredOutputError` (class, lines 94–95) — The provider completed, but the returned object did not validate.
- `AIService` (class, lines 98–1473)
- `AIService.__init__` (function, lines 99–100)
- `AIService._client` (function, lines 102–118)
- `AIService.analyze_claim` (function, lines 123–244)
- `AIService._analyze_claim_staged` (function, lines 246–336)
- `AIService._map_atomic_segment` (function, lines 338–466)
- `AIService._analysis_from_generated` (function, lines 468–497)
- `AIService._normalize_analysis` (function, lines 499–504)
- `AIService._components_from_generated` (function, lines 507–535)
- `AIService._dedupe_components` (function, lines 538–546)
- `AIService._dedupe_strings` (function, lines 549–558)
- `AIService._evenly_limit_components` (function, lines 561–566)
- `AIService._atomic_segment_quality` (function, lines 569–595)
- `AIService._fallback_overview` (function, lines 598–613)
- `AIService._fallback_components` (function, lines 615–665)
- `AIService._infer_category` (function, lines 668–686)
- `AIService._fallback_function` (function, lines 689–700)
- `AIService.generate_workaround` (function, lines 705–759)
- `AIService._normalize_proposal` (function, lines 762–765)
- `AIService.explain_workaround` (function, lines 767–786)
- `AIService.generate_multi_workaround` (function, lines 788–898) — Generate and locally reconstruct one coordinated multi-lever candidate.
- `AIService.explain_multi_candidate` (function, lines 900–919)
- `AIService.build_strategic_intelligence` (function, lines 921–939)
- `AIService.discover_prior_art` (function, lines 941–979)
- `AIService.build_filing_package` (function, lines 981–1020)
- `AIService.test_connection` (function, lines 1022–1062)
- `AIService._structured_request` (function, lines 1067–1231)
- `AIService._close_client` (function, lines 1234–1242)
- `AIService._schema_name` (function, lines 1245–1247)
- `AIService._strict_json_schema` (function, lines 1250–1276)
- `AIService.normalize` (function, lines 1262–1273)
- `AIService._field` (function, lines 1279–1285)
- `AIService._check_response` (function, lines 1288–1309)
- `AIService._validate_text` (function, lines 1312–1328)
- `AIService._response_text` (function, lines 1331–1342)
- `AIService._extract_json_object` (function, lines 1345–1380)
- `AIService._supports_reasoning_controls` (function, lines 1383–1385)
- `AIService._is_control_unsupported` (function, lines 1388–1392)
- `AIService._is_schema_format_unsupported` (function, lines 1395–1410)
- `AIService._provider_token_cap` (function, lines 1413–1435)
- `AIService._is_terminal_api_error` (function, lines 1438–1446)
- `AIService._friendly_error` (function, lines 1448–1473)

## `patent_braker/application.py`

CLI processing, single-instance startup, loopback server lifecycle, browser opening, and shutdown.


Important Python symbols:
- `_parser` (function, lines 29–34)
- `_open_browser` (function, lines 37–55) — Open the authenticated local URL without invoking a shell.
- `shutil_which` (function, lines 58–61)
- `_health_ready` (function, lines 64–73)
- `_open_existing` (function, lines 76–111) — Open a verified running instance; reject and remove stale runtime metadata.
- `run` (function, lines 114–196)
- `request_stop` (function, lines 151–156)
- `delayed_open` (function, lines 162–167)

## `patent_braker/config.py`

XDG paths, settings validation/persistence, model validation, and API-key loading.


Important Python symbols:
- `ConfigurationError` (class, lines 16–17) — Raised when required local configuration is missing or invalid.
- `project_root` (function, lines 20–27)
- `key_file_path` (function, lines 30–31)
- `_xdg_base` (function, lines 34–36)
- `settings_directory` (function, lines 39–41)
- `data_directory` (function, lines 44–46)
- `log_directory` (function, lines 49–50)
- `sessions_directory` (function, lines 53–54)
- `AppSettings` (class, lines 58–78)
- `AppSettings.from_mapping` (function, lines 66–78)
- `_valid_model_name` (function, lines 84–86)
- `validate_model_name` (function, lines 89–95)
- `load_settings` (function, lines 101–112)
- `save_settings` (function, lines 115–118)
- `load_api_key` (function, lines 121–155)
- `api_key_status` (function, lines 158–163)

## `patent_braker/constants.py`

Product identity, version, limits, hosts, timing defaults, and legal notice.


## `patent_braker/html_render.py`

Deterministic candidate-claim reconstruction for display/export.


Important Python symbols:
- `candidate_claim_text` (function, lines 9–28) — Return a clean candidate claim and an alignment warning, if any.  The exact selected component is located with the same whitespace-tolerant alignment routine used for visual highlighting. This avoids replacing a similarly worded but different occurrence elsewhere in the claim.

## `patent_braker/jobs.py`

Bounded background job execution, progress, cancellation, expiry, public state, and cleanup.


Important Python symbols:
- `JobCancelled` (class, lines 17–18)
- `Job` (class, lines 22–102)
- `Job.report` (function, lines 45–56)
- `Job.public` (function, lines 58–102)
- `JobManager` (class, lines 110–268)
- `JobManager.__init__` (function, lines 111–115)
- `JobManager.submit` (function, lines 117–149)
- `JobManager._run` (function, lines 151–201)
- `JobManager._expire` (function, lines 203–217)
- `JobManager._notify_finish` (function, lines 219–230)
- `JobManager.get` (function, lines 232–234)
- `JobManager.cancel` (function, lines 236–255)
- `JobManager._prune_locked` (function, lines 257–265)
- `JobManager.shutdown` (function, lines 267–268)

## `patent_braker/logging_setup.py`

Private rotating operational logging configuration.


Important Python symbols:
- `configure_logging` (function, lines 11–26)

## `patent_braker/maintenance.py`

Recent-project discovery, deletion guardrails, active-instance refusal, and CLI.


Important Python symbols:
- `ClearProjectsResult` (class, lines 24–41) — Summary of a recent-project cleanup operation.
- `ClearProjectsResult.removed_count` (function, lines 32–33)
- `ClearProjectsResult.to_public` (function, lines 35–41)
- `_data_home` (function, lines 44–48)
- `project_data_directories` (function, lines 51–54)
- `session_directories` (function, lines 57–58)
- `_instance_is_running` (function, lines 61–82) — Return True when the application's advisory instance lock is held.
- `ensure_application_stopped` (function, lines 85–91)
- `_iter_session_files` (function, lines 94–106)
- `clear_recent_projects` (function, lines 109–155) — Remove only owner-local saved project JSON files.  Settings, API keys, logs, diagnostics, exports, runtime metadata, and every non-JSON entry are preserved. Symbolic links and non-regular entries are never followed or deleted.
- `_parser` (function, lines 158–172)
- `_confirm` (function, lines 175–184)
- `main` (function, lines 187–216)

## `patent_braker/patent_source.py`

HTTPS patent fetch, redirect/content limits, provider/generic parsing, complete claim reconstruction, metadata, and dependencies.


Important Python symbols:
- `PatentSourceError` (class, lines 59–60) — User-facing patent retrieval or parsing failure.
- `PatentClaim` (class, lines 64–79)
- `PatentClaim.is_independent` (function, lines 70–71)
- `PatentClaim.to_dict` (function, lines 73–79)
- `PatentDocument` (class, lines 83–101)
- `PatentDocument.to_dict` (function, lines 96–101)
- `_report` (function, lines 104–106)
- `_check_cancel` (function, lines 109–111)
- `fetch_patent_document` (function, lines 114–261) — Fetch one supported patent URL and reconstruct complete numbered claims.  Redirects are followed manually so every network hop must remain on the explicit Google Patents / Justia allowlist. This prevents an allowlisted page from silently redirecting the local reader to an unrelated host.
- `parse_patent_html` (function, lines 263–348)
- `_metadata` (function, lines 351–359)
- `_all_metadata` (function, lines 362–371)
- `_extract_abstract` (function, lines 374–392)
- `_extract_claims` (function, lines 395–452)
- `_candidate_claim_blocks` (function, lines 455–475)
- `_add_claim_candidate` (function, lines 478–485)
- `_claim_number` (function, lines 488–500)
- `_strip_claim_prefix` (function, lines 503–504)
- `_keep_longest` (function, lines 507–515)
- `_find_claims_section` (function, lines 518–544)
- `_section_block_text` (function, lines 547–560)
- `_split_numbered_claims` (function, lines 563–592)
- `flush` (function, lines 569–577)
- `_single_unnumbered_design_claim` (function, lines 595–604) — Recognize the one unnumbered claim used by many design patents.
- `_dependent_claim_numbers` (function, lines 607–615)

## `patent_braker/project_logic.py`

Component selection, exact edit alignment, candidate normalization/similarity, immutable record construction, and conflict-aware assembly.


Important Python symbols:
- `ProjectLogicError` (class, lines 30–31) — Raised when a candidate or assembly cannot be safely reconstructed.
- `utc_now` (function, lines 34–35)
- `new_id` (function, lines 38–39)
- `all_components` (function, lines 42–43)
- `component_lookup` (function, lines 46–47)
- `selected_components` (function, lines 50–67)
- `AlignedEdit` (class, lines 71–74)
- `_component_span` (function, lines 77–84)
- `_containing_exact_span` (function, lines 87–120) — Return an exact source occurrence that contains the selected spans.  Model output is never trusted as an offset.  A proposed ``removed_text`` may nevertheless include adjacent claim language that must change for grammar, antecedent basis, or a downstream reference.  It is accepted only when the string occurs verbatim in the current claim and fully contains the minimal selected-lever region.
- `_aligned_source_span` (function, lines 123–136)
- `normalize_multi_proposal` (function, lines 139–233) — Normalize untrusted model edits and reconstruct one clean candidate claim.  Component IDs remain the source of truth.  A valid exact ``removed_text`` may extend the minimal selected region when adjacent wording must change to preserve grammar, antecedent basis, or dependent references.  Paraphrased or non-containing source text is discarded and the minimal exact span is used instead.
- `candidate_similarity` (function, lines 236–246)
- `make_candidate_record` (function, lines 249–276)
- `CandidateSpanEdit` (class, lines 280–285)
- `_candidate_span_edits` (function, lines 288–320)
- `_connected_overlap_groups` (function, lines 323–339)
- `_apply_edits_to_region` (function, lines 342–353)
- `build_claim_assembly` (function, lines 356–472)
- `resolve_assembly_conflict` (function, lines 475–520)

## `patent_braker/prompts.py`

Exact internal prompt constructors; untrusted-data delimiters and operation instructions.


Important Python symbols:
- `_data` (function, lines 28–31) — Serialize untrusted source material as one bounded JSON value.
- `_atomic_target` (function, lines 34–38)
- `_component_rules` (function, lines 41–57)
- `claim_analysis_prompt` (function, lines 60–89) — Compact one-request map for a short claim.
- `claim_overview_broad_prompt` (function, lines 92–113) — Small overview and broad-map request used for medium and long claims.
- `atomic_segment_prompt` (function, lines 116–144) — Atomic map for one contiguous segment while retaining whole-claim context.
- `atomic_segment_refinement_prompt` (function, lines 147–174)
- `claim_analysis_refinement_prompt` (function, lines 177–197) — Compact full-map refinement retained for short claims only.
- `workaround_prompt` (function, lines 200–235)
- `workaround_refinement_prompt` (function, lines 238–261)
- `deep_explanation_prompt` (function, lines 264–287)
- `multi_workaround_prompt` (function, lines 291–356)
- `multi_explanation_prompt` (function, lines 359–377)
- `strategic_intelligence_prompt` (function, lines 380–395)
- `prior_art_prompt` (function, lines 398–426)
- `filing_package_prompt` (function, lines 429–461)

## `patent_braker/quality.py`

Mapping quality metrics and candidate similarity tokenization.


Important Python symbols:
- `AnalysisQuality` (class, lines 16–19)
- `word_count` (function, lines 22–23)
- `evaluate_analysis_quality` (function, lines 26–74)
- `proposal_similarity` (function, lines 77–92) — Return maximum token Jaccard similarity against prior replacement/mechanism text.
- `tokens` (function, lines 80–81)

## `patent_braker/schemas.py`

Pydantic domain, generated-output, project, evidence, assembly, and filing models plus validators.


Important Python symbols:
- `ClaimComponent` (class, lines 23–39)
- `ClaimComponent.strip_required_text` (function, lines 38–39)
- `GeneratedClaimComponent` (class, lines 41–82) — Concise provider-output shape used before data enters persistent sessions.  The intentionally small field bounds keep large claim maps from spending the entire response budget on repetitive prose. The full persistent :class:`ClaimComponent` remains backwards compatible with earlier sessions.
- `GeneratedClaimComponent.strip_generated_text` (function, lines 68–69)
- `GeneratedClaimComponent.to_component` (function, lines 71–82)
- `GeneratedAtomicMap` (class, lines 85–91) — Bounded atomic map for one claim or one contiguous claim segment.
- `GeneratedOverviewBroadMap` (class, lines 94–110) — Small overview and broad-map response, separated from the atomic map.
- `GeneratedOverviewBroadMap.strip_overview_text` (function, lines 109–110)
- `GeneratedClaimAnalysis` (class, lines 113–130) — Compact one-request shape used only for genuinely short claims.
- `GeneratedClaimAnalysis.strip_generated_overview_text` (function, lines 129–130)
- `ClaimAnalysis` (class, lines 133–165)
- `ClaimAnalysis.normalize_component_ids` (function, lines 149–153)
- `ClaimAnalysis.normalize_all_ids` (function, lines 155–165)
- `Tradeoff` (class, lines 168–173)
- `WorkaroundProposal` (class, lines 176–201)
- `WorkaroundProposal.strip_replacement_text` (function, lines 200–201)
- `DeepExplanation` (class, lines 204–218)
- `WorkaroundEdit` (class, lines 230–261) — One coordinated source-to-replacement edit in a multi-lever candidate.  ``component_ids`` may contain more than one ID when a single coordinated replacement intentionally addresses overlapping atomic and broad levers.
- `WorkaroundEdit.normalize_component_ids` (function, lines 248–256)
- `WorkaroundEdit.strip_edit_text` (function, lines 260–261)
- `MultiWorkaroundProposal` (class, lines 264–310) — A coordinated design-around that must cover every selected lever.
- `MultiWorkaroundProposal.normalize_target_ids` (function, lines 291–299)
- `MultiWorkaroundProposal.every_target_must_be_addressed` (function, lines 302–310)
- `CandidateRecord` (class, lines 313–331) — Immutable generated content plus mutable review metadata.
- `Workstream` (class, lines 334–358)
- `Workstream.normalize_workstream_ids` (function, lines 350–358)
- `ActivityEvent` (class, lines 361–372)
- `AssemblyConflictOption` (class, lines 375–380)
- `AssemblyConflict` (class, lines 383–394)
- `ClaimAssembly` (class, lines 397–409)
- `StrategicPatentAssessment` (class, lines 412–422)
- `CrossPatentPattern` (class, lines 425–431)
- `RecommendedWorkstream` (class, lines 434–442)
- `StrategicIntelligenceReport` (class, lines 445–459)
- `StrategicReportRecord` (class, lines 462–474)
- `PriorArtReference` (class, lines 477–491)
- `PriorArtReport` (class, lines 494–504)
- `PriorArtReportRecord` (class, lines 507–516)
- `FilingClaimDraft` (class, lines 519–525)
- `SupportMatrixRow` (class, lines 528–534)
- `FilingPackage` (class, lines 537–563)
- `FilingPackageRecord` (class, lines 566–576)

## `patent_braker/secure_io.py`

Private-directory creation and crash-resistant atomic text writes.


Important Python symbols:
- `ensure_private_directory` (function, lines 10–16)
- `atomic_write_text` (function, lines 19–65) — Atomically replace ``path`` and flush file contents before the rename.  A newly created parent is owner-private. An existing user-selected export folder is deliberately left unchanged; saving a file must never alter permissions on Downloads, Desktop, a shared folder, or another pre-existing directory.

## `patent_braker/session_store.py`

Safe project filename/path handling, bounded JSON read/write, migration entry points, and source URL filtering.


Important Python symbols:
- `_session_name` (function, lines 27–30)
- `session_path` (function, lines 33–34)
- `_safe_source_url` (function, lines 37–50)
- `_read_raw` (function, lines 53–68)
- `save_project_session` (function, lines 71–95) — Persist one already-validated project payload with an atomic owner-only write.
- `load_project_session` (function, lines 98–108) — Load a bounded JSON object without executing or importing untrusted content.
- `_bounded_legacy_payload` (function, lines 115–145)
- `save_session` (function, lines 148–156)
- `load_session` (function, lines 159–193) — Load a v1/v2/v3 project and expose the legacy four-value view.

## `patent_braker/state.py`

Canonical in-memory case model, offline demo, mutation methods, autosave, public/persisted representations, recent-project operations.


Important Python symbols:
- `_now` (function, lines 61–62)
- `CaseState` (class, lines 66–241)
- `CaseState.touch` (function, lines 99–100)
- `CaseState.selected_component` (function, lines 102–105)
- `CaseState.selected_components` (function, lines 107–110)
- `CaseState.proposal` (function, lines 112–120)
- `CaseState.workstream` (function, lines 122–126)
- `CaseState.candidate` (function, lines 128–132)
- `CaseState.assembly` (function, lines 134–138)
- `CaseState.to_public` (function, lines 140–203)
- `CaseState.to_persisted` (function, lines 205–241)
- `CaseStore` (class, lines 244–1267)
- `CaseStore.__init__` (function, lines 245–249)
- `CaseStore.create_from_patent` (function, lines 254–256)
- `CaseStore.create_manual` (function, lines 258–270)
- `CaseStore.create_from_session` (function, lines 272–310)
- `CaseStore.create_demo` (function, lines 312–477)
- `CaseStore.select_claim` (function, lines 482–510)
- `CaseStore.get` (function, lines 512–514)
- `CaseStore.require` (function, lines 516–521)
- `CaseStore.snapshot` (function, lines 523–525)
- `CaseStore.public` (function, lines 527–529)
- `CaseStore.set_job_id` (function, lines 531–550)
- `CaseStore.finish_job` (function, lines 552–560)
- `CaseStore.update_analysis` (function, lines 562–580)
- `CaseStore.add_proposal` (function, lines 585–602)
- `CaseStore.save_explanation` (function, lines 604–616)
- `CaseStore.create_workstream` (function, lines 621–642)
- `CaseStore._new_workstream` (function, lines 644–674)
- `CaseStore.update_workstream` (function, lines 676–716)
- `CaseStore.add_candidate` (function, lines 718–769)
- `CaseStore.update_candidate_review` (function, lines 771–799)
- `CaseStore.save_candidate_explanation` (function, lines 801–813)
- `CaseStore.create_assembly` (function, lines 818–838)
- `CaseStore.resolve_assembly` (function, lines 840–873)
- `CaseStore.accept_assembly` (function, lines 875–893)
- `CaseStore.add_strategic_report` (function, lines 898–937)
- `CaseStore.create_workstream_from_strategy` (function, lines 939–960)
- `CaseStore.add_prior_art_report` (function, lines 962–1001)
- `CaseStore.add_manual_prior_art_reference` (function, lines 1003–1029)
- `CaseStore.add_filing_package` (function, lines 1031–1077)
- `CaseStore._require_revision` (function, lines 1083–1088)
- `CaseStore.recent_sessions` (function, lines 1090–1130)
- `CaseStore.load_recent` (function, lines 1132–1143)
- `CaseStore.clear_recent_sessions` (function, lines 1145–1155) — Delete only persisted recent-project JSON files.  The running in-memory project remains available. This method deliberately does not remove settings, API keys, logs, diagnostics, exports, or other files in the owner-private data directory.
- `CaseStore._autosave` (function, lines 1157–1169)
- `CaseStore._put` (function, lines 1171–1177)
- `CaseStore._event` (function, lines 1179–1204)
- `CaseStore._migrate_legacy_proposals` (function, lines 1206–1263)
- `CaseStore._new_id` (function, lines 1266–1267)
- `_claim_number_as_int` (function, lines 1274–1276)
- `_safe_int` (function, lines 1279–1286)
- `_safe_timestamp` (function, lines 1289–1290)
- `_validate_optional` (function, lines 1293–1299)
- `_model_mapping` (function, lines 1302–1314)
- `_keyed_model_mapping` (function, lines 1317–1336) — Load a model mapping whose values do not carry their storage key.  Explanation records are intentionally keyed by a stable composite identifier (for example ``candidate_id:segment``) rather than by a model-level ``id`` field.  Preserve and sanitize that persisted key instead of requiring the value model to manufacture one.
- `_model_list` (function, lines 1339–1350)
- `_load_legacy_proposals` (function, lines 1353–1373)
- `_patent_from_mapping` (function, lines 1376–1408)
- `_demo_component` (function, lines 1415–1426)
- `_demo_legacy_proposal` (function, lines 1429–1454)
- `_demo_multi_proposal_timing` (function, lines 1457–1489)
- `_demo_multi_proposal_acoustic` (function, lines 1492–1530)
- `_apply_demo_edits` (function, lines 1533–1539)
- `_demo_filing_package` (function, lines 1542–1570)

## `patent_braker/text_utils.py`

Claim normalization/validation, exact component alignment, patent URL normalization, word counts, and contiguous segment splitting.


Important Python symbols:
- `ComponentSpan` (class, lines 17–20)
- `clean_claim_text` (function, lines 23–25)
- `validate_claim_text` (function, lines 28–39) — Normalize and validate one complete claim before an API request.
- `_collapsed_with_mapping` (function, lines 42–56)
- `find_component_spans` (function, lines 59–119) — Find non-overlapping component text in the original claim, tolerating whitespace changes.
- `order_components_by_claim` (function, lines 122–140) — Return components in textual claim order and rewrite their IDs sequentially.  Structured model output normally follows the requested order, but this local normalization guarantees that yellow badges always count from left to right even when the model drifts. Unmatched components remain at the end in their original relative order.
- `normalize_patent_url` (function, lines 143–181)
- `claim_number_hint` (function, lines 184–186)
- `claim_word_count` (function, lines 192–195) — Count whitespace-delimited claim words for request planning.
- `split_claim_for_atomic_analysis` (function, lines 198–280) — Split one normalized claim into bounded, contiguous analysis segments.  Patent claims are normally punctuated with semicolons and clause-introducing words such as ``wherein``. The splitter prefers those boundaries, then commas, and only falls back to a whitespace boundary when a claim contains an unusually long unpunctuated clause. No text is dropped or rewritten.

## `patent_braker/verify.py`

Package/runtime/manifest/parser/local-service/UI/diagnostic verification implementation.


Important Python symbols:
- `_duration` (function, lines 83–88)
- `_version` (function, lines 91–95)
- `_requirements` (function, lines 98–108)
- `_runtime_artifact_path` (function, lines 122–123)
- `_manifest_failures` (function, lines 126–170)
- `_private_mode` (function, lines 173–178)
- `_safe_command` (function, lines 181–193)
- `_write_diagnostics` (function, lines 196–223)
- `_check_release_tree` (function, lines 226–263) — Validate required release content without penalizing normal deployment files.  A target installation legitimately contains ``.venv`` and may contain Python caches. The customer-facing verifier therefore ignores those runtime artifacts. Release packaging uses ``strict_packaging=True`` after cleaning the source tree, which rejects them along with build and egg-info metadata.
- `_parser_smoke` (function, lines 266–328)
- `_request_json` (function, lines 331–336)
- `_local_service_smoke` (function, lines 339–459)
- `_ui_contract` (function, lines 462–510)
- `verify` (function, lines 513–663)
- `main` (function, lines 666–672)

## `patent_braker/web/app.css`

Complete visual system, responsive layouts, component states, accessibility focus, and reduced motion.


## `patent_braker/web/app.js`

All browser-side rendering, navigation, forms, API client, jobs, dialogs, workstreams, history, assembly, intelligence, evidence, filing, and settings.


Front-end functions (source line):
- `node` — line 29
- `button` — line 51
- `isPlainRecord` — line 60
- `externalLink` — line 66
- `icon` — line 70
- `values` — line 79
- `asArray` — line 83
- `formatDate` — line 87
- `formatDuration` — line 94
- `truncate` — line 105
- `slugLabel` — line 110
- `api` — line 114
- `toast` — line 148
- `guard` — line 157
- `closeModal` — line 162
- `modalFocusables` — line 171
- `openModal` — line 176
- `field` — line 203
- `textInput` — line 207
- `textArea` — line 211
- `selectInput` — line 215
- `emptyState` — line 219
- `bulletList` — line 226
- `definitionRows` — line 231
- `statusBadge` — line 235
- `brand` — line 240
- `topHeader` — line 247
- `activeJobCount` — line 261
- `progressCard` — line 265
- `renderJobsDrawer` — line 293
- `cancelJob` — line 305
- `trackJob` — line 312
- `pollJob` — line 328
- `goHome` — line 361
- `refreshCase` — line 372
- `openCase` — line 384
- `allComponents` — line 395
- `componentById` — line 400
- `render` — line 404
- `renderHome` — line 414
- `renderHomeModes` — line 437
- `renderHomeComposer` — line 449
- `renderManualComposer` — line 464
- `renderStrategicComposer` — line 474
- `renderWorkflow` — line 493
- `recentCard` — line 502
- `renderRecentProjects` — line 510
- `openClearRecentProjects` — line 521
- `startPatent` — line 554
- `startManual` — line 563
- `startDemo` — line 572
- `openRecent` — line 579
- `startStrategic` — line 586
- `renderProject` — line 605
- `projectNavItem` — line 622
- `renderProjectNav` — line 628
- `renderProjectView` — line 641
- `renderProjectFooter` — line 651
- `renderClaimChooser` — line 661
- `selectClaim` — line 684
- `sectionHeading` — line 693
- `renderClaimMap` — line 700
- `renderLeverSearch` — line 733
- `renderInteractiveClaim` — line 746
- `renderLeverCard` — line 771
- `toggleLever` — line 784
- `renderSelectionTray` — line 790
- `startAnalysis` — line 804
- `openWorkstreamModal` — line 811
- `renderWorkstreams` — line 923
- `renderWorkstreamCard` — line 931
- `renderCandidateMiniCard` — line 947
- `generateCandidate` — line 956
- `openCandidate` — line 964
- `candidateTabs` — line 1005
- `renderCandidateTab` — line 1010
- `analysisCard` — line 1042
- `renderCandidateCompare` — line 1046
- `alignEdits` — line 1068
- `updateCandidate` — line 1082
- `explainCandidate` — line 1090
- `openExplanation` — line 1098
- `copyText` — line 1115
- `renderHistory` — line 1120
- `renderHistoryCandidate` — line 1139
- `renderAssembly` — line 1148
- `renderAssemblyCandidateChoice` — line 1162
- `openAssemblyModal` — line 1170
- `renderAssemblyCard` — line 1182
- `openAssemblyConflicts` — line 1192
- `openCustomConflict` — line 1207
- `resolveConflict` — line 1212
- `acceptAssembly` — line 1221
- `renderIntelligence` — line 1228
- `openStrategicModal` — line 1236
- `renderStrategicReport` — line 1247
- `openStrategyWorkstream` — line 1307
- `renderPriorArt` — line 1319
- `openPriorArtModal` — line 1327
- `startPriorArt` — line 1343
- `renderPriorArtReport` — line 1350
- `renderReferenceCard` — line 1360
- `openManualReference` — line 1371
- `renderFiling` — line 1391
- `openFilingBuildModal` — line 1401
- `startFiling` — line 1415
- `renderFilingPackage` — line 1422
- `renderDraftClaim` — line 1454
- `renderSupportTable` — line 1458
- `openSettings` — line 1462
- `testConnection` — line 1477
- `boot` — line 1485

## `patent_braker/web/index.html`

Minimal authenticated SPA shell and accessibility landmarks.


## `patent_braker/web_server.py`

Loopback HTTP server, auth/CSRF/Host/security headers, route dispatch, job orchestration, exports, and asset serving.


Important Python symbols:
- `_markdown_safe` (function, lines 48–61) — Neutralize Markdown/HTML control characters in exported untrusted text.
- `LocalAppContext` (class, lines 64–91)
- `LocalAppContext.__init__` (function, lines 65–77)
- `LocalAppContext.public_status` (function, lines 79–91)
- `PatentBrakerHTTPServer` (class, lines 94–101)
- `PatentBrakerHTTPServer.__init__` (function, lines 98–101)
- `make_handler` (function, lines 104–1332)
- `Handler` (class, lines 105–1330)
- `log_message` (function, lines 109–111)
- `do_GET` (function, lines 113–155)
- `do_POST` (function, lines 157–212)
- `_start_patent_load` (function, lines 214–235)
- `task` (function, lines 217–226)
- `_case_action` (function, lines 237–344)
- `_integer_list` (function, lines 347–360)
- `_string_list` (function, lines 363–377)
- `_case_job_hooks` (function, lines 379–395) — Register and reliably clear case/workstream job pointers.  Creation runs synchronously before a worker can start. Completion is idempotent and runs for success, failure, cancellation, and timeout.
- `on_created` (function, lines 386–387)
- `on_finish` (function, lines 389–393)
- `_submit_analysis` (function, lines 397–441)
- `task` (function, lines 406–419)
- `_submit_workaround` (function, lines 443–476)
- `task` (function, lines 454–466)
- `_submit_explanation` (function, lines 478–517)
- `task` (function, lines 495–507)
- `_start_strategic_intelligence` (function, lines 519–604)
- `task` (function, lines 538–595)
- `patent_progress` (function, lines 547–553)
- `ai_progress` (function, lines 568–569)
- `_submit_multi_workaround` (function, lines 606–675)
- `task` (function, lines 635–665)
- `_submit_multi_explanation` (function, lines 677–707)
- `task` (function, lines 689–697)
- `_submit_prior_art` (function, lines 709–766)
- `task` (function, lines 730–755)
- `_submit_filing_package` (function, lines 768–846)
- `task` (function, lines 814–836)
- `_start_connection_test` (function, lines 848–865)
- `task` (function, lines 851–856)
- `_update_settings` (function, lines 867–894)
- `bounded_integer` (function, lines 873–877)
- `_export_json` (function, lines 896–909)
- `_export_markdown` (function, lines 911–1210)
- `_bootstrap` (function, lines 1212–1227)
- `_authenticated` (function, lines 1229–1237)
- `_valid_host` (function, lines 1239–1247)
- `_read_json` (function, lines 1249–1266)
- `_serve_index` (function, lines 1268–1276)
- `_serve_asset` (function, lines 1278–1289)
- `_json` (function, lines 1291–1293)
- `_error` (function, lines 1295–1296)
- `_bytes` (function, lines 1298–1317)
- `_security_headers` (function, lines 1319–1330)
- `create_server` (function, lines 1335–1340)

## `pyproject.toml`

Build metadata, exact runtime dependency list, package data, console scripts, and test markers.


## `requirements-dev.txt`

Development/test dependency pins.


## `requirements.txt`

Exact runtime dependency pins.


## `run_patent_braker.sh`

Primary Ubuntu launcher, repair/version/clear modes, prerequisites, virtual environment, and startup progress.


## `run_patent_breaker.sh`

Compatibility launcher alias for the earlier spelling.


## `sample_claim.txt`

Synthetic non-confidential claim used for acceptance testing.


## `tests/conftest.py`

Shared pytest configuration and visual-test setup.


## `tests/helpers.py`

Test fixtures, fake responses, temporary paths, and helper builders.


## `tests/test_ai_service.py`

Structured response, retry, recovery, mapping, proposal, strategy/evidence/filing AI behavior.


## `tests/test_application.py`

Launcher/application lifecycle and compatibility behavior.


## `tests/test_jobs_quality_render.py`

Job manager, quality scoring, similarity, and deterministic rendering tests.


## `tests/test_maintenance.py`

Recent-project cleanup safety/idempotency/lock/symlink tests.


## `tests/test_patent_source.py`

Patent URL/fetch/parser/claim reconstruction tests.


## `tests/test_production_workflows.py`

End-to-end domain workflows, histories, assembly, strategy, evidence, filing, and migrations.


## `tests/test_release_ui_contract.py`

Static UI/security/release/dependency/launcher contract checks.


## `tests/test_state_session.py`

Case state, persistence, autosave, migrations, limits, stale results, and round trips.


## `tests/test_text_config.py`

Text normalization, segmentation, URL, settings, model, and key validation tests.


## `tests/test_visual_ui.py`

Actual rendered Chromium viewport, scale, focus, dialog, workflow, and regression checks.


## `tests/test_web_server.py`

Local auth, CSRF, Host, routes, assets, body bounds, settings, demo/export, and recent cleanup API tests.


## `verify_installation.sh`

Shell entry point for deterministic/UI/API/all/diagnostic verification.
