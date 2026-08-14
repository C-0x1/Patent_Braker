# Usage Instructions — Patent Braker 5.2.0

## 1. Install on Ubuntu

Extract the release archive. It creates one folder named:

```text
Patent_Braker
```

Open Terminal in that folder. A typical Downloads location is:

```bash
cd ~/Downloads/Patent_Braker
```

Open the key file:

```bash
nano OpenAI_API_Key
```

Paste exactly one active OpenAI API key. The file must contain only the key. Do not add `OPENAI_API_KEY=`, quotation marks, a label, spaces, or another line.

Save in Nano with `Ctrl+O`, Enter, then `Ctrl+X`. Run:

```bash
chmod +x *.sh
chmod 600 OpenAI_API_Key
./clear_recent_projects.sh --yes   # optional: clear locally saved recent projects first
./run_patent_braker.sh
```

Run the launcher as the normal desktop user, not with `sudo`. The launcher requests `sudo` itself only if an Ubuntu package is missing.

### Optional clean Recent projects list

A release archive never contains your earlier projects. The Recent projects list is stored locally for the current Ubuntu account at:

```text
${XDG_DATA_HOME:-$HOME/.local/share}/Patent_Braker/sessions
```

Stop Patent Braker first, then clear only those saved project JSON files with either command:

```bash
./clear_recent_projects.sh --yes
# equivalent:
./run_patent_braker.sh --clear-projects
```

Preview without deleting:

```bash
./clear_recent_projects.sh --dry-run
```

For an interactive confirmation, run `./clear_recent_projects.sh` without `--yes`. The cleanup preserves `OpenAI_API_Key`, settings, logs, diagnostics, exports, the application folder, and `.venv`. A guarded **Clear recent projects** action is also available on the home screen and in Settings. Clearing while a project is open removes saved history only; the current in-memory project can be saved again after another edit. For a completely fresh start, exit first and run the shell command before relaunching.

### First-run timing

The Terminal shows six named stages, elapsed time, typical duration, and an estimated finish window:

```text
1/6 System compatibility
2/6 Ubuntu prerequisites
3/6 Private Python environment
4/6 Runtime preflight
5/6 Requested verification
6/6 Opening Patent Braker
```

A first installation or repair normally takes about 1–12 minutes, depending on Ubuntu and Python mirrors. A matching repeat launch normally takes about 5–30 seconds. Large downloads remain visible so a slow download is distinguishable from a frozen process.

Keep the Terminal open while using the application. Stop it with the in-application Exit action or `Ctrl+C` in Terminal.

## 2. Confirm the release

```bash
./run_patent_braker.sh --version
```

Expected result:

```text
Patent Braker 5.2.0
```

Do not merge this release into an older folder and do not copy an older `.venv`. Copy only the API-key text.

## 3. Run the deterministic checks

```bash
./verify_installation.sh
```

This validates the release tree, exact installed dependency versions, manifest, claim-parser fixtures, private localhost service, authentication, CSRF, Host protection, static assets, offline demo, exports, responsive UI contract, private directories, and key-file permissions.

Run the expanded JavaScript/UI check:

```bash
./verify_installation.sh --ui
```

Test the real API key, network path, selected model, account access, quota, and one live response:

```bash
./verify_installation.sh --api
```

Run all target-computer checks sequentially:

```bash
./verify_installation.sh --all
```

Create a privacy-filtered diagnostic report:

```bash
./verify_installation.sh --diagnostics
```

Rebuild only `.venv` while preserving the API key, saved projects, settings, and exports:

```bash
./run_patent_braker.sh --repair
```

## 4. Safest first test: offline demo

1. Launch Patent Braker.
2. Choose **Try the offline demo**.
3. Confirm the complete synthetic claim is shown.
4. Switch between **Atomic details** and **Broad architecture**.
5. Select at least one atomic and one broad lever.
6. Choose **Create design plan**.
7. Review the seeded plans and complete candidate histories.
8. Open a candidate and inspect **Compare**, **Engineering**, **Risk & uncertainty**, and **Clean claim**.
9. Open **Assemble**, **Prior art**, and **Filing readiness**.
10. Resize the browser and increase page zoom to confirm the interface continues to wrap cleanly.

The offline demo performs no OpenAI request.

## 5. Open a patent

On the entrance page, choose **Review a patent** and paste a supported URL from:

```text
patents.google.com
patents.justia.com
```

Patent Braker downloads the public HTML with a timeout and size limit, reconstructs complete numbered claims, and displays each claim as one selectable card. Continuation paragraphs are combined with the originating numbered claim.

Select the complete claim to map. The original source can be opened separately in the normal browser for verification.

When a patent page cannot be parsed because its layout changed, use **Paste claim text instead** and paste the complete numbered claim directly.

## 6. Map the claim

The mapping operation produces two complementary levels:

- **Atomic details** in deep blue: small structures, actions, relationships, parameters, signals, constraints, and required results.
- **Broad architecture** in light cyan-blue: larger functional or architectural regions.

Each lever has a yellow number, exact claim wording, a plain-language function, a limiting effect, dependencies, and a possible design direction.

Mapping progress shows the current stage, elapsed time, typical range, estimated finish clock, hard-timeout window, structured-output attempt, output ceiling, and staged-section progress when needed.

## 7. Select multiple levers and create a design plan

Select any mix, for example:

```text
2 atomic levers + 3 broad levers
```

The selection tray remains visible as the map level changes. Choose **Create design plan**. The dialog opens with every selected atomic and broad lever already carried forward, visibly checked, and summarized by number. You may review, add, or remove levers without reselecting the original set. Then provide:

- A clear plan name.
- The result or behavior that must be retained.
- Engineering, cost, timing, material, performance, or business constraints.

A design plan preserves the selected-lever snapshot. **Save plan** stores it without starting AI work. **Save and generate** first stores the new plan, then starts candidate generation against that exact saved plan. Repeated clicks are guarded, and concurrent requests for the same plan reuse one active job. Editing the plan later changes future generations only; existing or in-flight candidates keep their original selection and context.

## 8. Generate alternatives in parallel

Open **Design plans** and choose **Generate candidate** in one or more plans. Each background task appears separately under **Activity** with:

- Current stage and percentage.
- Elapsed time.
- Typical duration.
- Estimated completion time.
- Hard-timeout countdown.
- Technical details.
- Cancellation control.

You may continue reviewing other project areas while jobs run. A canceled job discards a late result.

## 9. Review and preserve candidate history

Every generation creates a new immutable candidate record. Generating five alternatives for one plan preserves all five. Candidates from other plans remain available after the current selection changes.

A candidate includes:

- Original selected-lever snapshot.
- Exact edits.
- Reconstructed candidate claim.
- Engineering mechanism and result equivalence.
- Benefits, drawbacks, assumptions, failure modes, and tests.
- Literal-language and equivalents-related cautions.
- Status: review, accepted, or rejected.
- Review notes and timestamps.

The **History** area filters candidates by plan and status.

## 10. Assemble accepted alternatives

1. Mark the desired candidates **Accepted**.
2. Open **Assemble**.
3. Select accepted candidates from different design plans.
4. Create an assembly.

Non-overlapping edits are combined deterministically. If edits overlap, Patent Braker displays the exact source region, every candidate option, and a custom-text option. The assembly cannot be accepted until every conflict is resolved.

An accepted assembly becomes available to prior-art and filing-readiness workflows. Review grammar, antecedent basis, technical interaction, support, enablement, and claim strategy before relying on the combined language.

## 11. Strategic Patent Intelligence

Choose **Strategic review** from the entrance page. Add one to eight supported patent URLs and describe:

- The product, process, or portfolio outcome.
- The claim language or behavior creating concern.
- Functions that must remain.
- Engineering and business constraints.
- Jurisdictions.
- Timing.

The report organizes patent-specific attention areas, shared claim patterns, design-space openings, recommended workstreams, R&D experiments, evidence gaps, inventor questions, attorney questions, prior-art directions, and next actions.

This is issue spotting and planning, not a legal opinion.

## 12. Prior-art evidence workspace

Open **Prior art** and choose a basis:

- Original claim.
- Accepted assembled claim.

Select quick, standard, or deep search. Add a custom focus when useful. The resulting evidence record includes queries, sources, identifiers, dates, mapped features, novelty concerns, verification notes, possible combinations, evidence gaps, and follow-up searches.

You may also choose **Custom language** as the basis and supply the exact language to investigate when the original claim or an accepted assembly is not the right research target.

You can add a reference manually when it came from an examiner, professional searcher, inventor, litigation file, standard, paper, product, archived page, or another source.

Automated prior-art discovery is non-exhaustive. Verify primary sources, dates, families, translations, citations, public use, sales, and non-patent literature before legal reliance.

## 13. Build a Patentability & Filing-Readiness Package

Open **Filing readiness**, select an accepted assembly and relevant prior-art reports, then choose **Build package**.

The versioned package may contain draft independent and dependent claims, abstract, field, background, summary, detailed-description outline, embodiments, alternatives, drawing recommendations, support mapping, novelty positions, nonobviousness positions, enablement review, written-description review, blockers, inventor questions, and attorney questions.

Use focused revision actions such as:

- More prior art.
- Stronger novelty.
- Stronger nonobviousness.
- More enablement.
- Better support.
- More dependent claims.
- More embodiments.
- Resolve blockers.

You may also choose **Describe another change** and explain the problem in ordinary English. Every revision creates a new version and preserves the earlier version.

Patent Braker does not predict or guarantee allowance.

## 14. Export

Project-level links export:

- JSON for complete structured project history.
- Markdown for a readable engineering, evidence, and attorney-review record.

Treat exports as confidential patent-development material and store them according to the organization's document-retention and access-control policies.

## 15. Troubleshooting

### Browser does not open

Restart in no-open mode so the authenticated private URL is printed, then copy it into a browser on the same computer:

```bash
./run_patent_braker.sh --no-open
```

The URL begins with:

```text
http://127.0.0.1:
```

### The local page does not answer

Confirm the launching Terminal is still open. Stop with `Ctrl+C`, then run:

```bash
./run_patent_braker.sh
```

### OpenAI action fails

Run:

```bash
./verify_installation.sh --api
```

This distinguishes key, network, model-access, quota, and provider-response problems from the local interface.

### Claim mapping reaches an output limit

Version 5.2.0 retains adaptive output expansion and staged claim mapping. Let the displayed bounded recovery path finish. When it still fails, retry once, shorten accidental non-claim material, or use a model/account configuration with sufficient output capacity.

### Patent page is not parsed correctly

Use **Paste claim text instead** and paste the complete numbered claim. Preserve punctuation and dependency wording.

### Interface appears too large or small

Use browser zoom. The interface was designed and rendered at narrow mobile widths, desktop widths, and increased text scaling.

### Repair installation

```bash
./run_patent_braker.sh --repair
```

## 16. Professional boundary

Patent Braker produces engineering hypotheses, evidence organization, draft work product, and review prompts. It does not provide claim construction, an infringement opinion, a freedom-to-operate opinion, a patentability opinion, legal advice, or a guarantee of patent issuance. It also does not prove technical safety, feasibility, reliability, manufacturability, or commercial viability. Qualified patent counsel, inventor verification, professional searching where appropriate, and engineering validation remain necessary.
