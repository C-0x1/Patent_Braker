# Customer Onboarding and Pilot Playbook

## Objective

Establish a controlled, measurable pilot in which a law firm or R&D team can evaluate product utility without confusing AI-generated hypotheses with legal conclusions or validated engineering results.

## Before the onboarding call

Collect or confirm:

- Ubuntu machine version and architecture.
- User’s normal desktop account and browser.
- Ability to install packages with `sudo` when required.
- OpenAI project/API key, approved model, quota, billing, and organizational policy.
- Whether patent/technical data may be sent to the configured provider.
- Pilot scope, practice area, technology domain, jurisdictions, and participants.
- Customer support and security contacts.
- Data-retention and backup expectations.
- One synthetic/non-confidential claim for initial testing.
- One real matter approved for pilot use after the synthetic test.

## Recommended 90-minute onboarding agenda

### 0–10 minutes — boundaries and expectations

Explain that the application supports engineering ideation, evidence organization, and drafting. It does not provide a legal opinion or guarantee issuance/non-infringement. Identify which outputs require attorney, inventor, searcher, or engineer review.

### 10–25 minutes — installation and verification

1. Extract the release into a new folder.
2. Enter the API key into `OpenAI_API_Key`.
3. Optionally clear old local projects.
4. Run the launcher.
5. Run `./verify_installation.sh --all`.
6. Save the diagnostics output if any step fails.

### 25–40 minutes — offline demo

Use **Try the offline demo** to teach navigation without network/provider uncertainty. Review:

- Whole claim.
- Atomic versus broad levers.
- Mixed selection.
- Example design plans and candidates.
- Comparison colors.
- History.
- Assembly.
- Intelligence, Prior art, and Filing readiness examples.

### 40–55 minutes — synthetic live mapping

Paste `sample_claim.txt`, map it, create a mixed-lever plan, enter objective/constraints, and generate one candidate. Verify progress timing, candidate explanation, review status, notes, and exports.

### 55–75 minutes — approved real matter

Load an approved patent URL or paste a claim. Confirm the selected claim includes all continuation paragraphs. Create two independent plans, generate alternatives, accept compatible candidates, and assemble them.

### 75–85 minutes — professional workflows

Demonstrate Strategic Patent Intelligence, prior-art evidence entry/discovery, and filing-readiness build/revision. Emphasize evidence verification and attorney/inventor questions.

### 85–90 minutes — pilot measures and support

Agree on pilot length, participants, use cases, prohibited data, success criteria, issue-report format, and review meeting.

## Pilot success metrics

Measure both value and risk:

- Time to identify candidate design levers.
- Number and diversity of technically plausible alternatives.
- Percentage of generated alternatives retained after engineering review.
- Clarity of tradeoff/assumption/verification sections.
- Ability to reproduce and audit prior candidate history.
- Time saved preparing an attorney/inventor review packet.
- Number of parser/provider failures and successful fallbacks.
- Number of confusing screens/actions reported by nontechnical users.
- Incidents involving unverified citations, overclaiming, or missing limitations.
- Customer willingness to use the workflow on a second matter.

Do not use “patents granted” or “infringement avoided” as a short pilot metric.

## Pilot data policy checklist

- [ ] Customer approves the OpenAI account/project used.
- [ ] Customer identifies allowed/prohibited confidential data.
- [ ] User understands which text is transmitted to OpenAI for each operation.
- [ ] Local project directory is backed up or intentionally ephemeral.
- [ ] Recent-project cleanup policy is established.
- [ ] Export storage/sharing rules are established.
- [ ] Support bundles are reviewed before transmission.
- [ ] No API key is included in screenshots or support tickets.

## Acceptance exercise

A successful controlled acceptance exercise should demonstrate:

1. Correct version output.
2. Local and API verification.
3. Offline demo.
4. Whole-claim extraction.
5. Atomic/broad mixed selection.
6. Selection handoff into the plan dialog.
7. Save-and-generate completion.
8. Multiple immutable alternatives.
9. Independent second plan.
10. Conflict-aware assembly.
11. JSON/Markdown export.
12. Prior-art manual reference.
13. Filing package and revision.
14. Exit/restart/recent-project recovery.
15. Safe recent-project cleanup after backup.

## Go/no-go decision

**Go** when target-machine verification passes, users can complete the acceptance exercise, data policy is approved, and professional reviewers understand the boundaries.

**Conditional go** when only a documented external integration issue exists and a safe manual fallback is accepted.

**No-go** when whole claims are truncated, project history is overwritten, authentication/CSRF fails, secrets appear in logs, candidate edits cannot be traced, or the customer cannot approve provider data handling.
