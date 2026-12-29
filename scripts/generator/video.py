"""Videos."""

from containers import element, elementary_stream, matroska, movie, png, visual_entry, zeros
from readers import ffmpeg
from registry import fixture

# Track of raw gray pictures of 2 by 2 pixels: type (video), codec, width, height, color space
RAW_VIDEO = (
    element("83", b"\1")
    + element("86", b"V_UNCOMPRESSED")
    + element("E0", element("B0", b"\2"), element("BA", b"\2"), element("2EB524", b"Y800"))
)


@fixture("video/sample.mkv", opens=ffmpeg)
def matroska_video() -> bytes:
    """One raw picture of 2 by 2 pixels."""
    return matroska(b"matroska", RAW_VIDEO, zeros(4))


@fixture("video/sample.mp4", opens=ffmpeg)
def mpeg4_part14_video() -> bytes:
    """One picture of one pixel, encoded as PNG."""
    entry = visual_entry(b"mp4v", elementary_stream(0x6D, 4))
    return movie([b"isom"], b"vide", entry, png())
