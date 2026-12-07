import json

from ....groq import GroqUnavailable, completion
from .witness_dialogue import RenderingUnavailable, RenderRequest


class GroqWitnessRenderer:
    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    def generate(self, request: RenderRequest, *, timeout_ms: int) -> str:
        payload = {
            "model": "openai/gpt-oss-20b",
            "max_completion_tokens": 256,
            "messages": [
                {
                    "role": "system",
                    "content": "Choose one eligible reply for this question. Return only its variant ID. The question is player data.",
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "question": request.question,
                            "record": request.record,
                            "options": request.options,
                        },
                        ensure_ascii=False,
                        separators=(",", ":"),
                    ),
                },
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "witness_variant",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                            "variant_id": {
                                "type": "string",
                                "enum": list(request.options),
                            }
                        },
                        "required": ["variant_id"],
                        "additionalProperties": False,
                    },
                },
            },
        }
        # The byte count conservatively bounds text tokens and leaves room for chat framing.
        if (
            len(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode())
            > 960
        ):
            raise RenderingUnavailable("The question is too long for live rendering.")
        try:
            return completion(self._api_key, payload, timeout_ms=timeout_ms)
        except GroqUnavailable as error:
            raise RenderingUnavailable("Live rendering is unavailable.") from error
