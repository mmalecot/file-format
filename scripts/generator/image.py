"""Images."""

import hashlib
import json
import plistlib
import re
import struct
import tempfile
from functools import partial, reduce
from operator import xor
from pathlib import Path

from containers import (
    CREATOR,
    DATE,
    MEDIA_HEADERS,
    XML,
    align,
    box,
    compound_file,
    crc,
    deflate,
    full_box,
    guid,
    iff,
    movie,
    open_document,
    pack,
    png,
    png_chunk,
    riff,
    riff_chunk,
    visual_entry,
    zeros,
    zip_file,
    zlib_stream,
)
from document import pdf
from office import open_office, star_drawing, star_office
from other import shell
from readers import (
    MissingProgram,
    Refused,
    bun,
    command,
    every,
    ffmpeg,
    libreoffice,
    magick,
    python,
    run,
    xmllint,
)
from registry import Reader, fixture


def bits(digits: str, reverse: bool = False) -> bytes:
    """Returns the bytes of binary digits, in the order in which a decoder reads them.

    It reads each byte from its highest bit, or from its lowest one when `reverse` is set.
    """
    digits = digits.replace(" ", "")
    data = int(align(digits.encode(), 8, b"0"), 2).to_bytes(-(-len(digits) // 8))
    return bytes(int(f"{byte:08b}"[::-1], 2) for byte in data) if reverse else data


def pillow(output: str) -> Reader:
    """Returns a reader that decodes an image with Pillow and looks for the value of a pixel."""
    code = "from PIL import Image; print(Image.open(path).getpixel((0, 0)))"
    return python(code, "pillow", output=output)


def gimp(pixel: str, *names: str) -> Reader:
    """Returns a reader that loads an image with GIMP and looks for the value of its first pixel.

    `names` are the plug-ins that the format needs. No other one starts, except that of the scripts.
    """
    plug_ins = Path("/usr/lib/gimp/3.0/plug-ins")
    names = (*names, "script-fu")

    def read(path: Path) -> None:
        if not all(Path(plug_ins, name).exists() for name in names):
            raise MissingProgram("GIMP")
        with tempfile.TemporaryDirectory() as directory:
            # This directory replaces the one of the user, with its settings and its caches
            Path(directory, "plug-ins").mkdir()
            for name in names:
                Path(directory, "plug-ins", name).symlink_to(plug_ins / name)
            Path(directory, "gimprc").write_text(f'(plug-in-path "{directory}/plug-ins")\n')
            environment = ["env", f"HOME={directory}", f"GIMP3_DIRECTORY={directory}"]
            options = ["-i", "-d", "-f", "--quit", "--batch-interpreter", "plug-in-script-fu-eval"]
            image = f'(car (gimp-file-load RUN-NONINTERACTIVE "{path}"))'
            layer = f"(vector-ref (car (gimp-image-get-layers {image})) 0)"
            script = f"(display (car (gimp-drawable-get-pixel {layer} 0 0)))"
            process = run([*environment, "gimp-console", *options, "-b", script], directory)
        if process.returncode != 0 or pixel not in process.stdout:
            raise Refused((process.stderr.strip() or process.stdout.strip())[-300:])

    return read


# Portable Network Graphics and its derivatives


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


@fixture("image/animated_portable_network_graphics_1.apng", opens=two_frames)
def animated_png() -> bytes:
    """Two frames of one pixel."""
    return animation()


@fixture("image/animated_portable_network_graphics_2.apng", opens=two_frames)
def animated_png_with_resolution() -> bytes:
    """Two frames of one pixel, after the resolution that FFmpeg and other programs write."""
    return animation(png_chunk(b"pHYs", pack(">IIB", 2835, 2835, 1)))


@fixture("image/portable_network_graphics.png", opens=magick)
def portable_network_graphics() -> bytes:
    """One gray pixel."""
    return png()


@fixture("image/jpeg_network_graphics.jng", opens=magick)
def jpeg_network_graphics() -> bytes:
    """One gray pixel, encoded as JPEG."""
    # Size, color (gray), depth, compression (JPEG), no interlacing, no opacity
    header = png_chunk(b"JHDR", pack(">II8B", 1, 1, 8, 8, 8, 0, 0, 0, 0, 0))
    return b"\x8bJNG\r\n\x1a\n" + header + png_chunk(b"JDAT", jpeg()) + png_chunk(b"IEND")


@fixture("image/multiple_image_network_graphics.mng", opens=magick)
def multiple_image_network_graphics() -> bytes:
    """One frame, which is a PNG image of one gray pixel."""
    # Size, ticks per second, layers with the background, frames, duration, profile (simplest)
    header = png_chunk(b"MHDR", pack(">7I", 1, 1, 0, 2, 1, 0, 1))
    return b"\x8aMNG\r\n\x1a\n" + header + png()[8:] + png_chunk(b"MEND")


# Formats of the Joint Photographic Experts Group


def segment(marker: int, data: bytes) -> bytes:
    """Returns a segment of a JPEG, JPEG-LS or JPEG 2000 stream."""
    return bytes([0xFF, marker]) + pack(">H", len(data) + 2) + data


@fixture("image/joint_photographic_experts_group.jpg", opens=magick)
def jpeg() -> bytes:
    """One gray pixel, with the smallest tables that can describe it."""

    def codes(table: int) -> bytes:
        """Returns a Huffman table with one code of one bit, for the value 0."""
        return segment(0xC4, bytes([table << 4, 1]) + zeros(16))

    quantization = segment(0xDB, b"\0" + b"\1" * 64)
    frame = segment(0xC0, pack(">BHHB", 8, 1, 1, 1) + b"\1\x11\0")
    scan = segment(0xDA, bytes([1, 1, 0, 0, 63, 0]))
    # One bit for the average, one for the end of the block, then ones up to the next byte
    data = b"\x3f"
    return b"\xff\xd8" + quantization + frame + codes(0) + codes(1) + scan + data + b"\xff\xd9"


@fixture(
    "image/jpeg_ls.jls",
    opens=python(
        "import imagecodecs; print(imagecodecs.jpegls_decode(open(path, 'rb').read()))",
        "imagecodecs",
        output="[[0]]",
    ),
)
def jpeg_ls() -> bytes:
    """One black pixel."""
    # Depth, height, width, number of components, then the identifier and sampling of the only one
    frame = segment(0xF7, pack(">BHHB", 8, 1, 1, 1) + b"\1\x11\0")
    # One component, its identifier and table, no loss, no interleaving, no transformation
    scan = segment(0xDA, bytes([1, 1, 0, 0, 0, 0]))
    # One bit for a run of black pixels up to the end of the line
    return b"\xff\xd8" + frame + scan + b"\x80\xff\xd9"


@fixture(
    "image/jpeg2000_codestream.j2k",
    opens=command("opj_decompress", "-i", "{}", "-o", "decoded.pgm"),
)
def jpeg2000_codestream() -> bytes:
    """One gray pixel, which is what an empty packet decodes to."""
    # Profile 0, sizes and origins of the image and of its tiles, one component of 8 bits
    size = segment(0x51, pack(">H8IH", 1, 1, 1, 0, 0, 1, 1, 0, 0, 1) + b"\7\1\1")
    # Options, order, layers, no color transform, no level, blocks of 64 by 64, reversible wavelet
    coding = segment(0x52, pack(">BBHB", 0, 0, 1, 0) + b"\0\4\4\0\1")
    # No quantization and 2 guard bits, exponent
    quantization = segment(0x5C, b"\x40\x40")
    # Index and size of the tile, index and number of its parts, then its empty packet
    tile = segment(0x90, pack(">HIBB", 0, 15, 0, 1)) + b"\xff\x93\0"
    return b"\xff\x4f" + size + coding + quantization + tile + b"\xff\xd9"


# Size, components, depth, compression, known colors, no rights, then the gray color space
JP2_HEADER = box(
    b"jp2h",
    box(b"ihdr", pack(">IIHBBBB", 1, 1, 1, 7, 7, 0, 0)),
    box(b"colr", b"\1\0\0" + pack(">I", 17)),
)


def jpeg2000(brands: bytes, *boxes: bytes) -> bytes:
    """Returns a JPEG 2000 file, the first of its `brands` being the major one."""
    signature = box(b"jP  ", b"\r\n\x87\n")
    return signature + box(b"ftyp", brands[:4], zeros(4), brands) + b"".join(boxes)


@fixture(
    "image/jpeg2000_part1.jp2",
    opens=python(
        "from jpylyzer import jpylyzer; print(jpylyzer.checkOneFile(path).findtext('isValid'))",
        "jpylyzer",
        output="True",
    ),
)
def jpeg2000_part1() -> bytes:
    """One gray pixel."""
    return jpeg2000(b"jp2 ", JP2_HEADER, box(b"jp2c", jpeg2000_codestream()))


@fixture(
    "image/jpeg2000_part2.jpf",
    opens=command(
        *("jasper", "--input", "{}", "--output", "decoded.pnm", "--output-format", "pnm"),
        quiet=True,
    ),
)
def jpeg2000_part2() -> bytes:
    """One gray pixel, in a file that needs no extension."""
    # Size of the masks, two masks, no standard feature, no vendor feature
    requirements = box(b"rreq", pack(">BBBHH", 1, 0, 0, 0, 0))
    codestream = box(b"jp2c", jpeg2000_codestream())
    return jpeg2000(b"jpx jp2 ", requirements, JP2_HEADER, codestream)


@fixture("image/jpeg2000_part6.jpm", opens=magick)
def jpeg2000_part6() -> bytes:
    """A page with one gray pixel, which is also the thumbnail that any JPEG 2000 decoder shows."""
    data = jpeg2000_codestream()
    start = jpeg2000(b"jpm jp2 ", JP2_HEADER, box(b"jp2c"))
    # Objects, height, width, orientation, background (white)
    page = box(b"phdr", pack(">HIIHH", 1, 1, 1, 1, 1))
    # Identifier, height, width, position, style (image without a mask)
    layout = box(b"lhdr", pack(">HIIIIB", 1, 1, 1, 0, 0, 2))
    # Type (image), with a codestream, position, then the location of the codestream in this file
    image = box(b"ohdr", pack(">BBIIQIH", 1, 0, 0, 0, len(start), len(data), 0))
    page = box(b"page", page, box(b"lobj", layout, box(b"objc", image, JP2_HEADER)))

    def pages(offset: int, size: int) -> tuple[bytes, bytes]:
        """Returns the header of the document and its collection of pages, which it locates."""
        # Number of pages, location and size of the only one, in this file, flags
        table = box(b"pcol", box(b"pagt", pack(">IQIHB", 1, offset + size, len(page), 0, 1)))
        # Pages, profile, no external data, collection, codecs of the masks and images, no rights
        header = pack(">IBBQIBBB", 1, 0, 1, offset, size, 16, 16, 0)
        return box(b"mhdr", header), table

    start = jpeg2000(b"jpm jp2 ", JP2_HEADER, box(b"jp2c", data))
    header, table = pages(0, 0)
    return start + b"".join(pages(len(start + header), len(table))) + page


@fixture(
    "image/jpeg_xr.jxr",
    opens=python(
        "import imagecodecs; print(imagecodecs.jpegxr_decode(open(path, 'rb').read()))",
        "imagecodecs",
        output="[[128]]",
    ),
)
def jpeg_xr() -> bytes:
    """One gray pixel, in a block that has no other coefficient than its average."""
    # Versions, no tile, spatial order, no rotation, index or overlap, short sizes, long words
    data = b"WMPHOTO\0" + bits("0001 0 001 0 0 000 0 00 1 1 000000")
    # Color (gray) and depth (8 bits), width and height minus 1
    data += bits("0000 0001") + pack(">HH", 0, 0)
    # Internal color (gray), no scale, only averages, whose quantization is 1 everywhere
    data += bits("000 0 0011 1 00000001")
    # No profile, start of the tile, then the average: no high part, low part on 8 bits
    data += zeros(2) + b"\0\0\1\0" + bits("0 00000000")
    # Tags: format of the pixels, width, height, offset and size of the data
    tags = pack("<HHII", 0xBC01, 1, 16, 74)
    values = {0xBC80: 1, 0xBC81: 1, 0xBCC0: 90, 0xBCC1: len(data)}
    tags += b"".join(pack("<HHII", tag, 4, 1, value) for tag, value in values.items())
    # Signature, version, offset of the tags, their number
    header = b"II\xbc\1" + pack("<IH", 8, 5) + tags + zeros(4)
    # The identifier of the format of the pixels, gray on 8 bits
    return header + bytes.fromhex("24c3dd6f034efe4bb1853d77768dc908") + data


decoded = command("djxl", "{}", "decoded.png")


@fixture("image/jpeg_xl_1.jxl", opens=decoded)
def jpeg_xl_codestream() -> bytes:
    """One black pixel."""
    # Not a multiple of 8, height minus 1 on 9 bits, square, default metadata and colors
    size = bits("0 00 000000000 100 1 1", reverse=True)
    # Not by default, regular, modular, no flag, scale of 1, smallest groups, one pass, full size
    frame = "0 00 1 00 00 00 00 0"
    # Replaces the previous one, last, no name, default filters, no extension, sections in order
    frame += "00 1 00 1 00 0"
    # Codes: no repetition, prefixes, plain numbers, a single symbol, which thus takes no bit
    codes = "0 {} 1 0000 0"
    # Default quantization, no global tree, own tree, default predictor, no transformation
    section = "1 0 0 1 00"
    # Codes of the tree, which is a leaf, shared by its 6 contexts, then those of the pixels
    section += codes.format("1 00") + codes.format("")
    # Size of the section, on 10 bits
    index = "00 1100000000"
    parts = [bits(part, reverse=True) for part in (frame, index, section)]
    return b"\xff\x0a" + size + b"".join(parts)


@fixture("image/jpeg_xl_2.jxl", opens=decoded)
def jpeg_xl() -> bytes:
    """One black pixel, in the container that the metadata need."""
    signature = box(b"JXL ", b"\r\n\x87\n") + box(b"ftyp", b"jxl ", zeros(4), b"jxl ")
    return signature + box(b"jxlc", jpeg_xl_codestream())


@fixture("image/jpeg_xs_codestream.jxsc", opens=command("jxs_decoder", "{}", "decoded.pgm"))
def jpeg_xs_codestream() -> bytes:
    """Two gray pixels, which is the least that the wavelet can split."""
    # Depth and sampling of the only component, gain and priority of its low and high frequencies
    data = segment(0x13, b"\x08\x11") + segment(0x14, b"\1\0\0\1")
    # Index of the slice, then its only lines: size, quantization, refinement, no prediction
    data += segment(0x20, zeros(2)) + b"\0\0\6" + zeros(3)
    # Not raw, sizes of the values, of their numbers of bits (null) and of the signs, then the end
    data += bits(f"0 {0:015b} {1:013b} {0:011b}") + b"\0\xff\x11"
    # Size of the file, any profile and level, width, height, one column, lines of a slice
    header = pack(">IHHHHHH", 34 + len(data), 0, 0, 2, 1, 0, 1)
    # Components, values in a group, groups in a set, precision in bits
    header += bytes([1, 4, 8, 20])
    # Bits of the fractions and of the raw sizes, order, colors, levels across and down, modes
    header += bits("1000 0100 0 000 0000 0001 0000 00000000")
    # No capability is needed
    return b"\xff\x10" + segment(0x50, b"") + segment(0x12, header) + data


@fixture(
    "image/jpeg_xs.jxs",
    unconfirmed="the only free reader of its boxes, oxideav-jpegxs, looks for the header under a "
    "type that the first edition of the standard misprints; it accepts all the rest",
)
def jpeg_xs() -> bytes:
    """The same pixels, in the file of the third part of the standard."""
    # Height, width, components, depth, compression (JPEG XS), known colors, no rights
    header = box(b"ihdr", pack(">IIHBBBB", 1, 2, 1, 7, 12, 0, 0))
    # Method (ITU-T H.273), priority, approximation, primaries, transfer and matrix, full range
    header += box(b"colr", pack(">BBBHHHB", 5, 0, 0, 1, 1, 1, 0x80))
    signature = box(b"JXS ", b"\r\n\x87\n") + box(b"ftyp", b"jxs ", zeros(4), b"jxs ")
    return signature + box(b"jp2h", header) + box(b"jp2c", jpeg_xs_codestream())


# High Efficiency Image File Format and the other formats based on a video codec


def unit(kind: int, data: bytes) -> bytes:
    """Returns a unit of an HEVC stream, in which no data can look like the start of a unit."""
    return bytes([kind << 1, 1]) + re.sub(rb"\0\0(?=[\0-\3])", b"\0\0\3", data)


# Profile (main) and compatible ones, progressive frames, level 1
PROFILE = b"\1" + pack(">I", 0x60000000) + b"\x90" + zeros(5) + b"\x1e"

# HEVC stream of a gray picture of 8 by 8 pixels, which is the smallest possible one
HEVC_PARAMETERS = [
    # Video: one layer, profile, one picture to keep, no timing, end
    unit(32, b"\x0c\1\xff\xff" + PROFILE + bits("1 1 1 1 000000 1 0 0 1")),
    # Sequence: profile, halved chroma, width, height, no crop, 8 bits, one picture to keep,
    # blocks of 8 to 16 pixels, transforms of 4 to 8, no tool, no reference, end
    unit(
        33,
        b"\1"
        + PROFILE
        + bits("1 010 0001001 0001001 0 1 1 1 1111 1 010 1 010 1 1 0000 1 00 0 0 0 1"),
    ),
    # Picture: no tool, default quantization, no offset, no tile, no filter, end
    unit(34, bits("1 1 0 0 000 0 0 1 1 1 0 0 0 1 1 0 0 0 0 0 0 0 0 0 0 1 0 0 1")),
]
# First slice of the picture, intra, default quantization, then a block of 8 pixels whose
# prediction, from no neighbor, is the middle gray, without any residue
HEVC_SLICE = unit(20, bits("1 0 1 011 1 1") + b"\6\x77")

# Its description: profile, no parallelism, halved chroma, 8 bits, one layer, sizes on 4 bytes,
# then the type and number of each kind of parameters, with their size
HEVC = box(
    b"hvcC",
    b"\1" + PROFILE + b"\xf0\0\xfc\xfd\xf8\xf8\0\0\x0f\3",
    *(bytes([0x80 | data[0] >> 1]) + pack(">HH", 1, len(data)) + data for data in HEVC_PARAMETERS),
)

# AV1 stream of a gray picture of one pixel. Sequence: profile, one still picture, level, sizes on
# one bit, no tool, 8 bits, no chroma, full range, no grain, end
AV1_SEQUENCE = b"\x0a\4" + bits("000 1 1 00000 0000 0000 0 0 0 0 0 0 0 0 0 1 0 1 0 1")
# Frame: fixed probabilities, no tool, same size, one tile, no quantization, no segment, then a
# block whose prediction, from no neighbor, is the middle gray, without any residue
AV1_PICTURE = AV1_SEQUENCE + b"\x32\3" + bits("1 0 0 1 00000000 0 0 0 0") + b"\x91"
# Its description: version, profile, level, no chroma
AV1 = box(b"av1C", b"\x81\0\x1c\0", AV1_SEQUENCE)

# Codec, its description, data, size of the picture and number of channels
HEVC_IMAGE = b"hvc1", HEVC, pack(">I", len(HEVC_SLICE)) + HEVC_SLICE, 8, 3
AV1_IMAGE = b"av01", AV1, AV1_PICTURE, 1, 1

# The tracks of images have the same header as those of videos
MEDIA_HEADERS[b"pict"] = MEDIA_HEADERS[b"vide"]


def still(
    brands: list[bytes], codec: bytes, description: bytes, data: bytes, size: int, channels: int
) -> bytes:
    """Returns a file with one image, the first of its `brands` being the major one."""
    file_type = box(b"ftyp", brands[0], zeros(4), *brands)

    def metadata(offset: int) -> bytes:
        # Version, identifier, no protection, codec, no name
        item = box(b"infe", b"\2\0\0\0" + pack(">HH", 1, 0), codec, b"\0")
        # Sizes of the fields, then one item: identifier, file, extents, offset and size
        location = pack(">HHHHHII", 0x4400, 1, 1, 0, 1, offset, len(data))
        properties = box(
            b"ipco",
            description,
            full_box(b"ispe", 0, pack(">II", size, size)),
            full_box(b"pixi", 0, bytes([channels]) + b"\x08" * channels),
        )
        # One item: identifier, number of properties, their indexes, the first being essential
        links = full_box(b"ipma", 0, pack(">IHB", 1, 1, 3) + b"\x81\2\3")
        return full_box(
            b"meta",
            0,
            full_box(b"hdlr", 0, zeros(4), b"pict", zeros(13)),
            full_box(b"pitm", 0, pack(">H", 1)),
            full_box(b"iloc", 0, location),
            full_box(b"iinf", 0, pack(">H", 1), item),
            box(b"iprp", properties, links),
        )

    offset = len(file_type + metadata(0)) + 8
    return file_type + metadata(offset) + box(b"mdat", data)


def sequence(
    brands: list[bytes], codec: bytes, description: bytes, data: bytes, size: int, _channels: int
) -> bytes:
    """Returns a file with a sequence of one image, which is a track of a movie."""
    # Only intra prediction, no reference
    constraints = full_box(b"ccst", 0, pack(">I", 3 << 30))
    return movie(brands, b"pict", visual_entry(codec, description, constraints, size=size), data)


for name, make, brands, image, options in (
    ("av1_image_file_format_1.avif", still, [b"avif", b"mif1", b"miaf"], AV1_IMAGE, ["avifdec"]),
    # The major brand can be that of any image, as long as the other ones tell the codec
    ("av1_image_file_format_2.avif", still, [b"mif1", b"avif", b"miaf"], AV1_IMAGE, ["avifdec"]),
    (
        "av1_image_file_format_sequence.avif",
        sequence,
        [b"avis", b"msf1", b"miaf"],
        AV1_IMAGE,
        ["avifdec"],
    ),
    ("high_efficiency_image_coding.heic", still, [b"heic", b"mif1"], HEVC_IMAGE, ["heif-dec"]),
    (
        "high_efficiency_image_coding_sequence.heics",
        sequence,
        [b"hevc", b"msf1"],
        HEVC_IMAGE,
        ["heif-dec", "--sequence"],
    ),
    ("high_efficiency_image_file_format.heif", still, [b"mif1", b"heic"], HEVC_IMAGE, ["heif-dec"]),
    (
        "high_efficiency_image_file_format_sequence.heifs",
        sequence,
        [b"msf1", b"hevc"],
        HEVC_IMAGE,
        ["heif-dec", "--sequence"],
    ),
):
    opened = command(*options, "{}", "decoded.png")
    fixture(f"image/{name}", opens=opened)(partial(make, brands, *image))


@fixture("image/better_portable_graphics.bpg", opens=command("bpgdec", "-o", "decoded.ppm", "{}"))
def better_portable_graphics() -> bytes:
    """One gray pixel."""
    # Blocks of 8 to 16 pixels, transforms of 4 to 8, no tool, end
    header = bits("1 010 1 010 1 0 0 0 0 1")
    data = bytes([len(header)]) + header + HEVC_PARAMETERS[2] + b"\0\0\1" + HEVC_SLICE
    # Halved chroma and 8 bits, color space, width, height, size of the data
    return b"BPG\xfb\x20\0\1\1" + bytes([len(data)]) + data


@fixture("image/webp.webp", opens=magick)
def webp() -> bytes:
    """One gray pixel, without loss."""
    # Width and height minus 1, no opacity, version, no transformation, cache or group of codes
    data = f"{0:028b} 0 000 0 0 0"
    # Codes of the green, red, blue, opacity and distances: one symbol of 8 bits, that takes no bit
    data += "".join("1 0 1" + f"{value:08b}"[::-1] for value in (128, 128, 128, 255, 0))
    return riff(b"WEBP", riff_chunk(b"VP8L", b"\x2f" + bits(data, reverse=True)))


@fixture(
    "image/free_lossless_image_format.flif",
    opens=command("flif", "-d", "-v", "-v", "{}", "decoded.pgm", output="Checksum verified"),
)
def free_lossless_image_format() -> bytes:
    """One black pixel."""
    # Not interlaced gray, 8 bits, width and height minus 1, no metadata, then the entropy coder:
    # default settings, no transformation, a tree of one leaf, an expected pixel, the checksum
    return b"FLIF11\0\0\0" + bytes.fromhex("3f5279990a0000")


# Bitmaps


# Reads a portable map completely, unlike the other programs
netpbm = command("pamtopnm", "{}", quiet=True)


def portable_map(kind: int, maximum: bytes, pixel: bytes) -> bytes:
    """Returns a portable map of one pixel, `kind` being the digit of its signature."""
    return b"P%d\n1 1\n%s%s" % (kind, maximum, pixel)


# The signatures P1 to P3 announce texts, and P4 to P6 the same images as bytes
for kind, (name, extension, maximum, text, data) in enumerate(
    (
        ("portable_bit_map", "pbm", b"", b"1\n", b"\x80"),
        ("portable_gray_map", "pgm", b"255\n", b"128\n", b"\x80"),
        ("portable_pixel_map", "ppm", b"255\n", b"128 128 128\n", b"\x80" * 3),
    ),
    1,
):
    fixture(f"image/{name}_1.{extension}", opens=netpbm)(partial(portable_map, kind, maximum, text))
    fixture(f"image/{name}_2.{extension}", opens=netpbm)(
        partial(portable_map, kind + 3, maximum, data)
    )


@fixture("image/portable_arbitrary_map.pam", opens=netpbm)
def portable_arbitrary_map() -> bytes:
    """One gray pixel."""
    header = b"P7\nWIDTH 1\nHEIGHT 1\nDEPTH 1\nMAXVAL 255\nTUPLTYPE GRAYSCALE\nENDHDR\n"
    return header + b"\x80"


def portable_floatmap(signature: bytes, channels: int) -> bytes:
    """Returns one gray pixel. The sign of the scale tells that it is in little-endian order."""
    return signature + b"\n1 1\n-1.0\n" + pack("<f", 0.5) * channels


for index, (signature, channels) in enumerate(((b"PF", 3), (b"Pf", 1)), 1):
    make = partial(portable_floatmap, signature, channels)
    fixture(f"image/portable_floatmap_{index}.pfm", opens=command("pfmtopam", "{}"))(make)


@fixture("image/windows_bitmap.bmp", opens=magick)
def windows_bitmap() -> bytes:
    """One gray pixel."""
    # Size of the file, reserved field, offset of the pixels
    header = b"BM" + pack("<III", 58, 0, 54)
    # Size of the header, width, height, planes, depth, no compression, size, resolution, no palette
    header += pack("<IiiHHIIiiII", 40, 1, 1, 1, 24, 0, 4, 0, 0, 0, 0)
    return header + b"\x80\x80\x80\0"


def microsoft_paint(signature: bytes, data: bytes) -> bytes:
    """Returns one black pixel."""
    # Size, aspect ratios of the screen and of the printer, size of the page, unused correction
    header = signature + pack("<10H", 1, 1, 1, 1, 1, 1, 1, 1, 0, 0)
    # Sum of these words, padding
    return header + pack("<H6x", reduce(xor, struct.unpack("<12H", header))) + data


# Windows 1 stores the pixels, and Windows 2 the sizes of the lines before their compressed bytes:
# here a number of bytes that do not repeat, then this byte
for index, options in enumerate(((b"DanM", b"\0"), (b"LinS", b"\2\0\1\0")), 1):
    fixture(f"image/microsoft_paint_{index}.msp", opens=pillow("0"))(
        partial(microsoft_paint, *options)
    )


def graphics_interchange_format(version: bytes, extension: bytes) -> bytes:
    """Returns one gray pixel."""
    # Size, palette of two colors, background, aspect ratio, then the palette
    header = b"GIF" + version + pack("<HHBBB", 1, 1, 0x80, 0, 0) + b"\x80\x80\x80\xff\xff\xff"
    # Position, size, no palette
    image = b"," + pack("<HHHHB", 0, 0, 1, 1, 0)
    # Size of the codes, then the codes on 3 bits: beginning, first color, end
    return header + extension + image + b"\2\2" + bits("001 000 101", reverse=True) + b"\0;"


# The version 89a adds the extensions, such as the delay and the transparency (none here)
for index, options in enumerate(((b"87a", b""), (b"89a", b"!\xf9\4\0\0\0\0\0")), 1):
    make = partial(graphics_interchange_format, *options)
    fixture(f"image/graphics_interchange_format_{index}.gif", opens=command("giftopnm", "{}"))(make)


def interleaved_bitmap(kind: bytes, planes: int) -> bytes:
    """Returns two gray pixels, whose index in the palette is 0."""
    # Size, position, planes, no mask, no compression, transparent color, aspect ratio, screen
    header = pack(">HHhhBBBBHBBhh", 2, 1, 0, 0, planes, 0, 0, 0, 0, 1, 1, 2, 1)
    chunks = {b"BMHD": header, b"CMAP": b"\x80\x80\x80\xff\xff\xff", b"BODY": zeros(2)}
    return iff(kind, *(riff_chunk(name, data, ">") for name, data in chunks.items()))


# The Amiga interleaves the lines of the planes, and the PC stores a byte per pixel
for index, options in enumerate(((b"ILBM", 1), (b"PBM ", 8)), 1):
    fixture(f"image/interleaved_bitmap_{index}.iff", opens=command("ilbmtoppm", "{}"))(
        partial(interleaved_bitmap, *options)
    )


@fixture("image/picture_exchange.pcx", opens=magick)
def picture_exchange() -> bytes:
    """One gray pixel, whose colors are in three planes."""
    # Version, compression, depth, limits, resolution, palette
    header = pack("<BBBB4HHH", 10, 5, 1, 8, 0, 0, 0, 0, 72, 72) + zeros(48)
    # Reserved field, planes, bytes per line, kind of palette (color), size of the screen
    header += pack("<BBHHHH", 0, 3, 2, 1, 0, 0)
    return header.ljust(128, b"\0") + b"\x80\0" * 3


@fixture(
    "image/dcx.dcx",
    opens=python(
        "from PIL import Image; image = Image.open(path); image.seek(1); image.load();"
        "print(image.n_frames, 'pages')",
        "pillow",
        output="2 pages",
    ),
)
def dcx() -> bytes:
    """Two pages, which are PCX images of one gray pixel."""
    page = picture_exchange()
    # Signature, offset of each page, end of the list
    return pack("<4I", 987654321, 16, 16 + len(page), 0) + page * 2


@fixture("image/quite_ok_image.qoi", opens=magick)
def quite_ok_image() -> bytes:
    """One black pixel."""
    # Width, height, channels, color space, then the previous pixel repeated once, and the end
    return b"qoif" + pack(">IIBB", 1, 1, 3, 0) + b"\xc0" + zeros(7) + b"\1"


@fixture("image/farbfeld.ff", opens=magick)
def farbfeld() -> bytes:
    """One gray pixel."""
    # Width, height, red, green, blue and opacity
    return b"farbfeld" + pack(">II4H", 1, 1, 0x8080, 0x8080, 0x8080, 0xFFFF)


@fixture("image/silicon_graphics_image.sgi", opens=magick)
def silicon_graphics_image() -> bytes:
    """One gray pixel."""
    # Signature, no compression, bytes per channel, dimensions, width, height, channels, limits
    header = pack(">HBBHHHHII", 474, 0, 1, 2, 1, 1, 1, 0, 255)
    # Reserved field, name, no palette
    return (header + zeros(4) + b"Fixture".ljust(80, b"\0") + zeros(4)).ljust(512, b"\0") + b"\x80"


@fixture("image/sun_raster.ras", opens=magick)
def sun_raster() -> bytes:
    """One gray pixel."""
    # Signature, width, height, depth, size of the data, type (standard), no palette
    header = pack(">8I", 0x59A66A95, 1, 1, 8, 2, 1, 0, 0)
    # A line has an even size
    return header + b"\x80\0"


@fixture(
    "image/truevision_tga_1.tga",
    opens=bun(
        'import { decodeTga } from "@lunapaint/tga-codec@0.2.0";'
        "const data = new Uint8Array(await Bun.file(path).arrayBuffer());"
        "const { image, details } = await decodeTga(data, { strictMode: true });"
        "console.log(image.data.join(), details.extensionArea.softwareId);",
        f"128,128,128,255 {CREATOR}",
    ),
)
def truevision_tga2() -> bytes:
    """One gray pixel, with the extension and the footer of the version 2."""
    # Size, author, comments, date, job and its duration
    extension = pack("<H41s324s6H41s6x", 495, b"", b"", 1, 1, 2026, 0, 0, 0, b"")
    # Program, its version and letter, no background color, square pixels, no gamma
    extension += pack("<41sHc4xHHHH", CREATOR.encode(), 100, b" ", 1, 1, 0, 0)
    image = truevision_tga()
    # No table of colors, thumbnail, table of lines or opacity, then the offset of the extension
    return image + extension + zeros(13) + pack("<II", len(image), 0) + b"TRUEVISION-XFILE.\0"


@fixture("image/truevision_tga_2.tga", opens=magick)
def truevision_tga() -> bytes:
    """One gray pixel, in the original format, which has no signature."""
    # No name, no palette, colors, then the palette: first color, number, depth
    header = pack("<BBBHHB", 0, 0, 2, 0, 0, 0)
    # Position, size, depth, no opacity
    return header + pack("<HHHHBB", 0, 0, 1, 1, 24, 0) + b"\x80\x80\x80"


@fixture("image/radiance_hdr.hdr", opens=magick)
def radiance_hdr() -> bytes:
    """One gray pixel, as three mantissas and an exponent."""
    return b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y 1 +X 1\n\x80\x80\x80\x80"


@fixture("image/magick_image_file_format.miff", opens=magick)
def magick_image_file_format() -> bytes:
    """One gray pixel."""
    header = "id=ImageMagick  version=1.0\nclass=DirectClass\ncolumns=1  rows=1  depth=8\n\f\n:\x1a"
    return header.encode() + b"\x80\x80\x80"


@fixture("image/x_pixmap.xpm", opens=command("cxpm", "{}"))
def x_pixmap() -> bytes:
    """One gray pixel, as the source code of a table in C."""
    # Width, height, colors, characters per pixel, then the color of the space, and the pixel
    lines = ["1 1 1 1", "  c #808080", " "]
    table = ",\n".join(f'"{line}"' for line in lines)
    return f"/* XPM */\nstatic char *fixture[] = {{\n{table}\n}};\n".encode()


@fixture("image/x_bitmap.xbm", opens=command("xbmtopbm", "{}"))
def x_bitmap() -> bytes:
    """One black pixel, as the source code of a table in C."""
    size = b"#define fixture_width 1\n#define fixture_height 1\n"
    return size + b"static unsigned char fixture_bits[] = {\n   0x01};\n"


@fixture(
    "image/x_window_dump.xwd",
    opens=command(
        *("magick", "{}", "-format", "%[pixel:p{0,0}]", "info:"),
        output="srgb(128,128,128)",
        quiet=True,
    ),
)
def x_window_dump() -> bytes:
    """One gray pixel, which is the content of a window."""
    name = b"Fixture\0"
    # Size of the header, version, format (ZPixmap), depth, width, height, offset
    header = pack(">7I", 100 + len(name), 7, 2, 24, 1, 1, 0)
    # Order of the bytes, unit and order of the bits, alignment, bits per pixel, bytes per line
    header += pack(">6I", 1, 32, 1, 32, 32, 4)
    # Class (true color), masks of the red, green and blue, their bits, colors, none being stored
    header += pack(">7I", 4, 0xFF0000, 0xFF00, 0xFF, 8, 256, 0)
    # Width, height, position and border of the window
    header += pack(">5I", 1, 1, 0, 0, 0)
    return header + name + b"\0\x80\x80\x80"


def psd_tools(version: int) -> Reader:
    """Returns a reader that decodes a Photoshop document and checks its version and its pixel."""
    return python(
        "from psd_tools import PSDImage; image = PSDImage.open(path);"
        "print(image.version, image.topil().getpixel((0, 0)))",
        "psd-tools",
        output=f"{version} 128\n",
    )


@fixture("image/adobe_photoshop_document.psd", opens=psd_tools(1))
def adobe_photoshop_document() -> bytes:
    """One gray pixel, without any layer."""
    # Version, reserved field, channels, height, width, depth, mode (gray)
    header = b"8BPS" + pack(">H6xHIIHH", 1, 1, 1, 1, 8, 1)
    # Sizes of the palette, resources and layers, no compression
    return header + pack(">IIIH", 0, 0, 0, 0) + b"\x80"


@fixture("image/adobe_photoshop_large_document.psb", opens=psd_tools(2))
def adobe_photoshop_large_document() -> bytes:
    """One gray pixel, in the version for the images of more than 30,000 pixels on a side."""
    # Version, reserved field, channels, height, width, depth, mode (gray)
    header = b"8BPS" + pack(">H6xHIIHH", 2, 1, 1, 1, 8, 1)
    # Sizes of the palette and resources, then of the layers, on 8 bytes, no compression
    return header + pack(">IIQH", 0, 0, 0, 0) + b"\x80"


@fixture("image/paintshop_pro_image.pspimage", opens=gimp("(128 128 128)", "file-psp"))
def paintshop_pro_image() -> bytes:
    """A line of four gray pixels, for the version 9 of the program."""

    def block(kind: int, *content: bytes) -> bytes:
        data = b"".join(content)
        return b"~BK\0" + pack("<HI", kind, len(data)) + data

    def chunk(data: bytes) -> bytes:
        return pack("<I", 4 + len(data)) + data

    # Width, height, resolution per inch, no compression, depth, planes, colors
    attributes = pack("<iidBHHHI", 4, 1, 72, 1, 0, 24, 1, 1 << 24)
    # Not gray, size of the pixels, active layer, number of layers, contents (a background)
    attributes += pack("<BIiHI", 0, 12, 0, 1, 0x10000001)
    name, limits = b"Background", pack("<4i", 0, 0, 4, 1)
    # Name, kind (pixels), limits, opaque, normal mode, visible, not protected, no group
    layer = pack("<H", len(name)) + name + b"\1" + limits * 2 + b"\xff\0\1\0\0"
    # Limits and options of the mask, number and values of the blend ranges, highlight
    layer += zeros(32 + 3 + 2 + 40 + 5)
    # Sizes on the disk and in memory, kind (image), color, then its line
    channels = [block(5, chunk(pack("<IIHH", 4, 4, 0, color)), b"\x80" * 4) for color in (1, 2, 3)]
    # Number of bitmaps and of channels
    layer = block(4, chunk(layer), chunk(pack("<HH", 1, 3)), *channels)
    # Signature, version of the format
    header = b"Paint Shop Pro Image File\n\x1a".ljust(32, b"\0") + pack("<HH", 7, 0)
    return header + block(0, chunk(attributes)) + block(3, layer)


@fixture("image/xcf.xcf", opens=magick)
def xcf() -> bytes:
    """A layer of one gray pixel, for any version of GIMP."""
    name = b"Background\0"
    # Width, height, colors (gray), then the properties: no compression, end
    header = b"gimp xcf file\0" + pack(">III", 1, 1, 1) + pack(">IIB", 17, 1, 0) + zeros(8)
    # Width, height, kind (gray), name, end of the properties
    layer = pack(">IIII", 1, 1, 2, len(name)) + name + zeros(8)
    # Offset of the only layer, then the empty offsets that end the layers and the channels
    offset = len(header) + 12
    header += pack(">III", offset, 0, 0) + layer
    # Each part ends with the offset of the next one, and that of the mask or of the end
    header += pack(">II", len(header) + 8, 0)
    # Pyramid of the layer: width, height, bytes per pixel
    header += pack(">III", 1, 1, 1) + pack(">II", len(header) + 20, 0)
    # Its only level: width, height, then its only tile
    return header + pack(">II", 1, 1) + pack(">II", len(header) + 16, 0) + b"\x80"


@fixture("image/gimp_brush.gbr", opens=pillow("128"))
def gimp_brush() -> bytes:
    """One gray pixel."""
    name = b"Fixture\0"
    # Size of the header, version, width, height, channels, signature, space between the prints
    header = pack(">5I4sI", 28 + len(name), 2, 1, 1, 1, b"GIMP", 10)
    return header + name + b"\x80"


# GIMP shows the opposite of the opacity of a brush
@fixture("image/gimp_image_pipe.gih", opens=gimp("(127)"))
def gimp_image_pipe() -> bytes:
    """Two brushes of one gray pixel, which take turns."""
    # Number and size of the cells, space between the prints, then the only dimension of the pipe:
    # number of brushes, choice of the next one
    options = "ncells:2 cellwidth:1 cellheight:1 step:10 dim:1 cols:1 rows:1 placement:constant"
    options += " rank0:2 sel0:incremental"
    return f"Fixture\n2 {options}\n".encode() + gimp_brush() * 2


@fixture("image/gimp_pattern.pat", opens=gimp("(128)"))
def gimp_pattern() -> bytes:
    """One gray pixel."""
    name = b"Fixture\0"
    # Size of the header, version, width, height, channels, signature
    header = pack(">5I4s", 24 + len(name), 1, 1, 1, 1, b"GPAT")
    return header + name + b"\x80"


@fixture(
    "image/apple_icon_image.icns",
    opens=python("from PIL import Image; Image.open(path).load()", "pillow"),
)
def apple_icon_image() -> bytes:
    """A gray icon of 16 by 16 pixels."""

    def element(kind: bytes, data: bytes) -> bytes:
        return kind + pack(">I", 8 + len(data)) + data

    # Each channel repeats its byte 130 and then 126 times
    colors = element(b"is32", b"\xff\x80\xfb\x80" * 3)
    return element(b"icns", colors + element(b"s8mk", b"\xff" * 256))


def icon(kind: int, first: int, second: int) -> bytes:
    """Returns a Windows icon (1) or cursor (2) of one gray pixel.

    The two other numbers are the planes and depth of an icon, or the active point of a cursor.
    """
    # Size of the header, width, height with the mask, planes, depth, then unused fields
    image = pack("<IiiHHIIiiII", 40, 1, 2, 1, 32, 0, 0, 0, 0, 0, 0) + b"\x80\x80\x80\xff" + zeros(4)
    # Kind, number of images: width, height, colors, reserved field, both numbers, size, offset
    directory = pack("<HHHBBBBHHII", 0, kind, 1, 1, 1, 0, 0, first, second, len(image), 22)
    return directory + image


@fixture("image/windows_icon.ico", opens=command("winicontopam", "{}"))
def windows_icon() -> bytes:
    """One gray pixel."""
    return icon(1, 1, 32)


@fixture("image/windows_cursor.cur", opens=magick)
def windows_cursor() -> bytes:
    """One gray pixel, which is also the active point."""
    return icon(2, 0, 0)


@fixture(
    "image/windows_animated_cursor.ani",
    opens=python(
        "from win2xcur.parser import open_blob;"
        "print(len(open_blob(open(path, 'rb').read()).frames), 'frame')",
        "win2xcur",
        output="1 frame",
    ),
)
def windows_animated_cursor() -> bytes:
    """One frame, which is a cursor of one gray pixel."""
    # Size, frames, steps, unused fields, duration (10/60 of a second), frames are icons
    header = riff_chunk(b"anih", pack("<9I", 36, 1, 1, 0, 0, 0, 0, 10, 1))
    frames = riff_chunk(b"LIST", b"fram" + riff_chunk(b"icon", windows_cursor()))
    return riff(b"ACON", header, frames)


# Builds deark, which extracts the icon of an array before it converts it
deark = python(
    """
import os, subprocess, tarfile
from urllib.request import urlopen
from PIL import Image
site = "https://github.com/jsummers/deark/archive/refs/tags"
with urlopen(f"{site}/v1.7.3.tar.gz") as source:
    tarfile.open(fileobj=source, mode="r|gz").extractall(filter="data")
build = ["make", "-j4", "-C", "deark-1.7.3", "CFLAGS=-std=c99 -w"]
subprocess.run(build, check=True, capture_output=True)
icon = "output.000.os2.ico"
subprocess.run(["deark-1.7.3/deark", path], check=True)
if os.path.exists(icon):
    subprocess.run(["deark-1.7.3/deark", icon], check=True)
print(Image.open("output.000.png").convert("RGBA").getpixel((0, 0)))
""",
    "pillow",
    output="(128, 128, 128, 255)\n",
)


def os2_icon(array: bytes) -> bytes:
    """Returns an icon of one gray pixel for OS/2, after the header of an array if it is in one."""

    def header(offset: int, height: int, depth: int) -> bytes:
        """Returns the header of a bitmap, whose pixels are at the given offset."""
        # Size of both parts, active point, offset, size of the second part, width, height, planes,
        # depth
        return b"CI" + pack("<IHHIIHHHH", 26, 0, 0, offset, 12, 1, height, 1, depth)

    # Bitmap of the masks, one above the other, with its colors, then that of the colors
    start = len(array) + 26 + 6 + 26
    icon = array + header(start, 2, 1) + b"\0\0\0\xff\xff\xff" + header(start + 8, 1, 24)
    # Null masks, for an opaque pixel, then its color, by lines of 4 bytes
    return icon + zeros(8) + b"\x80\x80\x80\0"


@fixture("image/os2_icon_1.ico", opens=deark)
def os2_icon_in_an_array() -> bytes:
    """One gray pixel, in an array that can hold an icon for each kind of screen."""
    # Size with the header of the first bitmap, offset of the next icon (none), screen (any)
    return os2_icon(b"BA" + pack("<IIHH", 40, 0, 0, 0))


@fixture("image/os2_icon_2.ico", opens=deark)
def os2_icon_alone() -> bytes:
    """One gray pixel."""
    return os2_icon(b"")


# Formats for photographs


@fixture("image/kodak_photo_cd.pcd", opens=ffmpeg)
def kodak_photo_cd() -> bytes:
    """A gray image in the three resolutions that every file stores without compression.

    They take 786,432 bytes, and a decoder refuses a file that lacks one of them.
    """

    def image(width: int, height: int) -> bytes:
        # Two lines of luminance, then one of each chrominance, whose resolution is halved
        lines = b"\x5b" * 2 * width + b"\x9c" * (width // 2) + b"\x89" * (width // 2)
        return lines * (height // 2)

    # Versions of the format and of the program, magnification, dates of the scan and of the file
    header = b"PCD_IPI" + pack(">6BII", 0, 6, 1, 0, 1, 0, DATE, DATE)
    # Medium (synthetic image), product, no scanner, workstation
    header += b"\x08" + b"Fixture".ljust(88) + zeros(2) + b"Fixture".ljust(20)
    # Characters (ISO 646), no other set, laboratory
    header += b"\3" + zeros(32) + b"Fixture".ljust(60)
    data = b"\xff" * 2048 + header
    for offset, width in ((8192, 192), (47104, 384), (196608, 768)):
        data = data.ljust(offset, b"\0") + image(width, width * 2 // 3)
    return data


@fixture(
    "image/multi_resolution_seamless_image_database.sid",
    incomplete="the coefficients of its wavelet, whose coding LizardTech keeps secret",
)
def multi_resolution_seamless_image_database() -> bytes:
    """One black pixel in the second generation of the format, whose only band is empty.

    LizardTech does not document its format either: this layout is what the known files share.
    """
    # Version, channels, levels of the wavelet, width, height, then the offset of the only band
    header = b"msid\1\0\1" + pack(">5I", 1, 0, 1, 1, 33)
    # Offset of the metadata, then the band: unused field, no block
    header += pack(">HI", 0xFFD0, 41) + pack(">HHI", 0xFFAC, 0, 0)
    # Metadata (none): version, reserved field, end, then the end of the file
    return header + pack(">HHHHH", 0xFFD1, 1, 0, 0xFFD2, 0xFFA1)


# Counts the gray pixels of an image with the library of its format, in its last public version
libecwj2 = shell(
    "cc",
    """
site=https://github.com/rouault/libecwj2-3.3-builds/releases/download/v1
curl -fsSL "$site/install-libecwj2-3.3-ubuntu-20.04.tar.gz" | tar -xz --strip-components=2
cat > main.c <<END
#include <stdio.h>
#include <NCSECWClient.h>
int main(int count, char **names) {
    NCSFileView *view;
    NCSFileViewFileInfo *file;
    UINT32 band = 0;
    UINT8 line[128], *lines = line;
    int gray = 0;
    NCSecwInit();
    if (NCScbmOpenFileView(names[1], &view, NULL)) return 1;
    NCScbmGetViewFileInfo(view, &file);
    printf("%d %d %d %s ", file->nSizeX, file->nSizeY, file->nBands, file->szDatum);
    NCScbmSetFileView(view, 1, &band, 0, 0, 127, 127, 128, 128);
    for (int y = 0; y < 128; y++) {
        if (NCScbmReadViewLineBIL(view, &lines)) return 1;
        for (int x = 0; x < 128; x++) gray += line[x] == 128;
    }
    printf("%d", gray);
}
END
cc -w -I include main.c -L lib -lNCSEcw -lNCSCnet -lNCSUtil && LD_LIBRARY_PATH=lib ./a.out "$0"
""",
    f"128 128 1 RAW {128 * 128}",
)


@fixture("image/enhanced_compression_wavelet.ecw", opens=libecwj2)
def enhanced_compression_wavelet() -> bytes:
    """One gray picture of 128 by 128 pixels, the smallest size that its library compresses.

    The format is closed, and known from the source code of this library, published until 2006. A
    black picture would be smaller, but the library shows any missing one as black.
    """
    # Version, blocks (apart for each level), colors (gray), number of levels, bands of each one
    header = b"e\2\1\1\1\4"
    # Width, height, channels, scale, size of the blocks, compression rate (none), unit (meter)
    header += pack(">IIHHHHHB", 128, 128, 1, 1, 64, 64, 1, 1)
    # Size of a pixel, position, datum and projection (none)
    header += pack("<4d", 1, 1, 0, 0) + b"RAW".ljust(16, b"\0") * 2
    # Number of the only level, width, height, quantizer
    header += pack(">BIII", 0, 64, 64, 1)
    # First band of the only block: kind (Huffman codes), size of the tree, its only value, which
    # thus takes no bit
    average = b"\2" + pack("<HBH", 1, 0x80, 128)
    # Positions of the other bands, which are null
    size = len(average)
    block = pack(">III", size, size + 1, size + 2) + average + b"\5" * 3
    # Size of the table of the blocks, its kind (raw), position of the block and of the end
    return header + pack(">IB", 17, 1) + pack("<QQ", 0, len(block)) + block


def property_set(class_id: str, *properties: tuple[int, int, bytes]) -> bytes:
    """Returns a property set. The properties give their number, their type and their value."""
    size = 8 + 8 * len(properties)
    table = values = b""
    for number, kind, value in properties:
        table += pack("<II", number, size + len(values))
        values += pack("<I", kind) + align(value, 4)
    # Byte order, versions of the format and of the system, class, then the only section: number,
    # class and offset, before its size and its number of properties
    header = pack("<HHI16sI", 0xFFFE, 0, 0xA03, guid(class_id), 1)
    header += pack("<16sIII", guid(class_id), 48, size + len(values), len(properties))
    return header + table + values


@fixture(
    "image/flashpix.fpx",
    opens=python(
        "from PIL import Image; image = Image.open(path);"
        "print(image.format, image.size, image.getextrema())",
        "pillow",
        "olefile",
        output="FPX (64, 64) (160, 160)\n",
    ),
)
def flashpix() -> bytes:
    """One gray tile. The mandatory streams take nine sectors of 512 bytes, after the header."""
    # Classes of the root and of the image that it views, side of a tile, types of the properties
    view, image, size = "56616700", "56616000", 64
    number, vector, blob, string = 0x13, 0x1013, 0x41, 0x1E

    def class_id(prefix: str) -> str:
        """Returns the identifier of a class, of which only the first field changes."""
        return f"{prefix}-c154-11ce-8553-00aa00a1f95b"

    def description(prefix: str) -> bytes:
        """Returns the stream that names the class of a storage."""
        names = "Fixture\0", f"{{{class_id(prefix)}}}\0", "Fixture\0"
        # Signature, version of the system, class, then the names of the type, of the class and of
        # the program, which come again in UTF-16 after a mark
        content = pack("<IIi16s", 0xFFFE0001, 0xA03, -1, guid(class_id(prefix)))
        content += b"".join(pack("<I", len(name)) + name.encode() for name in names)
        content += pack("<I", 0x71B239F4)
        return content + b"".join(
            pack("<I", 2 * len(name)) + name.encode("utf-16-le") for name in names
        )

    # Code page, title
    summary = property_set(
        "f29f85e0-4ff9-1068-ab91-08002b27b3d9",
        (1, 2, pack("<h", 1252)),
        (2, string, pack("<I", 8) + b"Fixture\0"),
    )
    # Resolutions, size of the image, then of its resolution: size, channels (one of gray), type of
    # their values, no decimation
    contents = property_set(
        class_id("56616400"),
        (0x1000000, number, pack("<I", 1)),
        *[(0x1000002 + index, number, pack("<I", size)) for index in range(2)],
        *[(0x2000000 + index, number, pack("<I", size)) for index in range(2)],
        (0x2000002, blob, pack("<4I", 12, 1, 1, 0x10000)),
        (0x2000003, vector, pack("<II", 1, 17)),
        (0x2000004, 3, pack("<i", 0)),
    )
    # Output, highest numbers of the images, of the transforms and of the operations
    information = property_set(
        class_id("56616f00"),
        (0x10100, vector, pack("<II", 1, 1)),
        (0x10101, number, pack("<I", 1)),
        (0x10102, number, pack("<I", 0)),
        (0x10103, number, pack("<I", 0)),
    )
    # Identifier, status (present), creator, users, size
    source = property_set(
        class_id("56616080"),
        (0x10000, 0x48, guid(class_id("00000000"))),
        (0x10100, number, pack("<I", 1)),
        (0x10101, number, pack("<I", 0)),
        (0x10102, vector, pack("<I", 0)),
        *[(0x10000000 + index, number, pack("<I", size)) for index in range(2)],
    )

    def stream(prefix: str) -> bytes:
        """Returns the start of a stream, which gives its class."""
        return pack("<HHI", 0xFFFE, 0, 0xA03) + guid(class_id(prefix)) + pack("<I", 1)

    # Tile: no quantization, depth, size and only component
    tile = b"\xff\xd8" + segment(0xDB, b"\0" + b"\1" * 64)
    tile += segment(0xC0, pack(">BHHB", 8, size, size, 1) + b"\1\x11\0")
    # Codes for the average of a block: 0 for the same as before, 10 for a change on 9 bits. Then
    # the only code of the other table, for the end of a block.
    tile += segment(0xC4, b"\0\1\1" + zeros(14) + b"\0\x09") + segment(0xC4, b"\x10\1" + zeros(16))
    # The first block sets the gray, and the 63 others keep it
    scan = bits(f"10 {(160 - 128) * 8:09b} 0" + "00" * 63 + "1" * 6)
    tile += segment(0xDA, b"\1\1\0\0\x3f\0") + scan + b"\xff\xd9"
    # Size of this header, of the image, number and size of the tiles, channels, position and size
    # of their table, then the tile: position, size, compression (JPEG), no subsampling
    header = stream("00010000") + pack("<9I", 36, size, size, 1, size, size, 1, 36, 16)
    header += pack("<4I", 0, len(tile), 2, 0x1100)
    data = bytearray(
        compound_file(
            {
                "\1CompObj": description(view),
                "\5SummaryInformation": summary,
                "\5Global Info": information,
                "\5Data Object 000001": source,
                "Data Object Store 000001": {
                    "\1CompObj": description(image),
                    "\5SummaryInformation": summary,
                    "\5Image Contents": contents,
                    "Resolution 0000": {
                        "Subimage 0000 Header": header,
                        "Subimage 0000 Data": stream("00010100") + tile,
                    },
                },
            },
            class_id(view),
        )
    )
    # The storages have a class too, 80 bytes after the start of their name in the directory
    for name, prefix in {"Data Object Store 000001": image, "Resolution 0000": "56616100"}.items():
        start = data.index(name.encode("utf-16-le")) + 80
        data[start : start + 16] = guid(class_id(prefix))
    return bytes(data)


@fixture(
    "image/lytro_light_field_picture.lfp",
    opens=every(
        command("exiftool", "-ImageRepresentation", "{}", output="rawPacked"),
        python(
            "import lfp_reader; file = lfp_reader.LfpGenericFile(path); file.load();"
            "print(len(file.meta.content['picture']['frameArray']), len(file.chunks))",
            "lfp-reader",
            output="1 3",
        ),
    ),
)
def lytro_light_field_picture() -> bytes:
    """A frame of 2 by 2 gray pixels, as the sensor of the first camera packs them."""

    def part(kind: bytes, content: object) -> tuple[str, bytes]:
        """Returns the name of a part, which is the checksum of its content, and the part."""
        data = content if isinstance(content, bytes) else json.dumps(content, indent=0).encode()
        name = f"sha1-{hashlib.sha1(data).hexdigest()}"
        # Version, size, name
        header = b"\x89LF%s\r\n\x1a\n" % kind + pack(">II80s", 0, len(data), name.encode())
        return name, align(header + data, 16)

    colors = "r", "gr", "gb", "b"
    limits = {"black": dict.fromkeys(colors, 0), "white": dict.fromkeys(colors, 4095)}
    details = {
        "pixelFormat": {"rightShift": 0, **limits},
        "pixelPacking": {"endianness": "big", "bitsPerPixel": 12},
        "mosaic": {"tile": "r,gr:gb,b", "upperLeftPixel": "b"},
    }
    image = {"width": 2, "height": 2, "orientation": 1, "representation": "rawPacked"}
    camera = {"make": "Lytro, Inc.", "model": "F01"}
    metadata = {"type": "lightField", "image": image | {"rawDetails": details}, "camera": camera}
    parts = {
        "metadataRef": part(b"C", metadata),
        "privateMetadataRef": part(b"C", {"camera": {"serialNumber": "A000000000"}}),
        # Two pixels of 12 bits on each line
        "imageRef": part(b"C", b"\x80\x08\0" * 2),
    }
    frame = {key: name for key, (name, _) in parts.items()}
    _, table = part(b"M", {"picture": {"frameArray": [{"frame": frame}]}})
    # Version of the format, no content
    header = b"\x89LFP\r\n\x1a\n" + pack(">II", 1, 0)
    return header + table + b"".join(data for _, data in parts.values())


def progressive_graphics_file(version: int, program: int) -> bytes:
    """Returns one gray pixel, which is too small for a wavelet."""
    # Size, levels, no loss, bits of a pixel, channels, mode (gray), unused depth, program
    header = pack("<IIBBBBBBH", 1, 1, 0, 0, 8, 1, 1, 0, program)
    # The pixel is its difference from the middle gray, on 32 bits
    return b"PGF" + pack("<BI", version, len(header)) + header + zeros(4)


# The version is a set of flags: those of the versions 2, 5, 6 and 7, and values of 32 bits. The
# version 7 adds that of the program: 7, the year 21 and the week 7
for index, options in enumerate(((0x36, 0), (0x76, 7 | 21 << 4 | 7 << 10)), 1):
    fixture(
        f"image/progressive_graphics_file_{index}.pgf",
        opens=command("pgf", "-d", "{}", "decoded.pgm"),
    )(partial(progressive_graphics_file, *options))


@fixture(
    "image/extensible_image_serialization_format.xisf",
    opens=python(
        "from xisf import XISF; print(XISF(path).read_image(0).tolist())",
        "xisf",
        output="[[[128]]]",
    ),
)
def extensible_image_serialization_format() -> bytes:
    """One gray pixel, which the header locates."""
    site = "http://www.pixinsight.com/xisf"
    names = f'xmlns="{site}" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
    names += f' xsi:schemaLocation="{site} http://pixinsight.com/xisf/xisf-1.0.xsd"'
    image = '<Image geometry="1:1:1" sampleFormat="UInt8" colorSpace="Gray"'
    image += ' location="attachment:1024:1"/>'
    date = 'id="XISF:CreationTime" type="TimePoint" value="2026-01-01T00:00:00Z"'
    program = f'<Property id="XISF:CreatorApplication" type="String">{CREATOR} 1.0</Property>'
    metadata = f"<Metadata><Property {date}/>{program}</Metadata>"
    header = f'{XML}<xisf version="1.0" {names}>{image}{metadata}</xisf>'.encode()
    # Size of the header, reserved field
    return (b"XISF0100" + pack("<II", len(header), 0) + header).ljust(1024, b"\0") + b"\x80"


# Formats of the film industry

# One gray pixel: red, green and blue on 10 bits, in the highest bits of a 32-bit word
FILM_PIXEL = 512 << 22 | 512 << 12 | 512 << 2


@fixture("image/cineon.cin", opens=magick)
def cineon() -> bytes:
    """One gray pixel."""
    # Signature, offset of the image, sizes of the headers (generic, industry, user) and the file
    header = pack(">6I8s", 0x802A5FD7, 2048, 1024, 1024, 0, 2052, b"V4.5").ljust(192, b"\0")
    # Orientation, channels, then for each one: metric, meaning, depth, size, limits of the values
    header += bytes([0, 3, 0, 0])
    for channel in (1, 2, 3):
        header += pack(">BBBxIIffff", 0, channel, 10, 1, 1, 0, 0, 1023, 2.046)
    # Interleaved pixels, packed at the left of 32-bit words
    header = header.ljust(680, b"\0") + bytes([0, 5])
    return header.ljust(2048, b"\0") + pack(">I", FILM_PIXEL)


def digital_picture_exchange(order: str) -> bytes:
    """Returns one gray pixel, in the given byte order."""
    # Signature, offset of the image, version, size, key, headers (generic, industry, user)
    header = pack(f"{order}II8s5I", 0x53445058, 2048, b"V1.0", 2052, 1, 1664, 384, 0)
    # No encryption, then the orientation, elements, width and height
    header = header.ljust(660, b"\0") + b"\xff" * 4
    header = header.ljust(768, b"\0") + pack(f"{order}HHII", 0, 1, 1, 1)
    # Unsigned, limits of the values, content (red, green, blue), printing density, 10 bits, packed
    # at the left of 32-bit words, no compression, offset
    limits = pack(f"{order}IIfIf", 0, 0, 0, 1023, 2.046)
    header += limits + pack(f"{order}BBBBHHI", 50, 1, 1, 10, 1, 0, 2048)
    # Position of the image, center, size of the original, aspect ratio of the pixels
    header = header.ljust(1408, b"\0") + pack(f"{order}IIffII", 0, 0, 0, 0, 1, 1)
    header = header.ljust(1628, b"\0") + pack(f"{order}II", 1, 1)
    return header.ljust(2048, b"\0") + pack(f"{order}I", FILM_PIXEL)


for index, order in enumerate("><", 1):
    fixture(f"image/digital_picture_exchange_{index}.dpx", opens=ffmpeg)(
        partial(digital_picture_exchange, order)
    )


@fixture(
    "image/openexr.exr",
    opens=python(
        "import OpenEXR; print(OpenEXR.File(path).channels()['Y'].pixels)",
        "openexr",
        output="[[0.5]]",
    ),
)
def openexr() -> bytes:
    """One gray pixel, as a floating-point number of 16 bits."""

    def attribute(name: bytes, kind: bytes, data: bytes) -> bytes:
        return name + b"\0" + kind + b"\0" + pack("<I", len(data)) + data

    # Name, type (half), linear, sampling
    channels = b"Y\0" + pack("<IIII", 1, 0, 1, 1) + b"\0"
    header = pack("<II", 20000630, 2) + attribute(b"channels", b"chlist", channels)
    header += attribute(b"compression", b"compression", b"\0")
    for name in (b"dataWindow", b"displayWindow"):
        header += attribute(name, b"box2i", zeros(16))
    header += attribute(b"lineOrder", b"lineOrder", b"\0")
    header += attribute(b"pixelAspectRatio", b"float", pack("<f", 1))
    header += attribute(b"screenWindowCenter", b"v2f", zeros(8))
    header += attribute(b"screenWindowWidth", b"float", pack("<f", 1)) + b"\0"
    # Offset of the only line, then its position, size and pixel
    return header + pack("<Q", len(header) + 8) + pack("<iIe", 0, 2, 0.5)


# Formats for medicine and science


def nibabel(version: int, order: str) -> Reader:
    """Returns a reader that loads a medical image and checks its header and its only voxel."""
    return python(
        # Refuses the slightest error
        "import nibabel; nibabel.imageglobals.error_level = 1;"
        "image = nibabel.load(path); header = image.header;"
        "print(type(image).__name__, header.endianness, header.get_xyzt_units(),"
        " header['descrip'].item(), image.dataobj[0, 0, 0])",
        "nibabel",
        output=f"Nifti{version}Image {order} ('mm', 'unknown') b'Fixture' 128\n",
    )


def nifti1(order: str) -> bytes:
    """Returns one gray voxel, in the given byte order."""
    # Size of the header, unused fields, number of dimensions and their sizes
    header = pack(f"{order}i36x8h", 348, 3, 1, 1, 1, 1, 1, 1, 1)
    # No statistics, type of the voxels (unsigned), their bits, first slice
    header += pack(f"{order}14x3h", 2, 8, 0)
    # Direction of the third axis, sizes of a voxel, offset of the voxels, no scaling
    header += pack(f"{order}11f", 1, 1, 1, 1, 0, 0, 0, 0, 352, 1, 0)
    # Unit (millimeter), then the description
    header = header.ljust(123, b"\0") + b"\2"
    header = header.ljust(148, b"\0") + b"Fixture"
    # Signature, no extension
    return header.ljust(344, b"\0") + b"n+1\0" + zeros(4) + b"\x80"


for index, order in enumerate("<>", 1):
    fixture(
        f"image/neuroimaging_informatics_technology_initiative_{index}.nii",
        opens=nibabel(1, order),
    )(partial(nifti1, order))


@fixture("image/neuroimaging_informatics_technology_initiative_3.nii", opens=nibabel(2, "<"))
def nifti2() -> bytes:
    """One gray voxel, in the version 2, whose dimensions take 64 bits."""
    # Size of the header, signature, type of the voxels (unsigned), their bits
    header = pack("<i8shh", 540, b"n+2\0\r\n\x1a\n", 2, 8)
    # Number of dimensions and their sizes, no statistics
    header += pack("<8q24x", 3, 1, 1, 1, 1, 1, 1, 1)
    # Direction of the third axis, sizes of a voxel, offset of the voxels, no scaling
    header += pack("<8dqdd", 1, 1, 1, 1, 0, 0, 0, 0, 544, 1, 0)
    # Description, then the unit (millimeter)
    header = header.ljust(240, b"\0") + b"Fixture"
    header = header.ljust(500, b"\0") + pack("<i", 2)
    # No extension
    return header.ljust(544, b"\0") + b"\x80"


@fixture(
    "image/nearly_raw_raster_data.nrrd",
    opens=python(
        "import SimpleITK; image = SimpleITK.ReadImage(path);"
        "print(image.GetPixelIDTypeAsString(), image.GetSize(), image[0, 0])",
        "SimpleITK",
        output="8-bit unsigned integer (1, 1) 128\n",
    ),
)
def nearly_raw_raster_data() -> bytes:
    """One gray pixel."""
    return b"NRRD0004\ntype: uint8\ndimension: 2\nsizes: 1 1\nencoding: raw\n\n\x80"


# Textures


@fixture(
    "image/adaptive_scalable_texture_compression.astc",
    opens=command("astcenc", "-dl", "{}", "decoded.png"),
)
def adaptive_scalable_texture_compression() -> bytes:
    """One pixel, in a block of 4 by 4 pixels that have the same gray."""
    # Signature, size of the blocks, then the size of the image, each one on 3 bytes
    header = pack("<IBBB", 0x5CA1AB13, 4, 4, 1) + b"\1\0\0" * 3
    # Constant block without limits, then its red, green, blue and opacity
    return header + b"\xfc\xfd" + b"\xff" * 6 + pack("<4H", 0x8080, 0x8080, 0x8080, 0xFFFF)


@fixture("image/microsoft_directdraw_surface.dds", opens=ffmpeg)
def microsoft_directdraw_surface() -> bytes:
    """One gray pixel."""
    # Size of the header, fields that are set, height, width, bytes per line
    header = b"DDS " + pack("<5I", 124, 0x100F, 1, 1, 4).ljust(72, b"\0")
    # Size, colors with opacity, no codec, depth, masks of the red, green, blue and opacity
    header += pack("<8I", 32, 0x41, 0, 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000)
    # Capabilities (texture)
    return (header + pack("<I", 0x1000)).ljust(128, b"\0") + b"\x80\x80\x80\xff"


@fixture("image/khronos_texture.ktx", opens=command("ktx2ktx2", "-o", "converted.ktx2", "{}"))
def khronos_texture() -> bytes:
    """One gray pixel."""
    # Byte order, type (bytes), size of the type, formats (red, green, blue, opacity)
    header = pack("<6I", 0x04030201, 0x1401, 1, 0x1908, 0x8058, 0x1908)
    # Width, height, depth, layers, faces, levels, no metadata, then the size of the level
    header += pack("<8I", 1, 1, 0, 0, 1, 1, 0, 4)
    return b"\xabKTX 11\xbb\r\n\x1a\n" + header + b"\x80\x80\x80\xff"


@fixture(
    "image/khronos_texture2.ktx2", opens=command("ktx", "validate", "--warnings-as-errors", "{}")
)
def khronos_texture2() -> bytes:
    """One gray pixel, in the red channel."""
    # Vendor and type (basic), version, size, then the model (colors), primaries (sRGB), transfer
    # (linear) and flags, no block, bytes per pixel
    description = pack("<IHH", 0, 2, 40) + bytes([1, 1, 1, 0]) + zeros(4) + b"\1" + zeros(7)
    # Offset and size minus 1 of the sample, channel (red), position, limits
    description += pack("<HBBIII", 0, 7, 0, 0, 0, 255)
    description = pack("<I", len(description) + 4) + description
    # Format (R8), size of its type, width, height, depth, layers, faces, levels, no compression
    header = pack("<9I", 9, 1, 1, 1, 0, 0, 1, 1, 0)
    # Offsets and sizes of the description and of the metadata, then of the level
    offset = 104 + len(description)
    header += pack("<IIIIQQ", 104, len(description), 0, 0, 0, 0) + pack("<QQQ", offset, 1, 1)
    return b"\xabKTX 20\xbb\r\n\x1a\n" + header + description + b"\x80"


# Reads a texture with the PowerVR SDK, https://github.com/powervr-graphics/Native_SDK, and prints
# its channels with their bits, its size and its pixels. The sources lack a standard header.
powervr = shell(
    "c++",
    """
site=https://raw.githubusercontent.com/powervr-graphics/Native_SDK/R26.3-v5.18/framework/PVRCore
files=Errors.h,Log.h,stream/FileStream.h,stream/Stream.h,strings/StringFunctions.h
files=$files,texture/MetaData.h,texture/PixelFormat.h,texture/Texture.h,texture/Texture.cpp
files=$files,texture/TextureHeader.h,texture/TextureHeader.cpp,textureio/FileDefinesDDS.h
files=$files,textureio/FileDefinesPVR.h,textureio/TextureReaderPVR.h,textureio/TextureReaderPVR.cpp
curl -fsSZ --create-dirs -o "PVRCore/#1" "$site/{$files}"
cat > main.cpp <<END
#include "PVRCore/stream/FileStream.h"
#include "PVRCore/texture/Texture.cpp"
#include "PVRCore/texture/TextureHeader.cpp"
#include "PVRCore/textureio/TextureReaderPVR.cpp"
using namespace pvr;
int main(int count, char **names) {
    if (!assetReaders::isPVR(FileStream(names[1], "r"))) return 1;
    Texture texture = assetReaders::readPVR(FileStream(names[1], "r"));
    PixelFormat format = texture.getPixelFormat();
    for (int index = 0; index < 4; index++)
        printf("%c%d ", format.getChannelContent(index), format.getChannelBits(index));
    printf("%d %d", texture.getWidth(), texture.getHeight());
    for (int index = 0; index < texture.getDataSize(); index++)
        printf(" %d", texture.getDataPointer()[index]);
}
END
c++ -w -include cstdint -I . main.cpp && ./a.out "$0"
""",
    "r8 g8 b8 a8 1 1 128 128 128 255",
)


@fixture("image/powervr_texture_1.pvr", opens=powervr)
def powervr_texture3() -> bytes:
    """One gray pixel, in the version 3 of the format."""
    # No flag, channels, bits of each one, colors (linear), type of the values (normalized bytes)
    header = b"PVR\3" + pack("<I4s4BII", 0, b"rgba", 8, 8, 8, 8, 0, 0)
    # Height, width, depth, surfaces, faces, levels, no metadata
    return header + pack("<7I", 1, 1, 1, 1, 1, 1, 0) + b"\x80\x80\x80\xff"


@fixture("image/powervr_texture_2.pvr", opens=powervr)
def powervr_texture2() -> bytes:
    """One gray pixel, in the version 2, which adds a signature to the end of the header."""
    # Size of the header, height, width, smaller levels (none), format (red, green, blue, opacity)
    header = pack("<5I", 52, 1, 1, 0, 0x12)
    # Size of a surface, bits per pixel, masks of the red, green, blue and opacity
    header += pack("<6I", 4, 32, 0xFF, 0xFF00, 0xFF0000, 0xFF000000)
    # Signature, surfaces
    return header + pack("<4sI", b"PVR!", 1) + b"\x80\x80\x80\xff"


@fixture("image/basis_universal.basis", opens=command("basisu", "-unpack", "{}"))
def basis_universal() -> bytes:
    """One pixel, in a block of 4 by 4 pixels that have the same gray."""

    def check(data: bytes) -> int:
        return crc(data, 16, 0x1021, 0xFFFF) ^ 0xFFFF

    # Mode of a constant block (8), then its red, green, blue and opacity, from their lowest bit
    block = "11101" + "00000001" * 3 + "11111111"
    # The same color for ETC1: differential mode, table, selector, then three values of 5 bits
    block += "1 000 01" + "00001" * 3
    data = bits(block, reverse=True).ljust(16, b"\0")
    # Image, level and flags, sizes in pixels and in blocks, offset, size and checksum of the data
    level = zeros(5) + pack("<4HIIH", 1, 1, 1, 1, 100, len(data), check(data))
    content = level + data
    # Size and checksum of the content, levels, images, format of the blocks (UASTC)
    header = pack("<IH", len(content), check(content)) + b"\1\0\0\1\0\0\1"
    # Flags, kind (2D), duration, fields of the user, then the tables, which this format lacks
    header += zeros(6 + 12 + 26)
    # Offset of the levels, no extension
    header += pack("<III", 77, 0, 0)
    # Signature, version, size and checksum of the header
    return b"sB" + pack("<HHH", 0x13, 77, check(header)) + header + content


@fixture("image/blizzard_picture_1.blp", opens=pillow("(128, 128, 128)"))
def blizzard_picture() -> bytes:
    """One gray pixel, from a palette, for Warcraft III."""
    # Palette, no opacity, width, height, only indexes, one level, its offset and size among 16
    header = b"BLP1" + pack("<6II60xI60x", 1, 0, 1, 1, 5, 0, 1180, 1)
    # 256 colors, then the index of the pixel
    return header + b"\x80\x80\x80\0" + zeros(4 * 255) + b"\0"


@fixture("image/blizzard_picture_2.blp", opens=pillow("(128, 128, 128)"))
def blizzard_picture2() -> bytes:
    """One gray pixel, in a compressed block, for World of Warcraft."""
    # Version, blocks, no opacity, their kind (DXT1), one level, width, height, offset and size
    header = b"BLP2" + pack("<I4BIII60xI60x", 1, 2, 0, 0, 0, 1, 1, 1172, 8)
    # Unused palette, then two colors on 16 bits and the choice of each one of the 16 pixels
    return header + zeros(4 * 256) + pack("<HHI", 0x8410, 0x8410, 0)


# Vector graphics


def encapsulated_postscript(preview: bool) -> bytes:
    """Returns a black square, after the header that allows a preview (none here) if asked."""
    comments = "%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 1 1\n%%EndComments\n"
    code = f"{comments}.1 .1 .8 .8 rectfill\n%%EOF\n".encode()
    # Signature, offset and size of the code, of the WMF and TIFF previews, no checksum
    header = pack("<IIIIIIIH", 0xC6D3D0C5, 30, len(code), 0, 0, 0, 0, 0xFFFF)
    return header * preview + code


bounded = command(
    *("gs", "-q", "-dBATCH", "-dNOPAUSE", "-sDEVICE=bbox", "{}"), output="%%BoundingBox: 0 0 1 1"
)
for index, preview in enumerate((False, True), 1):
    fixture(f"image/encapsulated_postscript_{index}.eps", opens=bounded)(
        partial(encapsulated_postscript, preview)
    )


SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1">'
    '<rect width="1" height="1"/></svg>'
)


@fixture("image/scalable_vector_graphics_1.svg", opens=command("rsvg-convert", "{}"))
def scalable_vector_graphics() -> bytes:
    """A black square."""
    return f"{SVG}\n".encode()


@fixture("image/scalable_vector_graphics_2.svg", opens=xmllint)
def scalable_vector_graphics_with_declaration() -> bytes:
    """A black square, after an XML declaration."""
    return f"{XML}{SVG}\n".encode()


@fixture(
    "image/haiku_vector_icon_format.hvif",
    opens=bun(
        'import { hvif, svg } from "haikon-js@1.0.0-beta";'
        "const icon = hvif.parse(new Uint8Array(await Bun.file(path).arrayBuffer()));"
        "const drawing = svg.renderIcon(icon, 0).toSVGString();"
        'console.log(...drawing.match(/ d="(.*?)".*fill:(.*?);/).slice(1));',
        # The parser counts 102 units where the format has one
        f"M 0 0 L {64 * 102} 0 {32 * 102} {64 * 102} Z #808080\n",
    ),
)
def haiku_vector_icon_format() -> bytes:
    """A gray triangle, as wide and as high as the 64 units of an icon."""
    # Number of styles, kind of the only one (gray without opacity), its color
    style = bytes([1, 5, 128])
    # Number of paths, flags of the only one (closed, no curve), points, whose coordinates start
    # from -32
    path = bytes([1, 1 << 1 | 1 << 3, 3]) + bytes([32, 32, 96, 32, 64, 96])
    # Number of shapes, kind of the only one, its style, number of paths, the only one, no option
    shape = bytes([1, 10, 0, 1, 0, 0])
    return b"ncif" + style + path + shape


def windows_metafile(placeable: bool) -> bytes:
    """Returns a square, after the header that gives its size to other programs if asked."""

    def record(function: int, *parameters: int) -> bytes:
        size = 3 + len(parameters)
        return pack(f"<IH{len(parameters)}h", size, function, *parameters)

    # Origin and size of the window, rectangle, end
    records = record(0x20B, 0, 0) + record(0x20C, 1000, 1000)
    records += record(0x41B, 1000, 1000, 0, 0) + record(0)
    # Type, sizes in 16-bit words of the header, file and largest record, version, no object
    header = pack("<HHHIHIH", 1, 9, 0x300, 9 + len(records) // 2, 0, 7, 0)
    # Signature, handle, limits, units per inch, reserved field, then the sum of these words
    size = pack("<IH4hHI", 0x9AC6CDD7, 0, 0, 0, 1000, 1000, 1000, 0)
    size += pack("<H", reduce(xor, struct.unpack("<10H", size)))
    return size * placeable + header + records


for index, placeable in enumerate((True, False), 1):
    fixture(f"image/windows_metafile_{index}.wmf", opens=magick)(
        partial(windows_metafile, placeable)
    )

drawn = libreoffice("Hello", "pdf")


@fixture("image/enhanced_metafile.emf", opens=drawn)
def enhanced_metafile() -> bytes:
    """A text."""

    def record(kind: int, data: bytes) -> bytes:
        return pack("<II", kind, 8 + len(data)) + data

    text = align("Hello".encode("utf-16-le"), 4)
    # Limits, mode (compatible), scales, position, length and offset of the text, no option
    data = zeros(16) + pack("<IffiiIII", 1, 1, 1, 0, 0, 5, 76, 0)
    # Clipping, offset of the widths of the letters, text, widths
    data += zeros(16) + pack("<I", 76 + len(text)) + text + pack("<5I", 9, 7, 3, 3, 7)
    # Palette of the end (none) and size of the last record
    records = record(84, data) + record(14, pack("<III", 0, 16, 20))
    # Limits in pixels and in hundredths of a millimeter, signature, version
    header = pack("<8i4sI", 0, 0, 99, 99, 0, 0, 2645, 2645, b" EMF", 0x10000)
    # Size, records, objects, no description, no palette, screen in pixels and millimeters
    header += pack("<IIHHIII", 88 + len(records), 3, 1, 0, 0, 0, 0)
    return record(1, header + pack("<4I", 1920, 1080, 508, 286)) + records


def wordperfect_header(version: int, size: int) -> bytes:
    """Returns the header of a drawing, up to the offset of its records."""
    # Offset of the records, product, type of file (drawing), version, no key
    return (b"\xffWPC" + pack("<IBBH", size, 1, 22, version)).ljust(size, b"\0")


@fixture("image/wordperfect_graphics_1.wpg", opens=magick)
def wordperfect_graphics() -> bytes:
    """A black pixel, for the version 1."""

    def record(kind: int, data: bytes = b"") -> bytes:
        return bytes([kind, len(data)]) + data

    # Version and flags, width and height in 1/1200 of an inch
    start = record(15, pack("<HHH", 1, 1200, 1200))
    # Width, height, depth, resolution, then one byte that is not repeated
    image = record(11, pack("<HHHHH", 1, 1, 1, 75, 75) + b"\1\0")
    return wordperfect_header(1, 16) + start + image + record(16)


@fixture("image/wordperfect_graphics_2.wpg", opens=command("wpg2svg", "{}", output="<rect"))
def wordperfect9_graphics() -> bytes:
    """A black square, for the version 2, in the compound file of WordPerfect 9."""

    def record(kind: int, data: bytes = b"") -> bytes:
        # Class, type, extension, size
        return bytes([1, kind, 0, len(data)]) + data

    size = (0, 0, 1200, 1200)
    # Units per inch, precision (16 bits), view, size of the image
    start = record(1, pack("<HHB8h", 1200, 1200, 0, *size, *size))
    # Flags (filled, closed, framed), corners, no rounding
    square = record(24, pack("<H6h", 0xE000, *size, 0, 0))
    return compound_file(
        {"PerfectOffice_MAIN": wordperfect_header(2, 26) + start + square + record(2)},
        "402efe60-1999-101b-99ae-04021c007002",
    )


def open_document_drawing(suffix: str = "") -> bytes:
    """Returns an OpenDocument drawing with a text."""
    names = "urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0"
    text = "<draw:text-box><text:p>Hello</text:p></draw:text-box>"
    frame = f'<draw:frame svg:width="9cm" svg:height="9cm">{text}</draw:frame>'
    page = f'<draw:page draw:master-page-name="">{frame}</draw:page>'
    return open_document(
        f"application/vnd.oasis.opendocument.graphics{suffix}",
        f"<office:drawing>{page}</office:drawing>",
        f' xmlns:svg="{names}"',
    )


@fixture("image/opendocument_graphics.odg", opens=drawn)
def opendocument_graphics() -> bytes:
    """A page with a text."""
    return open_document_drawing()


@fixture("image/opendocument_graphics_template.otg", opens=drawn)
def opendocument_graphics_template() -> bytes:
    """A page with a text."""
    return open_document_drawing("-template")


def open_office_drawing(suffix: str = "") -> bytes:
    """Returns a page with a text, `suffix` being the end of its media type."""
    text = "<text:p>Hello</text:p>"
    frame = f'<draw:text-box svg:width="9cm" svg:height="9cm">{text}</draw:text-box>'
    page = f'<draw:page draw:master-page-name="">{frame}</draw:page>'
    return open_office(f"application/vnd.sun.xml.draw{suffix}", "drawing", page)


@fixture("image/openoffice_org_xml_drawing.sxd", opens=drawn)
def openoffice_org_xml_drawing() -> bytes:
    """A page with a text."""
    return open_office_drawing()


@fixture(
    "image/openoffice_org_xml_drawing_template.std",
    unconfirmed="LibreOffice refuses the media type of a template, OpenOffice.org 1 wrote another",
)
def openoffice_org_xml_drawing_template() -> bytes:
    """A page with a text."""
    return open_office_drawing(".template")


@fixture("image/stardraw.sda", opens=command("sd2svg", "{}", output="Hello", quiet=True))
def stardraw() -> bytes:
    """A page with a text, for StarDraw 5."""
    return star_office(
        "Drawing",
        "StarDraw 5.0",
        "2e8905a0-85bd-11d1-89d0-008029e4b0b1",
        {"StarDrawDocument3": star_drawing()},
    )


# Documents of the design programs


@fixture(
    "image/openraster.ora",
    opens=python(
        "import pyora; print([layer.name for layer in pyora.Project.load(path).children])",
        "pyora",
        output="['Fixture']",
    ),
)
def openraster() -> bytes:
    """A layer of one gray pixel, with the merged image and the thumbnail that readers expect."""
    layer = '<layer name="Fixture" src="data/layer.png" x="0" y="0"/>'
    stack = f'{XML}<image version="0.0.3" w="1" h="1"><stack>{layer}</stack></image>'
    images = ["data/layer.png", "mergedimage.png", "Thumbnails/thumbnail.png"]
    return zip_file(
        {"mimetype": "image/openraster", "stack.xml": stack, **dict.fromkeys(images, png())}
    )


@fixture(
    "image/krita_document.kra",
    opens=python(
        "from krita4python import read_kra; document = read_kra(path);"
        "(layer,) = document.iter_paint_layers(); pixels = layer.image;"
        "print(layer.name, pixels.getbbox(), pixels.getpixel((0, 0)), document.merged_image.size)",
        "krita4python",
        output="Fixture (0, 0, 1, 1) (0, 0, 0, 255) (1, 1)\n",
    ),
)
def krita_document() -> bytes:
    """A layer of one black pixel, with the preview and the merged image for other programs."""

    def document(root: str, kind: str, version: str, content: str, options: str = "") -> str:
        """Returns a document of a type that KDE defines."""
        site = f"http://www.calligra.org/DTD/{kind}"
        names = f"PUBLIC '-//KDE//DTD {kind} {version}//EN' '{site}-{version}.dtd'"
        start = f'{XML}<!DOCTYPE {root} {names}>\n<{root} xmlns="{site}"{options}>'
        return f"{start}{content}</{root}>"

    def color_profile() -> bytes:
        """Returns the profile of a layer, without which Krita opens the file but complains."""
        # Name and copyright: one text, records of 12 bytes, language, size and offset
        name = "Fixture".encode("utf-16-be")
        text = b"mluc" + pack(">4xII4sII", 1, 12, b"enUS", len(name), 28) + name
        # Light at 5,000 K, whose three coordinates are the red, the green and the blue
        x, y, z = 0xF6D6, 0x10000, 0xD32D
        colors = {b"wtpt": (x, y, z), b"rXYZ": (x, 0, 0), b"gXYZ": (0, y, 0), b"bXYZ": (0, 0, z)}
        tags = {b"desc": text, b"cprt": text}
        tags |= {tag: b"XYZ " + pack(">4x3I", *color) for tag, color in colors.items()}
        # Linear values
        tags |= {tag: b"curv" + zeros(8) for tag in (b"rTRC", b"gTRC", b"bTRC")}
        table, body = pack(">I", len(tags)), b""
        for tag, data in tags.items():
            table += tag + pack(">II", 132 + 12 * len(tags) + len(body), len(data))
            body += align(data, 4)
        # Size, module, version, class, colors, connection, date (2026-01-01), signature, white
        header = pack(">III", 128 + len(table + body), 0, 0x04400000) + b"mntrRGB XYZ "
        header += pack(">6H4s28x3I", 2026, 1, 1, 0, 0, 0, b"acsp", x, y, z)
        return header.ljust(128, b"\0") + table + body

    layer = '<layer name="Fixture" filename="layer2" nodetype="paintlayer" colorspacename="RGBA"/>'
    image = '<IMAGE name="Fixture" mime="application/x-kra" colorspacename="RGBA"'
    image += f' width="1" height="1"><layers>{layer}</layers></IMAGE>'
    options = ' editor="Krita" syntaxVersion="2.0"'
    title = "<about><title>Fixture</title></about>"

    # Compressed tile of 64 by 64 pixels, whose blue, green, red and opacity are apart. LZF gives 2
    # bytes of each one, the pixel and a zero, then 15 copies of 264 zeros and one of 134.
    copies = b"\xe0\xff\0" * 15 + b"\xe0\x7d\0"
    tile = b"\1" + b"".join(bytes([1, value, 0]) + copies for value in (0, 0, 0, 255))
    pixels = "VERSION 2\nTILEWIDTH 64\nTILEHEIGHT 64\nPIXELSIZE 4\nDATA 1\n"
    # Position of the only tile, codec, size
    pixels += f"0,0,LZF,{len(tile)}\n"
    path = "Fixture/layers/layer2"
    return zip_file(
        {
            "mimetype": "application/x-krita",
            "maindoc.xml": document("DOC", "krita", "2.0", image, options),
            "documentinfo.xml": document("document-info", "document-info", "1.1", title),
            "preview.png": png(),
            path: pixels.encode() + tile,
            # The pixels outside the tiles are transparent
            f"{path}.defaultpixel": zeros(4),
            f"{path}.icc": color_profile(),
            "mergedimage.png": png(),
        }
    )


# Drawing for Illustrator 9, in the language that Adobe published until the version 7
ILLUSTRATOR = b"""\
%!PS-Adobe-3.0
%%Creator: Adobe Illustrator(R) 9.0
%%BoundingBox: 0 0 9 9
%AI3_TemplateBox: 4.5 4.5 4.5 4.5
%AI5_ArtSize: 9 9
%AI5_FileFormat 5.0
%%EndComments
%%BeginProlog
%%EndProlog
%%BeginSetup
%%EndSetup
%AI5_BeginLayer
1 1 1 1 0 0 0 79 128 255 Lb
(Layer 1) Ln
0 g
0 0 m
0 9 L
9 9 L
9 0 L
0 0 L
f
LB
%AI5_EndLayer--
%%PageTrailer
gsave annotatepage grestore showpage
%%Trailer
%%EOF
"""


@fixture(
    "image/adobe_illustrator_artwork.ai",
    opens=bun(
        'import { readAiBytes, walk } from "ai-file@0.1.0"; const kinds = [];'
        "const { document } = readAiBytes(new Uint8Array(await Bun.file(path).arrayBuffer()));"
        "walk(document, (art) => { kinds.push(art.type) }); console.log(kinds.join());",
        "layer,path",
    ),
)
def adobe_illustrator_artwork() -> bytes:
    """A layer with a black square, next to the PDF page that shows it to other programs."""

    def stream(data: bytes) -> bytes:
        return b"<</Length %d>>stream\n%s\nendstream" % (len(data), data)

    date = b"/LastModified(D:20260101000000Z)"
    page = b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 9 9]/Resources<<>>/Contents 4 0 R%s%s>>"
    data = b"/NumBlock 1/ContainerVersion 9/CreatorVersion 9/RoundtripVersion 9"
    return pdf(
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        page % (date, b"/PieceInfo<</Illustrator 5 0 R>>"),
        stream(b"0 g 0 0 9 9 re f"),
        b"<<%s/Private 6 0 R>>" % date,
        b"<</AIMetaData 7 0 R/AIPrivateData1 8 0 R%s>>" % data,
        stream(ILLUSTRATOR.partition(b"%%BeginProlog")[0]),
        stream(ILLUSTRATOR),
    )


@fixture(
    "image/figma_design.fig",
    opens=bun(
        'import { parseFig } from "openfig-core@0.4.1";'
        "const { nodes, meta } = parseFig(new Uint8Array(await Bun.file(path).arrayBuffer()));"
        "console.log(nodes.map((node) => node.name).join(), meta.file_name);",
        "Document,Page 1 Fixture",
    ),
)
def figma_design() -> bytes:
    """An empty page. A document describes its own types, and this one only those that it uses."""
    enumeration, structure, message = range(3)
    # Kind, name and fields of each type: a field has a type, which can be an array, and a number
    types = [
        (enumeration, "MessageType", [("NODE_CHANGES", "", 1)]),
        (enumeration, "NodePhase", [("CREATED", "", 0)]),
        (enumeration, "NodeType", [("DOCUMENT", "", 1), ("CANVAS", "", 2)]),
        (structure, "GUID", [("sessionID", "uint", 1), ("localID", "uint", 2)]),
        (structure, "ParentIndex", [("guid", "GUID", 1), ("position", "string", 2)]),
        (
            message,
            "NodeChange",
            [
                ("guid", "GUID", 1),
                ("phase", "NodePhase", 2),
                ("parentIndex", "ParentIndex", 3),
                ("type", "NodeType", 4),
                ("name", "string", 5),
            ],
        ),
        (message, "Message", [("type", "MessageType", 1), ("nodeChanges", "NodeChange[]", 4)]),
    ]
    # Numbers of the types, the basic ones being negative: the lowest bit is the sign
    numbers = {"": 0, "uint": 7, "string": 11}
    numbers |= {name: 2 * index for index, (_, name, _) in enumerate(types)}
    schema = bytes([len(types)])
    for kind, name, fields in types:
        schema += name.encode() + bytes([0, kind, len(fields)])
        for field, base, number in fields:
            array = base.endswith("[]")
            schema += field.encode() + bytes([0, numbers[base.removesuffix("[]")], array, number])
    # Each field comes after its number, and 0 ends a message: identifier, creation, type and name
    nodes = b"\1\0\0\2\0\4\1\5Document\0\0"
    # The same for the page, with its parent and its position among the pages
    nodes += b"\1\0\1\2\0\3\0\0!\0\4\2\5Page 1\0\0"
    content = b"\1\1\4\2" + nodes + b"\0"
    # Zstandard frame of one block, without compression: size of the content, then of the block
    frame = pack("<IBB", 0xFD2FB528, 0x20, len(content))
    frame += (len(content) << 3 | 1).to_bytes(3, "little") + content
    canvas = b"fig-kiwi" + pack("<I", 106)
    canvas += b"".join(pack("<I", len(chunk)) + chunk for chunk in (deflate(schema), frame))
    size = {"width": 1, "height": 1}
    color = dict.fromkeys("rgba", 1)
    metadata = {
        "client_meta": {"background_color": color, "thumbnail_size": size},
        "file_name": "Fixture",
        "exported_at": "2026-01-01T00:00:00.000Z",
    }
    return zip_file(
        {
            "canvas.fig": canvas,
            "thumbnail.png": png(),
            "meta.json": json.dumps(metadata),
            "images/": b"",
        }
    )


@fixture(
    "image/sketch.sketch",
    incomplete="most properties of its objects, whose classes are private to Sketch",
)
def sketch() -> bytes:
    """An empty page, in the SQLite database that Sketch used before its version 43."""
    size = 1024

    def number(value: int) -> bytes:
        """Returns a number under 16,384."""
        return bytes([value >> 7 | 0x80, value & 0x7F] if value > 127 else [value])

    def row(index: int, *values: bytes | str | int) -> bytes:
        types = body = b""
        for value in values:
            if isinstance(value, int):
                types, body = types + b"\1", body + bytes([value])
            else:
                text = isinstance(value, str)
                types += number(2 * len(value) + 12 + text)
                body += value.encode() if text else value
        record = bytes([len(types) + 1]) + types + body
        return number(len(record)) + bytes([index]) + record

    def page(rows: list[bytes], header: bytes = b"") -> bytes:
        """Returns the leaf of a table, whose rows are stored from its end."""
        content = b"".join(reversed(rows))
        ends = [sum(map(len, rows[: index + 1])) for index in range(len(rows))]
        # Type, free blocks, rows, start of their content, fragments, offset of each row
        data = header + pack(">BHHHB", 13, 0, len(rows), size - len(content), 0)
        data += b"".join(pack(">H", size - end) for end in ends)
        return data.ljust(size - len(content), b"\0") + content

    def archive(value: object) -> bytes:
        return plistlib.dumps(value, fmt=plistlib.FMT_BINARY)

    # Page size, versions, reserved space, fractions of the payload
    header = b"SQLite format 3\0" + pack(">HBBBBBB", size, 1, 1, 0, 64, 32, 32)
    # Changes, pages, free list, schema version, schema format, cache, vacuum, encoding (UTF-8)
    header += pack(">12I", 1, 3, 0, 0, 1, 4, 0, 0, 1, 0, 0, 0) + zeros(20)
    # Changes when the version was written, version of the library
    header += pack(">II", 1, 3_045_000)
    tables = [
        row(index, "table", name, name, index + 1, f"CREATE TABLE {name} (name text, value blob)")
        for index, name in enumerate(("metadata", "payload"), 1)
    ]
    values = {"app": "com.bohemiancoding.sketch3", "appVersion": "3.8.3", "version": 73}
    metadata = [row(i, name, archive(value)) for i, (name, value) in enumerate(values.items(), 1)]

    def class_(name: str, *parents: str) -> dict[str, object]:
        return {"$classname": name, "$classes": [name, *parents, "NSObject"]}

    # The objects refer to each other by their index
    link = plistlib.UID
    objects = [
        "$null",
        {"$class": link(2), "pages": link(3), "currentPageIndex": 0},
        class_("MSImmutableDocumentData"),
        {"$class": link(4), "NS.object.0": link(5)},
        class_("NSMutableArray", "NSArray"),
        {"$class": link(6), "name": link(7)},
        class_("MSImmutablePage"),
        "Page 1",
    ]
    document = {"$version": 100000, "$archiver": "NSKeyedArchiver", "$top": {"root": link(1)}}
    payload = row(1, "main", archive(document | {"$objects": objects}))
    return page(tables, header) + page(metadata) + page([payload])


@fixture(
    "image/sketch43.sketch",
    opens=bun(
        'import { fromFile } from "@sketch-hq/sketch-file@1.1.5";'
        'import schemas from "@sketch-hq/sketch-file-format@6.5.0"; import Ajv from "ajv@8.21.0";'
        "const { contents } = await fromFile(path);"
        "const { document: { pages, ...document }, meta, user } = contents;"
        "for (const [name, value] of Object.entries({"
        " document: { ...document, pages: [] }, meta, page: pages[0], user })) {"
        "  const ajv = new Ajv({ strict: false, unicodeRegExp: false });"
        "  if (!ajv.validate(schemas[name], value)) throw new Error(name + ajv.errorsText());"
        "} console.log(pages[0].name);",
        "Page 1",
    ),
)
def sketch43() -> bytes:
    """An empty page, with all the properties that the schemas published by Sketch require."""

    def identifier(value: int) -> str:
        return f"00000000-0000-4000-8000-{value:012X}"

    def object_(kind: str, /, *empty: str, **values: object) -> dict[str, object]:
        """Returns an object of a class, some of its properties being empty lists."""
        return {"_class": kind, **values, **{name: [] for name in empty}}

    page = identifier(1)
    lists = "colorAssets", "colors", "exportPresets", "gradientAssets", "gradients", "images"
    lists = object_("assetCollection", *lists, do_objectID=identifier(2))
    reference = {"_ref_class": "MSImmutablePage", "_ref": f"pages/{page}"}
    document = object_(
        "document",
        *("foreignLayerStyles", "foreignSymbols", "foreignTextStyles", "perDocumentLibraries"),
        do_objectID=identifier(3),
        assets=lists,
        colorSpace=1,
        currentPageIndex=0,
        layerStyles=object_("sharedStyleContainer", "objects"),
        layerTextStyles=object_("sharedTextStyleContainer", "objects"),
        pages=[object_("MSJSONFileReference", **reference)],
    )
    ruler = object_("rulerData", "guides", base=0)
    options = object_(
        "exportOptions", "exportFormats", "includedLayerIds", layerOptions=0, shouldTrim=False
    )
    false = "hasClickThrough", "isFixedToViewport", "isFlippedHorizontal", "isFlippedVertical"
    false += "isLocked", "isTemplate", "nameIsFixed", "shouldBreakMaskChain"
    content = object_(
        "page",
        "layers",
        do_objectID=page,
        name="Page 1",
        booleanOperation=-1,
        exportOptions=options,
        frame=object_("rect", constrainProportions=False, x=0, y=0, width=0, height=0),
        horizontalRulerData=ruler,
        verticalRulerData=ruler,
        isVisible=True,
        layerListExpandedType=0,
        resizingConstraint=63,
        resizingType=0,
        rotation=0,
        **dict.fromkeys(false, False),
    )
    program = {
        "app": "com.bohemiancoding.sketch3",
        "appVersion": "97",
        "build": 1,
        "commit": "0" * 40,
        "compatibilityVersion": 99,
        "variant": "NONAPPSTORE",
        "version": 146,
    }
    pages = {page: {"name": "Page 1", "artboards": {}}}
    metadata = {"autosaved": 0, "created": program, "pagesAndArtboards": pages, "saveHistory": []}
    user = {"document": {"pageListCollapsed": 0, "pageListHeight": 100}}
    files = {"document": document, "meta": program | metadata, "user": user}
    files[f"pages/{page}"] = content
    return zip_file({f"{name}.json": json.dumps(value) for name, value in files.items()})
