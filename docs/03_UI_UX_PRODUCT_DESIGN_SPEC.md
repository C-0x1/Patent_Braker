# UI/UX Product Design Specification

## 1. Design objective

Make complex patent and engineering workflows feel as simple as a prompt-first no-code product. The interface must reveal complexity only when the user needs it, preserve context, and never require the user to understand internal APIs, schemas, token budgets, or job threads.

## 2. Design principles

1. **Start with intent, not navigation.** The entrance asks what the user wants to accomplish.
2. **One primary action per state.** Secondary and destructive actions are visually subordinate.
3. **Progressive disclosure.** Dense engineering/legal details live in tabs, cards, and expandable sections.
4. **Persistent provenance.** Selected levers, plan identity, candidate source, generation number, and status remain visible.
5. **No silent loss.** Selections, history, and conflict state must survive navigation and rerendering.
6. **Color has meaning.** Purple = primary action; deep blue = atomic; cyan = broad; yellow = numeric reference; green strike-through = removed; blue = inserted; red/orange = errors/warnings.
7. **Readable under stress.** Long claims, long error messages, slow jobs, and narrow screens must wrap instead of clip.
8. **Candid language.** Do not hide uncertainty behind confidence theater.

## 3. Visual direction

The interface applies a restrained professional design system optimized for long-form technical review:

- Spacious white/near-white surfaces.
- Soft borders and shadows.
- Rounded cards.
- Restrained purple/blue accents.
- Large readable titles.
- Centered prompt/composer entrance.
- Plain-language mode choices.
- Minimal permanent chrome.

## 4. Design tokens

Exact values are in `machine_readable/design_tokens.json` and `patent_braker/web/app.css`.

| Token | Value | Use |
|---|---|---|
| `--bg` | `#f7f7f5` | Main warm background. |
| `--surface-solid` | `#ffffff` | Cards/dialogs. |
| `--text` | `#17181d` | Primary text. |
| `--muted` | `#666a76` | Secondary copy. |
| `--primary` | `#5b4df7` | Main actions/active navigation. |
| `--atomic` | `#123d6a` | Atomic variable text/selection. |
| `--broad` | `#0b6f96` | Broad variable text/selection. |
| `--broad-accent` | `#70dcf2` | Broad highlight tint. |
| `--yellow` | `#ffd45b` | Unique numbered badges. |
| `--green` | `#197243` | Removed/accepted meaning. |
| `--inserted` | `#1768c4` | Candidate insertions. |
| `--red` | `#ad3543` | Errors/destructive states. |
| `--radius` | `16px` | Standard card radius. |
| `--radius-lg` | `24px` | Large cards/dialogs. |
| `--font` | Inter/system sans stack | Interface text. |

Claim text uses a serif stack to distinguish source language from interface copy.

## 5. Information architecture

### Home

- Brand.
- API status pill.
- Settings/Activity/Exit as appropriate.
- Hero question.
- Four mode choices.
- Mode-specific composer.
- Open/Choose/Compare workflow strip.
- Recent projects.
- Professional/legal note.

### Project

Sticky horizontal navigation:

1. Claim map.
2. Workstreams.
3. History.
4. Assemble.
5. Intelligence.
6. Prior art.
7. Filing readiness.

The navigation scrolls horizontally when needed rather than shrinking text below usability.

## 6. Home-state specification

### Review a patent

- Single URL field: placeholder “Paste patent URL”.
- Primary action: Open patent.
- Secondary hint: supported providers and manual fallback.

### Strategic review

- Multi-line patent URLs.
- End goal and concern required.
- Optional preserved functions, constraints, jurisdictions, and timing.
- Primary action: Build strategic review.

### Paste claim text

- Large textarea.
- Primary action: Use this claim.

### Offline demo

- Short explanation.
- Primary action: Open offline demo.

## 7. Claim chooser

Each card shall use a stable number block, complete text, dependency metadata, and a clear Select action. The entire card must not accidentally capture only a paragraph or browser text selection.

## 8. Claim map

### Layout

Desktop: claim pane left, searchable lever list right. Narrow: stacked.

### Claim pane

- Source text with non-overlapping interactive phrases for the active level.
- Yellow numeric badge immediately after highlighted phrase.
- Sticky only where viewport height/width supports it.

### Lever pane

- Search field.
- Result count/clear search.
- Cards with number, short name, exact text, category, and function.
- Selected state synchronized with claim phrase.

### Selection tray

- Sticky near viewport bottom.
- Combined selected count and atomic/broad breakdown.
- Chips that can remove a lever.
- Clear selection.
- Create design plan as the purple primary action.

## 9. Plan dialog

Must show carried-forward selections before any form field. It must remain usable at 280 pixels.

Contents:

- Plan name.
- Desired result.
- Constraints.
- Atomic and broad lever choices with selected chips/counts.
- Save plan.
- Save and generate.
- Cancel.

During save, primary actions show a saving state and cannot be double-clicked.

## 10. Workstream cards

- Name/status.
- Objective and constraints preview.
- Selected lever chips.
- Candidate count.
- Active generation indicator.
- Generate, Edit, and candidate preview actions.

## 11. Candidate detail

Tabs use accessible buttons with arrow/Home/End keyboard navigation:

- Compare.
- Engineering.
- Risk & uncertainty.
- Clean claim.

The compare view must visually separate original and candidate while keeping text readable. Strike-through must remain visible without relying only on color.

## 12. History

History should answer “what did we try, from which plan, with which levers, and what did we decide?” Cards therefore show plan, generation, date, status, selected lever snapshot, objective/constraint snapshot, notes, and open action.

## 13. Assembly

- Candidate selector.
- Assembly name.
- Status badge.
- Assembled claim.
- Warnings.
- Conflict cards.
- Explicit resolution buttons.
- Accept disabled until ready.

## 14. Intelligence, prior art, and filing readiness

These workspaces use report cards with concise summaries first and expandable detailed sections. Lists must clearly distinguish evidence, assumptions, gaps, and actions.

## 15. Jobs/activity

A background job card contains:

- Title and state.
- Progress bar/percentage.
- Current stage.
- Elapsed time.
- Typical range.
- Estimated finish.
- Hard timeout.
- “Longer than usual” warning.
- Expandable technical details.
- Cancel when active.

Failure toasts must state what failed and a next action. No raw provider body is shown or logged.

## 16. Settings

Settings are in a modal and use numeric bounds. The API key is never displayed. Recent-project cleanup appears in a separate visually distinct local-history section.

## 17. Responsive behavior

CSS breakpoints currently include 1050, 760, 700, 520, 430, 320, and 280 pixels. Core rules:

- Multi-column layouts collapse.
- Composer input/action stacks.
- Workflow strip becomes vertical.
- Claim map becomes one column.
- Sticky panels lose sticky behavior where it harms readability.
- Modal width becomes viewport-aware.
- Buttons wrap text and remain at least approximately 42 px high.
- Navigation and level selectors use intentional horizontal scrolling.
- Long claim/URL/report text uses `overflow-wrap:anywhere`.

## 18. Accessibility

- Skip link to main content.
- Visible focus ring for buttons, modes, nav, cards, and claim phrases.
- Modal focus trap, Escape close, focus restoration.
- `aria-modal`, labelled dialog title, status/live regions.
- Keyboard candidate tabs with arrows/Home/End.
- Semantic headings and tables.
- Reduced-motion media query.
- Color distinctions reinforced by labels, badges, strike-through, position, and text.

## 19. Error and empty states

Every workspace needs:

- Empty-state title.
- Explanation.
- One logical next action.
- No dead-end page.

Examples:

- No analysis: Map complete claim.
- No workstreams: Select levers and create plan.
- No accepted candidates: Review and accept candidates before assembly.
- No accepted assembly: Resolve and accept assembly before filing package.
- API key missing: offline demo remains available; Settings/status explains key location.

## 20. Copy style

- Prefer “design plan” in user-facing copy; “workstream” may appear in technical docs.
- Prefer “candidate” or “alternative” over absolute “workaround success.”
- Use “may,” “estimated,” “requires review,” and “non-exhaustive” where appropriate.
- Never say “guaranteed non-infringing,” “USPTO-ready,” or “will be granted.”
- Explain complex terms at point of use or link to the glossary.

## 21. Visual regression acceptance

At minimum, inspect home, claim map, plan dialog, workstream, candidate detail, assembly conflict, strategic report, prior art, filing package, settings, and clear-history confirmation at narrow/mobile and desktop sizes. Check 125%, 150%, and 200% text scaling. Reject release for horizontal document overflow, clipped controls, unreadable long text, hidden primary actions, broken focus, or unhandled JavaScript errors.
