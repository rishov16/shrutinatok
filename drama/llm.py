"""sarvam-105b calls that return JSON matching a schema."""
import json
import re

from . import credits
from .client import get_client

MODEL = "sarvam-105b"
MAX_TOKENS = 4096  # Pay-as-you-go output cap; reasoning tokens count toward it.

# How to ask each Token Factory model for no / light thinking (probed 2026-12-25).
# None = leave reasoning_effort out. GLM 5.3 rejects "none" and thinks ~1,400 tokens
# by default, but "low" gives zero reasoning tokens.
REASONING = {
    "sarvam-105b": {"off": "none", "light": "low"},
    "glm5.3": {"off": "low", "light": "low"},
    "glm5.3-flash": {"off": None, "light": None},
    "gemma4": {"off": None, "light": None},
    "deepseekv4.1-flash-1214": {"off": "none", "light": "low"},
    "deepseekv4.1-flash-1017": {"off": "none", "light": "low"},
    "deepseekv4.1-flash-1017-interactive": {"off": "none", "light": "low"},
    "qwen38-27b": {"off": "none", "light": "low"},
}


def _effort(model: str, thinking: str):
    """thinking: 'off' or 'light' -> the reasoning_effort value to send (or None)."""
    return REASONING.get(model, {"off": "none", "light": "low"})[thinking]


def chat(model: str, system: str, user: str, thinking: str = "off", temperature: float | None = None,
         note: str = "", json_mode: bool = False, timeout: int = 180):
    """One chat call on any Token Factory model; logs its cost. Returns (text, finish_reason)."""
    kwargs = dict(model=model, max_tokens=MAX_TOKENS,
                  messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                  request_options={"timeout_in_seconds": timeout})
    effort = _effort(model, thinking)
    if effort is not None:
        kwargs["reasoning_effort"] = effort
    if temperature is not None:
        kwargs["temperature"] = temperature
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    resp = get_client().chat.completions_v2(**kwargs)
    credits.log_llm(model, resp.usage, note)
    choice = resp.choices[0]
    return choice.message.content or "", choice.finish_reason


def _extract_json(text: str) -> dict:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1)
    start, end = text.find("{"), text.rfind("}")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:   # extra text after the object (a model added a second one, or notes)
        obj, _ = json.JSONDecoder().raw_decode(text[start:])
        return obj


def ask_text(system: str, user: str, reasoning: str = "low",
             temperature: float | None = None, model: str = MODEL, note: str = "") -> str:
    """Plain-text answer. Retries once without reasoning if cut off. reasoning_effort is
    only sent to sarvam-105b; other Token Factory models are called without it."""
    for thinking in (("light", "off") if reasoning != "none" else ("off",)):
        text, finish = chat(model, system, user, thinking, temperature, note)
        if finish != "length":
            return text
    raise RuntimeError("The model's answer was cut off by the token limit. Try a shorter scene.")


def ask_json(system: str, user: str, schema: dict, name: str,
             reasoning: str = "low", temperature: float | None = None) -> dict:
    """Ask sarvam-105b for JSON matching `schema`. Retries once without reasoning
    if the answer was cut off by the token cap."""
    client = get_client()
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    for effort in (reasoning, "none"):
        kwargs = dict(
            model=MODEL,
            messages=messages,
            max_tokens=MAX_TOKENS,
            reasoning_effort=effort,
            response_format={"type": "json_schema",
                             "json_schema": {"name": name, "schema": schema, "strict": True}},
        )
        if temperature is not None:
            kwargs["temperature"] = temperature
        resp = client.chat.completions_v2(**kwargs)
        credits.log_llm(MODEL, resp.usage, name)
        choice = resp.choices[0]
        content = choice.message.content or ""
        if choice.finish_reason != "length":
            try:
                return _extract_json(content)
            except (json.JSONDecodeError, ValueError):
                pass
        if effort == "none":
            break
    raise RuntimeError(f"{name}: model did not return complete JSON "
                       f"(finish_reason={choice.finish_reason}). Try a shorter scene.")
