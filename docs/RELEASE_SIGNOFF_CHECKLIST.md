# Release Signoff Checklist

Use this checklist against the final bytes of a release, not an earlier working tree. Record command output and reviewer identity in the release system used by the repository owner.

## Identity and scope

- [ ] Product name, version, and top-level folder are consistent.
- [ ] Release notes describe the shipped behavior.
- [ ] Source, tests, documentation, screenshots, SDK, schemas, and templates are present.
- [ ] No unsupported authorship, professional-credential, maturity, legal-effect, accessibility-conformance, or security-certification claim is present.

## Credentials and confidential data

- [ ] `OpenAI_API_Key` is empty and mode `0600` if included.
- [ ] `OpenAI_API_Key.example` is tracked and contains no credential.
- [ ] `.gitignore` excludes the live credential and generated/runtime artifacts.
- [ ] Secret scanning finds no credential-like value, private key, password, cookie, token, or bootstrap URL.
- [ ] No customer project, saved session, export, log, diagnostic, browser profile, or local user path is packaged.

## Source and static gates

- [ ] Every Python file parses.
- [ ] Every shell script passes `bash -n`.
- [ ] Browser JavaScript passes `node --check`.
- [ ] TOML, JSON, CSV, SVG, YAML/OpenAPI, Markdown links, Mermaid sources, and PNG files pass applicable structural checks.
- [ ] Runtime requirements are exactly pinned and consistent with `pyproject.toml`.

## Functional gates

- [ ] Deterministic unit, integration, parser, security, state, API-contract, export, and workflow tests pass.
- [ ] Local authenticated service smoke passes with isolated XDG directories.
- [ ] Documentation validator passes.
- [ ] Offline SDK smoke passes without a model request.
- [ ] Rendered-browser tests pass in an identified environment when UI behavior changed.
- [ ] Live provider connectivity is separately identified as passed, failed, or not run.
- [ ] Supported patent-site smoke is separately identified as passed, failed, or not run.

## Security and privacy gates

- [ ] Service still binds only to loopback by default.
- [ ] Bootstrap authentication, HttpOnly cookie, CSRF, Host validation, CSP, path containment, and body limits remain covered.
- [ ] Patent redirect allowlisting and response limits remain covered.
- [ ] Untrusted patent/model text is rendered through safe text nodes.
- [ ] Logs and diagnostics exclude claims, credentials, request headers, tokens, cookies, and provider bodies.
- [ ] SECURITY, PRIVACY, threat model, data-flow map, and professional boundaries agree with the code.

## Documentation and screenshots

- [ ] Root README renders its Mermaid diagrams, tables, links, badges, and all 29 screenshots.
- [ ] Screenshot filenames are descriptive and metadata is stripped.
- [ ] All internal Markdown and HTML links resolve.
- [ ] API routes, schemas, defaults, limits, file paths, and commands match source.
- [ ] Validation claims include commands, dates, results, and explicit exclusions.
- [ ] Manifests are regenerated after the last content change.

## Packaging and extraction

- [ ] ZIP contains one top-level `Patent_Braker/` directory.
- [ ] Archive contains no absolute path, parent traversal, symlink, device, FIFO, or socket.
- [ ] ZIP integrity test passes.
- [ ] Root and documentation manifests verify in an independent extraction.
- [ ] Deterministic tests pass in the independently extracted tree.
- [ ] Final archive size and SHA-256 are recorded outside the archive.

## Current evidence

See [Repository Validation Report](REPOSITORY_VALIDATION_REPORT.md) for this build's measured results and environmental boundaries. A checked item in a release ticket should link to evidence; this template alone is not an attestation.
