import json
from http.client import HTTPException, HTTPSConnection

GROQ_HOST = "api.groq.com"
GROQ_PATH = "/openai/v1/chat/completions"
MAX_ENVELOPE_BYTES = 64_000


class GroqUnavailable(Exception):
    pass


def completion(api_key: str, payload: dict, *, timeout_ms: int) -> str:
    connection = HTTPSConnection(GROQ_HOST, timeout=timeout_ms / 1_000)
    try:
        connection.request(
            "POST",
            GROQ_PATH,
            body=json.dumps(payload).encode(),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )
        with connection.getresponse() as response:
            if response.status in (408, 504):
                raise TimeoutError("Groq request timed out.")
            if response.status != 200:
                raise GroqUnavailable("Groq request is unavailable.")
            raw = response.read(MAX_ENVELOPE_BYTES + 1)
    except TimeoutError:
        raise TimeoutError("Groq request timed out.") from None
    except OSError, HTTPException:
        raise GroqUnavailable("Groq request is unavailable.") from None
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
