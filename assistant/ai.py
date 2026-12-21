"""Talking to a language model that lives somewhere else.

The models are not on this computer. They are reached over a link, and only
their answers come back. That keeps the assistant usable on a laptop with two
gigabytes of memory, where a downloaded model would not fit at all.

Three providers can be used, and the same OpenAI-compatible request is sent to
all of them:

* ``github``  GitHub Models, at https://models.github.ai/inference, signed in
  with a GitHub token. This is the default.
* ``openai``  any other OpenAI-compatible address, such as a company gateway.
* ``openrouter``  OpenRouter, at https://openrouter.ai/api/v1, which carries
  many makers' models, including Meta's Llama and Google's Gemma.
* ``gemini``  Google Gemini, through its OpenAI-compatible address.
* ``ollama``  a model running on this computer, for machines that can afford
  it. Never started or downloaded by the assistant on its own.

The key is kept in the settings file, is never written to the log, and is
masked wherever it is shown. Nothing here uses anything outside the standard
library.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

GITHUB_BASE = "https://models.github.ai/inference"
OPENROUTER_BASE = "https://openrouter.ai/api/v1"
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/openai"
OLLAMA_BASE = "http://localhost:11434"
DEFAULT_PROVIDER = "github"
DEFAULT_TIMEOUT = 30
MODELS_TIMEOUT = 4

PROVIDERS = {
    "github": "GitHub Models, at " + GITHUB_BASE,
    "openrouter": "OpenRouter, at " + OPENROUTER_BASE + ", which carries Llama, Gemma and many others",
    "gemini": "Google Gemini, at " + GEMINI_BASE + ", Google's OpenAI-compatible address",
    "openai": "another address that speaks the OpenAI way, such as a company gateway",
    "ollama": "a model running on this computer",
}

#: One example model per provider, so the person has something to type.
EXAMPLES = {
    "github": "openai/gpt-4o-mini",
    "openrouter": "meta-llama/llama-3.1-70b-instruct",
    "gemini": "gemini-2.0-flash",
    "openai": "YOUR_MODEL",
    "ollama": "llama3.2",
}

#: Other model names people ask for by name, and where they can be had.
NAMED_MODELS = {
    "llama": "Meta's Llama, through OpenRouter or Ollama",
    "gemma": "Google's Gemma, through OpenRouter, GitHub Models or Ollama",
    "meta": "Meta's models are Llama; they are reached through OpenRouter or Ollama",
}

SETUP = {
    "github": (
        "Set a GitHub token with: settings set ai_key YOUR_TOKEN, then choose a "
        "model with: settings set ai_model openai/gpt-4o-mini. The token needs "
        "the models permission."
    ),
    "openrouter": (
        "Make a key at https://openrouter.ai/keys, then: settings set ai_key YOUR_KEY, "
        "then a model such as: settings set ai_model meta-llama/llama-3.1-70b-instruct. "
        "OpenRouter also carries Google's Gemma, for example google/gemma-2-9b-it."
    ),
    "gemini": (
        "Make a key at https://aistudio.google.com/apikey, then: settings set ai_key YOUR_KEY, "
        "then a model such as: settings set ai_model gemini-2.0-flash."
    ),
    "openai": (
        "Set the address with: settings set ai_base_url https://your-address/v1, "
        "then the key with: settings set ai_key YOUR_KEY, then the model with: "
        "settings set ai_model YOUR_MODEL."
    ),
    "ollama": (
        "Install Ollama from https://ollama.com and start it, then download a "
        "model with: ollama pull llama3.2. Choose it with menu, item 5. A model "
        "is one to five gigabytes on disk and needs several gigabytes of memory."
    ),
}


class AIError(Exception):
    """The model could not answer. The message is written for the user."""


def mask(value: Optional[str]) -> str:
    """A key, safe to show: never the whole thing."""
    text = (value or "").strip()
    if not text:
        return "not set"
    if len(text) <= 4:
        return "set, hidden"
    return text[:2] + "..." + text[-2:] + " (hidden)"


def provider_of(config) -> str:
    name = str(config.get("ai_provider") or DEFAULT_PROVIDER).strip().lower()
    return name if name in PROVIDERS else DEFAULT_PROVIDER


def base_url_of(config) -> str:
    provider = provider_of(config)
    chosen = str(config.get("ai_base_url") or "").strip().rstrip("/")
    if provider == "github":
        return chosen or GITHUB_BASE
    if provider == "openrouter":
        return chosen or OPENROUTER_BASE
    if provider == "gemini":
        return chosen or GEMINI_BASE
    if provider == "ollama":
        return chosen or OLLAMA_BASE
    return chosen


def _request(url: str, payload: Optional[Dict[str, Any]] = None, timeout: float = DEFAULT_TIMEOUT,
             key: str = "") -> Any:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if key:
        headers["Authorization"] = "Bearer " + key
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise AIError("the provider refused the key, so it is missing or wrong") from exc
        if exc.code == 404:
            raise AIError("the provider has no such model or address") from exc
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:200].strip()
        except Exception:
            detail = ""
        message = "the provider answered with code " + str(exc.code)
        if detail:
            message += ": " + detail
        raise AIError(message) from exc
    except (urllib.error.URLError, OSError):
        raise AIError("nothing answered at " + url) from None
    except ValueError:
        raise AIError("the address " + url + " could not be used") from None
    try:
        return json.loads(body)
    except ValueError:
        raise AIError("the answer from " + url + " could not be read") from None


def _answer_from(data: Any) -> str:
    """The words out of an OpenAI-compatible answer, or an Ollama one."""
    answer = ""
    if isinstance(data, dict):
        choices = data.get("choices")
        if isinstance(choices, list) and choices:
            first = choices[0]
            if isinstance(first, dict):
                message = first.get("message")
                if isinstance(message, dict):
                    answer = str(message.get("content") or "")
                if not answer:
                    answer = str(first.get("text") or "")
        if not answer:
            message = data.get("message")
            if isinstance(message, dict):
                answer = str(message.get("content") or "")
        if not answer:
            answer = str(data.get("response") or "")
    return answer.strip()


def ask(question: str, config, timeout: Optional[float] = None) -> str:
    """One question, one answer."""
    question = (question or "").strip()
    if not question:
        raise AIError("there was no question to ask")
    provider = provider_of(config)
    model = str(config.get("ai_model") or "").strip()
    key = str(config.get("ai_key") or "").strip()
    if not model:
        raise AIError("no model is chosen yet")
    if provider != "ollama" and not key:
        raise AIError("no key is set for " + provider)
    wait = float(timeout if timeout is not None else config.get("ai_timeout") or DEFAULT_TIMEOUT)

    if provider == "ollama":
        payload = {"model": model, "prompt": question, "stream": False}
        data = _request(base_url_of(config) + "/api/generate", payload, wait)
    else:
        payload = {"model": model, "messages": [{"role": "user", "content": question}]}
        data = _request(base_url_of(config) + "/chat/completions", payload, wait, key)
    answer = _answer_from(data)
    if not answer:
        raise AIError("the model answered with nothing")
    return answer


def chat(messages: List[Dict[str, str]], config, timeout: Optional[float] = None) -> str:
    """One turn of a conversation: the whole history goes, one reply comes back."""
    if not messages:
        raise AIError("there was nothing to send")
    provider = provider_of(config)
    model = str(config.get("ai_model") or "").strip()
    key = str(config.get("ai_key") or "").strip()
    if not model:
        raise AIError("no model is chosen yet")
    if provider != "ollama" and not key:
        raise AIError("no key is set for " + provider)
    wait = float(timeout if timeout is not None else config.get("ai_timeout") or DEFAULT_TIMEOUT)

    if provider == "ollama":
        payload = {"model": model, "messages": messages, "stream": False}
        data = _request(base_url_of(config) + "/api/chat", payload, wait)
    else:
        payload = {"model": model, "messages": messages}
        data = _request(base_url_of(config) + "/chat/completions", payload, wait, key)
    answer = _answer_from(data)
    if not answer:
        raise AIError("the model answered with nothing")
    return answer


def models(config, timeout: float = MODELS_TIMEOUT) -> List[str]:
    """The models a local Ollama has. Empty for the remote providers."""
    if provider_of(config) != "ollama":
        return []
    data = _request(base_url_of(config) + "/api/tags", None, timeout)
    names: List[str] = []
    if isinstance(data, dict):
        for item in data.get("models") or []:
            if isinstance(item, dict):
                name = item.get("name") or item.get("model")
                if name:
                    names.append(str(name))
    return sorted(names)


def pull(model: str, config, timeout: float = 600.0) -> str:
    """Download a model. Only ever for the local provider, and only after asking."""
    if provider_of(config) != "ollama":
        raise AIError("models are not downloaded onto this computer")
    name = (model or "").strip()
    if not name:
        raise AIError("no model was named")
    data = _request(base_url_of(config) + "/api/pull", {"model": name, "stream": False}, timeout)
    status = ""
    if isinstance(data, dict):
        status = str(data.get("status") or "").strip()
    return status or "done"


def setup_hint(config) -> str:
    """One line saying exactly what to do next for this provider."""
    return SETUP.get(provider_of(config), SETUP[DEFAULT_PROVIDER])


class ChatStore:
    """One conversation, kept in a small file so it can be continued."""

    LIMIT = 40

    def __init__(self, path) -> None:
        self.path = path

    def load(self) -> List[Dict[str, str]]:
        from pathlib import Path

        path = Path(self.path)
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(data, list):
            return []
        messages = []
        for item in data:
            if isinstance(item, dict) and item.get("role") in {"user", "assistant"}:
                text = str(item.get("content") or "").strip()
                if text:
                    messages.append({"role": str(item["role"]), "content": text})
        return messages

    def save(self, messages: List[Dict[str, str]]) -> None:
        from pathlib import Path

        path = Path(self.path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(messages[-self.LIMIT:], indent=2) + "\n", encoding="utf-8")

    def clear(self) -> None:
        from pathlib import Path

        try:
            Path(self.path).unlink()
        except OSError:
            pass
