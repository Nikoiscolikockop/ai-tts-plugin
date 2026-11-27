"""Command-line interface: usable directly by humans or scripted by any AI agent."""

from __future__ import annotations

import argparse
import json
import sys

from . import DEFAULT_VOICE, __version__, core


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="aitts",
        description="AI-friendly TTS plugin: text -> mp3, or narrate an mp4.",
    )
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)

    def common(s):
        s.add_argument("--voice", default=DEFAULT_VOICE, help="Voice name (see: aitts voices)")
        s.add_argument("--rate", default="+0%", help='Speaking rate, e.g. "+20%%" or "-10%%"')
        s.add_argument("--volume", default="+0%", help='Volume, e.g. "+20%%"')

    say = sub.add_parser("say", help="Synthesize text to an mp3 file.")
    common(say)
    say.add_argument("text", help="Text to speak (or use --text-file)")
    say.add_argument("output", nargs="?", default="tts.mp3", help="Output mp3 path")
    say.add_argument("--text-file", help="Read text from this file instead")

    dub = sub.add_parser("dub", help="Narrate an mp4: replace or overlay its audio with TTS.")
    common(dub)
    dub.add_argument("video", help="Input mp4")
    dub.add_argument("output", nargs="?", default=None, help="Output mp4 (default: *_tts.mp4)")
    dub.add_argument("text", nargs="?", help="Text to speak")
    dub.add_argument("--text-file", help="Read text from this file instead")
    dub.add_argument(
        "--keep-audio", action="store_true",
        help="Mix TTS over the original audio instead of replacing it",
    )

    sub.add_parser("voices", help="List available voices.")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "voices":
            rows = core.list_voices()
            print(json.dumps(rows, indent=2))
            return 0

        text = args.text or ""
        if getattr(args, "text_file", None):
            with open(args.text_file, encoding="utf-8") as f:
                text = f.read()
        if not text.strip():
            print("error: no text provided", file=sys.stderr)
            return 2

        if args.command == "say":
            out = core.tts_to_mp3(
                text, args.output or "tts.mp3",
                voice=args.voice, rate=args.rate, volume=args.volume,
            )
            print(f"audio: {out}")
            return 0

        if args.command == "dub":
            if not args.output:
                stem = args.video.rsplit(".", 1)[0]
                args.output = f"{stem}_tts.mp4"
            out = core.dub_video(
                text, args.video, args.output,
                voice=args.voice, rate=args.rate, volume=args.volume,
                keep_original_audio=args.keep_audio,
            )
            print(f"video: {out}")
            return 0
    except core.TTSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
