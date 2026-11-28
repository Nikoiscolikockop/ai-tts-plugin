# VSL — the Voice Script Language

**A complete text-to-speech system written from scratch, plus a scripting
language for making voices. Any AI can write a `.vsl` script or Python code
and generate speech.**

- **No pretrained models. No downloads. No cloud. No API keys.**
- Speech is synthesized by a hand-built formant synthesizer (source–filter
  synthesis with numpy), driven by hand-written English letter-to-sound rules
  and an exception dictionary. Every rule and every formant target in this
  repo was typed by a human — nothing is learned or downloaded.
- `ffmpeg` (optional) is used only to convert files or mux audio into mp4.
  It never touches synthesis.

The result is classic, intelligible synthetic speech — think vintage
synthesizer voice, not a neural narrator. The whole engine is ~1000 lines of
readable Python you can learn from and extend.

---

## Install

```bash
pip install git+https://github.com/Nikoiscolikockop/ai-tts-plugin.git
# ffmpeg is only needed for .mp3 output and .mp4 dubbing:
#   winget install ffmpeg  /  brew install ffmpeg  /  apt install ffmpeg
```

## The language

A VSL script defines voices, then speaks with them:

```vsl
# demo.vsl
voice narrator:
    pitch 115        # Hz (0 = timbre default)
    speed 1.0        # 1.0 = normal
    volume 1.0
    timbre male      # male | female | neutral | child | deep

voice announcer:
    timbre female
    pitch 200

say intro.wav:                # synthesize to a wav file
    narrator: Hello world. This speech was synthesized entirely from scratch.
    [pause 0.4]               # half-second silence
    announcer: No models. No downloads. Just math.

say promo.mp3 with narrator:  # .mp3/.mp4 outputs use ffmpeg for the container
    Welcome to the show!

dub narrated.mp4 from input.mp4 with narrator:
    This whole video scene is now narrated.
```

Run it:

```bash
vsl run demo.vsl
```

### Language rules

- `voice NAME:` block defines a voice. Settings: `pitch` (Hz), `speed`,
  `volume`, `timbre` (`male`, `female`, `neutral`, `child`, `deep`).
- `say OUTPUT [with VOICE]:` speaks to an audio file (`.wav` native, `.mp3`
  and others via ffmpeg). Each following indented line is one utterance.
- `dub OUTPUT from VIDEO [with VOICE]:` replaces a video's audio track with
  the synthesized speech.
- Prefix a line with a voice name to switch speakers: `announcer: Good evening!`
- `[pause 0.5]` inserts silence. `#` starts a comment. Text may be quoted or plain.

## Python API (for AI-written code)

```python
from vsl import run_script, synth_text, write_wav, VoiceConfig

# Run a whole script
run_script("demo.vsl")

# Or synthesize directly
cfg = VoiceConfig(pitch=200, speed=1.05, timbre="female")
audio = synth_text("Hello from pure Python!", cfg)   # numpy array in [-1, 1]
write_wav("hello.wav", audio)

# Lower-level pieces are importable too:
from vsl import word_to_phones   # hand-written letter-to-sound rules
word_to_phones("hello")          # ['HH', 'EH', 'L', 'OW']
```

## CLI

```bash
vsl run script.vsl                                   # run a script
vsl say "Hello world." -o out.wav --timbre female    # quick one-liner
```

## How it works (the whole engine, no models)

1. **G2P** (`src/vsl/g2p.py`) — an ordered letter-to-sound rule table
   (~100 hand-written English rules) plus an exception dictionary for
   irregular words (*the, said, thought, …*). "hello" → `HH EH L OW`.
2. **Phonemes** (`src/vsl/phonemes.py`) — every speech sound is defined by
   hand as formant targets (F1/F2/F3 in Hz), duration, and source type
   (glottal pulse vs noise). Vowels, diphthongs, nasals, stops, fricatives.
3. **Synthesis** (`src/vsl/synth.py`) — a glottal pulse train (with jitter)
   or filtered noise excites three two-pole resonators. Formant targets glide
   between phones for coarticulation. Sentence prosody adds declination,
   question rises, and punctuation pauses.
4. **VSL interpreter** (`src/vsl/language.py`) — parses scripts, manages
   voices, renders segments, and writes files (wav directly; mp3/mp4 via ffmpeg).

## Extending

- Add words to the exception dictionary for instant pronunciation fixes.
- Add or retune phoneme formant targets in `phonemes.py`.
- Add timbres (any formant scale + pitch) — `child` and `deep` are just presets.
- New syntax in `language.py` — e.g. loops, timing, multiple outputs.

## License

MIT
