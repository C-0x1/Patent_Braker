# Privacy and Data-Flow Map

## Data categories

| Category | Examples | Primary location/transmission |
|---|---|---|
| Secret credential | OpenAI API key | Local `OpenAI_API_Key`; sent by SDK to OpenAI over TLS |
| Patent source data | URLs, HTML-derived title/abstract/claims | Fetched from allowlisted patent sites; normalized project data stored locally |
| User technical data | Pasted claims, objectives, constraints, goals | Local project; selected content sent to OpenAI for requested operations |
| Generated work product | Maps, candidates, explanations, strategy, evidence leads, drafts | Returned from OpenAI; stored locally in project sessions |
| Evidence metadata | Prior-art URLs, identifiers, excerpts, notes | Local project; selected context may be sent to OpenAI |
| Operational metadata | Job IDs, timings, status, error category | Process memory; limited safe logs/local state |
| Settings | Model, timeouts, token ceiling, autosave | Owner-local XDG config file |
| Logs/diagnostics | Version, paths, safe error/health metadata | Owner-local data/log directories; share only after review |
| Exports | JSON/Markdown engineering record | User-selected download destination/browser handling |

## Principal flow

```text
User/browser
    │ loopback HTTP + auth cookie + CSRF
    ▼
Patent Braker Python service (127.0.0.1 only)
    ├── reads API key from local file
    ├── reads/writes owner-local settings and project JSON
    ├── fetches allowlisted patent HTML over HTTPS
    └── sends operation-specific patent/user context to OpenAI over HTTPS
              │
              ▼
        structured model response
              │
              ▼
    local validation, normalization, project persistence, browser display/export
```

## Local paths

- Key: `<extracted-app>/OpenAI_API_Key`.
- Config: `${XDG_CONFIG_HOME:-$HOME/.config}/Patent_Braker/settings.json`.
- Data: `${XDG_DATA_HOME:-$HOME/.local/share}/Patent_Braker/`.
- Projects: data `sessions/`.
- Logs: data `logs/`.
- Diagnostics/runtime metadata: owner-local Patent Braker data paths.

Private directories and files are created with restrictive modes where the operating system permits.

## Browser boundary

The browser receives project content needed for display through authenticated loopback API responses. The API key is not placed in JavaScript. The bootstrap token is one-time, exchanged for an HttpOnly SameSite cookie, and removed from the visible URL through redirect. State-changing API calls require a separate CSRF token.

No application browser localStorage/sessionStorage is used for project persistence. Closing the tab does not erase owner-local project files.

## Patent-source boundary

Only allowlisted Google Patents/Justia HTTPS hosts are accepted. Redirect destinations are revalidated. HTML is bounded and parsed locally. A source provider sees the customer’s IP/network request and requested URL according to that provider’s policies.

## OpenAI boundary

For a requested AI operation, Patent Braker can transmit:

- The selected complete claim and limited related context.
- Selected atomic/broad lever text and metadata.
- User objective and constraints.
- Prior candidate summaries/anti-duplication context.
- Multi-patent goals and extracted claim context for strategy.
- Search directions and evidence context for prior art.
- Accepted assembly, evidence records, and drafting instructions for filing packages.

Requests use `store=False`, but the customer must review OpenAI’s current contract, account settings, retention, abuse-monitoring, regional, and enterprise terms. The application setting does not replace those contractual controls.

## Retention and deletion

- Autosave retains projects until the user deletes them or the underlying account/storage is removed.
- **Clear recent projects** removes direct regular JSON project files in the sessions directory; it does not delete API key, settings, logs, diagnostics, or exports.
- Exports are outside the application’s controlled session directory and must be managed separately.
- Backups retain data until the customer deletes them.
- OpenAI/patent-site retention is governed by those services and the customer’s account/contract.

## Logging minimization

Logs should not contain API keys, patent claims, prompt bodies, response bodies, or request headers. Friendly errors should disclose categories/actions rather than raw provider payloads. Diagnostics are privacy-filtered but still require human review before transmission.

## Customer responsibilities

- Determine whether client-confidential, export-controlled, regulated, privileged, or personal data may be sent to the provider.
- Configure appropriate OpenAI organization/project controls.
- Control filesystem access and backups.
- Define retention/deletion and legal-hold policy.
- Review exports before sharing.
- Establish breach/incident response and support channels.
- Execute required data-processing agreements.

## Data-flow change review

Any future integration that adds document uploads, cloud sync, collaboration, identity providers, analytics, telemetry, external search services, email, or shared databases must receive a new privacy/security review. Update this map, data inventory, threat model, customer notice, tests, and deletion/export procedures before release.
