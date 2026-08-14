from __future__ import annotations

from types import SimpleNamespace

import pytest

from patent_braker.ai_service import (
    AIService,
    AIServiceError,
    OutputLimitExceeded,
    StructuredOutputError,
    TerminalAIServiceError,
)
from patent_braker.config import AppSettings
from patent_braker.schemas import (
    DeepExplanation,
    GeneratedAtomicMap,
    GeneratedClaimAnalysis,
    GeneratedClaimComponent,
    GeneratedOverviewBroadMap,
    WorkaroundProposal,
)
from patent_braker.text_utils import split_claim_for_atomic_analysis
from tests.helpers import analysis, component, explanation, proposal


CLAIM = (
    "1. A system comprising an optical emitter configured to transmit a coded pulse toward a target, "
    "a detector configured to receive a reflection, and a processor configured to calculate distance."
)
ATOMIC_PHRASES = [
    "A system",
    "an optical emitter",
    "configured to transmit",
    "a coded pulse",
    "toward a target",
    "a detector",
    "configured to receive",
    "a reflection",
    "a processor",
    "configured to calculate",
    "distance",
]
BROAD_PHRASES = [
    "an optical emitter configured to transmit a coded pulse toward a target",
    "a detector configured to receive a reflection",
    "a processor configured to calculate distance",
]


class FakeResponses:
    def __init__(self, create_values=None):
        self.create_values = list(create_values or [])
        self.create_calls: list[dict] = []
        self.parse_calls: list[dict] = []

    def parse(self, **kwargs):  # pragma: no cover - failing this is the assertion
        self.parse_calls.append(kwargs)
        raise AssertionError("responses.parse must never be used before completion status is checked")

    def create(self, **kwargs):
        self.create_calls.append(kwargs)
        if not self.create_values:
            raise AssertionError("Fake response queue exhausted")
        value = self.create_values.pop(0)
        if isinstance(value, Exception):
            raise value
        return value


class FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.closed = False

    def close(self):
        self.closed = True


def response(*, text="", status="completed", output=None, reason=None):
    details = {"reason": reason} if reason else None
    return SimpleNamespace(output_text=text, status=status, incomplete_details=details, output=output or [])


def incomplete():
    return response(text='{"truncated":', status="incomplete", reason="max_output_tokens")


def bind(service: AIService, fake: FakeClient):
    service._client = lambda: fake  # type: ignore[method-assign]


def generated_component(text: str) -> GeneratedClaimComponent:
    return GeneratedClaimComponent(
        exact_text=text,
        short_name=" ".join(text.strip(" ,.;:").split()[:6]) or "Claim variable",
        category="structure",
        first_principles_function="Performs one required technical function.",
        why_it_limits_the_claim="The phrase imposes an express technical requirement.",
        design_lever="Change this requirement while preserving its surrounding purpose.",
        dependency_notes="Coordinate with adjacent claim language.",
    )


def generated_analysis(
    atomic_phrases: list[str] | None = None,
    broad_phrases: list[str] | None = None,
) -> GeneratedClaimAnalysis:
    return GeneratedClaimAnalysis(
        claim_type="independent",
        plain_language_summary="Emits a coded pulse, detects a reflection, and calculates distance.",
        intended_result="Produce a target distance estimate.",
        governing_principles=["Propagation", "Detection", "Computation"],
        components=[generated_component(item) for item in (atomic_phrases or ATOMIC_PHRASES)],
        broad_components=[generated_component(item) for item in (broad_phrases or BROAD_PHRASES)],
        inherited_limitations_warning="",
        analysis_cautions=[],
    )


def generated_overview(claim: str = CLAIM) -> GeneratedOverviewBroadMap:
    broad = BROAD_PHRASES if claim == CLAIM else segment_chunks(claim, desired=4, max_words=35)
    return GeneratedOverviewBroadMap(
        claim_type="independent",
        plain_language_summary="A bounded technical arrangement performs the recited operations.",
        intended_result="Achieve the result required by the complete claim.",
        governing_principles=["Causality", "Constraint satisfaction"],
        broad_components=[generated_component(item) for item in broad],
        inherited_limitations_warning="",
        analysis_cautions=[],
    )


def segment_chunks(text: str, *, desired: int = 9, max_words: int = 8) -> list[str]:
    words = text.split()
    if not words:
        return []
    size = max(1, min(max_words, (len(words) + desired - 1) // desired))
    chunks = []
    start = 0
    while start < len(words):
        end = min(len(words), start + size)
        chunks.append(" ".join(words[start:end]))
        start = end
    return chunks


def atomic_map_for(text: str) -> GeneratedAtomicMap:
    return GeneratedAtomicMap(
        components=[generated_component(item) for item in segment_chunks(text, desired=10, max_words=7)],
        cautions=[],
    )


def test_structured_create_is_status_aware_and_never_calls_parse() -> None:
    value = GeneratedAtomicMap(components=[generated_component("an optical emitter")], cautions=[])
    fake_responses = FakeResponses(create_values=[response(text=value.model_dump_json())])
    client = FakeClient(fake_responses)
    service = AIService(AppSettings())
    bind(service, client)

    result = service._structured_request(GeneratedAtomicMap, "prompt", "test")

    assert isinstance(result, GeneratedAtomicMap)
    assert fake_responses.parse_calls == []
    call = fake_responses.create_calls[0]
    assert call["store"] is False
    assert call["max_output_tokens"] == 16_000
    assert call["text"]["format"]["type"] == "json_schema"
    assert call["text"]["format"]["strict"] is True
    assert call["text"]["verbosity"] == "low"
    assert call["reasoning"] == {"effort": "low"}
    assert client.closed


def test_output_ceiling_retries_once_with_larger_budget() -> None:
    value = GeneratedAtomicMap(components=[generated_component("an optical emitter")], cautions=[])
    fake_responses = FakeResponses(create_values=[incomplete(), response(text=value.model_dump_json())])
    service = AIService(AppSettings(max_output_tokens=7_000))
    bind(service, FakeClient(fake_responses))
    details: list[str] = []

    result = service._structured_request(
        GeneratedAtomicMap,
        "prompt",
        "test",
        progress=lambda _value, _stage, detail: details.append(detail),
    )

    assert result.components
    assert [call["max_output_tokens"] for call in fake_responses.create_calls] == [16_000, 32_000]
    assert any("Expanding" in item or "32,000" in item for item in details)


def test_status_is_checked_before_invalid_truncated_json_is_parsed() -> None:
    value = GeneratedAtomicMap(components=[generated_component("an optical emitter")], cautions=[])
    fake_responses = FakeResponses(create_values=[incomplete(), response(text=value.model_dump_json())])
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))
    assert service._structured_request(GeneratedAtomicMap, "prompt", "test").components


def test_two_output_ceiling_responses_raise_recoverable_limit_error() -> None:
    service = AIService(AppSettings())
    bind(service, FakeClient(FakeResponses(create_values=[incomplete(), incomplete()])))
    with pytest.raises(OutputLimitExceeded, match="combined reasoning-and-output ceiling"):
        service._structured_request(GeneratedAtomicMap, "prompt", "test")


def test_refusal_and_non_token_incomplete_are_terminal() -> None:
    service = AIService(AppSettings())
    refusal = response(output=[{"content": [{"type": "refusal", "refusal": "no"}]}])
    with pytest.raises(TerminalAIServiceError, match="declined"):
        service._check_response(refusal)
    with pytest.raises(OutputLimitExceeded):
        service._check_response(incomplete(), token_budget=16_000)
    with pytest.raises(TerminalAIServiceError, match="content_filter"):
        service._check_response(response(status="incomplete", reason="content_filter"), token_budget=16_000)


def test_json_schema_capability_failure_uses_rejected_request_fallback_only() -> None:
    BadRequestError = type("BadRequestError", (Exception,), {})
    value = GeneratedAtomicMap(components=[generated_component("an optical emitter")], cautions=[])
    fake_responses = FakeResponses(
        create_values=[BadRequestError("json_schema response format is not supported"), response(text=value.model_dump_json())]
    )
    service = AIService(AppSettings(model="gpt-4.1"))
    bind(service, FakeClient(fake_responses))

    result = service._structured_request(GeneratedAtomicMap, "prompt", "test")

    assert result.components
    assert fake_responses.create_calls[0]["text"]["format"]["type"] == "json_schema"
    assert fake_responses.create_calls[1]["text"]["format"]["type"] == "json_object"
    assert fake_responses.parse_calls == []


def test_optional_reasoning_controls_are_removed_after_rejected_request() -> None:
    BadRequestError = type("BadRequestError", (Exception,), {})
    value = GeneratedAtomicMap(components=[generated_component("an optical emitter")], cautions=[])
    fake_responses = FakeResponses(
        create_values=[BadRequestError("Unsupported parameter: reasoning"), response(text=value.model_dump_json())]
    )
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))

    service._structured_request(GeneratedAtomicMap, "prompt", "test")

    assert "reasoning" in fake_responses.create_calls[0]
    assert "reasoning" not in fake_responses.create_calls[1]
    assert "verbosity" not in fake_responses.create_calls[1]["text"]


def test_reported_model_token_cap_is_honored() -> None:
    BadRequestError = type("BadRequestError", (Exception,), {})
    value = GeneratedAtomicMap(components=[generated_component("an optical emitter")], cautions=[])
    fake_responses = FakeResponses(
        create_values=[
            BadRequestError("max_output_tokens exceeds the maximum allowed value of 8000"),
            response(text=value.model_dump_json()),
        ]
    )
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))

    service._structured_request(GeneratedAtomicMap, "prompt", "test")

    assert [call["max_output_tokens"] for call in fake_responses.create_calls] == [16_000, 8_000]


def test_json_extraction_handles_fence_and_surrounding_text() -> None:
    assert AIService._extract_json_object('```json\n{"a":1}\n```') == '{"a":1}'
    assert AIService._extract_json_object('preface {"a":{"b":"}"}} tail') == '{"a":{"b":"}"}}'
    with pytest.raises(AIServiceError):
        AIService._extract_json_object("not json")
    with pytest.raises(StructuredOutputError):
        AIService._validate_text(GeneratedAtomicMap, '{"components":')


def test_compact_analysis_refines_low_quality_result_without_discarding_first() -> None:
    low = generated_analysis(["an optical emitter", "a detector"], [BROAD_PHRASES[0]])
    better = generated_analysis()
    fake_responses = FakeResponses(create_values=[response(text=low.model_dump_json()), response(text=better.model_dump_json())])
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))

    result = service.analyze_claim(CLAIM)

    assert len(fake_responses.create_calls) == 2
    assert len(result.components) == len(ATOMIC_PHRASES)
    assert result.quality_score >= 0


def test_compact_output_limit_switches_to_staged_mapping_instead_of_failing() -> None:
    overview = generated_overview()
    atomic = atomic_map_for(CLAIM)
    fake_responses = FakeResponses(
        create_values=[
            incomplete(),
            incomplete(),
            response(text=overview.model_dump_json()),
            response(text=atomic.model_dump_json()),
        ]
    )
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))

    result = service.analyze_claim(CLAIM)

    assert result.components
    assert result.broad_components
    assert any("expanded reasoning/output ceiling" in item for item in result.analysis_cautions)
    assert len(fake_responses.create_calls) == 4


def test_long_claim_is_mapped_as_independent_bounded_sections() -> None:
    long_claim = "1. A system comprising " + " ".join(f"element{i}" for i in range(1, 211)) + "."
    segments = split_claim_for_atomic_analysis(long_claim)
    values = [response(text=generated_overview(long_claim).model_dump_json())]
    values.extend(response(text=atomic_map_for(segment).model_dump_json()) for segment in segments)
    fake_responses = FakeResponses(create_values=values)
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))

    result = service.analyze_claim(long_claim)

    assert len(segments) > 1
    assert len(fake_responses.create_calls) == 1 + len(segments)
    assert result.components
    assert result.components[-1].exact_text in long_claim


def test_repeated_section_truncation_uses_exact_local_fallback() -> None:
    segment = "an optical emitter configured to transmit a coded pulse toward a target and detect a returned reflection"
    service = AIService(AppSettings())
    bind(service, FakeClient(FakeResponses(create_values=[incomplete(), incomplete()])))

    components, cautions = service._map_atomic_segment(
        CLAIM,
        segment,
        segment_index=1,
        segment_count=1,
        progress=None,
        progress_range=(10, 80),
        depth=MAX_TEST_DEPTH,
    )

    assert components
    assert all(item.exact_text in segment for item in components)
    assert any("reconstructed" in item for item in cautions)


MAX_TEST_DEPTH = 2


def test_workaround_regenerates_unchanged_candidate() -> None:
    c = component(1, "an optical emitter")
    a = analysis(CLAIM, granular_count=9, broad_count=3)
    unchanged = proposal(1, replacement="an optical emitter")
    distinct = proposal(1, replacement="an ultrasonic transducer", mechanism="Measures acoustic echo delay.")
    fake_responses = FakeResponses(create_values=[response(text=unchanged.model_dump_json()), response(text=distinct.model_dump_json())])
    client = FakeClient(fake_responses)
    service = AIService(AppSettings())
    bind(service, client)

    result = service.generate_workaround(CLAIM, c, a, [])

    assert result.replacement_text == "an ultrasonic transducer"
    assert len(fake_responses.create_calls) == 2
    assert result.removed_text == c.exact_text


def test_workaround_rejects_two_unchanged_candidates() -> None:
    c = component(1, "an optical emitter")
    unchanged = proposal(1, replacement="an optical emitter")
    fake_responses = FakeResponses(
        create_values=[response(text=unchanged.model_dump_json()), response(text=unchanged.model_dump_json())]
    )
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))
    with pytest.raises(AIServiceError, match="insufficiently distinct"):
        service.generate_workaround(CLAIM, c, analysis(CLAIM), [])


def test_connection_test_and_friendly_errors() -> None:
    fake_responses = FakeResponses(create_values=[response(text="Patent Braker connection OK")])
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))
    assert "connection OK" in service.test_connection()
    assert fake_responses.create_calls[0]["max_output_tokens"] == 256
    Auth = type("AuthenticationError", (Exception,), {})
    assert "rejected the API key" in service._friendly_error(Auth("secret body"), "test")
    assert "secret body" not in service._friendly_error(Auth("secret body"), "test")


def test_connection_test_drops_rejected_optional_controls() -> None:
    BadRequestError = type("BadRequestError", (Exception,), {})
    fake_responses = FakeResponses(
        create_values=[BadRequestError("Unsupported parameter: reasoning"), response(text="Patent Braker connection OK")]
    )
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))
    assert "connection OK" in service.test_connection()
    assert "reasoning" in fake_responses.create_calls[0]
    assert "reasoning" not in fake_responses.create_calls[1]


def test_deep_explanation_success() -> None:
    fake_responses = FakeResponses(create_values=[response(text=explanation().model_dump_json())])
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))
    result = service.explain_workaround(CLAIM, component(), proposal(), "combined")
    assert isinstance(result, DeepExplanation)
    assert result.bottom_line


def test_strict_schema_fallback_marks_all_object_fields_required() -> None:
    schema = AIService._strict_json_schema(WorkaroundProposal)
    assert schema.get("additionalProperties") is False
    assert set(schema["required"]) == set(schema["properties"])


def test_model_token_cap_parser_accepts_expected_less_than_or_equal_form() -> None:
    BadRequestError = type("BadRequestError", (Exception,), {})
    assert AIService._provider_token_cap(
        BadRequestError("Invalid max_output_tokens: expected a value <= 16384, but got 32000")
    ) == 16_384


def test_client_cleanup_failure_does_not_discard_validated_result() -> None:
    value = GeneratedAtomicMap(components=[generated_component("an optical emitter")], cautions=[])
    fake_responses = FakeResponses(create_values=[response(text=value.model_dump_json())])

    class CloseFails(FakeClient):
        def close(self):
            raise RuntimeError("transport cleanup failed")

    service = AIService(AppSettings())
    bind(service, CloseFails(fake_responses))
    assert service._structured_request(GeneratedAtomicMap, "prompt", "test").components


def test_optional_compact_refinement_transport_failure_retains_first_map() -> None:
    RateLimitError = type("RateLimitError", (Exception,), {})
    low = generated_analysis(["an optical emitter", "a detector"], [BROAD_PHRASES[0]])
    fake_responses = FakeResponses(create_values=[response(text=low.model_dump_json()), RateLimitError("quota body")])
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))

    result = service.analyze_claim(CLAIM)

    assert result.components
    assert any("optional compact refinement" in caution.lower() for caution in result.analysis_cautions)


def test_local_broad_fallback_stays_clause_sized_on_long_text() -> None:
    service = AIService(AppSettings())
    text = " ".join(f"feature{i}" for i in range(1, 501))
    components = service._fallback_components(text, granularity="broad")
    assert components
    assert max(len(item.exact_text.split()) for item in components) <= 35


def test_optional_atomic_refinement_transport_failure_retains_first_section_map() -> None:
    RateLimitError = type("RateLimitError", (Exception,), {})
    first = GeneratedAtomicMap(components=[generated_component("an optical emitter")], cautions=[])
    fake_responses = FakeResponses(create_values=[response(text=first.model_dump_json()), RateLimitError("quota body")])
    service = AIService(AppSettings())
    bind(service, FakeClient(fake_responses))

    components, cautions = service._map_atomic_segment(
        CLAIM,
        CLAIM,
        segment_index=1,
        segment_count=1,
        progress=None,
        progress_range=(10, 80),
        depth=0,
    )

    assert [item.exact_text for item in components] == ["an optical emitter"]
    assert any("optional granularity refinement" in caution.lower() for caution in cautions)


def test_initial_staged_overview_rate_limit_remains_terminal() -> None:
    RateLimitError = type("RateLimitError", (Exception,), {})
    long_claim = "1. A system comprising " + " ".join(f"element{i}" for i in range(1, 211)) + "."
    service = AIService(AppSettings())
    bind(service, FakeClient(FakeResponses(create_values=[RateLimitError("quota body")])))

    with pytest.raises(TerminalAIServiceError, match="rate or quota"):
        service.analyze_claim(long_claim)


def test_initial_atomic_section_authentication_failure_remains_terminal() -> None:
    AuthenticationError = type("AuthenticationError", (Exception,), {})
    overview = generated_overview(CLAIM)
    service = AIService(AppSettings())
    bind(
        service,
        FakeClient(
            FakeResponses(
                create_values=[
                    response(text=overview.model_dump_json()),
                    AuthenticationError("secret provider body"),
                ]
            )
        ),
    )

    with pytest.raises(TerminalAIServiceError, match="rejected the API key"):
        service._analyze_claim_staged(CLAIM, progress=None)
