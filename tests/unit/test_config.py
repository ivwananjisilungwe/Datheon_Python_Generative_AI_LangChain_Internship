"""Config validation tests (no .env file required)."""

import pytest
from pydantic import ValidationError

from datheon.config.settings import Settings


def make_settings(**kw) -> Settings:
    kw.setdefault("_env_file", None)
    return Settings(**kw)


@pytest.mark.unit
def test_defaults_load_without_env_file():
    s = make_settings()
    assert s.LLM_PROVIDER == "gemini"
    assert s.GEMINI_MODEL == "gemini-1.5-flash"
    assert ".pdf" in s.ALLOWED_EXTENSIONS
    assert len(s.PERMITTED_DIRS) == 4  # sample_documents, data, examples, outputs


@pytest.mark.unit
def test_comma_string_parsing():
    s = make_settings(ALLOWED_EXTENSIONS=".pdf,.txt", PERMITTED_DIRS="./a,./b")
    assert {".pdf", ".txt"} == s.ALLOWED_EXTENSIONS
    assert len(s.PERMITTED_DIRS) == 2


@pytest.mark.unit
def test_missing_keys_means_no_live_provider():
    s = make_settings()
    assert s.has_gemini_key is False
    assert s.has_openai_key is False
    assert s.has_live_provider is False


@pytest.mark.unit
def test_present_key_enables_live_provider():
    s = make_settings(GEMINI_API_KEY="test-key-not-real")
    assert s.has_gemini_key is True
    assert s.has_live_provider is True


@pytest.mark.unit
def test_invalid_provider_rejected():
    with pytest.raises(ValidationError):
        make_settings(LLM_PROVIDER="not-a-provider")


@pytest.mark.unit
def test_agent_iterations_bounded():
    with pytest.raises(ValidationError):
        make_settings(MAX_AGENT_ITERATIONS=0)
    s = make_settings(MAX_AGENT_ITERATIONS=5)
    assert s.MAX_AGENT_ITERATIONS == 5
