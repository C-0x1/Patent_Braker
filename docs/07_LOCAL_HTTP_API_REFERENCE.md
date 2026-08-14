# Local HTTP API Reference

## 1. Conventions

- Base URL: `http://127.0.0.1:<port>`.
- Authentication: `pb_auth` HttpOnly cookie acquired through `/?token=...`.
- CSRF: `X-Patent-Braker-CSRF` required for every POST.
- Request content: one UTF-8 JSON object, maximum 2 MB.
- Responses: JSON objects except application shell/assets and export attachments.
- Cache: API/HTML responses use `no-store`; static assets may cache for one hour.
- Error shape: `{"error":"human-readable message"}`.
- Background operations: HTTP 202 + `job_id`.

The machine-readable inventory is in `machine_readable/http_endpoints.csv`. A descriptive OpenAPI file is in `sdk/openapi.yaml`.

## 2. Unauthenticated endpoints

### GET `/health`

Returns:

```json
{"ok":true,"version":"5.2.0"}
```

Used by launcher, instance validation, and diagnostics.

### GET `/?token={bootstrap_token}`

On valid token:

- Constant-time compare.
- `303 See Other` to `/`.
- `Set-Cookie: pb_auth=...; Path=/; HttpOnly; SameSite=Strict; Max-Age=43200`.
- `Cache-Control: no-store`.

Invalid token does not authenticate.

## 3. Authenticated application shell and static assets

### GET `/`

Returns the packaged application shell after the bootstrap exchange has established the private `pb_auth` cookie. The HTML contains the per-process CSRF metadata used by the browser client. The response is private, authenticated, and not intended for public hosting.

### GET `/assets/{path}`

Returns authenticated packaged front-end assets such as `app.css` and `app.js`. Path resolution remains inside the packaged web-asset directory; traversal attempts are rejected. Static assets may use a bounded one-hour cache while the application shell and API responses remain `no-store`.

## 4. Status and settings

### GET `/api/status`

Fields: app name, subtitle, version, model, API-key readiness/message, legal notice, native reader flag, graphics dependency.

### GET `/api/settings`

Returns model, API timeout, max output tokens, patent timeout, autosave.

### POST `/api/settings`

Example:

```json
{
  "model":"gpt-5.5",
  "timeout_seconds":180,
  "max_output_tokens":16000,
  "patent_timeout_seconds":60,
  "autosave_sessions":true
}
```

Types are strict; integers are clamped to documented bounds. Model names cannot contain spaces or start with `sk-`.

### POST `/api/connection-test`

Returns `202 {"job_id":"..."}`. The job makes a small live OpenAI request.

### POST `/api/shutdown`

Returns confirmation and stops the server asynchronously.

## 5. Recent sessions

### GET `/api/recent-sessions`

Returns bounded metadata, not full project data.

### POST `/api/cases/recent`

```json
{"filename":"safe-session-name.json"}
```

Loads only a safe regular file contained in the sessions directory.

### POST `/api/recent-sessions/clear`

Deletes only eligible regular project JSON files and returns removed/skipped details.

## 6. Case creation

### POST `/api/cases/demo`

Creates the complete offline demo. No body fields.

### POST `/api/cases/manual`

```json
{
  "claim_text":"1. A complete claim ...",
  "source_url":""
}
```

Claim must normalize to at least 35 characters and no more than 60,000.

### POST `/api/patents/load`

```json
{"url":"https://patents.google.com/patent/US..."}
```

Returns patent-load job. Completed result contains `case_id` and `claim_count`.

### POST `/api/strategic/start`

```json
{
  "patent_urls":["https://patents.google.com/patent/US..."],
  "end_goal":"At least 20 characters describing the product/process goal.",
  "infringement_concern":"At least 10 characters describing the concern.",
  "must_preserve":"optional",
  "constraints":"optional",
  "jurisdictions":"optional",
  "timing":"optional",
  "team_context":"optional"
}
```

One to eight URLs.

## 7. Case read/export

### GET `/api/cases/{case_id}`

Returns complete public project state. See `reference/demo_project_public.json`.

### GET `/api/cases/{case_id}/export.json`

Downloads `Patent_Braker_case_<claim>.json`.

### GET `/api/cases/{case_id}/export.md`

Downloads a Markdown engineering record.

## 8. Claim selection and analysis

### POST `/api/cases/{case_id}/select-claim`

```json
{"claim_number":1}
```

Selects exact reconstructed text and starts mapping. Returns case/job IDs.

### POST `/api/cases/{case_id}/analyze`

Starts or reuses active analysis for current claim.

## 9. Legacy single-lever routes

Retained for older saved/UI workflows:

- POST `/api/cases/{case_id}/workarounds` with `component_id`.
- POST `/api/cases/{case_id}/explanations` with component, proposal index, and subject.

New integrations should prefer workstreams/candidates.

## 10. Workstreams

### POST `/api/cases/{case_id}/workstreams`

```json
{
  "name":"Alternative sensing architecture",
  "component_ids":[2,5,14,50,54],
  "objective":"Preserve distance estimation with lower power.",
  "constraints":"No optical emitter; existing control interface must remain."
}
```

The list must have 1–40 unique integers.

### POST `/api/cases/{case_id}/workstreams/{workstream_id}/update`

Any subset of:

```json
{
  "name":"...",
  "component_ids":[...],
  "objective":"...",
  "constraints":"...",
  "status":"active|paused|complete|archived"
}
```

### POST `/api/cases/{case_id}/workstreams/{workstream_id}/generate`

Starts coordinated generation. If the same plan already has a queued/running generation, returns the existing ID with `reused:true`.

## 11. Candidates

### POST `/api/cases/{case_id}/candidates/{candidate_id}/review`

```json
{"status":"accepted","notes":"Prototype after latency test."}
```

Status is review, accepted, or rejected.

### POST `/api/cases/{case_id}/candidates/{candidate_id}/explain`

```json
{"subject":"removed|inserted|combined"}
```

May return cached explanation immediately or a job ID.

## 12. Assemblies

### POST `/api/cases/{case_id}/assemblies`

```json
{"name":"Combined sensing claim","candidate_ids":["candidate-...","candidate-..."]}
```

### POST `/api/cases/{case_id}/assemblies/{assembly_id}/resolve`

Candidate resolution:

```json
{"conflict_id":"conflict-...","resolution":"candidate","candidate_id":"candidate-...","custom_text":""}
```

Custom resolution:

```json
{"conflict_id":"conflict-...","resolution":"custom","candidate_id":"","custom_text":"exact replacement wording"}
```

Original resolution:

```json
{"conflict_id":"conflict-...","resolution":"original","candidate_id":"","custom_text":""}
```

### POST `/api/cases/{case_id}/assemblies/{assembly_id}/accept`

Requires zero unresolved conflicts.

## 13. Strategy recommendation to plan

### POST `/api/cases/{case_id}/strategic/{report_id}/workstream`

```json
{"recommendation_index":0,"component_ids":[1,4,9]}
```

Creates a normal workstream using the recommendation’s name/objective/constraints and the chosen mapped components.

## 14. Prior art

### POST `/api/cases/{case_id}/prior-art/discover`

Original claim:

```json
{"basis":"original_claim","assembly_id":"","custom_claim":"","custom_focus":"","depth":"standard"}
```

Assembly:

```json
{"basis":"assembly","assembly_id":"assembly-...","custom_focus":"focus on distributed acoustic sensing","depth":"deep"}
```

Custom:

```json
{"basis":"custom","custom_claim":"...","custom_focus":"...","depth":"quick"}
```

### POST `/api/cases/{case_id}/prior-art/{report_id}/references`

Body:

```json
{"reference": { /* exact PriorArtReference schema */ }}
```

See `machine_readable/schemas/PriorArtReference.schema.json`.

## 15. Filing readiness

### POST `/api/cases/{case_id}/filing/build`

```json
{
  "assembly_id":"assembly-...",
  "prior_art_report_ids":["priorart-..."],
  "user_context":"Inventor and prototype facts",
  "revision_request":""
}
```

Assembly must be accepted.

### POST `/api/cases/{case_id}/filing/{package_id}/revise`

```json
{
  "assembly_id":"",
  "prior_art_report_ids":["priorart-..."],
  "user_context":"updated facts",
  "revision_request":"Strengthen enablement and add acoustic embodiments."
}
```

An empty assembly ID inherits the parent assembly. Revision request is required.

## 16. Jobs

### GET `/api/jobs/{job_id}`

Representative fields:

```json
{
  "id":"...",
  "kind":"claim_analysis",
  "title":"Mapping the complete claim from first principles",
  "status":"running",
  "progress":42,
  "stage":"Mapping atomic section 2 of 4",
  "detail":"...",
  "elapsed_seconds":51,
  "typical_min_seconds":45,
  "typical_max_seconds":720,
  "estimated_remaining_seconds":669,
  "hard_timeout_remaining_seconds":1200,
  "result":null,
  "error":""
}
```

### POST `/api/jobs/{job_id}/cancel`

Sets cancel event. Transport calls may return only after their own network timeout, but the late result is discarded.

## 17. HTTP status expectations

- 200: successful read/mutation or cached result.
- 201: created case/workstream/assembly/manual reference.
- 202: accepted background task.
- 204: empty favicon response.
- 303: successful bootstrap redirect.
- 400: validation, host, or malformed request.
- 401: missing/invalid auth cookie.
- 403: CSRF failure.
- 404: unknown route/case/job/resource.
- 500: sanitized unexpected local failure.
