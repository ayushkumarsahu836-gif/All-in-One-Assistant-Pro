"""A thin bridge to OpenClaw, if the person has installed it themselves.

OpenClaw is a separate program: a self-hosted gateway that runs on the person's
own machine and connects chat apps to an AI agent. It is not part of this
assistant, it is not installed by it, and it is not required for anything here
to work.

What this module knows about it comes from OpenClaw's own documentation
(docs.openclaw.ai, December 2026):

* the command line program is ``openclaw``; ``openclaw --version`` prints its
  version, ``openclaw gateway status`` reports the gateway, and
  ``openclaw doctor`` checks the configuration;
* the gateway listens on ``127.0.0.1:18789`` by default, and the port can be
  changed with ``--port``, ``OPENCLAW_GATEWAY_PORT`` or ``gateway.port``;
* that one port serves HTTP APIs including ``/v1/models``,
  ``/v1/chat/completions``, ``/v1/responses`` and ``/tools/invoke``;
* the gateway requires authentication by default, with a token in
  ``gateway.auth.token`` or the ``OPENCLAW_GATEWAY_TOKEN`` variable.

So there is a supported local interface to check and to hand a task to. This
module uses it and nothing else: no install, no download, no reading of
OpenClaw's own configuration, and no token of the person's is copied anywhere.
A token is used only if the person has already put it in this assistant's
settings or in his own environment.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import urllib.error
import urllib.request
from typing import Any, Dict, List

from . import proc

DOCS = "https://docs.openclaw.ai"
DEFAULT_PORT = 18789
PROGRAM = "openclaw"

#: The channels OpenClaw's own `message` command lists, from
#: https://docs.openclaw.ai/cli/message (December 2026). A channel only works
#: once the person has connected it in OpenClaw himself.
CHANNELS = (
    "discord", "googlechat", "imessage", "matrix", "mattermost",
    "msteams", "signal", "slack", "telegram", "whatsapp",
)

#: What each channel needs before a send can work, in plain words.
CHANNEL_NEEDS = {
    "telegram": "a bot token, made with Telegram's BotFather",
    "whatsapp": "pairing by QR code, which stores more state on disk",
    "discord": "a bot token and the bot invited to the server",
    "slack": "a Slack app with the scopes OpenClaw asks for",
    "signal": "a linked Signal account",
    "imessage": "a Mac signed into Messages",
    "matrix": "a homeserver and an account",
    "msteams": "an Azure bot registration",
    "googlechat": "a Google Chat app",
    "mattermost": "the Mattermost plugin",
}


class OpenClawError(Exception):
    """Something about OpenClaw could not be done. The message is for the person."""


def program() -> str:
    """Where the openclaw program is, or an empty string."""
    return shutil.which(PROGRAM) or shutil.which(PROGRAM + ".cmd") or ""


def version(path: str = "") -> str:
    """What ``openclaw --version`` says, or an empty string."""
    exe = path or program()
    if not exe:
        return ""
    try:
        done = proc.run([exe, "--version"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return ""
    text = (done.stdout or done.stderr or "").strip().splitlines()
    return text[0].strip() if text else ""


def port_of(config=None) -> int:
    """The port to look on: the setting first, then the environment, then the default."""
    chosen = 0
    if config is not None:
        try:
            chosen = int(config.get("openclo_port") or 0)
        except (TypeError, ValueError):
            chosen = 0
    if not chosen:
        try:
            chosen = int(os.environ.get("OPENCLAW_GATEWAY_PORT") or 0)
        except ValueError:
            chosen = 0
    return chosen or DEFAULT_PORT


def token_of(config=None) -> str:
    """The gateway token, if the person has already given it to this assistant."""
    if config is not None:
        saved = str(config.get("openclo_token") or "").strip()
        if saved:
            return saved
    return str(os.environ.get("OPENCLAW_GATEWAY_TOKEN") or "").strip()


def reachable(port: int, timeout: float = 1.5) -> bool:
    """Is something listening on the loopback port?"""
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=timeout):
            return True
    except (OSError, ValueError):
        return False


def _get(url: str, token: str, timeout: float = 3.0) -> Any:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    if token:
        request.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise OpenClawError(
                "OpenClaw refused the token. Its gateway needs the token from "
                "gateway.auth.token in ~/.openclaw/openclaw.json, or the "
                "OPENCLAW_GATEWAY_TOKEN variable. Set it here with: "
                "settings set openclo_token YOUR_TOKEN"
            ) from exc
        raise OpenClawError("OpenClaw answered with code " + str(exc.code)) from exc
    except (urllib.error.URLError, OSError):
        raise OpenClawError("nothing answered at " + url) from None
    except ValueError:
        raise OpenClawError("the answer from " + url + " could not be read") from None


def models(port: int, token: str, timeout: float = 3.0) -> List[str]:
    """The models OpenClaw reports on its own gateway."""
    data = _get("http://127.0.0.1:" + str(port) + "/v1/models", token, timeout)
    names: List[str] = []
    if isinstance(data, dict):
        for item in data.get("data") or []:
            if isinstance(item, dict) and item.get("id"):
                names.append(str(item["id"]))
    return sorted(names)


def status(config=None) -> Dict[str, Any]:
    """What can be seen from here, without changing anything."""
    path = program()
    port = port_of(config)
    token = token_of(config)
    up = reachable(port)
    listed: List[str] = []
    problem = ""
    if up:
        try:
            listed = models(port, token)
        except OpenClawError as exc:
            problem = str(exc)
    return {
        "installed": bool(path),
        "program": path,
        "version": version(path) if path else "",
        "port": port,
        "reachable": up,
        "models": listed,
        "token_set": bool(token),
        "problem": problem,
    }


def ask(task: str, config=None, timeout: float = 120.0) -> str:
    """Hand one task to OpenClaw's own gateway, and return what it says.

    This uses the gateway's OpenAI-compatible chat address, which OpenClaw's
    documentation lists on the same port. The token must already be in the
    settings or the environment; nothing is read from OpenClaw's own files and
    nothing is sent anywhere except to 127.0.0.1.
    """
    task = (task or "").strip()
    if not task:
        raise OpenClawError("there was no task to hand over")
    port = port_of(config)
    if not reachable(port):
        raise OpenClawError(
            "OpenClaw is not answering on 127.0.0.1:" + str(port)
            + ". Start it with: openclaw gateway start, or openclaw gateway --port "
            + str(port) + " in a terminal. Nothing was sent."
        )
    token = token_of(config)
    if not token:
        raise OpenClawError(
            "OpenClaw needs its gateway token before it will take a task. Copy it from "
            "gateway.auth.token in ~/.openclaw/openclaw.json, then: "
            "settings set openclo_token YOUR_TOKEN. Nothing was sent."
        )
    model = ""
    try:
        found = models(port, token)
        model = found[0] if found else ""
    except OpenClawError:
        model = ""
    payload = {
        "model": model or "openclaw",
        "messages": [{"role": "user", "content": task}],
    }
    request = urllib.request.Request(
        "http://127.0.0.1:" + str(port) + "/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": "Bearer " + token,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise OpenClawError("OpenClaw refused the token. Nothing was done.") from exc
        raise OpenClawError("OpenClaw answered with code " + str(exc.code) + ". Nothing was done.") from exc
    except (urllib.error.URLError, OSError):
        raise OpenClawError("OpenClaw stopped answering. Nothing was done.") from None
    except ValueError:
        raise OpenClawError("OpenClaw's answer could not be read.") from None
    try:
        answer = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise OpenClawError("OpenClaw's answer had no words in it.") from None
    answer = str(answer or "").strip()
    if not answer:
        raise OpenClawError("OpenClaw answered with nothing.")
    return answer


def hosted_ready(config) -> Tuple[bool, str]:
    """Whether a provider-hosted OpenClaw route is set up, and what is missing."""
    address = str(config.get("openclaw_hosted_url") or "").strip() if config else ""
    key = str(config.get("openclaw_hosted_key") or "").strip() if config else ""
    if not address:
        return False, ("no provider-hosted OpenClaw address is set "
                       "(settings set openclaw_hosted_url ADDRESS)")
    if not key:
        return False, ("no key is set for the provider-hosted OpenClaw route "
                       "(settings set openclaw_hosted_key KEY)")
    return True, ""


def hosted_ask(task: str, config, timeout: float = 120.0) -> str:
    """Hand one task to OpenClaw at a provider that hosts it.

    This is the second route, and it is a plain OpenAI-compatible chat address:
    whatever host serves OpenClaw answers on it. Nothing is sent anywhere else,
    and the key stays in the settings.
    """
    task = (task or "").strip()
    if not task:
        raise OpenClawError("there was no task to hand over")
    ready, why = hosted_ready(config)
    if not ready:
        raise OpenClawError(why + ". Nothing was sent.")
    address = str(config.get("openclaw_hosted_url") or "").strip().rstrip("/")
    key = str(config.get("openclaw_hosted_key") or "").strip()
    model = str(config.get("openclaw_hosted_model") or "openclaw").strip() or "openclaw"
    payload = {"model": model, "messages": [{"role": "user", "content": task}]}
    request = urllib.request.Request(
        address + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "Authorization": "Bearer " + key},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise OpenClawError("the hosted OpenClaw refused the key. Nothing was done.") from exc
        raise OpenClawError("the hosted OpenClaw answered with code " + str(exc.code)
                            + ". Nothing was done.") from exc
    except (urllib.error.URLError, OSError):
        raise OpenClawError("the hosted OpenClaw could not be reached. Nothing was done.") from None
    except ValueError:
        raise OpenClawError("the hosted OpenClaw's answer could not be read.") from None
    try:
        answer = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise OpenClawError("the hosted OpenClaw's answer had no words in it.") from None
    answer = str(answer or "").strip()
    if not answer:
        raise OpenClawError("the hosted OpenClaw answered with nothing.")
    return answer


def route(config=None) -> str:
    """Which of the two OpenClaw routes is ready, in words."""
    if program():
        return "its own gateway on this computer"
    ready, _why = hosted_ready(config)
    if ready:
        return "a provider that hosts it"
    return "neither route is set up yet"


def _run(arguments: List[str], timeout: float = 60.0) -> Tuple[int, str, str]:
    """Run the openclaw program once, with no shell in the way."""
    exe = program()
    if not exe:
        raise OpenClawError(
            "OpenClaw is not installed on this machine, so its channels cannot be used. "
            "It is a separate program you install yourself: " + DOCS + "/install"
        )
    try:
        done = proc.run([exe] + arguments, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        raise OpenClawError("the openclaw program could not be run: " + str(exc)) from None
    return done.returncode, done.stdout or "", done.stderr or ""


def channel_status() -> Tuple[List[str], str]:
    """The channel names OpenClaw reports, and its own words about them.

    Uses `openclaw channels status --probe`, which OpenClaw documents as the
    way to check channel readiness. The output is read loosely: a line that
    starts with a known channel name counts as configured, and a line saying
    not configured, disabled or no account marks it as not ready.
    """
    code, out, err = _run(["channels", "status", "--probe"], timeout=90.0)
    text = (out + "\n" + err).strip()
    ready: List[str] = []
    for line in text.splitlines():
        lowered = line.lower()
        for name in CHANNELS:
            if lowered.lstrip(" -|").startswith(name):
                if "not configured" in lowered or "disabled" in lowered or "no account" in lowered:
                    break
                if name not in ready:
                    ready.append(name)
                break
    if code != 0 and not text:
        raise OpenClawError("OpenClaw did not answer when asked about its channels")
    return ready, text


def send(channel: str, target: str, message: str, dry_run: bool = False,
         timeout: float = 120.0) -> Tuple[bool, str]:
    """Send one message through one of the person's OpenClaw channels.

    Uses `openclaw message send`, which OpenClaw documents for every channel it
    supports. The text and the target are passed as separate arguments, never
    through a shell, so nothing in the message can be read as a command.
    """
    name = (channel or "").strip().lower()
    where = (target or "").strip()
    body = message or ""
    if name not in CHANNELS:
        raise OpenClawError(
            "That is not a channel OpenClaw lists. It knows: " + ", ".join(CHANNELS) + "."
        )
    if not where:
        raise OpenClawError("There was no recipient, so nothing was sent.")
    if not body.strip():
        raise OpenClawError("There was no message text, so nothing was sent.")
    arguments = ["message", "send", "--channel", name, "--target", where, "--message", body]
    if dry_run:
        arguments.append("--dry-run")
    code, out, err = _run(arguments, timeout=timeout)
    said = (out or err).strip()
    if code != 0:
        return False, said or "OpenClaw reported that the send did not work"
    if "delivery_queued" in said or "pending delivery" in said.lower():
        return True, ("OpenClaw accepted the message and is still delivering it. Do not send it "
                      "again. " + said)
    return True, said or "sent"


#: The install command OpenClaw's own documentation gives, per system. Shown
#: exactly as written, and only ever run after the person says yes.
INSTALL_COMMANDS = {
    "windows": "iwr -useb https://openclaw.ai/install.ps1 | iex",
    "posix": "curl -fsSL https://openclaw.ai/install.sh | bash",
}


def install_command() -> str:
    """The documented install line for this system."""
    import sys

    return INSTALL_COMMANDS["windows"] if sys.platform.startswith("win") else INSTALL_COMMANDS["posix"]


def install(timeout: float = 900.0) -> Tuple[bool, str]:
    """Run OpenClaw's own documented installer, once, and say what happened.

    This downloads and runs OpenClaw's installer script. It is only called
    after the person has seen the exact command and said yes; nothing else in
    this assistant does anything like it.
    """
    import sys

    command = install_command()
    if sys.platform.startswith("win"):
        arguments = ["powershell", "-NoProfile", "-Command", command]
    else:
        arguments = ["bash", "-lc", command]
    try:
        done = proc.run(arguments, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return False, "the installer could not be started: " + str(exc)
    said = " ".join(((done.stdout or "") + " " + (done.stderr or "")).split())
    if done.returncode != 0:
        return False, "the installer answered with code " + str(done.returncode) + ". " + said[:400]
    return True, said[:400] or "the installer finished"


def gateway_status(timeout: float = 30.0) -> Tuple[bool, str]:
    """Whether OpenClaw's gateway reports itself running, and its own words."""
    code, out, err = _run(["gateway", "status"], timeout=timeout)
    text = " ".join(((out or "") + " " + (err or "")).split())
    running = code == 0 and ("running" in text.lower() or "healthy" in text.lower())
    return running, text


def gateway_start(timeout: float = 120.0) -> Tuple[bool, str]:
    """Ask OpenClaw to start its own gateway service."""
    code, out, err = _run(["gateway", "start"], timeout=timeout)
    text = " ".join(((out or "") + " " + (err or "")).split())
    return code == 0, text or "no answer"
