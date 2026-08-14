"""Deterministic multi-lever candidate normalization and claim assembly.

All model output is treated as untrusted. This module aligns every edit back to
exact source-claim spans, rejects unaddressed selections, reconstructs candidate
claims locally, and exposes overlapping accepted candidates as explicit user
conflicts instead of silently choosing one.
"""

from __future__ import annotations

import difflib
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable, Sequence

from .schemas import (
    AssemblyConflict,
    AssemblyConflictOption,
    CandidateRecord,
    ClaimAnalysis,
    ClaimAssembly,
    ClaimComponent,
    MultiWorkaroundProposal,
    WorkaroundEdit,
)
from .text_utils import find_component_spans


class ProjectLogicError(ValueError):
    """Raised when a candidate or assembly cannot be safely reconstructed."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_urlsafe(12)}"


def all_components(analysis: ClaimAnalysis) -> list[ClaimComponent]:
    return [*analysis.components, *analysis.broad_components]


def component_lookup(analysis: ClaimAnalysis) -> dict[int, ClaimComponent]:
    return {item.id: item for item in all_components(analysis)}


def selected_components(analysis: ClaimAnalysis, component_ids: Sequence[int]) -> list[ClaimComponent]:
    lookup = component_lookup(analysis)
    result: list[ClaimComponent] = []
    seen: set[int] = set()
    for raw in component_ids:
        component_id = int(raw)
        if component_id in seen:
            continue
        component = lookup.get(component_id)
        if component is None:
            raise ProjectLogicError(f"Design lever {component_id} no longer exists in this claim map.")
        result.append(component)
        seen.add(component_id)
    if not result:
        raise ProjectLogicError("Select at least one atomic or broad design lever.")
    if len(result) > 40:
        raise ProjectLogicError("A workstream may contain at most 40 design levers.")
    return result


@dataclass(frozen=True, slots=True)
class AlignedEdit:
    edit: WorkaroundEdit
    start: int
    end: int


def _component_span(claim_text: str, component: ClaimComponent) -> tuple[int, int]:
    spans, _ = find_component_spans(claim_text, [component])
    if not spans:
        raise ProjectLogicError(
            f"The exact wording for design lever {component.id} could not be aligned to the current claim. "
            "Remap the claim before generating another candidate."
        )
    return spans[0].start, spans[0].end


def _containing_exact_span(
    claim_text: str,
    removed_text: str,
    minimum_start: int,
    minimum_end: int,
) -> tuple[int, int] | None:
    """Return an exact source occurrence that contains the selected spans.

    Model output is never trusted as an offset.  A proposed ``removed_text`` may
    nevertheless include adjacent claim language that must change for grammar,
    antecedent basis, or a downstream reference.  It is accepted only when the
    string occurs verbatim in the current claim and fully contains the minimal
    selected-lever region.
    """

    candidate = removed_text.strip()
    if not candidate:
        return None
    matches: list[tuple[int, int]] = []
    cursor = 0
    while True:
        start = claim_text.find(candidate, cursor)
        if start < 0:
            break
        end = start + len(candidate)
        if start <= minimum_start and end >= minimum_end:
            matches.append((start, end))
        cursor = start + 1
    if not matches:
        return None
    # Prefer the narrowest containing occurrence and then the one closest to the
    # selected region.  Equal strings normally have equal lengths, but keeping
    # the ordering explicit makes the rule deterministic.
    return min(matches, key=lambda item: (item[1] - item[0], minimum_start - item[0], item[0]))


def _aligned_source_span(
    claim_text: str,
    component_spans: Sequence[tuple[int, int]],
    removed_text: str,
    *,
    allow_extension: bool,
) -> tuple[int, int, bool]:
    minimum_start = min(item[0] for item in component_spans)
    minimum_end = max(item[1] for item in component_spans)
    if allow_extension:
        containing = _containing_exact_span(claim_text, removed_text, minimum_start, minimum_end)
        if containing is not None:
            return containing[0], containing[1], containing != (minimum_start, minimum_end)
    return minimum_start, minimum_end, False


def normalize_multi_proposal(
    claim_text: str,
    analysis: ClaimAnalysis,
    selected_ids: Sequence[int],
    proposal: MultiWorkaroundProposal,
) -> tuple[MultiWorkaroundProposal, str, list[str]]:
    """Normalize untrusted model edits and reconstruct one clean candidate claim.

    Component IDs remain the source of truth.  A valid exact ``removed_text``
    may extend the minimal selected region when adjacent wording must change to
    preserve grammar, antecedent basis, or dependent references.  Paraphrased
    or non-containing source text is discarded and the minimal exact span is
    used instead.
    """

    components = selected_components(analysis, selected_ids)
    selected_order = [item.id for item in components]
    if set(proposal.targeted_component_ids) != set(selected_order):
        raise ProjectLogicError("The candidate did not preserve the exact selected-lever set.")

    lookup = {item.id: item for item in components}
    used_ids: set[int] = set()
    aligned: list[AlignedEdit] = []
    warnings: list[str] = []

    for raw_edit in proposal.edits:
        ids = list(dict.fromkeys(int(item) for item in raw_edit.component_ids))
        if not ids:
            raise ProjectLogicError("A candidate edit did not identify any selected design lever.")
        unknown = [item for item in ids if item not in lookup]
        if unknown:
            raise ProjectLogicError(f"A candidate edit referenced unselected design levers: {unknown}")
        duplicated = sorted(set(ids).intersection(used_ids))
        if duplicated:
            raise ProjectLogicError(
                "The candidate addressed the same design lever in multiple edits, which makes reconstruction ambiguous: "
                + ", ".join(str(item) for item in duplicated)
            )
        spans = [_component_span(claim_text, lookup[item]) for item in ids]
        minimum_start = min(item[0] for item in spans)
        minimum_end = max(item[1] for item in spans)
        start, end, extended_context = _aligned_source_span(
            claim_text,
            spans,
            raw_edit.removed_text,
            allow_extension=raw_edit.uses_consequential_context,
        )
        exact_source = claim_text[start:end]
        replacement = raw_edit.replacement_text.strip()
        if not replacement:
            raise ProjectLogicError("A candidate edit returned an empty replacement.")
        if exact_source.casefold() == replacement.casefold():
            raise ProjectLogicError("A candidate edit did not materially change the selected claim language.")
        normalized = raw_edit.model_copy(deep=True)
        normalized.component_ids = ids
        if extended_context:
            warnings.append(
                f"Edit {len(aligned) + 1} includes adjacent exact claim wording so dependent language remains coherent; review that consequential context."
            )
        elif raw_edit.uses_consequential_context and _containing_exact_span(
            claim_text, raw_edit.removed_text, minimum_start, minimum_end
        ) is None:
            warnings.append(
                f"Edit {len(aligned) + 1} requested consequential context, but its removed_text was not one exact containing source span; Patent Braker used the minimal exact selected span instead."
            )
        elif " ".join(raw_edit.removed_text.split()).casefold() != " ".join(exact_source.split()).casefold():
            warnings.append(
                f"Patent Braker aligned edit {len(aligned) + 1} to the minimal exact source span rather than the model's paraphrased or non-containing removed_text."
            )
        normalized.removed_text = exact_source
        normalized.replacement_text = replacement
        aligned.append(AlignedEdit(normalized, start, end))
        used_ids.update(ids)

    missing = [item for item in selected_order if item not in used_ids]
    if missing:
        raise ProjectLogicError(
            "The candidate did not address every selected design lever: " + ", ".join(str(item) for item in missing)
        )

    aligned.sort(key=lambda item: (item.start, item.end))
    for prior, current in zip(aligned, aligned[1:]):
        if current.start < prior.end:
            raise ProjectLogicError(
                "The generated edits overlap each other. Patent Braker rejected the candidate instead of applying an ambiguous claim reconstruction."
            )

    candidate_claim = claim_text
    for item in reversed(aligned):
        candidate_claim = candidate_claim[: item.start] + item.edit.replacement_text + candidate_claim[item.end :]

    normalized_proposal = proposal.model_copy(deep=True)
    normalized_proposal.targeted_component_ids = selected_order
    normalized_proposal.edits = [item.edit for item in aligned]
    return normalized_proposal, candidate_claim, warnings


def candidate_similarity(candidate_claim: str, prior_claims: Iterable[str]) -> float:
    candidate = " ".join(candidate_claim.casefold().split())
    if not candidate:
        return 1.0
    highest = 0.0
    for prior in prior_claims:
        normalized = " ".join(str(prior).casefold().split())
        if not normalized:
            continue
        highest = max(highest, difflib.SequenceMatcher(None, candidate, normalized, autojunk=False).ratio())
    return highest


def make_candidate_record(
    *,
    workstream_id: str,
    generation_number: int,
    components: Sequence[ClaimComponent],
    objective: str,
    constraints: str,
    proposal: MultiWorkaroundProposal,
    candidate_claim: str,
    warnings: Sequence[str],
) -> CandidateRecord:
    now = utc_now()
    return CandidateRecord(
        id=new_id("cand"),
        workstream_id=workstream_id,
        generation_number=generation_number,
        selected_component_ids=[item.id for item in components],
        component_snapshot=[item.model_copy(deep=True) for item in components],
        objective_snapshot=objective.strip(),
        constraints_snapshot=constraints.strip(),
        proposal=proposal.model_copy(deep=True),
        candidate_claim=candidate_claim,
        alignment_warnings=list(warnings),
        status="review",
        review_notes="",
        created_at=now,
        updated_at=now,
    )


@dataclass(frozen=True, slots=True)
class CandidateSpanEdit:
    candidate_id: str
    candidate_label: str
    start: int
    end: int
    replacement_text: str


def _candidate_span_edits(claim_text: str, candidate: CandidateRecord) -> list[CandidateSpanEdit]:
    component_by_id = {item.id: item for item in candidate.component_snapshot}
    result: list[CandidateSpanEdit] = []
    for edit in candidate.proposal.edits:
        spans: list[tuple[int, int]] = []
        for component_id in edit.component_ids:
            component = component_by_id.get(component_id)
            if component is None:
                raise ProjectLogicError(
                    f"Candidate {candidate.id} has incomplete component provenance and cannot be assembled safely."
                )
            spans.append(_component_span(claim_text, component))
        start, end, _ = _aligned_source_span(
            claim_text, spans, edit.removed_text, allow_extension=edit.uses_consequential_context
        )
        if claim_text[start:end] != edit.removed_text:
            raise ProjectLogicError(
                f"Candidate {candidate.id} no longer has an exact source-span record and cannot be assembled safely."
            )
        result.append(
            CandidateSpanEdit(
                candidate_id=candidate.id,
                candidate_label=f"{candidate.proposal.title} · generation {candidate.generation_number}",
                start=start,
                end=end,
                replacement_text=edit.replacement_text,
            )
        )
    result.sort(key=lambda item: (item.start, item.end))
    for prior, current in zip(result, result[1:]):
        if current.start < prior.end:
            raise ProjectLogicError(f"Candidate {candidate.id} contains internally overlapping edits.")
    return result


def _connected_overlap_groups(edits: Sequence[CandidateSpanEdit]) -> list[list[CandidateSpanEdit]]:
    if not edits:
        return []
    ordered = sorted(edits, key=lambda item: (item.start, item.end, item.candidate_id))
    groups: list[list[CandidateSpanEdit]] = []
    current = [ordered[0]]
    current_end = ordered[0].end
    for item in ordered[1:]:
        if item.start < current_end:
            current.append(item)
            current_end = max(current_end, item.end)
        else:
            groups.append(current)
            current = [item]
            current_end = item.end
    groups.append(current)
    return groups


def _apply_edits_to_region(
    original_claim: str,
    region_start: int,
    region_end: int,
    edits: Sequence[CandidateSpanEdit],
) -> str:
    text = original_claim[region_start:region_end]
    for item in sorted(edits, key=lambda value: (value.start, value.end), reverse=True):
        relative_start = item.start - region_start
        relative_end = item.end - region_start
        text = text[:relative_start] + item.replacement_text + text[relative_end:]
    return text


def build_claim_assembly(
    claim_text: str,
    candidates: Sequence[CandidateRecord],
    *,
    name: str,
    assembly_id: str | None = None,
    existing_conflicts: Sequence[AssemblyConflict] | None = None,
) -> ClaimAssembly:
    if not candidates:
        raise ProjectLogicError("Select at least one candidate to assemble.")
    ids = [item.id for item in candidates]
    if len(ids) != len(set(ids)):
        raise ProjectLogicError("The same candidate cannot be added to an assembly twice.")

    all_edits: list[CandidateSpanEdit] = []
    for candidate in candidates:
        all_edits.extend(_candidate_span_edits(claim_text, candidate))

    prior_by_signature: dict[tuple[int, int, tuple[str, ...]], AssemblyConflict] = {}
    for conflict in existing_conflicts or []:
        prior_by_signature[(conflict.original_start, conflict.original_end, tuple(sorted(conflict.candidate_ids)))] = conflict

    nonconflicting: list[CandidateSpanEdit] = []
    conflicts: list[AssemblyConflict] = []
    for group in _connected_overlap_groups(all_edits):
        candidate_ids = sorted({item.candidate_id for item in group})
        if len(candidate_ids) == 1:
            nonconflicting.extend(group)
            continue
        start = min(item.start for item in group)
        end = max(item.end for item in group)
        options: list[AssemblyConflictOption] = []
        for candidate_id in candidate_ids:
            candidate_edits = [item for item in group if item.candidate_id == candidate_id]
            label = candidate_edits[0].candidate_label
            options.append(
                AssemblyConflictOption(
                    candidate_id=candidate_id,
                    label=label,
                    replacement_text=_apply_edits_to_region(claim_text, start, end, candidate_edits),
                )
            )
        signature = (start, end, tuple(candidate_ids))
        prior = prior_by_signature.get(signature)
        if prior is not None:
            conflict = prior.model_copy(deep=True)
            conflict.options = options
            conflict.original_text = claim_text[start:end]
            conflict.candidate_ids = candidate_ids
            if conflict.resolution == "candidate" and conflict.selected_candidate_id not in candidate_ids:
                conflict.resolution = "unresolved"
                conflict.selected_candidate_id = ""
                conflict.resolved_text = ""
        else:
            conflict = AssemblyConflict(
                id=new_id("conflict"),
                original_start=start,
                original_end=end,
                original_text=claim_text[start:end],
                candidate_ids=candidate_ids,
                options=options,
                resolution="unresolved",
                selected_candidate_id="",
                resolved_text="",
            )
        conflicts.append(conflict)

    replacement_regions: list[tuple[int, int, str]] = [
        (item.start, item.end, item.replacement_text) for item in nonconflicting
    ]
    for conflict in conflicts:
        if conflict.resolution == "candidate":
            option = next(
                (item for item in conflict.options if item.candidate_id == conflict.selected_candidate_id),
                None,
            )
            replacement = option.replacement_text if option is not None else conflict.original_text
        elif conflict.resolution == "custom":
            replacement = conflict.resolved_text
        elif conflict.resolution == "original":
            replacement = conflict.original_text
        else:
            replacement = conflict.original_text
        replacement_regions.append((conflict.original_start, conflict.original_end, replacement))

    replacement_regions.sort(key=lambda item: (item[0], item[1]))
    for prior, current in zip(replacement_regions, replacement_regions[1:]):
        if current[0] < prior[1]:
            raise ProjectLogicError("Internal assembly regions overlap after conflict grouping.")

    assembled = claim_text
    for start, end, replacement in reversed(replacement_regions):
        assembled = assembled[:start] + replacement + assembled[end:]

    unresolved = [item for item in conflicts if item.resolution == "unresolved"]
    now = utc_now()
    warnings: list[str] = []
    if unresolved:
        warnings.append(
            f"{len(unresolved)} overlapping edit conflict{'s' if len(unresolved) != 1 else ''} must be resolved before acceptance."
        )
    if len(candidates) > 1:
        warnings.append(
            "This claim combines independently generated alternatives. Review cross-candidate technical interaction, antecedent basis, claim grammar, enablement, and specification support before acceptance."
        )
    return ClaimAssembly(
        id=assembly_id or new_id("assembly"),
        name=name.strip()[:220] or "Combined candidate claim",
        candidate_ids=ids,
        assembled_claim=assembled,
        conflicts=conflicts,
        warnings=warnings,
        status="needs_resolution" if unresolved else "ready",
        accepted=False,
        created_at=now,
        updated_at=now,
    )


def resolve_assembly_conflict(
    claim_text: str,
    candidates: Sequence[CandidateRecord],
    assembly: ClaimAssembly,
    conflict_id: str,
    *,
    resolution: str,
    candidate_id: str = "",
    custom_text: str = "",
) -> ClaimAssembly:
    updated = assembly.model_copy(deep=True)
    conflict = next((item for item in updated.conflicts if item.id == conflict_id), None)
    if conflict is None:
        raise ProjectLogicError("That assembly conflict no longer exists.")
    if resolution == "candidate":
        if candidate_id not in conflict.candidate_ids:
            raise ProjectLogicError("Choose one of the candidate options shown for this conflict.")
        conflict.resolution = "candidate"
        conflict.selected_candidate_id = candidate_id
        conflict.resolved_text = ""
    elif resolution == "custom":
        custom = custom_text.strip()
        if not custom:
            raise ProjectLogicError("Enter the exact claim wording to use for the custom resolution.")
        if len(custom) > 24000:
            raise ProjectLogicError("The custom conflict resolution is unexpectedly long.")
        conflict.resolution = "custom"
        conflict.selected_candidate_id = ""
        conflict.resolved_text = custom
    elif resolution == "original":
        conflict.resolution = "original"
        conflict.selected_candidate_id = ""
        conflict.resolved_text = conflict.original_text
    else:
        raise ProjectLogicError("Conflict resolution must be candidate, custom, or original.")

    rebuilt = build_claim_assembly(
        claim_text,
        candidates,
        name=updated.name,
        assembly_id=updated.id,
        existing_conflicts=updated.conflicts,
    )
    rebuilt.created_at = assembly.created_at
    rebuilt.accepted = False
    return rebuilt
