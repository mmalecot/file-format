"""Fonts."""

import struct

from containers import DATE, align, pack, zeros
from readers import command, python
from registry import Reader, fixture

UNITS = 1000

# Family, style, identifier, full name, version and name for PostScript
NAMES = {1: "Fixture", 2: "Regular", 3: "Fixture", 4: "Fixture", 5: "Version 1.0", 6: "Fixture"}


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
    for identifier, text in NAMES.items():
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


def sfnt(content: dict[bytes, bytes], version: bytes = b"\0\1\0\0", start: int = 0) -> bytes:
    """Returns a font made of tables, whose names must be sorted, and its position in the file."""
    count = len(content)
    power = count.bit_length() - 1
    directory = version + pack(">HHHH", count, 16 << power, power, 16 * (count - (1 << power)))
    offset = 12 + 16 * count
    body, header = b"", 0
    for name, data in content.items():
        if name == b"head":
            header = offset + len(body)
        directory += name + pack(">III", checksum(data), start + offset + len(body), len(data))
        body += align(data, 4)
    font = directory + body
    # The header holds a correction that gives the whole font a fixed sum
    correction = pack(">I", 0xB1B0AFBA - checksum(font) & 0xFFFFFFFF)
    return font[: header + 8] + correction + font[header + 12 :]


# Checks the sums of a font, sanitizes it as the browsers do, then draws the letter A
drawn = python(
    "from fontTools.ttLib import TTFont; font = TTFont(path, checkChecksums=2, fontNumber=0);"
    "[font[name] for name in font.keys()]; import ots; ots.sanitize(path, check=True);"
    "from PIL import ImageFont; print(ImageFont.truetype(path, 40).getmask('A').getbbox())",
    *("fonttools[woff]", "opentype-sanitizer", "pillow"),
    output="(0, 0, 20, 20)",
)


@fixture("font/truetype.ttf", opens=drawn)
def truetype() -> bytes:
    """A triangle for the letter A."""
    return sfnt(tables())


@fixture("font/opentype.otf", opens=drawn)
def opentype() -> bytes:
    """A triangle for the letter A, in the format of PostScript."""

    def index(*items: bytes) -> bytes:
        """Returns a list of items, whose positions start from 1."""
        ends = [1 + sum(len(item) for item in items[:count]) for count in range(len(items) + 1)]
        return pack(">HB", len(items), 1) + bytes(ends) + b"".join(items) if items else b"\0\0"

    def operation(code: int, *values: int) -> bytes:
        """Returns an operation after its values, which are 16-bit numbers."""
        return b"".join(b"\x1c" + pack(">h", value) for value in values) + bytes([code])

    # Move, lines, end
    outline = operation(21, 0, 0) + operation(5, 500, 0, -250, 500) + operation(14)
    outlines = index(operation(14), outline)
    width = operation(20, 500)

    def before(start: int) -> bytes:
        """Returns what precedes the names of the glyphs, which begin at a given position."""
        # Box, positions of the names, of the outlines and of the default width
        top = operation(5, 0, 0, 500, 500) + operation(15, start) + operation(17, start + 3)
        top += operation(18, len(width), start + 3 + len(outlines))
        # Version, size of the header and of the positions, then no text and no common function
        return b"\1\0\4\1" + index(b"Fixture") + index(top) + index() + index()

    # List of names, which only has the letter A
    names = pack(">BH", 0, 34)
    content = tables() | {b"maxp": pack(">IH", 0x5000, 2)}
    del content[b"glyf"], content[b"loca"]
    postscript = before(len(before(0))) + names + outlines + width
    return sfnt({b"CFF ": postscript} | content, b"OTTO")


@fixture("font/truetype_collection.ttc", opens=drawn)
def truetype_collection() -> bytes:
    """The same font twice, with a triangle for the letter A."""
    size = len(sfnt(tables()))
    # Version, number and positions of the fonts
    header = b"ttcf" + pack(">IIII", 0x10000, 2, 20, 20 + size)
    return header + sfnt(tables(), start=20) + sfnt(tables(), start=20 + size)


def split(font: bytes) -> dict[bytes, tuple[int, bytes]]:
    """Returns the checksum and the content of each table of a font."""
    entries = struct.iter_unpack(">4sIII", font[12 : 12 + 16 * int.from_bytes(font[4:6])])
    return {name: (check, font[start : start + size]) for name, check, start, size in entries}


@fixture("font/web_open_font_format.woff", opens=drawn)
def web_open_font_format() -> bytes:
    """A triangle for the letter A, in tables that are not compressed."""
    font = sfnt(tables())
    content = split(font)
    directory = body = b""
    for name, (check, data) in content.items():
        # Position, compressed and original sizes, checksum
        offset = 44 + 20 * len(content) + len(body)
        directory += name + pack(">IIII", offset, len(data), len(data), check)
        body += align(data, 4)
    # Kind of font, sizes, number of tables, version, no metadata and no private data
    size = 44 + len(directory + body)
    header = b"wOFF" + font[:4] + pack(">IHHIHH", size, len(content), 0, len(font), 1, 0)
    return header + zeros(20) + directory + body


@fixture("font/web_open_font_format2.woff2", opens=drawn)
def web_open_font_format_2() -> bytes:
    """A triangle for the letter A, in a Brotli stream that is not compressed."""
    # The format has a number for each usual table, and wants the positions after the outlines
    ranks = {b"cmap": 0, b"head": 1, b"hhea": 2, b"hmtx": 3, b"maxp": 4, b"name": 5}
    ranks |= {b"OS/2": 6, b"post": 7, b"glyf": 10, b"loca": 11}
    content = tables()
    # A flag tells that the font went through a compression
    content[b"head"] = content[b"head"][:16] + pack(">H", 0x803) + content[b"head"][18:]
    font = sfnt(content)
    stored = split(font)
    directory = body = b""
    for name, rank in ranks.items():
        data = stored[name][1]
        # The outlines and their positions have a transformation by default, unlike the others
        directory += bytes([rank | 0xC0 * (rank > 7)])
        directory += bytes([0x80 | len(data) >> 7] * (len(data) > 127) + [len(data) & 127])
        body += data
    # Window of 16 bits, block that is not the last one, size less one, no compression; last block
    stream = pack("<I", len(body) - 1 << 4 | 1 << 20)[:3] + body + b"\3"
    size = 48 + len(directory + stream)
    # Kind of font, sizes, number of tables, version, no metadata and no private data
    header = b"wOF2" + font[:4] + pack(">IHH", size + -size % 4, len(ranks), 0)
    header += pack(">IIHH", len(font), len(stream), 1, 0) + zeros(20)
    return align(header + directory + stream, 4)


@fixture(
    "font/embedded_opentype.eot",
    opens=command(
        *("bun", "-e"),
        "import {Font} from 'fonteditor-core'; import {readFileSync} from 'fs';"
        "const font = Font.create(readFileSync(process.argv[1]), {type: 'eot'}).get();"
        "console.log(font.name.fontFamily, font.glyf[1].contours[0].length)",
        "{}",
        output="Fixture 3",
    ),
)
def embedded_opentype() -> bytes:
    """A triangle for the letter A, in a font that is neither compressed nor encrypted."""
    content = tables()
    font = sfnt(content)
    metrics = content[b"OS/2"]
    # Flags, classification, character set (default), italic, weight, embedding, signature
    header = pack("<I", 0) + metrics[32:42] + pack("<BBIHH", 1, 0, 400, 0, 0x504C)
    # Unicode ranges and code pages, correction of the sum, reserved fields
    header += pack(
        "<6I", *struct.unpack(">4I", metrics[42:58]), *struct.unpack(">2I", metrics[78:86])
    )
    header += pack("<I", *struct.unpack(">I", split(font)[b"head"][1][8:12])) + zeros(16)
    # Family, style, version, full name, then addresses of the sites that can use the font (any)
    for text in (NAMES[1], NAMES[2], NAMES[5], NAMES[4], ""):
        name = text.encode("utf-16-le")
        header += pack("<HH", 0, len(name)) + name
    return pack("<III", 12 + len(header + font), len(font), 0x20001) + header + font


@fixture(
    "font/figlet_font.flf",
    opens=python(
        "from pyfiglet import Figlet; print(Figlet(path.removesuffix('.flf')).renderText('Hello'))",
        "pyfiglet",
        output="Hello",
    ),
)
def figlet_font() -> bytes:
    """Letters that are drawn by themselves."""
    # Signature, hard blank, height, baseline, longest line, layout, comments, direction, layout,
    # number of additional letters
    lines = ["flf2a$ 1 1 3 -1 1 0 0 0", "Fixture"]
    # Printable characters of ASCII, then the German letters, here without their accents
    for letter in [*map(chr, range(32, 127)), *"AOUaous"]:
        # Two marks end each letter, and must differ from it
        lines.append(letter.replace(" ", "$") + ("##" if letter == "@" else "@@"))
    return "\n".join([*lines, ""]).encode()


@fixture(
    "font/glyphs.glyphs",
    opens=python(
        "import glyphsLib; font = glyphsLib.to_ufos(glyphsLib.GSFont(path))[0];"
        "print(font.info.familyName, font['A'].getBounds(font))",
        "glyphslib",
        output="Fixture BoundingBox(xMin=0, yMin=0, xMax=500, yMax=500)",
    ),
)
def glyphs() -> bytes:
    """A triangle for the letter A, in version 3 of the format."""
    return b"""\
{
.appVersion = "3343";
.formatVersion = 3;
date = "2026-01-01 00:00:00 +0000";
familyName = Fixture;
fontMaster = (
{
id = m01;
name = Regular;
}
);
glyphs = (
{
glyphname = A;
layers = (
{
layerId = m01;
shapes = (
{
closed = 1;
nodes = (
(0,0,l),
(500,0,l),
(250,500,l)
);
}
);
width = 500;
}
);
unicode = 65;
}
);
unitsPerEm = 1000;
versionMajor = 1;
versionMinor = 0;
}
"""


def bmfont(package: str) -> Reader:
    """Returns a reader that parses a bitmap font with a package of npm."""
    return command(
        *("bun", "-e"),
        f"import parse from {package!r}; import {{readFileSync}} from 'fs';"
        "const {info, common, pages, chars} = parse(readFileSync(process.argv[1]));"
        "console.log(info.face, common.scaleW, pages[0], chars[0].id, chars[0].xadvance)",
        "{}",
        output="Fixture 1 fixture.png 65 2",
    )


@fixture("font/bmfont_ascii.fnt", opens=bmfont("parse-bmfont-ascii"))
def bmfont_ascii() -> bytes:
    """A pixel for the letter A, whose image is another file."""
    return b"""\
info face="Fixture" size=1 bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=1 \
padding=0,0,0,0 spacing=0,0 outline=0
common lineHeight=1 base=1 scaleW=1 scaleH=1 pages=1 packed=0 \
alphaChnl=0 redChnl=4 greenChnl=4 blueChnl=4
page id=0 file="fixture.png"
chars count=1
char id=65 x=0 y=0 width=1 height=1 xoffset=0 yoffset=0 xadvance=2 page=0 chnl=15
"""


@fixture("font/bmfont_binary.fnt", opens=bmfont("parse-bmfont-binary"))
def bmfont_binary() -> bytes:
    """A pixel for the letter A, whose image is another file."""

    def block(kind: int, data: bytes) -> bytes:
        return pack("<BI", kind, len(data)) + data

    # Size, flags (Unicode), character set, stretching, sampling, padding, spacing, outline, name
    font = block(1, pack("<hBBHBIHB", 1, 2, 0, 100, 1, 0, 0, 0) + b"Fixture\0")
    # Height of the lines, baseline, size and number of the images, flags, use of the channels
    font += block(2, pack("<HHHHHBBBBB", 1, 1, 1, 1, 1, 0, 0, 4, 4, 4))
    font += block(3, b"fixture.png\0")
    # Character, position, size, offset, advance, image, channels (all)
    return b"BMF\3" + font + block(4, pack("<IHHHHhhhBB", 65, 0, 0, 1, 1, 0, 0, 2, 0, 15))
