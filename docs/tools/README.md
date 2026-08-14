# Validation Tools

The tools in this directory validate the repository documentation and exercise the local SDK against the offline demonstration.

## Documentation validator

Run from the repository root:

```bash
python3 docs/tools/validate_documentation.py --root docs
```

The validator uses only the Python standard library. It checks required files, link targets, balanced Markdown fences, screenshot sequence/signatures, JSON and CSV parseability, Mermaid sources, credential-like patterns, and available checksum manifests.

## Offline SDK smoke

```bash
python3 docs/tools/sdk_smoke_test.py --source .
```

The smoke test creates isolated configuration and data directories, starts Patent Braker without opening a browser, authenticates through the one-time local bootstrap URL, checks the reported version, opens the offline demonstration, verifies atomic and broad components, downloads JSON and Markdown exports, exercises recent-project cleanup, and shuts down the service.

It does not fetch a patent or make an OpenAI request. Runtime dependencies must already be installed in the Python interpreter used to run it.

## Boundaries

- These tools do not prove live model access, account entitlement, billing, quota, latency, or retention settings.
- They do not test current Google Patents or Justia HTML.
- They do not replace the rendered Playwright/Chromium suite.
- They do not establish legal, security, privacy, or accessibility certification.
