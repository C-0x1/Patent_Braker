# Start Here

Patent Braker's documentation is intentionally deep. Use the shortest path for your role, then follow links only when a decision requires more detail.

## End user

1. [Executive Summary](00_EXECUTIVE_SUMMARY.md)
2. [Complete User Guide](02_USER_GUIDE_COMPLETE.md)
3. [Administrator and Maintenance Commands](29_ADMIN_AND_MAINTENANCE_COMMANDS.md)
4. [Troubleshooting and Support Runbook](16_TROUBLESHOOTING_SUPPORT_RUNBOOK.md)
5. [Frequently Asked Questions](50_FREQUENTLY_ASKED_QUESTIONS.md)

## Patent attorney or patent professional

1. [Known Limitations and Professional Boundaries](27_KNOWN_LIMITATIONS_AND_PROFESSIONAL_BOUNDARIES.md)
2. [Patent Attorney Workflow Guide](45_PATENT_ATTORNEY_WORKFLOW_GUIDE.md)
3. [Strategic Intelligence, Prior Art, and Filing Readiness](12_STRATEGIC_INTELLIGENCE_PRIOR_ART_FILING.md)
4. [Project File Format and Examples](43_PROJECT_FILE_FORMAT_AND_EXAMPLES.md)
5. Relevant review templates under [`templates/`](templates/README.md)

## R&D or product engineering team

1. [R&D Team Workflow Guide](46_R_AND_D_TEAM_WORKFLOW_GUIDE.md)
2. [Claim Fetching and Parsing](10_PATENT_FETCHING_AND_CLAIM_PARSING.md)
3. [Workstreams, Immutable History, and Assembly](11_WORKSTREAM_HISTORY_ASSEMBLY_LOGIC.md)
4. [AI System and Runtime Prompt Reference](09_AI_SYSTEM_AND_INTERNAL_PROMPT_REFERENCE.md)
5. [Limits and Capacity](38_LIMITS_DEFAULTS_AND_CAPACITY_REFERENCE.md)

## Developer or integrator

1. [System Architecture](04_SYSTEM_ARCHITECTURE.md)
2. [Developer Setup and Codebase Guide](05_DEVELOPER_SETUP_AND_CODEBASE_GUIDE.md)
3. [File-by-File Code Walkthrough](20_FILE_BY_FILE_CODE_WALKTHROUGH.md)
4. [Data Model and Persistence](08_DATA_MODEL_AND_PERSISTENCE_REFERENCE.md)
5. [Local HTTP API](07_LOCAL_HTTP_API_REFERENCE.md)
6. [SDK and Integration Guide](06_SDK_AND_INTEGRATION_GUIDE.md)
7. [Testing, QA, and Validation](15_TESTING_QA_VALIDATION.md)

## Security, privacy, or compliance reviewer

1. [Security, Privacy, and Threat Model](13_SECURITY_PRIVACY_THREAT_MODEL.md)
2. [Privacy Data-Flow Map](34_PRIVACY_DATA_FLOW_MAP.md)
3. [Security Policy](../SECURITY.md) and [Privacy Notice](../PRIVACY.md)
4. [Dependency and Supply-Chain Reference](42_DEPENDENCY_LICENSE_AND_SUPPLY_CHAIN_REFERENCE.md)
5. [Compliance and Procurement Questionnaire](48_COMPLIANCE_AND_PROCUREMENT_QUESTIONNAIRE.md)
6. [Engineering References](ENGINEERING_REFERENCES.md)

## Maintainer or release owner

1. [Maintainer Onboarding Guide](25_MAINTAINER_ONBOARDING_GUIDE.md)
2. [Engineering Decision Record](22_ENGINEERING_DECISION_RECORD.md)
3. [Change Management and Versioning](39_CHANGE_MANAGEMENT_AND_VERSIONING.md)
4. [Build, Release, and Documentation Automation](40_BUILD_RELEASE_AND_DOCUMENTATION_AUTOMATION.md)
5. [Release Packaging Checklist](21_RELEASE_PACKAGING_CHECKLIST.md)
6. [Repository Packaging Guide](REPOSITORY_PACKAGING_GUIDE.md)
7. [Release Signoff Checklist](RELEASE_SIGNOFF_CHECKLIST.md)

## Customer pilot or commercial evaluation

1. [Commercial Pilot and Productization](18_COMMERCIAL_PILOT_AND_PRODUCTIZATION.md)
2. [Customer Onboarding and Pilot Playbook](28_CUSTOMER_ONBOARDING_PLAYBOOK.md)
3. [Demo and Sales Engineering Guide](47_DEMO_SALES_ENGINEERING_GUIDE.md)
4. [Known Limitations and Professional Boundaries](27_KNOWN_LIMITATIONS_AND_PROFESSIONAL_BOUNDARIES.md)
5. [Compliance and Procurement Questionnaire](48_COMPLIANCE_AND_PROCUREMENT_QUESTIONNAIRE.md)

## Verification

Run from the repository root:

```bash
python3 docs/tools/validate_documentation.py --root docs
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. pytest -q -m 'not visual'
```

The [Repository Validation Report](REPOSITORY_VALIDATION_REPORT.md) records the current build's measured results and untested boundaries.
