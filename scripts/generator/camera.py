"""Raw photos of cameras, and TIFF on which most of them are based.

LibRaw refuses the photos of less than 22 by 22 pixels, so this is about the size of these ones,
whose pixels all have the same value.
"""

from fractions import Fraction

from containers import MATRIX, MEDIA_HEADERS, align, box, full_box, pack, zeros
from image import jpeg, segment
from readers import command, every, magick, python
from registry import Reader, fixture


class Block(bytes):
    """Data that a directory locates by its offset."""


type Directory = dict[int, "int | tuple | str | bytes | Fraction | Directory"]

# Tags of TIFF, of its extensions and of the raw formats
SUBFILE, WIDTH, HEIGHT, DEPTH, COMPRESSION, COLORS = 254, 256, 257, 258, 259, 262
DESCRIPTION, MAKE, MODEL, DATA, ORIENTATION = 270, 271, 272, 273, 274
SAMPLES, ROWS, SIZE = 277, 278, 279
X_RESOLUTION, Y_RESOLUTION, RESOLUTION_UNIT, CHILD = 282, 283, 296, 330
JPEG, JPEG_SIZE, PATTERN_SIZE, PATTERN, EXIF = 513, 514, 33421, 33422, 34665


def tiff(chain: list[Directory], order: str = "<", magic: int = 42, header: bytes = b"") -> bytes:
    """Returns a TIFF file, whose linked directories come first, right after a `header`.

    The integers are short ones, and a tuple gives the format of its numbers first.
    """
    start = pack(f"{order}HI", magic, 8 + len(header))
    data = bytearray({"<": b"II", ">": b"MM"}[order] + start + header)

    def append(block: bytes) -> int:
        """Appends a block at an even offset, which is returned."""
        data.extend(bytes(len(data) % 2) + block)
        return len(data) - len(block)

    def encode(value: object) -> tuple[int, int, bytes]:
        """Returns the type, the count and the bytes of a value."""
        match value:
            case int():
                return encode(("H", value))
            case (kind, *numbers):
                content = pack(f"{order}{len(numbers)}{kind}", *numbers)
                return {"B": 1, "H": 3, "I": 4}[kind], len(numbers), content
            case str():
                return 2, len(value) + 1, value.encode() + b"\0"
            case Fraction():
                return 5, 1, pack(f"{order}II", value.numerator, value.denominator)
            case Block():
                return encode(("I", append(value)))
            case bytes():
                return 7, len(value), value
            case dict():
                return encode(("I", link([value])))
        raise TypeError(value)

    def link(directories: list[Directory]) -> int:
        """Appends linked directories and then their values. Returns the offset of the first."""
        starts = [append(zeros(6 + 12 * len(tags))) for tags in directories]
        for tags, start, following in zip(directories, starts, [*starts[1:], 0], strict=True):
            entries = pack(f"{order}H", len(tags))
            for tag, value in sorted(tags.items()):
                kind, count, content = encode(value)
                if len(content) > 4:
                    content = pack(f"{order}I", append(content))
                entries += pack(f"{order}HHI", tag, kind, count) + content.ljust(4, b"\0")
            data[start : start + 6 + 12 * len(tags)] = entries + pack(f"{order}I", following)
        return starts[0]

    link(chain)
    return bytes(data)


# Checks the structure of the file and its metadata, but does not decode its picture.
validated = command("exiftool", "-validate", "-s3", "{}", output="OK", quiet=True)


def developed(width: int, height: int, value: int) -> Reader:
    """Returns a reader that develops a photo with LibRaw and checks the value of its pixels."""
    code = (
        "import rawpy; photo = rawpy.imread(path); photo.postprocess(); pixels = photo.raw_image;"
    )
    code += "print(pixels.shape, pixels.min(), pixels.max())"
    return every(validated, python(code, "rawpy", output=f"({height}, {width}) {value} {value}\n"))


def bits(text: str) -> bytes:
    """Returns the bytes of a string of bits, padded with ones."""
    text += "1" * (-len(text) % 8)
    return int(text, 2).to_bytes(len(text) // 8)


def sensor(width: int, height: int, depth: int, compression: int, data: bytes) -> Directory:
    """Returns the directory of the sensor data, under a red, green, green and blue filter."""
    size = {WIDTH: width, HEIGHT: height, DEPTH: depth, SAMPLES: 1, ROWS: height}
    colors = {COLORS: 32803, PATTERN_SIZE: ("H", 2, 2), PATTERN: ("B", 0, 1, 1, 2)}
    strip = {COMPRESSION: compression, DATA: Block(data), SIZE: len(data)}
    return {SUBFILE: ("I", 0), **size, **colors, **strip}


@fixture("image/tag_image_file_format.tiff", opens=every(validated, magick))
def tag_image_file_format() -> bytes:
    """One gray pixel."""
    size = {WIDTH: 1, HEIGHT: 1, DEPTH: 8, SAMPLES: 1, ROWS: 1}
    resolution = {X_RESOLUTION: Fraction(72), Y_RESOLUTION: Fraction(72), RESOLUTION_UNIT: 2}
    return tiff([{**size, **resolution, COMPRESSION: 1, COLORS: 1, DATA: Block(b"\0"), SIZE: 1}])


@fixture("image/sony_alpha_raw.arw", opens=developed(32, 22, 1024))
def sony_alpha_raw() -> bytes:
    """A photo with Sony's lossy compression and a preview."""
    width, height = 32, 22
    # Blocks of 16 pixels: highest and lowest values, their positions, 14 differences of 7 bits
    block = (512 | 512 << 11 | 0 << 22 | 1 << 26).to_bytes(16, "little")
    photo = sensor(width, height, 14, 32767, block * (width // 16 * height))
    # Curve that restores the 14 bits
    photo[0x7010] = ("H", 8000, 10400, 12900, 14100)
    preview = {COMPRESSION: 6, JPEG: Block(jpeg()), JPEG_SIZE: ("I", len(jpeg()))}
    camera = {DESCRIPTION: "Fixture", MAKE: "SONY", MODEL: "ILCE-7", ORIENTATION: 1}
    return tiff([{SUBFILE: ("I", 1), **camera, **preview, CHILD: photo}])


@fixture("image/nikon_electronic_file.nef", opens=developed(24, 22, 2048))
def nikon_electronic_file() -> bytes:
    """A photo with Nikon's lossless compression and a preview, as the Z 9 lays them out."""
    width, height = 24, 22
    # The code 11110 stands for a difference of zero with the previous pixel
    photo = sensor(width, height, 12, 34713, bits("11110" * width * height))
    # Version of the table (lossless), first predictions, no curve
    table = b"\x46\x30" + pack("<5H", *[2048] * 4, 0)
    # Version of the note, compression (lossless), table
    note = b"Nikon\0\2\x10\0\0" + tiff([{1: b"0210", 0x93: 3, 0x96: table}])
    preview = {COMPRESSION: 6, JPEG: Block(jpeg()), JPEG_SIZE: ("I", len(jpeg()))}
    camera = {MAKE: "NIKON CORPORATION", MODEL: "NIKON Z 9", ORIENTATION: 1}
    exif = {EXIF: {0x9000: b"0221", 0x927C: note}}
    return tiff([{SUBFILE: ("I", 1), **camera, **preview, CHILD: photo, **exif}])


@fixture("image/canon_raw2.cr2", opens=developed(22, 22, 2048))
def canon_raw2() -> bytes:
    """A photo in lossless JPEG and a preview."""
    size = 22
    # Table with one code of one bit, for a difference of zero with the previous pixel
    photo = b"\xff\xd8" + segment(0xC4, b"\0\1" + zeros(16))
    # Depth, height, width and components, which are the even and odd columns, then the predictor
    photo += segment(0xC3, pack(">BHHB", 12, size, size // 2, 2) + b"\1\x11\0\2\x11\0")
    photo += segment(0xDA, b"\2\1\0\2\0\1\0\0") + bits("0" * size * size) + b"\xff\xd9"
    preview = {WIDTH: 1, HEIGHT: 1, DEPTH: ("H", 8, 8, 8), COMPRESSION: 6}
    preview |= {DATA: Block(jpeg()), SIZE: len(jpeg())}
    camera = {MAKE: "Canon", MODEL: "Canon EOS 350D DIGITAL", ORIENTATION: 1}
    first = {**preview, **camera}
    second = {COMPRESSION: 6, DATA: Block(photo), SIZE: len(photo)}
    # Signature, version, offset of the directory of the photo
    return tiff([first, second], header=b"CR\2\0" + pack("<I", 22 + 12 * len(first)))


@fixture("image/olympus_raw_format.orf", opens=developed(24, 22, 0x888))
def olympus_raw_format() -> bytes:
    """A photo without compression, whose pixels take 12 bits."""
    width, height = 24, 22
    data = b"\x88" * (width * height * 3 // 2)
    size = {WIDTH: width, HEIGHT: height, DEPTH: 12, SAMPLES: 1, ROWS: height}
    camera = {MAKE: "OLYMPUS IMAGING CORP.", MODEL: "SP570UZ", ORIENTATION: 1}
    strip = {COMPRESSION: 1, COLORS: 1, DATA: Block(data), SIZE: len(data)}
    return tiff([{**size, **camera, **strip}], magic=0x4F52)


@fixture("image/panasonic_raw.rw2", opens=developed(22, 32, 512))
def panasonic_raw() -> bytes:
    """A photo with Panasonic's lossy compression and a preview."""
    width, height = 22, 32
    # Blocks of 11 pixels: two of 14 bits, then three times a scale of 2 bits and three
    # differences of 10 bits. The value 15 stands for black, and 512 for no difference.
    block = f"{512 + 15:014b}" * 2 + ("00" + f"{512:010b}" * 3) * 3 + "0000"
    data = int(block, 2).to_bytes(16, "little") * (width // 11 * height)
    # Version, size of the sensor, borders, samples, filter (blue, green, green, red), depth,
    # compression, limits of the linear values and format of the data
    tags = {1: b"0410", 2: width, 3: height, 4: 0, 5: 0, 6: height, 7: width, 8: 1, 9: 4, 10: 14}
    tags |= {11: 34316, 14: 16383, 15: 16383, 16: 16383, 45: 6, 46: jpeg()}
    camera = {MAKE: "Panasonic", MODEL: "DC-S1", ORIENTATION: 1}
    # The offset of the data has its own tag
    strip = {DATA: ("I", 0xFFFFFFFF), ROWS: height, SIZE: ("I", 0), 280: Block(data)}
    signature = bytes.fromhex("88e774d8f8251d4d947a6e77822b5d6a")
    return tiff([{**tags, **camera, **strip}], magic=0x55, header=signature)


@fixture("image/fujifilm_raw.raf", opens=developed(22, 22, 1000))
def fujifilm_raw() -> bytes:
    """A photo without compression, whose pixels take 16 bits, and a preview with its metadata."""
    size = 22
    exif = tiff([{MAKE: "FUJIFILM", MODEL: "FinePix S5Pro"}])
    preview = jpeg()[:2] + segment(0xE1, b"Exif\0\0" + exif) + jpeg()[2:]
    # Full and visible sizes, layout (not rotated), white balance
    records = {0x100: pack(">HH", size, size), 0x121: pack(">HH", size, size)}
    records |= {0x130: b"\x0c" * 4, 0x2FF0: pack(">4H", *[256] * 4)}
    metadata = pack(">I", len(records))
    metadata += b"".join(pack(">HH", tag, len(data)) + data for tag, data in records.items())
    # Signature, version, identifier of the camera, name, version of the camera
    header = b"FUJIFILMCCD-RAW 0201FF392201" + b"FinePix S5Pro".ljust(32, b"\0") + b"0106"
    header, length = header + zeros(20), 148
    parts = [preview, metadata, pack("<H", 1000) * (size * size)]
    for part in parts:
        header += pack(">II", length, len(part))
        length += len(part)
    return header.ljust(148, b"\0") + b"".join(parts)


@fixture("image/canon_raw.crw", opens=developed(24, 24, 2048))
def canon_raw() -> bytes:
    """A photo with the lossless compression of the first Canon cameras."""
    size = 24

    def heap(records: dict[int, bytes | dict]) -> bytes:
        """Returns a heap: the values of its records, their directory and its offset."""
        values, directory = b"", pack("<H", len(records))
        for tag, value in records.items():
            data = value if isinstance(value, bytes) else heap(value)
            directory += pack("<HII", tag, len(data), len(values))
            values += align(data, 2)
        return values + directory + pack("<I", len(values))

    # Low bits of the pixels, unused bytes, then blocks of 64 pixels: a first difference of zero
    # (11110) and the end of the block (111111011). A null byte must follow each byte FF.
    data = zeros(size * size // 4) + b"\xff" * 514
    data += bits("11110111111011" * (size * size // 64)).replace(b"\xff", b"\xff\0")
    # Size, ratio of the pixels, rotation, depths of the components and of the colors, colors
    picture = pack("<IIfIIII", size, size, 1, 0, 8, 24, 257)
    # Length of the record, size of the sensor, borders
    sensor_size = pack("<17H", 34, size, size, *[0] * 14)
    camera = {0x080A: b"Canon\0Canon EOS D60\0"}
    # The last record gives the number of the decoder table
    exif = {0x1031: sensor_size, 0x1835: zeros(16)}
    content = heap({0x2005: data, 0x300A: {0x1810: picture, 0x2807: camera, 0x300B: exif}})
    # Byte order, size of the header, signature, version
    return b"II" + pack("<I", 26) + b"HEAPCCDR" + pack("<III", 0x10002, 0, 0) + content


@fixture("image/canon_raw3.cr3", opens=developed(44, 44, 8192))
def canon_raw3() -> bytes:
    """A photo with Canon's lossless compression, in a track of its own."""
    size = 44
    # In the four planes of the colors, runs of equal pixels only need ones
    plane = b"\xff" * 8

    def part(marker: int, length: int, options: int) -> bytes:
        return pack(">HHII", marker, 8, length, options)

    # Tile, then each plane and its only band: marker, size, number and options
    data = part(0xFF01, 4 * len(plane), 0)
    for index in range(4):
        data += part(0xFF02, len(plane), index << 28 | 1 << 27) + part(0xFF03, len(plane), 1 << 27)
    header_size = len(data)
    data += plane * 4

    # Size, version, sizes of the photo and of the tile, depth, planes, no wavelet, one tile
    codec = pack(">hHHHIIII", -1, 48, 0x100, 0, size, size, size, size) + b"\x0e\x40\0\0"
    codec += pack(">II", header_size, 0) + pack(">4I", *[0x1010000] * 4)
    # Size, unknown values, then the corners of the crop, borders and visible area
    areas = pack(">8H", 0, 0, size, size, 1, 2, 1, 0) + pack(">4H", 0, 0, size - 1, size - 1) * 4
    # Data reference, size, resolution, frames, name of the compressor, depth, flags
    entry = zeros(6) + pack(">H", 1) + zeros(16) + pack(">HHII", size, size, 0x480000, 0x480000)
    entry += pack(">IH", 0, 1) + zeros(32) + pack(">HhHH", 24, -1, 1, 1)
    entry = box(b"CRAW", entry, box(b"CMP1", codec), full_box(b"CDI1", 0, box(b"IAD1", areas)))

    def movie(offset: int) -> bytes:
        table = box(
            b"stbl",
            full_box(b"stsd", 0, pack(">I", 1), entry),
            full_box(b"stts", 0, pack(">III", 1, 1, 1)),
            full_box(b"stsc", 0, pack(">IIII", 1, 1, 1, 1)),
            full_box(b"stsz", 0, pack(">II", len(data), 1)),
            full_box(b"co64", 0, pack(">IQ", 1, offset)),
        )
        reference = full_box(b"dref", 0, pack(">I", 1), full_box(b"url ", 1))
        information = box(b"minf", MEDIA_HEADERS[b"vide"], box(b"dinf", reference), table)
        # Dates, units per second, duration, language (undetermined)
        media_header = full_box(b"mdhd", 0, pack(">IIIIHH", 0, 0, 1, 1, 0x55C4, 0))
        handler = full_box(b"hdlr", 0, zeros(4), b"vide", zeros(13))
        # Dates, identifier, duration, layer, group, volume, matrix, width and height
        track = pack(">IIIII", 0, 0, 1, 0, 1) + zeros(16) + MATRIX
        track = full_box(b"tkhd", 7, track + pack(">II", size << 16, size << 16))
        # Dates, units per second, duration, speed, volume, matrix, next identifier
        header = pack(">IIIIIH", 0, 0, 1, 1, 0x10000, 0x100) + zeros(10) + MATRIX + zeros(24)
        camera = {WIDTH: size, HEIGHT: size, MAKE: "Canon", MODEL: "Canon EOS R", ORIENTATION: 1}
        canon = box(
            b"uuid",
            bytes.fromhex("85c0b687820f11e08111f4ce462b6a48"),
            box(b"CNCV", b"CanonCR3_001/00.09.00/00.00.00"),
            # Number of tracks, then the type and the number of the only one
            box(b"CCTP", pack(">III", 0, 1, 1), box(b"CCDT", pack(">QII", 0, 0, 1))),
            # Number of records, then the type (media data), the offset and the size of a box
            box(b"CTBO", pack(">IIQQ", 1, 3, offset - 8, len(data) + 8)),
            box(b"CMT1", tiff([camera])),
        )
        return box(
            b"moov",
            canon,
            full_box(b"mvhd", 0, header, pack(">I", 2)),
            box(b"trak", track, box(b"mdia", media_header, handler, information)),
        )

    file_type = box(b"ftyp", b"crx ", pack(">I", 1), b"crx ", b"isom")
    offset = len(file_type) + len(movie(8)) + 8
    return file_type + movie(offset) + box(b"mdat", data)
