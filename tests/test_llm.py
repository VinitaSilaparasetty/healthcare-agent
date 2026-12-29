import pytest
from cases_loader import as_list, case_ids, load_cases
from fakes import AlwaysFailsTransport, CannedTransport, FailsThenReplies, RecordingSleep

from healthcare_agent.llm.errors import LlmTimeoutError, LlmUnavailableError
from healthcare_agent.llm.ollama import OllamaChatClient, UrllibTransport

BACKOFF_CASES = load_cases("backoff")


def _client(transport, sleep, max_attempts, backoff_seconds):
    return OllamaChatClient(
        base_url="http://127.0.0.1:11434",
        model="test-model",
        timeout=1.0,
        max_attempts=max_attempts,
        backoff_seconds=backoff_seconds,
        transport=transport,
        sleep=sleep,
    )


@pytest.mark.parametrize("row", BACKOFF_CASES, ids=case_ids(BACKOFF_CASES))
def test_backoff_schedule_when_every_attempt_fails(row):
    transport = AlwaysFailsTransport()
    sleep = RecordingSleep()
    client = _client(transport, sleep, int(row["max_attempts"]), float(row["backoff_seconds"]))
    with pytest.raises(LlmUnavailableError):
        client.complete("prompt")
    assert transport.calls == int(row["max_attempts"])
    assert sleep.waits == [float(wait) for wait in as_list(row["expected_waits"])]


def test_recovers_after_transient_failures():
    transport = FailsThenReplies(failures=2, reply="Rest and fluids [G1].")
    client = _client(transport, RecordingSleep(), max_attempts=3, backoff_seconds=0.1)
    assert client.complete("prompt") == "Rest and fluids [G1]."
    assert transport.calls == 3


def test_reads_response_text_from_ollama_body():
    client = _client(CannedTransport({"response": "cited [G1]."}), RecordingSleep(), 1, 0.0)
    assert client.complete("prompt") == "cited [G1]."


def test_missing_response_field_is_unavailable():
    client = _client(CannedTransport({"done": True}), RecordingSleep(), 1, 0.0)
    with pytest.raises(LlmUnavailableError):
        client.complete("prompt")


def test_urllib_transport_refuses_non_http_scheme():
    with pytest.raises(LlmUnavailableError):
        UrllibTransport().post_json("file:///etc/passwd", {}, 1.0)


def test_timeout_is_mapped_to_llm_timeout_error():
    class _TimingOut:
        def post_json(self, url, payload, timeout):
            raise LlmTimeoutError("slow")

    client = _client(_TimingOut(), RecordingSleep(), 1, 0.0)
    with pytest.raises(LlmUnavailableError):
        client.complete("prompt")
