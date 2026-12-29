import io
import json
import logging

from healthcare_agent.logging_setup import configure_logging


def test_each_line_is_one_json_object_with_core_fields():
    stream = io.StringIO()
    configure_logging(level="INFO", stream=stream)
    logging.getLogger("health.test").info("advised")
    record = json.loads(stream.getvalue().strip())
    assert record["level"] == "INFO"
    assert record["logger"] == "health.test"
    assert record["message"] == "advised"


def test_structured_fields_are_merged():
    stream = io.StringIO()
    configure_logging(level="INFO", stream=stream)
    logging.getLogger("health.test").info(
        "recorded", extra={"fields": {"escalation": "ROUTINE", "dropped": 1}}
    )
    record = json.loads(stream.getvalue().strip())
    assert record["escalation"] == "ROUTINE"
    assert record["dropped"] == 1


def test_configure_replaces_existing_handlers():
    first = configure_logging(stream=io.StringIO())
    root = logging.getLogger()
    configure_logging(stream=io.StringIO())
    assert first not in root.handlers
