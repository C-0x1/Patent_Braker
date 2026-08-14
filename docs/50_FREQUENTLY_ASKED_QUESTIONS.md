# Frequently Asked Questions

## Is Patent Braker a legal opinion?

No. It creates engineering hypotheses and draft/review work product. Qualified counsel must evaluate scope, infringement, validity, patentability, and filing decisions.

## Does it guarantee a patent will issue?

No. The filing-readiness package identifies draft content, support, evidence, and gaps; it cannot control examiner search or legal judgment.

## Are prior-art results exhaustive?

No. They are search directions/evidence leads plus manual evidence organization. Professional searching may be required.

## Why are there atomic and broad levers?

Atomic levers isolate small exact technical limitations. Broad levers represent larger architectural clauses. A design plan can combine both.

## Why use multiple workstreams?

They preserve independent engineering hypotheses, objectives, constraints, and candidate histories so unrelated mechanisms are not mixed prematurely.

## Can candidates be generated at the same time?

Yes, different workstreams can have independent background jobs within bounded concurrency. Duplicate generation for the same active workstream is deduplicated.

## Are old candidates overwritten?

No. Candidates are immutable history records; review status/notes can be updated, but new generations are new records.

## How are different candidates combined?

Accepted candidates can be assembled. Non-overlapping edits apply automatically; overlapping edits require explicit resolution.

## Where are projects stored?

Under `${XDG_DATA_HOME:-$HOME/.local/share}/Patent_Braker/sessions` by default.

## Why do recent projects remain after installing a new version?

They are local user data outside the extracted application folder. Use the safe clear command only when desired.

## Does all data stay local?

No. Local storage and UI are on the computer, but requested AI operations send selected context to OpenAI, and patent loading contacts the patent site.

## Why does the app use my normal browser?

It avoids the Qt/embedded Chromium GPU failures encountered in early versions and provides a responsive, familiar UI while keeping the service loopback-only.

## What if Google Patents or Justia changes?

Use the permanent manual claim-paste fallback and report a sanitized parser issue.

## What if mapping reaches the output limit?

The application expands the ceiling once, switches to staged contiguous segments, subdivides failing segments, and preserves completed work.

## How do I verify the installation?

Run `./verify_installation.sh --all` on the target Ubuntu machine.

## Can I use this as a shared law-firm server?

Not in 5.2.0. It is a single-user localhost product, not a multi-tenant network service.
