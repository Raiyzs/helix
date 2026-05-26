"""Translate between OpenAI and Anthropic API formats."""
from typing import Any


def openai_to_anthropic(body: dict) -> dict:
    messages = body.get("messages", [])
    system_content = None
    filtered = []

    for m in messages:
        if m.get("role") == "system":
            system_content = m.get("content", "")
        else:
            filtered.append({"role": m["role"], "content": m.get("content", "")})

    payload: dict[str, Any] = {
        "model": body.get("model"),
        "messages": filtered,
        "max_tokens": body.get("max_tokens") or 4096,
    }
    if system_content:
        payload["system"] = system_content
    if "temperature" in body:
        payload["temperature"] = body["temperature"]
    if "stop" in body:
        payload["stop_sequences"] = body["stop"] if isinstance(body["stop"], list) else [body["stop"]]
    if body.get("stream"):
        payload["stream"] = True

    return payload


def anthropic_to_openai(body: dict, model: str) -> dict:
    content = body.get("content", [])
    text = ""
    if isinstance(content, list):
        text = "".join(c.get("text", "") for c in content if c.get("type") == "text")
    elif isinstance(content, str):
        text = content

    usage = body.get("usage", {})
    return {
        "id": body.get("id", ""),
        "object": "chat.completion",
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": body.get("stop_reason") or "stop",
            }
        ],
        "usage": {
            "prompt_tokens": usage.get("input_tokens", 0),
            "completion_tokens": usage.get("output_tokens", 0),
            "total_tokens": usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
        },
    }
