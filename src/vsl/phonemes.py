"""Phoneme inventory for the VSL from-scratch formant synthesizer.

Every speech sound is defined by hand as acoustic targets — no models, no
downloads. Formants are [F1, F2, F3] in Hz for a neutral male voice; female
and other timbres scale these at synthesis time.
"""

from __future__ import annotations

from dataclasses import dataclass

# Phoneme categories
VOWEL = "vowel"          # voiced, pure formant target
DIPHTHONG = "diphthong"  # voiced, glides from start formants to end formants
NASAL = "nasal"          # voiced nasal murmur
LIQUID = "liquid"        # l, r
GLIDE = "glide"          # w, y
STOP = "stop"            # closure (silence) + short burst
FRICATIVE = "fricative"  # noise source, shaped by formants
AFFRICATE = "affricate"  # stop burst + frication
SILENCE = "silence"


@dataclass
class Phone:
    symbol: str
    kind: str
    # One formant triple (vowels/nasals/etc.) or two (diphthong start/end).
    formants: tuple | tuple[tuple, tuple]
    duration: float          # seconds at speed 1.0
    noise: float = 0.0       # 0..1: how much of the source is noise
    burst: float = 0.0       # seconds of stop burst noise
    closure: float = 0.0     # seconds of silence before burst
    amp: float = 1.0         # relative loudness


# Neutral-male formant targets, hand-set from classic acoustic phonetics.
P: dict[str, Phone] = {
    # ---- vowels ----
    "AA": Phone("AA", VOWEL, (730, 1090, 2440), 0.130),   # father
    "AE": Phone("AE", VOWEL, (660, 1720, 2410), 0.125),   # cat
    "EH": Phone("EH", VOWEL, (530, 1840, 2480), 0.110),   # bed
    "IH": Phone("IH", VOWEL, (390, 1990, 2550), 0.095),   # bit
    "IY": Phone("IY", VOWEL, (280, 2250, 2900), 0.115),   # see
    "AH": Phone("AH", VOWEL, (640, 1190, 2390), 0.105),   # but
    "AO": Phone("AO", VOWEL, (570, 840, 2410), 0.125),    # law
    "UH": Phone("UH", VOWEL, (440, 1020, 2240), 0.095),   # book
    "UW": Phone("UW", VOWEL, (310, 870, 2250), 0.120),    # boot
    "ER": Phone("ER", VOWEL, (490, 1350, 1690), 0.130),   # bird
    # ---- diphthongs (start -> end) ----
    "AY": Phone("AY", DIPHTHONG, ((690, 1160, 2500), (400, 1950, 2550)), 0.175),  # my
    "EY": Phone("EY", DIPHTHONG, ((560, 1750, 2480), (330, 2150, 2750)), 0.160),  # day
    "OY": Phone("OY", DIPHTHONG, ((540, 900, 2450), (370, 2000, 2650)), 0.180),   # boy
    "OW": Phone("OW", DIPHTHONG, ((540, 1000, 2450), (380, 750, 2350)), 0.170),   # go
    "AW": Phone("AW", DIPHTHONG, ((700, 1150, 2500), (350, 850, 2280)), 0.180),   # now
    # ---- nasals ----
    "M":  Phone("M", NASAL, (250, 1100, 2100), 0.075),
    "N":  Phone("N", NASAL, (250, 1700, 2600), 0.070),
    "NG": Phone("NG", NASAL, (250, 2000, 3100), 0.075),
    # ---- liquids & glides ----
    "L": Phone("L", LIQUID, (360, 1300, 2600), 0.070),
    "R": Phone("R", LIQUID, (330, 1100, 1600), 0.070),
    "W": Phone("W", GLIDE, (300, 610, 2150), 0.065),
    "Y": Phone("Y", GLIDE, (280, 2200, 3000), 0.060),
    # ---- stops: closure + burst (formant locus used for the burst) ----
    "B": Phone("B", STOP, (400, 1000, 2300), 0.010, burst=0.010, closure=0.055),
    "P": Phone("P", STOP, (400, 1000, 2300), 0.010, burst=0.012, closure=0.055, noise=1.0),
    "D": Phone("D", STOP, (400, 1700, 2600), 0.010, burst=0.008, closure=0.050),
    "T": Phone("T", STOP, (400, 1700, 2600), 0.010, burst=0.012, closure=0.050, noise=1.0),
    "G": Phone("G", STOP, (400, 2000, 2300), 0.010, burst=0.008, closure=0.055),
    "K": Phone("K", STOP, (400, 2000, 2300), 0.010, burst=0.012, closure=0.055, noise=1.0),
    # ---- fricatives: noise shaped through the formant resonators ----
    "F":  Phone("F", FRICATIVE, (400, 1200, 2400), 0.085, noise=1.0, amp=0.35),
    "V":  Phone("V", FRICATIVE, (400, 1200, 2400), 0.070, noise=0.6, amp=0.35),
    "S":  Phone("S", FRICATIVE, (500, 4500, 6500), 0.100, noise=1.0, amp=0.55),
    "Z":  Phone("Z", FRICATIVE, (500, 4500, 6500), 0.080, noise=0.6, amp=0.55),
    "SH": Phone("SH", FRICATIVE, (500, 2200, 3200), 0.100, noise=1.0, amp=0.65),
    "ZH": Phone("ZH", FRICATIVE, (500, 2200, 3200), 0.080, noise=0.6, amp=0.65),
    "TH": Phone("TH", FRICATIVE, (400, 1600, 5000), 0.080, noise=1.0, amp=0.28),
    "DH": Phone("DH", FRICATIVE, (400, 1600, 5000), 0.060, noise=0.6, amp=0.28),
    "HH": Phone("HH", FRICATIVE, (500, 1500, 2500), 0.060, noise=1.0, amp=0.25),
    # ---- affricates ----
    "CH": Phone("CH", AFFRICATE, (500, 2200, 3200), 0.085, burst=0.012, closure=0.045, noise=1.0, amp=0.65),
    "JH": Phone("JH", AFFRICATE, (500, 2200, 3200), 0.070, burst=0.010, closure=0.045, noise=0.6, amp=0.65),
    # ---- silences ----
    "_":  Phone("_", SILENCE, (500, 1500, 2500), 0.060),
    ",":  Phone(",", SILENCE, (500, 1500, 2500), 0.180),
    ".":  Phone(".", SILENCE, (500, 1500, 2500), 0.320),
}

# Timbre presets: formant scaling and default pitch.
TIMBRES = {
    "male":    {"scale": 1.00, "pitch": 110},
    "female":  {"scale": 1.17, "pitch": 200},
    "neutral": {"scale": 1.08, "pitch": 150},
    "child":   {"scale": 1.30, "pitch": 260},
    "deep":    {"scale": 0.94, "pitch": 75},
}
