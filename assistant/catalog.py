"""What the models are for, in one list.

Two kinds of model matter here, and they do different jobs:

* a generation model, which is asked questions and writes answers. It runs
  somewhere else, at the provider the person chose.
* a speech model, which reads the answers out loud. It runs on this computer.

Where a provider can list its models, the list comes from the provider. Where
it cannot, the names below come from the provider's documentation and the list
says so, so nobody mistakes a documented name for a live one.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import ai, speech

#: provider -> "remote" or "local". Nothing else runs on this machine.
WHERE = {
    "github": "remote",
    "openrouter": "remote",
    "gemini": "remote",
    "openai": "remote",
    "ollama": "local",
}

#: provider -> (the page a key comes from, what it costs, what runs where)
KEY_PAGES = {
    "github": ("https://github.com/settings/tokens", "free with a GitHub account, within its rate limits",
               "the model runs remotely, at GitHub Models"),
    "openrouter": ("https://openrouter.ai/keys", "pay as you go; some models have a free tier",
                   "the model runs remotely, at OpenRouter"),
    "gemini": ("https://aistudio.google.com/apikey", "a free tier, then pay as you go",
               "the model runs remotely, at Google"),
    "openai": ("whoever runs your gateway", "depends on that gateway",
               "the model runs wherever that gateway is"),
    "anthropic": ("https://console.anthropic.com/settings/keys", "pay as you go",
                  "the model runs remotely, at Anthropic"),
    "cohere": ("https://dashboard.cohere.com/api-keys", "a free trial, then pay as you go",
               "the model runs remotely, at Cohere"),
    "nvidia": ("https://build.nvidia.com", "a free tier with an NVIDIA account",
               "the model runs remotely, at NVIDIA"),
    "openclaw": ("https://docs.openclaw.ai", "free, and no key at all",
                 "OpenClaw's own gateway runs on this computer, on 127.0.0.1"),
    "openclaw-hosted": ("whoever hosts your OpenClaw endpoint", "depends on that provider",
                        "the model runs at that provider"),
    "ollama": ("https://ollama.com/download", "free, and no key at all",
               "the model runs on this computer, and needs enough memory for it"),
}

#: local option -> (what to install, memory, disk)
DEPENDENCIES = {
    "ollama": ("Ollama, from https://ollama.com/download", "2 to 40 GB depending on the model",
               "2 to 40 GB depending on the model"),
    "kokoro": ("the kokoro-onnx package plus its model files", "about 1 GB", "about 350 MB"),
    "piper": ("the Piper program plus one voice file", "about 300 MB", "about 60 MB per voice"),
    "coqui": ("the TTS package from Coqui", "about 2 GB", "about 1 GB per model"),
    "qwen-tts": ("nothing to install: a key from https://bailian.console.alibabacloud.com/, set as qwen_tts_key", "none here", "none"),
    "cosyvoice": ("the CosyVoice package from Alibaba and its model folder, which also needs PyTorch", "about 4 GB", "about 2 GB per model"),
    "bark": ("the bark package and its weights, which need PyTorch", "about 8 GB", "about 5 GB"),
    "melotts": ("the MeloTTS package and its weights, which need PyTorch", "about 3 GB", "about 1 GB"),
    "styletts2": ("the StyleTTS2 code and its weights in a folder of their own", "about 4 GB", "about 2 GB"),
    "parler": ("the parler-tts package, which fetches its model through transformers on first use", "about 6 GB", "about 3 GB"),
    "f5tts": ("the f5-tts package from https://github.com/SWivid/F5-TTS, which also needs PyTorch and its weights",
              "about 4 GB", "about 2 GB per model"),
    "chatterbox": ("the chatterbox-tts package, which brings PyTorch, and about 3.2 GB of weights it fetches on first use",
                   "about 2 to 4 GB while it speaks", "about 3.2 GB of weights, and about 1.5 GB for PyTorch"),
    "chatterbox-api": ("nothing to install: a key from https://fal.ai/dashboard/keys, set as chatterbox_api_key",
                       "none here", "none: 0.025 dollars per 1000 characters"),
    "pyttsx3": ("the pyttsx3 package", "under 100 MB", "under 10 MB"),
    "espeak-ng": ("the espeak-ng package from your system", "under 100 MB", "about 20 MB"),
    "espeak": ("the espeak package from your system", "under 100 MB", "about 15 MB"),
    "festival": ("the festival package from your system", "about 200 MB", "about 100 MB"),
    "flite": ("the flite package from your system", "under 100 MB", "about 30 MB"),
    "mimic3": ("mimic3, from Mycroft", "about 500 MB", "about 200 MB per voice"),
    "pico2wave": ("the libttspico-utils package from your system", "under 50 MB", "about 10 MB"),
    "spd-say": ("speech-dispatcher, usually already there on a Linux desktop", "under 100 MB", "under 50 MB"),
    "say": ("nothing: it is part of macOS", "none", "none"),
    "windows-sapi": ("nothing beyond Windows and pywin32 for the fastest path", "none", "none"),
    "windows-powershell": ("nothing: it is part of Windows", "none", "none"),
}

#: provider -> the names confirmed from that provider or the model's own page,
#: with one line about each. Anything not confirmed today is left out rather
#: than repeated from memory; the provider's own list appears when it answers.
DOCUMENTED = {
    "github": [],
    "openrouter": [
        ("openrouter/free", "OpenRouter's own router, which sends the question to a free model"),
        ("z-ai/glm-5.3:free", "Z.ai's GLM 5.3, free, 1M token context"),
        ("nvidia/nemotron-3.5-lightning:free", "NVIDIA's Nemotron 3.5 Lightning, free, 1M token context"),
        ("google/gemma-4-31b-it:free", "Google's Gemma 4 31B, free, 262k token context"),
        ("google/gemma-4-26b-a4b-it:free", "Google's Gemma 4 mixture of experts, free"),
        ("liquid/lfm-3-1.7b:free", "Liquid AI's LFM3 1.7B, free and small, 262k token context"),
        ("meta/muse-glimmer-1.5",
         "Meta's Muse Glimmer 1.5, a 30B dense multimodal model built for agentic work on one machine"),
    ],
    "gemini": [
        ("gemini-3.5-flash-lite", "small and fast, and it answers on a free-tier key"),
        ("gemini-flash-latest", "Google keeps this on its newest fast model; it answers on a "
                                "free-tier key, and when Google is busy it answers 503 instead"),
        ("gemini-4-carbon", "Google's strongest reasoning model, 1M token context; a free-tier "
                            "key is refused with a quota error"),
        ("gemini-4-neon", "frontier-level and fast, 1M token context; a free-tier key is "
                          "refused with a quota error"),
        ("gemini-helium", "smaller and faster, for high volume; it answered on a free-tier key "
                          "in our own run, and Google answers 503 when it is busy"),
    ],
    "openai": [
        ("YOUR_MODEL", "whatever the gateway offers; ask whoever runs it"),
    ],
    "cohere": [
        ("command-a-03-2025", "Cohere's newest general model, documented by Cohere"),
        ("command-r-plus-08-2024", "a long-document model, documented by Cohere"),
        ("command-r-08-2024", "the smaller long-document model, documented by Cohere"),
    ],
    "nvidia": [
        ("nvidia/nemotron-3.5-lightning-30b-a3b",
         "NVIDIA's Nemotron 3.5 Lightning, 30B, the quick one; checked against NVIDIA's "
         "own live list"),
        ("nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
         "Nemotron 3 Nano, small and reasoning, served by NVIDIA"),
        ("nvidia/nemotron-3-ultra-550b-a55b",
         "Nemotron 3 Ultra, the largest NVIDIA serves; slow, and the most expensive"),
    ],
    "ollama": [
        ("llama3.2:1b", "the smallest Llama, about 1 GB, documented by Ollama"),
        ("qwen2.5:0.5b", "the smallest Qwen, about 400 MB, documented by Ollama"),
        ("gemma2:2b", "a small Gemma, about 2 GB, documented by Ollama"),
        ("gemma4:12b", "Google's Gemma 4, 12B, the size most laptops can run"),
        ("gemma4:26b-a4b", "Gemma 4 mixture of experts, 26B total with 4B active"),
    ],
}

#: provider -> a line for when no name could be confirmed today.
NO_CONFIRMED_NAMES = {
    "github": "No GitHub Models name was confirmed today, so none is listed here. "
              "The provider's own list appears above as soon as it answers; type model to see "
              "whether the chosen name is live.",
}

#: Providers that publish their model list without a key, and where. A name in
#: this assistant's list that the provider has retired is the one thing that
#: turns into "the provider has no such model" on his screen, so these lists are
#: checked against the provider rather than trusted.
PUBLIC_MODEL_LISTS = {
    "nvidia": "https://integrate.api.nvidia.com/v1/models",
    "openrouter": "https://openrouter.ai/api/v1/models",
}


def _live_names(url: str, timeout: float, fetch=None) -> List[str]:
    data = (fetch or (lambda address, wait: ai._request(address, None, wait, "")))(url, timeout)
    names: List[str] = []
    if isinstance(data, dict):
        for item in data.get("data") or []:
            if isinstance(item, dict) and item.get("id"):
                names.append(str(item["id"]))
    return names


def stale_models(timeout: float = 4.0, fetch=None,
                 live: Optional[dict] = None) -> Tuple[List[str], List[Tuple[str, List[str]]]]:
    """Which names in this assistant's list the provider no longer has.

    Returns two things: the providers that were actually compared just now, and
    one (provider, missing names) pair for each where something has gone. A
    provider that could not be reached is not compared at all - not knowing is
    not the same as knowing it is wrong - which is why the first list is
    returned rather than folded into the second.

    ``live`` and ``fetch`` are for the tests, so no test needs the network.
    """
    checked: List[str] = []
    stale: List[Tuple[str, List[str]]] = []
    for provider, url in PUBLIC_MODEL_LISTS.items():
        wanted = [str(name) for name, _line in DOCUMENTED.get(provider, [])]
        if not wanted:
            continue
        if live is not None:
            have = set(live.get(provider, []))
        else:
            try:
                have = set(_live_names(url, timeout, fetch))
            except Exception:
                continue
        if not have:
            continue
        checked.append(provider)
        missing = [name for name in wanted if name not in have]
        if missing:
            stale.append((provider, missing))
    return checked, stale

#: Where a name and a size came from, so the line can be checked.
SOURCES = {
    "meta/muse-glimmer-1.5": "https://research.meta.ai/blog/muse-glimmer-1-5 and OpenRouter's own model list",
    "gemma4:12b": "https://ollama.com/library/gemma4/tags",
    "gemma4:26b-a4b": "https://ollama.com/library/gemma4/tags",
    "gemini-4-carbon": "https://ai.google.dev/gemini-api/docs/models",
    "nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-2GB": "https://huggingface.co/nvidia",
    "gemini-4-neon": "https://ai.google.dev/gemini-api/docs/models",
    "gemini-helium": "https://ai.google.dev/gemini-api/docs/models",
}

#: Model family -> (what it needs to run on this machine, whether it fits).
LOCAL_NEEDS = {
    "muse-glimmer": ("about 32 GB of memory on a Mac, or a PC with one RTX 4090", False),
    "gemma4:12b": ("the memory need of a 12B model is not listed", None),
    "gemma4:26b-a4b": ("the memory need of a 26B model is not listed", None),
    "gemma-4-e2b": ("2.3B effective parameters", None),
    "gemma-4-e4b": ("4.5B effective parameters", None),
    "gemma-4-12b": ("11.95B dense", None),
    "gemma-4-31b": ("31B dense", None),
    "gemma-4-26b": ("26B total with 4B active", None),
    "YOUR_MODEL": ("whatever that gateway needs", True),
}

#: NVIDIA's Nemotron 3.5 family, open weights, by the names on their cards.
NVIDIA_OPEN = [
    ("nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16",
     "Nemotron 3.5 Lightning, a 30B mixture of experts with 3B active, for always-on agent work",
     "about 30B of weights, so a workstation rather than a small laptop"),
    ("nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16",
     "Nemotron 3.5 Super, a 120B mixture of experts with 12B active, multimodal",
     "about 120B of weights, so a server rather than a laptop"),
    ("nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB",
     "Nemotron 3.5 Bolt E4B, the small one, sized for about 4 GB",
     "about 4 GB, which a normal laptop can hold"),
    ("nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-2GB",
     "Nemotron 3.5 Bolt E2B, the smallest, sized for about 2 GB",
     "about 2 GB, which a small laptop can hold"),
]

#: The Gemma 4 variants, with the names their own model cards use.
GEMMA4 = [
    ("google/gemma-4-E2B-it", "Gemma 4 E2B, 2.3B effective parameters, audio and image input"),
    ("google/gemma-4-E4B-it", "Gemma 4 E4B, 4.5B effective parameters, audio and image input"),
    ("google/gemma-4-26B-A4B-it", "Gemma 4 26B A4B, mixture of experts, 4B active"),
    ("google/gemma-4-31B-it", "Gemma 4 31B, the largest of the family"),
]


#: model (a lowercase piece of its name) -> what it needs, in plain words.
#: memory, disk, accelerator, where it runs, and the provider when it is remote.
REQUIREMENTS = {
    "nemotron-3.5-bolt-e2b": ("about 3 GB", "about 2 GB", "no GPU or NPU needed",
                              "local", ""),
    "nemotron-3.5-bolt-e4b": ("about 6 GB", "about 4 GB", "no GPU or NPU needed",
                              "local", ""),
    "nemotron-3.5-lightning": ("tens of GB", "about 60 GB", "a workstation GPU",
                               "remote", "a provider that serves NVIDIA's open weights"),
    "lfm3:1.7b": ("about 2 GB", "about 1.7 GB", "no GPU or NPU needed", "local or remote",
                  "OpenRouter, free"),
    "glm-5.3": ("about 60 GB", "about 60 GB", "several GPUs", "remote", "OpenRouter, free"),
    "gemma4:31b": ("about 24 GB", "about 20 GB", "a GPU helps a lot", "remote or local",
                   "OpenRouter, free"),
    "nemotron-3.5-super": ("a server's worth", "about 240 GB", "several server GPUs",
                           "remote", "a provider that serves NVIDIA's open weights"),
    "muse-glimmer": ("about 32 GB", "about 20 GB", "one RTX 4090, or a Mac with 32 GB",
                     "remote or local", "OpenRouter serves it; it also runs locally on that hardware"),
    "llama3.2:1b": ("about 2 GB", "about 1.3 GB", "no GPU or NPU needed", "local", ""),
    "llama3.2": ("about 4 GB", "about 2 GB", "no GPU or NPU needed", "local", ""),
    "gemma4:12b": ("about 8 GB", "about 8 GB", "no GPU needed, one helps", "local", ""),
    "gemma4:26b-a4b": ("about 16 GB", "about 16 GB", "no GPU needed, one helps",
                       "local", ""),
    "gemma-4-e2b": ("about 4 GB", "about 3 GB", "no GPU or NPU needed", "local", ""),
    "gemma-4-e4b": ("about 7 GB", "about 5 GB", "no GPU or NPU needed", "local", ""),
    "gemma-4-26b": ("about 18 GB", "about 16 GB", "a GPU helps a lot", "remote or local",
                    "Gemini or OpenRouter serve it; it also runs locally on a big machine"),
    "gemma-4-31b": ("about 24 GB", "about 19 GB", "a GPU helps a lot", "remote or local",
                    "Gemini or OpenRouter serve it; it also runs locally on a big machine"),
    "gemini-4-carbon": ("none, it runs at Google", "none", "none", "remote", "Gemini"),
    "gemini-4-neon": ("none: it runs at Google", "none", "none", "remote", "Gemini"),
    "gemini-helium": ("none: it runs at Google", "none", "none", "remote", "Gemini"),
    "your_model": ("whatever that gateway needs", "none", "none", "remote", "your own gateway"),
    "openclaw": ("about 1 GB for the program and its gateway", "about 1 GB",
                 "no GPU or NPU needed", "local",
                 "install the openclaw program, then its gateway runs on this computer"),
    "openclaw-hosted": ("nothing on this computer", "nothing on this computer",
                        "no GPU or NPU needed", "remote",
                        "a provider that hosts an OpenClaw endpoint; set its address and key"),
    # Meta's Llama range, all of it, so nobody has to guess which one is meant.
    "llama3.2:3b": ("about 4 GB", "about 2 GB", "no GPU or NPU needed", "local", ""),
    "llama3.1:8b": ("about 8 GB", "about 5 GB", "a GPU helps", "local or remote", "Ollama, or any provider serving Llama"),
    "llama3.1:70b": ("about 48 GB", "about 40 GB", "a workstation GPU", "remote", "OpenRouter, or a provider serving Llama"),
    "llama3.3:70b": ("about 48 GB", "about 43 GB", "a workstation GPU", "remote", "OpenRouter, or a provider serving Llama"),
    # Google's Gemma range.
    "gemma2:2b": ("about 4 GB", "about 1.6 GB", "no GPU or NPU needed", "local", ""),
    "gemma2:9b": ("about 8 GB", "about 5.5 GB", "a GPU helps", "local or remote", "Ollama, Gemini or OpenRouter"),
    "gemma2:27b": ("about 20 GB", "about 16 GB", "a GPU helps a lot", "remote or local", "Ollama, Gemini or OpenRouter"),
    "gemma3:4b": ("about 6 GB", "about 3.3 GB", "no GPU needed, one helps", "local", ""),
    "gemma3:12b": ("about 10 GB", "about 8 GB", "a GPU helps", "local or remote", "Ollama, Gemini or OpenRouter"),
    "gemma3:27b": ("about 20 GB", "about 17 GB", "a GPU helps a lot", "remote or local", "Ollama, Gemini or OpenRouter"),
    # Alibaba's Qwen range: small enough for a laptop at the bottom, huge at the top.
    "qwen2.5:0.5b": ("about 1 GB", "about 400 MB", "no GPU or NPU needed", "local", ""),
    "qwen2.5:3b": ("about 4 GB", "about 2 GB", "no GPU or NPU needed", "local", ""),
    "qwen2.5:7b": ("about 8 GB", "about 4.7 GB", "a GPU helps", "local or remote", "Ollama, OpenRouter or DeepInfra"),
    "qwen2.5:14b": ("about 16 GB", "about 9 GB", "a GPU helps a lot", "remote or local", "Ollama or OpenRouter"),
    "qwen2.5:32b": ("about 24 GB", "about 20 GB", "a workstation GPU", "remote or local", "Ollama or OpenRouter"),
    "qwen2.5:72b": ("about 48 GB", "about 47 GB", "several GPUs", "remote", "OpenRouter or DeepInfra"),
    # Mistral, including Mixtral.
    "mistral:7b": ("about 8 GB", "about 4.1 GB", "a GPU helps", "local or remote", "Ollama or OpenRouter"),
    "mixtral:8x7b": ("about 48 GB", "about 26 GB", "two workstation GPUs", "remote", "OpenRouter, or a provider serving Mixtral"),
    "mistral-nemo:12b": ("about 12 GB", "about 7 GB", "a GPU helps", "local or remote", "Ollama or OpenRouter"),
    # DeepSeek, the reasoning models people ask for by name.
    "deepseek-r1:1.5b": ("about 3 GB", "about 1.1 GB", "no GPU or NPU needed", "local", ""),
    "deepseek-r1:8b": ("about 8 GB", "about 4.9 GB", "a GPU helps", "local or remote", "Ollama or OpenRouter"),
    "deepseek-r1:32b": ("about 24 GB", "about 20 GB", "a workstation GPU", "remote or local", "Ollama or OpenRouter"),
    "deepseek-v3": ("a server's worth", "about 400 GB", "several server GPUs", "remote", "OpenRouter or DeepSeek's own API"),
    # Microsoft's Phi, which fits small machines better than most.
    "phi3.5:3.8b": ("about 6 GB", "about 2.2 GB", "no GPU or NPU needed", "local", ""),
    "phi4:14b": ("about 16 GB", "about 9 GB", "a GPU helps a lot", "local or remote", "Ollama or OpenRouter"),
}

#: The models a normal laptop can run, smallest first, with the command that
#: fetches each one through Ollama.
SMALL_LOCAL = (
    ("llama3.2:1b", "Llama 3.2 1B, about 1.3 GB - the smallest useful one",
     "ollama pull llama3.2:1b"),
    ("nemotron-3.5-bolt-e2b", "Nemotron 3.5 Bolt E2B, about 2 GB",
     "ollama pull nemotron-3.5-bolt-e2b"),
    ("llama3.2:3b", "Llama 3.2 3B, about 2 GB",
     "ollama pull llama3.2:3b"),
    ("nemotron-3.5-bolt-e4b", "Nemotron 3.5 Bolt E4B, about 4 GB",
     "ollama pull nemotron-3.5-bolt-e4b"),
    ("gemma4:12b", "Gemma 4 12B, about 8 GB",
     "ollama pull gemma4:12b"),
    ("qwen2.5:0.5b", "Qwen 2.5 0.5B, about 400 MB - the smallest one here",
     "ollama pull qwen2.5:0.5b"),
    ("lfm3:1.7b", "Liquid AI LFM3 1.7B, about 1.7 GB - free on OpenRouter, and small enough "
     "to run here", "ollama pull lfm3:1.7b"),
    ("qwen2.5:3b", "Qwen 2.5 3B, about 2 GB",
     "ollama pull qwen2.5:3b"),
    ("gemma2:2b", "Gemma 2 2B, about 1.6 GB",
     "ollama pull gemma2:2b"),
    ("llama3.1:8b", "Llama 3.1 8B, about 5 GB",
     "ollama pull llama3.1:8b"),
    ("mistral:7b", "Mistral 7B, about 4.1 GB",
     "ollama pull mistral:7b"),
    ("phi3.5:3.8b", "Phi 3.5 3.8B, about 2.2 GB",
     "ollama pull phi3.5:3.8b"),
    ("deepseek-r1:1.5b", "DeepSeek R1 1.5B, about 1.1 GB",
     "ollama pull deepseek-r1:1.5b"),
    ("deepseek-r1:8b", "DeepSeek R1 8B, about 4.9 GB",
     "ollama pull deepseek-r1:8b"),
    ("gemma-4-e2b", "Gemma 4 E2B, about 3 GB",
     "ollama pull gemma-4-e2b"),
    ("gemma-4-e4b", "Gemma 4 E4B, about 5 GB",
     "ollama pull gemma-4-e4b"),
    ("qwen2.5:14b", "Qwen 2.5 14B, about 9 GB",
     "ollama pull qwen2.5:14b"),
    ("gemma3:12b", "Gemma 3 12B, about 8 GB",
     "ollama pull gemma3:12b"),
    ("phi4:14b", "Phi 4 14B, about 9 GB",
     "ollama pull phi4:14b"),
    ("mistral-nemo:12b", "Mistral Nemo 12B, about 7 GB",
     "ollama pull mistral-nemo:12b"),
    ("llama3.2", "Llama 3.2 3B, about 2 GB", "ollama pull llama3.2"),
    ("gemma3:4b", "Gemma 3 4B, about 3.3 GB", "ollama pull gemma3:4b"),
)

#: Which provider serves each model that a provider can serve, so every model
#: has an API route as well as a download route where one exists.
HOSTS = {
    "llama3.2:1b": "", "llama3.2:3b": "", "llama3.1:8b": "openrouter",
    "llama3.1:70b": "openrouter", "llama3.3:70b": "openrouter",
    "gemma2:2b": "", "gemma2:9b": "openrouter", "gemma2:27b": "openrouter",
    "gemma3:4b": "", "gemma3:12b": "openrouter", "gemma3:27b": "openrouter",
    "gemma-4-e2b": "", "gemma-4-e4b": "", "gemma4:12b": "", "gemma4:26b-a4b": "openrouter",
    "gemma-4-26b": "openrouter", "gemma-4-31b": "openrouter",
    "qwen2.5:0.5b": "", "qwen2.5:3b": "", "qwen2.5:7b": "openrouter",
    "qwen2.5:14b": "openrouter", "qwen2.5:32b": "openrouter", "qwen2.5:72b": "openrouter",
    "mistral:7b": "openrouter", "mixtral:8x7b": "openrouter", "mistral-nemo:12b": "openrouter",
    "deepseek-r1:1.5b": "", "deepseek-r1:8b": "openrouter", "deepseek-r1:32b": "openrouter",
    "deepseek-v3": "openrouter",
    "phi3.5:3.8b": "", "phi4:14b": "openrouter",
    "nemotron-3.5-bolt-e2b": "", "nemotron-3.5-bolt-e4b": "",
    "nemotron-3.5-lightning": "openrouter", "nemotron-3.5-super": "openrouter",
    "lfm3:1.7b": "openrouter", "glm-5.3": "openrouter",
    "gemma4:31b": "openrouter", "muse-glimmer-1.5": "openrouter",
    "muse-glimmer": "openrouter",
    "gemini-3.5-flash-lite": "gemini", "gemini-flash-latest": "gemini",
    "meta/muse-glimmer-1.5": "openrouter",
    "openrouter/free": "openrouter", "z-ai/glm-5.3:free": "openrouter",
    "nvidia/nemotron-3.5-lightning:free": "openrouter",
    "google/gemma-4-31b-it:free": "openrouter",
    "google/gemma-4-26b-a4b-it:free": "openrouter",
    "liquid/lfm-3-1.7b:free": "openrouter",
    "gemini-4-carbon": "gemini", "gemini-4-neon": "gemini", "gemini-helium": "gemini",
    "claude-sonnet-4-5": "anthropic", "claude-opus-4-1": "anthropic",
    "claude-haiku-4-5": "anthropic",
    "openclaw": "",
    "openclaw-hosted": "openclaw-hosted",
    "your_model": "openai",
}

#: Which of OpenRouter's models publish their weights, so the same model can
#: also be downloaded and run here. Read from OpenRouter's own list on 22 Dec
#: 2026 (is_open_weight and hugging_face_id), then from Ollama's library for a
#: tag that is a real local file rather than a cloud one.
#: model id -> (the weights on Hugging Face, the Ollama name, what it needs)
OPEN_WEIGHTS = {
    "liquid/lfm-3-1.7b:free": ("LiquidAI/LFM3-1.7B", "lfm3:1.7b",
                               "about 2 GB of memory"),
    "google/gemma-4-26b-a4b-it:free": ("google/gemma-4-26B-A4B-it", "gemma4:26b-a4b",
                                       "about 16 GB of memory"),
    "google/gemma-4-31b-it:free": ("google/gemma-4-31B-it", "gemma4:31b",
                                   "about 20 GB of memory"),
    "nvidia/nemotron-3.5-lightning:free": (
        "nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16", "nemotron-3.5-lightning",
        "about 25 GB of memory"),
    "meta/muse-glimmer-1.5": ("meta-models/Muse-Glimmer-1.5-30B", "muse-glimmer-1.5",
                              "about 20 GB of memory"),
    "z-ai/glm-5.3:free": ("zai-org/GLM-5.3", "",
                          "about 60 GB, and Ollama offers only its cloud version"),
    "openrouter/free": ("", "", ""),
}

#: The exact model each provider serves for a model that runs on this computer,
#: checked against the provider's own live list on 22 Dec 2026. A name that has
#: gone is not repeated here: a model with no line has no API route today, and
#: the app says that instead of naming a model that would come back 404.
#: local model -> (provider, the provider's own name for it)
LOCAL_API = {
    "lfm3:1.7b": ("openrouter", "liquid/lfm-3-1.7b:free"),
    "gemma4:26b-a4b": ("openrouter", "google/gemma-4-26b-a4b-it:free"),
    "gemma4:31b": ("openrouter", "google/gemma-4-31b-it:free"),
    "gemma-4-26b": ("openrouter", "google/gemma-4-26b-a4b-it"),
    "gemma-4-31b": ("openrouter", "google/gemma-4-31b-it"),
    "nemotron-3.5-lightning": ("openrouter", "nvidia/nemotron-3.5-lightning:free"),
    "nemotron-3.5-super": ("openrouter", "nvidia/nemotron-3.5-super-vl"),
    "muse-glimmer": ("openrouter", "meta/muse-glimmer-1.5"),
    "muse-glimmer-1.5": ("openrouter", "meta/muse-glimmer-1.5"),
    "llama3.2:3b": ("openrouter", "meta-llama/llama-3.2-3b-instruct"),
    "llama3.1:8b": ("openrouter", "meta-llama/llama-3.1-8b-instruct"),
    "llama3.1:70b": ("openrouter", "meta-llama/llama-3.1-70b-instruct"),
    "llama3.3:70b": ("openrouter", "meta-llama/llama-3.3-70b-instruct"),
    "gemma2:27b": ("openrouter", "google/gemma-2-27b-it"),
    "gemma3:4b": ("openrouter", "google/gemma-3-4b-it"),
    "gemma3:12b": ("openrouter", "google/gemma-3-12b-it"),
    "gemma3:27b": ("openrouter", "google/gemma-3-27b-it"),
    "qwen2.5:72b": ("openrouter", "qwen/qwen-2.5-72b-instruct"),
    "glm-5.3": ("openrouter", "z-ai/glm-5.3:free"),
    "mistral-nemo:12b": ("openrouter", "mistralai/mistral-nemo"),
    "phi4:14b": ("openrouter", "microsoft/phi-4"),
}

#: Heavy means it wants a machine nobody has on a desk: the API route is the
#: way to use it, and the table says so rather than pretending.
HEAVY = ("llama3.1:70b", "llama3.3:70b", "gemma2:27b", "gemma3:27b", "gemma-4-26b",
         "gemma-4-31b", "gemma4:26b-a4b", "gemma4:31b", "qwen2.5:32b", "qwen2.5:72b",
         "mixtral:8x7b", "deepseek-r1:32b", "deepseek-v3", "nemotron-3.5-lightning",
         "nemotron-3.5-super", "muse-glimmer", "muse-glimmer-1.5", "glm-5.3")


def host_of(key: str) -> str:
    """The provider that serves this model, or empty when none does."""
    return HOSTS.get((key or "").strip().lower(), "")


def documented_provider(key: str) -> str:
    """The provider whose own list carries this name, or "" when none does.

    Some names a provider serves are documented here without a requirements
    row, such as the Gemini models. They are still real: the provider serves
    them, so `use` and the route line must accept them instead of calling them
    unknown.
    """
    lowered = (key or "").strip().lower()
    if not lowered:
        return ""
    for provider, entries in DOCUMENTED.items():
        for name, _line in entries:
            if str(name).strip().lower() == lowered:
                return provider
    return ""


def api_route_for(key: str) -> Tuple[str, str]:
    """The provider and its own name for this model, or ("", "") when none serves it.

    An OpenRouter model is already the provider's own name, so it routes to
    itself. Anything else uses the table checked against the providers' live
    lists, so a name that has gone is never offered.
    """
    name = (key or "").strip().lower()
    if not name:
        return "", ""
    if "/" in name and host_of(name) == "openrouter":
        return "openrouter", name
    known = LOCAL_API.get(name)
    if known:
        return known
    provider = documented_provider(name)
    if provider in ("gemini", "openai", "github", "cohere", "nvidia", "anthropic"):
        return provider, name
    return "", ""


def local_copy(key: str) -> str:
    """The Ollama name that runs this OpenRouter model here, or empty."""
    entry = OPEN_WEIGHTS.get((key or "").strip().lower())
    return entry[1] if entry else ""


def weights_line(key: str) -> str:
    """Whether an OpenRouter model's weights are published, and how to run it here."""
    entry = OPEN_WEIGHTS.get((key or "").strip().lower())
    if entry is None:
        return ""
    hugging, tag, needs = entry
    if not hugging:
        return ("Weights: none of its own, because it is a router that hands the question to "
                "another free model, so it runs over the API only.")
    words = "Weights: published as " + hugging + " on Hugging Face"
    if tag:
        return (words + ", so it can also be downloaded and run here: download " + tag
                + ", which needs " + needs + ".")
    return (words + ", but Ollama has no local copy of this one, so here it runs over the "
            "API only.")


def routes_for(key: str) -> Tuple[Tuple[str, str, str], ...]:
    """Every way to reach this model: a download here, an API, or both.

    Each entry is (route, provider, the name that provider uses). The download
    route is always Ollama, and its name is the one here; the API route is the
    provider's own name for the same model, checked against its live list.
    """
    name = (key or "").strip().lower()
    routes = []
    if how_it_runs(name) in (RUNS_DOWNLOAD, RUNS_BOTH):
        routes.append(("download", "ollama", name))
    provider, model = api_route_for(name)
    if provider:
        routes.append(("api", provider, model))
    return tuple(routes)


def routes_line(key: str) -> str:
    """Both routes in one sentence, or the single route there is, said plainly."""
    routes = routes_for(key)
    if not routes:
        return ("No route for this one: it cannot be downloaded here, and no provider here "
                "serves it today.")
    if len(routes) == 2:
        return ("Both routes: download it here as " + routes[0][2] + " through Ollama, or ask "
                "for it at " + routes[1][1] + " as " + routes[1][2] + ".")
    if routes[0][0] == "download":
        return ("One route: download it here as " + routes[0][2] + " through Ollama; no "
                "provider here serves it today.")
    return ("One route: through the API, at " + routes[0][1] + " as " + routes[0][2]
            + "; it cannot be downloaded here.")


def route_line(key: str) -> str:
    """Where the same model can be reached over an API, or that nothing serves it."""
    provider, model = api_route_for(key)
    if not provider:
        return ("No provider here serves this one today, so there is no API route for it.")
    if provider == "openrouter" and "/" in (key or ""):
        return "The same model over the API: OpenRouter, as " + model + "."
    return ("The same model over the API: " + provider + ", as " + model
            + " - type apikey for its page.")


def weight_of(key: str) -> str:
    """Light or heavy, so the person can pick without reading a table."""
    return "heavy" if (key or "").strip().lower() in HEAVY else "light"


def machine_memory_gb() -> float:
    """How much memory this machine has, or 0 when it cannot be read."""
    try:
        import psutil

        return round(psutil.virtual_memory().total / (1024 ** 3), 1)
    except Exception:
        pass
    try:
        import os

        pages = os.sysconf("SC_PHYS_PAGES")
        size = os.sysconf("SC_PAGE_SIZE")
        return round(pages * size / (1024 ** 3), 1)
    except (AttributeError, ValueError, OSError):
        return 0.0


def requirement_line(name: str) -> str:
    """Memory, disk, accelerator, and where a model runs, in one line."""
    lowered = (name or "").lower()
    for key, (memory, disk, accelerator, where, provider) in REQUIREMENTS.items():
        if key in lowered:
            line = ("Memory " + memory + ". Disk " + disk + ". "
                    + accelerator[:1].upper() + accelerator[1:] + ". "
                    + where[:1].upper() + where[1:] + ".")
            if provider:
                line += " Provider: " + provider + "."
            return line
    provider = documented_provider(name)
    if provider:
        return ("This name comes from " + provider + "'s own list, so it is served by "
                + provider + ". Its memory and disk needs are not listed here.")
    return ("Its requirements are not listed here, so treat them as unknown rather than "
            "guessing. It needs a provider that serves it.")


def remote_route() -> str:
    """The plain sentence about what remote means, for the setup screen."""
    return ("Nothing is hosted by this assistant: a remote model means a provider you have a "
            "key for, which serves that model. The key is yours, and the question goes to that "
            "provider, not to us.")


#: Open source voice models worth having, and whether this assistant can drive
#: them today. "ready" means the engine is wired and will be used when its files
#: are present; "not wired" means the model exists and is described here, but
#: this assistant cannot speak through it yet, and says so rather than pretending.
VOICE_MODELS = (
    ("Kokoro", "English, and a handful of other languages", "ready",
     "small, fast and the best sounding of the ones that run on a 2 GB laptop"),
    ("Piper", "over 30 languages, one voice file each", "ready",
     "fast and offline; the widest language coverage here"),
    ("Coqui TTS (including XTTS-v2)", "many, and it can clone a voice", "ready",
     "the XTTS-v2 models are multilingual; they need about 2 GB of memory"),
    ("F5-TTS", "English and Chinese in the released models", "ready",
     "an MIT licensed model; it needs PyTorch and about 4 GB"),
    ("Mimic3", "several, through its voices", "ready",
     "Mycroft's neural voice, offline"),
    ("eSpeak NG", "over 100 languages", "ready",
     "robotic but tiny, and it covers almost every language"),
    ("Festival", "English mainly, other voices available", "ready",
     "the older Linux system voice"),
    ("Bark", "many, including Hindi", "ready when installed",
     "expressive but slow; it needs a GPU to be usable in a conversation"),
    ("StyleTTS2", "English mainly", "ready when installed",
     "excellent quality, but it needs a GPU and a fair amount of setup"),
    ("MeloTTS", "English, Spanish, French, Chinese, Japanese, Korean", "ready when installed",
     "fast on a CPU and multilingual, which makes it a good next one to wire"),
    ("Parler-TTS", "English mainly", "ready when installed",
     "a description controls the voice; heavy for a small laptop"),
    ("Microsoft Hemant and Kalpana", "Hindi", "ready",
     "the Hindi voices that come with Windows, through the Windows voice engine"),
    ("Microsoft David, Zira and Mark", "English, and other languages Windows adds", "ready",
     "the English voices that come with Windows"),
    ("macOS voices, including Lekha", "English and Hindi among many", "ready",
     "the voices built into macOS, through its own speech engine"),
    ("Speech Dispatcher voices", "whatever the desktop has installed", "ready",
     "the Linux desktop voice, which speaks Hindi when a Hindi voice is installed"),
    ("MMS (Meta Massively Multilingual Speech)", "over 1,100 languages, Hindi among them", "not wired",
     "the widest language list of any open model; it needs PyTorch and a few gigabytes"),
    ("VITS and YourTTS", "Hindi, English and many others, with voice cloning", "not wired",
     "the models behind Coqui TTS; YourTTS clones a voice from a short sample"),
    ("XTTS-v2 Hindi", "Hindi, English and 15 more", "ready",
     "reached through Coqui TTS, which is wired, with the XTTS-v2 model files"),
    ("IndicTTS", "Hindi and the other Indian languages", "not wired",
     "made for Indian languages, but it needs its own package and setup"),
    ("Qwen-TTS", "Chinese, English and more", "ready with a key",
     "Qwen's own voice at Alibaba: set qwen_tts_key and it speaks on any laptop, no download"),
    ("Qwen2.5-Omni and Qwen3-TTS", "Chinese, English and more", "not wired",
     "the open weights of Qwen's speech models; they need the Qwen package and a GPU"),
    ("CosyVoice and CosyVoice 2", "Chinese, English, Japanese, Korean and more", "ready when installed",
     "Alibaba's open voice model: set cosyvoice_model to its folder and it speaks here"),
    ("ChatTTS", "Chinese and English", "not wired",
     "made for conversation; it needs PyTorch and a couple of gigabytes"),
    ("OpenVoice", "English, Spanish, French, Chinese, Japanese, Korean", "not wired",
     "clones a tone of voice from a short sample; it needs PyTorch"),
    ("Fish Speech and Fish Audio", "a dozen languages including Hindi", "not wired",
     "an open multilingual model with voice cloning"),
    ("Tortoise TTS", "English mainly", "not wired",
     "very good quality, very slow; not usable for a conversation yet"),
    ("Zonos", "English and a few others", "not wired",
     "an open model with fine control over the voice"),
    ("Dia", "English mainly", "not wired",
     "made for dialogue, including laughter and pauses"),
    ("Kani-TTS", "English, Hindi and other Indian languages", "not wired",
     "a small open model built for Indian languages"),
)

#: Every model the app can download and run here, by the name Ollama uses.
#: What can be run on this computer. OpenClaw is here too: its gateway is a
#: program on this machine, not a model anybody has to buy a key for.
DOWNLOADABLE = tuple(key for key, _label, _command in SMALL_LOCAL) + ("openclaw",)

#: The words used in the table and read out by `models`, one value per model.
RUNS_DOWNLOAD = "download it here and it runs on this computer"
RUNS_API = "through an API"
RUNS_BOTH = "both: download it here, or through an API"


RUNS_NEITHER = "neither yet: listed here, but not wired"

#: Models whose two routes do not fit the two usual shapes, so each one carries
#: its own answer: OpenClaw runs as its own gateway on this computer and can
#: also be reached at a provider that hosts it.
ROUTES = {"openclaw": RUNS_BOTH, "openclaw-hosted": RUNS_API}


def how_it_runs(key: str) -> str:
    """The plain answer to "can this one be downloaded, or does it need an API?"."""
    name = (key or "").strip().lower()
    if name in ROUTES:
        return ROUTES[name]
    if name in OPEN_WEIGHTS:
        return RUNS_BOTH if OPEN_WEIGHTS[name][1] else RUNS_API
    entry = REQUIREMENTS.get(name)
    # A model the requirements table says runs on this machine is downloadable
    # even when it is not on the short download list, so the Runs line never
    # contradicts the line above it.
    downloadable = name in DOWNLOADABLE or (
        entry is not None and "local" in str(entry[3]))
    served = bool(host_of(name))
    if downloadable and served:
        return RUNS_BOTH
    if downloadable:
        return RUNS_DOWNLOAD
    if served:
        return RUNS_API
    if entry and "local" in str(entry[3]):
        return RUNS_NEITHER
    return RUNS_API


#: One short sample per language, so a preview says something real in that
#: language rather than English words in a foreign voice.
VOICE_SAMPLES = {
    "hindi": "नमस्ते। मैं आपकी सहायक हूँ, और मैं आपकी मदद के लिए तैयार हूँ।",
    "english": "Hello. I am your assistant, and I am ready to help.",
    "spanish": "Hola. Soy tu asistente y estoy listo para ayudarte.",
    "french": "Bonjour. Je suis votre assistant et je suis prêt à vous aider.",
    "german": "Hallo. Ich bin dein Assistent und bereit zu helfen.",
    "portuguese": "Olá. Sou o seu assistente e estou pronto para ajudar.",
    "chinese": "你好。我是你的助手，我随时准备帮助你。",
    "japanese": "こんにちは。私はあなたのアシスタントです。お手伝いします。",
    "korean": "안녕하세요. 저는 당신의 도우미입니다.",
    "arabic": "مرحبا. أنا مساعدك، وأنا مستعد لمساعدتك.",
    "russian": "Здравствуйте. Я ваш помощник и готов помочь.",
    "bengali": "নমস্কার। আমি আপনার সহায়ক, এবং সাহায্য করতে প্রস্তুত।",
    "tamil": "வணக்கம். நான் உங்கள் உதவியாளர்.",
    "telugu": "నమస్కారం. నేను మీ సహాయకుడిని.",
    "marathi": "नमस्कार. मी तुमचा सहाय्यक आहे.",
    "urdu": "سلام۔ میں آپ کا مددگار ہوں۔",
    "italian": "Ciao. Sono il tuo assistente e sono pronto ad aiutarti.",
    "dutch": "Hallo. Ik ben je assistent en ik ben klaar om te helpen.",
}


def sample_for(language: str) -> str:
    """The short sentence to speak when previewing a voice in that language."""
    key = (language or "").strip().lower()
    return VOICE_SAMPLES.get(key, VOICE_SAMPLES["english"])


#: engine name -> one line about what it is for.
SPEECH_LINES = {
    "windows-sapi": "the Windows voice through pywin32: fastest, reads answers out loud",
    "windows-powershell": "the voice built into Windows: no package needed",
    "pyttsx3": "the pyttsx3 package, if it is installed",
    "kokoro": "Kokoro, a neural voice that runs here from model files you point it at",
    "piper": "Piper, a neural voice that runs here from a program and a voice file",
    "espeak-ng": "the small voice that comes with most Linux systems",
    "espeak": "the older small Linux voice",
    "spd-say": "the speech-dispatcher voice on Linux desktops",
    "say": "the voice built into macOS",
    "coqui": "Coqui TTS, the open source Python text-to-speech library, from a model you name",
    "f5tts": "F5-TTS, an MIT licensed open speech model from https://github.com/SWivid/F5-TTS",
    "chatterbox": "Chatterbox Multilingual, Resemble AI's MIT licensed voice model, 23 languages including Hindi",
    "chatterbox-api": "the same Chatterbox Multilingual, over the internet with a fal.ai key, for a machine that cannot run it",
    "qwen-tts": "Qwen's own voice at Alibaba, which needs a key of your own and runs on a small laptop",
    "cosyvoice": "CosyVoice, Alibaba's open voice model, which runs here once its package and weights are installed",
    "bark": "Bark, the open model that laughs and pauses; slow without a GPU",
    "melotts": "MeloTTS, quick on a CPU and multilingual",
    "styletts2": "StyleTTS2, excellent quality from a folder of its own",
    "parler": "Parler-TTS, where a written description decides how the voice sounds",
    "pico2wave": "pico2wave, the small SVOX voice from the Raspberry Pi world",
    "flite": "flite, the small fast C voice from Carnegie Mellon",
    "festival": "festival, the older speech synthesis system on Linux",
    "mimic3": "Mycroft's mimic3, a neural voice that runs locally",
}


def _from_provider(config, timeout: float) -> Tuple[str, List[str]]:
    """Ask the provider for its list. Returns (source, names)."""
    provider = ai.provider_of(config)
    if provider == "ollama":
        return "provider", ai.models(config, timeout)
    key = str(config.get("ai_key") or "").strip()
    data = ai._request(ai.base_url_of(config) + "/models", None, timeout, key)
    names: List[str] = []
    if isinstance(data, dict):
        for item in data.get("data") or data.get("models") or []:
            if isinstance(item, dict):
                name = item.get("id") or item.get("name") or item.get("model")
                if name:
                    names.append(str(name))
    return "provider", sorted(names)


#: name (or family) -> one line about computer work it is suited for.
COMPUTER_WORK = {
    "muse-glimmer": "built for agentic work: multi-step tool use and coding, on one machine",
    "gemma-4": "reasoning and agentic workflows, multimodal, sizes for a laptop up to a workstation",
    "gemma4": "reasoning and agentic workflows, multimodal, sizes for a laptop up to a workstation",
    "nemotron": "always-on agent work and tool use, open weights, sizes from 2 GB to a server",
    "gemini-4-carbon": "deep reasoning, long context, heavy multi-step work",
    "gemini-4-neon": "fast frontier work: short tool calls and long tasks alike",
    "gemini-helium": "high volume, short tool calls, quick lookups",
    "YOUR_MODEL": "whatever the gateway offers; ask whoever runs it",
}


def size_note(name: str) -> str:
    """What a model needs to run here, and whether it can.

    ``fits`` is True when it is documented to run on a laptop, False when it is
    documented not to, and None when the size is not published, which is said
    plainly instead of guessed.
    """
    lowered = (name or "").lower()
    for key, (needs, fits) in LOCAL_NEEDS.items():
        if key.lower() in lowered:
            if fits is True:
                return "runs on this machine only with " + needs
            if fits is False:
                return "cannot run on a small laptop: " + needs
            return "memory need not listed, so unknown: " + needs
    return "no local size is listed for it, so unknown"


def work_line(name: str) -> str:
    """One line about what kind of computer work this model suits."""
    lowered = (name or "").lower()
    for key, line in COMPUTER_WORK.items():
        if key.lower() in lowered:
            return line
    return "a general chat model; this list has no note about computer work for it"


def generation_rows(config, timeout: float = ai.MODELS_TIMEOUT) -> Tuple[str, List[Tuple[str, str]]]:
    """(where the list came from, [(name, what it is for)]).

    The source is "provider" when the provider answered, and "documented" when
    the names come from the documentation instead.
    """
    provider = ai.provider_of(config)
    try:
        source, names = _from_provider(config, timeout)
    except ai.AIError:
        source, names = "documented", []
    if source == "provider" and names:
        known = dict(DOCUMENTED.get(provider, []))
        return "provider", [
            (name, "[over the internet] " + known.get(name, "a model this provider offers")
             + " - " + work_line(name) + " - " + size_note(name))
            for name in names
        ]
    label = "[over the internet]" if WHERE.get(provider, "remote") == "remote" else "[offline, on this machine]"
    return "documented", [
        (name, label + " " + purpose + " - " + work_line(name) + " - " + size_note(name))
        for name, purpose in DOCUMENTED.get(provider, [])
    ]


#: engine -> the languages it can speak, as its own project says.
LANGUAGES = {
    "windows-sapi": "whatever voices Windows has installed, usually many",
    "windows-powershell": "whatever voices Windows has installed, usually many",
    "pyttsx3": "whatever voices the system has",
    "kokoro": "English mainly, with a few other languages",
    "coqui": "many, depending on the model you name, including voice cloning models",
    "piper": "many: one voice file per language, over 30 languages",
    "pico2wave": "a handful, including English, German, Spanish, French, Italian",
    "espeak-ng": "over 100 languages",
    "espeak": "many, the older set",
    "spd-say": "whatever speech-dispatcher has, usually many",
    "say": "many, through the macOS voices",
    "flite": "English, with a few other voices",
    "festival": "English mainly, with other voices available",
    "mimic3": "several, through its voices",
    "f5tts": "English and Chinese in the released models",
    "chatterbox": "23 languages, Hindi among them, with voice cloning from a short sample",
    "chatterbox-api": "the same 23 languages, over the internet with a fal.ai key",
}


def speech_rows(rate: int = 0, volume: int = 100, voice: str = "",
                kokoro_model: str = "", kokoro_voices: str = "",
                piper_binary: str = "", piper_model: str = "",
                coqui_model: str = "", f5tts_model: str = "",
                chatterbox_model: str = "", chatterbox_language: str = "en",
                chatterbox_t3: str = "v3", chatterbox_api_key: str = "") -> List[Tuple[str, bool, str, str]]:
    """(engine, ready, what it is for, why not) for every voice engine here."""
    rows = speech.describe_backends(rate, volume, voice, kokoro_model,
                                    kokoro_voices, piper_binary, piper_model, coqui_model,
                                    f5tts_model, chatterbox_model, chatterbox_language,
                                    chatterbox_t3, chatterbox_api_key)
    return [(name, bool(ready), SPEECH_LINES.get(name, "a voice engine"),
             "" if ready else reason) for name, ready, reason in rows]


#: What a model can be asked to do here, in plain words, and whether it acts.
CAPABILITIES = [
    ("answer a question", "writes an answer to what he asked; changes nothing", False),
    ("hold a conversation", "keeps the last turns in chat.json so it can follow on", False),
    ("call a read command", "reads the time, the battery, the disk or finds a file, and the answer says so", False),
    ("call an add command", "saves a note or starts a timer he asked for; adds only", False),
    ("open a program or folder", "opens one of the known programs, or a folder by name", True),
    ("write a skill file", "propose writes a candidate into the staging folder; it runs only after his yes", True),
    ("hand work to OpenClaw", "sends the words he typed to a separately installed OpenClaw gateway", True),
]


def capabilities() -> list:
    """One line per capability, saying plainly whether it acts on the machine."""
    lines = []
    for name, text, acts in CAPABILITIES:
        lines.append(name + ": " + text + (" It acts, so it needs his permission." if acts
                                           else " It only reads or adds, and the answer says what it did."))
    return lines


def keys_report() -> str:
    """For each provider: the page, what it costs, and where the model runs."""
    lines = ["Where each key comes from, what it costs, and where the model runs:"]
    for name, (page, cost, where) in KEY_PAGES.items():
        lines.append("")
        lines.append(name + ":")
        lines.append("  Key page: " + page)
        lines.append("  Cost: " + cost)
        lines.append("  " + where + ".")
    lines.append("")
    lines.append("Only ollama runs on this computer. Every other provider sends the question "
                 "away and brings back the answer, so a small laptop can use them. Keys are "
                 "kept in your settings file, shown only masked, and never written to the log "
                 "or the report.")
    return "\n".join(lines)


def report(config, timeout: float = ai.MODELS_TIMEOUT) -> str:
    """The whole thing as words on the screen."""
    provider = ai.provider_of(config)
    chosen = str(config.get("ai_model") or "").strip()
    source, rows = generation_rows(config, timeout)
    lines = ["Generation models, for questions and answers. Each one says how it runs: "
             "downloaded here, through an API, or both. Provider: " + provider
             + ", which runs " + ("remotely" if WHERE.get(provider, "remote") == "remote"
                                  else "on this computer") + "."]
    if chosen:
        lines.append("  Chosen: " + chosen)
    for name, purpose in rows:
        lines.append("  " + name + " - " + purpose)
        lines.append("      " + requirement_line(name))
        lines.append("      Runs: " + how_it_runs(name))
        extra = weights_line(name)
        if extra:
            lines.append("      " + extra)
    if source == "documented":
        note = NO_CONFIRMED_NAMES.get(provider, "")
        if note:
            lines.append("  " + note)
        lines.append(
            "  These names come from the provider's documentation, not from the provider: "
            "it did not give a list just now (no key, no connection, or no such address)."
        )
    else:
        lines.append("  The provider gave this list.")
    lines.append("")
    lines.append("Every model this assistant knows, and how each one runs. This list is the "
                 "same whether or not a provider answers:")
    for key in REQUIREMENTS:
        lines.append("  " + key + " - " + requirement_line(key))
        lines.append("      Runs: " + how_it_runs(key))
        host = host_of(key)
        lines.append("      Weight: " + weight_of(key) + (". Host: " + host if host else
                                                          ". Host: none, so it runs here only"))
        lines.append("      " + routes_line(key))
    lines.append("")
    lines.append("Speech models, for reading answers out loud. These run on this computer.")
    for name, ready, note, reason in speech_rows(
        rate=int(config.get("speech_rate") or 0),
        volume=int(config.get("speech_volume") or 100),
        voice=str(config.get("speech_voice") or ""),
        kokoro_model=str(config.get("kokoro_model") or ""),
        kokoro_voices=str(config.get("kokoro_voices") or ""),
        piper_binary=str(config.get("piper_binary") or ""),
        piper_model=str(config.get("piper_model") or ""),
        coqui_model=str(config.get("coqui_model") or ""),
        f5tts_model=str(config.get("f5tts_model") or ""),
        chatterbox_model=str(config.get("chatterbox_model") or ""),
        chatterbox_language=str(config.get("chatterbox_language") or "en"),
        chatterbox_t3=str(config.get("chatterbox_t3") or "v3"),
        chatterbox_api_key=str(config.get("chatterbox_api_key") or ""),
    ):
        if ready:
            lines.append("  " + name + " - " + note + " Languages: " + LANGUAGES.get(name, "unknown")
                         + ". Ready on this machine.")
        else:
            lines.append("  " + name + " - " + note + " Languages: " + LANGUAGES.get(name, "unknown")
                         + ". Not ready: " + (reason or "not on this machine") + ".")
    lines.append("")
    lines.append("Open models you can download and run offline. These are the only ones "
                 "listed here that need no account and no key; you fetch the weights yourself "
                 "with your own tool, and the assistant never downloads them:")
    lines.append("  google/gemma-4-E2B-it, google/gemma-4-E4B-it, google/gemma-4-26B-A4B-it, "
                 "google/gemma-4-31B-it - from https://huggingface.co/google, or gemma4:12b and "
                 "gemma4:26b-a4b through Ollama")
    lines.append("  meta/muse-glimmer-1.5 - Meta's open-weight 30B model, about 32 GB of memory "
                 "to run locally")
    lines.append("  nvidia/NVIDIA-Nemotron-3.5-* - NVIDIA's open-weight Nemotron 3.5 family, from "
                 "https://huggingface.co/nvidia, from about 2 GB for Bolt E2B up to a server for "
                 "Super 120B")
    lines.append("")
    lines.append("Gemma 4, Google's current open family (Apache 2.0, 2 April 2026), by the names "
                 "on its model cards. These are the open weights; to use one you point a local "
                 "runtime at it, and nothing is downloaded for you:")
    for name, purpose in GEMMA4:
        lines.append("  " + name + " - [offline, on this machine, open weights] " + purpose
                     + " - " + size_note(name))
        lines.append("      " + requirement_line(name))
    for name, purpose, needs in NVIDIA_OPEN:
        lines.append("  " + name + " - [offline, on this machine, open weights] " + purpose
                     + " - " + needs)
        lines.append("      " + requirement_line(name))
    lines.append("")
    lines.append("Voice models, and which of them this assistant can speak through today:")
    for name, languages, status, note in VOICE_MODELS:
        lines.append("  " + name + " - languages: " + languages + ". " + note
                     + " (" + ("ready here" if status == "ready" else "not wired yet") + ")")
    lines.append("")
    lines.append("No voice engine needs an API or a key, ever: speaking happens on this "
                 "machine. Only the model that answers questions can be remote.")
    lines.append("")
    lines.append("Local options, and what each one needs. You install these yourself; "
                 "the assistant never installs or downloads them.")
    for name, (what, memory, disk) in DEPENDENCIES.items():
        lines.append("  " + name + ": " + what + ". Memory " + memory + ", disk " + disk + ".")
    lines.append("")
    lines.append("What the assistant can ask a model to do, one line each:")
    for line in capabilities():
        lines.append("  " + line)
    lines.append("")
    lines.append("Choose a generation model with: settings set ai_model <name>. "
                 "Choose a voice with menu, item 4, or: settings set speech_backend <name>.")
    return "\n".join(lines)


def model_choices() -> str:
    """Three clean choices, short enough to pick from without reading a page."""
    lines = ["No model is set up yet. Pick one:", ""]
    lines.append("  1. A small model on this computer, no key:")
    for _key, label, _command in SMALL_LOCAL:
        lines.append("       " + label)
    lines.append("  2. A provider over the internet, with your own key:")
    lines.append("       GitHub Models, free to start - https://github.com/settings/tokens")
    lines.append("       Gemini - https://aistudio.google.com/apikey")
    lines.append("       OpenRouter - https://openrouter.ai/keys")
    lines.append("")
    lines.append("Type setup to choose, or setup again to change it. Nothing is hosted here: "
                 "a provider means your own key.")
    return "\n".join(lines)
