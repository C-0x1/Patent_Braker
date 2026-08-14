# Patent Braker Documentation

This directory is the version-locked product, engineering, operational, security, and professional-workflow reference for Patent Braker 5.2.0. The live source and tests in the repository are the authority for implemented behavior; these documents explain the intent, contracts, operating procedures, boundaries, and review evidence around that implementation.

## Documentation principles

- **Code-grounded:** behavior claims trace to source, schemas, routes, and tests.
- **Role-oriented:** end users, patent professionals, R&D teams, developers, operators, security reviewers, and procurement reviewers have separate reading paths.
- **Boundary-aware:** implemented behavior, external-service behavior, professional judgment, and recommended future controls are distinguished.
- **Reproducible:** validation claims name the command, environment, result, and untested boundary.
- **Versioned:** documents describe release 5.2.0 unless a section explicitly says otherwise.
- **Navigable:** every primary document is linked through the [documentation index](DOCUMENTATION_INDEX.md).

## Recommended entry points

| Reader | Start here | Continue with |
|---|---|---|
| Product or executive reviewer | [Executive Summary](00_EXECUTIVE_SUMMARY.md) | [Product Requirements](01_PRODUCT_REQUIREMENTS_DOCUMENT.md), [Known Limitations](27_KNOWN_LIMITATIONS_AND_PROFESSIONAL_BOUNDARIES.md) |
| End user | [Complete User Guide](02_USER_GUIDE_COMPLETE.md) | [Troubleshooting](16_TROUBLESHOOTING_SUPPORT_RUNBOOK.md), [FAQ](50_FREQUENTLY_ASKED_QUESTIONS.md) |
| Patent attorney | [Patent Attorney Workflow](45_PATENT_ATTORNEY_WORKFLOW_GUIDE.md) | [Strategic Intelligence, Prior Art, and Filing](12_STRATEGIC_INTELLIGENCE_PRIOR_ART_FILING.md) |
| R&D team | [R&D Team Workflow](46_R_AND_D_TEAM_WORKFLOW_GUIDE.md) | [Workstreams, History, and Assembly](11_WORKSTREAM_HISTORY_ASSEMBLY_LOGIC.md) |
| Developer | [Developer Setup](05_DEVELOPER_SETUP_AND_CODEBASE_GUIDE.md) | [Architecture](04_SYSTEM_ARCHITECTURE.md), [Code Walkthrough](20_FILE_BY_FILE_CODE_WALKTHROUGH.md) |
| Integrator | [SDK Guide](06_SDK_AND_INTEGRATION_GUIDE.md) | [Local HTTP API](07_LOCAL_HTTP_API_REFERENCE.md), [`sdk/`](sdk/README.md) |
| Security/privacy reviewer | [Threat Model](13_SECURITY_PRIVACY_THREAT_MODEL.md) | [Privacy Data Flow](34_PRIVACY_DATA_FLOW_MAP.md), [Security Policy](../SECURITY.md), [Privacy Notice](../PRIVACY.md) |
| Operator/support | [Deployment and Operations](14_INSTALLATION_DEPLOYMENT_OPERATIONS.md) | [Admin Commands](29_ADMIN_AND_MAINTENANCE_COMMANDS.md), [Support Checklist](33_SUPPORT_ESCALATION_CHECKLIST.md) |
| Maintainer/release owner | [Maintainer Onboarding](25_MAINTAINER_ONBOARDING_GUIDE.md) | [Testing and QA](15_TESTING_QA_VALIDATION.md), [Release Checklist](21_RELEASE_PACKAGING_CHECKLIST.md) |

The compact role-by-role sequence is also available in [START_HERE.md](START_HERE.md).

## Reference assets

- [`machine_readable/`](machine_readable/README.md): schemas, endpoint/dependency/test/symbol inventories, design tokens, and explicit error catalogs.
- [`sdk/`](sdk/README.md): a standard-library local API client, OpenAPI description, and examples.
- [`templates/`](templates/README.md): intake, review, pilot, support, incident, change, release, backup, interview, feedback, and data-handling templates.
- [`diagrams/`](diagrams/README.md): Mermaid sources for architecture, sequence, state, data, and release flows.
- [`screenshots/`](screenshots/README.md): 29 descriptive product captures used by the repository README.
- [`tools/`](tools/README.md): documentation and offline SDK validation tools.
- [`reference/`](reference/README.md): bounded public/persisted offline-demo examples.

## Source-of-truth order

When two materials disagree, resolve the discrepancy in this order:

1. Executable source and security controls.
2. Pydantic schemas, route dispatch, and persistence migration logic.
3. Deterministic tests and reproducible current validation output.
4. Release notes and explicit engineering decisions.
5. Narrative documentation and examples.

Do not silently preserve a documented claim that the source disproves. Correct the document, add a regression test where appropriate, and record the boundary in the validation report.

## Self-verification

From the repository root:

```bash
python3 docs/tools/validate_documentation.py --root docs
python3 docs/tools/sdk_smoke_test.py --source .
```

The documentation validator checks required structure, local links, images, Markdown fences, JSON/CSV parseability, Mermaid sources, secret patterns, and manifest consistency. The SDK smoke starts an isolated local instance, uses only the offline demonstration, validates local authentication/export behavior, and makes no OpenAI request.

See the dated [Repository Validation Report](REPOSITORY_VALIDATION_REPORT.md) for results and explicit environmental boundaries.
