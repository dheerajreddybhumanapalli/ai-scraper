import pytest

from scraper.services.llm import LLMError, LLMService, extract_json


def test_extract_json_plain_and_fenced():
    assert extract_json('{"a": 1}') == {"a": 1}
    assert extract_json('Here you go:\n```json\n[{"a": 1}]\n```\nDone') == [{"a": 1}]
    assert extract_json('noise {"a": 2} noise') == {"a": 2}


def test_extract_json_raises_on_garbage():
    with pytest.raises(LLMError):
        extract_json("not json at all")


def test_service_constructs_without_a_key_and_fails_only_on_use(settings):
    settings.LLM_API_KEY = ""
    service = LLMService()
    assert service.model
    with pytest.raises(LLMError, match="LLM_API_KEY is not set"):
        service.chat([])
