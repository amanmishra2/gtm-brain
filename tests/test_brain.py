"""The Claude backend, with the SDK client replaced by a recorder."""

from types import SimpleNamespace

import pytest

from app.brain import ModelUnavailableError, VertexClaudeBackend
from app.models import PreCallBrief


def call(stop_reason: str) -> tuple[str, dict]:
    sent = {}

    def create(**kwargs):
        sent.update(kwargs)
        return SimpleNamespace(stop_reason=stop_reason, content=[SimpleNamespace(type="text", text="{}")])

    backend = VertexClaudeBackend.__new__(VertexClaudeBackend)
    backend._client = SimpleNamespace(messages=SimpleNamespace(create=create))
    return backend.complete_json(system="s", user="u", model_id="claude-sonnet-5-5", schema=PreCallBrief), sent


def test_request_asks_for_the_schema_and_sends_no_sampling_settings():
    text, sent = call("end_turn")
    assert text == "{}"
    assert sent["output_config"]["format"]["schema"]["title"] == "PreCallBrief"
    assert not {"temperature", "top_p", "top_k"} & sent.keys()  # current models reject these with a 400


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_a_refusal_or_cut_off_reply_is_not_used(stop_reason):
    with pytest.raises(ModelUnavailableError, match=stop_reason):
        call(stop_reason)
