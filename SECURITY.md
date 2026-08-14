# Security

## Supported release

This package is Patent Braker 5.2.0.

## Security model

Patent Braker is designed for a single trusted Ubuntu user account. It binds only to `127.0.0.1`, protects local API actions with authentication and CSRF tokens, and stores sensitive local material with owner-only permissions where the operating system permits.

Do not expose the local port through SSH forwarding, reverse proxies, containers with published ports, browser synchronization tools, or remote-desktop sharing unless the organization has independently assessed that deployment.

## Protect the API key

- Keep `OpenAI_API_Key` mode `0600`.
- Do not email, upload, commit, paste into diagnostics, or include the key in screenshots.
- Rotate the key immediately when exposure is suspected.
- Use an API project with appropriate budget, access, and monitoring controls.

## Patent confidentiality

Patent text, product goals, candidate designs, prior-art notes, and filing drafts may be confidential or privileged. Apply the organization's access, retention, encryption, backup, and legal-hold requirements. Review provider terms and organizational policy before sending confidential material to an external AI service.

## Clearing local project history

Use the bundled `./clear_recent_projects.sh --yes` command only after the application has stopped, or use the authenticated in-application confirmation. The command is deliberately scoped to direct regular `.json` project files in the owner-local sessions directory. It does not follow symbolic links, recurse into subdirectories, or delete settings, credentials, logs, diagnostics, exports, application code, or `.venv`. Use `--dry-run` before deletion when organizational retention or legal-hold obligations may apply.

## Reporting a vulnerability

Report suspected vulnerabilities privately. If the GitHub repository has **Private vulnerability reporting** enabled, open the repository’s **Security** tab, select **Report a vulnerability**, and include the affected version, reproduction steps, impact, and any proposed mitigation. If that channel is unavailable, contact the repository owner through an authorized private organizational channel and request a secure reporting path before sharing technical details.

Do not disclose an unpatched vulnerability, active local-service URL, confidential patent material, or API key in a public issue. The maintainer should acknowledge a complete report, reproduce and classify it, coordinate remediation and disclosure, and credit the reporter when requested and appropriate. Response timelines depend on severity, reproducibility, and maintainer capacity; no fixed service-level commitment is implied by this community repository.
