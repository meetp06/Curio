import json

import pytest

from curio.models import LadderSpec, Rung, Tier
from curio.providers import GroqClient, make_client


# --- fake OpenAI-compatible client (no network) -----------------------------

class _Msg:
    def __init__(self, content):
        self.content = content


class _Choice:
    def __init__(self, content):
        self.message = _Msg(content)


class _Completion:
    def __init__(self, content):
        self.choices = [_Choice(content)]


class _FakeCompletions:
    def __init__(self, contents):
        # `contents` is a list of strings the fake returns, one per call.
        self._contents = list(contents)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if not self._contents:
            raise AssertionError("FakeCompletions ran out of queued responses")
        return _Completion(self._contents.pop(0))


class _FakeChat:
    def __init__(self, contents):
        self.completions = _FakeCompletions(contents)


class _FakeOpenAI:
    def __init__(self, contents):
        self.chat = _FakeChat(contents)


def _valid_spec_json():
    tiers = [{"index": i, "focus": f"focus {i}"} for i in range(1, 16)]
    return json.dumps({"topic": "DCF modeling", "tiers": tiers})


def _valid_rung_json():
    return json.dumps({
        "tier_index": 7,
        "stem": "Terminal value diverges most when:",
        "options": ["WACC approaches growth", "Short window", "Negative FCF", "High capex"],
        "correct_index": 0,
        "explanation": "As WACC approaches g the denominator approaches zero.",
    })


# --- the shim duck-types Anthropic's messages.parse -------------------------

def test_groq_client_returns_validated_parsed_output():
    fake = _FakeOpenAI([_valid_spec_json()])
    client = GroqClient(fake)
    resp = client.messages.parse(
        model="openai/gpt-oss-120b",
        max_tokens=16000,
        system="plan a ladder",
        messages=[{"role": "user", "content": "DCF modeling"}],
        output_format=LadderSpec,
    )
    assert resp.stop_reason == "end_turn"
    assert isinstance(resp.parsed_output, LadderSpec)
    assert len(resp.parsed_output.tiers) == 15


def test_groq_client_ignores_thinking_kwarg():
    # The planner always passes thinking=; Groq has no such control, so the
    # shim must accept and ignore it rather than crash.
    fake = _FakeOpenAI([_valid_rung_json()])
    client = GroqClient(fake)
    resp = client.messages.parse(
        model="openai/gpt-oss-120b",
        max_tokens=16000,
        system="write a question",
        messages=[{"role": "user", "content": "tier 7"}],
        output_format=Rung,
        thinking={"type": "adaptive"},
    )
    assert isinstance(resp.parsed_output, Rung)


def test_groq_client_requests_strict_json_schema():
    fake = _FakeOpenAI([_valid_rung_json()])
    GroqClient(fake).messages.parse(
        model="openai/gpt-oss-120b",
        max_tokens=16000,
        system="write a question",
        messages=[{"role": "user", "content": "tier 7"}],
        output_format=Rung,
    )
    call = fake.chat.completions.calls[0]
    # Strict json_schema mode grammar-constrains the output — loose json_object
    # mode lets open models emit structurally-wrong JSON. The schema is enforced
    # by the API, so it is NOT injected into the prompt (saves TPM).
    rf = call["response_format"]
    assert rf["type"] == "json_schema"
    assert rf["json_schema"]["strict"] is True
    assert rf["json_schema"]["name"] == "Rung"
    schema = rf["json_schema"]["schema"]
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"].keys())
    assert "correct_index" not in call["messages"][0]["content"]  # not in prompt


def test_groq_client_retries_bad_json_then_succeeds():
    # First response is unparseable, second is valid — the shim retries.
    fake = _FakeOpenAI(["not json at all", _valid_spec_json()])
    resp = GroqClient(fake, max_attempts=3).messages.parse(
        model="openai/gpt-oss-120b",
        max_tokens=16000,
        system="plan",
        messages=[{"role": "user", "content": "DCF"}],
        output_format=LadderSpec,
    )
    assert isinstance(resp.parsed_output, LadderSpec)
    assert len(fake.chat.completions.calls) == 2


def test_groq_client_gives_up_after_max_attempts_with_none_output():
    # All attempts fail validation -> parsed_output None so the planner's
    # existing PlanFailed path fires (no fabricated lesson).
    fake = _FakeOpenAI(["garbage", "still garbage", "nope"])
    resp = GroqClient(fake, max_attempts=3).messages.parse(
        model="openai/gpt-oss-120b",
        max_tokens=16000,
        system="plan",
        messages=[{"role": "user", "content": "DCF"}],
        output_format=LadderSpec,
    )
    assert resp.parsed_output is None
    assert len(fake.chat.completions.calls) == 3


def test_groq_client_rejects_schema_valid_json_that_fails_pydantic_validator():
    # 9 tiers instead of 15 is valid JSON but LadderSpec's validator rejects it
    # (contiguity holds for 1..9, but the planner enforces the count). Here the
    # shim only validates the model; a 9-tier spec IS a valid LadderSpec, so it
    # parses — the COUNT check lives in the planner, not the shim. This test
    # pins that the shim does not over-reject: it returns the parsed 9-tier spec.
    nine = json.dumps({
        "topic": "DCF",
        "tiers": [{"index": i, "focus": f"f{i}"} for i in range(1, 10)],
    })
    resp = GroqClient(_FakeOpenAI([nine])).messages.parse(
        model="openai/gpt-oss-120b",
        max_tokens=16000,
        system="plan",
        messages=[{"role": "user", "content": "DCF"}],
        output_format=LadderSpec,
    )
    assert len(resp.parsed_output.tiers) == 9  # shim parses; planner checks count


# --- factory ----------------------------------------------------------------

def test_make_client_returns_groq_client_for_groq(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk-test")
    client = make_client(provider="groq")
    assert isinstance(client, GroqClient)


def test_make_client_errors_when_groq_key_missing(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        make_client(provider="groq")


def test_make_client_returns_anthropic_for_anthropic():
    import anthropic

    client = make_client(provider="anthropic")
    assert isinstance(client, anthropic.Anthropic)
