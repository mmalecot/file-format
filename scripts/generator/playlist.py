"""Playlists."""

from containers import XML
from readers import command, python
from registry import Reader, fixture


def listed(entry: str) -> Reader:
    """Returns a reader that looks for a media, its title and its duration with GNOME's parser.

    Its bindings belong to the Python of the system.
    """
    code = """
import sys, gi
gi.require_version("TotemPlParser", "1.0")
from gi.repository import TotemPlParser
parser = TotemPlParser.Parser()
show = lambda _, address, data: print(address, data.get("title"), data.get("duration"))
parser.connect("entry-parsed", show)
parser.parse(f"file://{sys.argv[1]}", False)
"""
    return command("/usr/bin/python3", "-c", code, "{}", output=f"/hello.mp3 {entry}")


ADVANCED_STREAM = (
    '<asx version="3.0"><title>Fixture</title>'
    '<entry><title>Hello</title><ref href="hello.mp3"/></entry></asx>\n'
)


@fixture("playlist/advanced_stream_redirector_1.asx", opens=listed("Hello None"))
def advanced_stream_redirector() -> bytes:
    """A media."""
    return ADVANCED_STREAM.encode()


@fixture("playlist/advanced_stream_redirector_2.asx", opens=listed("Hello None"))
def advanced_stream_redirector_with_declaration() -> bytes:
    """A media, after an XML declaration."""
    return (XML + ADVANCED_STREAM).encode()


@fixture("playlist/mp3_url.m3u", opens=listed("Hello None"))
def mp3_url() -> bytes:
    """A media of one second."""
    return b"#EXTM3U\n#EXTINF:1,Hello\nhello.mp3\n"


# Validates a document with the schema of the specification.
SCHEMA = "https://raw.githubusercontent.com/MPEGGroup/DASHSchema/6th-Ed/DASH-MPD.xsd"
presented = python(
    f"import xmlschema; xmlschema.validate(path, '{SCHEMA}', defuse='never')", "xmlschema"
)
MEDIA_PRESENTATION = (
    '<MPD xmlns="urn:mpeg:dash:schema:mpd:2011" profiles="urn:mpeg:dash:profile:full:2011"'
    ' type="static" mediaPresentationDuration="PT1S" minBufferTime="PT1S">'
    '<Period><AdaptationSet mimeType="video/mp4"><Representation id="1" bandwidth="1000">'
    "<BaseURL>hello.mp4</BaseURL></Representation></AdaptationSet></Period></MPD>\n"
)


@fixture("playlist/mpeg_dash_media_presentation_description_1.mpd", opens=presented)
def mpeg_dash_media_presentation_description() -> bytes:
    """A video of one second."""
    return MEDIA_PRESENTATION.encode()


@fixture("playlist/mpeg_dash_media_presentation_description_2.mpd", opens=presented)
def mpeg_dash_media_presentation_description_with_declaration() -> bytes:
    """A video of one second, after an XML declaration."""
    return (XML + MEDIA_PRESENTATION).encode()


@fixture("playlist/shoutcast_playlist.pls", opens=listed("Hello 1"))
def shoutcast_playlist() -> bytes:
    """A media of one second."""
    return b"[playlist]\nFile1=hello.mp3\nTitle1=Hello\nLength1=1\nNumberOfEntries=1\nVersion=2\n"


@fixture("playlist/windows_media_playlist.wpl", opens=listed("None None"))
def windows_media_playlist() -> bytes:
    """A media, whose title is not in this format."""
    return (
        b'<?wpl version="1.0"?>\n<smil><head><title>Fixture</title></head>'
        b'<body><seq><media src="hello.mp3"/></seq></body></smil>\n'
    )


shared = python(
    "import xspf_lib; [track] = xspf_lib.Playlist.parse(path); print(track.title, *track.location)",
    "xspf-lib",
    output="Hello hello.mp3",
)
SHAREABLE = (
    '<playlist version="1" xmlns="http://xspf.org/ns/0/"><trackList>'
    "<track><location>hello.mp3</location><title>Hello</title></track>"
    "</trackList></playlist>\n"
)


@fixture("playlist/xml_shareable_playlist_format_1.xspf", opens=shared)
def xml_shareable_playlist_format() -> bytes:
    """A media."""
    return SHAREABLE.encode()


@fixture("playlist/xml_shareable_playlist_format_2.xspf", opens=shared)
def xml_shareable_playlist_format_with_declaration() -> bytes:
    """A media, after an XML declaration."""
    return (XML + SHAREABLE).encode()
