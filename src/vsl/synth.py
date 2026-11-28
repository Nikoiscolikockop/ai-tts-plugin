"""From-scratch formant speech synthesizer.

Classic source-filter synthesis, implemented by hand with numpy only:
a glottal pulse / noise excitation drives three tuned resonators whose
center frequencies glide between phoneme targets. No pretrained anything.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .g2p import word_to_phones
from .phonemes import (
    AFFRICATE, DIPHTHONG, FRICATIVE, GLIDE, LIQUID, NASAL, Phone, SILENCE, STOP, VOWEL, P as PHONES,
)

SAMPLE_RATE = 22050

# Resonator bandwidths (Hz): broad for open sounds, tight for the "singing" formants.
BANDWIDTHS = (70.0, 108.0, 180.0)


class Resonator:
    """Two-pole band-pass resonator: y[n] = x[n] + a1*y[n-1] + a2*y[n-2]."""

    def __init__(self, center: float, bandwidth: float):
        r = math.exp(-math.pi * bandwidth / SAMPLE_RATE)
        theta = 2.0 * math.pi * center / SAMPLE_RATE
        self.a1 = 2.0 * r * math.cos(theta)
        self.a2 = -r * r
        self.y1 = 0.0
        self.y2 = 0.0

    def tick(self, x: float) -> float:
        y = x + self.a1 * self.y1 + self.a2 * self.y2
        self.y2 = self.y1
        self.y1 = y
        return y


@dataclass
class VoiceConfig:
    pitch: float = 0.0          # Hz; 0 = use the timbre's default
    speed: float = 1.0
    volume: float = 1.0
    timbre: str = "male"        # formant scale from phonemes.TIMBRES
    jitter: float = 0.02        # natural pitch instability


def text_to_phone_sequence(text: str) -> list[tuple[str, Phone]]:
    """Words -> phoneme timeline, with punctuation silences and word gaps."""
    seq: list[tuple[str, Phone]] = []
    words = text.replace("?", " .").replace("!", " .").split()
    for raw in words:
        core = raw.strip(",.!?;:")
        trailing = ""
        for ch in ",.;:!?":
            if raw.endswith(ch):
                trailing = "." if ch in ".!?" else ","
                break
        if not core:
            if trailing:
                seq.append((trailing, PHONES[trailing]))
            continue
        for sym in word_to_phones(core):
            if sym in PHONES:
                seq.append((sym, PHONES[sym]))
        if trailing:
            seq.append((trailing, PHONES[trailing]))
        else:
            seq.append(("_", PHONES["_"]))  # inter-word gap
    return seq


def synth_text(text: str, cfg: VoiceConfig) -> np.ndarray:
    """Synthesize one utterance to a float array in [-1, 1]."""
    seq = text_to_phone_sequence(text)
    if not seq:
        return np.zeros(1)

    from .phonemes import TIMBRES
    timbre = TIMBRES.get(cfg.timbre, TIMBRES["male"])
    fscale = timbre["scale"]
    f0 = cfg.pitch if cfg.pitch > 0 else timbre["pitch"]
    speed = max(0.2, cfg.speed)

    # Build the segment plan: per phone, duration and formant trajectory.
    segments: list[dict] = []
    for sym, ph in seq:
        dur = ph.duration / speed
        if ph.kind == DIPHTHONG:
            start = tuple(f * fscale for f in ph.formants[0])
            end = tuple(f * fscale for f in ph.formants[1])
            formants = [start, end]
        else:
            formants = [tuple(f * fscale for f in ph.formants)]
        segments.append({
            "sym": sym, "phone": ph, "dur": dur, "formants": formants,
            "voiced": ph.kind in (VOWEL, DIPHTHONG, NASAL, LIQUID, GLIDE)
                      or (ph.noise < 0.9 and ph.kind in (FRICATIVE, AFFRICATE)),
        })

    # Formant trajectory: hold each phone's target at its center, interpolate
    # linearly between phone centers (smooth coarticulation).
    total_dur = sum(s["dur"] for s in segments) + 0.1
    n_samples = int(total_dur * SAMPLE_RATE)
    center_t: list[float] = []
    acc = 0.0
    for s in segments:
        acc += s["dur"]
        center_t.append(acc - s["dur"] / 2)
    # anchor both ends at the first/last targets
    targets = [s["formants"][-1] for s in segments]

    def formants_at(t: float) -> tuple[float, float, float]:
        if t <= center_t[0]:
            f = segments[0]["formants"][0]
            return f if len(f) == 3 else f
        if t >= center_t[-1]:
            return targets[-1]
        for i in range(len(center_t) - 1):
            if center_t[i] <= t < center_t[i + 1]:
                # 40 ms transition window around each boundary
                tb = center_t[i + 1] - segments[i]["dur"] / 2
                w = 0.5 if t >= tb else 0.0
                span = 0.02  # seconds of glide across the boundary
                frac = min(1.0, max(0.0, (t - (tb - span)) / (2 * span)))
                fa = segments[i]["formants"][-1]
                fb = segments[i + 1]["formants"][0]
                return tuple(a + (b - a) * frac for a, b in zip(fa, fb))
        return targets[-1]

    def noise_level_at(t: float) -> float:
        acc = 0.0
        for s in segments:
            if acc <= t < acc + s["dur"]:
                return s["phone"].noise * s["phone"].amp
            acc += s["dur"]
        return 0.0

    def voiced_at(t: float) -> tuple[bool, float]:
        """(is voiced here, amplitude here). Handles stop closures."""
        acc = 0.0
        for s in segments:
            ph = s["phone"]
            seg_end = acc + s["dur"]
            if ph.kind in (STOP, AFFRICATE) and acc <= t < seg_end:
                closure_end = acc + ph.closure / speed
                if t < closure_end:
                    return False, 0.0
                burst_end = closure_end + ph.burst / speed
                if t < burst_end:
                    return True, ph.noise * ph.amp  # burst: noise
                return s["voiced"], 0.0  # transition gap
            if acc <= t < seg_end:
                return s["voiced"], ph.amp
            acc += seg_end
        return False, 0.0

    # Render sample by sample.
    out = np.zeros(n_samples, dtype=np.float64)
    rng = np.random.default_rng(1234)
    resonators = [Resonator(500, bw) for bw in BANDWIDTHS]
    phase = 0.0
    t = 0.0
    dt = 1.0 / SAMPLE_RATE

    # Sentence prosody: gentle declination, plus a rise for questions.
    question = text.strip().endswith("?")
    fade = int(0.008 * SAMPLE_RATE)  # 8 ms amplitude smoothing window

    prev_amp = 0.0
    for i in range(n_samples):
        t = i * dt
        f1, f2, f3 = formants_at(t)
        voiced, amp_target = voiced_at(t)
        noise_amt = noise_level_at(t)

        # smooth amplitude changes (prevents clicks)
        amp = prev_amp + (amp_target - prev_amp) * 0.05
        prev_amp = amp

        # glottal source
        if voiced and amp > 0.001:
            declination = 1.0 - 0.25 * (t / max(total_dur, 1e-9))
            rise = 1.35 if question and t > total_dur * 0.6 else 1.0
            local_f0 = f0 * declination * rise * (1.0 + cfg.jitter * rng.standard_normal())
            phase += local_f0 * dt
            if phase >= 1.0:
                phase -= math.floor(phase)
            pulse = math.sin(2 * math.pi * phase) * math.exp(-3.0 * phase)
            source = pulse * (1.0 - noise_amt)
        else:
            source = 0.0

        # noise source (fricatives / bursts)
        if noise_amt > 0:
            source += rng.standard_normal() * noise_amt * 0.8

        # three formant resonators
        for res, center, bw in zip(resonators, (f1, f2, f3), BANDWIDTHS):
            # retune resonator coefficients (cheap; only center/bw change slowly)
            r = math.exp(-math.pi * bw / SAMPLE_RATE)
            theta = 2.0 * math.pi * min(center, SAMPLE_RATE / 2 - 200) / SAMPLE_RATE
            res.a1 = 2.0 * r * math.cos(theta)
            res.a2 = -r * r
            source = res.tick(source)

        out[i] = source * amp * cfg.volume

    # normalize to a safe level
    peak = np.max(np.abs(out))
    if peak > 0:
        out = out / peak * 0.85
    # short fade in/out
    if len(out) > 2 * fade:
        out[:fade] *= np.linspace(0, 1, fade)
        out[-fade:] *= np.linspace(1, 0, fade)
    return out


def write_wav(path: str | "os.PathLike", samples: np.ndarray, sample_rate: int = SAMPLE_RATE) -> None:
    """Write float samples in [-1, 1] as a 16-bit PCM wav file."""
    import os
    import wave

    data = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(data)
