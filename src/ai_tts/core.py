"""Core TTS logic: text -> mp3, and text+mp4 -> narrated mp4.

Uses `edge-tts` (Microsoft Edge neural voices, no API key required) for
speech synthesis and `ffmpeg` for muxing audio into video.
"""

from __future__ import annotations

import asyncio
import shutil
import subprocess
import tempfile
from pathlib import Path

import edge_tts

DEFAULT_VOICE = "en-US-AriaNeural"


class TTSError(RuntimeError):
    """Raised when TTS synthesis or video muxing fails."""


def _find_ffmpeg() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise TTSError(
            "ffmpeg not found. Install it (e.g. `winget install ffmpeg` or "
            "`choco install ffmpeg`) and make sure it is on PATH."
        )
    return ffmpeg


def tts_to_mp3(
    text: str,
    output_path: str | Path,
    voice: str = DEFAULT_VOICE,
    rate: str = "+0%",
    volume: str = "+0%",
) -> Path:
    """Synthesize `text` to an mp3 file at `output_path`. Returns the path."""
    output_path = Path(output_path).with_suffix(".mp3")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    async def _synth() -> None:
        communicate = edge_tts.Communicate(text, voice, rate=rate, volume=volume)
        await communicate.save(str(output_path))

    try:
        asyncio.run(_synth())
    except Exception as exc:  # noqa: BLE001 - surface edge-tts/network errors clearly
        raise TTSError(f"TTS synthesis failed: {exc}") from exc

    if not output_path.exists() or output_path.stat().st_size == 0:
        raise TTSError(f"TTS produced no audio at {output_path}")
    return output_path


def dub_video(
    text: str,
    video_path: str | Path,
    output_path: str | Path,
    voice: str = DEFAULT_VOICE,
    rate: str = "+0%",
    volume: str = "+0%",
    keep_original_audio: bool = False,
) -> Path:
    """Narrate an mp4: synthesize `text` and write a new mp4 with the TTS audio.

    If `keep_original_audio` is True, the TTS track is layered over the
    video's existing audio (TTS louder). Otherwise the original audio is
    replaced entirely.
    """
    video_path = Path(video_path)
    if not video_path.exists():
        raise TTSError(f"Video not found: {video_path}")

    output_path = Path(output_path).with_suffix(".mp4")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = _find_ffmpeg()

    with tempfile.TemporaryDirectory() as tmp:
        tts_audio = tts_to_mp3(
            text, Path(tmp) / "tts.mp3", voice=voice, rate=rate, volume=volume
        )
        if keep_original_audio:
            # Mix TTS over existing audio; TTS is louder than the original.
            args = [
                "-i", str(video_path),
                "-i", str(tts_audio),
                "-filter_complex",
                "[1:a]volume=2.0[tts];[0:a]volume=0.5[orig];"
                "[tts][orig]amix=inputs=2:duration=first:dropout_transition=0[aout]",
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy",
            ]
        else:
            args = [
                "-i", str(video_path),
                "-i", str(tts_audio),
                "-map", "0:v", "-map", "1:a",
                "-c:v", "copy",
                "-shortest",
            ]
        cmd = [ffmpeg, "-y", *args, str(output_path)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise TTSError(f"ffmpeg failed:\n{result.stderr[-2000:]}")

    return output_path


def generate(
    text: str,
    output_path: str | Path,
    video_path: str | Path | None = None,
    voice: str = DEFAULT_VOICE,
    rate: str = "+0%",
    volume: str = "+0%",
    keep_original_audio: bool = False,
) -> Path:
    """One-call entry point for AI-written code.

    - output ending in .mp3 (or .wav/.m4a): just generate TTS audio.
    - output ending in .mp4 (or any video container): requires `video_path`;
      writes a new mp4 whose audio track is the TTS narration.
    """
    output_path = Path(output_path)
    ext = output_path.suffix.lower()
    video_exts = {".mp4", ".mkv", ".mov", ".avi", ".webm"}
    if ext in video_exts or video_path is not None:
        if video_path is None:
            raise TTSError(
                f"Output '{output_path.name}' is a video: pass the source mp4 as video_path."
            )
        return dub_video(
            text, video_path, output_path,
            voice=voice, rate=rate, volume=volume,
            keep_original_audio=keep_original_audio,
        )
    return tts_to_mp3(text, output_path, voice=voice, rate=rate, volume=volume)


def list_voices(language: str | None = None) -> list[dict]:
    """List available voices, optionally filtered by language (e.g. 'en', 'de')."""
    voices = asyncio.run(edge_tts.list_voices())
    if language:
        voices = [v for v in voices if v["Locale"].lower().startswith(language.lower())]
    return [
        {"voice": v["ShortName"], "locale": v["Locale"], "gender": v["Gender"]}
        for v in voices
    ]
