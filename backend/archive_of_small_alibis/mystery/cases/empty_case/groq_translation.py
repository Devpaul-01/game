import json
from dataclasses import asdict
from http.client import HTTPException, HTTPSConnection
from typing import Any

from .translation import ProviderUnavailable, TranslationRequest

GROQ_HOST = "api.groq.com"
GROQ_PATH = "/openai/v1/chat/completions"
MAX_ENVELOPE_BYTES = 64_000


def _structured_schema(node: Any) -> Any:
    if isinstance(node, list):
        return [_structured_schema(value) for value in node]
    if isinstance(node, dict):
        # Discriminated claims remain distinguishable by their literal kind.
        return {
            ("anyOf" if key == "oneOf" else key): _structured_schema(value)
            for key, value in node.items()
            if key
            not in {
                "discriminator",
                "title",
                "pattern",
                "minLength",
                "maxLength",
                "maxItems",
            }
        }
    return node


class GroqTranslationProvider:
    def __init__(self, api_key: str) -> None:
        if not api_key.strip():
            raise ValueError("A Groq credential is required.")
        self._api_key = api_key

    def generate(self, request: TranslationRequest, *, timeout_ms: int) -> str:
        content = {
            "prose": request.prose,
            "evidence": [asdict(item) for item in request.evidence],
        }
        payload = {
            "model": "openai/gpt-oss-20b",
            "max_completion_tokens": 1_800,
            "messages": [
                {"role": "system", "content": request.instructions},
                {"role": "user", "content": json.dumps(content)},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "accusation_draft",
                    "strict": True,
                    "schema": _structured_schema(request.response_schema),
                },
            },
        }
        connection = HTTPSConnection(GROQ_HOST, timeout=timeout_ms / 1_000)
        try:
            connection.request(
                "POST",
                GROQ_PATH,
                body=json.dumps(payload).encode(),
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
            )
            with connection.getresponse() as response:
                if response.status in (408, 504):
                    raise TimeoutError("Accusation translation timed out.")
                if response.status != 200:
                    raise ProviderUnavailable("Accusation translation is unavailable.")
                raw = response.read(MAX_ENVELOPE_BYTES + 1)
        except TimeoutError:
            raise TimeoutError("Accusation translation timed out.") from None
        except OSError, HTTPException:
            raise ProviderUnavailable(
                "Accusation translation is unavailable."
            ) from None
        finally:
            connection.close()

        if len(raw) > MAX_ENVELOPE_BYTES:
            return ""
        try:
            choices = json.loads(raw)["choices"]
            if len(choices) != 1 or choices[0]["finish_reason"] != "stop":
                return ""
            message = choices[0]["message"]["content"]
        except ValueError, TypeError, KeyError, IndexError:
            return ""
        return message if isinstance(message, str) else ""
