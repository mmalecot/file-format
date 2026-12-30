"""Archives."""

import base64
import hashlib
import json
import re
import tempfile
import uuid
import zlib
from collections.abc import Callable
from pathlib import Path
from struct import unpack

from compressed import TEXT
from containers import (
    CREATOR,
    DATE,
    XML,
    align,
    crc,
    pack,
    reflected_crc,
    zeros,
    zip_file,
    zlib_stream,
)
from readers import command, python, seven_zip
from registry import Reader, fixture

NAME = b"hello.txt"
SIZE = len(TEXT)
CRC32 = zlib.crc32(TEXT)

# 2026-01-01 00:00:00 for MS-DOS, whose upper half is the date, for Windows and for the Macintosh
DOS_DATE = 0x5C21 << 16
WINDOWS_DATE = (DATE + 11_644_473_600) * 10_000_000
MAC_DATE = DATE + 2_082_844_800


def crc16(data: bytes) -> int:
    """Returns the check of 16 bits that ARC made common."""
    return reflected_crc(data, 0xA001)


def sha1(data: bytes) -> bytes:
    return hashlib.sha1(data).digest()


def among(files: Callable[[bytes], dict[str, bytes]], reader: Reader) -> Reader:
    """Returns a reader that opens the first of several files, which are made from the fixture."""

    def read(path: Path) -> None:
        contents = files(path.read_bytes())
        with tempfile.TemporaryDirectory() as directory:
            for name, data in contents.items():
                Path(directory, name).write_bytes(data)
            reader(Path(directory, next(iter(contents))))

    return read


def debian(code: str, *packages: str, output: str) -> Reader:
    """Returns a reader that runs Python code next to programs that Debian compiles.

    `packages` are the paths of their packages in its archive, up to the version.
    """
    fetch = f"""
import os, subprocess
from pathlib import Path
from urllib.request import urlretrieve
site = "https://snapshot.debian.org/archive/debian/20261201T000000Z/pool/main"
for package in {packages}:
    urlretrieve(f"{{site}}/{{package}}_amd64.deb", "package.deb")
    subprocess.run(["dpkg-deb", "--extract", "package.deb", "."], check=True)
"""
    return python(fetch + code, output=output)


@fixture(
    "archive/ace.ace",
    opens=python(
        "import acefile; print(acefile.open(path).read('hello.txt'))", "acefile", output="Hello"
    ),
)
def ace() -> bytes:
    """A stored file."""

    def check(data: bytes) -> int:
        """Returns the usual check of 32 bits without its final inversion."""
        return zlib.crc32(data) ^ 0xFFFFFFFF

    def block(kind: int, flags: int, data: bytes) -> bytes:
        data = pack("<BH", kind, flags) + data
        return pack("<HH", check(data) & 0xFFFF, len(data)) + data

    # Version to extract and that of the program, system (Unix), volume, date
    main = b"**ACE**" + pack("<BBBBI8x", 20, 20, 3, 0, DOS_DATE)
    # Sizes, date, attributes, check, method (stored), quality, dictionary, name
    entry = pack("<IIIIIBBH2x", SIZE, SIZE, DOS_DATE, 32, check(TEXT), 0, 0, 0)
    entry += pack("<H", len(NAME)) + NAME
    return block(0, 0x100, main) + block(1, 1, entry) + TEXT


tested = command("lsar", "-test", "{}", output="1 passed, 0 failed")


@fixture("archive/alz.alz", opens=tested)
def alz() -> bytes:
    """A stored file."""
    # Length of the name, attributes, date, sizes in one byte
    entry = b"BLZ\1" + pack("<HBIBx", len(NAME), 32, DOS_DATE, 0x10)
    # Method (stored), check, sizes
    entry += pack("<BxIBB", 0, CRC32, SIZE, SIZE) + NAME
    return b"ALZ\1" + pack("<I", 10) + entry + TEXT + b"CLZ\1" + zeros(8) + b"CLZ\2"


@fixture(
    "archive/arc.arc",
    # The program of the authors of the format, which refuses long paths
    opens=debian(
        """
Path("copy.arc").symlink_to(path)
subprocess.run(["usr/bin/arc", "p", "copy.arc"], check=True)
""",
        "a/arc/arc_5.21q-16",
        output="Hello",
    ),
)
def arc() -> bytes:
    """A stored file."""
    # Mark, method (stored), name, size once compressed, date, time, check, size
    header = pack("<BB13sIHHHI", 0x1A, 2, NAME, SIZE, DOS_DATE >> 16, 0, crc16(TEXT), SIZE)
    # An entry without a method ends the archive
    return header + TEXT + b"\x1a\0"


@fixture("archive/archived_by_robert_jung.arj", opens=seven_zip("hello.txt"))
def archived_by_robert_jung() -> bytes:
    """A stored file."""

    def header(data: bytes) -> bytes:
        # Size of the fixed part, versions of the program and to extract, system (MS-DOS), flags
        data = pack("<BBBBB", 30, 11, 1, 0, 0) + data
        return b"\x60\xea" + pack("<H", len(data)) + data + pack("<IH", zlib.crc32(data), 0)

    # Security, type (main header), dates of creation and of change, nothing secured, comment
    main = pack("<BBxII14x", 0, 2, DOS_DATE, DOS_DATE) + b"fixture.arj\0\0"
    # Method (stored), type (binary), date, sizes, check
    entry = pack("<BBxIIII", 0, 0, DOS_DATE, SIZE, SIZE, CRC32)
    # Start of the name after its path, attributes, chapters, name, comment
    entry += pack("<HHBB", 0, 32, 0, 0) + NAME + b"\0\0"
    return header(main) + header(entry) + TEXT + b"\x60\xea\0\0"


@fixture(
    "archive/binhex.hqx",
    # The last versions of Python that read this format
    opens=command(
        *("uv", "run", "--quiet", "--no-project", "--python", "<3.11", "python", "-c"),
        "import binhex, sys; binhex.hexbin(sys.argv[1], 'data'); print(open('data').read())",
        "{}",
        output="Hello",
    ),
)
def binhex() -> bytes:
    """A text without resources, in version 4.0 of the format."""

    def checked(data: bytes) -> bytes:
        return data + pack(">H", crc(data, 16, 0x1021))

    # Version, type, creator, flags, sizes of the data and of the resources
    header = bytes([len(NAME)]) + NAME + pack(">B4s4sHII", 0, b"TEXT", b"ttxt", 0, SIZE, 0)
    data = checked(header) + checked(TEXT) + checked(b"")
    # A marker, which is absent from these data, and a number replace the repeated bytes
    data = re.sub(rb"(.)\1{2,}", lambda run: run[1] + bytes([0x90, len(run[0])]), data, flags=re.S)
    # Groups of 6 bits, as in Base64 but with other characters
    table = bytes.maketrans(
        b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",
        b"!\"#$%&'()*+,-012345689@ABCDEFGHIJKLMNPQRSTUVXYZ[`abcdefhijklmpqr",
    )
    text = base64.b64encode(data).rstrip(b"=").translate(table)
    return b"(This file must be converted with BinHex 4.0)\r\r:" + text + b":\r"


@fixture("archive/cabinet.cab", opens=seven_zip("hello.txt"))
def cabinet() -> bytes:
    """A stored file."""

    def words(data: bytes) -> int:
        """Combines the words of 32 bits, the last bytes being in the opposite order."""
        whole = len(data) & ~3
        value = int.from_bytes(data[whole:], "big")
        for at in range(0, whole, 4):
            value ^= int.from_bytes(data[at : at + 4], "little")
        return value

    # Sizes with and without compression
    sizes = pack("<HH", SIZE, SIZE)
    data = pack("<I", words(TEXT) ^ words(sizes)) + sizes + TEXT
    # Size, offset in the folder, folder, date, time, attributes, name
    file = pack("<IIHHHH", SIZE, 0, 0, DOS_DATE >> 16, 0, 32) + NAME + b"\0"
    # Offset and number of the blocks of data, no compression
    folder = pack("<IHH", 44 + len(file), 1, 0)
    header = b"MSCF" + pack("<4xI4xI4x", 44 + len(file) + len(data), 44)
    # Version, folders, files, flags, set, position in the set
    header += pack("<BBHHHHH", 3, 1, 1, 1, 0, 0, 0)
    return header + folder + file + data


cpio = ("cpio", "--extract", "--quiet", "--to-stdout", "--file={}")
extracted = command(*cpio, output="Hello")


def cpio_binary(order: str) -> bytes:
    """Returns the binary format of the first version, for a byte order."""

    def entry(name: bytes, mode: int, data: bytes) -> bytes:
        # Signature, device, number, mode, owner, group, links, device, date, size of the name, size
        header = pack(f"{order}8H", 0o70707, 0, 1, mode, 0, 0, 1, 0)
        header += pack(f"{order}5H", DATE >> 16, DATE & 0xFFFF, len(name) + 1, 0, len(data))
        return header + align(name + b"\0", 2) + align(data, 2)

    return entry(NAME, 0o100644, TEXT) + entry(b"TRAILER!!!", 0, b"")


@fixture("archive/cpio_1.cpio", opens=extracted)
def cpio_little_endian() -> bytes:
    """A file in the binary format of a little-endian system."""
    return cpio_binary("<")


@fixture("archive/cpio_2.cpio", opens=extracted)
def cpio_big_endian() -> bytes:
    """A file in the binary format of a big-endian system."""
    return cpio_binary(">")


@fixture("archive/cpio_3.cpio", opens=extracted)
def cpio_posix() -> bytes:
    """A file in the format of POSIX, whose numbers are in octal."""

    def entry(name: bytes, mode: int, data: bytes) -> bytes:
        # Device, number, mode, owner, group, links, device, date, size of the name, size
        header = b"070707%06o%06o%06o%06o%06o%06o%06o" % (0, 1, mode, 0, 0, 1, 0)
        return header + b"%011o%06o%011o" % (DATE, len(name) + 1, len(data)) + name + b"\0" + data

    return entry(NAME, 0o100644, TEXT) + entry(b"TRAILER!!!", 0, b"")


def cpio_hexadecimal(signature: bytes, check: int) -> bytes:
    """Returns the format of Unix System V, whose numbers are in hexadecimal."""

    def entry(name: bytes, mode: int, data: bytes, check: int = 0) -> bytes:
        # Number, mode, owner, group, links, date, size, devices, size of the name, check
        fields = [1, mode, 0, 0, 1, DATE, len(data), 0, 0, 0, 0, len(name) + 1, check]
        header = signature + b"".join(b"%08X" % field for field in fields)
        return align(header + name + b"\0", 4) + align(data, 4)

    return entry(NAME, 0o100644, TEXT, check) + entry(b"TRAILER!!!", 0, b"")


@fixture("archive/cpio_4.cpio", opens=extracted)
def cpio_system_v() -> bytes:
    """A file in the format of Unix System V, which Linux uses."""
    return cpio_hexadecimal(b"070701", 0)


# The program reports a wrong sum on its error stream only
@fixture("archive/cpio_5.cpio", opens=command(*cpio, output="Hello", quiet=True))
def cpio_system_v_with_checksum() -> bytes:
    """A file in the format of Unix System V, with the sum of its bytes."""
    return cpio_hexadecimal(b"070702", sum(TEXT))


extracted_by_bsdtar = command("bsdtar", "--extract", "--to-stdout", "--file={}", output="Hello")


@fixture("archive/extensible_archive.xar", opens=extracted_by_bsdtar)
def extensible_archive() -> bytes:
    """A stored file."""
    checks = "".join(
        f'<{state}-checksum style="sha1">{sha1(TEXT).hex()}</{state}-checksum>'
        for state in ("archived", "extracted")
    )
    content = (
        f"{XML}<xar><toc>"
        '<checksum style="sha1"><offset>0</offset><size>20</size></checksum>'
        '<file id="1"><name>hello.txt</name><type>file</type><data>'
        f"<offset>20</offset><size>{SIZE}</size><length>{SIZE}</length>"
        f'<encoding style="application/octet-stream"/>{checks}</data></file></toc></xar>'
    ).encode()
    table = zlib_stream(content)
    # Size of the header, version, sizes of the table of contents, method of its check (SHA-1)
    header = b"xar!" + pack(">HHQQI", 28, 1, len(table), len(content), 1)
    return header + table + sha1(table) + TEXT


def lha_member(method: bytes) -> bytes:
    """Returns an archive of one file, in the format that LArc, LHA and PMarc share."""
    # Sizes, date, attributes, level of the header, name, check
    header = method + pack("<IIIBBB", SIZE, SIZE, DOS_DATE, 32, 0, len(NAME)) + NAME
    header += pack("<H", crc16(TEXT))
    return pack("<BB", len(header), sum(header) & 0xFF) + header + TEXT + b"\0"


@fixture("archive/larc.lzs", opens=extracted_by_bsdtar)
def larc() -> bytes:
    """A stored file."""
    return lha_member(b"-lz4-")


@fixture("archive/lha.lzh", opens=extracted_by_bsdtar)
def lha() -> bytes:
    """A stored file."""
    return lha_member(b"-lh0-")


# This program is Lhasa, since LHa for UNIX does not know this method
@fixture("archive/pmarc.pma", opens=command("lha", "t", "{}", output="Tested"))
def pmarc() -> bytes:
    """A stored file."""
    return lha_member(b"-pm0-")


@fixture(
    "package/mozilla_archive.mar",
    opens=python(
        "from mardor.reader import MarReader\n"
        "with open(path, 'rb') as file, MarReader(file) as archive:\n"
        "    assert not archive.get_errors()\n"
        "    print([*archive.extract_entry(archive.mardata.index.entries[0])])",
        "mar",
        output="Hello",
    ),
)
def mozilla_archive() -> bytes:
    """A stored file, without signature."""
    # Name of the channel and version of the product, in the only additional section
    product = b"fixture\0001.0\0"
    sections = pack(">III", 1, 8 + len(product), 1) + product
    start = 20 + len(sections)
    # Offset, size and mode of the file
    index = pack(">III", start, SIZE, 0o644) + NAME + b"\0"
    end = pack(">I", len(index)) + index
    # Offset of the index, size of the archive, number of signatures
    header = b"MAR1" + pack(">IQI", start + SIZE, start + SIZE + len(end), 0)
    return header + sections + TEXT + end


def sized(data: bytes) -> bytes:
    """Returns data after its length."""
    return pack("<Q", len(data)) + data


@fixture(
    "archive/multi_layer_archive_1.mla",
    opens=command(
        *("uv", "run", "--quiet", "--no-project", "--python", "3.12"),
        *("--with", "mla-archive==0.1.0", "python", "-c"),
        "import mla, sys; print(mla.MLAFile(sys.argv[1])['hello.txt'])",
        "{}",
        output="Hello",
    ),
)
def multi_layer_archive_1() -> bytes:
    """A file in version 1 of the format, without compression or encryption."""

    def block(kind: int, data: bytes) -> bytes:
        # The number of the file precedes the content of its blocks
        return pack("<BQ", kind, 0) + data

    data = block(0, sized(NAME)) + block(1, sized(TEXT))
    end = block(0xFF, hashlib.sha256(TEXT).digest())
    # Files, name, offsets of its parts, size, offset of its end
    index = pack("<Q", 1) + sized(NAME) + pack("<QQQQ", 1, 0, SIZE, len(data))
    # Version, layers, encryption
    header = b"MLA" + pack("<IBB", 1, 0, 0)
    return header + data + end + b"\xfe" + index + pack("<I", len(index))


@fixture(
    "archive/multi_layer_archive_2.mla",
    opens=python(
        "import mla; signature = mla.SignatureConfig.without_signature_verification()\n"
        "archive = mla.MLAReader(path, mla.ReaderConfig.without_encryption(signature))\n"
        "print([archive[name] for name in archive.keys()])",
        "mla-archive",
        output="Hello",
    ),
)
def multi_layer_archive_2() -> bytes:
    """A file in version 2 of the format, without compression, encryption or signature."""
    none = b"\0"

    def tail(data: bytes) -> bytes:
        """Follows data by its length, to be read from the end."""
        return data + pack("<Q", len(data))

    def block(kind: int, data: bytes) -> bytes:
        # The number of the file precedes the content of its blocks
        return b"MAEB" + pack("<BQ", kind, 0) + data

    start = block(0, sized(NAME) + none)
    content = block(1, none + sized(TEXT))
    end = block(0xFF, none + hashlib.sha256(TEXT).digest())
    # Offsets of the three blocks from the start of the layer, and size of the content in each one
    second = 9 + len(start)
    index = pack("<BQ", 1, 1) + sized(NAME)
    index += pack("<QQQQQQQ", 3, 9, 0, second, SIZE, second + len(content), 0)
    entries = b"MLAENAAA" + none + start + content + end + b"MAEB\xfe" + tail(index) + tail(none)
    return b"MLAFAAAA" + pack("<I", 2) + none + entries + tail(none) + b"EMLAAAAA"


unpacked = command("unrar", "p", "-inul", "{}", output="Hello")


@fixture("archive/roshal_archive_1.rar", opens=unpacked)
def roshal_archive_4() -> bytes:
    """A stored file, in the format of RAR 4."""

    def block(kind: int, flags: int, data: bytes) -> bytes:
        data = pack("<BHH", kind, flags, len(data) + 7) + data
        return pack("<H", zlib.crc32(data) & 0xFFFF) + data

    # Sizes, system (Unix), check, date, version to extract, method (stored), name, mode
    file = pack("<IIBII", SIZE, SIZE, 3, CRC32, DOS_DATE)
    file += pack("<BBHI", 20, 0x30, len(NAME), 0o100644) + NAME
    blocks = block(0x73, 0, zeros(6)) + block(0x74, 0x8000, file) + TEXT
    return b"Rar!\x1a\7\0" + blocks + block(0x7B, 0x4000, b"")


@fixture("archive/roshal_archive_2.rar", opens=unpacked)
def roshal_archive_5() -> bytes:
    """A stored file, in the format of RAR 5."""

    def block(data: bytes) -> bytes:
        data = bytes([len(data)]) + data
        return pack("<I", zlib.crc32(data)) + data

    # Type, flags (followed by data), size of the data
    file = bytes([2, 2, SIZE])
    # Flags (check present), size, attributes, check, method (stored), system (Windows), name
    file += pack("<BBBIBBB", 4, SIZE, 32, CRC32, 0, 0, len(NAME)) + NAME
    # Main header, file, end of the archive
    return b"Rar!\x1a\7\1\0" + block(b"\1\0\0") + block(file) + TEXT + block(b"\5\0\0")


@fixture("archive/seqbox.sbx", opens=command("sbxdec.py", "--test", "{}", output="hash match"))
def seqbox() -> bytes:
    """A text, after a block that describes it."""

    def block(number: int, data: bytes) -> bytes:
        # Identifier of the file, number of the block, then data padded to 512 bytes
        body = b"SeqBox" + pack(">I", number) + data.ljust(496, b"\x1a")
        # The check starts from the version
        return b"SBx\1" + pack(">H", crc(body, 16, 0x1021, 1)) + body

    fields = {
        b"FNM": NAME,
        b"FSZ": pack(">Q", SIZE),
        b"FDT": pack(">Q", DATE),
        # SHA-256, as a self-describing hash
        b"HSH": b"\x12\x20" + hashlib.sha256(TEXT).digest(),
    }
    metadata = b"".join(name + bytes([len(data)]) + data for name, data in fields.items())
    return block(0, metadata) + block(1, TEXT)


@fixture("archive/seven_z.7z", opens=seven_zip("hello.txt"))
def seven_z() -> bytes:
    """A stored file."""
    size = bytes([SIZE])
    # Position, number and sizes of the packed streams
    header = b"\1\4\6\0\1\x09" + size + b"\0"
    # One folder, whose only coder copies its data, and the size of the result
    header += b"\7\x0b\1\0\1\1\0\x0c" + size + b"\0"
    # Check of the only file of the folder
    header += b"\x08\x0a\1" + pack("<I", CRC32) + b"\0\0"
    # One file, whose name is in UTF-16
    name = (NAME.decode() + "\0").encode("utf-16-le")
    header += b"\5\1\x11" + bytes([len(name) + 1]) + b"\0" + name + b"\0\0"
    # Offset, size and check of the header
    start = pack("<QQI", SIZE, len(header), zlib.crc32(header))
    signature = b"7z\xbc\xaf\x27\x1c\0\4"
    return signature + pack("<I", zlib.crc32(start)) + start + TEXT + header


unsquashed = command("unsquashfs", "-cat", "{}", "hello.txt", output="Hello")


@fixture("disk/squashfs_1.squashfs", opens=unsquashed)
def squashfs() -> bytes:
    """A stored file, in version 4 of the format."""
    none = 2**64 - 1

    def metadata(data: bytes) -> bytes:
        """Returns a block of metadata, whose upper bit tells that it is not compressed."""
        return pack("<H", 1 << 15 | len(data)) + data

    # Type (file), mode, owner, group, date, number
    file = pack("<HHHHII", 2, 0o644, 0, 0, DATE, 1)
    # Offset of the data, no fragment, size, size of the only block, which is not compressed
    file += pack("<IIIII", 96, 0xFFFFFFFF, 0, SIZE, 1 << 24 | SIZE)
    # Entries less one, offset of the block of the inodes, number of the first one
    listing = pack("<III", 0, 0, 1)
    # Offset of the inode, difference of number, type, length of the name less one
    listing += pack("<HhHH", 0, 0, 2, len(NAME) - 1) + NAME
    root = pack("<HHHHII", 1, 0o755, 0, 0, DATE, 2)
    # Block of the listing, links, size (3 bytes too many), offset, number of the parent
    root += pack("<IIHHI", 0, 2, len(listing) + 3, 0, 3)

    inodes, listings, owners = metadata(file + root), metadata(listing), metadata(zeros(4))
    first = 96 + SIZE
    second = first + len(inodes)
    third = second + len(listings)
    end = third + len(owners)
    # Inodes, date, size of the blocks, fragments
    header = b"hsqs" + pack("<IIII", 2, DATE, 1 << 17, 0)
    # Compression (zlib), logarithm of the size, flags (nothing compressed), owners, version
    header += pack("<HHHHHH", 1, 17, 0xA1B, 1, 4, 0)
    # Root, size, then owners, attributes, inodes, listings, fragments (an empty table) and exports
    header += pack("<8Q", len(file), end + 8, end, none, first, second, third, none)
    return header + TEXT + inodes + listings + owners + pack("<Q", third)


@fixture("disk/squashfs_2.squashfs", opens=unsquashed)
def squashfs_big_endian() -> bytes:
    """A stored file, in version 3 of the format, for a big-endian system."""

    def metadata(data: bytes) -> bytes:
        """Returns a block of metadata, whose upper bit tells that it is not compressed."""
        return pack(">H", 1 << 15 | len(data)) + data

    # Type (file) and mode, owner, group (the same), date, number
    file = pack(">HBBII", 2 << 12 | 0o644, 0, 255, DATE, 1)
    # Offset of the data, no fragment, size, size of the only block, which is not compressed
    file += pack(">QIIII", 119, 0xFFFFFFFF, 0, SIZE, 1 << 24 | SIZE)
    # Entries less one, offset of the block of the inodes, number of the first one
    listing = pack(">BII", 0, 0, 1)
    # Offset of the inode and type, length of the name less one, difference of number
    listing += pack(">HBh", 0 << 3 | 2, len(NAME) - 1, 0) + NAME
    root = pack(">HBBII", 1 << 12 | 0o755, 0, 255, DATE, 2)
    # Links, size (3 bytes too many) and offset of the listing, its block, number of the parent
    root += pack(">IIII", 2, len(listing) + 3 << 13, 0, 3)

    inodes, listings = metadata(file + root), metadata(listing)
    first = 119 + SIZE
    second = first + len(inodes)
    owners = second + len(listings)
    # Inodes, offsets for version 2, version
    header = b"sqsh" + pack(">I20xHH", 2, 3, 1)
    # Logarithm of the size of the blocks, flags (nothing compressed), owners, groups, date
    header += pack(">2xHBBBI", 17, 0x1B, 1, 0, DATE)
    # Root, size of the blocks, fragments, size of the image
    header += pack(">QII4xQ", len(file), 1 << 17, 0, owners + 4)
    # Owners, groups, inodes, listings, fragments (an empty table) and exports (none)
    header += pack(">6Q", owners, 0, first, second, owners, 2**64 - 1)
    return header + TEXT + inodes + listings + zeros(4)


@fixture("archive/stuffit_1.sit", opens=tested)
def stuffit() -> bytes:
    """A stored text for the Macintosh, in the format of StuffIt 1.5."""
    # Files, size, second signature, version
    header = b"SIT!" + pack(">HI4sB7x", 1, 134 + SIZE, b"rLau", 1)
    # Methods of the resource and data forks (stored), name, type, creator, flags, dates
    entry = pack(">BB64p4s4s", 0, 0, NAME, b"TEXT", b"ttxt")
    entry += pack(">HII", 0, MAC_DATE, MAC_DATE)
    # Sizes of the forks, sizes once compressed, checks
    entry += pack(">IIIIHH6x", 0, SIZE, 0, SIZE, 0, crc16(TEXT))
    return header + entry + pack(">H", crc16(entry)) + TEXT


@fixture("archive/stuffit_2.sit", opens=tested)
def stuffit_5() -> bytes:
    """A stored text for the Macintosh, in the format of StuffIt 5."""

    def checked(data: bytes, at: int) -> bytes:
        """Writes the check of a header, computed while it is null."""
        return data[:at] + pack(">H", crc16(data)) + data[at + 2 :]

    # Signature, version, size of the header, dates
    entry = pack(">IBxH2xII", 0xA5A5A5A5, 1, 48 + len(NAME), MAC_DATE, MAC_DATE)
    # Offsets of the previous, next and parent entries, length of the name, check
    entry += pack(">12xHH", len(NAME), 0)
    # Sizes, check, method (stored), no password, name
    entry += pack(">IIH2xBB", SIZE, SIZE, crc16(TEXT), 0, 0) + NAME
    # No resource fork, check, type, creator
    more = pack(">HH4s4s24x", 0, 0, b"TEXT", b"ttxt")
    content = checked(entry, 32) + checked(more, 2) + TEXT
    text = b"StuffIt (c)1997-2001 Aladdin Systems, Inc., http://www.aladdinsys.com/StuffIt/\r\n"
    # Version, flags, size, offset of the first entry, their number, same offset, check
    header = text + b"\x1a\0" + pack(">BBIIHIH", 5, 0, 100 + len(content), 100, 1, 100, 0)
    return checked(header, 98) + content


def macbinary(kind: bytes, archive: bytes) -> bytes:
    """Puts an archive in the envelope that keeps its type outside of the Macintosh."""
    # Name, type, creator, flags and position, sizes of the forks, dates
    header = pack(">x64p4s4s10x", b"fixture.sit", kind, b"SIT!")
    header += pack(">IIII", len(archive), 0, MAC_DATE, MAC_DATE)
    # Versions of the program and to extract (MacBinary II), check
    header = header.ljust(122, b"\0") + pack(">BB", 129, 129)
    return header + pack(">H2x", crc(header, 16, 0x1021)) + align(archive, 128)


@fixture("archive/stuffit_3.sit", opens=tested)
def stuffit_in_macbinary() -> bytes:
    """The archive of StuffIt 1.5 in MacBinary."""
    return macbinary(b"SIT!", stuffit())


@fixture("archive/stuffit_4.sit", opens=tested)
def stuffit_5_in_macbinary() -> bytes:
    """The archive of StuffIt 5 in MacBinary."""
    return macbinary(b"SIT5", stuffit_5())


@fixture("archive/stuffit_x.sitx", opens=tested)
def stuffit_x() -> bytes:
    """A stored file."""

    def number(value: int) -> str:
        """Returns the bits of a number, which start by telling how many of them are ones."""
        bits = f"{value + 1:b}"[::-1]
        return "1" * (bits.count("1") - 1) + "0" + bits

    def aligned(bits: str) -> bytes:
        """Packs bits from the least significant one of each byte."""
        return int(bits[::-1], 2).to_bytes(-(-len(bits) // 8), "little")

    def element(kind: int, attributes: dict[int, int], method: str = "", extra: str = "") -> bytes:
        pairs = "".join(number(key) + number(value) for key, value in attributes.items())
        return aligned("1" + number(kind) + pairs + number(0) + method + number(0) + extra)

    def stream(data: bytes) -> bytes:
        """Returns data in one block, followed by an empty one."""
        return aligned(number(len(data))) + data + aligned(number(0))

    # The attributes are: 1 identifier, 2 parent, 3 stream, 4 position in it, 5 size, 7 order
    root = element(7, {}, extra=number(0))
    file = element(2, {1: 2, 2: 0, 7: 0})
    # Name of the file, then end of its description
    names = aligned(number(1) + number(len(NAME))) + NAME + aligned(number(0))
    catalog = element(5, {1: 1, 5: len(names)}) + stream(names) + aligned(number(0))
    fork = element(3, {2: 2, 3: 3, 4: 0, 5: SIZE}, extra=number(0))
    # The second method is that of the check: CRC-32
    data = element(1, {1: 3, 5: SIZE}, number(2) + number(0))
    data += stream(TEXT) + stream(pack(">I", CRC32))
    return b"StuffIt!" + root + file + catalog + fork + element(8, {}) + data + element(0, {})


def tar(signature: bytes) -> bytes:
    """Returns an archive of one file, with the signature of a variant of the format."""
    # Name, mode, owner, group, size, date, check, type (file)
    header = pack("100s8s8s8s", NAME, b"0000644", b"0000000", b"0000000")
    header += b"%011o\0%011o\0" % (SIZE, DATE) + b" " * 8 + b"0"
    header = align(header + zeros(100) + signature, 512)
    header = header[:148] + b"%06o\0 " % sum(header) + header[156:]
    return header + align(TEXT, 512) + zeros(1024)


untarred = command("tar", "--extract", "--to-stdout", "--file={}", output="Hello", quiet=True)


@fixture("archive/tape_archive_1.tar", opens=untarred)
def tape_archive_posix() -> bytes:
    """A file in the format of POSIX."""
    return tar(b"ustar\00000")


@fixture("archive/tape_archive_2.tar", opens=untarred)
def tape_archive_gnu() -> bytes:
    """A file in the format of GNU."""
    return tar(b"ustar  \0")


def unix_dump(order: str) -> bytes:
    """Returns the full dump of a directory that holds a file, for a byte order.

    It fills the 10 KB that a tape reads at once.
    """
    dump = b""

    def record(kind: int, data: bytes = b"", number: int = 0, mode: int = 0) -> None:
        """Adds a record of 1 KB, then the data that it describes."""
        nonlocal dump
        blocks = align(data, 1024)
        count = len(blocks) // 1024
        # Kind, dates of this dump and of the previous one, tape, rank, number of the file, mark
        header = pack(f"{order}7I4x", kind, DATE, 0, 1, len(dump) // 1024, number, 60012)
        if number:
            # Mode, links, size, dates of the last access and of the last changes
            links = 2 if mode & 0o40000 else 1
            header += pack(f"{order}HH4xQ6I", mode, links, len(data), *[DATE, 0] * 3)
        header = header.ljust(160, b"\0")
        # Number of blocks, those of a file that are not holes, label
        header += pack(f"{order}I512s16s", count, b"\1" * count if number else b"", b"none")
        # Level (full), names of the file system, of its device and of the computer
        header += pack(f"{order}I64s64s64s", 0, b"/", b"/dev/fixture", CREATOR.encode())
        # Flags (new description of the files, start of a tape), first record, size of the reads
        header += pack(f"{order}III124x", 2 | (kind == 1), 0, 10)
        # The numbers of a record always have the same sum
        check = 84446 - sum(unpack(f"{order}256I", header)) & 0xFFFFFFFF
        dump += header[:28] + pack(f"{order}I", check) + header[32:] + blocks

    def entry(number: int, kind: int, name: bytes, size: int = 12) -> bytes:
        # Number of the file, size of this entry, kind, length of the name
        return (pack(f"{order}IHBB", number, size, kind, len(name)) + name).ljust(size, b"\0")

    # The numbers start from 2, for the root, and the last entry fills the block of the directory
    directory = entry(2, 4, b".") + entry(2, 4, b"..") + entry(3, 8, NAME, 512 - 24)
    # A bit for each number from 1
    files = bytes([0b110])
    # Start of the tape, files that exist, files in this dump, directory, file, end
    record(1)
    record(6, files)
    record(3, files)
    record(2, directory, 2, 0o40755)
    record(2, TEXT, 3, 0o100644)
    record(5)
    return dump


# Restores a dump with the program of Linux and checks its sums
restored = debian(
    """
environment = os.environ | {"LD_LIBRARY_PATH": os.path.abspath("usr/lib/x86_64-linux-gnu")}
command = ["usr/sbin/restore", "-x", "-a", "-o", "-f", path]
process = subprocess.run(command, env=environment, capture_output=True, text=True, check=True)
assert "Checksum error" not in process.stderr
print(Path("hello.txt").read_text())
""",
    "d/dump/dump_0.4b56-1",
    "libs/libselinux/libselinux1_3.8.1-1",
    output="Hello",
)


@fixture("archive/unix_dump_1.dump", opens=restored)
def unix_dump_little_endian() -> bytes:
    """A file, dumped by a little-endian system."""
    return unix_dump("<")


@fixture("archive/unix_dump_2.dump", opens=restored)
def unix_dump_big_endian() -> bytes:
    """A file, dumped by a big-endian system."""
    return unix_dump(">")


def ar_header(name: bytes) -> bytes:
    """Returns the header of the file in an archive of `ar`."""
    # Name, date, owner, group, mode, size
    return b"%-16s%-12d%-6d%-6d%-8o%-10d`\n" % (name, DATE, 0, 0, 0o100644, SIZE)


printed = command("ar", "p", "{}", output="Hello")


@fixture("archive/ar_1.a", opens=printed)
def ar() -> bytes:
    """A file, whose name ends with a slash as in the System V variant."""
    return b"!<arch>\n" + ar_header(NAME + b"/") + TEXT


@fixture(
    "archive/ar_2.a",
    opens=among(lambda data: {"fixture.a": data, NAME.decode(): TEXT}, printed),
)
def ar_thin() -> bytes:
    """A thin archive of GNU, which only gives the path of a file kept outside of it."""
    names = align(NAME + b"/\n", 2, b"\n")
    # The name of the file is the offset of its path in this list
    return b"!<thin>\n" + b"%-48s%-10d`\n" % (b"//", len(names)) + names + ar_header(b"/0")


@fixture(
    "archive/electron_archive.asar",
    opens=command(
        *("bun", "-e"),
        "import {extractFile, statFile} from '@electron/asar'; import {createHash} from 'crypto';"
        "const file = [process.argv[1], 'hello.txt']; const data = extractFile(...file);"
        "const {algorithm, hash, blocks} = statFile(...file).integrity;"
        "const digest = createHash(algorithm).update(data).digest('hex');"
        "console.log(hash === digest, blocks[0] === digest, `${data}`)",
        "{}",
        output="true true Hello",
    ),
)
def electron_archive() -> bytes:
    """A stored file, with the digest that Electron can check."""
    digest = hashlib.sha256(TEXT).hexdigest()
    # The file is hashed by blocks of 4 MB too
    integrity = {"algorithm": "SHA256", "hash": digest, "blockSize": 4 << 20, "blocks": [digest]}
    file = {"size": SIZE, "offset": "0", "integrity": integrity}
    index = json.dumps({"files": {NAME.decode(): file}}, separators=(",", ":")).encode()
    padded = align(index, 4)
    # Size of the next number, which is the size of the whole index, then of its content and text
    header = pack("<IIII", 4, len(padded) + 8, len(padded) + 4, len(index))
    return header + padded + TEXT


@fixture(
    "archive/web_archive.warc",
    opens=python(
        "from warcio.archiveiterator import ArchiveIterator\n"
        "for record in ArchiveIterator(open(path, 'rb'), check_digests='raise'):\n"
        "    print(record.rec_type, record.content_stream().read())",
        "warcio",
        output="resource b'Hello\\n'",
    ),
)
def web_archive() -> bytes:
    """A record of a text, in version 1.1 of the format."""
    address = "http://example.com/hello.txt"
    fields = {
        "WARC-Type": "resource",
        "WARC-Record-ID": f"<{uuid.uuid5(uuid.NAMESPACE_URL, address).urn}>",
        "WARC-Date": "2026-01-01T00:00:00Z",
        "WARC-Target-URI": address,
        "WARC-Block-Digest": f"sha1:{base64.b32encode(sha1(TEXT)).decode()}",
        "Content-Type": "text/plain",
        "Content-Length": SIZE,
    }
    header = "WARC/1.1\r\n" + "".join(f"{name}: {value}\r\n" for name, value in fields.items())
    return f"{header}\r\n".encode() + TEXT + b"\r\n\r\n"


@fixture("disk/windows_imaging_format.wim", opens=seven_zip("hello.txt"))
def windows_imaging_format() -> bytes:
    """An image of a stored file."""

    def entry(name: str, attributes: int, children: int, digest: bytes) -> bytes:
        text = name.encode("utf-16-le")
        # Attributes, no security, offset of the children, dates, hash of the content
        data = pack("<IiQ16xQQQ20s", attributes, -1, children, *[WINDOWS_DATE] * 3, digest)
        # Links, streams, lengths of the short name and of the name
        data += pack("<4xQHHH", 0, 0, 0, len(text)) + text + (b"\0\0" if text else b"")
        data = align(zeros(8) + data, 8)
        return pack("<Q", len(data)) + data[8:]

    # Size and number of the security descriptors, root, end of its list, file, end of its list
    image = pack("<II", 8, 0) + entry("", 0x10, 120, b"") + zeros(8)
    image += entry("hello.txt", 0x20, 0, sha1(TEXT)) + zeros(8)
    description = (
        '\ufeff<WIM><IMAGE INDEX="1"><DIRCOUNT>1</DIRCOUNT><FILECOUNT>1</FILECOUNT>'
        f"<TOTALBYTES>{SIZE}</TOTALBYTES><NAME>Fixture</NAME></IMAGE></WIM>"
    ).encode("utf-16-le")
    body = b""

    def store(data: bytes, flags: int = 2) -> bytes:
        """Adds a resource to the body and returns its location. The flag 2 stands for metadata."""
        nonlocal body
        location = pack("<QQQ", flags << 56 | len(data), 208 + len(body), len(data))
        body += align(data, 8)
        return location

    # Location, part, number of uses and hash of the content of the file, then of the image
    table = store(TEXT, 0) + pack("<HI", 1, 1) + sha1(TEXT)
    table += store(image) + pack("<HI", 1, 1) + sha1(image)
    # Size of the header, version, flags, size of the chunks, identifier, part, parts, images
    header = b"MSWIM\0\0\0" + pack("<IIII", 208, 0x10D00, 0, 0) + f"{CREATOR} disk".encode()
    header += pack("<HHI", 1, 1, 1) + store(table) + store(description)
    return header.ljust(208, b"\0") + body


@fixture("archive/zip_1.zip", opens=seven_zip("hello.txt"))
def zip_archive() -> bytes:
    """A stored file."""
    return zip_file({NAME.decode(): TEXT})


@fixture("archive/zip_2.zip", opens=command("7z", "t", "{}", output="Type = zip"))
def zip_empty() -> bytes:
    """No file, which leaves only the end of the directory."""
    return zip_file({})


def zip_parts() -> tuple[bytes, bytes]:
    """Returns the two parts of an archive, which hold its only file and its directory."""
    # The file, with its header, fills the first part after the marker
    size = (1 << 16) - 4
    archive = zip_file({NAME.decode(): align(TEXT, size - 30 - len(NAME))})
    # The marker moves the file, whose offset ends the fixed fields of the directory
    directory = archive[size : size + 42] + pack("<I", 4) + NAME
    # This part, part and files of the directory, all the files, size and offset of the directory
    end = pack("<HHHHIIH", 1, 1, 1, 1, len(directory), 0, 0)
    return b"PK\7\x08" + archive[:size], directory + b"PK\5\6" + end


@fixture(
    "archive/zip_3.zip",
    opens=among(
        lambda data: {"fixture.zip": zip_parts()[1], "fixture.z01": data}, seven_zip("hello.txt")
    ),
)
def zip_first_part() -> bytes:
    """The first part of an archive in two parts. Only the last one may hold less than 64 KB."""
    return zip_parts()[0]


def zoo(text: bytes) -> bytes:
    """Returns an archive of one stored file, that starts with the given text."""
    tag = pack("<I", 0xFDC4A7DC)

    def entry(following: int, offset: int, date: int, name: bytes, data: bytes) -> bytes:
        # Type, method (stored), next entry, data, date, time, check, sizes, version to extract
        fields = pack("<BBIIHH", 2, 0, following, offset, date, 0)
        fields += pack("<HIIBB", crc16(data), len(data), len(data), 1, 0)
        # Deleted, structure, comment, name, length of the variable part, time zone (unknown)
        fields += pack("<BBIH13sHB", 0, 0, 0, 0, name, 0, 127)
        return tag + fields + pack("<H", crc16(tag + fields + zeros(2)))

    # Offset of the first entry and its opposite, version, type, no comment, generations
    header = text.ljust(20, b"\0") + tag + pack("<IiBBBIHB", 42, -42, 2, 0, 1, 0, 0, 3)
    # A marker precedes the data
    data = b"@)#(\0" + TEXT
    first = entry(98 + len(data), 98 + 5, DOS_DATE >> 16, NAME, TEXT)
    return header + first + data + entry(0, 0, 0, b"", b"")


@fixture("archive/zoo_1.zoo", opens=tested)
def zoo_2() -> bytes:
    """A stored file, after the text that zoo 2.10 writes."""
    return zoo(b"ZOO 2.10 Archive.\x1a")


@fixture("archive/zoo_2.zoo", opens=tested)
def zoo_with_text() -> bytes:
    """A stored file, after another text, which the format leaves free."""
    return zoo(b"Fixture\x1a")


@fixture(
    "archive/zpaq_1.zpaq",
    opens=python(
        "import zpaq; print(zpaq.decompress(open(path, 'rb').read()))", "zpaq", output="Hello"
    ),
)
def zpaq() -> bytes:
    """A stored file, after the optional tag that helps to find an archive in other data."""
    return bytes.fromhex("376b5374a03183d38cb228b0d3") + zpaq_without_tag()


@fixture("archive/zpaq_2.zpaq", opens=command("zpaq", "extract", "{}", "-test"))
def zpaq_without_tag() -> bytes:
    """A stored file."""
    # Version, type, size of the program, sizes of its arrays, no component, end of both lists
    header = b"zPQ" + pack("<BBH7x", 2, 1, 7)
    # Segment with a name and an empty comment, data that need no program, end of the data, hash
    data = b"\0" + TEXT
    segment = b"\1" + NAME + b"\0\0\0" + pack(">I", len(data)) + data + zeros(4)
    return header + segment + b"\xfd" + sha1(TEXT) + b"\xff"
