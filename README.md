# ai-tts-plugin

**A Python plugin that lets any AI (or human) do text-to-speech.**

Two jobs, one package:

1. **Text → TTS mp3** — speak any text into an mp3 file.
2. **Text + mp4 → narrated mp4** — generate TTS audio and dub it into a video.

No API keys, no cloud sign-up: it uses Microsoft Edge neural voices via
[`edge-tts`](https://github.com/rany2/edge-tts) (free) and `ffmpeg` for video muxing.

It ships three interfaces so *any* AI can drive it:

| Interface | Who uses it |
|---|---|
| **Python API** (`ai_tts`) — *primary* | AI writes Python code, runs it, and gets an mp3 or a narrated mp4 |
| **CLI** (`aitts`) | Any agent that can run shell commands |
| **MCP server** (`aitts-mcp`) | AI assistants with tool/MCP support (Claude, Cursor, ZCode, …) |

---

## Install

```bash
pip install git+https://github.com/Nikoiscolikockop/ai-tts-plugin.git
```

Requirements: **Python 3.9+** and **ffmpeg** on PATH (only needed for mp4 dubbing).

```bash
# Windows
winget install ffmpeg
# macOS
brew install ffmpeg
# Debian/Ubuntu
sudo apt install ffmpeg
```

For the MCP server: `pip install "ai-tts-plugin[mcp]"`.

---

## Usage

### Python API (primary — for AI writing and running code)

One function does everything; the output file decides the behavior:

```python
from ai_tts import generate

# Just generate a TTS mp3
generate("Hello world, this is an AI speaking.", "hello.mp3")

# Add TTS narration to an mp4 (writes a new video with the TTS audio track)
generate("This is the narration for my video.", "output.mp4", video_path="input.mp4")

# Mix narration over the existing audio instead of replacing it
generate("Now with narration.", "output.mp4", video_path="input.mp4",
         keep_original_audio=True)

# Other knobs
generate("Faster speech here.", "fast.mp3", voice="en-US-GuyNeural", rate="+20%")
```

More explicit equivalents also exist:

```python
from ai_tts import tts_to_mp3, dub_video, list_voices

tts_to_mp3("Welcome to my channel!", "intro.mp3")
dub_video("Here is what you are about to see.", "clip.mp4", "clip_narrated.mp4")
voices = list_voices("en")   # pick a voice programmatically
```

See [examples/ai_generated_tts.py](examples/ai_generated_tts.py).

### CLI (for shell-capable AI agents)

```bash
# 1. Plain TTS mp3
aitts say "Hello world, this is an AI speaking." hello.mp3

# 2. TTS from a text file, different voice, faster
aitts say --text-file script.txt --voice en-US-GuyNeural --rate "+15%" narration.mp3

# 3. Dub an mp4: replaces the original audio with TTS narration
aitts dub input.mp4 "This is the narration for my video." output.mp4

# 4. Mix TTS over the original audio instead of replacing it
aitts dub --keep-audio input.mp4 "Now with narration." output.mp4

# 5. List available voices
aitts voices
```

### Python API (for AI writing code)

```python
from ai_tts import tts_to_mp3, dub_video, list_voices

# mp3
tts_to_mp3("Welcome to my channel!", "intro.mp3")

# narrated mp4
dub_video("Here is what you are about to see.", "clip.mp4", "clip_narrated.mp4")

# pick a voice
voices = list_voices("en")
print(voices[0])
```

### MCP server (for tool-using AI assistants)

Add to your assistant's MCP config:

```json
{
  "mcpServers": {
    "ai-tts": {
      "command": "aitts-mcp"
    }
  }
}
```

The AI then gets tools `tts_say`, `tts_dub_video`, and `tts_list_voices` it can
call directly.

---

## Popular voices

| Voice | Style |
|---|---|
| `en-US-AriaNeural` | US English, female (default) |
| `en-US-GuyNeural` | US English, male |
| `en-GB-SoniaNeural` | UK English, female |
| `de-DE-KatjaNeural` | German, female |
| `es-ES-ElviraNeural` | Spanish, female |
| `fr-FR-DeniseNeural` | French, female |

Full list: `aitts voices`.

---

## Error model (for agent integrations)

- Exit code `0` — success, prints `audio: <path>` or `video: <path>`.
- Exit code `1` — operation failed (`error: ...` on stderr).
- Exit code `2` — bad input (e.g. empty text).

## License

MIT
