import pytest

from healthcare_agent.config import (
    DEFAULT_MAX_ATTEMPTS,
    DEFAULT_PROVIDER,
    load_settings,
    read_dotenv,
)


def test_defaults_are_offline_and_free():
    settings = load_settings({})
    assert settings.provider == DEFAULT_PROVIDER
    assert settings.max_attempts == DEFAULT_MAX_ATTEMPTS


def test_environment_overrides_every_field():
    settings = load_settings(
        {
            "ADVISOR_PROVIDER": "rule",
            "ADVISOR_MODEL": "gemma4:e4b",
            "OLLAMA_BASE_URL": "http://ollama:11434",
            "ADVISOR_TIMEOUT_SECONDS": "12.5",
            "ADVISOR_MAX_ATTEMPTS": "5",
            "ADVISOR_BACKOFF_SECONDS": "2",
            "ADVISOR_AUDIT_PATH": "trail.db",
        }
    )
    assert settings.provider == "rule"
    assert settings.request_timeout == 12.5
    assert settings.max_attempts == 5
    assert settings.audit_path == "trail.db"


def test_non_numeric_timeout_is_rejected():
    with pytest.raises(ValueError, match="ADVISOR_TIMEOUT_SECONDS"):
        load_settings({"ADVISOR_TIMEOUT_SECONDS": "soon"})


def test_non_integer_attempts_is_rejected():
    with pytest.raises(ValueError, match="ADVISOR_MAX_ATTEMPTS"):
        load_settings({"ADVISOR_MAX_ATTEMPTS": "many"})


def test_read_dotenv_parses_and_skips_comments(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        '# a comment\nADVISOR_PROVIDER=ollama\nADVISOR_MODEL="gemma4:e4b"\n\nnot_a_pair\n',
        encoding="utf-8",
    )
    parsed = read_dotenv(env_file)
    assert parsed == {"ADVISOR_PROVIDER": "ollama", "ADVISOR_MODEL": "gemma4:e4b"}
