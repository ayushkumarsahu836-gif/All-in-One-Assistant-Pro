# Privacy

This page says, in plain words, what this program keeps on your computer, what
it sends away, and when. It is shown during installation, before anything is
installed.

## What stays on your computer

Everything below is a file in your own user folder, `%APPDATA%\AllInOneAssistantPro`
on Windows. Nothing in this list is uploaded anywhere.

- **Settings**, in `config.json`: your choices, including your model choice and
  your API key if you set one.
- **Notes**, in `notes.json`, and **your to-do list**, in `todos.json`.
- **Timers** that were still running when you closed the assistant.
- **Chats**, in `chat.json`, when you use the `chat` command.
- **Skills** you installed, in the `skills` folder, and any candidate a model
  wrote, in `skills-staging`.
- **An error log**, in `errors.log`, written only when something goes wrong.
  It never contains your API key.
- **Downloaded models**, if you use Ollama: those are in Ollama's own folder,
  not this program's.

## Your key

Your API key is kept in `config.json` on your computer. It is shown only masked,
for example `gh...en (hidden)`, in `aimodel`, in the settings screen, in the
error log and in `report`. Nothing in this program can show you the whole key
again; keep your own copy.

The key is sent only to the provider you chose, as the header of your own
request, and to no one else.

## What leaves your computer, and when

Only when you use a remote provider, and only what you type:

- When you run `ask`, `chat` or `propose`, the words you typed go to the
  provider you chose (GitHub Models, OpenRouter, Google Gemini, or another
  address you set), together with your key. The answer comes back. Nothing else
  is sent: not your notes, not your files, not your settings.
- If a model asks the assistant to run one of the eight safe commands
  (`read_time`, `read_battery`, `read_disk`, `add_note`, `set_timer`,
  `open_app`, `open_folder`, `find_files`), the result of that command is sent
  back to the provider so it can answer. Those results are short facts, such as
  the time or the free space.
- If you use `openclo`, the words you type go to your own OpenClaw gateway on
  `127.0.0.1`, which is this computer.
- `update` asks GitHub for the newest published version number and, if you say
  yes, downloads the new build from the same place. Nothing about you is sent.

If you use Ollama, nothing leaves your computer at all.

## Hearing

Hearing is local by default. The microphone is read on your computer, and the
words are made on your computer by faster-whisper, which needs no key and sends
nothing anywhere. Pressing Install hearing downloads that engine from pypi.org
and its model files from Hugging Face once, and keeps them in the program's own
folder; after that nothing is downloaded again.

If you set a speech-to-text address (`stt_api_url`) and its key in the settings,
then the recording goes to that address, with that key, because that is what
the address is for. The recording is the only thing sent, and the words come
back. Leave the address empty and the microphone never touches the network.

## What never leaves

- Speaking never uses the network and never needs a key. It happens on your
  computer, with the voice built into Windows, or with a program you installed.
- Your notes, to-dos, chats, skills, timers, settings and log are never sent
  anywhere by this program.
- `report` builds a report for you to paste into a message. It contains no key,
  and it is not sent anywhere by the program: you decide where it goes.

## Removing it

The uninstaller removes the program and the documents it copied into its own
install folder. It does **not** delete your settings, notes, to-dos, timers,
chats, skills or log. If you want those gone too, delete
`%APPDATA%\AllInOneAssistantPro` yourself after uninstalling.

## Who to ask

The person who makes this program is Ayush Kumar Sahu, and the address for
anything about privacy, your data, or this policy is
**ayushkumarsahu836@gmail.com**. The project is at
https://github.com/ayushkumarsahu836-gif/All-in-One-Assistant-Pro, and the
policy applies to every version and every platform of it: Windows 64-bit and
32-bit, macOS, Linux and Android.
