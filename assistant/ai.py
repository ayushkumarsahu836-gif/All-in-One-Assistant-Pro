"""Talking to a language model that lives somewhere else.

The models are not on this computer. They are reached over a link, and only
their answers come back. That keeps the assistant usable on a laptop with two
gigabytes of memory, where a downloaded model would not fit at all.

Three providers can be used, and the same OpenAI-compatible request is sent to
all of them:

* ``github``  GitHub Models, at https://models.github.ai/inference. RETIRED:
  GitHub closed this service on 30 July 2026. It is kept in the list only so a
  copy that still has it chosen can be told, in one plain sentence, instead of
  failing quietly.
* ``openai``  any other OpenAI-compatible address, such as a company gateway.
* ``openrouter``  OpenRouter, at https://openrouter.ai/api/v1, which carries
  many makers' models, including Meta's Llama and Google's Gemma.
* ``gemini``  Google Gemini, through its OpenAI-compatible address.
* ``ollama``  a model running on this computer, for machines that can afford
  it. Never started or downloaded by the assistant on its own.

The key is kept in the settings file, is never written to the log, and is
masked wherever it is shown. Nothing here uses anything outside the standard
library, apart from one MIT-licensed module from the Freefall project that
scrubs credentials out of a provider's own words (third_party/freefall).
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from .thirdparty import freefall_redact

GITHUB_BASE = "https://models.github.ai/inference"
OPENROUTER_BASE = "https://openrouter.ai/api/v1"
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/openai"
ANTHROPIC_BASE = "https://api.anthropic.com/v1"
COHERE_BASE = "https://api.cohere.ai/compatibility/v1"
NVIDIA_BASE = "https://integrate.api.nvidia.com/v1"
OLLAMA_BASE = "http://localhost:11434"
#: There is no default provider any more. A model is used when he has chosen one
#: and given it a key; without that the assistant runs on what is on this
#: machine, which is a complete program, and says so once. Pointing his words at
#: a company he did not pick is not a default worth having.
#: The name used when a settings file says nothing at all. It is GitHub Models,
#: which is closed, so ``usable`` refuses it and nothing is ever sent there: the
#: effect of this value is that an old settings file is answered with one plain
#: sentence instead of being sent somewhere he did not choose. A new settings
#: file has no provider in it at all (see config.DEFAULTS).
DEFAULT_PROVIDER = "github"

#: Services that no longer answer. A copy that still names one is told plainly,
#: once, rather than resting on a breaker for months.
RETIRED = {
    "github": ("GitHub Models was closed on 30 July 2026, so the model it was "
               "using has not been answering. Nothing was sent anywhere. Choose "
               "another provider with the model command, or carry on without one: "
               "everything on this computer still works."),
}
DEFAULT_TIMEOUT = 30
MODELS_TIMEOUT = 4

PROVIDERS = {
    "github": "GitHub Models, at " + GITHUB_BASE + ", which GitHub closed on 30 July 2026",
    "openrouter": "OpenRouter, at " + OPENROUTER_BASE + ", which carries Llama, Gemma and many others",
    "gemini": "Google Gemini, at " + GEMINI_BASE + ", Google's OpenAI-compatible address",
    "openai": "another address that speaks the OpenAI way, such as a company gateway",
    "anthropic": "Anthropic, at " + ANTHROPIC_BASE + ", which serves the Claude models",
    "cohere": "Cohere, at " + COHERE_BASE + ", which speaks the OpenAI way",
    "nvidia": "NVIDIA, at " + NVIDIA_BASE + ", which serves the Nemotron models",
    "ollama": "a model running on this computer",
    "openclaw": "OpenClaw's own gateway, on this computer",
    "openclaw-hosted": "OpenClaw at a provider that hosts it",
}

#: The name of each provider's own page, for the button that opens it. The
#: address itself lives in catalog.KEY_PAGES, so there is one list of them.
API_LABELS = {
    "github": "GitHub Models token page",
    "openrouter": "OpenRouter keys page",
    "gemini": "Google AI Studio key page",
    "openai": "OpenAI API keys page",
    "anthropic": "Anthropic console keys page",
    "cohere": "Cohere dashboard keys page",
    "nvidia": "NVIDIA build keys page",
    "ollama": "Ollama download page",
    "openclaw": "OpenClaw documentation",
    "openclaw-hosted": "your provider's keys page",
}


#: The Claude models worth naming, so the field is never empty for Anthropic.
ANTHROPIC_MODELS = ("claude-sonnet-4-5", "claude-opus-4-1", "claude-haiku-4-5")


def api_page(provider: str):
    """The label and address of the page where that provider's key is made."""
    from .catalog import KEY_PAGES

    name = (provider or "").strip().lower()
    if name not in KEY_PAGES:
        name = DEFAULT_PROVIDER
    return API_LABELS.get(name, name + " page"), KEY_PAGES[name][0]


#: One example model per provider, so the person has something to type.
EXAMPLES = {
    "github": "openai/gpt-4o-mini",
    "openrouter": "meta-llama/llama-3.1-70b-instruct",
    "gemini": "gemini-flash-latest",
    "openai": "YOUR_MODEL",
    "anthropic": "claude-sonnet-4-5",
    "cohere": "command-a-03-2025",
    "nvidia": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "ollama": "llama3.2",
    "openclaw": "openclaw",
    "openclaw-hosted": "openclaw",
}

#: Other model names people ask for by name, and where they can be had.
NAMED_MODELS = {
    "llama": "Meta's Llama, through OpenRouter or Ollama",
    "gemma": "Google's Gemma, through OpenRouter, GitHub Models or Ollama",
    "meta": "Meta's models are Llama; they are reached through OpenRouter or Ollama",
}

SETUP = {
    "openclaw": (
        "Install the openclaw program from https://docs.openclaw.ai, start its gateway "
        "with: openclaw gateway start, then copy its token and: settings set openclo_token "
        "YOUR_TOKEN. It runs on this computer, and there is no key to buy."
    ),
    "openclaw-hosted": (
        "Set the address of the provider that hosts OpenClaw with: settings set "
        "openclaw_hosted_url https://your-provider/v1, then its key with: settings set "
        "openclaw_hosted_key YOUR_KEY. The model runs at that provider."
    ),
    "cohere": (
        "Set a Cohere key with: settings set ai_key YOUR_KEY, then choose a model "
        "with: settings set ai_model command-a-03-2025. Keys are made at "
        "https://dashboard.cohere.com/api-keys, and the model runs at Cohere."
    ),
    "nvidia": (
        "Set an NVIDIA key with: settings set ai_key YOUR_KEY, then choose a model "
        "with: settings set ai_model nvidia/nemotron-3.5-lightning-30b-a3b. Keys are "
        "made at https://build.nvidia.com, and the model runs at NVIDIA."
    ),
    "github": (
        "GitHub Models was closed on 30 July 2026, so this route no longer answers. "
        "Nothing is sent to it. Choose another provider with the model command."
    ),
    "openrouter": (
        "Make a key at https://openrouter.ai/keys, then: settings set ai_key YOUR_KEY, "
        "then a model such as: settings set ai_model meta-llama/llama-3.1-70b-instruct. "
        "OpenRouter also carries Google's Gemma, for example google/gemma-4-31b-it:free, "
        "which costs nothing."
    ),
    "gemini": (
        "Make a key at https://aistudio.google.com/apikey, then: settings set ai_key YOUR_KEY, "
        "then a model such as: settings set ai_model gemini-flash-latest, which Google keeps on its "
        "newest fast model, or one of the models the catalog lists."
    ),
    "openai": (
        "Set the address with: settings set ai_base_url https://your-address/v1, "
        "then the key with: settings set ai_key YOUR_KEY, then the model with: "
        "settings set ai_model YOUR_MODEL."
    ),
    "anthropic": (
        "Make a key at https://console.anthropic.com/settings/keys, then: settings set ai_key YOUR_KEY, "
        "then a model such as: settings set ai_model claude-sonnet-4-5. The settings screen has a "
        "button that opens that page for you."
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
    """The provider he chose, or nothing when he has chosen none.

    This answers "who did he pick", not "who will answer": a provider that has
    been closed still has its name here, so the app can tell him which one it
    was. Whether anything may be sent to it is a separate question, asked by
    ``usable``.
    """
    name = str(config.get("ai_provider") or DEFAULT_PROVIDER).strip().lower()
    return name if name in PROVIDERS else DEFAULT_PROVIDER


def retired_of(config) -> str:
    """The plain sentence to say about a retired provider, or nothing."""
    name = str(config.get("ai_provider") or "").strip().lower()
    return RETIRED.get(name, "")


def usable(config) -> bool:
    """Whether a model can be reached at all: a provider, a model and a key.

    Ollama is the exception: it needs no key, because it answers on this
    machine.
    """
    try:
        provider = provider_of(config)
        if not provider or provider in RETIRED:
            return False
        if not str(config.get("ai_model") or "").strip():
            return False
        if provider in ("ollama", "openclaw", "openclaw-hosted"):
            return True
        return bool(str(config.get("ai_key") or "").strip())
    except Exception:
        return False


def base_url_of(config) -> str:
    provider = provider_of(config)
    chosen = str(config.get("ai_base_url") or "").strip().rstrip("/")
    if provider == "github":
        return chosen or GITHUB_BASE
    if provider == "openrouter":
        return chosen or OPENROUTER_BASE
    if provider == "gemini":
        return chosen or GEMINI_BASE
    if provider == "anthropic":
        return chosen or ANTHROPIC_BASE
    if provider == "cohere":
        return chosen or COHERE_BASE
    if provider == "nvidia":
        return chosen or NVIDIA_BASE
    if provider == "ollama":
        return chosen or OLLAMA_BASE
    return chosen


def _request(url: str, payload: Optional[Dict[str, Any]] = None, timeout: float = DEFAULT_TIMEOUT,
             key: str = "", extra_headers: Optional[Dict[str, str]] = None) -> Any:
    data = None
    headers = {"Accept": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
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
            # A provider sometimes echoes the request back, key and all, so the
            # text is scrubbed before it is shown or written down.
            message += ": " + freefall_redact.redact(detail, [key] if key else [])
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


def _anthropic_answer(messages: List[Dict[str, Any]], config, wait: float) -> str:
    """Anthropic speaks its own dialect, so it gets its own call."""
    provider = provider_of(config)
    if not provider or provider in RETIRED:
        said = retired_of(config) or ("no model provider is chosen, so nothing was "
                                      "sent anywhere. Everything on this computer "
                                      "still works.")
        raise AIError(said)
    model = str(config.get("ai_model") or "").strip()
    key = str(config.get("ai_key") or "").strip()
    if not model:
        raise AIError("no model is chosen yet")
    if not key:
        raise AIError("no key is set for anthropic")
    system = "\n".join(str(item.get("content") or "") for item in messages
                       if item.get("role") == "system")
    convo = [
        {"role": ("assistant" if item.get("role") == "assistant" else "user"),
         "content": str(item.get("content") or "")}
        for item in messages if item.get("role") in ("user", "assistant")
    ]
    if not convo:
        raise AIError("there was no question to ask")
    payload: Dict[str, Any] = {"model": model, "max_tokens": 1024, "messages": convo}
    if system:
        payload["system"] = system
    data = _request(
        base_url_of(config) + "/messages", payload, wait, "",
        extra_headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
    )
    parts: List[str] = []
    blocks = data.get("content") if isinstance(data, dict) else None
    if isinstance(blocks, list):
        for block in blocks:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text") or ""))
    answer = "".join(parts).strip()
    if not answer:
        raise AIError("the model answered with nothing")
    return answer


#: What the model is told it is, in front of every question. Without this the
#: model invents a name of its own - "Jarvis" was the one it chose - and a person
#: who sets a name in the settings hears a different one back. The name is the
#: app's own name unless he has given it another.
def persona(config) -> str:
    """The one line that tells the model what it is and what it is called."""
    name = ""
    try:
        from . import roles

        name = roles.name_of(config)
    except Exception:
        name = ""
    name = (name or "").strip()
    if not name:
        return ""
    return ("You are " + name + ", the assistant inside the All-in-One Assistant Pro "
            "app on this computer. If you are asked what you are called, answer with "
            "exactly that name and nothing else. Never invent a different name for "
            "yourself.")


def _app_notes_block(config) -> str:
    """The person's notes for the app in front, as prompt text, or "".

    A note is their own words for one app and nothing else. It is added to the
    question as context, and it can never change the safety rules: the gate does
    not read it, and the block says so.
    """
    try:
        from . import perapp

        block = perapp.block(config)
    except Exception:
        return ""
    return ("\n\n" + block) if block else ""


def ask(question: str, config, timeout: Optional[float] = None) -> str:
    """One question, one answer."""
    question = (question or "").strip()
    if not question:
        raise AIError("there was no question to ask")
    notes = _app_notes_block(config).strip()
    if notes:
        question = notes + "\n\n" + question
    provider = provider_of(config)
    if provider in ("openclaw", "openclaw-hosted"):
        from . import openclo

        wait = float(timeout if timeout is not None else config.get("ai_timeout")
                     or DEFAULT_TIMEOUT)
        try:
            if provider == "openclaw":
                return openclo.ask(question, config, wait)
            return openclo.hosted_ask(question, config, wait)
        except openclo.OpenClawError as exc:
            raise AIError(str(exc)) from None
    if not provider or provider in RETIRED:
        said = retired_of(config) or ("no model provider is chosen, so nothing was "
                                      "sent anywhere. Everything on this computer "
                                      "still works.")
        raise AIError(said)
    model = str(config.get("ai_model") or "").strip()
    key = str(config.get("ai_key") or "").strip()
    if not model:
        raise AIError("no model is chosen yet")
    if provider != "ollama" and not key:
        raise AIError("no key is set for " + provider)
    wait = float(timeout if timeout is not None else config.get("ai_timeout") or DEFAULT_TIMEOUT)

    who = persona(config)
    if provider == "anthropic":
        messages = ([{"role": "system", "content": who}] if who else []) + \
                   [{"role": "user", "content": question}]
        return _anthropic_answer(messages, config, wait)
    if provider == "ollama":
        payload = {"model": model, "prompt": question, "stream": False}
        if who:
            payload["system"] = who
        data = _request(base_url_of(config) + "/api/generate", payload, wait)
    else:
        messages = ([{"role": "system", "content": who}] if who else []) + \
                   [{"role": "user", "content": question}]
        payload = {"model": model, "messages": messages}
        data = _request(base_url_of(config) + "/chat/completions", payload, wait, key)
    answer = _answer_from(data)
    if not answer:
        raise AIError("the model answered with nothing")
    return answer


def _message_of(data: Any) -> Dict[str, Any]:
    """The assistant's message out of an OpenAI-compatible answer."""
    if not isinstance(data, dict):
        raise AIError("the answer could not be read")
    choices = data.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        raise AIError("the answer had no choices in it")
    message = choices[0].get("message")
    if not isinstance(message, dict):
        raise AIError("the answer had no message in it")
    return message


def _chat_request(messages: List[Dict[str, Any]], config, wait: float,
                  tools: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    provider = provider_of(config)
    if not provider or provider in RETIRED:
        said = retired_of(config) or ("no model provider is chosen, so nothing was "
                                      "sent anywhere. Everything on this computer "
                                      "still works.")
        raise AIError(said)
    model = str(config.get("ai_model") or "").strip()
    key = str(config.get("ai_key") or "").strip()
    if not model:
        raise AIError("no model is chosen yet")
    if provider_of(config) != "ollama" and not key:
        raise AIError("no key is set for " + provider_of(config))
    payload: Dict[str, Any] = {"model": model, "messages": messages}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    return _request(base_url_of(config) + "/chat/completions", payload, wait, key)


def ask_with_tools(question: str, config, runner, timeout: Optional[float] = None,
                   rounds: int = 4):
    """Ask, letting the model call the few safe functions it is given.

    ``runner(name, arguments)`` returns ``(worked, words)``. Returns the answer
    and the list of ``(tool, words, worked)`` that were run on the way. Only the
    names in ``assistant.modeltools`` can be run; anything else is refused there.
    """
    from . import modeltools

    question = (question or "").strip()
    if not question:
        raise AIError("there was no question to ask")
    if provider_of(config) in ("ollama", "anthropic", "openclaw", "openclaw-hosted"):
        # These speak their own dialect or live at their own address, so the
        # question goes through ask(). Treating OpenClaw like a plain
        # OpenAI-compatible address sent the question to an empty address.
        return ask(question, config, timeout), []
    wait = float(timeout if timeout is not None else config.get("ai_timeout") or DEFAULT_TIMEOUT)
    role_line = ""
    try:
        from . import roles

        role_line = roles.role_prompt(config) + " "
    except Exception:
        role_line = ""
    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": persona(config) + " " + role_line
         + modeltools.SYSTEM + _app_notes_block(config)},
        {"role": "user", "content": question},
    ]
    actions = []
    for _round in range(max(1, int(rounds))):
        data = _chat_request(messages, config, wait, modeltools.SCHEMAS)
        message = _message_of(data)
        calls = message.get("tool_calls") or []
        if not calls:
            answer = str(message.get("content") or "").strip()
            if not answer:
                raise AIError("the model answered with nothing")
            return answer, actions
        messages.append({
            "role": "assistant",
            "content": message.get("content") or "",
            "tool_calls": calls,
        })
        for call in calls:
            function = (call or {}).get("function") or {}
            name = str(function.get("name") or "")
            raw = function.get("arguments")
            if isinstance(raw, str):
                try:
                    arguments = json.loads(raw or "{}")
                except ValueError:
                    arguments = {}
            else:
                arguments = raw or {}
            if not isinstance(arguments, dict):
                arguments = {}
            worked, words = runner(name, arguments)
            actions.append((name, words, bool(worked)))
            messages.append({
                "role": "tool",
                "tool_call_id": str((call or {}).get("id") or name),
                "content": words,
            })
    raise AIError("the model kept asking to run commands and never gave an answer")


def _openclaw_task(messages: List[Dict[str, str]]) -> str:
    """The conversation as one task, for a gateway that takes a single prompt."""
    lines = []
    for item in messages:
        role = str(item.get("role") or "")
        content = str(item.get("content") or "").strip()
        if not content or role not in ("user", "assistant"):
            continue
        lines.append(("You: " if role == "user" else "Assistant: ") + content)
    return "\n".join(lines).strip()


def chat(messages: List[Dict[str, str]], config, timeout: Optional[float] = None) -> str:
    """One turn of a conversation: the whole history goes, one reply comes back."""
    if not messages:
        raise AIError("there was nothing to send")
    provider = provider_of(config)
    model = str(config.get("ai_model") or "").strip()
    key = str(config.get("ai_key") or "").strip()
    wait = float(timeout if timeout is not None else config.get("ai_timeout") or DEFAULT_TIMEOUT)
    if provider in ("openclaw", "openclaw-hosted"):
        # OpenClaw has its own address and its own token, so it never goes to
        # the plain chat address, which would be empty for this provider.
        from . import openclo

        task = _openclaw_task(messages)
        try:
            if provider == "openclaw":
                return openclo.ask(task, config, wait)
            return openclo.hosted_ask(task, config, wait)
        except openclo.OpenClawError as exc:
            raise AIError(str(exc)) from None
    if not model:
        raise AIError("no model is chosen yet")
    if provider != "ollama" and not key:
        raise AIError("no key is set for " + provider)

    if provider == "anthropic":
        return _anthropic_answer(messages, config, wait)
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
    if provider_of(config) == "anthropic":
        return list(ANTHROPIC_MODELS)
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
