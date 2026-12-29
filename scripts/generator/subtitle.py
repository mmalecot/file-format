"""Subtitles."""

from containers import CREATOR, XML, box, element, matroska, movie, pack, zeros
from readers import command, python
from registry import fixture

# Extracts the text of a media file with FFmpeg.
extracted = command(
    *("ffmpeg", "-nostdin", "-v", "error", "-i", "{}", "-map", "0", "-f", "webvtt", "-"),
    output="00:00.000 --> 00:01.000\nHello",
    quiet=True,
)


@fixture("subtitle/matroska_subtitles.mks", opens=extracted)
def matroska_subtitles() -> bytes:
    """A text shown for one second."""
    # Type (subtitles), codec (text), duration of each block in nanoseconds
    track = element("83", b"\x11") + element("86", b"S_TEXT/UTF8")
    track += element("23E383", pack(">I", 1_000_000_000))
    return matroska(b"matroska", track, b"Hello")


@fixture("subtitle/mpeg4_part14_subtitles.mp4", opens=extracted)
def mpeg4_part14_subtitles() -> bytes:
    """A text shown for one second, as 3GPP Timed Text."""
    # Reference of the data, flags, centered at the bottom, black background, box (whole picture)
    entry = zeros(6) + pack(">HIbbI4h", 1, 0, 1, -1, 0xFF, 0, 0, 0, 0)
    # First and last characters of the style, font, face, size, white color
    entry += pack(">HHHBBI", 0, 0, 1, 0, 18, 0xFFFFFFFF)
    # Number of fonts, identifier, length of the name
    fonts = box(b"ftab", pack(">HHB", 1, 1, 5) + b"Serif")
    return movie([b"isom"], b"sbtl", box(b"tx3g", entry, fonts), pack(">H", 5) + b"Hello")


@fixture(
    "subtitle/subrip_text.srt",
    opens=python(
        "import srt; [text] = srt.parse(open(path).read()); print(text.end, text.content)",
        "srt",
        output="0:00:01 Hello",
    ),
)
def subrip_text() -> bytes:
    """A text shown for one second."""
    return b"1\n00:00:00,000 --> 00:00:01,000\nHello\n"


# Converts a document to SubRip.
timed_text = python(
    "import xml.etree.ElementTree as tree; from ttconv.imsc import reader; from ttconv.srt import"
    " writer; print(writer.from_model(reader.to_model(tree.parse(path))))",
    "ttconv",
    output="00:00:00,000 --> 00:00:01,000\nHello",
)
TIMED_TEXT = (
    '<tt xmlns="http://www.w3.org/ns/ttml" xml:lang="en">'
    '<body><div><p begin="0s" end="1s">Hello</p></div></body></tt>\n'
)


@fixture("subtitle/timed_text_markup_language_1.ttml", opens=timed_text)
def timed_text_markup_language() -> bytes:
    """A text shown for one second."""
    return TIMED_TEXT.encode()


@fixture("subtitle/timed_text_markup_language_2.ttml", opens=timed_text)
def timed_text_markup_language_with_declaration() -> bytes:
    """A text shown for one second, after an XML declaration."""
    return (XML + TIMED_TEXT).encode()


# The command line of Subtitle Edit names a format only when it reads texts in the file. It comes
# from https://github.com/SubtitleEdit/subtitleedit/releases
universal = command("seconv", "info", "{}", output="Universal Subtitle Format")
UNIVERSAL_SUBTITLES = (
    '<USFSubtitles version="1.0">'
    f"<metadata><title>Fixture</title><author><name>{CREATOR}</name></author>"
    '<language code="eng">English</language></metadata>'
    '<subtitles><language code="eng">English</language>'
    '<subtitle start="00:00:00.000" stop="00:00:01.000"><text>Hello</text></subtitle>'
    "</subtitles></USFSubtitles>\n"
)


@fixture("subtitle/universal_subtitle_format_1.usf", opens=universal)
def universal_subtitle_format() -> bytes:
    """A text shown for one second."""
    return UNIVERSAL_SUBTITLES.encode()


@fixture("subtitle/universal_subtitle_format_2.usf", opens=universal)
def universal_subtitle_format_with_declaration() -> bytes:
    """A text shown for one second, after an XML declaration."""
    return (XML + UNIVERSAL_SUBTITLES).encode()


@fixture(
    "subtitle/web_video_text_tracks.vtt",
    opens=python(
        "import webvtt; [text] = webvtt.read(path); print(text.end, text.text)",
        "webvtt-py",
        output="00:00:01.000 Hello",
    ),
)
def web_video_text_tracks() -> bytes:
    """A text shown for one second."""
    return b"WEBVTT\n\n00:00.000 --> 00:01.000\nHello\n"
