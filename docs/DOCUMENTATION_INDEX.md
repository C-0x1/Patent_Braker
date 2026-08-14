# Documentation Index

Every primary document in the Patent Braker 5.2.0 repository is linked below. Use [Start Here](START_HERE.md) for role-based reading paths.

## Core product and engineering documents

| No. | Document | Primary subject |
|---:|---|---|
| 00 | [Executive Summary](00_EXECUTIVE_SUMMARY.md) | Product scope, value, architecture, security posture, and boundaries |
| 01 | [Product Requirements Document](01_PRODUCT_REQUIREMENTS_DOCUMENT.md) | Personas, functional/nonfunctional requirements, acceptance criteria |
| 02 | [Complete User Guide](02_USER_GUIDE_COMPLETE.md) | Installation and every user-facing workflow |
| 03 | [UI/UX Product Design Specification](03_UI_UX_PRODUCT_DESIGN_SPEC.md) | Information architecture, interaction patterns, tokens, accessibility |
| 04 | [System Architecture](04_SYSTEM_ARCHITECTURE.md) | Processes, state, jobs, integrations, persistence, failure domains |
| 05 | [Developer Setup and Codebase Guide](05_DEVELOPER_SETUP_AND_CODEBASE_GUIDE.md) | Environment, layout, conventions, common change procedures |
| 06 | [SDK and Integration Guide](06_SDK_AND_INTEGRATION_GUIDE.md) | Same-computer local API automation and constraints |
| 07 | [Local HTTP API Reference](07_LOCAL_HTTP_API_REFERENCE.md) | Authentication, CSRF, routes, payloads, errors, stability boundary |
| 08 | [Data Model and Persistence Reference](08_DATA_MODEL_AND_PERSISTENCE_REFERENCE.md) | Project graph, storage format, migration, export, invariants |
| 09 | [AI System and Runtime Prompt Reference](09_AI_SYSTEM_AND_INTERNAL_PROMPT_REFERENCE.md) | Responses API integration, schemas, recovery, runtime prompt families |
| 10 | [Patent Fetching and Complete-Claim Parsing](10_PATENT_FETCHING_AND_CLAIM_PARSING.md) | URL boundary, fetch controls, parser behavior, fallback |
| 11 | [Workstreams, History, and Assembly](11_WORKSTREAM_HISTORY_ASSEMBLY_LOGIC.md) | Mixed levers, candidate history, exact edits, conflict resolution |
| 12 | [Strategic Intelligence, Prior Art, and Filing](12_STRATEGIC_INTELLIGENCE_PRIOR_ART_FILING.md) | Multi-patent review, evidence organization, filing packages |
| 13 | [Security, Privacy, and Threat Model](13_SECURITY_PRIVACY_THREAT_MODEL.md) | Assets, trust boundaries, threats, controls, residual risk |
| 14 | [Installation, Deployment, and Operations](14_INSTALLATION_DEPLOYMENT_OPERATIONS.md) | Launcher stages, deployment assumptions, commands, operations |
| 15 | [Testing, QA, and Validation](15_TESTING_QA_VALIDATION.md) | Test strategy, regression gates, target-machine acceptance |
| 16 | [Troubleshooting and Support Runbook](16_TROUBLESHOOTING_SUPPORT_RUNBOOK.md) | Failure isolation and recovery procedures |
| 17 | [Backup, Migration, and Data Recovery](17_BACKUP_MIGRATION_DATA_RECOVERY.md) | Session backup, restore, migration, disaster recovery |
| 18 | [Commercial Pilot and Productization](18_COMMERCIAL_PILOT_AND_PRODUCTIZATION.md) | Pilot design, organizational controls, productization gaps |
| 19 | [Glossary](19_GLOSSARY.md) | Product, patent, engineering, and system terminology |
| 20 | [File-by-File Code Walkthrough](20_FILE_BY_FILE_CODE_WALKTHROUGH.md) | Responsibilities and coupling across source files |
| 21 | [Release Packaging Checklist](21_RELEASE_PACKAGING_CHECKLIST.md) | Clean-tree, tests, modes, manifests, archive inspection |
| 22 | [Engineering Decision Record](22_ENGINEERING_DECISION_RECORD.md) | Architectural choices, rationale, consequences, invariants |
| 23 | [Product Evolution and Decision Log](23_PRODUCT_EVOLUTION_AND_DECISION_LOG.md) | Capability progression and current-state consequences |
| 24 | [From-Scratch Engineering Blueprint](24_REBUILD_FROM_SCRATCH_BLUEPRINT.md) | Ordered reconstruction plan with phase gates |
| 25 | [Maintainer Onboarding Guide](25_MAINTAINER_ONBOARDING_GUIDE.md) | Source orientation, first changes, review discipline |
| 26 | [Requirements Traceability Matrix](26_REQUIREMENTS_TRACEABILITY_MATRIX.md) | Requirements mapped to implementation and tests |
| 27 | [Known Limitations and Professional Boundaries](27_KNOWN_LIMITATIONS_AND_PROFESSIONAL_BOUNDARIES.md) | Explicit legal, engineering, provider, and deployment limits |
| 28 | [Customer Onboarding and Pilot Playbook](28_CUSTOMER_ONBOARDING_PLAYBOOK.md) | Controlled pilot preparation and evaluation |
| 29 | [Administrator and Maintenance Commands](29_ADMIN_AND_MAINTENANCE_COMMANDS.md) | Launcher, verification, cleanup, diagnostics, data locations |
| 30 | [Local API and SDK Examples](30_API_AND_SDK_EXAMPLES.md) | Authentication and end-to-end client patterns |
| 31 | [OpenAI Configuration and Model Behavior](31_OPENAI_CONFIGURATION_AND_MODEL_BEHAVIOR.md) | Key file, settings, status, limits, account failures |
| 32 | [Accessibility and Responsive Design](32_ACCESSIBILITY_AND_RESPONSIVE_DESIGN.md) | Keyboard, focus, zoom, breakpoints, verification |
| 33 | [Support Escalation Checklist](33_SUPPORT_ESCALATION_CHECKLIST.md) | Privacy-safe evidence collection and escalation |
| 34 | [Privacy and Data-Flow Map](34_PRIVACY_DATA_FLOW_MAP.md) | Local/external flows, retention points, deletion boundaries |
| 35 | [Source, Schema, and Test Catalog](35_SOURCE_SCHEMA_AND_TEST_CATALOG.md) | Inventories and generated reference artifacts |
| 36 | [Runtime Prompt and Schema Field Catalog](36_INTERNAL_PROMPT_AND_SCHEMA_FIELD_CATALOG.md) | Prompt constructors and schema-field inventory |
| 37 | [Error, Failure, and Recovery Catalog](37_ERROR_FAILURE_AND_RECOVERY_CATALOG.md) | Failure classes, user messages, diagnostics, recovery |
| 38 | [Limits, Defaults, and Capacity Reference](38_LIMITS_DEFAULTS_AND_CAPACITY_REFERENCE.md) | Bounded values and resource ceilings |
| 39 | [Change Management and Versioning](39_CHANGE_MANAGEMENT_AND_VERSIONING.md) | Version-coupled update and compatibility rules |
| 40 | [Build, Release, and Documentation Automation](40_BUILD_RELEASE_AND_DOCUMENTATION_AUTOMATION.md) | Reproducible build and validation pipeline |
| 41 | [Documentation Maintenance Guide](41_DOCUMENTATION_MAINTENANCE_GUIDE.md) | Source hierarchy, update matrix, review checklist |
| 42 | [Dependency, License, and Supply-Chain Reference](42_DEPENDENCY_LICENSE_AND_SUPPLY_CHAIN_REFERENCE.md) | Pins, dependency roles, licensing, upgrade process |
| 43 | [Project File Format and Examples](43_PROJECT_FILE_FORMAT_AND_EXAMPLES.md) | Persisted/public object shapes and examples |
| 44 | [Background Job Lifecycle Reference](44_BACKGROUND_JOB_LIFECYCLE_REFERENCE.md) | Job states, hooks, cancellation, timeout, stale-result control |
| 45 | [Patent Attorney Workflow Guide](45_PATENT_ATTORNEY_WORKFLOW_GUIDE.md) | Counsel-centered review sequence and review gates |
| 46 | [R&D Team Workflow Guide](46_R_AND_D_TEAM_WORKFLOW_GUIDE.md) | Engineering-centered candidate and validation process |
| 47 | [Demo and Sales Engineering Guide](47_DEMO_SALES_ENGINEERING_GUIDE.md) | Safe, bounded product demonstration |
| 48 | [Compliance and Procurement Questionnaire](48_COMPLIANCE_AND_PROCUREMENT_QUESTIONNAIRE.md) | Factual product/security/deployment responses |
| 49 | [Disaster-Recovery Exercises](49_DISASTER_RECOVERY_EXERCISES.md) | Backup, corruption, dependency, provider, and site-change drills |
| 50 | [Frequently Asked Questions](50_FREQUENTLY_ASKED_QUESTIONS.md) | Concise answers to common operational and professional questions |

## Repository governance and evidence

- [Documentation overview](README.md)
- [Role-based reading paths](START_HERE.md)
- [Engineering references and standards](ENGINEERING_REFERENCES.md)
- [Repository packaging guide](REPOSITORY_PACKAGING_GUIDE.md)
- [Repository validation report](REPOSITORY_VALIDATION_REPORT.md)
- [Release signoff checklist](RELEASE_SIGNOFF_CHECKLIST.md)
- [Root contribution guide](../CONTRIBUTING.md)
- [Root security policy](../SECURITY.md)
- [Root privacy notice](../PRIVACY.md)

## Machine-readable and executable references

- [Machine-readable catalog](machine_readable/README.md): dependencies, routes, symbols, tests, design tokens, errors, prompt constructors, schema index, and JSON schemas.
- [Local SDK](sdk/README.md): Python client, OpenAPI description, and examples.
- [Operational templates](templates/README.md): 14 reusable review/operations forms.
- [Mermaid diagrams](diagrams/README.md): architecture and workflow sources.
- [Product screenshots](screenshots/README.md): 29 descriptive PNGs embedded in the root README.
- [Validation tools](tools/README.md): documentation validator and offline SDK smoke test.
- [Reference examples](reference/README.md): bounded public and persisted offline-demo project examples.

## Integrity files

- [`../SHA256SUMS.txt`](../SHA256SUMS.txt) covers every packaged repository file except itself and the intentionally local `OpenAI_API_Key` credential path.
- `DOCUMENTATION_MANIFEST_SHA256.txt` covers the documentation subtree except that manifest itself.
