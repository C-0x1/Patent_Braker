# Privacy and Data Handling

Patent Braker runs locally on the Ubuntu computer and serves its interface only over the loopback address.

## Data kept locally

Depending on settings and use, the application may store owner-private settings, saved project sessions, activity history, logs, runtime metadata, and diagnostics under the user's XDG configuration/data directories. Saved recent projects are normally stored as JSON under `${XDG_DATA_HOME:-$HOME/.local/share}/Patent_Braker/sessions`. Project exports are written only when the user requests them.

A fresh release archive contains no user projects. To remove the current Ubuntu account's saved recent-project cards, stop Patent Braker and run `./clear_recent_projects.sh --yes`, or use the confirmed in-application action. The cleanup preserves the API key, settings, logs, diagnostics, exports, application code, and `.venv`. It does not erase independently created exports, backups, provider records, browser history, or copies retained elsewhere.

## Data sent externally

- A supported patent URL is fetched from the public patent website when the user asks Patent Braker to load it.
- Patent claim text, user objectives, selected levers, candidate context, strategic-review inputs, prior-art search inputs, and filing-readiness inputs are sent to OpenAI only when the corresponding AI action is requested.
- Prior-art discovery may use the provider's web-search capability where available.

OpenAI requests set `store=False`. This setting does not replace the need to review the user's account configuration, provider terms, enterprise data controls, and any applicable abuse-monitoring retention.

## Browser behavior

The API key is never sent to browser JavaScript. Patent Braker does not use `localStorage`, `sessionStorage`, IndexedDB, embedded third-party analytics, advertising trackers, or remote fonts. Authentication is held in an HttpOnly local cookie.

## Deployment-owner responsibilities

The person or organization deploying Patent Braker is responsible for publishing any privacy notice required for that deployment. The notice should accurately identify the operator, support and privacy channels, applicable jurisdictions, external service providers, retention and deletion practices, enterprise settings, security controls, contractual commitments, and any materially different data flow introduced by local modifications.

This repository does not impose a universal retention schedule or claim that one privacy regime applies to every deployment. Operators should obtain qualified privacy and legal review appropriate to their users, data, and jurisdictions.
