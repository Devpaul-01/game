import json
from dataclasses import asdict
from typing import Any

from ....groq import GroqUnavailable, completion
from .translation import ProviderUnavailable, TranslationRequest


def _structured_schema(node: Any, definitions: dict[str, Any]) -> Any:
    if isinstance(node, list):
        return [_structured_schema(value, definitions) for value in node]
    if isinstance(node, dict):
        # Discriminated claims remain distinguishable by their literal kind.
        schema = {
            ("anyOf" if key == "oneOf" else key): _structured_schema(value, definitions)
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
        # Groq's strict anyOf expects object branches that can be distinguished.
        alternatives = schema.get("anyOf", ())
        if len(alternatives) == 2 and alternatives[1] == {"type": "null"}:
            value = alternatives[0]
            reference = value.get("$ref", "")
            if reference.startswith("#/$defs/"):
                value = definitions.get(reference.removeprefix("#/$defs/"), value)
            if value.get("type") == "string":
                del schema["anyOf"]
                schema.update(
                    _structured_schema(value, definitions), type=["string", "null"]
                )
                if "enum" in schema:
                    schema["enum"] = [*schema["enum"], None]
        return schema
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
                    "schema": _structured_schema(
                        request.response_schema,
                        request.response_schema.get("$defs", {}),
                    ),
                },
            },
        }
        try:
            return completion(self._api_key, payload, timeout_ms=timeout_ms)
        except GroqUnavailable as error:
            raise ProviderUnavailable(
                "Accusation translation is unavailable."
            ) from error
