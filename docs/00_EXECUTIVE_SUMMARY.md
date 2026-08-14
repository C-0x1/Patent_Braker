# Executive Summary

## Product

**Patent Braker 5.2.0** is a private Ubuntu application that helps patent counsel, inventors, and R&D teams decompose patent claims, explore technically distinct alternatives, preserve design histories, combine accepted alternatives, organize prior-art evidence, and prepare structured patentability/filing-readiness work product.

The application is not a legal opinion engine. It is an engineering ideation and evidence-organization workbench that deliberately exposes uncertainty, validation needs, related-claim risk, and doctrine-of-equivalents concerns.

## Core value proposition

Patent claims are difficult to reason about because one sentence can contain structures, operations, relationships, sequence constraints, signals, parameters, and required results. Patent Braker converts that sentence into two synchronized maps:

- **Atomic details:** narrowly scoped, independently changeable technical variables.
- **Broad architecture:** larger clause-level, functional, sequence, and system-level design levers.

A user can select any mixture of these levers, create named design plans, generate multiple coordinated alternatives, compare tradeoffs, accept or reject candidates, and combine compatible candidates into a new claim draft while retaining the candidate, plan, and conflict-resolution context represented in project state.

## Main workflows

1. **Review a patent:** load a supported Google Patents or Justia URL, reconstruct every complete numbered claim, select one claim, and map it.
2. **Paste claim text:** bypass website parsing and work directly with a complete claim.
3. **Try the offline demo:** inspect every major workspace without a network or OpenAI request.
4. **Strategic Patent Intelligence:** analyze one to eight patents against a product goal, claim concern, preserved functionality, constraints, jurisdictions, and timing.
5. **Design plans/workstreams:** coordinate mixed atomic and broad levers and generate multiple immutable candidates asynchronously.
6. **History:** preserve all candidate generations, exact submission snapshots, review statuses, notes, assemblies, intelligence reports, prior-art reports, and filing-package versions.
7. **Assemble:** combine accepted alternatives and explicitly resolve overlap conflicts.
8. **Prior art:** run non-exhaustive evidence discovery, preserve reference details, and add manually known evidence.
9. **Filing readiness:** build and revise structured attorney/inventor work product from an accepted assembly and selected evidence.

## Architecture

The application avoids the graphics failures encountered during earlier Qt/WebEngine versions. The current architecture is:

```text
Ubuntu launcher
    ↓
Private Python process
    ↓
ThreadingHTTPServer bound only to 127.0.0.1:<random-port>
    ↓
User’s normal browser
    ↕
Authenticated same-origin JSON API
    ↕
Case state, background jobs, patent parser, OpenAI service, private local storage
```

There is no Qt, Qt WebEngine, embedded Chromium executable, EGL, Vulkan, Zink, Mesa-driver selection, or application-owned graphics probe.

## Security posture

- Loopback-only server binding.
- Random bootstrap token exchanged for an HttpOnly, SameSite=Strict cookie.
- Separate CSRF token for every mutation.
- Host-header allowlist for localhost/loopback.
- Restrictive CSP, frame denial, no-referrer policy, and permission restrictions.
- Maximum 2 MB local JSON request body.
- Safe DOM construction through `textContent`/text nodes rather than untrusted HTML insertion.
- API key read only by Python from `OpenAI_API_Key`; never sent to browser JavaScript.
- Owner-private XDG directories and atomic writes.
- No patent claims or provider response bodies in logs.
- `store=False` on OpenAI Responses API requests.

## AI and recovery behavior

The OpenAI integration uses typed Pydantic schemas and one status-aware structured request path. It checks response completion/refusal state before parsing JSON. Claim mapping supports:

- Short-claim compact mapping.
- Automatic expansion from a 16,000-token floor toward a 32,000-token ceiling when supported.
- Compact-to-staged recovery.
- Separate overview/broad mapping and contiguous atomic sections.
- Section-level refinement and subdivision.
- Deterministic exact-text fallback when the smallest section repeatedly truncates.
- Local alignment, granularity, overlap, duplication, coverage, and ordering checks.
- Preservation of a valid first result when optional refinement fails.

## Product boundaries

Patent Braker does not determine claim construction, infringement, freedom to operate, patentability, validity, safety, manufacturability, or likelihood of allowance. It organizes hypotheses and draft work product for review. Qualified patent counsel, inventor verification, professional searching when appropriate, and engineering testing remain necessary.

## Release identity

This documentation is locked to Patent Braker 5.2.0 and the source archive hashes in `README.md`. The code package reports 134 deterministic tests and 21 rendered-browser tests per release tree, repeated across the canonical folder, ZIP extraction, and TAR extraction. During this documentation build, the 134 nonvisual tests were rerun successfully. The current documentation environment prevented Playwright from navigating to localhost (`ERR_BLOCKED_BY_ADMINISTRATOR`), so it did not independently rerun the visual suite; the original release evidence and visual-test source remain included and clearly identified.
