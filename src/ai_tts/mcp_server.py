"""MCP server: exposes TTS tools to any MCP-capable AI assistant.

Install the extra with:  pip install "ai-tts-plugin[mcp]"
Run with:                aitts-mcp
"""

from __future__ import annotations

from . import core


def _build_server():
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("ai-tts")

    @mcp.tool()
    def tts_say(
        text: str,
        output_path: str = "tts.mp3",
        voice: str = core.DEFAULT_VOICE,
        rate: str = "+0%",
    ) -> str:
        """Generate an mp3 of spoken text. Returns the path to the mp3 file."""
        return str(core.tts_to_mp3(text, output_path, voice=voice, rate=rate))

    @mcp.tool()
    def tts_dub_video(
        text: str,
        video_path: str,
        output_path: str = "",
        voice: str = core.DEFAULT_VOICE,
        keep_original_audio: bool = False,
    ) -> str:
        """Narrate an mp4 video: generate TTS speech and write a new mp4 with it."""
        if not output_path:
            output_path = video_path.rsplit(".", 1)[0] + "_tts.mp4"
        return str(
            core.dub_video(
                text, video_path, output_path,
                voice=voice, keep_original_audio=keep_original_audio,
            )
        )

    @mcp.tool()
    def tts_list_voices(language: str = "en") -> str:
        """List available TTS voices, filtered by language code like 'en' or 'de'."""
        import json

        return json.dumps(core.list_voices(language), indent=2)

    return mcp


def main() -> None:
    _build_server().run()


if __name__ == "__main__":
    main()
