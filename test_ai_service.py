from types import SimpleNamespace

import pytest

import ai_service
from validation import InvalidResponseError, parse_extraction


class FakeError(Exception):
    def __init__(self, status_code):
        self.status_code = status_code


def fake_api(monkeypatch, outcomes):
    """Replace Gemini with a list of errors and answers, without waiting."""
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return SimpleNamespace(output_text=outcome)

    client = SimpleNamespace(interactions=SimpleNamespace(create=create))
    monkeypatch.setattr(ai_service, "_get_client", lambda: client)
    monkeypatch.setattr(ai_service.time, "sleep", lambda seconds: None)
    return calls


def test_temporary_errors_are_retried(monkeypatch):
    calls = fake_api(monkeypatch, [FakeError(429), FakeError(503), "ok"])
    assert ai_service.request_extraction("text", "claim") == "ok"
    assert len(calls) == 3


def test_permanent_error_is_not_retried(monkeypatch):
    calls = fake_api(monkeypatch, [FakeError(400)])
    with pytest.raises(FakeError):
        ai_service.request_extraction("text", "claim")
    assert len(calls) == 1


def test_retries_stop_at_the_limit(monkeypatch):
    attempts = ai_service.config.MAX_ATTEMPTS
    calls = fake_api(monkeypatch, [FakeError(503) for _ in range(attempts)])
    with pytest.raises(FakeError):
        ai_service.request_extraction("text", "claim")
    assert len(calls) == attempts


@pytest.mark.parametrize("raw", ["not json", "{}"])
def test_invalid_response_is_rejected(raw):
    with pytest.raises(InvalidResponseError):
        parse_extraction(raw)