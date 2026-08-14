# Support Escalation Checklist

## Severity model

- **S1 — Security/data-loss emergency:** secret exposure, unauthorized non-loopback access, project corruption affecting all recoveries, destructive cleanup outside sessions directory.
- **S2 — Core workflow blocked:** application will not launch, authentication loop, complete claims consistently truncated, all mapping/generation fails, saved projects cannot be opened.
- **S3 — Major degradation:** one provider/site workflow fails but manual fallback works; specific assembly/prior-art/filing feature blocked; severe visual/accessibility defect.
- **S4 — Minor/cosmetic/question:** wording, isolated layout issue, enhancement request, usage clarification.

## Minimum evidence before escalation

Record without exposing secrets or unnecessary claim content:

1. Patent Braker version (`./run_patent_braker.sh --version`).
2. Ubuntu version/architecture.
3. Exact command used.
4. Time and timezone of incident.
5. Workflow stage and action.
6. User-safe error text exactly as displayed.
7. Whether offline demo works.
8. Whether manual claim fallback works.
9. Result of local/UI/API verification separately.
10. Whether issue reproduces after restart and with a synthetic claim.
11. Browser name/version and viewport/zoom for visual issues.
12. Privacy-filtered diagnostics path.
13. Whether a backup exists before any repair/clear action.

## Safe diagnostic commands

```bash
./run_patent_braker.sh --version
./verify_installation.sh
./verify_installation.sh --ui
./verify_installation.sh --api
./verify_installation.sh --diagnostics
```

Review diagnostics before sharing. Never attach `OpenAI_API_Key`.

## Triage sequence

1. **Protect data:** stop destructive actions; back up sessions.
2. **Separate local from external:** test offline demo and local verifier.
3. **Separate provider:** run `--api` with a small request.
4. **Separate patent source:** paste the complete claim manually.
5. **Separate project-specific data:** reproduce with `sample_claim.txt` in a new project.
6. **Check version/folder:** ensure the user is not launching an older extraction.
7. **Repair runtime:** use `--repair` only after backup.
8. **Collect privacy-filtered evidence.**
9. **Escalate with severity and reproducible steps.**

## Incident-specific questions

### Claim truncation

- Which URL/provider?
- Which claim number?
- Does the displayed claim stop at a paragraph break or next claim?
- Does manual paste contain the full claim?
- Preserve a sanitized HTML fixture if permitted.

### Mapping/output failure

- Claim word/character count.
- Compact or staged mode shown.
- Current segment/attempt/output ceiling.
- Incomplete reason or validation category.
- Did a valid partial map remain?

### Workstream failure

- Did selected lever chips carry into the modal?
- Returned workstream ID.
- Network request path/status if developer tools are permitted.
- Did duplicate clicks occur?
- Is an active job already present?

### Visual defect

- Screenshot with sensitive text replaced.
- Viewport dimensions, browser zoom, OS text scale.
- Keyboard/focus sequence.
- Console/resource errors.

### Recent-project cleanup

- Was app stopped?
- Dry-run output.
- Sessions directory path.
- Were any symlinks/special files present?
- Backup location.

## Escalation package template

```text
Severity:
Customer/pilot:
Patent Braker version:
Ubuntu/architecture:
Browser/version:
Time/timezone:
Workflow:
Expected behavior:
Observed behavior:
Exact safe error:
Reproduction steps:
Offline demo result:
Manual fallback result:
verify result:
verify --ui result:
verify --api result:
Diagnostics attached and reviewed: yes/no
Sensitive data removed: yes/no
Backup created: yes/no/not applicable
Business impact:
```
