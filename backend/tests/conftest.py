from dataclasses import dataclass
from typing import Any

import pytest


@dataclass
class FakeResponse:
    parsed_output: Any
    stop_reason: str = "end_turn"
    stop_details: Any = None


class FakeMessages:
    def __init__(self, responses: list[FakeResponse]):
        self._responses = list(responses)
        self.calls: list[dict] = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        if not self._responses:
            raise AssertionError("FakeClient ran out of queued responses")
        return self._responses.pop(0)


class FakeClient:
    """Stands in for anthropic.Anthropic. Records calls, returns queued responses."""

    def __init__(self, responses: list[FakeResponse]):
        self.messages = FakeMessages(responses)


@pytest.fixture
def fake_client():
    return FakeClient
