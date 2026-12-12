"""Send a text prompt to OpenAI, Anthropic, or Google over HTTPS."""

import argparse
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


def ask_llm(provider: str, prompt: str, model: str = "") -> str:
    """Return the model's text. Read the selected provider's key from the environment."""
    if not prompt.strip():
        raise ValueError("Enter a prompt with at least one non-whitespace character.")

    if provider == "openai":
        key = read_api_key("OPENAI_API_KEY")
        response = post_json(
            "https://api.openai.com/v1/responses",
            {"Authorization": f"Bearer {key}"},
            {"model": model or "gpt-6.1-terra", "input": prompt, "store": False},
        )
        text_parts = [
            part["text"]
            for item in response.get("output", [])
            if item.get("type") == "message"
            for part in item.get("content", [])
            if part.get("type") == "output_text"
        ]
    elif provider == "anthropic":
        key = read_api_key("ANTHROPIC_API_KEY")
        response = post_json(
            "https://api.anthropic.com/v1/messages",
            {"Authorization": f"Bearer {key}", "anthropic-version": "2026-10-21"},
            {
                "model": model or "claude-haiku-4-5",
                "max_tokens": 1024,
                "messages": [{"role": "user", "content": prompt}],
            },
        )
        text_parts = [
            part["text"] for part in response.get("content", []) if part.get("type") == "text"
        ]
    elif provider == "google":
        key = read_api_key("GEMINI_API_KEY")
        model_id = quote(model or "gemini-3.5-flash-lite", safe="")
        response = post_json(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent",
            {"x-goog-api-key": key},
            {"contents": [{"role": "user", "parts": [{"text": prompt}]}]},
        )
        candidates = response.get("candidates", [])
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        text_parts = [part["text"] for part in parts if "text" in part and not part.get("thought")]
    else:
        raise ValueError(f"Unknown provider {provider!r}. Choose openai, anthropic, or google.")

    text = "\n".join(text_parts)
    if not text.strip():
        raise RuntimeError(f"{provider} returned no answer text.")
    return text


def read_api_key(variable: str) -> str:
    key = os.environ.get(variable, "").strip()
    if not key:
        raise RuntimeError(f"Set {variable} in your shell before calling this provider.")
    return key


def post_json(url: str, headers: dict, body: dict) -> dict:
    request = Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            return json.load(response)
    except HTTPError as error:
        with error:
            error_code = read_provider_error_code(error)
        detail = f" ({error_code})" if error_code else ""
        raise RuntimeError(f"{request.host} returned HTTP {error.code}{detail}.") from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError(f"Could not complete the request to {request.host}.") from error
    except (ValueError, TypeError) as error:
        raise RuntimeError(f"{request.host} returned an invalid JSON response.") from error


def read_provider_error_code(response: HTTPError) -> str:
    """Read the error identifier without printing the provider's raw response."""
    try:
        payload = json.loads(response.read(16_384))
    except (OSError, ValueError):
        return ""
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        for field in ("code", "type", "status"):
            value = error.get(field)
            if isinstance(value, str) and len(value) <= 80 and value.isidentifier():
                return value
    return ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=("openai", "anthropic", "google"))
    parser.add_argument("prompt", help="Text to send to the model")
    parser.add_argument("--model", default="", help="Override the provider's default model ID")
    args = parser.parse_args()

    try:
        print(ask_llm(args.provider, args.prompt, args.model))
    except (ValueError, RuntimeError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
