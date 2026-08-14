"""OpenAI Responses API integration with validation, adaptive budgets, and staged claim mapping."""

from __future__ import annotations

import copy
import json
import logging
import math
import re
from typing import Callable, Literal, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from .config import AppSettings, ConfigurationError, load_api_key
from .prompts import (
    COMMON_INSTRUCTIONS,
    atomic_segment_prompt,
    atomic_segment_refinement_prompt,
    claim_analysis_prompt,
    claim_analysis_refinement_prompt,
    claim_overview_broad_prompt,
    deep_explanation_prompt,
    filing_package_prompt,
    multi_explanation_prompt,
    multi_workaround_prompt,
    prior_art_prompt,
    strategic_intelligence_prompt,
    workaround_prompt,
    workaround_refinement_prompt,
)
from .quality import evaluate_analysis_quality, proposal_similarity, word_count
from .schemas import (
    ClaimAnalysis,
    ClaimComponent,
    DeepExplanation,
    GeneratedAtomicMap,
    GeneratedClaimAnalysis,
    GeneratedClaimComponent,
    CandidateRecord,
    FilingPackage,
    MultiWorkaroundProposal,
    PriorArtReport,
    StrategicIntelligenceReport,
    GeneratedOverviewBroadMap,
    WorkaroundProposal,
)
from .project_logic import ProjectLogicError, candidate_similarity, normalize_multi_proposal, selected_components
from .text_utils import (
    claim_word_count,
    find_component_spans,
    order_components_by_claim,
    split_claim_for_atomic_analysis,
    validate_claim_text,
)

LOGGER = logging.getLogger(__name__)
SchemaT = TypeVar("SchemaT", bound=BaseModel)
ProgressCallback = Callable[[int, str, str], None]

MAX_STRUCTURED_OUTPUT_TOKENS = 32_000
DEFAULT_STRUCTURED_TOKEN_FLOOR = 16_000
SHORT_COMBINED_CLAIM_WORDS = 140
MAX_ATOMIC_COMPONENTS = 64
MAX_BROAD_COMPONENTS = 20
MAX_SEGMENT_SPLIT_DEPTH = 2


def _progress(callback: ProgressCallback | None, value: int, stage: str, detail: str) -> None:
    if callback is not None:
        callback(value, stage, detail)


class AIServiceError(RuntimeError):
    """User-presentable failure from configuration, transport, API, or validation."""


class TerminalAIServiceError(AIServiceError):
    """Failure that should not be retried through a compatibility path."""


class OutputLimitExceeded(AIServiceError):
    """A completed provider call stopped because its combined reasoning/output budget ended."""

    def __init__(self, *, token_budget: int, reason: str = "max_output_tokens"):
        self.token_budget = int(token_budget)
        self.reason = reason
        super().__init__(
            "OpenAI reached the combined reasoning-and-output ceiling "
            f"({self.token_budget:,} tokens; {reason}). Patent Braker will use its staged recovery path when available."
        )


class StructuredOutputError(AIServiceError):
    """The provider completed, but the returned object did not validate."""


class AIService:
    def __init__(self, settings: AppSettings):
        self.settings = settings

    def _client(self):
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover - verified by launcher
            raise AIServiceError("The OpenAI Python package is not installed. Run run_patent_braker.sh again.") from exc
        try:
            key = load_api_key()
        except ConfigurationError as exc:
            raise AIServiceError(str(exc)) from exc
        timeout = httpx.Timeout(float(self.settings.timeout_seconds), connect=25.0)
        try:
            return OpenAI(api_key=key, timeout=timeout, max_retries=0)
        except Exception as exc:  # noqa: BLE001
            raise AIServiceError(
                f"The OpenAI client could not initialize ({exc.__class__.__name__}). "
                "Run ./verify_installation.sh --api; if needed, run ./run_patent_braker.sh --repair."
            ) from exc

    # ------------------------------------------------------------------
    # Claim mapping
    # ------------------------------------------------------------------
    def analyze_claim(self, claim_text: str, progress: ProgressCallback | None = None) -> ClaimAnalysis:
        _progress(progress, 3, "Validating complete claim", "Checking claim size and normalizing whitespace before request planning.")
        claim_text = validate_claim_text(claim_text)
        words = claim_word_count(claim_text)

        analysis: ClaimAnalysis | None = None
        used_staged_recovery = False
        staged_recovery_caution = ""
        if words <= SHORT_COMBINED_CLAIM_WORDS:
            _progress(
                progress,
                8,
                "Preparing compact first-principles map",
                f"This {words}-word claim fits the compact structured path. A truncation will automatically switch to staged mapping.",
            )
            try:
                generated = self._structured_request(
                    GeneratedClaimAnalysis,
                    claim_analysis_prompt(claim_text),
                    task_name="compact claim decomposition",
                    progress=progress,
                    progress_range=(12, 58),
                    token_floor=DEFAULT_STRUCTURED_TOKEN_FLOOR,
                )
                analysis = self._analysis_from_generated(claim_text, generated)
            except OutputLimitExceeded as exc:
                used_staged_recovery = True
                staged_recovery_caution = (
                    "The compact combined response reached its expanded reasoning/output ceiling, so Patent Braker "
                    "completed this map through independently recoverable staged sections."
                )
                LOGGER.warning("Compact claim mapping switched to staged recovery (%s).", exc.__class__.__name__)
                _progress(
                    progress,
                    18,
                    "Switching to staged claim mapping",
                    "The all-in-one object reached its expanded output ceiling. Patent Braker is preserving the task and mapping the overview and atomic sections separately.",
                )
            except StructuredOutputError as exc:
                used_staged_recovery = True
                staged_recovery_caution = (
                    "The compact combined response did not validate as one complete structured object, so Patent Braker "
                    "completed this map through independently recoverable staged sections."
                )
                LOGGER.warning("Compact claim mapping switched to staged recovery (%s).", exc.__class__.__name__)
                _progress(
                    progress,
                    18,
                    "Switching to staged claim mapping",
                    "The all-in-one object did not validate. Patent Braker is preserving the task and mapping the overview and atomic sections separately.",
                )
        else:
            used_staged_recovery = True
            segments = split_claim_for_atomic_analysis(claim_text)
            _progress(
                progress,
                8,
                "Planning a staged first-principles map",
                f"This {words}-word claim will be analyzed as one overview plus {len(segments)} bounded atomic section(s), preventing one large JSON object from ending the whole task.",
            )

        if analysis is None:
            analysis = self._analyze_claim_staged(
                claim_text,
                progress=progress,
                progress_range=(58, 88) if used_staged_recovery and words <= SHORT_COMBINED_CLAIM_WORDS else (12, 88),
            )
            if staged_recovery_caution:
                analysis.analysis_cautions.append(staged_recovery_caution)

        _progress(
            progress,
            90,
            "Checking exact-text alignment",
            "Ordering variables by claim position and measuring granularity, duplication, phrase length, and claim coverage.",
        )
        analysis = self._normalize_analysis(claim_text, analysis)
        quality = evaluate_analysis_quality(claim_text, analysis)

        # A compact result can be repaired in one compact request. Staged results already
        # perform section-level checks and must not be discarded because an optional global
        # refinement is truncated.
        if quality.needs_refinement and not used_staged_recovery:
            LOGGER.info("Compact claim map quality gate requested one refinement pass (score=%s).", quality.score)
            _progress(
                progress,
                92,
                "Refining the compact claim map",
                f"The first map scored {quality.score}/100 locally. One concise corrective pass is being attempted; the validated first map remains available if that pass cannot complete.",
            )
            try:
                refined_generated = self._structured_request(
                    GeneratedClaimAnalysis,
                    claim_analysis_refinement_prompt(claim_text, analysis, list(quality.issues)),
                    task_name="compact claim-map refinement",
                    progress=progress,
                    progress_range=(92, 96),
                    token_floor=DEFAULT_STRUCTURED_TOKEN_FLOOR,
                )
                refined = self._normalize_analysis(claim_text, self._analysis_from_generated(claim_text, refined_generated))
                refined_quality = evaluate_analysis_quality(claim_text, refined)
                if refined_quality.score >= quality.score:
                    analysis, quality = refined, refined_quality
            except AIServiceError:
                analysis.analysis_cautions.append(
                    "The optional compact refinement could not complete; the validated first map was retained instead."
                )

        analysis.quality_score = quality.score
        analysis.quality_notes = list(quality.issues)
        if quality.needs_refinement:
            analysis.analysis_cautions.append(
                "The local granularity/alignment quality gate remained below its preferred threshold; review the highlighted map before relying on it."
            )
        analysis.analysis_cautions = self._dedupe_strings(analysis.analysis_cautions)[:30]
        _progress(
            progress,
            98,
            "Finalizing claim map",
            f"Validated {len(analysis.components)} atomic and {len(analysis.broad_components)} broad design levers. Quality score: {analysis.quality_score}/100.",
        )
        return analysis

    def _analyze_claim_staged(
        self,
        claim_text: str,
        *,
        progress: ProgressCallback | None,
        progress_range: tuple[int, int] = (12, 88),
    ) -> ClaimAnalysis:
        segments = split_claim_for_atomic_analysis(claim_text)
        cautions: list[str] = []
        stage_low, stage_high = progress_range
        overview_high = stage_low + max(4, round((stage_high - stage_low) * 0.20))
        overview_high = min(stage_high - 1, overview_high)

        _progress(
            progress,
            stage_low,
            "Mapping purpose and architecture",
            f"Request 1 is producing a compact overview and broad map. Atomic detail will follow in {len(segments)} independently recoverable section(s).",
        )
        try:
            overview = self._structured_request(
                GeneratedOverviewBroadMap,
                claim_overview_broad_prompt(claim_text),
                task_name="claim overview and broad map",
                progress=progress,
                progress_range=(stage_low, overview_high),
                token_floor=10_000,
            )
            broad_components, broad_dropped = self._components_from_generated(
                claim_text,
                overview.broad_components,
                granularity="broad",
            )
            if broad_dropped:
                cautions.append(f"{broad_dropped} broad phrase(s) that did not align to the exact claim were omitted locally.")
            if not broad_components:
                broad_components = self._fallback_components(claim_text, granularity="broad")
                cautions.append("The provider broad map contained no alignable phrases, so Patent Braker created a deterministic clause-level fallback map.")
            claim_type = overview.claim_type
            summary = overview.plain_language_summary
            intended_result = overview.intended_result
            principles = overview.governing_principles
            inherited_warning = overview.inherited_limitations_warning
            cautions.extend(overview.analysis_cautions)
        except (OutputLimitExceeded, StructuredOutputError):
            broad_components = self._fallback_components(claim_text, granularity="broad")
            claim_type, summary, intended_result, principles, inherited_warning = self._fallback_overview(claim_text)
            cautions.append(
                "The overview response reached a provider size/validation boundary; Patent Braker retained the workflow with a deterministic local overview and broad map."
            )

        atomic_components: list[ClaimComponent] = []
        segment_count = len(segments)
        start_progress, end_progress = overview_high, stage_high
        width = max(1, end_progress - start_progress)
        for index, segment in enumerate(segments, start=1):
            low = start_progress + math.floor(width * (index - 1) / segment_count)
            high = start_progress + math.floor(width * index / segment_count)
            mapped, segment_cautions = self._map_atomic_segment(
                claim_text,
                segment,
                segment_index=index,
                segment_count=segment_count,
                progress=progress,
                progress_range=(low, max(low + 1, high)),
                depth=0,
            )
            atomic_components.extend(mapped)
            cautions.extend(segment_cautions)

        if not atomic_components:
            atomic_components = self._fallback_components(claim_text, granularity="granular")
            cautions.append("No alignable provider atomic phrases remained, so the complete atomic map was reconstructed locally.")

        atomic_components = self._evenly_limit_components(atomic_components, MAX_ATOMIC_COMPONENTS)
        broad_components = self._evenly_limit_components(broad_components, MAX_BROAD_COMPONENTS)
        if len(atomic_components) >= MAX_ATOMIC_COMPONENTS:
            cautions.append(
                "The atomic map reached the 64-variable interface limit; variables were retained evenly across the complete claim rather than only from its beginning."
            )

        return ClaimAnalysis(
            claim_type=claim_type,
            plain_language_summary=summary,
            intended_result=intended_result,
            governing_principles=self._dedupe_strings(principles)[:16],
            components=atomic_components,
            broad_components=broad_components,
            inherited_limitations_warning=inherited_warning,
            analysis_cautions=self._dedupe_strings(cautions)[:30],
        ).normalize_all_ids()

    def _map_atomic_segment(
        self,
        claim_text: str,
        segment_text: str,
        *,
        segment_index: int,
        segment_count: int,
        progress: ProgressCallback | None,
        progress_range: tuple[int, int],
        depth: int,
    ) -> tuple[list[ClaimComponent], list[str]]:
        low, high = progress_range
        _progress(
            progress,
            low,
            f"Mapping atomic section {segment_index} of {segment_count}",
            f"Analyzing a bounded {claim_word_count(segment_text)}-word section. A token ceiling affects only this section, not the completed sections.",
        )
        try:
            generated = self._structured_request(
                GeneratedAtomicMap,
                atomic_segment_prompt(claim_text, segment_text, segment_index, segment_count),
                task_name=f"atomic section {segment_index} of {segment_count}",
                progress=progress,
                progress_range=(low, max(low + 1, high - 1)),
                token_floor=12_000,
            )
            components, dropped = self._components_from_generated(
                segment_text,
                generated.components,
                granularity="granular",
            )
            cautions = list(generated.cautions)
            if dropped:
                cautions.append(f"Section {segment_index}: {dropped} non-aligning or overlapping phrase(s) were omitted locally.")
            if not components:
                raise StructuredOutputError("The section response contained no exact phrases that align to the claim.")

            issues, score = self._atomic_segment_quality(segment_text, components)
            if issues:
                _progress(
                    progress,
                    max(low, high - 2),
                    f"Refining atomic section {segment_index}",
                    f"The first section map scored {score}/100 locally. One concise section-only correction is being attempted while the first map is retained.",
                )
                try:
                    refined_generated = self._structured_request(
                        GeneratedAtomicMap,
                        atomic_segment_refinement_prompt(
                            claim_text,
                            segment_text,
                            segment_index,
                            segment_count,
                            components,
                            issues,
                        ),
                        task_name=f"atomic section {segment_index} refinement",
                        progress=progress,
                        progress_range=(max(low, high - 2), high),
                        token_floor=12_000,
                    )
                    refined, refined_dropped = self._components_from_generated(
                        segment_text,
                        refined_generated.components,
                        granularity="granular",
                    )
                    refined_issues, refined_score = self._atomic_segment_quality(segment_text, refined)
                    if refined and refined_score >= score:
                        components = refined
                        issues = refined_issues
                        cautions.extend(refined_generated.cautions)
                        if refined_dropped:
                            cautions.append(
                                f"Section {segment_index}: {refined_dropped} non-aligning phrase(s) from the optional refinement were omitted."
                            )
                except AIServiceError:
                    cautions.append(
                        f"Section {segment_index}: the optional granularity refinement did not complete; its validated first-pass map was retained."
                    )
            if issues:
                cautions.append(f"Section {segment_index} local quality note: {'; '.join(issues[:3])}")
            return components, self._dedupe_strings(cautions)
        except OutputLimitExceeded:
            # Reduce only the failed section. Successful overview/sections remain intact.
            if depth < MAX_SEGMENT_SPLIT_DEPTH and claim_word_count(segment_text) > 34:
                subsegments = split_claim_for_atomic_analysis(
                    segment_text,
                    target_words=max(18, min(48, claim_word_count(segment_text) // 2)),
                    max_words=max(26, min(64, math.ceil(claim_word_count(segment_text) * 0.62))),
                    min_words=12,
                )
                if len(subsegments) > 1:
                    _progress(
                        progress,
                        low,
                        f"Splitting atomic section {segment_index}",
                        f"That section reached its expanded output ceiling. It is now being mapped as {len(subsegments)} smaller contiguous part(s); completed work is preserved.",
                    )
                    all_components: list[ClaimComponent] = []
                    all_cautions: list[str] = [
                        f"Section {segment_index} was automatically divided after reaching the provider output ceiling."
                    ]
                    span = max(1, high - low)
                    for sub_index, subsegment in enumerate(subsegments, start=1):
                        sub_low = low + math.floor(span * (sub_index - 1) / len(subsegments))
                        sub_high = low + math.floor(span * sub_index / len(subsegments))
                        mapped, nested_cautions = self._map_atomic_segment(
                            claim_text,
                            subsegment,
                            segment_index=segment_index,
                            segment_count=segment_count,
                            progress=progress,
                            progress_range=(sub_low, max(sub_low + 1, sub_high)),
                            depth=depth + 1,
                        )
                        all_components.extend(mapped)
                        all_cautions.extend(nested_cautions)
                    return all_components, self._dedupe_strings(all_cautions)

            fallback = self._fallback_components(segment_text, granularity="granular")
            return fallback, [
                f"Section {segment_index} repeatedly reached the provider output ceiling; Patent Braker reconstructed that section locally into exact contiguous phrases. Review its explanatory labels carefully."
            ]
        except StructuredOutputError:
            fallback = self._fallback_components(segment_text, granularity="granular")
            return fallback, [
                f"Section {segment_index} returned no usable validated structured object; Patent Braker reconstructed that section locally into exact contiguous phrases. Review its explanatory labels carefully."
            ]

    def _analysis_from_generated(self, claim_text: str, generated: GeneratedClaimAnalysis) -> ClaimAnalysis:
        components, atomic_dropped = self._components_from_generated(
            claim_text,
            generated.components,
            granularity="granular",
        )
        broad, broad_dropped = self._components_from_generated(
            claim_text,
            generated.broad_components,
            granularity="broad",
        )
        if not components:
            raise StructuredOutputError("The compact response contained no atomic phrases aligned to the exact claim.")
        if not broad:
            broad = self._fallback_components(claim_text, granularity="broad")
        cautions = list(generated.analysis_cautions)
        if atomic_dropped or broad_dropped:
            cautions.append(
                "Non-aligning, duplicate, or overlapping component phrases were removed from the compact provider map."
            )
        return ClaimAnalysis(
            claim_type=generated.claim_type,
            plain_language_summary=generated.plain_language_summary,
            intended_result=generated.intended_result,
            governing_principles=generated.governing_principles,
            components=components,
            broad_components=broad,
            inherited_limitations_warning=generated.inherited_limitations_warning,
            analysis_cautions=cautions,
        ).normalize_all_ids()

    def _normalize_analysis(self, claim_text: str, analysis: ClaimAnalysis) -> ClaimAnalysis:
        analysis.components = self._dedupe_components(analysis.components)
        analysis.broad_components = self._dedupe_components(analysis.broad_components)
        analysis.components = order_components_by_claim(claim_text, analysis.components)
        analysis.broad_components = order_components_by_claim(claim_text, analysis.broad_components)
        return analysis.normalize_all_ids()

    @staticmethod
    def _components_from_generated(
        source_text: str,
        generated: list[GeneratedClaimComponent],
        *,
        granularity: Literal["granular", "broad"],
        require_alignment: bool = True,
    ) -> tuple[list[ClaimComponent], int]:
        components: list[ClaimComponent] = []
        seen: set[str] = set()
        dropped = 0
        for item in generated:
            key = re.sub(r"\s+", " ", item.exact_text.strip()).casefold()
            if not key or key in seen:
                dropped += 1
                continue
            candidate = item.to_component(component_id=len(components) + 1, granularity=granularity)
            if require_alignment:
                spans, unmatched = find_component_spans(source_text, [candidate])
                if unmatched or not spans:
                    dropped += 1
                    continue
                # Prevent overlapping highlights within one map.
                prior_spans, _ = find_component_spans(source_text, components + [candidate])
                if len(prior_spans) != len(components) + 1:
                    dropped += 1
                    continue
            seen.add(key)
            components.append(candidate)
        return components, dropped

    @staticmethod
    def _dedupe_components(components: list[ClaimComponent]) -> list[ClaimComponent]:
        result: list[ClaimComponent] = []
        seen: set[str] = set()
        for item in components:
            key = re.sub(r"\s+", " ", item.exact_text.strip()).casefold()
            if key and key not in seen:
                seen.add(key)
                result.append(item)
        return result

    @staticmethod
    def _dedupe_strings(items: list[str]) -> list[str]:
        result: list[str] = []
        seen: set[str] = set()
        for item in items:
            cleaned = " ".join(str(item).split()).strip()
            key = cleaned.casefold()
            if cleaned and key not in seen:
                seen.add(key)
                result.append(cleaned)
        return result

    @staticmethod
    def _evenly_limit_components(components: list[ClaimComponent], limit: int) -> list[ClaimComponent]:
        if len(components) <= limit:
            return components
        # Retain coverage across the complete claim rather than truncating its ending.
        indexes = sorted({round(index * (len(components) - 1) / (limit - 1)) for index in range(limit)})
        return [components[index] for index in indexes[:limit]]

    @staticmethod
    def _atomic_segment_quality(segment_text: str, components: list[ClaimComponent]) -> tuple[list[str], int]:
        issues: list[str] = []
        score = 100
        words = claim_word_count(segment_text)
        target_min = 4 if words < 45 else 7 if words < 95 else 10
        if len(components) < target_min:
            issues.append(f"only {len(components)} atomic variables for a {words}-word section")
            score -= min(35, (target_min - len(components)) * 6)
        counts = [word_count(item.exact_text) for item in components]
        average = sum(counts) / max(1, len(counts))
        if average > 8:
            issues.append(f"atomic phrases average {average:.1f} words")
            score -= min(24, round((average - 8) * 4))
        long_count = sum(1 for count in counts if count > 12)
        if long_count:
            issues.append(f"{long_count} phrase(s) exceed 12 words")
            score -= min(20, long_count * 4)
        spans, unmatched = find_component_spans(segment_text, components)
        if unmatched:
            issues.append(f"{len(unmatched)} phrase(s) do not align exactly")
            score -= min(30, len(unmatched) * 6)
        aligned = sum(max(0, span.end - span.start) for span in spans)
        coverage = aligned / max(1, len(segment_text))
        if coverage < 0.25:
            issues.append(f"atomic phrases cover only about {coverage * 100:.0f}% of the section")
            score -= 18
        return issues, max(0, min(100, score))

    @staticmethod
    def _fallback_overview(claim_text: str) -> tuple[str, str, str, list[str], str]:
        lowered = claim_text.casefold()
        dependent = bool(re.search(r"\b(?:according to|of)\s+claim\s+\d+\b", lowered))
        claim_type = "dependent" if dependent else "uncertain"
        summary = (
            "The claim combines the recited structures, actions, relationships, constraints, and results into one required technical arrangement. "
            "The highlighted maps should be used to inspect each requirement rather than treating this fallback summary as a complete technical interpretation."
        )
        intended = "Achieve the practical result expressly required by the complete claim through the recited technical arrangement."
        principles = ["Causal sequence", "Information or energy transfer", "Constraint satisfaction", "Result verification"]
        inherited = (
            "This text appears to reference another claim; inherited limitations must be reviewed with the parent claim."
            if dependent
            else ""
        )
        return claim_type, summary, intended, principles, inherited

    def _fallback_components(
        self,
        text: str,
        *,
        granularity: Literal["granular", "broad"],
    ) -> list[ClaimComponent]:
        words = list(re.finditer(r"\S+", text))
        if not words:
            return []
        if granularity == "granular":
            target = 7
            max_words = 10
        else:
            # Keep locally reconstructed broad levers readable and within schema/UI
            # bounds even for a suspiciously long selected claim. The caller later
            # retains at most MAX_BROAD_COMPONENTS evenly across the whole claim.
            target = min(24, max(10, math.ceil(len(words) / 12)))
            max_words = min(35, max(target, target + 6))

        chunks: list[str] = []
        start = 0
        while start < len(words):
            remaining = len(words) - start
            take = min(max_words, target if remaining > max_words else remaining)
            if remaining - take and remaining - take < max(3, target // 2):
                take = remaining
            end = min(len(words), start + max(1, take))
            chunk = text[words[start].start() : words[end - 1].end()].strip()
            if chunk:
                chunks.append(chunk)
            start = end

        components: list[ClaimComponent] = []
        for index, chunk in enumerate(chunks, start=1):
            category = self._infer_category(chunk)
            concise = re.sub(r"^[\d\s.():;-]+", "", chunk).strip(" ,;:.") or chunk.strip()
            short_name = " ".join(concise.split()[:7])[:100]
            components.append(
                ClaimComponent(
                    id=index,
                    exact_text=chunk,
                    short_name=short_name,
                    category=category,
                    first_principles_function=self._fallback_function(category),
                    why_it_limits_the_claim="This exact phrase contributes a required boundary to the selected claim language.",
                    design_lever="Change this exact requirement while preserving the surrounding technical purpose and interfaces.",
                    dependency_notes="Review adjacent phrases because this locally reconstructed boundary may divide a coupled clause.",
                    granularity=granularity,
                )
            )
        return components

    @staticmethod
    def _infer_category(text: str) -> str:
        lowered = text.casefold()
        if any(word in lowered for word in ("wherein", "at least", "less than", "greater than", "between", "configured to")):
            return "constraint"
        if any(word in lowered for word in ("signal", "data", "code", "message", "packet", "bit", "value")):
            return "signal_or_data"
        if any(word in lowered for word in ("before", "after", "then", "sequence", "successive", "during")):
            return "sequence"
        if any(word in lowered for word in ("coupled", "connected", "between", "within", "adjacent", "relative", "toward")):
            return "relationship"
        if any(word in lowered for word in ("produce", "result", "output", "determine", "calculate", "identify")):
            return "result"
        if any(word in lowered for word in ("transmit", "receive", "detect", "calculate", "process", "convert", "store", "generate")):
            return "action"
        if any(word in lowered for word in ("metal", "polymer", "silicon", "material", "fluid", "substrate")):
            return "material"
        if any(word in lowered for word in ("system", "device", "processor", "sensor", "module", "circuit", "layer", "member")):
            return "structure"
        return "other"

    @staticmethod
    def _fallback_function(category: str) -> str:
        return {
            "structure": "Provides a physical or logical element required by the claimed arrangement.",
            "material": "Supplies a material property used by the claimed mechanism.",
            "action": "Performs a required transformation or operation in the claimed process.",
            "relationship": "Constrains how claimed elements interact or are positioned.",
            "sequence": "Constrains the order or timing of claimed operations.",
            "constraint": "Narrows the permitted implementation or operating condition.",
            "signal_or_data": "Carries information required by the claimed processing path.",
            "result": "Defines an output or effect the claimed arrangement must achieve.",
            "other": "Contributes a distinct textual requirement to the claimed technical arrangement.",
        }[category]

    # ------------------------------------------------------------------
    # Candidate and explanation generation
    # ------------------------------------------------------------------
    def generate_workaround(
        self,
        claim_text: str,
        component: ClaimComponent,
        analysis: ClaimAnalysis,
        prior_proposals: list[WorkaroundProposal],
        progress: ProgressCallback | None = None,
    ) -> WorkaroundProposal:
        _progress(progress, 3, "Validating selected design lever", "Checking the complete claim, selected exact phrase, and saved alternatives.")
        claim_text = validate_claim_text(claim_text)
        prior = list(prior_proposals[-100:])
        result = self._structured_request(
            WorkaroundProposal,
            workaround_prompt(claim_text, component, analysis, prior),
            task_name="design-around generation",
            progress=progress,
            progress_range=(12, 66),
            token_floor=12_000,
        )
        _progress(progress, 70, "Checking technical distinctness", "Comparing the replacement and mechanism against the selected phrase and saved alternatives.")
        result = self._normalize_proposal(result, component)

        similarity = proposal_similarity(result, prior)
        too_close_to_original = result.replacement_text.casefold() == component.exact_text.casefold()
        if too_close_to_original or similarity >= 0.72:
            reason = (
                "The replacement did not materially change the selected limitation."
                if too_close_to_original
                else f"The candidate was too similar to a prior alternative (similarity {similarity:.0%})."
            )
            LOGGER.info("Proposal quality gate requested one regeneration pass.")
            _progress(progress, 76, "Regenerating a distinct alternative", reason + " Requesting one bounded corrective pass.")
            result = self._structured_request(
                WorkaroundProposal,
                workaround_refinement_prompt(claim_text, component, analysis, prior, result, reason),
                task_name="design-around refinement",
                progress=progress,
                progress_range=(78, 94),
                token_floor=12_000,
            )
            result = self._normalize_proposal(result, component)
            final_similarity = proposal_similarity(result, prior)
            final_unchanged = result.replacement_text.casefold() == component.exact_text.casefold()
            if final_unchanged or final_similarity >= 0.72:
                detail = (
                    "the replacement still matched the selected claim phrase"
                    if final_unchanged
                    else f"it still overlapped a saved alternative by {final_similarity:.0%}"
                )
                raise AIServiceError(
                    "OpenAI returned an insufficiently distinct candidate twice: "
                    f"{detail}. Select Generate another workaround to make a fresh bounded attempt."
                )
        _progress(progress, 98, "Finalizing comparison", "The candidate passed structure and distinctness checks.")
        return result

    @staticmethod
    def _normalize_proposal(result: WorkaroundProposal, component: ClaimComponent) -> WorkaroundProposal:
        result.targeted_component_id = component.id
        result.removed_text = component.exact_text
        return result

    def explain_workaround(
        self,
        claim_text: str,
        component: ClaimComponent,
        proposal: WorkaroundProposal,
        subject: str,
        progress: ProgressCallback | None = None,
    ) -> DeepExplanation:
        _progress(progress, 5, "Preparing deep comparison", "Reconstructing the original and replacement mechanisms and requested comparison focus.")
        claim_text = validate_claim_text(claim_text)
        result = self._structured_request(
            DeepExplanation,
            deep_explanation_prompt(claim_text, component, proposal, subject),
            task_name="deep comparison",
            progress=progress,
            progress_range=(12, 94),
            token_floor=12_000,
        )
        _progress(progress, 98, "Finalizing deep comparison", "The structured engineering assessment passed validation.")
        return result

    def generate_multi_workaround(
        self,
        claim_text: str,
        component_ids: list[int],
        analysis: ClaimAnalysis,
        prior_candidates: list[CandidateRecord],
        *,
        objective: str = "",
        constraints: str = "",
        progress: ProgressCallback | None = None,
    ) -> tuple[MultiWorkaroundProposal, str, list[str]]:
        """Generate and locally reconstruct one coordinated multi-lever candidate."""

        _progress(
            progress,
            3,
            "Validating the design plan",
            "Checking every selected atomic and broad lever, the workstream objective, and immutable candidate history.",
        )
        claim_text = validate_claim_text(claim_text)
        components = selected_components(analysis, component_ids)
        prior = list(prior_candidates[-100:])
        rejected: MultiWorkaroundProposal | None = None
        rejection_reason = ""

        for pass_number in (1, 2):
            low, high = ((10, 66) if pass_number == 1 else (70, 92))
            result = self._structured_request(
                MultiWorkaroundProposal,
                multi_workaround_prompt(
                    claim_text,
                    components,
                    analysis,
                    prior,
                    objective,
                    constraints,
                    rejected=rejected,
                    rejection_reason=rejection_reason,
                ),
                task_name="coordinated multi-lever design-around",
                progress=progress,
                progress_range=(low, high),
                token_floor=16_000,
            )
            _progress(
                progress,
                min(95, high + 1),
                "Reconstructing the candidate claim",
                "Aligning every edit to exact source wording and verifying that every selected lever is addressed exactly once.",
            )
            try:
                normalized, candidate_claim, warnings = normalize_multi_proposal(
                    claim_text,
                    analysis,
                    [item.id for item in components],
                    result,
                )
            except ProjectLogicError as exc:
                rejection_reason = str(exc)
                rejected = result
                if pass_number == 1:
                    _progress(
                        progress,
                        68,
                        "Correcting an ambiguous edit plan",
                        rejection_reason + " Requesting one bounded coordinated correction.",
                    )
                    continue
                raise AIServiceError(
                    "OpenAI returned an ambiguous or incomplete coordinated edit plan twice: " + rejection_reason
                ) from exc

            signature = "\n".join(
                [item.replacement_text for item in normalized.edits]
                + [normalized.technical_mechanism]
            )
            prior_signatures = [
                "\n".join(
                    [item.replacement_text for item in candidate.proposal.edits]
                    + [candidate.proposal.technical_mechanism]
                )
                for candidate in prior
            ]
            similarity = candidate_similarity(signature, prior_signatures)
            if similarity >= 0.82:
                rejection_reason = (
                    f"The coordinated mechanism was too similar to a saved workstream candidate ({similarity:.0%} similarity)."
                )
                rejected = normalized
                if pass_number == 1:
                    _progress(
                        progress,
                        68,
                        "Requesting a materially different mechanism",
                        rejection_reason + " Preserving the selected levers while changing the technical approach.",
                    )
                    continue
                raise AIServiceError(
                    "OpenAI returned an insufficiently distinct coordinated candidate twice. "
                    "Generate again or change the workstream objective/constraints."
                )

            _progress(
                progress,
                98,
                "Candidate ready for review",
                f"All {len(components)} selected design levers were covered and the candidate claim was reconstructed locally.",
            )
            return normalized, candidate_claim, warnings

        raise AIServiceError("Candidate generation ended without a validated result.")

    def explain_multi_candidate(
        self,
        claim_text: str,
        candidate: CandidateRecord,
        subject: str,
        progress: ProgressCallback | None = None,
    ) -> DeepExplanation:
        if subject not in {"removed", "inserted", "combined"}:
            subject = "combined"
        _progress(progress, 5, "Preparing coordinated comparison", "Reviewing all accepted edits and their interactions.")
        result = self._structured_request(
            DeepExplanation,
            multi_explanation_prompt(validate_claim_text(claim_text), candidate, subject),
            task_name="coordinated deep comparison",
            progress=progress,
            progress_range=(12, 94),
            token_floor=16_000,
        )
        _progress(progress, 98, "Comparison ready", "The coordinated engineering assessment passed structured validation.")
        return result

    def build_strategic_intelligence(
        self,
        patents: list[dict[str, object]],
        request: dict[str, object],
        progress: ProgressCallback | None = None,
    ) -> StrategicIntelligenceReport:
        if not patents:
            raise AIServiceError("Load at least one patent before strategic analysis.")
        _progress(progress, 5, "Organizing the patent set", f"Preparing {len(patents)} patent records and the legal/R&D engagement brief.")
        result = self._structured_request(
            StrategicIntelligenceReport,
            strategic_intelligence_prompt(patents, request),
            task_name="Strategic Patent Intelligence report",
            progress=progress,
            progress_range=(12, 96),
            token_floor=24_000,
        )
        _progress(progress, 98, "Strategic report ready", "Patent-specific and cross-patent workstreams passed validation.")
        return result

    def discover_prior_art(
        self,
        claim_text: str,
        *,
        custom_focus: str = "",
        depth: str = "standard",
        source_context: str = "",
        progress: ProgressCallback | None = None,
    ) -> PriorArtReport:
        if depth not in {"quick", "standard", "deep"}:
            raise AIServiceError("Prior-art depth must be quick, standard, or deep.")
        claim_text = validate_claim_text(claim_text)
        _progress(
            progress,
            4,
            "Planning prior-art discovery",
            "Building functional, structural, mechanism, classification, citation, and non-patent-literature search directions.",
        )
        result = self._structured_request(
            PriorArtReport,
            prior_art_prompt(
                claim_text,
                custom_focus=custom_focus.strip(),
                depth=depth,
                source_context=source_context,
            ),
            task_name=f"{depth} prior-art discovery",
            progress=progress,
            progress_range=(10, 96),
            token_floor=24_000 if depth == "deep" else 16_000,
            tools=[{"type": "web_search"}],
        )
        _progress(
            progress,
            98,
            "Prior-art leads ready",
            f"Validated {len(result.references)} references and the associated evidence gaps. The search remains non-exhaustive.",
        )
        return result

    def build_filing_package(
        self,
        *,
        assembled_claim: str,
        candidate_summaries: list[dict[str, object]],
        prior_art_reports: list[dict[str, object]],
        user_context: str = "",
        previous_package: FilingPackage | None = None,
        revision_request: str = "",
        progress: ProgressCallback | None = None,
    ) -> FilingPackage:
        assembled_claim = validate_claim_text(assembled_claim)
        _progress(
            progress,
            4,
            "Preparing filing-readiness inputs",
            "Linking the accepted assembled claim, candidate provenance, prior-art evidence, and requested drafting changes.",
        )
        result = self._structured_request(
            FilingPackage,
            filing_package_prompt(
                assembled_claim=assembled_claim,
                candidate_summaries=candidate_summaries,
                prior_art_reports=prior_art_reports,
                user_context=user_context.strip(),
                previous_package=previous_package,
                revision_request=revision_request.strip(),
            ),
            task_name="Patentability & Filing-Readiness Package",
            progress=progress,
            progress_range=(10, 96),
            token_floor=32_000,
        )
        _progress(
            progress,
            98,
            "Filing-readiness package ready",
            "Draft claims, specification support, prior-art positions, and unresolved review gates passed structure validation.",
        )
        return result

    def test_connection(self, progress: ProgressCallback | None = None) -> str:
        _progress(progress, 5, "Reading local configuration", "Checking OpenAI_API_Key and the configured model name.")
        client = self._client()
        try:
            _progress(progress, 25, "Contacting OpenAI", f"Sending a minimal Responses API request to {self.settings.model}.")
            kwargs: dict[str, object] = {
                "model": self.settings.model,
                "instructions": "Reply with exactly: Patent Braker connection OK",
                "input": "Connectivity test.",
                "max_output_tokens": 256,
                "store": False,
            }
            if self._supports_reasoning_controls(self.settings.model):
                kwargs["reasoning"] = {"effort": "minimal"}
                kwargs["text"] = {"verbosity": "low"}
            try:
                response = client.responses.create(**kwargs)
            except Exception as exc:  # noqa: BLE001
                if "reasoning" in kwargs and self._is_control_unsupported(exc):
                    kwargs.pop("reasoning", None)
                    kwargs.pop("text", None)
                    _progress(
                        progress,
                        45,
                        "Adapting connection test",
                        "The selected model rejected optional low-reasoning controls. Retrying the rejected request without them.",
                    )
                    response = client.responses.create(**kwargs)
                else:
                    raise
            self._check_response(response, token_budget=256)
            _progress(progress, 90, "Validating connection response", "OpenAI responded; checking status and returned text.")
            text = self._response_text(response).strip()
            _progress(progress, 98, "Connection ready", "The key, network path, and configured model responded successfully.")
            return text or "Connection succeeded."
        except Exception as exc:  # noqa: BLE001
            if isinstance(exc, AIServiceError):
                raise
            raise AIServiceError(self._friendly_error(exc, "connection test")) from exc
        finally:
            self._close_client(client)

    # ------------------------------------------------------------------
    # Status-aware structured Responses API path
    # ------------------------------------------------------------------
    def _structured_request(
        self,
        schema: type[SchemaT],
        prompt: str,
        task_name: str,
        *,
        progress: ProgressCallback | None = None,
        progress_range: tuple[int, int] = (15, 90),
        token_floor: int = DEFAULT_STRUCTURED_TOKEN_FLOOR,
        max_generation_attempts: int = 2,
        tools: list[dict[str, object]] | None = None,
    ) -> SchemaT:
        low, high = progress_range
        configured = max(1_000, int(self.settings.max_output_tokens))
        token_budget = min(MAX_STRUCTURED_OUTPUT_TOKENS, max(configured, int(token_floor)))
        provider_cap = MAX_STRUCTURED_OUTPUT_TOKENS
        mode: Literal["strict", "json_object", "prompt_only"] = "strict"
        use_controls = self._supports_reasoning_controls(self.settings.model)
        schema_json = self._strict_json_schema(schema)
        client = self._client()

        try:
            for attempt in range(1, max(1, max_generation_attempts) + 1):
                attempt_progress = low + math.floor((high - low) * (attempt - 1) / max(1, max_generation_attempts))
                _progress(
                    progress,
                    attempt_progress,
                    f"Sending {task_name}",
                    f"Opening status-aware structured request {attempt} of {max_generation_attempts} with a {token_budget:,}-token combined reasoning/output ceiling. No SDK parse request is made before completion status is checked.",
                )

                rejected_retries = 0
                while True:
                    try:
                        request_prompt = prompt
                        kwargs: dict[str, object] = {
                            "model": self.settings.model,
                            "instructions": COMMON_INSTRUCTIONS,
                            "input": request_prompt,
                            "max_output_tokens": token_budget,
                            "store": False,
                        }
                        if tools:
                            kwargs["tools"] = tools
                        if mode == "strict":
                            text_config: dict[str, object] = {
                                "format": {
                                    "type": "json_schema",
                                    "name": self._schema_name(schema),
                                    "strict": True,
                                    "schema": schema_json,
                                }
                            }
                        elif mode == "json_object":
                            request_prompt = (
                                f"{prompt}\n\nReturn one JSON object only. It must validate against this JSON Schema:\n"
                                f"{json.dumps(schema_json, ensure_ascii=False, separators=(',', ':'))}"
                            )
                            kwargs["input"] = request_prompt
                            text_config = {"format": {"type": "json_object"}}
                        else:
                            request_prompt = (
                                f"{prompt}\n\nReturn one JSON object only. It must validate against this JSON Schema:\n"
                                f"{json.dumps(schema_json, ensure_ascii=False, separators=(',', ':'))}"
                            )
                            kwargs["input"] = request_prompt
                            text_config = {}

                        if use_controls:
                            text_config["verbosity"] = "low"
                            kwargs["reasoning"] = {"effort": "low"}
                        if text_config:
                            kwargs["text"] = text_config

                        _progress(
                            progress,
                            min(high - 1, attempt_progress + max(1, (high - low) // 5)),
                            f"Waiting for {task_name}",
                            "OpenAI is reasoning and generating the bounded object. If the ceiling is reached, Patent Braker expands it once and the claim mapper can then split only the affected section.",
                        )
                        response = client.responses.create(**kwargs)
                        break
                    except Exception as exc:  # noqa: BLE001
                        if self._is_terminal_api_error(exc):
                            raise TerminalAIServiceError(self._friendly_error(exc, task_name)) from exc

                        adjusted_cap = self._provider_token_cap(exc)
                        if adjusted_cap is not None and adjusted_cap < token_budget:
                            provider_cap = min(provider_cap, adjusted_cap)
                            token_budget = max(1_000, adjusted_cap)
                            rejected_retries += 1
                            _progress(
                                progress,
                                attempt_progress,
                                f"Adapting {task_name} token ceiling",
                                f"The selected model reported a {adjusted_cap:,}-token maximum. The rejected request is being resent within that model limit.",
                            )
                            if rejected_retries <= 4:
                                continue

                        if use_controls and self._is_control_unsupported(exc):
                            use_controls = False
                            rejected_retries += 1
                            _progress(
                                progress,
                                attempt_progress,
                                f"Adapting {task_name} model controls",
                                "The selected model rejected low-reasoning/low-verbosity controls. The rejected request is being resent without those optional controls.",
                            )
                            if rejected_retries <= 4:
                                continue

                        if mode == "strict" and self._is_schema_format_unsupported(exc):
                            mode = "json_object"
                            rejected_retries += 1
                            _progress(
                                progress,
                                attempt_progress,
                                f"Using compatible JSON mode for {task_name}",
                                "The selected model rejected strict JSON Schema formatting. The rejected request is being resent in bounded JSON-object mode.",
                            )
                            if rejected_retries <= 4:
                                continue

                        if mode == "json_object" and self._is_schema_format_unsupported(exc):
                            mode = "prompt_only"
                            rejected_retries += 1
                            _progress(
                                progress,
                                attempt_progress,
                                f"Using prompt-validated JSON for {task_name}",
                                "The selected model rejected JSON-object formatting. The rejected request is being resent with local schema validation only.",
                            )
                            if rejected_retries <= 4:
                                continue

                        raise AIServiceError(self._friendly_error(exc, task_name)) from exc

                try:
                    _progress(
                        progress,
                        max(attempt_progress, high - max(2, (high - low) // 8)),
                        f"Validating {task_name}",
                        "The provider call returned. Patent Braker is checking completion/refusal status before reading or parsing the JSON object.",
                    )
                    self._check_response(response, token_budget=token_budget)
                    return self._validate_text(schema, self._response_text(response))
                except OutputLimitExceeded:
                    can_expand = attempt < max_generation_attempts and token_budget < provider_cap
                    if not can_expand:
                        raise
                    next_budget = min(provider_cap, max(token_budget + 8_000, token_budget * 2))
                    if next_budget <= token_budget:
                        raise
                    _progress(
                        progress,
                        min(high - 1, attempt_progress + max(2, (high - low) // 3)),
                        f"Expanding {task_name} output ceiling",
                        f"The response ended at {token_budget:,} combined reasoning/output tokens. Retrying once at {next_budget:,}; this is an intentional recovery, not a parser-compatibility duplicate.",
                    )
                    token_budget = next_budget

            raise OutputLimitExceeded(token_budget=token_budget)
        finally:
            self._close_client(client)

    @staticmethod
    def _close_client(client: object) -> None:
        close = getattr(client, "close", None)
        if not callable(close):
            return
        try:
            close()
        except Exception as exc:  # noqa: BLE001
            # A transport cleanup failure must not discard a validated result.
            LOGGER.warning("OpenAI client cleanup failed (%s).", exc.__class__.__name__)

    @staticmethod
    def _schema_name(schema: type[BaseModel]) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9_-]", "_", schema.__name__)[:64]
        return cleaned or "PatentBrakerResult"

    @staticmethod
    def _strict_json_schema(schema: type[BaseModel]) -> dict[str, object]:
        try:
            from openai.lib._pydantic import to_strict_json_schema

            result = to_strict_json_schema(schema)
            if isinstance(result, dict):
                return result
        except Exception:  # pragma: no cover - fallback exercised without OpenAI installed
            pass

        result = copy.deepcopy(schema.model_json_schema())

        def normalize(node: object) -> None:
            if isinstance(node, dict):
                node.pop("default", None)
                properties = node.get("properties")
                if isinstance(properties, dict):
                    node["additionalProperties"] = False
                    node["required"] = list(properties.keys())
                for value in list(node.values()):
                    normalize(value)
            elif isinstance(node, list):
                for value in node:
                    normalize(value)

        normalize(result)
        return result

    @staticmethod
    def _field(value: object, name: str, default: object = None) -> object:
        if isinstance(value, dict):
            return value.get(name, default)
        try:
            return getattr(value, name, default)
        except Exception:  # Some SDK convenience properties can raise on incomplete output.
            return default

    @staticmethod
    def _check_response(response: object, *, token_budget: int = 0) -> None:
        status = AIService._field(response, "status")
        if status == "incomplete":
            details = AIService._field(response, "incomplete_details")
            reason = str(AIService._field(details, "reason", "unknown reason"))
            if reason == "max_output_tokens":
                raise OutputLimitExceeded(token_budget=max(1, token_budget), reason=reason)
            raise TerminalAIServiceError(
                f"OpenAI returned an incomplete response ({reason}). Retry once; if it repeats, run ./verify_installation.sh --api."
            )
        if status in {"failed", "cancelled"}:
            raise TerminalAIServiceError(
                f"OpenAI reported the request as {status}. Retry once; if it repeats, run ./verify_installation.sh --api."
            )
        for output in AIService._field(response, "output", []) or []:
            for item in AIService._field(output, "content", []) or []:
                item_type = AIService._field(item, "type")
                refusal = AIService._field(item, "refusal")
                if item_type == "refusal" or refusal:
                    raise TerminalAIServiceError(
                        "OpenAI declined this request. Revise the input or configured model and try again."
                    )

    @staticmethod
    def _validate_text(schema: type[SchemaT], text: str) -> SchemaT:
        try:
            candidate = AIService._extract_json_object(text)
        except AIServiceError as exc:
            raise StructuredOutputError(
                "The model completed but did not return one complete JSON object. Patent Braker will use a staged or local recovery path when available."
            ) from exc
        try:
            return schema.model_validate_json(candidate)
        except ValidationError as exc:
            try:
                decoded = json.loads(candidate)
                return schema.model_validate(decoded)
            except Exception:  # noqa: BLE001
                raise StructuredOutputError(
                    "The model completed but its structured object did not match the required fields. Patent Braker will use a staged or local recovery path when available."
                ) from exc

    @staticmethod
    def _response_text(response: object) -> str:
        direct = AIService._field(response, "output_text")
        if isinstance(direct, str) and direct:
            return direct

        fragments: list[str] = []
        for output in AIService._field(response, "output", []) or []:
            for item in AIService._field(output, "content", []) or []:
                text = AIService._field(item, "text")
                if isinstance(text, str):
                    fragments.append(text)
        return "\n".join(fragments)

    @staticmethod
    def _extract_json_object(text: str) -> str:
        stripped = text.strip()
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", stripped, flags=re.DOTALL | re.IGNORECASE)
        if fenced:
            stripped = fenced.group(1).strip()
        try:
            json.loads(stripped)
            return stripped
        except json.JSONDecodeError:
            pass

        start = stripped.find("{")
        if start < 0:
            raise AIServiceError("The model response did not contain a JSON object.")
        depth = 0
        in_string = False
        escaped = False
        for index in range(start, len(stripped)):
            char = stripped[index]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return stripped[start : index + 1]
        raise AIServiceError("The model response contained an incomplete JSON object.")

    @staticmethod
    def _supports_reasoning_controls(model: str) -> bool:
        lowered = model.casefold().strip()
        return lowered.startswith("gpt-5") or bool(re.match(r"^o[1-9](?:[-.:]|$)", lowered))

    @staticmethod
    def _is_control_unsupported(exc: Exception) -> bool:
        if exc.__class__.__name__ != "BadRequestError":
            return False
        text = str(exc).casefold()
        return any(term in text for term in ("reasoning", "verbosity", "unsupported parameter", "unknown parameter"))

    @staticmethod
    def _is_schema_format_unsupported(exc: Exception) -> bool:
        if exc.__class__.__name__ != "BadRequestError":
            return False
        text = str(exc).casefold()
        return any(
            term in text
            for term in (
                "json_schema",
                "json object",
                "json_object",
                "response format",
                "response_format",
                "text.format",
                "format is not supported",
            )
        )

    @staticmethod
    def _provider_token_cap(exc: Exception) -> int | None:
        if exc.__class__.__name__ != "BadRequestError":
            return None
        text = str(exc)
        if "max_output_tokens" not in text and "output tokens" not in text.casefold():
            return None
        patterns = (
            r"maximum(?: allowed)?(?: value)?(?: is| of)?\s*[:=]?\s*([0-9][0-9,]*)",
            r"must be (?:less than or equal to|at most)\s*([0-9][0-9,]*)",
            r"(?:expected|required)[^\n]{0,80}?(?:<=|less than or equal to|at most)\s*([0-9][0-9,]*)",
            r"(?:between|range)[^\n]{0,40}?(?:and|to)\s*([0-9][0-9,]*)",
            r"max(?:imum)?[_ ]output[_ ]tokens[^0-9]{0,80}([0-9][0-9,]*)",
        )
        for pattern in patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                try:
                    value = int(match.group(1).replace(",", ""))
                except ValueError:
                    continue
                if 1_000 <= value <= MAX_STRUCTURED_OUTPUT_TOKENS:
                    return value
        return None

    @staticmethod
    def _is_terminal_api_error(exc: Exception) -> bool:
        return exc.__class__.__name__ in {
            "AuthenticationError",
            "PermissionDeniedError",
            "RateLimitError",
            "APIConnectionError",
            "APITimeoutError",
            "NotFoundError",
        }

    def _friendly_error(self, exc: Exception, task_name: str) -> str:
        name = exc.__class__.__name__
        message = str(exc).strip()
        lowered = message.casefold()
        if name == "AuthenticationError" or "invalid api key" in lowered or "incorrect api key" in lowered:
            return "OpenAI rejected the API key. Put exactly one active key in OpenAI_API_Key and try again."
        if name == "PermissionDeniedError":
            return "This OpenAI project does not have permission for the requested operation or model. Check project access and settings."
        if name == "RateLimitError" or "rate limit" in lowered or "quota" in lowered:
            return "OpenAI rate or quota limits prevented the request. Check API billing and project limits, then retry."
        if name in {"APIConnectionError", "APITimeoutError"} or "timed out" in lowered:
            return (
                f"The OpenAI request did not complete within the configured {self.settings.timeout_seconds}-second "
                "network window. Check connectivity, VPN/proxy/firewall settings, then retry."
            )
        if "model" in lowered and any(term in lowered for term in ("not found", "does not exist", "access")):
            return (
                f"The configured model '{self.settings.model}' is unavailable to this API project. "
                "Open Settings in Patent Braker and enter a model your project can use."
            )
        if isinstance(exc, AIServiceError):
            return str(exc)
        return (
            f"OpenAI {task_name} failed ({name}). No patent text or provider response body was written to the log. "
            "Retry once; if it repeats, run ./verify_installation.sh --api."
        )
