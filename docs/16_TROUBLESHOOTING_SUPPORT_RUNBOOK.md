# Troubleshooting and Support Runbook

## 1. First response

1. Record exact error and stop unsafe repeated actions.
2. Confirm `./run_patent_braker.sh --version` and current folder.
3. Run normal verifier.
4. Run UI verifier for interface issues.
5. Run API verifier only for key/model/provider issues.
6. Reproduce with offline demo.
7. Reproduce with `sample_claim.txt`.
8. Generate/review diagnostics if unresolved.
9. Never share key, bootstrap URL, or unredacted confidential claim.

## 2. Startup is slow

A first run can take 1–12 minutes; watch named stage and download output. If a stage stops changing past its window, run `--prepare-only`, verify, and check network, apt/pip mirrors, proxy/VPN, disk, and clock.

## 3. Apt mirror timeout

Retry after checking connectivity and official HTTPS mirror access. Let the launcher attempt its temporary official fallback. Investigate enterprise proxy/firewall. Do not add random third-party mirrors.

## 4. Python/import failure

```bash
./run_patent_braker.sh --repair
./verify_installation.sh
```

Do not copy `.venv`. Confirm Python >=3.10 and free space.

## 5. Browser did not open

Use `./run_patent_braker.sh --no-open`, then copy the complete printed URL into a browser on the same machine. Do not share it.

## 6. Authentication/CSRF/Host errors

Use the current launcher URL; clean URLs/bookmarks do not authenticate a new process. Reload from the launcher. Do not use reverse proxy/tunnel/alternate hostname. Check browser cookie/security extension policy.

## 7. API key error

```bash
chmod 600 OpenAI_API_Key
cat -A OpenAI_API_Key
```

There must be exactly one key beginning `sk-`, with no label, spaces, CRLF artifacts, or second line. Never paste it into support evidence.

## 8. Provider errors

Run `--api` and classify authentication, model access, quota/billing, rate limit, timeout, or network/TLS/DNS/proxy. Fix the account/network root cause; select a model available to the project.

## 9. Claim mapping slow/incomplete

Progress should identify compact/staged mode, section, attempt, output ceiling, elapsed, ETA, and hard timeout. Wait while progress changes, retry once, keep 16,000 or increase to 32,000 output tokens, use a structured-output-capable model, confirm complete claim under 60,000 characters, and test sample claim. Review cautions for fallback/refinement behavior.

## 10. Patent load/claim reconstruction issue

Open the original source, confirm supported host, and use manual claim entry. Save the public URL and a redacted HTML fixture for parser support. Patent loading is bounded and should not hang indefinitely.

## 11. Selected levers disappear

This should not occur in 5.2.0. Confirm version and clean installation, reproduce in offline demo, record selected IDs/search text, and run UI verifier.

## 12. “Design workstream no longer exists”

Fixed in 5.1+. Confirm current version/folder and no old app.js merged into it. Relaunch and retest.

## 13. Save and generate does nothing

Ensure at least one lever and valid plan fields; inspect Activity/job status; test API connection; refresh after terminal failure; do not repeatedly double-click because duplicate requests should reuse a single job.

## 14. Candidate misses a selected lever

The server should reject it. Preserve safe job error and selected IDs, retry, and report a redacted fixture/model/version. Do not manually accept incomplete coverage.

## 15. Assembly conflict

Expected for overlapping edits. Select candidate, original, or custom wording; review complete surrounding claim; acceptance remains disabled until all conflicts are resolved.

## 16. Weak prior art

Verify every source, add manual references, use deeper/follow-up searches, clarify features/dates/jurisdiction, and use professional search/counsel where needed. Automated results are not exhaustive.

## 17. Weak filing package

Use a predefined or free-English revision request identifying exact deficiency, content that must remain, evidence, and desired correction. Confirm a new version appears and the parent remains unchanged.

## 18. Recent projects will not clear

Stop the app, then run dry-run and `--yes`. If the lock is held, stop the existing instance. Do not delete the whole data directory unless backed up and intentionally removing logs/settings too.

## 19. Corrupt project

Quarantine/read-only copy, record size/hash, validate JSON safely, restore backup, and never bypass validation or run unsafe deserializers.

## 20. Diagnostics

Run `./verify_installation.sh --diagnostics`. Review for organization-specific paths/hostnames/confidentiality before sharing.

## 21. Escalation packet

Version/hash, Ubuntu/architecture, exact command, job/stage/elapsed, expected/actual, steps, redacted screenshot/log, verifier results, reviewed diagnostics, offline/sample/API results, and whether one/all cases are affected. Use the templates.
