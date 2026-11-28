"""VSL — Voice Script Language.

A complete text-to-speech system written from scratch: a scripting language
for voices, hand-written English letter-to-sound rules, and a formant
synthesizer. No pretrained models, no downloads, no cloud.
"""

from .language import VSLError, parse, run_script, run_block
from .synth import VoiceConfig, synth_text, write_wav
from .g2p import word_to_phones
from .phonemes import TIMBRES

__version__ = "0.1.0"

__all__ = [
    "run_script", "run_block", "parse", "VSLError",
    "VoiceConfig", "synth_text", "write_wav",
    "word_to_phones", "TIMBRES",
    "__version__",
]
