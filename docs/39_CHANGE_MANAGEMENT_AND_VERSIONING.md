# Change Management and Versioning

## Version policy

Patent Braker releases use semantic-style `major.minor.patch` identifiers even though the local API is not promised as a separately stable public service.

- **Major:** architecture, stored project model, or user workflow changes requiring explicit migration/retraining.
- **Minor:** substantial compatible feature or workflow additions and important corrected behavior.
- **Patch:** contained defect/security/documentation correction with no intended workflow break.

Every published filename, package metadata, `APP_VERSION`, `__version__`, launcher output, release note, validation report, manifest, and documentation version lock must agree.

## Required change record

For every change, record:

- Problem/user request.
- Current behavior and reproduction.
- Intended behavior and acceptance criteria.
- Source files/routes/schemas/UI affected.
- Security/privacy/legal implications.
- Migration/backward-compatibility impact.
- Deterministic tests.
- Rendered interaction tests where applicable.
- Documentation/release-note updates.
- External checks still required.

## Development sequence

1. Reproduce with the smallest safe fixture.
2. Add a failing regression test.
3. Fix the lowest responsible layer.
4. Add adjacent negative/idempotency/concurrency tests.
5. Run focused tests.
6. Run full nonvisual suite.
7. Run rendered UI suite.
8. Inspect screenshots manually.
9. Rebuild clean package.
10. Test extracted archives independently.
11. Update continuity/prompt/decision documentation.

## Schema changes

- Prefer additive optional fields with validated defaults.
- Increment persisted schema version when interpretation changes.
- Implement an allowlisted migration; do not execute arbitrary old content.
- Strip process-only fields.
- Preserve immutable candidate/filing histories.
- Add round-trip and malformed-old-session tests.
- Document rollback/backup procedure.

## Local API changes

- Update server dispatch, browser client, SDK, OpenAPI, endpoint inventories, and examples together.
- Preserve returned ID semantics.
- Keep state-changing endpoints CSRF protected.
- Do not introduce non-loopback binding as a shortcut.
- Add authentication, type-confusion, body-size, and path tests for new routes.

## AI prompt/schema changes

- Prompt and schema are one contract; change both deliberately.
- Preserve status-before-parse behavior and bounded retries.
- Add mocked response fixtures for success, refusal, incomplete, malformed, and provider-cap cases.
- Review prompt injection boundaries.
- Re-evaluate local normalization/quality gates.
- Do not silently relabel heuristic scores as measurements.

## UI changes

- Preserve one clear primary action and progressive disclosure.
- Test 280 through 1440 px and 125–200% scaling.
- Test keyboard/focus and reduced motion.
- Never use unsafe HTML insertion for untrusted text.
- Add a rendered regression for the exact reported defect.

## Deprecation

Compatibility aliases (`Patent_Breaker`/older script spelling) should remain until a documented major release removes them. Deprecations must include warning, migration instructions, and at least one supported release window.

## Release notes

Release notes must state:

- User-visible additions/fixes.
- Data/migration implications.
- Installation/update steps.
- Verification commands.
- Security/privacy changes.
- Known external boundaries.
- Exact checksums and package names in adjacent release evidence.
