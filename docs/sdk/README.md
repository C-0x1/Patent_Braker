# Patent Braker 5.2.0 Local Python SDK

This standard-library-only reference client automates the authenticated loopback HTTP interface of one running Patent Braker instance.

## Scope

- Same-computer use only.
- Requires the complete one-time launch URL printed by Patent Braker.
- Maintains the HttpOnly authentication cookie in a private in-memory cookie jar.
- Extracts the CSRF token from the authenticated application page.
- Supports status/settings, recent projects, cases, jobs, workstreams, candidates, assembly, strategy, prior art, filing packages, and exports.

It is not a cloud/public API client, not a supported way to expose Patent Braker to a network, and not guaranteed cross-version compatible.

## Files

```text
sdk/
├── README.md
├── openapi.yaml
├── python/
│   └── patent_braker_local_client.py
└── examples/
    ├── offline_demo.py
    ├── manual_case.py
    ├── workstream_candidate.py
    ├── export_project.py
    └── full_workflow.py
```

## Quick start

1. Start Patent Braker with `./run_patent_braker.sh --no-open` so the authenticated URL is printed.
2. Copy the complete URL from the terminal.
3. Run:

```bash
python sdk/examples/offline_demo.py 'http://127.0.0.1:PORT/?token=ONE_TIME_TOKEN'
```

The URL is a credential. Do not post it publicly or store it in source control.

## Import

```python
import sys
sys.path.insert(0, "/path/to/Patent_Braker/docs/sdk/python")
from patent_braker_local_client import PatentBrakerLocalClient

client = PatentBrakerLocalClient.from_launch_url(launch_url)
```

## Job pattern

```python
job_id = client.analyze(case_id)
client.wait_job(job_id, timeout=1800)
case = client.case(case_id)
```

Always re-fetch the canonical case after completion. Stop polling terminal job states.

## Stability

The client is version-locked to 5.2.0. Check `/health` or `status()` before automation and fail closed on an unexpected version.

## Security

- Never bind the service to a LAN/WAN interface.
- Never copy the API key into SDK code.
- Never log bootstrap URLs, cookies, CSRF tokens, claims, or provider bodies.
- Use one client per launched instance.
- Prefer typed/domain validation in production integrations rather than trusting arbitrary dict fields.
