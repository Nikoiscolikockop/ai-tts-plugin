"""VSL command-line interface.

Usage:
    vsl run script.vsl
    vsl say "Hello world." -o out.wav [--pitch 110 --speed 1.0 --timbre male]
"""

from __future__ import annotations

import argparse
import sys

from .language import VSLError, run_script
from .synth import VoiceConfig, synth_text, write_wav

__version__ = "0.1.0"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="vsl", description="Voice Script Language: from-scratch TTS.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Run a .vsl script.")
    run.add_argument("script")

    say = sub.add_parser("say", help="Speak text directly to a wav file.")
    say.add_argument("text")
    say.add_argument("-o", "--output", default="speech.wav")
    say.add_argument("--pitch", type=float, default=0.0, help="Hz (0 = timbre default)")
    say.add_argument("--speed", type=float, default=1.0)
    say.add_argument("--volume", type=float, default=1.0)
    say.add_argument("--timbre", default="male",
                     choices=["male", "female", "neutral", "child", "deep"])

    args = p.parse_args(argv)
    try:
        if args.command == "run":
            for out in run_script(args.script):
                print(f"made: {out}")
            return 0
        if args.command == "say":
            cfg = VoiceConfig(pitch=args.pitch, speed=args.speed,
                              volume=args.volume, timbre=args.timbre)
            write_wav(args.output, synth_text(args.text, cfg))
            print(f"made: {args.output}")
            return 0
    except VSLError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
