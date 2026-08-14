# Product Evolution and Decision Log

This log summarizes the major capability and architecture transitions that explain the current 5.2.0 system. It does not replace the detailed [Engineering Decision Record](22_ENGINEERING_DECISION_RECORD.md), release notes, source, or tests.

| Stage | Engineering pressure | Adopted direction | Current consequence |
|---|---|---|---|
| Desktop simplification | Embedded rendering introduced platform and graphics dependencies | Move to a private localhost service and the user's normal browser | No Qt/WebEngine/GPU runtime; responsive browser UI with loopback security controls |
| Claim integrity | Provider pages split one numbered claim across elements | Reconstruct complete claims before selection | Downstream mapping and exact-span edits use one complete source string |
| Design-space depth | Fine-grained details and system architecture require different views | Maintain atomic and broad component maps | Mixed-granularity levers can be combined in one plan |
| Output reliability | Long structured mappings can reach model output ceilings | Add compact/staged mapping and bounded section recovery | Valid sections survive; failures remain explicit and finite |
| Coordinated alternatives | Single-lever suggestions could not model interacting changes | Introduce named mixed-lever workstreams | Each plan preserves objective, constraints, levers, and multiple candidates |
| Decision history | Overwriting alternatives removed review context | Make candidate records append-only | Earlier candidates remain independently reviewable and exportable |
| Parallel work | Long provider calls blocked evaluation of completed work | Add a four-worker job lifecycle | Independent plans can run while the user reviews other results |
| Claim assembly | Accepted candidates can overlap on source text | Add exact-span application and explicit conflict resolution | Assemblies cannot be accepted with unresolved overlaps |
| Portfolio review | One-claim design work did not cover multi-patent strategy | Add Strategic Patent Intelligence | Up to eight patents can be reviewed against one structured engagement context |
| Evidence organization | Generated analysis needed source-based verification | Add prior-art strategy, discovery, manual references, and gaps | Evidence records remain separate from legal conclusions |
| Filing preparation | Accepted technical alternatives needed structured handoff | Add versioned filing-readiness packages | Draft claims/specification/support material preserve revision history |
| Local lifecycle | Replacing a release did not reset owner-local projects | Add explicit bounded recent-project cleanup | CLI and UI cleanup remove only direct session JSON files after confirmation |
| Repository readiness | Separate code and documentation artifacts drifted | Merge source, tests, screenshots, schemas, SDK, and documentation | One GitHub-ready tree with linked reference material and current manifests |

## Durable constraints

- The product remains single-user and loopback-only.
- Complete claims remain the atomic unit of patent selection.
- Atomic and broad levers remain independently visible and jointly selectable.
- Candidate content and filing versions remain immutable after creation.
- Assembly overlap remains a visible decision.
- Model output remains untrusted until schema and local checks succeed.
- Prior-art discovery remains non-exhaustive.
- Professional legal and engineering review remains mandatory for consequential use.
- User projects, live credentials, logs, diagnostics, and runtime environments remain outside release artifacts.
