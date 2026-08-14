# Documentation Maintenance Guide

Patent Braker documentation is a maintained engineering deliverable. Every behavioral claim must be traceable to executable source, a contract, a test, or a clearly labeled operational recommendation. Update documentation in the same change that modifies behavior.

## Authority hierarchy

When two sources disagree, resolve the discrepancy using this order:

1. Executable source and passing tests for implemented behavior.
2. Pydantic models, route dispatch, and persistence code for data and API contracts.
3. Current release validation results for what was actually checked.
4. Engineering decisions and requirements for design intent.
5. Narrative documentation for explanation and operator guidance.

Record unresolved conflicts as issues. Do not preserve a known-inaccurate statement for continuity.

## Required updates by change type

| Change | Required documentation and evidence |
|---|---|
| User workflow | User guide, UI specification, product requirements, FAQ, onboarding, screenshots, rendered tests |
| Route or payload | API reference, SDK, OpenAPI, endpoint inventory, examples, authentication tests |
| Schema or persistence | Data reference, generated schemas, field catalog, migration notes, round-trip tests |
| Provider operation | AI-system reference, prompt inventory, schemas, limits, errors, mocked-provider tests |
| Security or data flow | Threat model, privacy map, `SECURITY.md`, `PRIVACY.md`, abuse-case tests |
| Installer or administration | Deployment guide, command reference, troubleshooting, support runbook |
| Release process | Release checklist, automation guide, validation report, checksum manifest |
| Design decision | Engineering decision record, requirements traceability, relevant diagrams |

## Evidence rules

- Describe only checks that were actually executed against the identified tree or archive.
- Include exact commands, environment constraints, result counts, and known exclusions.
- Never describe a self-authored summary as an independent audit.
- Do not retain obsolete logs, local usernames, machine paths, credentials, customer matter data, or screenshots unrelated to current product behavior.
- Keep runtime OpenAI integration documentation because it defines functional behavior; distinguish it from project-development provenance.
- Regenerate derived catalogs from executable source rather than copying stale snapshots.
- Keep generated artifacts reproducible or document the tool and version needed to rebuild them.

## Link and structure rules

- Use relative Markdown links for repository-local documents and files.
- Prefer the canonical source file over a duplicate snapshot.
- Use stable, descriptive screenshot filenames and useful alternative text.
- Balance every code fence and assign a language where practical.
- Keep Mermaid source under `docs/diagrams/` and embed only diagrams that explain a material relationship.
- Avoid absolute developer-machine paths in examples; use `/path/to/Patent_Braker` when an absolute placeholder is necessary.

## Review checklist

- [ ] Product version and identity agree across source, package metadata, README, and release notes.
- [ ] Every referenced local file exists and every anchor resolves where checked.
- [ ] Markdown fences are balanced; JSON, CSV, YAML, TOML, SVG, and Mermaid sources parse where supported.
- [ ] Commands state prerequisites, side effects, and destructive behavior.
- [ ] No live API key, customer project content, local username, or reusable local-service token appears.
- [ ] Implemented behavior is distinguished from recommendations and future work.
- [ ] Legal, security, privacy, and provider boundaries are explicit and accurate.
- [ ] API examples match current routes, authentication, payloads, and field names.
- [ ] Screenshots reflect the current UI and contain no sensitive information.
- [ ] Machine-readable inventories and checksum manifests were regenerated from the release tree.
- [ ] The documentation validator and nonvisual product test suite pass.
- [ ] The final archive extracts beneath one `Patent_Braker/` root and passes the post-extraction checks.

## Release sign-off

Complete [`RELEASE_SIGNOFF_CHECKLIST.md`](RELEASE_SIGNOFF_CHECKLIST.md) and update [`REPOSITORY_VALIDATION_REPORT.md`](REPOSITORY_VALIDATION_REPORT.md) for every published repository archive. The checksum manifest is the integrity authority for files inside the extracted tree; the separately reported archive SHA-256 identifies the compressed delivery artifact.
