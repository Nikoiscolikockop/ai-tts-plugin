"""ai-tts-plugin: text-to-speech for any AI or Python program.

Generate TTS mp3 audio from text, and dub TTS narration into mp4 videos.
"""

from .core import (
    DEFAULT_VOICE,
    TTSError,
    dub_video,
    generate,
    list_voices,
    tts_to_mp3,
)

__version__ = "0.1.0"

__all__ = [
    "generate",
    "tts_to_mp3",
    "dub_video",
    "list_voices",
    "DEFAULT_VOICE",
    "TTSError",
    "__version__",
]
