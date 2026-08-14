# Known Limitations and Professional Boundaries

Patent Braker is an engineering and patent-work-product assistant. It is not an autonomous legal authority, exhaustive search platform, laboratory, CAD system, or USPTO decision maker.

## Patent and legal limitations

- Claim scope can depend on the specification, drawings, prosecution history, related family members, means-plus-function treatment, claim differentiation, jurisdiction, and judicial construction.
- Changing literal claim wording does not automatically avoid infringement under doctrines such as equivalents.
- The application does not produce a legal opinion, freedom-to-operate opinion, invalidity opinion, or patentability opinion.
- Draft claims and specification text require licensed-counsel review appropriate to the jurisdiction and engagement.
- Patent issuance cannot be predicted with “extremely high confidence” from software output. Examiner search, claim interpretation, procedural events, amendments, evidence, and legal judgment remain external.
- The filing-readiness package is a structured drafting/review aid, not a ready-to-file certification.

## Prior-art limitations

- Automated search can miss patents, foreign publications, translations, non-patent literature, products, public uses, sales, standards, archived websites, source code, theses, videos, and poorly indexed material.
- Publication and priority dates require verification from authoritative records.
- Source snippets may be incomplete or context-dependent.
- A reference that appears relevant may not disclose every limitation as required for anticipation.
- Combining references for obviousness requires a legally supportable rationale and fact-specific analysis.
- Web-search availability depends on the selected model/account/tool entitlement.
- Professional searching and attorney review may be necessary.

## Engineering limitations

- Model-generated mechanisms are hypotheses. They may be physically impossible, unsafe, non-manufacturable, too costly, unreliable, incompatible with standards, or dependent on unavailable materials/components.
- Performance, latency, energy, cost, reliability, and manufacturability statements are estimates unless supported by user-supplied evidence.
- Engineering validation should include calculations, simulation, prototype tests, hazard analysis, standards review, and domain-expert sign-off.
- The system does not automatically inspect CAD, source code, schematics, test data, or bills of material unless future integrations explicitly add and validate them.

## Provider and account limitations

- A valid OpenAI key, project access, billing, quota, network connectivity, and access to the configured model are external requirements.
- Model names and capabilities can change. A replacement model may behave differently.
- Structured output, reasoning controls, and web-search tools may vary by model/account.
- API latency may exceed typical ranges. Application hard timeouts prevent indefinite jobs but cannot make the provider complete faster.
- Output ceilings include reasoning and visible output; complex claims can require staged mapping.

## Patent-site limitations

- Google Patents and Justia may change HTML structure, redirect behavior, rate limits, consent pages, or anti-automation controls.
- The parser is bounded and defensive but cannot guarantee future compatibility.
- The permanent manual-paste workflow is the deterministic fallback.
- The system currently supports only the allowlisted patent hosts documented in the source.

## Local deployment limitations

- Patent Braker is a single-user localhost application, not a multi-tenant cloud service.
- Local projects are stored under the owner’s XDG data directory; operating-system account security and backups are the customer’s responsibility.
- Closing a browser tab does not necessarily stop the Python service; use Exit or `Ctrl+C` in the launching terminal.
- Clearing recent projects is destructive and should be run only after backups when records matter.
- The service is designed for one active application instance. It is not a network collaboration server.

## Commercial readiness boundaries

The software package may be used for a controlled customer pilot after target-machine verification. A seller must still provide organization-specific:

- Customer contract and acceptable-use terms.
- Privacy notice and retention policy.
- Security-reporting address and incident process.
- Support hours, severity definitions, and escalation contacts.
- Data-processing terms where applicable.
- Professional-services scope and responsibility allocation.
- Insurance, compliance, and jurisdictional review as appropriate.
- A policy governing legal supervision and AI-generated work product.

## Safe wording for demonstrations

Use:

> Patent Braker helps patent professionals and R&D teams organize claim limitations, explore alternative technical mechanisms, preserve design histories, assemble compatible changes, plan evidence searches, and draft review-ready work product.

Do not use:

> Patent Braker guarantees non-infringement, guarantees a patent, replaces counsel, or performs an exhaustive prior-art search.
