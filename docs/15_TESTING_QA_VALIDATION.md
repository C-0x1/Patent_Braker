# Testing, QA, and Validation

## 1. Layered strategy

Quality evidence combines unit, integration, mocked-provider, parser fixture, security, static, rendered-browser, archive, equivalence, and target-computer checks. No single layer proves complete readiness.

The exact test inventory is in `machine_readable/test_inventory.json` and `.csv`.

## 2. Test modules

| Module | Focus |
|---|---|
| `test_ai_service.py` | status-before-parse, structured output, token recovery, staged mapping, provider errors, candidate quality |
| `test_application.py` | process bootstrap, lock/runtime/open behavior |
| `test_jobs_quality_render.py` | job lifecycle, cancellation, hard timeout, quality/render helpers |
| `test_maintenance.py` | safe recent-project cleanup and release/deployment checks |
| `test_patent_source.py` | URL security, complete-claim parsing, redirects/content bounds |
| `test_production_workflows.py` | mixed plans, history, assembly, strategy, prior art, filing, persistence |
| `test_release_ui_contract.py` | static UI/accessibility/security/release contracts |
| `test_state_session.py` | state, autosave, migration, limits, stale results |
| `test_text_config.py` | normalization, settings, key/model validation |
| `test_visual_ui.py` | Chromium-rendered responsive/interaction flows |
| `test_web_server.py` | auth, CSRF, Host, routes, body limits, exports, idempotency |

## 3. Core release regressions

Complete claim reconstruction; compact/staged mapping and output-limit recovery; exact map alignment; mixed atomic/broad selection; plan handoff; save-and-generate with actual ID; duplicate prevention; immutable history; parallel workstreams; candidate review/explanation; conflict assembly; strategic persistence; prior-art/manual evidence; filing build/revision; save/reload/migration; cleanup; exports; authentication/security.

## 4. Visual matrix

Widths: 280, 320, 360, 430, 768, 1024, 1440 pixels. Text scaling/zoom: 125%, 150%, 200%.

Flows include entrance modes, claim map, mixed selection, plan modal, generation completion, workstreams, history, assembly, intelligence, prior art, filing readiness, candidate tabs, settings, cleanup, and keyboard navigation. Automated checks target horizontal overflow, clipped controls/labels, page errors, console errors, and failed resources. Manual screenshot review remains required for visual hierarchy, spacing, contrast, and cognitive load.

## 5. Current documentation-build caveat

During creation of this documentation package, the 134 nonvisual source regression tests were independently rerun successfully. A separate visual rerun was blocked by this environment’s browser policy (`net::ERR_BLOCKED_BY_ADMINISTRATOR` on loopback), not by an observed UI defect. The packaged 5.2.0 release evidence reports its original rendered passes. The target Ubuntu system should run `./verify_installation.sh --ui` and the pilot checklist. This is an explicit unavailable check, not represented as passed in the documentation build.

## 6. Static gates

Compile/parse every Python file; `bash -n` every shell script; `node --check` app.js; parse TOML/SVG; verify version/dependency pins; build wheel and inspect assets; scan key/secrets/unsafe JS sinks/Qt remnants/release contamination.

## 7. Security gates

Health unauthenticated; protected APIs require cookie; bootstrap works; invalid Host rejected; every POST requires CSRF; oversized/nonobject JSON rejected; asset/session traversal and symlinks rejected; unsupported patent host/redirect rejected; key absent from public/export/log surfaces; cleanup refuses active lock; stale/canceled results are not applied.

## 8. Provider mock matrix

Preferred and compatibility schema paths; incomplete output and ceiling expansion; compact-to-staged switch; section subdivision; refusal; failed/canceled status; auth/rate/quota/timeout; malformed JSON/Pydantic failure; weak-map refinement; optional-refinement failure preserving valid map; unchanged/duplicate correction; web-search compatibility; filing revision.

## 9. Archive gates

Create clean canonical tree; reject runtime/development artifacts; generate/verify internal manifest; build ZIP/TAR with one top-level folder; CRC/list/path-safety checks; reject links/devices/FIFOs; extract independently; rerun gates; compare path/bytes/modes; verify empty key 0600 and scripts 0755; publish external hashes/attestation.

## 10. Target-machine acceptance

The build environment cannot prevalidate a deployment-specific key, project access, quota/billing, proxy/VPN/firewall, DNS/TLS, Ubuntu mirrors, browser policy, or future patent-site markup. Run `./verify_installation.sh --all` and complete the [Customer Pilot Acceptance Checklist](templates/06_CUSTOMER_PILOT_ACCEPTANCE_CHECKLIST.md).

## 11. Defect policy

Every defect needs reproducible steps, version, expected/actual, safe evidence, a regression test, adjacent-flow review, full release rerun, updated docs/release notes, and a clean replacement archive.

## 12. Documentation validation

This documentation bundle separately validates Markdown/link structure, JSON/CSV, SDK compilation/smoke, OpenAPI YAML, diagrams/templates, prompt count/order, source-reference hashes, archive integrity, and canonical/ZIP/TAR equivalence.
