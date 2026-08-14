# Limits, Defaults, and Capacity Reference

## Application identity and platform

| Item | Value |
|---|---|
| Name | Patent Braker |
| Subtitle | Patent Strategy & Design-Around Workbench |
| Version | 5.2.0 |
| Minimum Python | 3.10 |
| Default model | `gpt-5.5` |
| Server bind | `127.0.0.1`, dynamically available port |
| Supported patent hosts | `patents.google.com`, `www.google.com`, `patents.justia.com` |

## Input and file limits

| Limit | Value | Reason |
|---|---:|---|
| Claim characters | 60,000 | Prevent unbounded prompt/session/UI load |
| Source URL characters | 4,096 | Bound URL and parser input |
| HTTP request body | 2,000,000 bytes | Local API resource control |
| Persisted session file | 32,000,000 bytes | Bound disk/memory and corrupted input |
| API-key file | 2,048 bytes | Must contain one key only |
| Settings file | 128,000 bytes | Reject abnormal/corrupt input |
| Legacy proposals/component | 100 | Bound historical compatibility payload |
| Strategic patent URLs | 1–8 | Usable multi-patent scope and prompt bounds |

Additional model-specific list/string bounds are encoded in Pydantic schemas under `machine_readable/schemas/`.

## Settings bounds

| Setting | Default | Minimum | Maximum |
|---|---:|---:|---:|
| API request timeout | 180 s | 30 s | 600 s |
| Max output tokens | 16,000 | 1,000 | 32,000 |
| Patent timeout | 60 s | 20 s | 180 s |
| Autosave | true | — | — |

## Patent timing

| Timing | Value |
|---|---:|
| Typical patent load | 3–25 seconds |
| Application hard patent boundary | 70 seconds |

The displayed operation estimate is not a guarantee. DNS, TLS, provider, proxy, and remote-site conditions are external.

## Mapping capacity behavior

- Short claims may use one compact structured response.
- Medium/long claims are divided into contiguous segments based on word/character targets.
- Mapping has a 16,000-token floor and can intentionally expand toward 32,000 once.
- A provider-reported lower cap takes precedence.
- Repeatedly failing segments are subdivided, preserving completed work.
- Optional refinement is best-effort and cannot invalidate a usable first result.

## Job/concurrency behavior

- Provider work is executed through a bounded job manager.
- The product design targets a four-worker upper bound for concurrent provider work.
- Duplicate generation submissions for the same workstream reuse the active job.
- Canceled/timed-out/stale jobs cannot commit late results.
- Completed job records are pruned/expired rather than retained without bound.

## History behavior

- Multiple alternatives are retained; generating a new candidate does not replace earlier candidates.
- Candidate snapshots preserve selected component IDs, objective, constraints, generation number, and timestamps.
- Published documentation/release evidence has explicitly tested five-plus alternatives.
- Project/session and schema bounds still limit pathological unbounded growth.

## UI breakpoints and scaling

CSS media rules include max-widths at 1050, 760, 700, 520, 430, 320, and 280 px, plus `prefers-reduced-motion`. Release validation targets 280/320/360/430/768/1024/1440 px and 125/150/200% text scaling.

## Security-related limits

- Loopback-only host/bind validation.
- One-time bootstrap token.
- HttpOnly SameSite authentication cookie.
- Separate CSRF token.
- Host-header allowlist.
- Static asset path containment.
- Request body and session file bounds.
- Allowlisted patent schemes/hosts and redirect revalidation.

## Changing a limit

Do not change a constant in isolation. Review:

1. Source constant/config/schema.
2. UI field bounds and help text.
3. HTTP body limits.
4. prompt/token/timeout behavior.
5. persistence and migration.
6. performance and denial-of-service implications.
7. tests and documentation.
8. target-machine validation.
