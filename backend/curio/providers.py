"""LLM provider abstraction.

The planner and materializer talk to the model through the Anthropic-style
`client.messages.parse(...) -> response.parsed_output / .stop_reason` surface.
This module lets a Groq (OpenAI-compatible) backend stand in behind that exact
surface, so those two units — and their tests — never change when you switch
providers with the `LLM_PROVIDER` env var.

Groq serves open models over an OpenAI-compatible API and has no equivalent of
Anthropic's structured-output helper or `stop_reason: "refusal"`. So the Groq
path uses JSON mode, injects the target JSON Schema into the prompt, validates
the returned text against the caller's Pydantic model, and retries on failure.
When every attempt fails validation it returns `parsed_output=None`, which the
planner/materializer already translate into an honest PlanFailed/MaterializeFailed
(never a fabricated lesson) — the same path an Anthropic refusal takes.
"""
import json
import os

from pydantic import BaseModel, ValidationError

from curio import config


class _StructuredResponse:
    """Duck-types the parts of an Anthropic response the callers read."""

    def __init__(self, parsed_output, stop_reason="end_turn", stop_details=None):
        self.parsed_output = parsed_output
        self.stop_reason = stop_reason
        self.stop_details = stop_details


def _user_text(messages: list[dict]) -> str:
    """Pull the user content out of the Anthropic-style messages list.

    The planner and materializer both send `[{"role": "user", "content": <str>}]`.
    """
    for message in reversed(messages):
        if message.get("role") == "user":
            content = message["content"]
            return content if isinstance(content, str) else json.dumps(content)
    return ""


def _schema_instruction(output_format: type[BaseModel]) -> str:
    schema = json.dumps(output_format.model_json_schema())
    # The literal word "json" is required for OpenAI/Groq JSON mode; the schema
    # tells the model the exact shape to emit.
    return (
        "Return ONLY a single valid JSON object — no prose, no markdown fences — "
        f"that conforms to this JSON schema:\n{schema}"
    )


class _GroqMessages:
    """Implements `.parse(...)` against an OpenAI-compatible chat client."""

    def __init__(self, openai_client, max_attempts: int):
        self._client = openai_client
        self._max_attempts = max_attempts

    def parse(
        self,
        *,
        model: str,
        max_tokens: int,
        system: str,
        messages: list[dict],
        output_format: type[BaseModel],
        thinking=None,  # accepted for Anthropic API parity; see below
        **_ignored,
    ) -> _StructuredResponse:
        del thinking  # Groq has no thinking control; the planner still passes it
        system_prompt = f"{system}\n\n{_schema_instruction(output_format)}"
        chat_messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": _user_text(messages)},
        ]

        for _ in range(self._max_attempts):
            completion = self._client.chat.completions.create(
                model=model,
                messages=chat_messages,
                response_format={"type": "json_object"},
                max_completion_tokens=max_tokens,
            )
            text = completion.choices[0].message.content
            try:
                parsed = output_format.model_validate_json(text)
            except (ValidationError, ValueError):
                continue  # free models fumble the schema sometimes; try again
            return _StructuredResponse(parsed_output=parsed)

        # Exhausted. None routes into the caller's PlanFailed/MaterializeFailed.
        return _StructuredResponse(parsed_output=None)


class GroqClient:
    """Anthropic-shaped facade over a Groq (OpenAI-compatible) chat client."""

    def __init__(self, openai_client, max_attempts: int = 3):
        self.messages = _GroqMessages(openai_client, max_attempts)


def make_client(provider: str | None = None):
    """Return an Anthropic-shaped client for the selected provider.

    Both the returned clients expose `.messages.parse(...)`, so the planner and
    materializer are provider-agnostic. `provider` defaults to config.LLM_PROVIDER.
    """
    provider = (provider or config.LLM_PROVIDER).lower()

    if provider == "anthropic":
        import anthropic

        return anthropic.Anthropic()  # reads ANTHROPIC_API_KEY lazily

    if provider == "groq":
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Get a free key at console.groq.com, "
                "or set LLM_PROVIDER=anthropic to use Claude."
            )
        from openai import OpenAI

        openai_client = OpenAI(base_url=config.GROQ_BASE_URL, api_key=key)
        return GroqClient(openai_client)

    raise ValueError(f"Unknown provider {provider!r}")
