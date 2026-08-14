# Accessibility and Responsive Design Specification

## Accessibility objective

The interface should remain understandable and operable for nontechnical users, keyboard users, users with increased text size, and users on narrow windows. Automated checks support but do not replace review with disabled users and assistive technologies.

## Semantic structure

- One clear top-level page heading per view.
- Native buttons for actions; links for navigation/external destinations.
- Labeled form controls and grouped related inputs.
- Landmark regions for header, navigation, main content, and dialogs where appropriate.
- Status/progress content announced without excessive repetition.
- Tables used only for tabular relationships and include headers.
- External links visually and textually distinguishable.

## Keyboard behavior

- Skip link moves focus to main content.
- Every interactive control is reachable in a logical sequence.
- Visible focus is never removed without an equivalent.
- Escape closes dismissible dialogs when safe.
- Modal focus begins inside the dialog and is constrained while open.
- Candidate tabs support ArrowLeft/ArrowRight and Home/End.
- Enter/Space activate buttons and selectable cards through native semantics.
- Destructive confirmation does not rely on pointer-only behavior.

## Focus and async operations

- Opening a modal moves focus to its heading/first meaningful control.
- Closing returns focus to the invoking control when possible.
- Starting a job does not unexpectedly steal focus repeatedly.
- Completion/failure uses a visible toast/status and persistent result area.
- Disabled buttons provide nearby explanatory text when the reason is not obvious.

## Color and non-color cues

Color is meaningful but never the only cue:

- Atomic levers: deep dark blue plus `Atomic` text/metadata and numbered badge.
- Broad levers: light cyan/blue plus `Broad` text/metadata and numbered badge.
- Removed language: green strike-through and removal label.
- Added language: blue styling and replacement label.
- Error/success/warning states include text and icons/borders, not color alone.

Contrast should be checked against WCAG 2.2 AA targets for normal/large text and controls. User-supplied content must not be rendered at faint placeholder contrast.

## Responsive breakpoints

The packaged stylesheet contains explicit rules around 1050, 760, 700, 520, 430, 320, and 280 pixels, plus reduced-motion handling. Required behavior:

- Wide layouts may use side-by-side cards/panes.
- Narrow layouts stack in reading order.
- Buttons and fields can grow to full width.
- Labels and headings wrap rather than clip.
- Dialogs remain inside the viewport with internal scrolling when necessary.
- Navigation remains reachable without horizontal document scrolling.
- Comparison content prioritizes readability over preserving a two-column layout.

## Text scaling and zoom

The release design target includes 125%, 150%, and 200% text scaling. At increased scaling:

- No control text is clipped.
- The document does not require horizontal scrolling for ordinary content.
- Fixed heights do not trap text.
- Important actions remain visible or reachable by vertical scrolling.
- Badges/chips wrap.
- Tables may use a deliberate responsive container only when the relationship cannot be represented as stacked rows.

## Motion

Respect `prefers-reduced-motion: reduce`. Avoid critical meaning that depends on animation. Progress should remain understandable when animation is disabled.

## Content accessibility

- Use plain-language action labels: “Create design plan,” “Save and generate,” “Build filing-readiness package.”
- Explain specialized patent/engineering terms near first use or in the glossary.
- Error messages state what happened, what was preserved, and what the user can do.
- Time estimates distinguish typical duration from hard timeout.
- Legal/professional cautions are concise, visible, and not hidden solely in terms.

## Manual review checklist

For every visible change, review at 280, 320, 360, 430, 768, 1024, and 1440 px, and at 125/150/200% text scaling:

- [ ] No horizontal document overflow.
- [ ] No clipped labels or buttons.
- [ ] Logical heading hierarchy.
- [ ] Keyboard-only completion of the workflow.
- [ ] Focus visible at every step.
- [ ] Modal focus/escape/return behavior.
- [ ] Screen-reader labels for icon-only controls.
- [ ] Status/error announcements are understandable.
- [ ] Color distinctions also have text/structure cues.
- [ ] Reduced-motion mode remains usable.
- [ ] High-contrast/forced-color review where available.
- [ ] Browser console and failed resource requests remain empty.

## Testing limitation

Automated Chromium tests can detect overflow, clipping, focus regressions, console errors, and expected labels. They cannot establish complete WCAG conformance or replace testing with NVDA/Orca/VoiceOver, keyboard-only users, screen magnification, and users with cognitive/visual/motor disabilities.
