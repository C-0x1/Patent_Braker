"""Pure-text reconstruction helpers used by the web interface and exports."""

from __future__ import annotations

from .schemas import ClaimComponent, WorkaroundProposal
from .text_utils import find_component_spans


def candidate_claim_text(
    claim_text: str,
    component: ClaimComponent,
    proposal: WorkaroundProposal,
) -> tuple[str, str]:
    """Return a clean candidate claim and an alignment warning, if any.

    The exact selected component is located with the same whitespace-tolerant alignment
    routine used for visual highlighting. This avoids replacing a similarly worded but
    different occurrence elsewhere in the claim.
    """

    spans, _unmatched = find_component_spans(claim_text, [component])
    if not spans:
        return (
            claim_text + "\n\nPROPOSED REPLACEMENT FOR THE UNALIGNED TARGET: " + proposal.replacement_text,
            "The selected phrase could not be aligned exactly, so a clean in-place reconstruction was not possible.",
        )
    span = spans[0]
    return claim_text[: span.start] + proposal.replacement_text + claim_text[span.end :], ""
