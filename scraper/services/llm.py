import json
import re

from django.conf import settings
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI


class LLMError(Exception):
    pass


def extract_json(text):
    """Parse JSON from a model response, tolerating code fences and prose."""
    if not text:
        raise LLMError("Empty model response")
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    candidate = fenced.group(1) if fenced else text
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        pass
    for opener, closer in (("[", "]"), ("{", "}")):
        start, end = candidate.find(opener), candidate.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(candidate[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise LLMError(f"Could not parse JSON from model response: {text[:200]}")


class LLMService:
    """OpenAI-compatible chat client.

    The underlying client is created on first use, so constructing the service (for
    example in pipeline mode, or in a demo without credentials) never requires a key.
    """

    def __init__(self, model=None, api_key=None, base_url=None, temperature=0):
        self.model = model or settings.LLM_MODEL
        self._api_key = api_key
        self._base_url = base_url
        self._temperature = temperature
        self._client = None

    @property
    def client(self):
        if self._client is None:
            api_key = self._api_key or settings.LLM_API_KEY
            if not api_key:
                raise LLMError(
                    "LLM_API_KEY is not set; agent mode needs an OpenAI-compatible endpoint"
                )
            self._client = ChatOpenAI(
                model=self.model,
                api_key=api_key,
                base_url=self._base_url or settings.LLM_BASE_URL,
                temperature=self._temperature,
                timeout=120,
                max_retries=2,
            )
        return self._client

    def chat(self, messages):
        response = self.client.invoke(messages)
        content = getattr(response, "content", response)
        return content if isinstance(content, str) else str(content)

    def complete(self, system, user):
        return self.chat([SystemMessage(content=system), HumanMessage(content=user)])

    def complete_json(self, system, user):
        return extract_json(self.complete(system, user))
