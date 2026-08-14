# Compliance and Procurement Questionnaire — Product Facts

This is a technical fact sheet, not a completed legal/compliance certification.

| Question | Product fact / required customer decision |
|---|---|
| Hosting model | Local Python service on customer Ubuntu machine, loopback only |
| Multi-tenant | No |
| User authentication | One-time bootstrap token + local HttpOnly cookie; OS account is primary user boundary |
| Network exposure | Intended bind only to `127.0.0.1` |
| Cloud processors | OpenAI for requested AI operations; patent websites for source fetches |
| Data at rest | Owner-local XDG config/data JSON/log paths; exports chosen by user |
| Encryption at rest | Relies on customer OS/storage controls; application does not implement its own database encryption |
| Encryption in transit | HTTPS to OpenAI and supported patent sites; loopback HTTP locally |
| Telemetry/analytics | No embedded third-party browser analytics in 5.2.0 |
| Secrets | Local API-key file, owner-only mode attempted; not sent to browser JS |
| Retention | Local until deleted; provider/service retention governed by customer contract/settings |
| Deletion | Safe recent-project cleanup for session JSON; other data/backups/exports managed separately |
| Audit history | Immutable candidate/filing histories in project record; not a tamper-evident enterprise audit log |
| RBAC/SSO | Not implemented |
| Collaboration | Not implemented; single-user localhost |
| Backups | Customer-operated filesystem backup |
| Vulnerability management | Seller/customer must establish scanning and response process |
| SBOM | Dependency inventory included; formal signed SBOM can be added by seller |
| Legal output | Draft/ideation only, requires qualified review |

Procurement should review OpenAI contractual/data controls, customer endpoint hardening, retention, support/SLA, incident response, and professional-use policy.
