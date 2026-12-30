"""Subtitles."""

from itertools import batched

from containers import CREATOR, XML, box, element, matroska, movie, pack, zeros
from readers import command, python
from registry import Reader, fixture


def extracted(times: str = "00:00.000 --> 00:01.000") -> Reader:
    """Returns a reader that extracts the text of a file with FFmpeg, and the times that show it."""
    options = ["-nostdin", "-v", "error", "-i", "{}", "-map", "0", "-f", "webvtt", "-"]
    return command("ffmpeg", *options, output=f"{times}\nHello", quiet=True)


@fixture("subtitle/matroska_subtitles.mks", opens=extracted())
def matroska_subtitles() -> bytes:
    """A text shown for one second."""
    # Type (subtitles), codec (text), duration of each block in nanoseconds
    track = element("83", b"\x11") + element("86", b"S_TEXT/UTF8")
    track += element("23E383", pack(">I", 1_000_000_000))
    return matroska(b"matroska", track, b"Hello")


@fixture("subtitle/mpeg4_part14_subtitles.mp4", opens=extracted())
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


def script(plus: str, style: dict[str, object], field: str, value: str) -> bytes:
    """Returns a Sub Station Alpha script that shows a text for one second.

    The versions 4.00 and 4.00+ differ by the fields of their styles, and by the first one of texts.
    """
    style = {"Name": "Default", "Fontname": "Arial", "Fontsize": 20} | style
    lines = ["[Script Info]", "Title: Fixture", f"ScriptType: v4.00{plus}"]
    lines += ["PlayResX: 384", "PlayResY: 288", ""]
    lines += [f"[V4{plus} Styles]", f"Format: {', '.join(style)}"]
    lines += [f"Style: {','.join(map(str, style.values()))}", "", "[Events]"]
    lines += [f"Format: {field}, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    lines += [f"Dialogue: {value},0:00:00.00,0:00:01.00,Default,,0000,0000,0000,,Hello", ""]
    # The specification asks for text files of DOS
    return "\r\n".join(lines).encode()


# Reads the title, the styles and the texts of a script.
substation = python(
    "import pysubs2; script = pysubs2.load(path); [text] = script; print(script.format,"
    " script.info['Title'], *script.styles, text.start, text.end, text.text)",
    "pysubs2",
    output="Fixture Default 0 1000 Hello",
)
WHITE, BLACK = "&H00FFFFFF", "&H00000000"


@fixture("subtitle/sub_station_alpha_1.ass", opens=substation)
def advanced_sub_station_alpha() -> bytes:
    """A text shown for one second, in a script of version 4.00+, after a byte order mark."""
    style = {"PrimaryColour": WHITE, "SecondaryColour": WHITE, "OutlineColour": BLACK}
    style |= {"BackColour": BLACK, "Bold": 0, "Italic": 0, "Underline": 0, "StrikeOut": 0}
    style |= {"ScaleX": 100, "ScaleY": 100, "Spacing": 0, "Angle": 0, "BorderStyle": 1}
    style |= {"Outline": 1, "Shadow": 0, "Alignment": 2, "MarginL": 10, "MarginR": 10}
    return b"\xef\xbb\xbf" + script("+", style | {"MarginV": 10, "Encoding": 0}, "Layer", "0")


@fixture("subtitle/sub_station_alpha_2.ass", opens=substation)
def sub_station_alpha() -> bytes:
    """A text shown for one second, in a script of version 4.00."""
    style = {"PrimaryColour": 0xFFFFFF, "SecondaryColour": 0xFFFFFF, "TertiaryColour": 0}
    style |= {"BackColour": 0, "Bold": 0, "Italic": 0, "BorderStyle": 1, "Outline": 1}
    style |= {"Shadow": 0, "Alignment": 2, "MarginL": 10, "MarginR": 10, "MarginV": 10}
    return script("", style | {"AlphaLevel": 0, "Encoding": 0}, "Marked", "Marked=0")


def captions(codes: bytes) -> bytes:
    """Returns codes of the closed captions of television, whose bytes have an odd parity."""
    return bytes(code | (code.bit_count() + 1) % 2 << 7 for code in codes)


# Loading of a text, first column of the last row, text, display, then its removal: every command
# is repeated, as on television
SHOWN = captions(b"\x14\x20\x14\x20\x14\x70\x14\x70Hello\0\x14\x2f\x14\x2f")
ERASED = captions(b"\x14\x2c\x14\x2c")


@fixture(
    "subtitle/scenarist_closed_caption.scc",
    opens=python(
        "from ttconv.scc import reader; from ttconv.srt import writer;"
        " print(writer.from_model(reader.to_model(open(path).read())))",
        "ttconv",
        output="--> 00:00:01,001\nHello",
    ),
)
def scenarist_closed_caption() -> bytes:
    """A text loaded, shown, then erased after one second."""
    times = {"00:00:00:00": SHOWN, "00:00:01:00": ERASED}
    lines = [f"{time}\t{codes.hex(' ', 2)}\n" for time, codes in times.items()]
    return "\n".join(["Scenarist_SCC V1.0\n", *lines]).encode()


# The owner of the format permits its use when each file includes this text.
MACCAPTION = f"""File Format=MacCaption_MCC V1.0

{"/" * 83}
// Computer Prompting and Captioning Company
// Ancillary Data Packet Transfer File
//
// Permission to generate this format is granted provided that
//   1. This ANC Transfer file format is used on an as-is basis and no warranty is given, and
//   2. This entire descriptive information text is included in a generated .mcc file.
//
// General file format:
//   HH:MM:SS:FF(tab)[Hexadecimal ANC data in groups of 2 characters]
//     Hexadecimal data starts with the Ancillary Data Packet DID (Data ID defined in S291M)
//       and concludes with the Check Sum following the User Data Words.
//     Each time code line must contain at most one complete ancillary data packet.
//     To transfer additional ANC Data successive lines may contain identical time code.
//     Time Code Rate=[24, 25, 30, 30DF, 50, 60]
//
//   ANC data bytes may be represented by one ASCII character according to the following schema:
//     G  FAh 00h 00h
//     H  2 x (FAh 00h 00h)
//     I  3 x (FAh 00h 00h)
//     J  4 x (FAh 00h 00h)
//     K  5 x (FAh 00h 00h)
//     L  6 x (FAh 00h 00h)
//     M  7 x (FAh 00h 00h)
//     N  8 x (FAh 00h 00h)
//     O  9 x (FAh 00h 00h)
//     P  FBh 80h 80h
//     Q  FCh 80h 80h
//     R  FDh 80h 80h
//     S  96h 69h
//     T  61h 01h
//     U  E1h 00h 00h 00h
//     Z  00h
//
{"/" * 83}

UUID=00000000-0000-0000-0000-000000000000
Creation Program={CREATOR}
Creation Date=Thursday, January 1, 2026
Creation Time=00:00:00
Time Code Rate=30DF

"""


@fixture("subtitle/maccaption_closed_caption.mcc", opens=extracted("00:00.234 --> 00:01.001"))
def maccaption_closed_caption() -> bytes:
    """A text loaded, shown, then erased after one second."""
    lines = []
    for second, codes in enumerate([SHOWN, ERASED]):
        for picture, pair in enumerate(batched(codes, 2)):
            number = pack(">H", len(lines))
            # Identifier, size, pictures per second (29.97), flags, number, 20 groups of captions:
            # the ones of the two fields, then empty ones, then the number again
            packet = b"\x96\x69\x49\x4f\x43" + number + b"\x72\xf4\xfc" + bytes(pair)
            packet += b"\xfd\x80\x80" + b"\xfa\0\0" * 18 + b"\x74" + number
            packet += bytes([-sum(packet) % 256])
            # Two identifiers and size of the packet, then checksum
            packet = pack("3B", 0x61, 1, len(packet)) + packet
            packet += bytes([sum(packet) % 256])
            # One letter stands for 9 empty groups
            data = packet.hex().upper().replace("FA0000" * 9, "O")
            lines += [f"00:00:{second:02}:{picture:02}\t{data}\n"]
    return "".join([MACCAPTION, *lines]).encode()


@fixture(
    "subtitle/synchronized_accessible_media_interchange.smi",
    opens=python(
        "from pycaption import SAMIReader; captions = SAMIReader().read(open(path).read());"
        " [text] = captions.get_captions('en-US'); print(text.end, text.get_text())",
        "pycaption",
        output="1000000 Hello",
    ),
)
def synchronized_accessible_media_interchange() -> bytes:
    """A text shown for one second."""
    style = ".ENUSCC { Name: English; lang: en-US; SAMIType: CC; }"
    head = f'<TITLE>Fixture</TITLE>\n<STYLE TYPE="text/css"><!--\n{style}\n--></STYLE>'
    body = "<SYNC Start=0><P Class=ENUSCC>Hello\n<SYNC Start=1000><P Class=ENUSCC>&nbsp;"
    return f"<SAMI>\n<HEAD>\n{head}\n</HEAD>\n<BODY>\n{body}\n</BODY>\n</SAMI>\n".encode()


# Reads the title and the lines of lyrics.
lyrics = python(
    "import pylrc; lyrics = pylrc.parse(open(path).read());"
    " print(lyrics.title, *(f'{line.time} {line.text}' for line in lyrics))",
    "pylrc",
    output="0.0 Hello 1.0",
)


@fixture("subtitle/lrc_1.lrc", opens=lyrics)
def lrc() -> bytes:
    """A line shown for one second, after a title."""
    return b"[ti:Fixture]\n[00:00.00]Hello\n[00:01.00]\n"


@fixture("subtitle/lrc_2.lrc", opens=lyrics)
def lrc_without_title() -> bytes:
    """A line shown for one second."""
    return b"[00:00.00]Hello\n[00:01.00]\n"
