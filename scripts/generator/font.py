"""Fonts."""

import json
import struct
from itertools import accumulate

from containers import DATE, align, pack, zeros
from executable import with_stub
from readers import command, every, python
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
    "font/figfont.flf",
    opens=python(
        "from pyfiglet import Figlet; print(Figlet(path.removesuffix('.flf')).renderText('Hello'))",
        "pyfiglet",
        output="Hello",
    ),
)
def figfont() -> bytes:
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


@fixture(
    "font/spline_font_database.sfd",
    opens=python(
        "from sfdLib.parser import SFDParser; from ufoLib2 import Font; font = Font();"
        "SFDParser(path, font).parse(); print(font.info.familyName, font['A'].getBounds(font))",
        *("sfdlib", "ufolib2"),
        output="Fixture BoundingBox(xMin=0.0, yMin=0.0, xMax=500.0, yMax=500.0)",
    ),
)
def spline_font_database() -> bytes:
    """A triangle for the letter A."""
    return b"""\
SplineFontDB: 3.2
FontName: Fixture
FullName: Fixture
FamilyName: Fixture
Weight: Regular
Version: 1.0
ItalicAngle: 0
UnderlinePosition: 0
UnderlineWidth: 0
Ascent: 800
Descent: 200
LayerCount: 2
Layer: 0 0 "Back" 1
Layer: 1 0 "Fore" 0
Encoding: ISO8859-1
BeginChars: 256 1

StartChar: A
Encoding: 65 65 0
Width: 500
LayerCount: 2
Fore
SplineSet
0 0 m 1
 250 500 l 1
 500 0 l 1
 0 0 l 1
EndSplineSet
EndChar
EndChars
EndSplineFont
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


# Fonts and metrics of PostScript

# Runs the program of a font, then measures the letter A
measured = command(
    *("gs", "-q", "-dBATCH", "-dNODISPLAY", "--permit-file-read={}", "-c"),
    "({}) (r) file .loadfont /Fixture findfont 1000 scalefont setfont"
    " 0 0 moveto (A) false charpath pathbbox 4 array astore ==",
    output="[0.0 0.0 500.0 500.0]",
)


def type1(kind: str) -> tuple[bytes, bytes, bytes]:
    """Returns the three parts of a Type 1 font: clear text, encrypted program and end.

    It has an empty glyph and a triangle for the letter A.
    """

    def encrypted(data: bytes, key: int) -> bytes:
        """Returns encrypted data, after four bytes that the readers skip."""
        result = b""
        for byte in zeros(4) + data:
            result += bytes([byte ^ key >> 8])
            key = (result[-1] + key) * 52845 + 22719 & 0xFFFF
        return result

    def operation(code: int, *values: int) -> bytes:
        """Returns an operation after its values, which are 32-bit numbers."""
        return b"".join(b"\xff" + pack(">i", value) for value in values) + bytes([code])

    clear = f"""\
%!{kind}-1.0: Fixture 1.0
9 dict begin
/FontName /Fixture def
/PaintType 0 def
/FontType 1 def
/FontMatrix [0.001 0 0 0.001 0 0] readonly def
/Encoding 256 array 0 1 255 {{1 index exch /.notdef put}} for
dup 65 /A put readonly def
/FontBBox {{0 0 500 500}} readonly def
currentdict end
currentfile eexec
""".encode()
    # Left side and width, then horizontal move, horizontal line, line and closing
    start, end = operation(13, 0, 500), operation(14)
    outline = operation(22, 0) + operation(6, 500) + operation(5, -250, 500) + operation(9)
    glyphs = b""
    for name, code in {b".notdef": start + end, b"A": start + outline + end}.items():
        data = encrypted(code, 4330)
        glyphs += b"/%b %d RD %b ND\n" % (name, len(data), data)
    program = (
        b"""\
dup /Private 7 dict dup begin
/RD {string currentfile exch readstring pop} executeonly def
/ND {noaccess def} executeonly def
/NP {noaccess put} executeonly def
/BlueValues [] def
/MinFeature {16 16} def
/password 5839 def
2 index /CharStrings 2 dict dup begin
%bend
end
readonly put
noaccess put
dup /FontName get exch definefont pop
mark currentfile closefile
"""
        % glyphs
    )
    return clear, encrypted(program, 55665), (b"0" * 64 + b"\n") * 8 + b"cleartomark\n"


@fixture("font/printer_font_ascii.pfa", opens=measured)
def printer_font_ascii() -> bytes:
    """A triangle for the letter A, with the first line that the specification asks for."""
    clear, program, end = type1("FontType1")
    rows = [program[at : at + 32].hex() for at in range(0, len(program), 32)]
    return clear + "\n".join([*rows, ""]).encode() + end


@fixture("font/printer_font_binary.pfb", opens=measured)
def printer_font_binary() -> bytes:
    """A triangle for the letter A, with the first line of the fonts of Adobe."""
    clear, program, end = type1("PS-AdobeFont")
    segments = (1, clear), (2, program), (1, end)
    # Marker, kind (text or binary data) and size of each segment, end of the file
    return b"".join(pack("<BBI", 128, *(k, len(d))) + d for k, d in segments) + b"\x80\3"


@fixture(
    "font/adobe_font_metrics.afm",
    opens=python(
        "from fontTools.afmLib import AFM; from reportlab.pdfbase.pdfmetrics import parseAFMFile;"
        "print(parseAFMFile(path)[0]['FontName'], AFM(path)['A'])",
        *("fonttools", "reportlab"),
        output="Fixture (65, 500, (0, 0, 500, 500))",
    ),
)
def adobe_font_metrics() -> bytes:
    """The width and the box of the letter A."""
    return b"""\
StartFontMetrics 4.1
FontName Fixture
FontBBox 0 0 500 500
StartCharMetrics 1
C 65 ; WX 500 ; N A ; B 0 0 500 500 ;
EndCharMetrics
EndFontMetrics
"""


@fixture(
    "font/printer_font_metrics.pfm",
    opens=every(
        command("exiftool", "-PostScriptFontName", "-Ascent", "{}", output="Fixture"),
        # Attaches the metrics to the font above, then measures the kerning
        python(
            "import freetype; font = freetype.Face(path.replace('metrics.pfm', 'binary.pfb'));"
            "font.attach_file(path); print(font.get_kerning('A', 'A', 2).x)",
            "freetype-py",
            output="-50",
        ),
    ),
)
def printer_font_metrics() -> bytes:
    """The width of the letter A, and the kerning of two of them."""
    names = b"PostScript\0", b"Fixture\0", b"Fixture\0"
    width = pack("<H", 500)
    # Number of pairs, first and second characters, distance
    kerning = pack("<HBBh", 1, 65, 65, -50)
    # Positions of the metrics, of the names, of the width, of the kerning, and size of the file
    sizes = [52, *map(len, names), len(width), len(kerning)]
    start, device, family, name, widths, pairs, size = accumulate(sizes, initial=147)
    # Version, size, copyright, type (outlines of a printer), point size, resolutions, ascent,
    # leadings
    header = pack("<HI60s7H", 256, size, b"Fixture", 129, 10, 300, 300, 500, 0, 0)
    # Italic, underlined, struck out, weight, character set, width (variable), height, pitch and
    # family, average and largest widths
    header += pack("<3BHBHHBHH", 0, 0, 0, 400, 0, 0, 1000, 49, 500, 500)
    # First, last, default and breaking characters, unused size, device, family, no bitmap
    header += pack("<4BH4I", 65, 65, 0, 0, 0, device, family, 0, 0)
    # Size, metrics, widths, no origin, kerning by pairs, no other one, name, reserved field
    header += pack("<H7I", 30, start, widths, 0, pairs, 0, name, 0)
    # Size, point size, orientation, height, scales, units, heights and depth of the letters
    header += pack("<11h", 52, 240, 0, 1000, 3, 1000, 1000, 500, 500, 500, 0)
    # Slant, positions and sizes of the indexes, then of the underlines and of the strikeout
    header += pack("<13h", 0, -500, 250, 500, 500, 100, 50, 50, 100, 25, 25, 250, 50)
    # Numbers of pairs and of the other kernings
    return header + pack("<HH", 1, 0) + b"".join(names) + width + kerning


# Bitmap fonts

BITMAP_PROPERTIES = {
    "FAMILY_NAME": "Fixture",
    "PIXEL_SIZE": 1,
    "CHARSET_REGISTRY": "ISO10646",
    "CHARSET_ENCODING": "1",
    "FONT_ASCENT": 1,
    "FONT_DESCENT": 0,
}

# Draws the letter A
dotted = python(
    "from PIL import ImageFont; font = ImageFont.truetype(path, 1);"
    "print(font.getname()[0], font.getmask('A').getbbox(), font.getlength('A'))",
    "pillow",
    output="Fixture (0, 0, 1, 1) 1.0",
)


@fixture("font/glyph_bitmap_distribution_format.bdf", opens=dotted)
def glyph_bitmap_distribution_format() -> bytes:
    """A pixel for the letter A."""
    # The texts are between double quotes
    properties = [f"{name} {json.dumps(value)}" for name, value in BITMAP_PROPERTIES.items()]
    header = ["STARTFONT 2.1", "FONT Fixture", "SIZE 1 72 72", "FONTBOUNDINGBOX 1 1 0 0"]
    header += [f"STARTPROPERTIES {len(properties)}", *properties, "ENDPROPERTIES", "CHARS 1"]
    glyph = ["STARTCHAR A", "ENCODING 65", "SWIDTH 1000 0", "DWIDTH 1 0", "BBX 1 1 0 0"]
    return "\n".join([*header, *glyph, "BITMAP", "80", "ENDCHAR", "ENDFONT", ""]).encode()


@fixture("font/portable_compiled_format.pcf", opens=dotted)
def portable_compiled_format() -> bytes:
    """A pixel for the letter A, in the tables that an X server needs."""
    texts = entries = b""
    for name, value in BITMAP_PROPERTIES.items():
        entries += pack("<I", len(texts))
        texts += name.encode() + b"\0"
        if isinstance(value, str):
            entries += pack("<BI", 1, len(texts))
            texts += value.encode() + b"\0"
        else:
            entries += pack("<BI", 0, value)
    count = pack("<I", 1)
    # Left and right sides, width, ascent, descent, attributes
    metrics = pack("<6h", 0, 1, 1, 1, 0, 0)
    tables = {
        # Properties: number, positions of the names, kinds, values, then the texts
        1: pack("<I", len(BITMAP_PROPERTIES)) + align(entries, 4) + pack("<I", len(texts)) + texts,
        # Accelerators: no overlap, constant metrics that fill the cell, constant width, ink inside
        # the cell, same metrics for the ink, left to right, ascent, descent, overlap, extremes
        2: pack("<8B3I", 1, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0) + metrics * 2,
        4: count + metrics,
        # Bitmaps: position, sizes for the four alignments of the rows, only row
        8: count + pack("<5I", 0, 1, 2, 4, 8) + b"\x80",
        # Encoding: first and last characters, first and last rows, default character, glyph
        32: pack("<6H", 65, 65, 0, 0, 65, 0),
    }
    # Numbers in little-endian order, bits from the most significant one, rows of bytes
    order = pack("<I", 8)
    directory = body = b""
    for kind, content in tables.items():
        data = align(order + content, 4)
        position = 8 + 16 * len(tables) + len(body)
        directory += pack("<I", kind) + order + pack("<II", len(data), position)
        body += data
    return b"\1fcp" + pack("<I", len(tables)) + directory + body


@fixture("font/windows_font.fon", opens=dotted)
def windows_font() -> bytes:
    """A pixel for the letter A, in a library for Windows 3 that has no code."""
    name = b"Fixture\0"
    # Version, size, copyright, type (bitmap), point size, resolutions, ascent, leadings
    font = pack("<HI60s7H", 0x200, 128 + len(name), b"Fixture", 0, 1, 72, 72, 1, 0, 0)
    # Italic, underlined, struck out, weight, character set, width, height, family (constant
    # width), average and largest widths
    font += pack("<3BHBHHBHH", 0, 0, 0, 400, 0, 1, 1, 48, 1, 1)
    # First, last, default and breaking characters, bytes of a row, no device, position of the name
    font += pack("<4BHII", 65, 65, 0, 0, 2, 0, 128)
    # Directory: number of fonts, number of the only one, start of its header, no device, name
    directory = align(pack("<HH", 1, 1) + font + zeros(4 + 1) + name, 16)
    # No address, position of the rows, reserved field, then the widths and the positions of the
    # letter and of the blank character that ends any font, and their only row
    font += pack("<IIx4H", 0, 126, 1, 126, 1, 127) + b"\x80\0" + name
    # FreeType always reads the 148 bytes of the header of the version 3
    font = align(font.ljust(148, b"\0"), 16)

    module, key = b"\7FIXTURE" + zeros(3), b"\7FONTDIR\0"
    # Aspect ratio in percent, resolutions, then what the user sees
    text = b"FONTRES 100,72,72 : Fixture"
    description = bytes([len(text)]) + text + zeros(3)
    # Tables that follow the header: resources, name of the library, entries (none), description
    names = 64 + 2 + 2 * 20 + 2 + len(key)
    entries = names + len(module)
    end = len(with_stub(b"")) + entries + 2
    # Signature, linker, entries and their size, checksum, flags (library for the interface), no
    # data, heap, stack or start
    header = b"NE\6\1" + pack("<HHIH14x", entries, 2, 0, 0x8300)
    # No segment, no module, size of the description
    header += pack("<HHH", 0, 0, len(description))
    # Offsets of the tables, no movable entry, sectors of 16 bytes
    header += pack("<HHHHHIHHH", 64, 64, names, entries, entries, end, 0, 4, 0)
    # System (Windows) and its version
    header += b"\2\0" + zeros(6) + pack("<H", 0x300)
    # Sectors, then each type of resource and its only one: sector, size, flags, position of its
    # name in this table or its number
    table, start = pack("<H", 4), end + len(description) + 15 >> 4
    for kind, data, flags, identifier in (7, directory, 0x50, 44), (8, font, 0x1030, 0x8001):
        size = len(data) // 16
        table += pack("<HHI4HI", 0x8000 | kind, 1, 0, start, size, flags, identifier, 0)
        start += size
    tables = table + zeros(2) + key + module + zeros(2) + description
    return align(with_stub(header + tables), 16) + directory + font


@fixture(
    "font/data_fork_suitcase.dfont",
    opens=python(
        "from fontTools.ttLib import TTFont;"
        "font = TTFont(path, res_name_or_index=1, checkChecksums=2);"
        "[font[name] for name in font.keys()];"
        "from PIL import ImageFont; print(ImageFont.truetype(path, 40).getmask('A').getbbox())",
        *("fonttools", "pillow"),
        output="(0, 0, 20, 20)",
    ),
)
def data_fork_suitcase() -> bytes:
    """A triangle for the letter A, in the resources of a font and of its family."""
    # Flags (no table of widths), identifier, first and last characters, then ascent, descent,
    # leading and greatest width of a font of one point, in 4096ths
    family = pack(">8h", 0x4000, 1024, 65, 65, 2048, 0, 0, 2048)
    # No other table, no style, version, then the only font: size and style (any), identifier
    family += zeros(12 + 18 + 4) + pack(">5h", 1, 0, 0, 0, 1024)
    types = references = data = b""
    resources = {b"FOND": (0, family), b"sfnt": (-1, sfnt(tables()))}
    for kind, (name, content) in resources.items():
        # Kind, number of resources less one, position of the references
        types += kind + pack(">HH", 0, 2 + 8 * len(resources) + len(references))
        # Identifier, position of the name, no attribute, position of the content, reserved field
        references += pack(">HhII", 1024, name, len(data), 0)
        data += pack(">I", len(content)) + content
    lists = pack(">H", len(resources) - 1) + types + references
    # Map: reserved fields, no attribute, positions of the lists and of the names
    index = zeros(24) + pack(">HH", 28, 28 + len(lists)) + lists + b"\7Fixture"
    # Positions and sizes of the data and of the map, space for the system
    return pack(">4I", 256, 256 + len(data), len(data), len(index)) + zeros(240) + data + index
