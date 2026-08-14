# Contributing to Patent Braker

Patent Braker handles patent text, engineering hypotheses, source links, and model-assisted work product. Contributions must preserve the product's local security boundary, explicit uncertainty, exact-text claim handling, and immutable review history.

## Before opening a change

1. Read the [Developer Setup and Codebase Guide](docs/05_DEVELOPER_SETUP_AND_CODEBASE_GUIDE.md).
2. Review the [System Architecture](docs/04_SYSTEM_ARCHITECTURE.md), [Threat Model](docs/13_SECURITY_PRIVACY_THREAT_MODEL.md), and [Professional Boundaries](docs/27_KNOWN_LIMITATIONS_AND_PROFESSIONAL_BOUNDARIES.md).
3. Search existing issues and change records before proposing a duplicate design.
4. Never include a real API key, confidential patent matter, customer project, bootstrap URL, cookie, CSRF token, provider response body, or unredacted diagnostic.

## Development environment

```bash
python3 -m venv .venv-dev
. .venv-dev/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
cp OpenAI_API_Key.example OpenAI_API_Key
chmod 600 OpenAI_API_Key
```

An empty key is sufficient for the deterministic suite and offline demonstration.

## Engineering rules

- Treat patent pages, project files, model output, and every browser field as untrusted input.
- Preserve the loopback-only default and the authenticated same-origin API boundary.
- Require authentication and CSRF validation for every state-changing route.
- Bound new network, file, collection, and model-output inputs.
- Validate provider output through explicit schemas before state mutation.
- Keep selected-lever and candidate-generation inputs immutable after submission.
- Do not silently discard candidate history or resolve assembly conflicts.
- Do not interpolate untrusted text as HTML or executable browser code.
- Do not log claims, keys, request headers, bootstrap URLs, cookies, tokens, or provider bodies.
- Distinguish implemented behavior, measured evidence, assumptions, and recommendations.
- Do not market output as legal advice, exhaustive prior art, guaranteed feasibility, non-infringement, patentability, or issuance.

## Required checks

Run before requesting review:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. pytest -q -m 'not visual'
node --check patent_braker/web/app.js
for script in ./*.sh docs/tools/*.sh; do bash -n "$script"; done
python3 docs/tools/validate_documentation.py --root docs
```

Run rendered-browser checks when UI structure, focus, responsive behavior, or visual copy changes:

```bash
PATENT_BRAKER_RUN_VISUAL=1 PYTHONPATH=. pytest -q -m visual
```

Run `./verify_installation.sh --api` only with a deliberately configured development key. It makes a live provider request.

## Change documentation

Update the same pull request when behavior changes:

| Change | Required documentation |
|---|---|
| Route or payload | Local API reference, OpenAPI file, SDK client/examples, endpoint inventory, tests |
| Persistent schema | Data model, JSON schema, migration behavior, project examples, tests |
| Model operation | Runtime prompt reference, result schema, limits/failures, mocked tests |
| Security or data flow | Threat model, privacy map, SECURITY/PRIVACY, regression tests |
| User workflow | README, user guide, UI/UX spec, screenshots where material |
| Installer or maintenance | Deployment guide, command reference, troubleshooting, tests |
| Release | Version constants, notes, validation report, manifests, archive checks |

## Review evidence

A review request should state:

- The problem and affected user workflow.
- The code paths and trust boundaries changed.
- Test commands and exact results.
- Any untested platform, live-account, patent-site, or browser boundary.
- Data migration and rollback implications.
- Documentation and screenshots updated.

Avoid unsupported maturity, security, legal, accessibility, performance, or authorship claims. Evidence should be reproducible from the repository whenever practical.
