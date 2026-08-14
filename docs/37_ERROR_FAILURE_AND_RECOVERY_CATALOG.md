# Error, Failure, and Recovery Catalog

## User-visible failure philosophy

Errors should identify the failed boundary, state what was preserved, and provide one safe next action. Raw API keys, claims, request headers, provider bodies, and stack traces should not be shown in ordinary UI messages.

## Major categories

| Category | Typical symptom | Preserved state | Primary recovery |
|---|---|---|---|
| Configuration | Missing/invalid API key or model | Local projects remain | Correct file/setting and retry verification |
| Ubuntu/runtime | Dependency or virtual-environment failure | Owner-local data remains | Run repair; inspect stage output |
| Local auth/security | Invalid bootstrap, cookie, CSRF, or Host | No mutation performed | Relaunch through printed URL; avoid proxying |
| Patent source | Timeout, blocked page, unsupported host, no claims | Existing project unaffected | Retry or paste complete claim manually |
| Provider auth/quota/model | Authentication, permission, billing, rate limit | Existing project/history retained | Correct account/model/limits; retry |
| Structured output | Incomplete, refusal, malformed JSON, schema failure | Valid earlier result retained where possible | Adaptive retry/staged path or retry later |
| Quality/alignment | Component/edit not found or targets not addressed | Candidate not committed | Corrective regeneration or user review |
| Job lifecycle | Canceled/timed out/stale | Late result discarded | Retry as a new job |
| Workstream/state | Missing/invalid ID, changed claim, duplicate submission | Canonical project protected | Refresh and use returned IDs |
| Assembly | Overlap/conflict/unresolved | Original and candidates retained | Explicitly resolve every conflict |
| Persistence | Oversized/corrupt/unsafe project file | Other projects retained | Restore backup; inspect safe error |
| Maintenance | Active app, symlink/special file, unsafe target | Files left untouched | Stop app or manually inspect |
| Export | Browser/filesystem failure | Project remains stored | Retry/export another destination |

## Recovery decision tree

1. Confirm the version and correct extracted folder.
2. Protect project data with a backup before repair/deletion.
3. Test offline demo/local verifier.
4. Test API boundary separately.
5. Use manual claim fallback to isolate patent-site behavior.
6. Reproduce with the synthetic sample.
7. Run privacy-filtered diagnostics.
8. Repair `.venv` only after the preceding checks.
9. Escalate with the checklist in `33_SUPPORT_ESCALATION_CHECKLIST.md`.

## Literal exception inventory

The following strings were statically extracted from explicit `raise` calls in the 5.2.0 Python source. Dynamic provider translations and HTTP wrapper messages may not appear here.

| Source | Line | Exception | Literal/template |
|---|---:|---|---|
| `patent_braker/ai_service.py` | 898 | `AIServiceError` | Candidate generation ended without a validated result. |
| `patent_braker/ai_service.py` | 1380 | `AIServiceError` | The model response contained an incomplete JSON object. |
| `patent_braker/ai_service.py` | 480 | `StructuredOutputError` | The compact response contained no atomic phrases aligned to the exact claim. |
| `patent_braker/ai_service.py` | 928 | `AIServiceError` | Load at least one patent before strategic analysis. |
| `patent_braker/ai_service.py` | 951 | `AIServiceError` | Prior-art depth must be quick, standard, or deep. |
| `patent_braker/ai_service.py` | 1295 | `TerminalAIServiceError` | f'OpenAI returned an incomplete response ({reason}). Retry once; if it repeats, run ./verify_installation.sh --api.' |
| `patent_braker/ai_service.py` | 1299 | `TerminalAIServiceError` | f'OpenAI reported the request as {status}. Retry once; if it repeats, run ./verify_installation.sh --api.' |
| `patent_braker/ai_service.py` | 1358 | `AIServiceError` | The model response did not contain a JSON object. |
| `patent_braker/ai_service.py` | 106 | `AIServiceError` | The OpenAI Python package is not installed. Run run_patent_braker.sh again. |
| `patent_braker/ai_service.py` | 115 | `AIServiceError` | f'The OpenAI client could not initialize ({exc.__class__.__name__}). Run ./verify_installation.sh --api; if needed, run ./run_patent_braker.sh --repair.' |
| `patent_braker/ai_service.py` | 374 | `StructuredOutputError` | The section response contained no exact phrases that align to the claim. |
| `patent_braker/ai_service.py` | 754 | `AIServiceError` | f'OpenAI returned an insufficiently distinct candidate twice: {detail}. Select Generate another workaround to make a fresh bounded attempt.' |
| `patent_braker/ai_service.py` | 885 | `AIServiceError` | OpenAI returned an insufficiently distinct coordinated candidate twice. Generate again or change the workstream objective/constraints. |
| `patent_braker/ai_service.py` | 1316 | `StructuredOutputError` | The model completed but did not return one complete JSON object. Patent Braker will use a staged or local recovery path when available. |
| `patent_braker/ai_service.py` | 1307 | `TerminalAIServiceError` | OpenAI declined this request. Revise the input or configured model and try again. |
| `patent_braker/ai_service.py` | 1326 | `StructuredOutputError` | The model completed but its structured object did not match the required fields. Patent Braker will use a staged or local recovery path when available. |
| `patent_braker/application.py` | 81 | `ValueError` | runtime metadata is oversized |
| `patent_braker/application.py` | 93 | `ValueError` | runtime URL is invalid |
| `patent_braker/config.py` | 92 | `ConfigurationError` | Enter only an OpenAI model name, such as gpt-5.5. Do not paste an API key, claim text, or spaces into the model field. |
| `patent_braker/config.py` | 124 | `ConfigurationError` | f'The API key file does not exist: {target}\nCreate it and paste exactly one OpenAI API key with no label or quotes.' |
| `patent_braker/config.py` | 137 | `ConfigurationError` | f'The API key file is empty: {target}\nPaste exactly the OpenAI API key into that file, then restart or test again.' |
| `patent_braker/config.py` | 142 | `ConfigurationError` | OpenAI_API_Key must contain exactly one API key and no spaces, labels, equals sign, or extra lines. |
| `patent_braker/config.py` | 146 | `ConfigurationError` | The value in OpenAI_API_Key does not look like an OpenAI API key. Paste the complete value beginning with sk-. |
| `patent_braker/config.py` | 150 | `ConfigurationError` | The value in OpenAI_API_Key is too short to be a valid API key. |
| `patent_braker/config.py` | 130 | `ConfigurationError` | OpenAI_API_Key is unexpectedly large. It must contain only one API key. |
| `patent_braker/config.py` | 133 | `ConfigurationError` | f'The API key file could not be read: {exc}' |
| `patent_braker/jobs.py` | 48 | `JobCancelled` | Canceled by the user. |
| `patent_braker/maintenance.py` | 68 | `ValueError` | f'Unsafe instance-lock path: {lock_path}' |
| `patent_braker/maintenance.py` | 96 | `ValueError` | f'Refusing to use a symbolic-link sessions directory: {directory}' |
| `patent_braker/maintenance.py` | 100 | `ValueError` | f'The sessions path is not a directory: {directory}' |
| `patent_braker/maintenance.py` | 125 | `ValueError` | Explicit session directories may be used only by the already-running local service. |
| `patent_braker/maintenance.py` | 88 | `RuntimeError` | Patent Braker is currently running. Close the browser application and stop its launching Terminal before clearing recent projects. |
| `patent_braker/patent_source.py` | 111 | `PatentSourceError` | Patent loading was canceled. No request continues in the background. |
| `patent_braker/patent_source.py` | 270 | `PatentSourceError` | The patent provider returned an empty page. |
| `patent_braker/patent_source.py` | 303 | `PatentSourceError` | No complete numbered claims could be reconstructed from this page. The provider may have changed its layout or returned an interstitial page. Open the source page normally and use Paste claim text instead. |
| `patent_braker/patent_source.py` | 308 | `PatentSourceError` | The page produced more than 500 claim records and was rejected as malformed. |
| `patent_braker/patent_source.py` | 322 | `PatentSourceError` | The page contained numbered fragments but no complete patent claim text. |
| `patent_braker/patent_source.py` | 317 | `PatentSourceError` | f'Claim {claim.number} exceeds the {MAX_CLAIM_CHARACTERS:,}-character claim safety limit.' |
| `patent_braker/patent_source.py` | 233 | `PatentSourceError` | The patent provider exceeded the redirect safety limit. |
| `patent_braker/patent_source.py` | 237 | `PatentSourceError` | f'The patent page did not finish within {timeout_seconds} seconds. Check the connection, VPN, or provider availability, then retry.' |
| `patent_braker/patent_source.py` | 241 | `PatentSourceError` | f'The patent page could not be reached ({exc.__class__.__name__}). Check DNS, firewall, proxy, or VPN settings, then retry.' |
| `patent_braker/patent_source.py` | 183 | `PatentSourceError` | The patent provider redirected to an unsupported host, so the response was blocked. |
| `patent_braker/patent_source.py` | 192 | `PatentSourceError` | f'The patent provider returned HTTP {response.status_code}.' |
| `patent_braker/patent_source.py` | 194 | `PatentSourceError` | f'The patent provider returned unsupported redirect status HTTP {response.status_code}.' |
| `patent_braker/patent_source.py` | 198 | `PatentSourceError` | f"The URL returned {content_type.split(';', 1)[0] or 'a non-HTML file'}, not a patent web page." |
| `patent_braker/patent_source.py` | 203 | `PatentSourceError` | The patent page is larger than the 16 MB safety limit. |
| `patent_braker/patent_source.py` | 162 | `PatentSourceError` | The patent provider returned a redirect without a destination. |
| `patent_braker/patent_source.py` | 170 | `PatentSourceError` | The patent provider exceeded the five-redirect safety limit. |
| `patent_braker/patent_source.py` | 188 | `PatentSourceError` | f'The patent provider returned HTTP {response.status_code} and did not allow the automated reader. Open the source page in your normal browser, then use Paste claim text instead.' |
| `patent_braker/patent_source.py` | 212 | `PatentSourceError` | The patent page exceeded the 16 MB safety limit while downloading. |
| `patent_braker/patent_source.py` | 166 | `PatentSourceError` | The patent provider redirected to an unsupported host or page, so the response was blocked. |
| `patent_braker/project_logic.py` | 64 | `ProjectLogicError` | Select at least one atomic or broad design lever. |
| `patent_braker/project_logic.py` | 66 | `ProjectLogicError` | A workstream may contain at most 40 design levers. |
| `patent_braker/project_logic.py` | 80 | `ProjectLogicError` | f'The exact wording for design lever {component.id} could not be aligned to the current claim. Remap the claim before generating another candidate.' |
| `patent_braker/project_logic.py` | 157 | `ProjectLogicError` | The candidate did not preserve the exact selected-lever set. |
| `patent_braker/project_logic.py` | 365 | `ProjectLogicError` | Select at least one candidate to assemble. |
| `patent_braker/project_logic.py` | 368 | `ProjectLogicError` | The same candidate cannot be added to an assembly twice. |
| `patent_braker/project_logic.py` | 488 | `ProjectLogicError` | That assembly conflict no longer exists. |
| `patent_braker/project_logic.py` | 60 | `ProjectLogicError` | f'Design lever {component_id} no longer exists in this claim map.' |
| `patent_braker/project_logic.py` | 167 | `ProjectLogicError` | A candidate edit did not identify any selected design lever. |
| `patent_braker/project_logic.py` | 170 | `ProjectLogicError` | f'A candidate edit referenced unselected design levers: {unknown}' |
| `patent_braker/project_logic.py` | 189 | `ProjectLogicError` | A candidate edit returned an empty replacement. |
| `patent_braker/project_logic.py` | 191 | `ProjectLogicError` | A candidate edit did not materially change the selected claim language. |
| `patent_braker/project_logic.py` | 222 | `ProjectLogicError` | The generated edits overlap each other. Patent Braker rejected the candidate instead of applying an ambiguous claim reconstruction. |
| `patent_braker/project_logic.py` | 304 | `ProjectLogicError` | f'Candidate {candidate.id} no longer has an exact source-span record and cannot be assembled safely.' |
| `patent_braker/project_logic.py` | 319 | `ProjectLogicError` | f'Candidate {candidate.id} contains internally overlapping edits.' |
| `patent_braker/project_logic.py` | 444 | `ProjectLogicError` | Internal assembly regions overlap after conflict grouping. |
| `patent_braker/project_logic.py` | 491 | `ProjectLogicError` | Choose one of the candidate options shown for this conflict. |
| `patent_braker/project_logic.py` | 296 | `ProjectLogicError` | f'Candidate {candidate.id} has incomplete component provenance and cannot be assembled safely.' |
| `patent_braker/project_logic.py` | 498 | `ProjectLogicError` | Enter the exact claim wording to use for the custom resolution. |
| `patent_braker/project_logic.py` | 500 | `ProjectLogicError` | The custom conflict resolution is unexpectedly long. |
| `patent_braker/project_logic.py` | 509 | `ProjectLogicError` | Conflict resolution must be candidate, custom, or original. |
| `patent_braker/schemas.py` | 306 | `ValueError` | f'Every selected design lever must be addressed; missing IDs: {missing}' |
| `patent_braker/schemas.py` | 309 | `ValueError` | f'Edits may not target unselected design levers: {extras}' |
| `patent_braker/schemas.py` | 253 | `ValueError` | Component IDs must be positive integers. |
| `patent_braker/schemas.py` | 296 | `ValueError` | Targeted component IDs must be positive integers. |
| `patent_braker/schemas.py` | 355 | `ValueError` | Selected component IDs must be positive integers. |
| `patent_braker/secure_io.py` | 30 | `NotADirectoryError` | f'The parent path is not a directory: {parent}' |
| `patent_braker/session_store.py` | 67 | `ValueError` | Unsupported Patent Braker project format. |
| `patent_braker/session_store.py` | 81 | `ValueError` | The project payload must be a JSON object. |
| `patent_braker/session_store.py` | 90 | `ValueError` | f'The project is {size / 1000000:.1f} MB and exceeds the {MAX_SESSION_BYTES / 1000000:.1f} MB safety limit. Archive or export older work before continuing.' |
| `patent_braker/session_store.py` | 104 | `ValueError` | The project contains invalid or oversized claim text. |
| `patent_braker/session_store.py` | 58 | `ValueError` | The selected project must be a regular file; symbolic links and special files are not accepted. |
| `patent_braker/session_store.py` | 60 | `ValueError` | The selected project exceeds the supported size limit. |
| `patent_braker/session_store.py` | 63 | `ValueError` | f'The project could not be read: {exc}' |
| `patent_braker/session_store.py` | 65 | `ValueError` | f'The project is not valid JSON: {exc}' |
| `patent_braker/session_store.py` | 172 | `ValueError` | The project contains an invalid claim analysis. |
| `patent_braker/state.py` | 104 | `ValueError` | The claim map is not ready yet. |
| `patent_braker/state.py` | 109 | `ValueError` | The claim map is not ready yet. |
| `patent_braker/state.py` | 115 | `ValueError` | No saved candidate exists for this design lever. |
| `patent_braker/state.py` | 119 | `ValueError` | The requested candidate number is outside the saved history. |
| `patent_braker/state.py` | 125 | `ValueError` | That design workstream no longer exists. |
| `patent_braker/state.py` | 131 | `ValueError` | That candidate no longer exists in this project history. |
| `patent_braker/state.py` | 137 | `ValueError` | That claim assembly no longer exists. |
| `patent_braker/state.py` | 653 | `ValueError` | f'A project may contain at most {MAX_WORKSTREAMS} workstreams.' |
| `patent_braker/state.py` | 1085 | `ValueError` | The selected claim changed while this operation was running. Patent Braker discarded the late result; start the action again on the current claim. |
| `patent_braker/state.py` | 1135 | `ValueError` | Invalid saved-project filename. |
| `patent_braker/state.py` | 1142 | `ValueError` | That saved project is not a regular file and cannot be opened. |
| `patent_braker/state.py` | 1299 | `ValueError` | f'The saved project contains invalid {model.__name__} data.' |
| `patent_braker/state.py` | 486 | `ValueError` | This case does not contain a fetched patent document. |
| `patent_braker/state.py` | 489 | `ValueError` | That claim number was not reconstructed from the patent page. |
| `patent_braker/state.py` | 520 | `ValueError` | This Patent Braker project is no longer available. Return home and reopen the patent or saved project. |
| `patent_braker/state.py` | 735 | `ValueError` | f'A project may contain at most {MAX_CANDIDATES} candidates.' |
| `patent_braker/state.py` | 822 | `ValueError` | f'A project may contain at most {MAX_ASSEMBLIES} assemblies.' |
| `patent_braker/state.py` | 826 | `ValueError` | Only accepted candidates can be assembled. Review and accept each selected candidate first. |
| `patent_braker/state.py` | 880 | `ValueError` | Resolve every overlapping candidate conflict before accepting this assembly. |
| `patent_braker/state.py` | 914 | `ValueError` | f'A project may contain at most {MAX_REPORTS} strategic reports.' |
| `patent_braker/state.py` | 950 | `ValueError` | That strategic report no longer exists. |
| `patent_braker/state.py` | 952 | `ValueError` | That recommended workstream is outside the report. |
| `patent_braker/state.py` | 977 | `ValueError` | f'A project may contain at most {MAX_REPORTS} prior-art reports.' |
| `patent_braker/state.py` | 979 | `ValueError` | Prior-art basis must be original_claim, assembly, or custom. |
| `patent_braker/state.py` | 1013 | `ValueError` | That prior-art report no longer exists. |
| `patent_braker/state.py` | 1016 | `ValueError` | That source URL already exists in this prior-art report. |
| `patent_braker/state.py` | 1018 | `ValueError` | This prior-art report has reached its 100-reference limit. |
| `patent_braker/state.py` | 1046 | `ValueError` | f'A project may contain at most {MAX_FILING_VERSIONS} filing-package versions.' |
| `patent_braker/state.py` | 1049 | `ValueError` | Accept the assembled claim before building a filing-readiness package. |
| `patent_braker/state.py` | 1054 | `ValueError` | The parent filing-package version no longer exists. |
| `patent_braker/state.py` | 1140 | `ValueError` | That saved project is no longer available. |
| `patent_braker/state.py` | 694 | `ValueError` | Workstream name cannot be empty. |
| `patent_braker/state.py` | 704 | `ValueError` | Unsupported workstream status. |
| `patent_braker/state.py` | 784 | `ValueError` | Candidate status must be review, accepted, or rejected. |
| `patent_braker/state.py` | 1052 | `ValueError` | One selected prior-art report no longer exists. |
| `patent_braker/text_utils.py` | 33 | `ValueError` | Paste or select one complete patent claim before continuing. |
| `patent_braker/text_utils.py` | 35 | `ValueError` | f'The selected text is {len(cleaned):,} characters, which is too large to be one claim. Select only the complete numbered claim, not the full patent document.' |
| `patent_braker/text_utils.py` | 146 | `ValueError` | The patent URL is unexpectedly long. Paste a normal Google Patents or Justia patent URL. |
| `patent_braker/text_utils.py` | 148 | `ValueError` | Paste a Google Patents or Justia patent URL. |
| `patent_braker/text_utils.py` | 156 | `ValueError` | Patent URLs containing embedded usernames or passwords are not accepted. |
| `patent_braker/text_utils.py` | 162 | `ValueError` | Only standard HTTP/HTTPS ports are accepted for patent pages. |
| `patent_braker/text_utils.py` | 169 | `ValueError` | Only Google Patents and Justia patent pages are accepted. Examples: https://patents.google.com/patent/US... or https://patents.justia.com/patent/... |
| `patent_braker/text_utils.py` | 174 | `ValueError` | The patent URL must use http or https. |
| `patent_braker/text_utils.py` | 160 | `ValueError` | The patent URL contains an invalid network port. |
| `patent_braker/verify.py` | 106 | `ValueError` | f'requirements.txt is not exactly pinned: {raw!r}' |
| `patent_braker/verify.py` | 335 | `ValueError` | Local API did not return a JSON object. |
| `patent_braker/web_server.py` | 349 | `ValueError` | f'{name} must be a list.' |
| `patent_braker/web_server.py` | 357 | `ValueError` | f'Select at least one item for {name}.' |
| `patent_braker/web_server.py` | 359 | `ValueError` | f'{name} may contain at most {maximum} items.' |
| `patent_braker/web_server.py` | 365 | `ValueError` | f'{name} must be a list.' |
| `patent_braker/web_server.py` | 374 | `ValueError` | f'Provide at least one item for {name}.' |
| `patent_braker/web_server.py` | 376 | `ValueError` | f'{name} may contain at most {maximum} items.' |
| `patent_braker/web_server.py` | 399 | `ValueError` | Select one complete numbered claim before analysis. |
| `patent_braker/web_server.py` | 447 | `ValueError` | The claim map is not ready yet. |
| `patent_braker/web_server.py` | 483 | `ValueError` | Explanation subject must be removed, inserted, or combined. |
| `patent_braker/web_server.py` | 524 | `ValueError` | Describe the product, process, or portfolio outcome in at least 20 characters. |
| `patent_braker/web_server.py` | 526 | `ValueError` | Describe the infringement or claim-language concern in at least 10 characters. |
| `patent_braker/web_server.py` | 608 | `ValueError` | Map the complete claim before generating a coordinated alternative. |
| `patent_braker/web_server.py` | 680 | `ValueError` | Explanation subject must be removed, inserted, or combined. |
| `patent_braker/web_server.py` | 799 | `ValueError` | Accept the assembled claim before building a filing-readiness package. |
| `patent_braker/web_server.py` | 810 | `ValueError` | Describe what should improve, or choose one of the suggested revision actions. |
| `patent_braker/web_server.py` | 870 | `ValueError` | Model must be a text value. |
| `patent_braker/web_server.py` | 886 | `ValueError` | autosave_sessions must be true or false. |
| `patent_braker/web_server.py` | 1252 | `ValueError` | This local API accepts JSON requests only. |
| `patent_braker/web_server.py` | 1255 | `ValueError` | Missing request length. |
| `patent_braker/web_server.py` | 1258 | `ValueError` | The request exceeds the 2 MB local safety limit. |
| `patent_braker/web_server.py` | 1265 | `ValueError` | The request body must be one JSON object. |
| `patent_braker/web_server.py` | 353 | `ValueError` | f'Every {name} item must be a whole number.' |
| `patent_braker/web_server.py` | 369 | `ValueError` | f'Every {name} item must be text.' |
| `patent_braker/web_server.py` | 408 | `JobCancelled` | Claim mapping was canceled. |
| `patent_braker/web_server.py` | 412 | `JobCancelled` | Claim mapping was canceled; the late result was discarded. |
| `patent_braker/web_server.py` | 464 | `JobCancelled` | Candidate generation was canceled; the late result was discarded. |
| `patent_braker/web_server.py` | 505 | `JobCancelled` | Deep comparison was canceled; the late result was discarded. |
| `patent_braker/web_server.py` | 564 | `JobCancelled` | Strategic Patent Intelligence was canceled. |
| `patent_braker/web_server.py` | 577 | `JobCancelled` | Strategic Patent Intelligence was canceled; the late result was discarded. |
| `patent_braker/web_server.py` | 581 | `ValueError` | The first patent did not contain a reconstructable numbered claim. |
| `patent_braker/web_server.py` | 616 | `ValueError` | Map the complete claim before generating a coordinated alternative. |
| `patent_braker/web_server.py` | 693 | `JobCancelled` | Candidate comparison was canceled; the late result was discarded. |
| `patent_braker/web_server.py` | 740 | `JobCancelled` | Prior-art discovery was canceled; the late result was discarded. |
| `patent_braker/web_server.py` | 779 | `ValueError` | That filing-readiness version no longer exists. |
| `patent_braker/web_server.py` | 804 | `ValueError` | One selected prior-art report no longer exists. |
| `patent_braker/web_server.py` | 826 | `JobCancelled` | Filing-readiness drafting was canceled; the late result was discarded. |
| `patent_braker/web_server.py` | 855 | `JobCancelled` | Connection test canceled; the late result was discarded. |
| `patent_braker/web_server.py` | 876 | `ValueError` | f'{name} must be a whole number between {minimum} and {maximum}.' |
| `patent_braker/web_server.py` | 1263 | `ValueError` | The request body is not valid UTF-8 JSON. |
| `patent_braker/web_server.py` | 543 | `JobCancelled` | Strategic Patent Intelligence was canceled. |
| `patent_braker/web_server.py` | 647 | `JobCancelled` | Coordinated candidate generation was canceled; the late result was discarded. |
| `patent_braker/web_server.py` | 724 | `ValueError` | Prior-art basis must be original_claim, assembly, or custom. |

Machine-readable full inventory: `machine_readable/error_literal_inventory.csv` and `.json`.
