"""Example of the code an AI would write and run to use this plugin.

Run:  python examples/ai_generated_tts.py
"""

from ai_tts import generate

# 1. Just generate a TTS mp3
mp3 = generate("Hello! This text was spoken by an AI-written script.", "output.mp3")
print("Created mp3:", mp3)

# 2. Add TTS narration to an mp4 video
mp4 = generate(
    "This is the narration for my video.",
    "output_narrated.mp4",
    video_path="input.mp4",
)
print("Created mp4:", mp4)
