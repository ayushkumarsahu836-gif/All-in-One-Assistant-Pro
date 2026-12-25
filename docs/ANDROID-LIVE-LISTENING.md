# Live listening on the phone - the design, and what is not finished

This page exists so that nobody, later, mistakes a plan or a parameter for finished
work. Nothing in the second half of this page has been built.

## What he asked for, in his words

"It listens continuously, does not take in useless noise, recognises the voice of
the person speaking, waits until the whole sentence is done, then performs the
task." Jarvis, in short.

## The question that comes before any of it

A continuous listener is a standing microphone. Whether the microphone may stay
open is his decision, not ours, and it has to be asked before anything is built:
what is listening, when, what is kept, and what it costs him in battery.

Until he says yes, nothing in this page is started.

## What the phone does today

- **Waiting for the whole sentence: done.** The listener ends a turn on 1.5
  seconds of silence and acts only then. The two silence lengths are already
  tuned for a person speaking in sentences.
- **Noise: partly.** A turn that reaches no command is not answered at all: the
  microphone simply opens again and nothing is said, so ordinary speech around him
  does not produce a reply. The listener also records how loud a turn was, and a
  turn that never rose above the floor is treated as nothing heard rather than as
  words. That is not a voice-activity model. A learned one is the next step, it
  needs a runtime and a model that this offline build cannot fetch, and it needs a
  device to tune. Do not describe what is there now as "ignores noise".
- **Recognising his voice: not built.** Nothing on the phone can tell one speaker
  from another today.

## The parts, and how each would be done honestly

### 1. Continuous listening

A microphone that stays open, with the recogniser restarted between turns because
Android ends a recognition session after silence. What has to be measured on his
own phone before it can be called working: battery per hour with the screen off,
and whether the recogniser survives an hour of listening without stalling.

### 2. Noise

A small on-device voice-activity model in front of the recogniser, so the
recogniser only opens on speech. Two things block it in this build: the Android
build here is offline and has no inference runtime in its cached dependencies, and
running a second microphone client beside the system recogniser works on some
phones and fails on others. It is a next-build piece, and it is the piece that
makes the difference between "does not answer noise" and "does not hear noise".

### 3. Recognising his voice

On-device only. A cloud service can tell speakers apart, and it would send his
voice off the phone, which contradicts everything else about this build; so it is
out.

What it takes, plainly:

- an embedding model of the kind used for speaker verification, run on the phone;
- an **enrolment** step: a few seconds of his own voice, recorded once, stored on
  the phone only;
- a **threshold**: how close a new sentence must be to that recording before the
  app accepts that it is him.

**The enrolment and the threshold are the two things that cannot be settled
anywhere but on his phone, with his voice.** They are not finished work and must
never be written up as if they were. A threshold set in a test here would be a
guess about his microphone, his room and his way of speaking. The numbers that
matter can only come from him:

- how often another voice is wrongly accepted, in his room, at his distance;
- how often his own voice is wrongly refused, especially in noise;
- how long enrolment takes before it is usable;
- what the model costs in size and battery on his phone.

Until those are measured, the honest sentence is: the phone does not recognise
his voice yet, and the next build will try with a model that runs on the phone and
a threshold tuned by him using it.

### 4. Waiting for the whole sentence

Already there, and it is the part that will feel most like Jarvis on the first
day. What may need tuning is the silence length: 1.5 seconds suits dictation and
may be too short for a person who pauses mid-sentence. That is a setting, not a
project.

## What will never be done without a separate decision

- Keeping the microphone open without his explicit yes.
- Sending his voice anywhere for speaker recognition.
- Making speaker recognition required: it is an option he can turn on, and the
  app works without it.
