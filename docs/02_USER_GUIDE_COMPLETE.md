# Complete User Guide

## 1. Before installation

### Required

- Ubuntu Linux.
- Internet access for first-time Ubuntu/Python package installation and live OpenAI features.
- A normal desktop web browser.
- An OpenAI API key for live mapping/generation. The offline demo does not require one.
- Sufficient rights to use `sudo` when Ubuntu packages are missing.

### Recommended preparation

- Preserve the downloaded ZIP checksum.
- Extract into a user-writable location such as `~/Downloads` or `~/Applications`.
- Do not merge with an older release folder.
- Copy only the API-key text from an older release. Do not copy `.venv` or old source files.

## 2. Install and launch

```bash
cd ~/Downloads/Patent_Braker
chmod +x *.sh
chmod 600 OpenAI_API_Key
nano OpenAI_API_Key
```

Paste one active key and nothing else. Save using `Ctrl+O`, Enter, and `Ctrl+X`.

Optional clean Recent projects list:

```bash
./clear_recent_projects.sh --yes
```

Launch:

```bash
./run_patent_braker.sh
```

Do not run the whole launcher with `sudo`. It asks for elevation only when a system package is missing.

### First-run stages

1. **System compatibility:** Ubuntu, architecture, Python baseline, project permissions.
2. **Ubuntu prerequisites:** Python, venv, pip, certificates, `xdg-utils`.
3. **Private Python environment:** creates `.venv`, installs exact pins, runs `pip check`.
4. **Runtime preflight:** imports dependencies and starts a temporary loopback health check.
5. **Requested verification:** only runs extra verifier modes when requested.
6. **Opening Patent Braker:** starts the local service and normal browser.

Typical first install or repair: 1–12 minutes. Typical repeat launch: 5–30 seconds. Keep Terminal open.

## 3. Confirm version and installation

```bash
./run_patent_braker.sh --version
./verify_installation.sh
./verify_installation.sh --ui
./verify_installation.sh --api
```

`--api` makes a small live request. Local and UI checks do not transmit a patent claim.

## 4. Home screen

The entrance asks: **What would you like to accomplish?**

### Review a patent

Use for one Google Patents or Justia page. Paste the URL and submit. The application starts a background job that:

1. Normalizes and validates the URL.
2. Downloads bounded public HTML.
3. Revalidates redirects.
4. Extracts metadata and the claims section.
5. Reconstructs complete numbered claims.
6. Opens a claim-choice screen.

### Strategic review

Use for one to eight patents and a broader product/legal/R&D question. This is described in section 16.

### Paste claim text instead

Use when:

- A provider page changed layout.
- The page is blocked or requires consent.
- You already have verified claim language.
- You want to test a synthetic or draft claim.

Paste one complete claim. Do not paste an abstract, specification, or all claims.

### Try the offline demo

Use before any live request. It creates a synthetic sensing-system project and demonstrates all major workspaces.

## 5. Recent projects

The home screen can show owner-local saved projects. They are not inside the release archive.

Open a project by selecting its card. To remove all saved project JSON files:

```bash
./clear_recent_projects.sh --dry-run
./clear_recent_projects.sh --yes
```

Exit Patent Braker first for a guaranteed clean next launch. The current open project can be autosaved again after an in-app cleanup if you continue editing it.

## 6. Choose a complete claim

After loading a patent, each reconstructed claim appears as one card with:

- Claim number.
- Complete claim text.
- Independent/dependent indication.
- Parent claim numbers when detected.

Select the entire claim card. Patent Braker does not use the browser’s highlighted text as the claim. Continuation paragraphs are already combined.

The selection starts claim mapping automatically. Progress remains available in the Activity/jobs drawer.

## 7. Understand claim mapping

### Atomic details

Deep dark blue phrases identify small independently changeable variables such as:

- Structures and substructures.
- Materials.
- Actions and transformations.
- Signals, data, inputs, and outputs.
- Relationships, position, coupling, and topology.
- Sequence and timing.
- Parameters, thresholds, ranges, and conditions.
- Constraints and required results.

Atomic exact text is normally 1–8 words and may reach 9–12 only when technically indivisible.

### Broad architecture

Light cyan/blue phrases identify larger clause-level or system-level regions. They help when changing one atomic phrase alone would be grammatically or technically incomplete.

### Yellow numbers

Every lever has a unique number. Numbers are normalized by actual position in the claim so the sequence runs left to right. Atomic and broad maps are displayed separately but can be selected together.

### Component details

Each lever card includes:

- Exact claim text.
- Short name.
- Category.
- First-principles function.
- Why it limits the claim.
- Design lever.
- Dependency notes.

### Search this map

Search filters the visible lever list. It does not clear selected IDs. Switching Atomic/Broad does not clear the combined selection tray.

## 8. Select multiple design levers

Select a lever by clicking its highlighted claim phrase or corresponding card. Select any mixture, for example:

- Atomic 50, 51.
- Broad 54, 55, 58.
- All five in one plan.

The sticky tray displays:

- Total selected count.
- Atomic count.
- Broad count.
- Removable chips.
- Clear selection.
- Create design plan.

Up to 40 unique component IDs can be stored in one plan.

## 9. Create a design plan

Choose **Create design plan**. The dialog must carry forward every selected lever.

Enter:

- **Plan name:** concise, recognizable objective.
- **Desired result:** what the new design should accomplish.
- **Constraints:** materials, latency, cost, dimensions, interfaces, regulatory or manufacturing constraints, preserved functions, or anything else the candidate must respect.

You may add/remove levers inside the dialog. The counters and chips update.

### Save plan

Creates the plan without starting OpenAI generation. Use this when you want to prepare several plans first.

### Save and generate

1. Validates the form.
2. Creates the plan on the local server.
3. Receives the actual saved plan ID.
4. Opens the plan workspace.
5. Starts one coordinated candidate job against that ID.

Buttons are disabled while saving to avoid double submission.

## 10. Workstreams/design plans

Each plan shows:

- Name and status.
- Selected lever chips.
- Objective and constraints.
- Candidate count.
- Active generation state.
- Edit and Generate actions.

Editing a plan affects future generations only. Existing candidate snapshots remain unchanged.

You can generate for several different plans concurrently. One plan reuses its own active job if Generate is clicked repeatedly while that job is queued/running.

## 11. Background jobs and timing

Open Activity to see jobs. A job can show:

- Queued, running, complete, failed, canceled, or timed out.
- Current stage.
- Percent.
- Elapsed time.
- Typical duration range.
- Estimated finish time.
- Hard-timeout countdown.
- Longer-than-normal status.
- Technical details.
- Cancel action.

Queued time is not falsely treated as running timeout. A canceled/expired job discards a late provider result.

## 12. Review a candidate

Candidate cards include generation number, plan, status, creation time, title, selected levers, and summary.

Open a candidate to use these views:

### Compare

- Original claim.
- Candidate claim with removed text in green strike-through.
- Inserted text in blue.
- Coordinated edit list and coverage explanation.

### Engineering

- Technical mechanism.
- Result equivalence.
- Implementation steps.
- Prototype/validation considerations.
- Benefits, drawbacks, tradeoffs, failure modes, verification tests, assumptions, feasibility, and realism score.

### Risk & uncertainty

- Literal claim-language distinction.
- Related-claim risk.
- Doctrine-of-equivalents risk.
- Bottom line.
- Explicit legal caution.

### Clean claim

Unmarked reconstructed candidate claim with Copy action.

### Deep explanation

Request removed, inserted, or combined analysis. Patent Braker caches completed explanations for the same candidate/subject.

### Review status

Set:

- Review.
- Accepted.
- Rejected.

Add notes. Status and notes are preserved in immutable history.

## 13. Generate several alternatives

Choose Generate again on the same plan. Each successful result receives the next generation number. The system supplies prior candidates as anti-duplication context and can regenerate a weak/duplicative result once.

All generations remain visible. Do not expect the newest generation to overwrite earlier work.

## 14. History

History aggregates all work, not only the currently selected plan. Use it to review:

- Candidates across plans.
- Multiple generations for the same plan.
- Accepted/rejected/review states.
- Exact selected-lever snapshots.
- Objectives and constraints at submission time.
- Notes and timestamps.
- Assemblies, intelligence, evidence, and filing versions through the project record/activity.

## 15. Assemble accepted candidates

Open Assemble. Select candidates whose edits you want in one claim. Ideally use accepted candidates.

Enter an assembly name and create it.

### Non-overlapping edits

Applied automatically in original-claim coordinate order.

### Overlapping edits

A conflict card shows:

- Original region.
- Involved candidate IDs and labels.
- Candidate-specific replacement for the complete overlap region.
- Resolution choices.

Resolve with:

- Candidate option.
- Custom exact claim text.
- Original text.

The assembly cannot be accepted while any conflict is unresolved. After resolution, review grammar, antecedent basis, dependencies, technical interaction, enablement, and specification support.

## 16. Strategic Patent Intelligence

Choose Strategic review from home or Intelligence in a project.

Provide one to eight patent URLs plus:

- End product/process/portfolio goal.
- Claim language or behavior creating concern.
- Functions that must be preserved.
- Engineering/business constraints.
- Jurisdictions.
- Timing.

The background workflow fetches every patent, creates a structured brief, anchors a new project to the first patent’s first reconstructable claim, and saves:

- Executive summary.
- Goal interpretation.
- Patent-specific assessments.
- Cross-patent patterns.
- Recommended workstreams.
- R&D experiments.
- Prior-art directions.
- Inventor questions.
- Attorney questions.
- Evidence gaps.
- Next actions.

A recommendation can become a design plan once you select applicable component IDs from the mapped anchor claim.

## 17. Prior-art evidence

Open Prior art and choose a basis:

- Original claim.
- Accepted/current assembly.
- Custom language.

Choose depth:

- Quick.
- Standard.
- Deep.

Optionally specify search focus. The result should be treated as discovery leads, not a professional search opinion.

Each reference can include:

- Title/source type.
- URL.
- Patent/publication identifier.
- Date.
- Relevant excerpt or summary.
- Mapped features.
- Relevance.
- Novelty concern.
- Confidence.
- Verification notes.

The report also includes queries, combinations, missing evidence, and follow-up searches.

Use manual reference entry for known examiner references, counsel search results, standards, papers, products, archived pages, inventor records, or other evidence.

## 18. Patentability & Filing-Readiness

Prerequisite: an accepted assembly.

Select:

- Accepted assembled claim.
- Relevant prior-art reports.
- Additional invention context from inventors/R&D.

Choose **Build package**.

The versioned package includes:

- Invention title and strategy.
- Technical differentiators.
- Independent and dependent claims.
- Abstract, field, background, summary.
- Detailed-description outline.
- Embodiments and alternatives.
- Drawing recommendations.
- Claim support matrix.
- Prior-art dossier.
- Novelty and nonobviousness positions to investigate.
- Enablement/written-description review.
- Blockers.
- Inventor and attorney questions.
- Readiness dimensions.

### Revise

Use a one-click improvement button or Describe another change. Enter a plain-English request. A new child version is created; the prior package remains.

## 19. Settings

- **OpenAI model:** must be a valid model-name token, not an API key or claim.
- **API timeout:** 30–600 seconds.
- **Maximum output tokens:** 1,000–32,000; default 16,000.
- **Patent-page timeout:** 20–180 seconds.
- **Autosave:** stores owner-local project JSON when enabled.
- **Test AI connection:** starts a small background request.
- **Clear recent projects:** guarded destructive action.

## 20. Export

JSON export preserves the public project object and legal notice. Markdown export provides a human-readable engineering record with untrusted Markdown/HTML control characters neutralized.

Exports are downloaded by the normal browser. The application does not change Desktop/Downloads directory permissions.

## 21. Stop and restart

Use Exit in the application or press `Ctrl+C` in Terminal. Closing only the browser tab leaves the local service running.

On restart, the application can open owner-local recent projects. A second launcher instance detects a verified running instance and opens its private URL rather than starting another server.

## 22. Safe operating practice

- Verify claim text against the official source.
- Treat design candidates as hypotheses.
- Record assumptions and tests.
- Review related claims and prosecution context externally.
- Verify every prior-art reference independently.
- Do not file generated text without inventor and counsel review.
- Back up local project JSON and exported records before major upgrades.
