"""VSL — the Voice Script Language.

A small scripting language for making voices and speech, interpreted by this
plugin. Any AI (or human) writes a .vsl script; `vsl run script.vsl` speaks it.

Grammar (line-oriented, `#` comments):

    voice NAME:
        pitch 110          # Hz (0 = timbre default)
        speed 1.0          # 1.0 = normal
        volume 1.0
        timbre male        # male | female | neutral | child | deep

    say OUTPUT.wav [with DEFAULTVOICE]:
        "Hello world."              # spoken by the default voice
        NAME: "Spoken by NAME."     # per-line voice switching
        [pause 0.5]                 # half-second silence

    dub OUTPUT.mp4 from INPUT.mp4 [with DEFAULTVOICE]:
        "Narration for the video."

Outputs: .wav is written directly; .mp3/.mp4 are produced via ffmpeg
(ffmpeg is used only for file conversion/muxing, never for synthesis).
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .synth import VoiceConfig, synth_text, write_wav


class VSLError(Exception):
    pass


@dataclass
class Voice:
    name: str
    pitch: float = 0.0
    speed: float = 1.0
    volume: float = 1.0
    timbre: str = "male"

    def config(self) -> VoiceConfig:
        return VoiceConfig(pitch=self.pitch, speed=self.speed,
                           volume=self.volume, timbre=self.timbre)


@dataclass
class Block:
    kind: str                 # "say" or "dub"
    output: Path
    video: Path | None = None
    default_voice: str | None = None
    lines: list = field(default_factory=list)  # (voice_name|None, text) or ("pause", secs)


STRINGS = re.compile(r'"([^"]*)"')


def parse(script: str) -> tuple[dict[str, Voice], list[Block]]:
    """Parse VSL source into voice definitions and speech blocks."""
    voices: dict[str, Voice] = {}
    blocks: list[Block] = []

    lines: list[tuple[int, str]] = []
    for lineno, raw in enumerate(script.splitlines(), 1):
        line = raw.split("#", 1)[0].rstrip()
        if line.strip():
            lines.append((lineno, line))

    i = 0
    while i < len(lines):
        lineno, line = lines[i]
        stripped = line.strip()

        m = re.match(r"^voice\s+(\w+):\s*$", stripped)
        if m:
            name = m.group(1)
            voice = Voice(name)
            if name in voices:
                raise VSLError(f"line {lineno}: voice '{name}' defined twice")
            i += 1
            while i < len(lines) and lines[i][1].startswith((" ", "\t")):
                vlineno, vline = lines[i]
                parts = vline.strip().split()
                if len(parts) != 2:
                    raise VSLError(f"line {vlineno}: expected 'key value', got: {vline.strip()}")
                key, val = parts
                if key == "pitch":
                    voice.pitch = float(val)
                elif key == "speed":
                    voice.speed = float(val)
                elif key == "volume":
                    voice.volume = float(val)
                elif key == "timbre":
                    if val not in ("male", "female", "neutral", "child", "deep"):
                        raise VSLError(f"line {vlineno}: unknown timbre '{val}'")
                    voice.timbre = val
                else:
                    raise VSLError(f"line {vlineno}: unknown voice setting '{key}'")
                i += 1
            voices[name] = voice
            continue

        m = re.match(r"^say\s+(\S+)(?:\s+with\s+(\w+))?\s*:\s*$", stripped)
        if m:
            block = Block("say", Path(m.group(1)), default_voice=m.group(2))
            i += 1
            i, block.lines = _parse_body(lines, i)
            blocks.append(block)
            continue

        m = re.match(r"^dub\s+(\S+)\s+from\s+(\S+)(?:\s+with\s+(\w+))?\s*:\s*$", stripped)
        if m:
            block = Block("dub", Path(m.group(1)), video=Path(m.group(2)),
                          default_voice=m.group(3))
            i += 1
            i, block.lines = _parse_body(lines, i)
            blocks.append(block)
            continue

        raise VSLError(f"line {lineno}: cannot parse: {stripped}")

    return voices, blocks


def _parse_body(lines, i):
    body: list = []
    while i < len(lines) and lines[i][1].startswith((" ", "\t")):
        lineno, line = lines[i]
        text = line.strip()

        pm = re.match(r"^\[pause\s+([\d.]+)\]\s*$", text)
        if pm:
            body.append(("pause", float(pm.group(1))))
            i += 1
            continue

        vm = re.match(r"^(\w+)\s*:\s*(.+)$", text)
        voice_name = None
        if vm and vm.group(1) != "pause":
            voice_name, text = vm.group(1), vm.group(2)

        # A quoted string is one utterance; plain text is spoken as-is.
        found = STRINGS.findall(text)
        if found:
            for quote in found:
                body.append((voice_name, quote))
        else:
            if not text.strip():
                raise VSLError(f"line {lineno}: empty speech line")
            body.append((voice_name, text.strip()))
        i += 1
    return i, body


def _run_ffmpeg(args: list[str]) -> None:
    result = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args],
                            capture_output=True, text=True)
    if result.returncode != 0:
        raise VSLError(f"ffmpeg failed:\n{result.stderr[-1500:]}")


def _concat_segments(segments: list[np.ndarray], pause: float = 0.0) -> np.ndarray:
    import numpy as np
    sr = 22050
    gap = np.zeros(int(0.25 * sr))
    parts: list[np.ndarray] = []
    for k, seg in enumerate(segments):
        parts.append(seg)
        parts.append(gap)
    if pause:
        parts.append(np.zeros(int(pause * sr)))
    return np.concatenate(parts)


def run_block(block: Block, voices: dict[str, Voice], workdir: Path) -> list[Path]:
    """Synthesize one say/dub block; returns produced files."""
    segments: list[np.ndarray] = []
    pending_pause = 0.0

    for item in block.lines:
        if item[0] == "pause":
            segments.append(_concat_segments([], pause=item[1]))
            continue
        voice_name, text = item
        vname = voice_name or block.default_voice or next(iter(voices), None)
        if vname is None or vname not in voices:
            raise VSLError(f"unknown voice '{vname}' in output {block.output.name}")
        segments.append(synth_text(text, voices[vname].config()))

    audio = _concat_segments(segments) if segments else None
    if audio is None:
        raise VSLError(f"no speech lines in block for {block.output}")

    outputs: list[Path] = []
    ext = block.output.suffix.lower()
    block.output.parent.mkdir(parents=True, exist_ok=True)

    if ext == ".wav":
        write_wav(block.output, audio)
        outputs.append(block.output)
        return outputs

    # mp3 / mp4 (and any other container): render wav then let ffmpeg convert
    wav_tmp = workdir / (block.output.stem + "_vsl.wav")
    write_wav(wav_tmp, audio)

    if block.kind == "say":
        _run_ffmpeg(["-i", str(wav_tmp), "-q:a", "2", str(block.output)])
        outputs.append(block.output)
        return outputs

    # dub: mux narration into the video
    if not block.video or not block.video.exists():
        raise VSLError(f"dub: video not found: {block.video}")
    _run_ffmpeg([
        "-i", str(block.video), "-i", str(wav_tmp),
        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-shortest",
        str(block.output),
    ])
    outputs.append(block.output)
    return outputs


def run_script(path: str | Path) -> list[Path]:
    """Run a .vsl script file; returns the list of produced audio/video files."""
    path = Path(path)
    if not path.exists():
        raise VSLError(f"script not found: {path}")
    voices, blocks = parse(path.read_text(encoding="utf-8"))
    if not blocks:
        raise VSLError("script contains no say/dub blocks")
    produced: list[Path] = []
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        for block in blocks:
            produced.extend(run_block(block, voices, workdir))
    return produced
