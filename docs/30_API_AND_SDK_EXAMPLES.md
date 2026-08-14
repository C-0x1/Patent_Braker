# Local API and Python SDK Examples

Patent Braker’s local API is intended for the packaged browser client and controlled same-computer automation. It is not a public network API. The port and bootstrap token change at launch.

## Authentication sequence

1. Start Patent Braker.
2. Obtain the complete launch URL printed by the terminal, containing `?token=...`.
3. Exchange the one-time token for the HttpOnly authentication cookie.
4. Read the CSRF token embedded in the authenticated application page.
5. Send the CSRF header on every state-changing request.

The included Python client performs this sequence.

## Python client setup

```python
import sys
sys.path.insert(0, "/path/to/Patent_Braker/docs/sdk/python")
from patent_braker_local_client import PatentBrakerLocalClient

client = PatentBrakerLocalClient.from_launch_url(
    "http://127.0.0.1:49152/?token=<one-time-bootstrap-token>"
)
print(client.status())
```

Do not log or reuse the bootstrap token after exchange.

## Create and inspect the offline demo

```python
case_id = client.create_demo()
case = client.case(case_id)
print((case.get("patent") or {}).get("title", "Offline demo"))
print(case["claim_text"])
print(len(case["analysis"]["components"]))
print(len(case["analysis"].get("broad_components", [])))
```

The case endpoint returns the public case object directly; there is no enclosing `case` key.

## Create a manual claim project

```python
claim = """1. A system comprising: a sensor configured to produce a signal; and a controller configured to transform the signal into an output."""
case_id = client.create_manual(claim)
case = client.case(case_id)
```

Manual creation stores the claim. Start live mapping explicitly:

```python
job_id = client.analyze(case_id)
client.wait_job(job_id, timeout=1200, poll_interval=0.75)
case = client.case(case_id)
```

## Wait for a background job

```python
result = client.wait_job(job_id, timeout=900, poll_interval=0.5)
print(result.status)
```

Treat `failed`, `canceled`, and `timed_out` as terminal. Re-fetch the canonical case after completion.

## Create a mixed granular/broad design plan

```python
analysis = client.case(case_id)["analysis"]
granular = analysis["components"]
broad = analysis.get("broad_components", [])

granular_id = granular[0]["id"]
broad_id = broad[0]["id"]

workstream = client.create_workstream(
    case_id,
    name="Alternative signal-processing architecture",
    component_ids=[granular_id, broad_id],
    objective="Preserve the useful output while using a materially different sensing and processing mechanism.",
    constraints="Avoid specialized consumables; tolerate a 10 percent latency increase.",
)
print(workstream["id"])
```

The route payload uses `component_ids`; the returned domain object stores them as `selected_component_ids`. Use the returned workstream `id`; never invent an ID or use `undefined`.

## Generate and review a candidate

```python
submitted = client.generate_candidate(case_id, workstream["id"])
client.wait_job(str(submitted["job_id"]), timeout=1800)
case = client.case(case_id)

candidate = max(
    (c for c in case["candidates"].values() if c["workstream_id"] == workstream["id"]),
    key=lambda c: c["generation_number"],
)
client.review_candidate(
    case_id,
    candidate["id"],
    status="accepted",
    notes="Accepted for assembly after engineering and attorney review.",
)
```

The canonical candidate fields are `id`, `status`, and `review_notes`.

## Create and resolve an assembly

```python
case = client.case(case_id)
accepted = [
    c["id"]
    for c in case["candidates"].values()
    if c["status"] == "accepted"
]
assembly = client.create_assembly(
    case_id,
    name="Integrated candidate claim",
    candidate_ids=accepted,
)

for conflict in assembly.get("conflicts", []):
    # This chooses the first option only as a code illustration. A professional
    # reviewer must select the appropriate resolution.
    option = conflict["options"][0]
    assembly = client.resolve_assembly(
        case_id,
        assembly["id"],
        conflict_id=conflict["id"],
        resolution="candidate",
        candidate_id=option["candidate_id"],
    )

if all(c.get("resolution") != "unresolved" for c in assembly.get("conflicts", [])):
    assembly = client.accept_assembly(case_id, assembly["id"])
```

## Add a manual prior-art reference

The report must already exist. Canonical `PriorArtReference` fields include `source_type`, `url`, `novelty_concern`, and `verification_notes`:

```python
reference = {
    "title": "Example reference",
    "source_type": "patent",
    "identifier": "US-EXAMPLE",
    "url": "https://patents.google.com/patent/US0000000A1/en",
    "publication_date": "2001-01-01",
    "summary": "Verify the source document and complete context.",
    "mapped_features": ["sensor", "controller"],
    "relevance": "Potentially relevant to the broad architecture.",
    "novelty_concern": "May disclose portions of the architecture; full mapping required.",
    "verification_notes": "Manually added. Dates and disclosure require attorney/searcher verification."
}
updated_report = client.add_manual_reference(case_id, report_id, reference)
```

## Build and revise a filing package

```python
job_id = client.build_filing_package(
    case_id,
    assembly_id=assembly["id"],
    title_hint="Alternative sensing and control architecture",
    inventor_context="Technical context supplied and verified by the inventors.",
    drafting_instructions="Provide apparatus and method claim families for review.",
)
client.wait_job(job_id, timeout=2400)

case = client.case(case_id)
package_record = max(case["filing_packages"].values(), key=lambda p: p["created_at"])

job_id = client.revise_filing_package(
    case_id,
    package_record["id"],
    revision_focus="enablement",
    user_feedback="Add calibration, error-handling, and alternative sensor embodiments.",
)
client.wait_job(job_id, timeout=2400)
```

## Export

```python
from pathlib import Path
Path("project.json").write_bytes(client.export_json(case_id))
Path("project.md").write_bytes(client.export_markdown(case_id))
```

## Raw HTTP illustration

Because the auth cookie is HttpOnly and the CSRF token is dynamic, raw `curl` is intentionally less convenient. Use a private cookie jar and avoid shell history containing the token:

```bash
COOKIE_JAR="$(mktemp)"
chmod 600 "$COOKIE_JAR"
curl -sS -L -c "$COOKIE_JAR" -b "$COOKIE_JAR" \
  'http://127.0.0.1:<port>/?token=<bootstrap-token>' >/dev/null
curl -sS -b "$COOKIE_JAR" 'http://127.0.0.1:<port>/api/status'
rm -f "$COOKIE_JAR"
```

## Integrator rules

- Display only user-safe server errors; do not expose raw provider bodies.
- Stop polling terminal jobs.
- Re-fetch the case after completion.
- Do not mutate session JSON directly while the app runs.
- Preserve returned IDs exactly.
- Avoid duplicate concurrent submissions even though the server also deduplicates plan generation.
- Treat the local API as version-coupled to 5.2.0.
