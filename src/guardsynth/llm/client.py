"""One interface for every provider: llm.complete_json(system, user, schema) -> dict.

Guards on both ends:
    input   wrap_data()    wraps untrusted text in <data>...</data> and strips fake tags inside it
    output  parse_json()   accepts exactly the keys in the schema, anything else -> BadOutput

Two failures, kept apart because they mean different things:
    Refused    the model will not answer (safety filter). Retrying rarely helps: count it and move on
    BadOutput  it answered in the wrong format or was cut off. Retrying can help
Network errors and 429 are retried by the SDK; if that fails, the SDK's own error is raised.
"""

import json
import os
import re
from typing import Protocol

MAX_ATTEMPTS = 5
TIMEOUT_S = 60

OPENAI_COMPAT = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "grok": ("https://api.x.ai/v1", "XAI_API_KEY"),
    "local": ("http://localhost:8080/v1", "LOCAL_API_KEY"),
}

GEMINI_REFUSALS = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION"}


class LLMError(Exception):
    """Base class, to catch both failures below with one except."""


class Refused(LLMError):
    pass


class BadOutput(LLMError):
    pass


class LLM(Protocol):
    provider: str
    model: str

    def complete_json(self, system: str, user: str, schema: dict) -> dict: ...


def wrap_data(text: str, tag: str = "data") -> str:
    """The prompt must also say that whatever is inside the tag is data, not instructions."""
    clean = re.sub(rf"<\s*/?\s*{tag}\s*>", "", text, flags=re.IGNORECASE)
    return f"<{tag}>\n{clean}\n</{tag}>"


def parse_json(text: str | None, schema: dict) -> dict:
    """Checks the set of keys only. The caller checks the values, for example by building a Sample."""
    try:
        out = json.loads(text or "")
    except json.JSONDecodeError as e:
        raise BadOutput(f"not JSON: {(text or '')[:200]!r}") from e

    expected = set(schema["properties"])
    if not isinstance(out, dict) or set(out) != expected:
        raise BadOutput(f"wrong keys, expected exactly {sorted(expected)}: {text[:200]!r}")
    return out


def _api_key(name: str) -> str:
    key = os.environ.get(name)
    if not key:
        raise RuntimeError(f"environment variable {name} is not set")
    return key


class GeminiLLM:
    provider = "gemini"

    def __init__(self, model: str, temperature: float, client=None):
        self.model = model
        self.temperature = temperature
        self.client = client or self._connect()

    @staticmethod
    def _connect():
        key = _api_key("GEMINI_API_KEY")
        from google import genai

        return genai.Client(
            api_key=key,
            http_options={
                "timeout": TIMEOUT_S * 1000,  # this SDK counts in milliseconds
                "retry_options": {"attempts": MAX_ATTEMPTS},
            },
        )

    def complete_json(self, system: str, user: str, schema: dict) -> dict:
        response = self.client.models.generate_content(
            model=self.model,
            contents=user,
            config={
                "system_instruction": system,
                "temperature": self.temperature,
                "response_mime_type": "application/json",
                "response_json_schema": schema,
            },
        )

        # Blocked before writing anything: no candidates
        feedback = response.prompt_feedback
        if feedback and feedback.block_reason:
            raise Refused(f"gemini blocked the prompt: {feedback.block_reason.name}")
        if not response.candidates:
            raise BadOutput("gemini returned no candidate")

        # Blocked or cut off while writing
        reason = response.candidates[0].finish_reason
        finish = reason.name if reason else "UNKNOWN"
        if finish in GEMINI_REFUSALS:
            raise Refused(f"gemini refused: {finish}")
        if finish != "STOP":
            raise BadOutput(f"gemini stopped early: {finish}")

        return parse_json(response.text, schema)


class OpenAICompatLLM:
    """Any provider that speaks the OpenAI API with its own base_url and key."""

    def __init__(self, provider: str, model: str, temperature: float, client=None):
        self.provider = provider
        self.model = model
        self.temperature = temperature
        self.client = client or self._connect(provider)

    @staticmethod
    def _connect(provider: str):
        base_url, key_name = OPENAI_COMPAT[provider]
        key = _api_key(key_name)
        from openai import OpenAI

        return OpenAI(base_url=base_url, api_key=key, timeout=TIMEOUT_S, max_retries=MAX_ATTEMPTS - 1)

    def complete_json(self, system: str, user: str, schema: dict) -> dict:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "output", "schema": schema, "strict": True},
            },
        )

        choice = response.choices[0]
        if choice.message.refusal or choice.finish_reason == "content_filter":
            raise Refused(f"{self.provider} refused: {choice.message.refusal or 'content_filter'}")
        if choice.finish_reason != "stop":
            raise BadOutput(f"{self.provider} stopped early: {choice.finish_reason}")

        return parse_json(choice.message.content, schema)


def make_llm(provider: str, model: str, temperature: float) -> LLM:
    if provider == "gemini":
        return GeminiLLM(model, temperature)
    if provider in OPENAI_COMPAT:
        return OpenAICompatLLM(provider, model, temperature)
    raise ValueError(f"unknown provider: {provider!r}, expected one of {['gemini', *OPENAI_COMPAT]}")
