"""Raw photos and videos of cameras, and TIFF on which most of them are based.

LibRaw refuses the photos of less than 22 by 22 pixels, so this is about the size of these ones,
whose pixels all have the same value.
"""

from dataclasses import dataclass
from fractions import Fraction

from containers import MATRIX, MEDIA_HEADERS, align, box, full_box, pack, zeros
from image import jpeg, jpeg2000, segment
from readers import command, every, magick, python
from registry import Reader, fixture


class Block(bytes):
    """Data that a directory locates by its offset."""


@dataclass
class Header:
    """Data that the header of the file already holds."""

    offset: int
    size: int


@dataclass
class Note:
    """Notes of a maker: a signature, then a directory whose offsets are those of the file."""

    signature: bytes
    tags: "Directory"


type Directory = dict[
    int, "int | tuple | str | bytes | Fraction | Header | Note | Directory | list[Directory]"
]

# Tags of TIFF, of its extensions and of the raw formats
SUBFILE, WIDTH, HEIGHT, DEPTH, COMPRESSION, COLORS = 254, 256, 257, 258, 259, 262
DESCRIPTION, MAKE, MODEL, DATA, ORIENTATION = 270, 271, 272, 273, 274
SAMPLES, ROWS, SIZE = 277, 278, 279
X_RESOLUTION, Y_RESOLUTION, RESOLUTION_UNIT, CHILD = 282, 283, 296, 330
JPEG, JPEG_SIZE, PATTERN_SIZE, PATTERN, EXIF, NOTE = 513, 514, 33421, 33422, 34665, 37500


def tiff(chain: list[Directory], order: str = "<", magic: int = 42, header: bytes = b"") -> bytes:
    """Returns a TIFF file, whose linked directories come first, right after a `header`.

    The integers are short ones, and a tuple gives the format of its numbers first, which is
    doubled for the pairs of integers that make fractions.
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
            case list():
                return encode(("I", *[link([tags]) for tags in value]))
            case (kind, *numbers):
                content = pack(f"{order}{len(numbers)}{kind[0]}", *numbers)
                code = {"B": 1, "H": 3, "I": 4, "II": 5, "ii": 10}[kind]
                return code, len(numbers) // len(kind), content
            case str():
                return 2, len(value) + 1, value.encode() + b"\0"
            case Fraction():
                return encode(("II", value.numerator, value.denominator))
            case Block():
                return encode(("I", append(value)))
            case bytes():
                return 7, len(value), value
            case Header(offset, size):
                return 7, size, pack(f"{order}I", offset)
            case Note(signature, tags):
                start = append(signature)
                link([tags])
                return 7, len(data) - start, pack(f"{order}I", start)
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


def developed(width: int, height: int, value: int, *colors: int, strict: bool = True) -> Reader:
    """Returns a reader that develops a photo with LibRaw and checks the value of its pixels.

    `colors` is the number of colors that each pixel has, when it is not one. ExifTool must also
    find the file valid when `strict` is set: it warns of the tags that only one maker uses.
    """
    code = (
        "import rawpy; photo = rawpy.imread(path); photo.postprocess(); pixels = photo.raw_image;"
    )
    code += "print(pixels.shape, pixels.min(), pixels.max())"
    shape = (height, width, *colors)
    reader = python(code, "rawpy", output=f"{shape} {value} {value}\n")
    return every(validated, reader) if strict else reader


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


@fixture("image/digital_negative.dng", opens=developed(22, 22, 1000))
def digital_negative() -> bytes:
    """A photo without compression, whose pixels take 16 bits, and a preview of one pixel."""
    size = 22
    photo = sensor(size, size, 16, 1, pack("<H", 1000) * (size * size))
    # Visible area, inside the borders that the interpolation of the colors needs
    photo |= {0xC61F: ("H", 2, 2), 0xC620: ("H", size - 4, size - 4)}
    preview = {WIDTH: 1, HEIGHT: 1, DEPTH: ("H", 8, 8, 8), SAMPLES: 3, ROWS: 1}
    preview |= {COMPRESSION: 1, COLORS: 2, DATA: Block(zeros(3)), SIZE: 3}
    # Version of the format, oldest version that can read it, name of the camera
    camera = {0xC612: ("B", 1, 4, 0, 0), 0xC613: ("B", 1, 1, 0, 0), 0xC614: "Fixture"}
    # Colors of the sensor under daylight (D65), which are those of sRGB, and its white
    matrix = 32405, -15371, -4985, -9693, 18760, 416, 556, -2040, 10572
    camera[0xC621] = ("ii", *[number for value in matrix for number in (value, 10000)])
    camera |= {0xC628: ("II", *[1] * 6), 0xC65A: 21, MAKE: "Fixture", MODEL: "Fixture"}
    return tiff([{SUBFILE: ("I", 1), **preview, **camera, ORIENTATION: 1, CHILD: photo}])


def sony(camera: Directory, last: bool = False) -> bytes:
    """Returns a photo with Sony's lossy compression, which comes before the directories or not."""
    width, height = 32, 22
    # Blocks of 16 pixels: highest and lowest values, their positions, 14 differences of 7 bits
    block = (512 | 512 << 11 | 0 << 22 | 1 << 26).to_bytes(16, "little")
    data = block * (width // 16 * height)
    photo = sensor(width, height, 14, 32767, data)
    # Curve that restores the 14 bits
    photo[0x7010] = ("H", 8000, 10400, 12900, 14100)
    if last:
        photo[DATA] = ("I", 8)
    preview = {COMPRESSION: 6, JPEG: Block(jpeg()), JPEG_SIZE: ("I", len(jpeg()))}
    camera |= {DESCRIPTION: "Fixture", MAKE: "SONY", ORIENTATION: 1}
    first = {SUBFILE: ("I", 1), **camera, **preview, CHILD: photo}
    return tiff([first], header=data if last else b"")


@fixture("image/sony_alpha_raw_1.arw", opens=developed(32, 22, 1024))
def sony_alpha_raw() -> bytes:
    """A photo and a preview, as the cameras lay them out."""
    return sony({MODEL: "ILCE-7"})


@fixture("image/sony_alpha_raw_2.arw", opens=developed(32, 22, 1024))
def sony_alpha_raw_with_last_directories() -> bytes:
    """A photo and a preview, as the converter of Sony lays them out: the directories come last."""
    resolution = {X_RESOLUTION: Fraction(72), Y_RESOLUTION: Fraction(72), RESOLUTION_UNIT: 2}
    return sony({MODEL: "NEX-3", **resolution}, last=True)


@fixture("image/nikon_electronic_format_1.nef", opens=developed(24, 22, 2048))
def nikon_electronic_format() -> bytes:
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


@fixture("image/nikon_electronic_format_2.nef", opens=developed(32, 22, 0x888))
def nikon_electronic_format_with_thumbnail() -> bytes:
    """A photo without compression, then the directories: thumbnail, preview and photo."""
    width, height = 32, 22
    # Pixels of 12 bits
    data = b"\x88" * (width * height * 3 // 2)
    photo = sensor(width, height, 12, 1, data) | {DATA: ("I", 8)}
    preview = {
        SUBFILE: ("I", 1),
        COMPRESSION: 6,
        JPEG: Block(jpeg()),
        JPEG_SIZE: ("I", len(jpeg())),
    }
    size = {WIDTH: 1, HEIGHT: 1, DEPTH: ("H", 8, 8, 8), SAMPLES: 3, ROWS: 1}
    thumbnail = {COMPRESSION: 1, COLORS: 2, DATA: Block(zeros(3)), SIZE: 3}
    camera = {MAKE: "NIKON CORPORATION", MODEL: "NIKON D200", ORIENTATION: 1}
    first = {SUBFILE: ("I", 1), **size, **thumbnail, **camera, CHILD: [preview, photo]}
    return tiff([first], ">", header=data)


@fixture("image/pentax_electronic_file.pef", opens=developed(24, 22, 2048))
def pentax_electronic_file() -> bytes:
    """A photo with Pentax's lossless compression and a thumbnail."""
    width, height = 24, 22
    # The table gives the code of the size in bits of each difference, from 0 to 12: here one bit
    # for 0, two for 12 and six for the others. The codes are aligned on 12 bits.
    sizes = [1, *[6] * 11, 2]
    codes = [0, *[0b11 << 10 | index << 6 for index in range(11)], 0b10 << 10]
    # Number of sizes, less 12, unknown values
    table = pack(">H12x13H13B", 1, *codes, *sizes)
    # The first two pixels of the first two lines are 2048 more than their prediction, zero
    first = ("10" + f"{2048:012b}") * 2 + "0" * (width - 2)
    data = bits(first * 2 + "0" * width * (height - 2))
    photo = {WIDTH: width, HEIGHT: height, DEPTH: 12, SAMPLES: 1, ROWS: height, COLORS: 32803}
    photo |= {COMPRESSION: 65535, DATA: Block(data), SIZE: len(data)}
    camera = {MAKE: "PENTAX Corporation", MODEL: "PENTAX K10D", ORIENTATION: 1}
    exif = {EXIF: {0x9000: b"0221", NOTE: Note(b"AOC\0MM", {0x220: table})}}
    thumbnail = {COMPRESSION: 6, JPEG: Block(jpeg()), JPEG_SIZE: ("I", len(jpeg()))}
    return tiff([{**photo, **camera, **exif}, thumbnail], ">")


@fixture("image/samsung_raw.srw", opens=developed(24, 22, 0x888))
def samsung_raw() -> bytes:
    """A photo without compression, whose directory does not say that it comes from a sensor."""
    width, height = 24, 22
    # Pixels of 12 bits
    photo = sensor(width, height, 12, 32770, b"\x88" * (width * height * 3 // 2))
    del photo[COLORS]
    preview = {SUBFILE: ("I", 0), JPEG: Block(jpeg()), JPEG_SIZE: ("I", len(jpeg()))}
    camera = {MAKE: "SAMSUNG", MODEL: "NX100", ORIENTATION: 1}
    return tiff([{**camera, CHILD: [preview, photo]}], ">")


@fixture("image/hasselblad3f_raw.3fr", opens=developed(24, 22, 1000))
def hasselblad3f_raw() -> bytes:
    """A photo without compression, whose directory does not give the pattern of the filter."""
    width, height = 24, 22
    photo = sensor(width, height, 16, 1, pack("<H", 1000) * (width * height))
    del photo[PATTERN_SIZE], photo[PATTERN]
    preview = {WIDTH: 1, HEIGHT: 1, DEPTH: ("H", 8, 8, 8), SAMPLES: 3, ROWS: 1}
    preview |= {COMPRESSION: 1, COLORS: 2, DATA: Block(zeros(3)), SIZE: 3}
    camera = {MAKE: "Hasselblad", MODEL: "Hasselblad X1D", ORIENTATION: 1}
    return tiff([{SUBFILE: ("I", 1), **preview, **camera, CHILD: photo}])


@fixture("image/flexible_file_format.fff", opens=developed(24, 22, 1000, strict=False))
def flexible_file_format() -> bytes:
    """A preview, and a photo without compression that only the tags of Imacon hold and describe."""
    width, height = 24, 22
    # Sizes of the sensor, borders, gains of the white balance and rotation, at fixed offsets
    settings = zeros(78) + pack(">6I", width, height, 0, 0, 0, 0)
    settings += zeros(52) + pack(">3f", 1, 1, 1) + zeros(116)
    preview = {WIDTH: 1, HEIGHT: 1, DEPTH: ("H", 16, 16, 16), SAMPLES: 3, ROWS: 1}
    preview |= {COMPRESSION: 1, COLORS: 2, DATA: Block(zeros(6)), SIZE: 6}
    camera = {MAKE: "Hasselblad", MODEL: "Ixpress", ORIENTATION: 1}
    photo = {0xB4C3: pack(">H", 1000) * (width * height), 0xB4C7: settings}
    return tiff([{SUBFILE: ("I", 1), **preview, **camera, **photo}], ">")


@fixture("image/kodak_digital_camera_raw.dcr", opens=developed(24, 22, 2048))
def kodak_digital_camera_raw() -> bytes:
    """A photo with Kodak's lossless compression."""
    width, height = 24, 22
    # Sizes in bits of the differences with the pixel before the previous one, by groups of 4 bits,
    # then the differences: here 2048 for the first two pixels of each line
    line = b"\xcc" + zeros(width // 2 - 1) + pack(">HH", 0x800, 0x80)
    photo = sensor(width, height, 12, 65000, line * height)
    preview = {WIDTH: 1, HEIGHT: 1, DEPTH: ("H", 8, 8, 8), SAMPLES: 3, ROWS: 1}
    preview |= {COMPRESSION: 1, COLORS: 2, DATA: Block(zeros(3)), SIZE: 3}
    camera = {MAKE: "Kodak", MODEL: "DCS Pro SLR/n", ORIENTATION: 1}
    return tiff([{SUBFILE: ("I", 1), **preview, **camera, CHILD: photo}], ">")


@fixture("image/kodak_digital_camera.kdc", opens=developed(24, 22, 0x888))
def kodak_digital_camera() -> bytes:
    """A photo without compression, which only the tags of Kodak describe, and a preview."""
    width, height = 24, 22
    # Pixels of 12 bits
    data = b"\x88" * (width * height * 3 // 2)
    # Sizes, then the position of the data in the fifth of thirteen numbers
    photo = {SUBFILE: ("I", 0), COMPRESSION: 1, 0xFD00: width, 0xFD01: height}
    photo[0xFD04] = ("I", 0, 0, 0, 0, 8, *[0] * 8)
    preview = {COMPRESSION: 7, COLORS: 6, JPEG: Block(jpeg()), JPEG_SIZE: ("I", len(jpeg()))}
    camera = {MAKE: "EASTMAN KODAK COMPANY", MODEL: "KODAK P712 ZOOM DIGITAL CAMERA"}
    # Private directory, with the size of the sensor
    private = {0xFE00: {0xFA13: width, 0xFA14: height}}
    first = {SUBFILE: ("I", 0), **preview, **camera, ORIENTATION: 1, CHILD: photo, **private}
    return tiff([first], header=data)


@fixture("image/leaf_mosaic.mos", opens=developed(24, 22, 1000, strict=False))
def leaf_mosaic() -> bytes:
    """A photo without compression, in one tile, which only the tag of Leaf tells from a TIFF."""
    width, height = 24, 22

    def packet(name: str, data: bytes) -> bytes:
        """Returns a packet of the tag of Leaf: signature, version, name, size and data."""
        return b"PKTS" + pack(">I40sI", 1, name.encode(), len(data)) + data

    # Kind of the digital back (Aptus 22), inside the settings of the photo
    profile = b"12\0"
    for name in ("ShootObj_back_type", "ImgProf_shoot_setup", "CamProf_image_profile"):
        profile = packet(name, profile)
    packets = packet("back_serial_number", b"FIXTURE\0") + packet("camera_profile", profile)
    size = {WIDTH: width, HEIGHT: height, DEPTH: 16, SAMPLES: 1, COMPRESSION: 1, COLORS: 1}
    data = pack(">H", 1000) * (width * height)
    tile = {0x142: width, 0x143: height, 0x144: Block(data), 0x145: ("I", len(data))}
    return tiff(
        [{SUBFILE: ("I", 0), **size, 0x131: "Camera Library", **tile, 0x8606: packets}], ">"
    )


@fixture("image/intelligent_image_quality.iiq", opens=developed(24, 22, 2000))
def intelligent_image_quality() -> bytes:
    """A photo with Phase One's lossless compression, before the directories of two previews."""
    width, height = 24, 22
    # Each group of 8 pixels starts with the size in bits of the differences of its even pixels,
    # then of its odd ones: 14 for whole values of 16 bits, then 5, where 15 is no difference
    line = "000000" * 2 + f"{500:016b}" * 8 + ("000010" * 2 + f"{15:05b}" * 8) * (width // 8 - 1)
    line = bits(line.ljust(-(-len(line) // 32) * 32, "0"))
    line = b"".join(line[index : index + 4][::-1] for index in range(0, len(line), 4))
    # Offsets of the lines
    lines = pack(f"<{height}I", *[len(line) * index for index in range(height)])
    data = line * height
    # Rotation, serial number, sizes of the sensor, borders, sizes of the picture
    tags = {0x100: 0, 0x102: b"Fixture\0", 0x108: width, 0x109: height, 0x10A: 0, 0x10B: 0}
    # Compression (IIQ L), data, offsets of the lines, versions of the firmware
    tags |= {0x10C: width, 0x10D: height, 0x10E: 3, 0x10F: data, 0x21C: lines}
    tags[0x301] = b"P25, Firmware: 1.0\0"
    # Signature, then the offset of the directory, which starts with its number of tags
    content = b"IIIICwaR" + pack("<I", 0)
    entries = pack("<II", len(tags), 0)
    for tag, value in sorted(tags.items()):
        if isinstance(value, bytes):
            # Type of the values: characters or long integers
            kind, size, offset = 4 if tag == 0x21C else 1, len(value), len(content)
            content += align(value, 4)
        else:
            kind, size, offset = 4, 4, value
        entries += pack("<4I", tag, kind, size, offset)
    content = content[:8] + pack("<I", len(content)) + content[12:] + entries
    camera = {MAKE: "Phase One A/S", MODEL: "P25", ORIENTATION: 1}
    preview = {WIDTH: 1, HEIGHT: 1, DEPTH: ("H", 8, 8, 8), SAMPLES: 3, ROWS: 1}
    preview |= {COMPRESSION: 1, COLORS: 2, DATA: Block(zeros(3)), SIZE: 3}
    first = {SUBFILE: ("I", 0), **preview, **camera}
    first[EXIF] = {0x9000: b"0221", NOTE: Header(8, len(content))}
    return tiff([first, {SUBFILE: ("I", 1), **preview}], header=content)


@fixture("image/minolta_raw.mrw", opens=developed(24, 24, 0x888))
def minolta_raw() -> bytes:
    """A photo without compression, whose pixels take 12 bits."""
    size = 24
    # Firmware, sizes of the sensor and of the picture, stored and used bits, packed pixels, filter
    dimensions = b"21860002" + pack(">4H3B4xB", *[size] * 4, 12, 12, 0x59, 1)
    camera = tiff([{MAKE: "KONICA MINOLTA", MODEL: "DYNAX 5D", ORIENTATION: 1}], ">")
    # Scales and gains of the white balance
    balance = pack(">4B4H", *[2] * 4, *[256] * 4)
    blocks = [(b"\0PRD", dimensions), (b"\0TTW", camera), (b"\0WBG", balance)]
    content = b"".join(kind + pack(">I", len(data)) + data for kind, data in blocks)
    return b"\0MRM" + pack(">I", len(content)) + content + b"\x88" * (size * size * 3 // 2)


@fixture("image/sigma_raw.x3f", opens=developed(24, 22, 512, 3))
def sigma_raw() -> bytes:
    """A photo with the compression of the SD14 and three colors per pixel, and a preview."""
    width, height = 24, 22
    # First values, unused, codes of the sizes in bits of the differences: 0 for no difference and
    # 1 for one bit. Then the sizes of the three planes, which are aligned.
    plane = zeros(width * height // 8)
    planes = pack("<4H", 512, 512, 512, 0) + b"\1\0\1\x80\0\0" + pack("<3I", *[len(plane)] * 3)
    planes += align(plane, 16) * 3
    properties = {"CAMMANUF": "SIGMA", "CAMMODEL": "SIGMA SD14"}
    texts, offsets = "", b""
    for text in [text for item in properties.items() for text in item]:
        offsets += pack("<I", len(texts))
        texts += f"{text}\0"
    # Number of properties, characters (UTF-16), unused, number of characters
    names = pack("<4I", len(properties), 0, 0, len(texts)) + offsets + texts.encode("utf-16-le")

    def picture(kind: int, compression: int, *size: int, data: bytes) -> bytes:
        """Returns a picture, whose last size is the one of its lines in bytes, or zero."""
        return b"SECi" + pack("<6I", 0x20000, kind, compression, *size) + data

    # Preview (JPEG), photo, properties
    sections = {
        b"IMAG": picture(2, 18, 1, 1, 0, data=align(jpeg(), 4)),
        b"IMA2": picture(3, 30, width, height, 0, data=planes),
        b"PROP": align(b"SECp" + pack("<I", 0x20000) + names, 4),
    }
    # Signature, version 2.2, identifier, marks, sizes, rotation, white balance, then the types
    # and the values of the settings
    content = b"FOVb" + pack("<I16s4I", 0x20002, b"Fixture", 0, width, height, 0)
    content += b"Auto".ljust(32, b"\0") + zeros(32 + 32 * 4)
    directory = b"SECd" + pack("<II", 0x20000, len(sections))
    for kind, data in sections.items():
        directory += pack("<II", len(content), len(data)) + kind
        content += data
    return content + directory + pack("<I", len(content))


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


@fixture(
    "image/multi_picture_format.mpo",
    opens=every(
        validated,
        magick,
        python(
            "from PIL import Image, ImageSequence; image = Image.open(path);"
            "views = [view.getpixel((0, 0)) for view in ImageSequence.Iterator(image)];"
            "print(image.format, views)",
            "pillow",
            output="MPO [128, 128]\n",
        ),
    ),
)
def multi_picture_format() -> bytes:
    """The two views of a stereoscopic photo of one gray pixel."""
    # Versions, components (gray), color space (sRGB), size
    exif = {0x9000: b"0230", 0x9101: b"\1\0\0\0", 0xA000: b"0100", 0xA001: 1, 0xA002: 1, 0xA003: 1}
    resolution = {X_RESOLUTION: Fraction(72), Y_RESOLUTION: Fraction(72), RESOLUTION_UNIT: 2}
    start = b"\xff\xd8" + segment(0xE1, b"Exif\0\0" + tiff([{**resolution, 0x213: 1, EXIF: exif}]))

    def view(number: int, *directories: Directory) -> bytes:
        # Numbers of the view and of the one of reference, angle and distance between both
        attributes = {0xB101: ("I", number), 0xB204: ("I", 1)}
        attributes |= {0xB205: ("ii", 0, 1), 0xB206: ("II", number - 1, 10)}
        if not directories:
            attributes[0xB000] = b"0100"
        return start + segment(0xE2, b"MPF\0" + tiff([*directories, attributes])) + jpeg()[2:]

    def index(first: int, second: int) -> Directory:
        """Returns the directory of the views, whose sizes are given."""
        # Type (stereoscopic, and representative for the first), size, offset, no dependent view.
        # The offsets start after the signature of the segment.
        views = pack("<IIIHH", 0x20020002, first, 0, 0, 0)
        views += pack("<IIIHH", 0x20002, second, first - len(start) - 8, 0, 0)
        return {0xB000: b"0100", 0xB001: ("I", 2), 0xB002: views}

    second = view(2)
    # The size of the first view does not depend on the sizes that its directory gives
    first = len(view(1, index(1024, 1024)))
    return view(1, index(first, len(second))) + second


@fixture(
    "video/redcode_raw_1.r3d",
    # The end of any file is an error for this demuxer, so this checks the size of the picture and
    # the duration, which comes from the offsets of the frames, then the checksum of the frame
    opens=every(
        command(
            *("ffprobe", "-v", "error", "-show_entries", "stream=width,height,duration"),
            *("-of", "csv=p=0", "{}"),
            output="12,12,0.041667",
        ),
        command(
            *("ffmpeg", "-v", "fatal", "-i", "{}", "-f", "framecrc", "-"),
            output=" 1152, 0x25f8200f",
        ),
    ),
)
def redcode_raw() -> bytes:
    """A gray frame, whose red, green, green and blue pixels are the components of an image."""
    size = 24

    def block(kind: bytes, data: bytes) -> bytes:
        return pack(">I", len(data) + 8) + kind + data

    # Version, time units per second, file, size, frames per second, no sound, name
    header = b"\3\4R1" + pack(">II32xIIHHHB", 24, 1, size, size, 0, 24, 1, 0)
    content = block(b"RED1", header + b"FIXTURE.R3D".ljust(257, b"\0"))
    # Profile 0, sizes and origins of the image and of its tiles, four components of 12 bits
    size //= 2
    sizes = pack(">H8IH", 0, size, size, 0, 0, size, size, 0, 0, 4) + b"\x0b\1\1" * 4
    # Options, order, layers, no color transform, no level, blocks of 64 by 64, reversible wavelet
    coding = segment(0x52, pack(">BBHB", 0, 0, 1, 0) + b"\0\4\4\0\1")
    # No quantization and 2 guard bits, exponent, then the tile and its four empty packets
    tile = segment(0x5C, b"\x40\x60") + segment(0x90, pack(">HIBB", 0, 18, 0, 1))
    stream = b"\xff\x4f" + segment(0x51, sizes) + coding + tile + b"\xff\x93" + zeros(4)
    # Size, components, depth, compression, known colors, no rights, then the color space (sRGB)
    colors = box(b"ihdr", pack(">IIHBBBB", size, size, 4, 11, 7, 0, 0))
    colors = box(b"jp2h", colors, box(b"colr", b"\1\0\0" + pack(">I", 16)))
    image = jpeg2000(b"jp2 ", colors, box(b"jp2c", stream + b"\xff\xd9"))
    # Time, number of the frame, version
    frame = pack(">II2B2x", 0, 1, 3, 4) + image
    # The blocks that follow the first frame start at a multiple of 512 bytes
    offset = len(content)
    content += block(b"REDV", frame.ljust(1024 - offset - 8, b"\0"))
    offsets = len(content)
    content += block(b"RDVO", pack(">I", offset).ljust(504, b"\0"))
    # Offset of the offsets of the frames, others, numbers of frames and of blocks of sound
    return content + block(b"REOB", pack(">6I24x", offsets, 0, 0, 0, 1, 0))


@fixture("video/redcode_raw_2.r3d", incomplete="the frames, whose compression is closed")
def redcode_raw2() -> bytes:
    """The header of a clip of 2 by 2 pixels, with the settings of the camera."""
    # Codes on the film, serial number, type of the camera, reel, take, date, time, version
    texts = {0x1000: "01:00:00:00", 0x1001: "00:00:00:00", 0x1006: "FIXTURE", 0x1019: "A"}
    texts |= {0x101A: "001", 0x101B: "001", 0x1023: "20260101", 0x1024: "000000", 0x1025: "1.0"}
    # Name of the file, lens, model of the camera, format, optical filter
    texts |= {0x1056: "FIXTURE.R3D", 0x106E: "FIXTURE", 0x1070: "FIXTURE", 0x1071: "FIXTURE"}
    texts |= {0x1086: "2K", 0x1096: "STANDARD"}
    settings = {tag: text.encode() for tag, text in texts.items()}
    # Temperature and tint of the light, curves of the three colors, frames per second
    curve = 0, 0, 0.25, 0.25, 0.5, 0.5, 0.75, 0.75, 1, 1
    settings |= {0x200D: pack(">f", 5600), 0x200E: pack(">f", 0), 0x204B: pack(">30f", *curve * 3)}
    settings |= {0x2066: pack(">f", 24), 0x403B: pack(">H", 800), 0x406A: pack(">H", 28)}
    # Version, unknown values, number of videos, which follow: size and frames per second
    header = b"\5\x10R2" + zeros(52) + b"\1\0\0\1"
    header += b"rdi\1" + pack(">4xIIBBHI", 2, 2, 0x11, 2, 1, 24)
    entries = [pack(">HH", len(value) + 4, tag) + value for tag, value in sorted(settings.items())]
    header += pack(">H", len(b"".join(entries))) + b"".join(entries)
    return pack(">I", len(header) + 8) + b"RED2" + header
