"""Talking to a language model that runs on this machine.

The default is Ollama, which listens on http://localhost:11434, needs no
account and no key, and keeps every word on the computer. If no server is
running, or no model is downloaded, the assistant says exactly that. It never
invents an answer and never pretends the model replied.

Only the standard library is used, so there is nothing to install for this
part of the assistant.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

DEFAULT_ENDPOINT = "http://localhost:11434"
DEFAULT_TIMEOUT = 30
MODELS_TIMEOUT = 4

SETUP_HINT = (
    "Install Ollama from https://ollama.com, start it, then download a model "
    "with: ollama pull llama3.2. Choose the model with menu, item 5, or with: "
    "settings set ai_model llama3.2"
)


class AIError(Exception):
    """The model could not answer. The message is written for the user."""


def endpoint_of(value: Optional[str]) -> str:
    """The address to talk to, without a trailing slash."""
    return (value or DEFAULT_ENDPOINT).strip().rstrip("/") or DEFAULT_ENDPOINT


def _request(url: str, payload: Optional[Dict[str, Any]] = None, timeout: float = DEFAULT_TIMEOUT) -> Any:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:200].strip()
        except Exception:
            detail = ""
        message = "the model server answered with code " + str(exc.code)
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


def models(endpoint: Optional[str] = None, timeout: float = MODELS_TIMEOUT) -> List[str]:
    """The models the local server has, by name. Empty when it has none."""
    data = _request(endpoint_of(endpoint) + "/api/tags", None, timeout)
    names: List[str] = []
    if isinstance(data, dict):
        for item in data.get("models") or []:
            if isinstance(item, dict):
                name = item.get("name") or item.get("model")
                if name:
                    names.append(str(name))
    return sorted(names)


def ask(question: str, model: str, endpoint: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT) -> str:
    """One question, one answer, from a model running on this machine."""
    question = (question or "").strip()
    if not question:
        raise AIError("there was no question to ask")
    if not (model or "").strip():
        raise AIError("no model is chosen yet")
    payload = {"model": model.strip(), "prompt": question, "stream": False}
    data = _request(endpoint_of(endpoint) + "/api/generate", payload, timeout)
    answer = ""
    if isinstance(data, dict):
        answer = str(data.get("response") or "").strip()
    if not answer:
        raise AIError("the model answered with nothing")
    return answer
