# SDK and Integration Guide

## 1. Scope

Patent Braker 5.2.0 exposes an authenticated local HTTP API used by its own browser UI. This documentation includes a reference Python client for automation, testing, and controlled local integration.

This is **not** a remote/public SaaS API. The service must remain bound to `127.0.0.1`. Do not reverse-proxy it, bind it to `0.0.0.0`, or distribute the bootstrap URL.

## 2. Start in SDK mode

```bash
./run_patent_braker.sh --no-open
```

For machine-readable output from Python directly:

```bash
.venv/bin/python -m patent_braker --no-open --print-url
```

The process prints:

```text
PATENT_BRAKER_URL=http://127.0.0.1:PORT/?token=SECRET
```

Treat that URL as a local session secret.

## 3. Python SDK

File:

```text
sdk/python/patent_braker_local_client.py
```

It uses only the Python standard library. It:

- Validates loopback URL and token.
- Follows bootstrap redirect.
- Keeps the HttpOnly cookie in a cookie jar.
- Extracts CSRF token from the application HTML.
- Adds required headers.
- Decodes structured local errors.
- Polls background jobs.
- Exposes case, workstream, candidate, assembly, prior-art, filing, settings, export, and cleanup methods.

### Minimal offline example

```bash
export PATENT_BRAKER_URL='http://127.0.0.1:PORT/?token=SECRET'
python sdk/examples/offline_demo.py
```

### Programmatic use

```python
from patent_braker_local_client import PatentBrakerLocalClient

client = PatentBrakerLocalClient(bootstrap_url)
print(client.status())
case_id = client.create_demo()
case = client.case(case_id)
```

The SDK smoke test completed against the 5.2.0 local server during this documentation build for status, bootstrap authentication, offline demo, case retrieval, JSON export, and Markdown export.

## 4. Authentication model

The initial token URL is exchanged for an HttpOnly `pb_auth` cookie. The application page contains a separate CSRF token in:

```html
<meta name="csrf-token" content="...">
```

Every POST must include:

```http
X-Patent-Braker-CSRF: <token>
Content-Type: application/json
```

The browser/SDK also sends the authentication cookie. GET requests require the cookie except `/health` and bootstrap.

## 5. Job model

Provider and patent-load operations return HTTP 202 with `job_id`. Poll:

```text
GET /api/jobs/{job_id}
```

Terminal states:

- `complete`
- `failed`
- `canceled`
- `timed_out`

A complete job contains `result`. Errors are sanitized. Polling faster than a few hundred milliseconds is unnecessary.

## 6. Recommended automation sequence

1. Bootstrap client.
2. Call `/api/status`.
3. Create/load a case.
4. For patent load, wait for job and use returned case ID.
5. Select claim; wait for analysis job.
6. Read case and choose component IDs.
7. Create workstream.
8. Start generation; wait for job.
9. Reload case and inspect candidate.
10. Review/accept candidate.
11. Create/resolve/accept assembly.
12. Run prior-art or filing jobs as needed.
13. Export record.

## 7. Stability contract

The local API is version-coupled to the web UI. It is documented for 5.2.0 but not promised as a cross-major-version public API. Integrations should:

- Verify `/api/status.version`.
- Reject unexpected versions unless explicitly supported.
- Use IDs returned by the server; never construct them.
- Avoid relying on dictionary ordering.
- Treat unknown response fields as forward-compatible.
- Preserve full case exports before upgrades.

## 8. Security requirements for SDK users

- Run on the same user account/machine.
- Do not write bootstrap URLs to shared logs.
- Do not disable Host/CSRF checks.
- Do not extract or expose the API key through browser automation.
- Do not automate filing or legal conclusions without human review.
- Validate every prior-art URL independently.

## 9. Extension points

Safe extension patterns:

- Read-only dashboards consuming case exports.
- Local test harnesses using offline demo.
- Controlled export transformation.
- Organization-specific pilot checklists.
- Importers that convert trusted internal evidence into manual prior-art references.

Risky/unsupported patterns:

- Remote network exposure.
- Multi-user concurrent access.
- Direct database replacement without migration design.
- Browser extension injection.
- Automated patent filing.
- Treating candidate scores as legal conclusions.
