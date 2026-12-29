"""Fonts."""

import struct

from containers import DATE, align, pack, zeros
from readers import python
from registry import fixture

UNITS = 1000


def checksum(data: bytes) -> int:
    """Returns the sum of the 32-bit words of a table or of a font."""
    data = align(data, 4)
    return sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xFFFFFFFF


def triangle() -> bytes:
    """Returns the outline of a triangle, with its bounding box."""
    outline = pack(">5h", 1, 0, 0, 500, 500)
    # Last point, no instruction, points on the curve, horizontal and then vertical moves
    outline += pack(">HH", 2, 0) + b"\1\1\1" + pack(">6h", 0, 500, -250, 0, 0, 500)
    return align(outline, 4)


def tables() -> dict[bytes, bytes]:
    """Returns the tables of a font with an empty glyph and a triangle for the letter A."""
    names, records = b"", b""
    for identifier, text in {
        1: "Fixture",
        2: "Regular",
        3: "Fixture",
        4: "Fixture",
        6: "Fixture",
    }.items():
        name = text.encode("utf-16-be")
        # Platform (Windows), encoding (Unicode), language (English), meaning, size and offset
        records += pack(">6H", 3, 1, 0x409, identifier, len(name), len(names))
        names += name
    # Version, average width, weight, width, embedding, positions of the subscripts and so on
    metrics = pack(">HhHHH", 4, 500, 400, 5, 0) + pack(">11h", *[100] * 10, 0) + zeros(10)
    # Unicode ranges, vendor, style, first and last characters, ascent, descent, gap
    metrics += (
        pack(">4I", 1, 0, 0, 0) + b"NONE" + pack(">HHHhhhHH", 0x40, 65, 65, 500, 0, 0, 500, 0)
    )
    metrics += pack(">IIhhHHH", 1, 0, 0, 500, 0, 32, 0)
    # Segments that map the letter A to the second glyph, and the mandatory last one
    segments = pack(">HHHHHHHHH", 65, 0xFFFF, 0, 65, 0xFFFF, 1 - 65 & 0xFFFF, 1, 0, 0)
    characters = pack(">HHHHI", 0, 1, 3, 1, 12) + pack(">7H", 4, 32, 0, 4, 4, 1, 0) + segments
    # Version, revision, checksum, magic number, flags, units, dates since 1904, bounding box
    date = DATE + 2_082_844_800
    header = pack(">IIIIHHQQ", 0x10000, 0x10000, 0, 0x5F0F3CF5, 3, UNITS, date, date)
    header += pack(">4hHHhhh", 0, 0, 500, 500, 0, 8, 2, 0, 0)
    outline = triangle()
    return {
        b"OS/2": metrics,
        b"cmap": characters,
        b"glyf": outline,
        b"head": header,
        b"hhea": pack(">I3hH11hH", 0x10000, 500, 0, 0, 500, 0, 0, 500, 1, *[0] * 7, 2),
        b"hmtx": pack(">HhHh", 500, 0, 500, 0),
        b"loca": pack(">HHH", 0, 0, len(outline) // 2),
        b"maxp": pack(">I14H", 0x10000, 2, 3, 1, 0, 0, 2, *[0] * 8),
        b"name": pack(">HHH", 0, len(records) // 12, 6 + len(records)) + records + names,
        b"post": pack(">IihhI4I", 0x30000, 0, 0, 0, 0, *[0] * 4),
    }


def sfnt(content: dict[bytes, bytes], version: bytes = b"\0\1\0\0") -> bytes:
    """Returns a font made of tables, whose names must be sorted."""
    count = len(content)
    power = count.bit_length() - 1
    directory = version + pack(">HHHH", count, 16 << power, power, 16 * (count - (1 << power)))
    offset = 12 + 16 * count
    body, header = b"", 0
    for name, data in content.items():
        if name == b"head":
            header = offset + len(body)
        directory += name + pack(">III", checksum(data), offset + len(body), len(data))
        body += align(data, 4)
    font = directory + body
    # The header holds a correction that gives the whole font a fixed sum
    correction = pack(">I", 0xB1B0AFBA - checksum(font) & 0xFFFFFFFF)
    return font[: header + 8] + correction + font[header + 12 :]


drawn = python(
    "from fontTools.ttLib import TTFont; font = TTFont(path); [font[name] for name in font.keys()];"
    "from PIL import ImageFont; print(ImageFont.truetype(path, 40).getmask('A').getbbox())",
    *("fonttools", "pillow"),
    output="(0, 0, 20, 20)",
)


@fixture("font/sample.ttf", opens=drawn)
def truetype() -> bytes:
    """A triangle for the letter A."""
    return sfnt(tables())
