# Build, Release, and Documentation Automation

## Release inputs

- Clean source tree.
- Exact `requirements.txt`/`pyproject.toml` pins.
- Empty `OpenAI_API_Key` mode `0600`.
- Updated version constants and release notes.
- Green deterministic and rendered suites.
- Updated customer/developer documentation.

## Canonical build sequence

1. Work in a clean staging directory, not the developer’s active runtime folder.
2. Copy only allowlisted release files.
3. Remove `.git`, `.venv`, caches, bytecode, logs, sessions, diagnostics, build/dist, and egg-info.
4. Normalize required Unix modes: secret placeholder `0600`, shell helpers `0755`, ordinary files `0644`, directories `0755` or stricter as intended.
5. Generate internal `SHA256SUMS.txt` excluding itself and the intentionally empty key.
6. Run strict release-tree verifier.
7. Run tests/static/package checks.
8. Build ZIP and TAR.GZ with one top-level `Patent_Braker` directory.
9. Inspect archive paths/types before extraction.
10. Extract into separate fresh directories.
11. Repeat verification/tests in each extracted tree.
12. Compare path sets, file bytes, and Unix modes.
13. Generate external archive checksums and final attestation.

## Static gates

- Python AST parsing and compilation.
- Bash `-n` for every script.
- Node `--check` for browser JavaScript.
- TOML and SVG parsing.
- Exact dependency consistency.
- PEP 517 wheel build and package-data inspection.
- Internal manifest coverage.
- Secret scan.
- Dangerous browser primitive scan.
- No Qt/embedded-browser/GPU dependencies.

## Dynamic gates

- Full deterministic/unit/integration/security suite.
- Local authenticated service smoke.
- Complete claim parser fixtures.
- Mixed-lever Save-and-generate regression.
- Immutable history and assembly.
- Strategy/evidence/filing mocked-provider workflows.
- Recent-project maintenance.
- JSON/Markdown exports.
- Actual Chromium viewport/scaling/focus workflows.

## Documentation build sequence

1. Lock documentation to one source release and repository state.
2. Generate source/symbol/function/endpoint/schema/dependency/test/design-token inventories.
3. Regenerate version-critical prompt, schema, and configuration references from executable source.
4. Retain current, reproducible validation evidence and remove superseded evidence.
5. Generate file-by-file and schema-field catalogs.
6. Validate Markdown structure and local links.
7. Parse every JSON/CSV/YAML artifact.
8. Compile SDK/examples and run a localhost SDK smoke.
9. Scan for secrets and unintended customer data.
10. Generate documentation manifest.
11. Package the unified repository with one top-level `Patent_Braker` directory.
12. Extract and revalidate the packaged repository independently.
13. Publish the archive checksum with the release record.

## Reproducibility caveats

Archive byte-for-byte reproducibility requires deterministic timestamps, file ordering, permissions, ownership metadata, compression settings, and tool versions. Tree-level equivalence is established by the internal checksum manifest; builds requiring identical archive bytes must additionally normalize archive metadata and compression-tool versions.

## Suggested CI jobs

- `lint-static`: parse/compile/shell/node/TOML/SVG/security scans.
- `unit-integration`: nonvisual pytest.
- `rendered-ui`: Playwright/Chromium in controlled environment.
- `package`: clean staging, manifests, wheel, archives.
- `extract-verify-zip` and `extract-verify-tar`.
- `documentation`: generate/validate/package docs.
- `artifact-attestation`: checksums, SBOM/license inventory, signed provenance if organization supports it.

## Release approval roles

At minimum:

- Engineer approves code/test evidence.
- Product/UX reviewer approves interaction and copy.
- Security/privacy reviewer approves changed data flows.
- Patent professional reviews claims/marketing boundaries.
- Release owner approves checksums, package naming, and customer instructions.
