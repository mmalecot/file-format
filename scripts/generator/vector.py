"""Vector images, each of which draws a red square."""

import zlib

from containers import align, bits, pack, riff, riff_chunk, zeros, zip_file
from readers import command, every, libreoffice, python, seven_zip
from registry import Reader, fixture

# Draws an image.
drawn = libreoffice('fill="rgb(255,0,0)"', "svg")


@fixture("image/starview_metafile.svm", opens=drawn)
def starview_metafile() -> bytes:
    """A square drawn by three actions."""

    def compatible(content: bytes) -> bytes:
        # Version and size, with which a program skips what it does not know
        return pack("<HI", 1, len(content)) + content

    # Unit (hundredth of a millimetre), origin, scales of both axes, whether they are all equal to 1
    mode = compatible(pack("<H2i4i?", 0, 0, 0, 1, 1, 1, 1, True))
    actions = {
        # Colour of the lines, whether they are drawn
        132: pack("<I?", 0, False),
        # Colour of the surfaces, whether they are filled
        133: pack("<I?", 0xFF0000, True),
        # Corners of the rectangle
        103: pack("<4i", 0, 0, 999, 999),
    }
    # Compression (none), then width, height and number of actions
    header = pack("<I", 0) + mode + pack("<2iI", 1000, 1000, len(actions))
    body = [pack("<H", kind) + compatible(content) for kind, content in actions.items()]
    return b"VCLMTF" + compatible(header) + b"".join(body)


# Top, left, bottom and right of a square of one inch
SQUARE = pack(">4h", 0, 0, 72, 72)


def picture(*operations: bytes) -> bytes:
    """Returns a QuickDraw picture, after the 512 bytes that a file leaves to its application."""
    data = SQUARE + b"".join(operations)
    return zeros(512) + pack(">H", 2 + len(data)) + data


@fixture("image/quickdraw_picture_1.pct", opens=drawn)
def quickdraw_picture() -> bytes:
    """A square painted by operations of version 2, whose codes take two bytes."""
    return picture(
        b"\0\x11\2\xff",
        # Extended header, resolutions, original frame
        b"\x0c\0" + pack(">h2x2I", -2, 72 << 16, 72 << 16) + SQUARE + zeros(4),
        # Size of the clipping region, its frame
        b"\0\1" + pack(">H", 10) + SQUARE,
        # Red, green and blue of the foreground
        b"\0\x1a" + pack(">3H", 0xFFFF, 0, 0),
        # Painted rectangle, end of the picture
        b"\0\x31" + SQUARE + b"\0\xff",
    )


@fixture("image/quickdraw_picture_2.pct", opens=drawn)
def quickdraw_picture_1() -> bytes:
    """A square painted by operations of version 1, whose codes take one byte."""
    return picture(
        b"\x11\1",
        # Size of the clipping region, its frame
        b"\1" + pack(">H", 10) + SQUARE,
        # Foreground (red)
        b"\x0e" + pack(">I", 205),
        # Painted rectangle, end of the picture
        b"\x31" + SQUARE + b"\xff",
    )


def elements(encoding: str) -> Reader:
    """Returns a reader that draws a metafile and names its elements.

    `encoding` is the function that parses its encoding.
    """
    return python(
        f"import eikogram_cgm as cgm; metafile = cgm.{encoding}(open(path, 'rb').read());"
        "names = [element.name for element in metafile.elements];"
        "print(len(cgm.project(metafile).drawing), names[1], *names[-3:], sep=', ')",
        "eikogram-cgm",
        output="1, METAFILE VERSION, RECTANGLE, END PICTURE, END METAFILE\n",
    )


@fixture("image/computer_graphics_metafile_1.cgm", opens=every(drawn, elements("parse")))
def computer_graphics_metafile() -> bytes:
    """A square in the binary encoding."""
    name, square = b"\7Fixture", pack(">4h", 0, 0, 100, 100)
    content = [
        # Start of the metafile, version, list of its elements (one set, that of the drawings)
        *((0, 1, name), (1, 1, pack(">h", 1)), (1, 11, pack(">3h", 1, -1, 1))),
        # Start of the picture, colours (red, green and blue), extent, start of the body
        *((0, 3, name), (2, 2, pack(">h", 1)), (2, 6, square), (0, 4, b"")),
        # Style of the surfaces (solid), their colour, rectangle
        *((5, 22, pack(">h", 1)), (5, 23, b"\xff\0\0"), (4, 11, square)),
        # End of the picture, end of the metafile
        *((0, 5, b""), (0, 2, b"")),
    ]
    return b"".join(
        # Class on 4 bits, number on 7 bits, size of the parameters on 5 bits
        pack(">H", kind << 12 | number << 5 | len(data)) + align(data, 2)
        for kind, number, data in content
    )


@fixture("image/computer_graphics_metafile_2.cgm", opens=elements("parse_cleartext"))
def computer_graphics_metafile_in_clear_text() -> bytes:
    """The same metafile in the clear text encoding."""
    return b"""\
BEGMF 'Fixture';
MFVERSION 1;
MFELEMLIST 'DRAWINGPLUS';
BEGPIC 'Fixture';
COLRMODE DIRECT;
VDCEXT (0,0) (100,100);
BEGPICBODY;
INTSTYLE SOLID;
FILLCOLR 255 0 0;
RECT (0,0) (100,100);
ENDPIC;
ENDMF;
"""


@fixture(
    "image/scalable_vector_graphics_gzip.svgz",
    opens=command("magick", "{}", "txt:", output="  red"),
)
def scalable_vector_graphics_gzip() -> bytes:
    """A pixel in one block of fixed Huffman codes, which leave no byte of the drawing readable."""
    drawing = (
        b'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1">'
        b'<path fill="red" d="M0 0h1v1H0z"/></svg>\n'
    )
    # A code starts with its most significant bit, unlike every other number
    codes = [(int(f"{0x30 + byte:08b}"[::-1], 2), 8) for byte in drawing]
    # Last block, type of the codes, codes of the bytes, code of the end
    block = bits((1, 1), (1, 2), *codes, (0, 7), order="little")
    # Method (Deflate), flags, date, level and system (unknown)
    header = b"\x1f\x8b" + pack("<BBIBB", 8, 0, 0, 0, 255)
    return header + block + pack("<II", zlib.crc32(drawing), len(drawing))


# Draws an image with the library that LibreOffice and Inkscape use.
libcdr = command("cdr2raw", "{}", output="draw:fill-color: #ff0000")


def coreldraw(version: int) -> bytes:
    """Returns a drawing of a square on a page of one inch, for the versions 13 and 14."""

    def group(kind: bytes, *chunks: bytes) -> bytes:
        return riff_chunk(b"LIST", kind + b"".join(chunks))

    def flags(value: int) -> bytes:
        # The last byte tells what they describe: an object (08), a page (90) or a layer (98)
        return riff_chunk(b"flgs", pack("<I", value))

    # Lengths are in ten-thousandths of a millimetre, from the centre of the page
    inch = 254_000
    # Model of the colour (red, green and blue), palette (of the user), value
    red = pack("<HH4xI", 5, 5, 0xFF0000)
    # Property (colour), its size and value, end of the properties, unknown, overprint, then the
    # usual values of two unknown fields (45 degrees and 60)
    red = pack("<BI", 1, len(red)) + red + zeros(5) + pack("<IIiI8x", 0, 0, 45_000_000, 60)
    # Type (solid), version, size of the properties
    solid = pack("<HII", 1, 1300, len(red)) + red + zeros(8)
    # Identifier, version, size
    fill = pack("<III", 1, 1300, len(solid)) + solid
    # Size, number of arguments, positions of their offsets and of their types, shape (rectangle),
    # offsets and end of the arguments, their types from the last one (fill, geometry)
    shape = pack("<5I3I2I", 68, 2, 20, 32, 1, 40, 64, 68, 20, 30)
    # Width, height, radii of the four corners, identifier of the fill
    shape += pack("<2i4iI", inch, -inch, 0, 0, 0, 0, 1)
    # Size, number of arguments, position of their offsets, offset and end of the only one, its
    # version, size and type (matrix), then the matrix
    move = pack("<3I4x2I", 88, 1, 16, 24, 88) + pack("<IIH6x", 1300, 56, 8)
    move += pack("<6d", 1, 0, -inch / 2, 0, 1, inch / 2)
    shape = group(b"lgob", riff_chunk(b"loda", shape), group(b"trfl", riff_chunk(b"trfd", move)))
    layer = group(b"layr", flags(0x98000000), group(b"obj ", flags(0x08000200), shape))
    # Version, size, width and height of the page
    settings = riff_chunk(b"mcfg", pack("<II4xII", 1300, 12, inch, inch))
    return riff(
        # The letter stands for the version, as a digit after 9
        b"CDR" + bytes([ord("A") + version - 10]),
        riff_chunk(b"vrsn", pack("<H", version * 100)),
        group(b"doc ", settings, group(b"filt", group(b"filc", riff_chunk(b"fild", fill)))),
        group(b"page", flags(0x90000000), group(b"gobj", layer)),
    )


@fixture("image/coreldraw_drawing_1.cdr", opens=libcdr)
def coreldraw_drawing() -> bytes:
    """A drawing of version 13, the last one that is a RIFF file."""
    return coreldraw(13)


@fixture("image/coreldraw_drawing_2.cdr", opens=every(seven_zip("content/riffData.cdr"), libcdr))
def coreldraw_drawing_as_package() -> bytes:
    """A drawing of version 14, the first one that is a ZIP archive."""
    entries = {
        "mimetype": "application/x-vnd.corel.draw.document+zip",
        "content/riffData.cdr": coreldraw(14),
    }
    return zip_file(entries)
