<div align="center">
  <img src="assets/patent_braker.svg" width="92" alt="Patent Braker mark">
  <h1>Patent Braker</h1>
  <p><strong>Local-first patent claim analysis, design-around exploration, evidence organization, and filing-readiness workbench.</strong></p>
  <p>
    <img alt="Release 5.2.0" src="https://img.shields.io/badge/release-5.2.0-5b4df7">
    <img alt="Python 3.10 or newer" src="https://img.shields.io/badge/python-3.10%2B-123d6a">
    <img alt="Ubuntu Linux" src="https://img.shields.io/badge/platform-Ubuntu-E95420">
    <img alt="Localhost only" src="https://img.shields.io/badge/network-localhost%20only-197243">
    <img alt="MIT License" src="https://img.shields.io/badge/license-MIT-17181d">
  </p>
</div>

> [!IMPORTANT]
> Patent Braker supports engineering analysis and patent-work-product preparation. It is not legal advice, a freedom-to-operate opinion, an exhaustive prior-art search, or a guarantee of patentability, non-infringement, technical feasibility, safety, or issuance. Qualified patent counsel and subject-matter experts must review material decisions.

Patent Braker turns a complete patent claim into two coordinated maps: fine-grained **atomic details** and higher-level **architectural levers**. Users can combine any levers into named design plans, generate and retain multiple technical candidates, compare engineering tradeoffs, assemble compatible changes with explicit conflict resolution, organize prior-art evidence, and produce versioned filing-readiness work product.

The product is a Python service bound to `127.0.0.1` with a responsive interface in the user's normal browser. Project data stays in owner-private local directories. OpenAI requests occur only for selected analysis operations; the offline demonstration does not require a key.

![Patent Braker intake workspace](docs/screenshots/01-patent-intake-home.png)

## Contents

- [Product capabilities](#product-capabilities)
- [End-to-end workflow](#end-to-end-workflow)
- [Architecture and trust boundaries](#architecture-and-trust-boundaries)
- [Install and run](#install-and-run)
- [Guided product tour](#guided-product-tour)
- [Verification and development](#verification-and-development)
- [Security, privacy, and responsible use](#security-privacy-and-responsible-use)
- [Documentation library](#documentation-library)
- [License](#license)

## Product capabilities

| Workspace | What it does | Preserved result |
|---|---|---|
| Patent intake | Loads supported Google Patents or Justia pages, reconstructs complete numbered claims, or accepts manually pasted text | Patent metadata, complete claims, selected claim, parent-claim context |
| Claim map | Decomposes a claim into atomic and broad design levers with exact-text alignment and quality checks | Stable component IDs, source spans, functions, constraints, map quality |
| Design plans | Combines any atomic/broad lever set with an objective and constraints | Named workstream and immutable input snapshot |
| Candidate review | Produces multiple coordinated alternatives and structured engineering/risk explanations | Candidate claim, exact edits, warnings, status, notes, generation history |
| Assembly | Applies non-overlapping edits and surfaces overlapping edits for explicit resolution | Versioned assembly, conflict decisions, accepted claim |
| Strategic Intelligence | Reviews up to eight patents against product goals, constraints, timing, and jurisdictional context | Patent assessments, cross-patent patterns, experiments, evidence gaps, next actions |
| Prior art | Runs bounded discovery where supported and accepts manually curated references | Search strategy, mapped references, verification notes, gaps, follow-up directions |
| Filing readiness | Builds and revises structured attorney/inventor work product from accepted project state | Versioned claims, specification outline, support mapping, blockers, review questions |

Design priorities are explicit: complete-claim integrity, immutable alternative history, conflict visibility, bounded background work, local security controls, and clear professional-review gates.

## End-to-end workflow

```mermaid
flowchart TD
    A["Load patent or paste claim"] --> B["Choose a complete claim"]
    B --> C["Map atomic and broad levers"]
    C --> D["Create named design plans"]
    D --> E["Generate parallel candidates"]
    E --> F["Review engineering and risk"]
    F --> G["Accept or reject candidates"]
    G --> H["Assemble compatible changes"]
    H --> I["Resolve every overlap"]
    I --> J["Organize evidence"]
    J --> K["Build versioned filing package"]
```

Each candidate remains attached to the exact lever, objective, constraint, and generation context used to create it. New alternatives do not overwrite earlier work. Assemblies cannot be accepted while conflicts remain unresolved.

## Architecture and trust boundaries

```mermaid
flowchart TD
    U["User's normal browser"] -->|"authenticated loopback HTTP"| W["Python localhost service"]
    W --> S["Locked case state"]
    W --> J["Four-worker job manager"]
    S --> D["Owner-private XDG storage"]
    W --> P["Patent source boundary"]
    W --> O["OpenAI Responses API"]
    P --> H["Allowlisted HTTPS patent hosts"]
```

| Layer | Implementation | Relevant controls |
|---|---|---|
| Launcher | Bash bootstrap and repair workflow | Ubuntu validation, exact dependency pins, isolated `.venv`, bounded stages, single project root |
| Application | Python 3.10+ | Single-instance lock, private runtime metadata, signal-safe shutdown |
| Local API | `ThreadingHTTPServer` on `127.0.0.1` | One-time bootstrap token, HttpOnly `SameSite=Strict` cookie, CSRF header, Host allowlist, 2 MB request ceiling |
| Browser UI | Framework-free HTML/CSS/JavaScript | CSP, safe text-node rendering, no `innerHTML`, no browser storage, responsive/keyboard contracts |
| Patent retrieval | HTTPX + Beautiful Soup | HTTPS host allowlist, redirect revalidation, time/size/content bounds, manual-paste fallback |
| Model boundary | OpenAI Python SDK / Responses API | Key remains server-side, `store=False`, explicit timeouts, no hidden SDK retries, Pydantic validation |
| Persistence | Versioned JSON sessions | Owner-private directories, size limits, atomic flushed replacement, migration allowlists |

Detailed design material is available in [System Architecture](docs/04_SYSTEM_ARCHITECTURE.md), [Security, Privacy, and Threat Model](docs/13_SECURITY_PRIVACY_THREAT_MODEL.md), and [Data Model and Persistence](docs/08_DATA_MODEL_AND_PERSISTENCE_REFERENCE.md).

## Install and run

### Requirements

- Ubuntu Linux on a supported desktop account.
- Internet access for first-time package installation, patent retrieval, and model-backed operations.
- A normal graphical web browser.
- An OpenAI API key for model-backed workflows. The offline demonstration works without one.

### Quick start

```bash
cd Patent_Braker
chmod +x *.sh

# Create the ignored, owner-private key file when it does not already exist.
test -e OpenAI_API_Key || cp OpenAI_API_Key.example OpenAI_API_Key
chmod 600 OpenAI_API_Key

# Put exactly one key in the file for model-backed operations, or leave it
# empty to evaluate the offline demonstration.
nano OpenAI_API_Key

./run_patent_braker.sh
```

Run the launcher as the normal desktop user. It requests `sudo` only when a required Ubuntu package is missing. The first run creates `.venv`, installs the exact pins in `requirements.txt`, performs preflight checks, starts the loopback service, and opens the authenticated page. Keep the launching terminal open; use the in-application Exit action or `Ctrl+C` to stop.

Useful launcher modes:

```bash
./run_patent_braker.sh --help
./run_patent_braker.sh --no-open
./run_patent_braker.sh --prepare-only
./run_patent_braker.sh --repair
./run_patent_braker.sh --clear-projects
```

For the full installation sequence, timing guidance, recovery paths, and every workflow, see the [Complete User Guide](docs/02_USER_GUIDE_COMPLETE.md) and [Installation, Deployment, and Operations](docs/14_INSTALLATION_DEPLOYMENT_OPERATIONS.md).

## Guided product tour

All screenshots use the product's bundled public example matter. They show functional runtime output and should not be interpreted as legal or engineering conclusions.

### 1. Intake, reconstruction, and live mapping

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/02-patent-claim-selection.png" alt="Complete patent claim selector"><br><sub>Complete-claim selection after patent-page reconstruction.</sub></td>
    <td width="50%"><img src="docs/screenshots/03-claim-mapping-live-progress.png" alt="Live claim mapping progress"><br><sub>Non-blocking activity telemetry during claim mapping.</sub></td>
  </tr>
</table>

### 2. Atomic details and broad architecture

![Completed claim map with linked design levers](docs/screenshots/04-claim-map-overview.png)

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/05-claim-map-atomic-details.png" alt="Atomic detail map"><br><sub>Fine-grained exact-text levers.</sub></td>
    <td width="50%"><img src="docs/screenshots/06-claim-map-broad-architecture.png" alt="Broad architecture map"><br><sub>Clause-level architectural levers.</sub></td>
  </tr>
</table>

### 3. Coordinated design plans

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/07-design-plan-criteria-dialog.png" alt="Design plan criteria"><br><sub>Carried-forward levers, desired outcome, and constraints.</sub></td>
    <td width="50%"><img src="docs/screenshots/08-design-plan-lever-selector.png" alt="Expanded design lever selector"><br><sub>Atomic and broad levers in one coordinated plan.</sub></td>
  </tr>
</table>

### 4. Candidate generation and structured review

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/09-candidate-one-generation-progress.png" alt="Candidate generation progress"><br><sub>Background generation with retained activity state.</sub></td>
    <td width="50%"><img src="docs/screenshots/10-candidate-one-plan-card.png" alt="Completed candidate plan card"><br><sub>Completed alternative within its design plan.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/11-candidate-one-claim-diff.png" alt="Candidate claim comparison"><br><sub>Original/candidate claim comparison with highlighted edits.</sub></td>
    <td width="50%"><img src="docs/screenshots/12-candidate-one-engineering-review.png" alt="Candidate engineering review"><br><sub>Mechanism, implementation, benefits, drawbacks, and failure modes.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/13-candidate-one-risk-review.png" alt="Candidate risk review"><br><sub>Literal distinction, equivalents, feasibility, and coverage review.</sub></td>
    <td width="50%"><img src="docs/screenshots/14-candidate-one-clean-claim.png" alt="Clean candidate claim"><br><sub>Clean candidate wording for copying and professional review.</sub></td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/screenshots/15-candidate-one-claim-diff-continuation.png" alt="Candidate comparison continuation"><br><sub>Lower comparison detail, coordinated second edit, and review notes.</sub></td>
  </tr>
</table>

### 5. Methodical better/worse analysis

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/16-candidate-one-comparison-overview.png" alt="Comparison overview"><br><sub>First-principles comparison across implementation, cost, performance, and reliability.</sub></td>
    <td width="50%"><img src="docs/screenshots/17-candidate-one-comparison-analysis.png" alt="Comparison analysis continuation"><br><sub>Manufacturing, benefits, failure modes, and validation detail.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/18-candidate-one-validation-and-legal-caution.png" alt="Validation and legal caution"><br><sub>Validation plan and explicit legal uncertainty.</sub></td>
    <td width="50%"><img src="docs/screenshots/19-candidate-one-comparison-local-environment.png" alt="Full local runtime environment"><br><sub>Full local runtime view of the comparison conclusion.</sub></td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/screenshots/20-candidate-one-comparison-conclusion.png" alt="Comparison conclusion"><br><sub>Bottom-line technical assessment and professional-review boundary.</sub></td>
  </tr>
</table>

### 6. Immutable iteration: a second alternative in the same plan

![Candidate summary in the active design plan](docs/screenshots/21-candidate-one-plan-widescreen.png)

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/22-candidate-two-generation-progress.png" alt="Second candidate generation"><br><sub>Second generation alongside the completed first alternative.</sub></td>
    <td width="50%"><img src="docs/screenshots/23-two-candidate-plan-summary.png" alt="Two candidate plan summary"><br><sub>Two independently reviewable candidates retained in one plan.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/24-candidate-two-claim-diff.png" alt="Second candidate claim diff"><br><sub>Second alternative's coordinated claim edits.</sub></td>
    <td width="50%"><img src="docs/screenshots/25-candidate-two-clean-claim.png" alt="Second clean candidate claim"><br><sub>Clean wording for the second alternative.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/26-candidate-two-comparison-overview.png" alt="Second comparison overview"><br><sub>Architecture and first-principles rationale.</sub></td>
    <td width="50%"><img src="docs/screenshots/27-candidate-two-validation-and-risks.png" alt="Second candidate risks and validation"><br><sub>Benefits, risks, reliability, failure modes, and validation.</sub></td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/screenshots/28-candidate-two-comparison-conclusion.png" alt="Second candidate comparison conclusion"><br><sub>Validation, legal caution, and bottom-line assessment.</sub></td>
  </tr>
</table>

### 7. Private local configuration

![Settings and API configuration](docs/screenshots/29-settings-and-api-configuration.png)

The key value is never rendered in the browser. Settings expose the model identifier, bounded timeouts, output ceiling, autosave control, connection test, and recent-project maintenance.

## Verification and development

### Release verification

```bash
./verify_installation.sh
./verify_installation.sh --ui
```

The default mode verifies package integrity, exact installed dependency versions, patent-parser fixtures, local authentication and CSRF behavior, static assets, offline demo, exports, private paths, and the responsive UI contract without submitting a patent claim. `--api` adds one small live provider request and therefore requires a configured key/account.

### Developer setup

```bash
python3 -m venv .venv-dev
. .venv-dev/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. pytest -q -m 'not visual'
node --check patent_braker/web/app.js
bash -n run_patent_braker.sh
```

Rendered browser tests require Playwright, a usable Chromium installation, and explicit opt-in:

```bash
PATENT_BRAKER_RUN_VISUAL=1 PYTHONPATH=. pytest -q -m visual
```

The completed validation record for this repository build is in [Repository Validation Report](docs/REPOSITORY_VALIDATION_REPORT.md). Contributor expectations and release gates are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Security, privacy, and responsible use

- The HTTP service binds only to `127.0.0.1`; it is not a shared server.
- The bootstrap URL, authentication cookie, CSRF token, project files, and model key are credentials or confidential data.
- `OpenAI_API_Key` is ignored by Git. Never paste a real key into a tracked file, issue, screenshot, diagnostic, or export.
- Patent text and user-supplied objectives are sent externally only when the corresponding model-backed action is requested.
- Requests set `store=False`; provider processing remains governed by the user's account configuration and current provider terms.
- Prior-art discovery can use provider-hosted web search where the configured model/account supports it; results remain non-exhaustive and require source verification.
- Local sessions and exports may contain confidential or privileged material. Apply organizational encryption, access, backup, retention, legal-hold, and deletion rules.
- Do not expose the service with a reverse proxy, published container port, SSH tunnel, or LAN/WAN bind without a separate security assessment.

Read [SECURITY.md](SECURITY.md), [PRIVACY.md](PRIVACY.md), and [Known Limitations and Professional Boundaries](docs/27_KNOWN_LIMITATIONS_AND_PROFESSIONAL_BOUNDARIES.md) before evaluating sensitive or commercial use.

## Documentation library

The repository includes a version-locked, code-grounded technical library. Start with the [role-based guide](docs/START_HERE.md) or the [complete documentation index](docs/DOCUMENTATION_INDEX.md).

| Need | Recommended document |
|---|---|
| Executive/product orientation | [Executive Summary](docs/00_EXECUTIVE_SUMMARY.md) |
| Requirements and acceptance criteria | [Product Requirements](docs/01_PRODUCT_REQUIREMENTS_DOCUMENT.md) and [Traceability Matrix](docs/26_REQUIREMENTS_TRACEABILITY_MATRIX.md) |
| Complete operation | [User Guide](docs/02_USER_GUIDE_COMPLETE.md) and [FAQ](docs/50_FREQUENTLY_ASKED_QUESTIONS.md) |
| Architecture and codebase | [System Architecture](docs/04_SYSTEM_ARCHITECTURE.md), [Developer Guide](docs/05_DEVELOPER_SETUP_AND_CODEBASE_GUIDE.md), [Code Walkthrough](docs/20_FILE_BY_FILE_CODE_WALKTHROUGH.md) |
| API and integration | [Local HTTP API](docs/07_LOCAL_HTTP_API_REFERENCE.md), [SDK Guide](docs/06_SDK_AND_INTEGRATION_GUIDE.md), [`docs/sdk`](docs/sdk/README.md) |
| Model behavior | [AI System and Runtime Prompt Reference](docs/09_AI_SYSTEM_AND_INTERNAL_PROMPT_REFERENCE.md), [OpenAI Configuration](docs/31_OPENAI_CONFIGURATION_AND_MODEL_BEHAVIOR.md) |
| Security/privacy | [Threat Model](docs/13_SECURITY_PRIVACY_THREAT_MODEL.md), [Privacy Data Flow](docs/34_PRIVACY_DATA_FLOW_MAP.md) |
| Testing and release | [Testing and QA](docs/15_TESTING_QA_VALIDATION.md), [Release Checklist](docs/21_RELEASE_PACKAGING_CHECKLIST.md), [Validation Report](docs/REPOSITORY_VALIDATION_REPORT.md) |
| Operations and recovery | [Admin Commands](docs/29_ADMIN_AND_MAINTENANCE_COMMANDS.md), [Troubleshooting](docs/16_TROUBLESHOOTING_SUPPORT_RUNBOOK.md), [Backup and Recovery](docs/17_BACKUP_MIGRATION_DATA_RECOVERY.md) |
| Professional workflows | [Patent Attorney Guide](docs/45_PATENT_ATTORNEY_WORKFLOW_GUIDE.md), [R&D Team Guide](docs/46_R_AND_D_TEAM_WORKFLOW_GUIDE.md) |

Machine-readable endpoint, schema, dependency, test, design-token, and symbol catalogs are under [`docs/machine_readable`](docs/machine_readable/README.md). Operational templates are under [`docs/templates`](docs/templates/README.md).

## Project layout

```text
Patent_Braker/
├── patent_braker/           Python application and browser assets
├── tests/                   deterministic, integration, security, and visual tests
├── docs/                    product, architecture, API, operations, and reference library
│   ├── screenshots/         29 descriptive, metadata-stripped product captures
│   ├── diagrams/            Mermaid diagram sources
│   ├── machine_readable/    schemas and generated catalogs
│   ├── sdk/                 local API client and examples
│   ├── templates/           pilot, review, support, and recovery templates
│   └── tools/               documentation and SDK verification utilities
├── assets/                  product mark
├── run_patent_braker.sh     installer/launcher/repair entry point
├── verify_installation.sh   deterministic and optional live verification modes
├── clear_recent_projects.sh bounded owner-local session cleanup
├── requirements.txt         exact runtime dependency pins
└── pyproject.toml           package metadata and test configuration
```

## License

Patent Braker is distributed under the [MIT License](LICENSE).

Third-party packages retain their respective licenses. See [Dependency, License, and Supply-Chain Reference](docs/42_DEPENDENCY_LICENSE_AND_SUPPLY_CHAIN_REFERENCE.md) before redistribution.
