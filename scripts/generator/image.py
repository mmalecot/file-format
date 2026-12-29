"""Images."""

from containers import pack, png, png_chunk, zeros, zlib_stream
from readers import magick, python
from registry import fixture


def animation(*before: bytes) -> bytes:
    """Returns an animated PNG of two frames, with chunks before its animation control."""

    def frame(sequence: int) -> bytes:
        # Size, position, delay (1 second), disposal and blending
        return png_chunk(b"fcTL", pack(">IIIIIHHBB", sequence, 1, 1, 0, 0, 1, 1, 0, 0))

    control = png_chunk(b"acTL", pack(">II", 2, 0))
    second = frame(1) + png_chunk(b"fdAT", pack(">I", 2) + zlib_stream(b"\0\xff"))
    return png(*before, control, frame(0), after=second)


two_frames = python(
    "from PIL import Image; image = Image.open(path); image.seek(1); image.load();"
    "print(image.n_frames, 'frames')",
    "pillow",
    output="2 frames",
)


@fixture("image/sample1.apng", opens=two_frames)
def animated_png() -> bytes:
    """Two frames of one pixel."""
    return animation()


@fixture("image/sample2.apng", opens=two_frames)
def animated_png_with_resolution() -> bytes:
    """Two frames of one pixel, after the resolution that FFmpeg and other programs write."""
    return animation(png_chunk(b"pHYs", pack(">IIB", 2835, 2835, 1)))


@fixture("image/sample.jpg", opens=magick)
def jpeg() -> bytes:
    """One gray pixel, with the smallest tables that can describe it."""

    def segment(marker: int, data: bytes) -> bytes:
        return bytes([0xFF, marker]) + pack(">H", len(data) + 2) + data

    def codes(table: int) -> bytes:
        """Returns a Huffman table with one code of one bit, for the value 0."""
        return segment(0xC4, bytes([table << 4, 1]) + zeros(16))

    quantization = segment(0xDB, b"\0" + b"\1" * 64)
    frame = segment(0xC0, pack(">BHHB", 8, 1, 1, 1) + b"\1\x11\0")
    scan = segment(0xDA, bytes([1, 1, 0, 0, 63, 0]))
    # One bit for the average, one for the end of the block, then ones up to the next byte
    data = b"\x3f"
    return b"\xff\xd8" + quantization + frame + codes(0) + codes(1) + scan + data + b"\xff\xd9"


@fixture("image/sample.png", opens=magick)
def portable_network_graphics() -> bytes:
    """One gray pixel."""
    return png()
