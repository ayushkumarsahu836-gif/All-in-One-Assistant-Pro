# Setting up a model, step by step, with a screen reader

This page is written for someone using NVDA or JAWS. Every step says what you
will hear, what to type, and how to check that it worked. There is nothing to
click and no menu to hunt for: every step is a line typed into the assistant.

Two things are true before you start, and worth hearing once:

- The assistant never needs Python installed. The Windows installer carries its
  own copy of everything it needs.
- The voices never need an API or a key. Speaking is done on your machine, by
  Windows or by a program you install. Only the model that answers questions is
  remote, and only that one needs a key.

You can find your way back to this page at any time with: `help keys`, or
`keys`, which lists the same pages and costs.

---

## GitHub Models: the default, and free with the GitHub account you have

1. In the assistant, type `setup` and press Enter. You will hear the steps read
   out, and the first page to open.
2. Open this page, signed in as yourself:
   https://github.com/settings/tokens
   With NVDA, Control L puts the cursor in the address bar, paste, and press
   Enter.
3. On that page, find the "Generate new token" button and press Enter. Give the
   token any name, then find the checkbox that mentions models and press Space
   to tick it. Then find "Generate token" and press Enter.
4. The page shows the token once. Press Control A then Control C to copy it.
   It is not shown again, so paste it somewhere safe if you want to keep it.
5. Go back to the assistant. If `setup` is still waiting at its question, paste
   the token and press Enter. If it has already finished, type:
   `settings set ai_key` then a space, then paste, then Enter.
6. Check it worked: type `aimodel`. You will hear the provider, the address, the
   model, and the key shown masked, for example `gh...en (hidden)`. Nothing
   shows the whole key, ever, not even to you, so keep your own copy.
7. Type `model`. If it says `State: live`, the provider listed your model just
   now and everything is in place. If it says `documented` or `unconfirmed`, the
   provider did not answer; check the connection and try `models` again.
8. Try it: `ask what is a good way to practise typing`. The answer starts with
   "Answered by ... at github."

If you have the GitHub command line tool, you can skip steps 2 to 4: the one
line `gh auth token` prints a token you can paste.

## OpenRouter: many makers' models, including Meta's and Google's open ones

## The quick way: the button that opens the right page

You do not have to find these pages yourself. In the window, choose the
provider in Settings and press **How to get the API**, or press **Ctrl+K**, or
type `apikey`. In the console, **F4** does the same. Each one opens the page
for the provider that is chosen at that moment:

| Provider | Page |
| --- | --- |
| GitHub Models | https://github.com/settings/tokens |
| OpenRouter | https://openrouter.ai/keys |
| Google Gemini | https://aistudio.google.com/apikey |
| OpenAI, or a gateway | https://platform.openai.com/api-keys |
| Anthropic | https://console.anthropic.com/settings/keys |
| Ollama | https://ollama.com/download, and no key at all |

The page opens in your browser. Nothing is filled in, and no key is made for
you: make or copy it there yourself, then paste it into the settings with
Control V. The assistant keeps it in the settings file and shows it masked,
as `ab...yz (hidden)`, never in full.

## Anthropic (Claude models)

1. Open https://console.anthropic.com/settings/keys, or press Ctrl+K with
   Anthropic chosen as the provider.
2. Make a key and copy it.
3. In the assistant: `settings set ai_provider anthropic`, then
   `settings set ai_key YOUR_KEY`, then `settings set ai_model claude-sonnet-4-5`
   (or `claude-opus-4-1`, or `claude-haiku-4-5`).
4. Check it worked: `aimodel` shows the provider, the model and the masked key.

Anthropic does not speak the OpenAI dialect, so the assistant sends it
Anthropic's own request shape and headers. That path is tested against a fake
answer of the right shape; no real Claude model has been asked anything from
this project yet.

1. Open https://openrouter.ai/keys and sign in. Find "Create key", press Enter,
   name it, and press Enter again.
2. Copy the key, which starts with `sk-or-`.
3. In the assistant: `settings set ai_provider openrouter`, then
   `settings set ai_key` and paste, then
   `settings set ai_model meta/muse-glimmer-1.5`.
4. Check: `aimodel` shows the provider, the model and the masked key; `model`
   says whether that name is live; `ask hello` gives an answer.
5. Cost: pay as you go, with some free models. `keys` repeats the cost line.

## Google Gemini: Google's own models

1. Open https://aistudio.google.com/apikey and sign in with a Google account.
2. Find "Create API key", press Enter, and copy the key it shows.
3. In the assistant: `settings set ai_provider gemini`, then
   `settings set ai_key` and paste, then
   `settings set ai_model gemini-3.5-flash-lite`, which answers on a free-tier
   key, or `gemini-flash-latest`, which Google keeps on its newest fast model.
   `gemini-helium` is listed too and answered on a free-tier key in our own run.
   The two biggest - `gemini-4-carbon` and `gemini-4-neon` - are listed as well,
   and a free-tier key is refused for them with a quota error. On a free tier
   Google also answers 503 when it is busy, so a model that answers one minute
   can refuse the next; the assistant says which came back.
4. Check: `aimodel`, then `model`, then `ask hello`.

## Any other address that speaks the OpenAI way

1. Ask whoever runs that gateway for the address and a key. The address usually
   ends in `/v1`.
2. In the assistant: `settings set ai_provider openai`, then
   `settings set ai_base_url https://their-address/v1`, then
   `settings set ai_key` and paste, then `settings set ai_model` and the name
   they gave you.
3. Check: `aimodel`, then `ask hello`.

## Ollama: the one that runs on your own machine, offline

You may not need this at all. Every other provider on this page runs over the
internet and works on a small laptop; Ollama is for when you want nothing to
leave the machine, and it is the only option that needs a machine with the
memory for it. In the assistant, `setup ollama` prints these same steps.

This is the only option that needs no key and sends nothing away. It also needs
a machine with enough memory, and you install it yourself: the assistant never
downloads it.

1. Open https://ollama.com/download and install it as you would any program.
2. Start it. In a terminal, `ollama pull gemma4:12b` downloads a model; that is
   the only download in this whole page, it is several gigabytes, and you choose
   it. If your machine is small, `ollama pull nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-2GB`
   is about 2 GB.
3. In the assistant: `settings set ai_provider ollama`, then
   `settings set ai_model gemma4:12b`.
4. Check: `models` lists what is on your machine, and `ask hello` answers with
   no network at all. If you unplug the network and it still answers, you know
   it is local.

## Voices: keys only where the voice runs elsewhere

Nothing on this page applies to the voice. The voice is always local:

- On a clean Windows machine the assistant speaks with the voice built into
  Windows, through PowerShell's System.Speech, which needs no install and no
  key. `voices` says which engines are ready and why the others are not.
- On Linux and macOS it uses what is on the machine: `espeak-ng`, `spd-say`,
  `say`, `flite`, `festival`, `pico2wave`, `mimic3`, or Piper or Kokoro if you
  installed them.
- Two voices do run elsewhere and do take a key, and both are opt-in:
  `qwen-tts` uses Alibaba's service with `qwen_tts_key`, and `chatterbox-api`
  uses fal.ai with `chatterbox_api_key`, at 0.025 dollars per 1000 characters.
  Neither is ever chosen automatically. The local `chatterbox` engine needs no
  key: it downloads about 3.2 GB of weights and runs on the processor, and below
  3.5 GB of memory it refuses in words and points at `chatterbox-api`.
- Every other voice is local and is never given a key. If no voice is available
  at all, the assistant keeps working in text and says so once.

## If a step does not work

- `doctor` checks what works on this machine.
- `aimodel` shows the provider, address, model and masked key.
- `model` says whether the name was confirmed live.
- `report` builds a short report with no key in it, ready to paste into a
  message.
