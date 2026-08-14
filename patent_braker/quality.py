"""Local quality checks for model-produced claim maps and alternatives."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .schemas import ClaimAnalysis, WorkaroundProposal
from .text_utils import find_component_spans


WORD_RE = re.compile(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)?")


@dataclass(frozen=True, slots=True)
class AnalysisQuality:
    score: int
    needs_refinement: bool
    issues: tuple[str, ...]


def word_count(text: str) -> int:
    return len(WORD_RE.findall(text))


def evaluate_analysis_quality(claim_text: str, analysis: ClaimAnalysis) -> AnalysisQuality:
    issues: list[str] = []
    components = analysis.components
    score = 100

    claim_words = max(1, word_count(claim_text))
    target_min = 5 if claim_words < 55 else 9 if claim_words < 140 else 14
    if len(components) < target_min:
        issues.append(f"Only {len(components)} atomic variables were returned; this claim should usually yield at least {target_min}.")
        score -= min(30, (target_min - len(components)) * 4)

    counts = [word_count(item.exact_text) for item in components]
    average = sum(counts) / max(1, len(counts))
    if average > 8:
        issues.append(f"Atomic phrases average {average:.1f} words and remain too clause-level.")
        score -= min(24, round((average - 8) * 4))
    long_items = [count for count in counts if count > 12]
    if long_items:
        issues.append(f"{len(long_items)} atomic phrase(s) exceed 12 words.")
        score -= min(20, len(long_items) * 4)

    normalized = [re.sub(r"\s+", " ", item.exact_text.strip()).casefold() for item in components]
    duplicates = len(normalized) - len(set(normalized))
    if duplicates:
        issues.append(f"{duplicates} duplicate atomic phrase(s) were returned.")
        score -= min(20, duplicates * 6)

    spans, unmatched = find_component_spans(claim_text, components)
    if unmatched:
        issues.append(f"{len(unmatched)} atomic phrase(s) do not align back to the exact claim text.")
        score -= min(30, len(unmatched) * 5)

    # Count only non-whitespace characters on both sides so formatting cannot inflate coverage.
    aligned_chars = sum(len(re.sub(r"\s+", "", claim_text[span.start : span.end])) for span in spans)
    nonspace_chars = max(1, len(re.sub(r"\s+", "", claim_text)))
    coverage = min(1.0, aligned_chars / nonspace_chars)
    if coverage < 0.28:
        issues.append(f"Atomic phrases cover only about {coverage * 100:.0f}% of the claim text.")
        score -= 20

    if len(analysis.broad_components) < 3:
        issues.append("Fewer than three broader architecture/clause levers were returned.")
        score -= 8
    if len(analysis.broad_components) > 18:
        issues.append("The broad map is too large to remain a useful high-level view.")
        score -= 5

    score = max(0, min(100, score))
    return AnalysisQuality(score=score, needs_refinement=score < 78, issues=tuple(issues))


def proposal_similarity(candidate: WorkaroundProposal, prior: list[WorkaroundProposal]) -> float:
    """Return maximum token Jaccard similarity against prior replacement/mechanism text."""

    def tokens(value: str) -> set[str]:
        return {item.casefold() for item in WORD_RE.findall(value) if len(item) > 2}

    current = tokens(candidate.replacement_text + " " + candidate.technical_mechanism)
    if not current:
        return 1.0
    best = 0.0
    for item in prior:
        other = tokens(item.replacement_text + " " + item.technical_mechanism)
        union = current | other
        if union:
            best = max(best, len(current & other) / len(union))
    return best
