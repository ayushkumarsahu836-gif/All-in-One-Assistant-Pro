# Security

## What this program does on your computer

It runs locally. It reads and writes three small files in your own settings
folder (settings, notes, timers, to-do list), it speaks through a voice that is
already installed, and it can open programs and folders you name.

It has no server, no account, and no telemetry. Nothing is sent anywhere unless
you use a command that needs the network:

- `update` reads this project's public releases on GitHub.
- `ask` and `models` talk to a model server on your own machine, by default
  `http://localhost:11434`. If you point `ai_endpoint` at another machine, the
  question goes there instead; that is your choice, and the assistant says
  where it is sending.
- `search` opens your browser with a search address.

## What is off by default

Shutting down, restarting, locking, deleting a file and typing into another
window are all off until you turn them on with `settings set`, and each one
still asks for a typed word before it acts. See the safety section of the
README.

## Reporting a security problem

Please do not open a public issue for a security problem. Use GitHub's private
reporting: on the repository page, Security, then "Report a vulnerability".
That report is private to the maintainer.

Include the version (`version`), what happened, and the smallest set of steps
that shows it. `report` builds most of that for you; check it before you paste
it anywhere, because it includes the last thing you typed and the last answer.

## What this program deliberately cannot do

It does not change its own code, download code and run it, or install anything
by itself. That is on purpose: an assistant that can rewrite itself cannot be
checked by the person using it.

## Reporting a problem

Please write privately to ayushkumarsahu836@gmail.com with what you found and
how to repeat it. Please do not open a public issue for a security problem.
