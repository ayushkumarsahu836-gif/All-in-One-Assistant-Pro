"""The ear: the sound itself, put in the shape the recogniser reads best.

Windows can clean a microphone before the program ever sees it - enhancement,
noise cancellation, automatic gain - and when those are switched off, which is
the state his machine is in, what arrives here is whatever the microphone
really heard: quiet, rumbly, and with the room in it. A recogniser trained on
clean speech does worse on that than it has to.

So the sound is conditioned here, before any engine sees it. Three things, and
nothing else:

* the very low rumble and the direct-current offset are taken out, because a
  microphone with its enhancement off keeps both and neither carries a word;
* the steady noise of a room - a fan, a cooler, mains hum - is estimated from
  the quietest parts of the phrase and taken out of the rest;
* the phrase is brought up to a level the model reads well, with the peak kept
  below full scale so nothing clips.

It is deliberately conservative. A phrase that is already loud and clean comes
back almost untouched, because the one thing worse than a quiet phrase is a
phrase the program has mangled. Nothing here decides what was said, and nothing
here rewrites a word: it only makes the sound easier to hear.

Two honest notes, measured on a laptop CPU (see docs/DESIGN-8.0.md):

* the conditioning is cheap, about a tenth of a second for a short phrase;
* it is not the fix for a raw microphone. It buys a little. What turns a
  half-heard name into the right one is the correction layer, and what stops
  the recogniser writing the wrong language is the second ear in ``hearing``.
  This module exists so that those two have the best sound to work from.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

#: The rate everything in this program records at.
SAMPLE_RATE = 16000

#: The level a phrase is brought up to, as a fraction of full scale.
TARGET_RMS = 0.06

#: The most a quiet phrase is lifted, in decibels. Beyond this the noise comes
#: up with the voice and the recogniser hears the room instead of him.
MAX_LIFT_DB = 18.0

#: Below this the microphone is not picking him up at all.
SILENT_RMS = 1e-5

#: A phrase quieter than this, before lifting, is one to warn about: with
#: Windows enhancement off the level is often a tenth of what it was.
QUIET_RMS = 0.004

#: Above this the input is clipping and words are being lost at the peak.
CLIPPING_PEAK = 0.995

#: How much of the noise estimate is taken out. Above 1 it is over-subtracted,
#: which is the safe direction: a little of his voice goes with it rather than a
#: lot of the fan staying in.
OVER_SUBTRACT = 1.6

#: The floor the noise reduction is allowed to leave, so the sound does not
#: become a series of gaps.
SPECTRAL_FLOOR = 0.06

#: The frame the spectrum is worked out on: 32 ms at 16 kHz, a quarter of it
#: stepped, which is what makes the rebuilt sound smooth rather than chattery.
FRAME = 512
HOP = 128

#: Where the rumble is cut. Speech starts well above this.
HIGH_PASS_HZ = 80.0


def _numpy():
    try:
        import numpy

        return numpy
    except Exception:
        return None


def level(samples) -> Dict[str, float]:
    """How loud the phrase is, and whether that is a problem.

    Returns plain numbers, in decibels, plus two flags. This is what the doctor
    command and the window's meter show, and what the warning is built from.
    """
    numpy = _numpy()
    if numpy is None or samples is None or len(samples) == 0:
        return {"rms": 0.0, "rms_db": -120.0, "peak": 0.0, "peak_db": -120.0,
                "clipping": 0.0, "quiet": 1.0}
    array = numpy.asarray(samples, dtype="float32")
    rms = float(numpy.sqrt(float(numpy.mean(array * array))))
    peak = float(numpy.max(numpy.abs(array)))
    return {
        "rms": rms,
        "rms_db": 20.0 * math.log10(rms) if rms > 0 else -120.0,
        "peak": peak,
        "peak_db": 20.0 * math.log10(peak) if peak > 0 else -120.0,
        "clipping": 1.0 if peak >= CLIPPING_PEAK else 0.0,
        "quiet": 1.0 if rms < QUIET_RMS else 0.0,
    }


def advice(measured: Optional[Dict[str, float]]) -> str:
    """One plain sentence about the microphone, or nothing when it is fine.

    Said once, when the input is bad enough that no engine can do its best
    work, and it says what to do rather than what is wrong.
    """
    if not measured:
        return ""
    if measured.get("clipping"):
        return ("The microphone is too loud and is clipping, so parts of words are "
                "being lost. Turn the input level down a little in Windows sound "
                "settings, or move back from the microphone.")
    if measured.get("quiet"):
        return ("The microphone is very quiet. If the level is turned down in Windows "
                "sound settings, or the microphone is far away, turn it up or come "
                "closer: I can lift a quiet phrase, but not by much.")
    return ""


def _frames(numpy, array):
    if len(array) < FRAME:
        padded = numpy.zeros(FRAME, dtype="float32")
        padded[:len(array)] = array
        return padded[None, :], numpy.hanning(FRAME + 1)[:-1].astype("float32")
    window = numpy.hanning(FRAME + 1)[:-1].astype("float32")
    count = 1 + (len(array) - FRAME) // HOP
    index = numpy.arange(FRAME)[None, :] + HOP * numpy.arange(count)[:, None]
    return array[index] * window, window


def _rebuild(numpy, frames, window, length: int):
    out = numpy.zeros((len(frames) - 1) * HOP + FRAME, dtype="float32")
    norm = numpy.zeros_like(out)
    square = window * window
    for position in range(len(frames)):
        start = position * HOP
        out[start:start + FRAME] += frames[position] * window
        norm[start:start + FRAME] += square
    out = numpy.where(norm > 1e-8, out / numpy.maximum(norm, 1e-8), out)
    return out[:length]


def improve(samples, rate: int = SAMPLE_RATE) -> Tuple[object, List[str]]:
    """The phrase made easier to hear, and what was done to it.

    The notes are for the log and the report, in plain words, and there is at
    most one of each. An empty list means the phrase was already good and has
    not been touched.
    """
    numpy = _numpy()
    if numpy is None or samples is None or len(samples) == 0:
        return samples, []
    array = numpy.asarray(samples, dtype="float32")
    if array.size == 0:
        return array, []
    notes: List[str] = []

    # The direct-current offset a raw microphone keeps, and the rumble below
    # speech, both taken out in one pass over the spectrum.
    array = array - float(numpy.mean(array))
    measured = level(array)
    if measured["rms"] <= SILENT_RMS or measured["peak"] <= SILENT_RMS:
        # Silence is left as silence. Lifting it would only make the room louder.
        return array, []

    frames, window = _frames(numpy, array)
    spectrum = numpy.fft.rfft(frames, axis=1)
    magnitude = numpy.abs(spectrum)

    # The high-pass, as a shape on the spectrum rather than a filter that runs
    # through the sound sample by sample: cheaper, and it cannot ring.
    frequencies = numpy.fft.rfftfreq(FRAME, 1.0 / float(rate or SAMPLE_RATE))
    high = frequencies / numpy.sqrt(frequencies * frequencies + HIGH_PASS_HZ ** 2)
    high[0] = 0.0

    # The room, estimated from the quietest fifth of the phrase. A fan or a
    # cooler is steady, so its level in each part of the spectrum is the floor.
    noise = numpy.percentile(magnitude, 20, axis=0)
    gain = numpy.maximum(1.0 - OVER_SUBTRACT * (noise[None, :]
                                                / numpy.maximum(magnitude, 1e-10)),
                         SPECTRAL_FLOOR)
    if float(numpy.mean(noise)) > 0.02:
        notes.append("the room was noisy, so the steady noise was taken out")
    shaped = spectrum * gain * high[None, :]
    rebuilt = _rebuild(numpy, numpy.fft.irfft(shaped, n=FRAME, axis=1), window,
                       len(array))

    # Then the level: brought up to what the model reads best, never past full
    # scale, and never by more than a quiet room can take.
    rms = float(numpy.sqrt(float(numpy.mean(rebuilt * rebuilt))))
    peak = float(numpy.max(numpy.abs(rebuilt)))
    if rms > SILENT_RMS and peak > SILENT_RMS:
        wanted = TARGET_RMS / rms
        wanted = min(wanted, 0.9 / peak, 10.0 ** (MAX_LIFT_DB / 20.0))
        if wanted > 1.05:
            rebuilt = rebuilt * wanted
            notes.append("the microphone was quiet, so the sound was lifted by "
                         + str(int(round(20.0 * math.log10(wanted)))) + " decibels")
    return rebuilt, notes


def describe(measured: Optional[Dict[str, float]]) -> str:
    """The microphone's level in the words a person can act on."""
    if not measured:
        return "the microphone's level could not be measured"
    rms = measured.get("rms_db", -120.0)
    peak = measured.get("peak_db", -120.0)
    text = ("the microphone is at " + str(int(round(rms))) + " decibels, with peaks at "
            + str(int(round(peak))) + " decibels")
    said = advice(measured)
    return text + (". " + said if said else ".")
