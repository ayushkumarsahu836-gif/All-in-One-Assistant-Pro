"""The one name the vendored module asks for, answered by this program.

Freefall's `redact.py` reads its default key environment names from its own
`config` module. This program keeps the key in its settings file rather than in
the environment, so the caller passes the key in directly; this list is only
here so the vendored module imports, and it names the environment variables a
person might set for each provider instead.
"""

DEFAULT_KEY_ENVS = {
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    "openrouter": ("OPENROUTER_API_KEY",),
    "anthropic": ("ANTHROPIC_API_KEY",),
    "openai": ("OPENAI_API_KEY",),
    "cohere": ("COHERE_API_KEY",),
    "nvidia": ("NVIDIA_API_KEY",),
    "github": ("GITHUB_TOKEN",),
}
