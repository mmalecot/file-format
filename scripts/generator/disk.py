"""Disk images and file systems."""

import bz2
import hmac
from base64 import b64encode
from collections.abc import Callable
from functools import partial, reduce
from hashlib import md5, pbkdf2_hmac, sha1
from itertools import batched
from operator import xor
from pathlib import Path
from shutil import copy
from struct import unpack
from tempfile import TemporaryDirectory
from zlib import adler32, crc32

from archive import NAME, SIZE
from ciphers import aes_encrypt
from compressed import TEXT
from containers import (
    CREATOR,
    DATE,
    XML,
    align,
    bits,
    guid,
    pack,
    reflected_crc,
    xz_stream,
    zeros,
    zlib_stream,
)
from readers import command, every, exported, python, seven_zip
from registry import Reader, fixture

# Identifier written where a format asks for a random one
IDENTIFIER = f"{CREATOR} disk".encode()


def tested(kind: str) -> Reader:
    """Returns a reader that tests an image with 7-Zip as the given kind, checksums included."""
    return command("7z", "t", f"-t{kind}", "{}", output="Everything is Ok")


@fixture("disk/iso9660.iso", opens=seven_zip("A.TXT"))
def iso9660() -> bytes:
    """A volume with one text file. The format reserves the first 32 KB for the system."""
    sector = 2048

    def both(value: int, size: str = "I") -> bytes:
        """Returns a number in little-endian and then big-endian order."""
        return pack(f"<{size}", value) + pack(f">{size}", value)

    def record(name: bytes, start: int, size: int, flags: int) -> bytes:
        """Returns a directory record, dated 2026-01-01."""
        data = b"\0" + both(start) + both(size) + bytes([126, 1, 1, 0, 0, 0, 0, flags, 0, 0])
        data = align(data + both(1, "H") + bytes([len(name)]) + name + b"\0", 2, b"")
        data += b"\0" * ((len(data) + 1) % 2)
        return bytes([len(data) + 1]) + data

    root = record(b"\0", 20, sector, 2)
    # Type, identifier, version, names of the system and of the volume, number of sectors
    volume = b"\1CD001\1\0" + b" " * 32 + b"FIXTURE".ljust(32) + zeros(8) + both(22) + zeros(32)
    # Volumes in the set, sector size, size and locations of the path tables, root directory
    volume += both(1, "H") * 2 + both(sector, "H") + both(10) + pack("<II", 18, 0)
    volume += pack(">II", 19, 0) + root + b" " * (4 * 128 + 3 * 37)
    volume += (b"0" * 16 + b"\0") * 4 + b"\1"
    path_tables = [b"\1\0" + pack(f"{order}IH", 20, 1) + zeros(2) for order in "<>"]
    directory = root + record(b"\1", 20, sector, 2) + record(b"A.TXT;1", 21, 6, 0)
    sectors = [volume, b"\xffCD001\1", *path_tables, directory, b"Hello\n"]
    return zeros(16 * sector) + b"".join(align(data, sector) for data in sectors)


@fixture(
    "disk/virtualbox_virtual_disk_image.vdi", opens=command("qemu-img", "check", "-f", "vdi", "{}")
)
def virtualbox_virtual_disk_image() -> bytes:
    """A dynamic disk of 1 MB without any allocated block."""
    size = 1 << 20
    # Free text, signature, version, size of the header, type (dynamic), flags and description
    header = f"<<< {CREATOR} disk image >>>\n".encode().ljust(64, b"\0")
    header += pack("<IIIII", 0xBEDA107F, 0x10001, 400, 1, 0) + zeros(256)
    # Offsets of the block map and of the data, unused geometry, sizes of the sectors and the disk
    header += pack("<IIIIIIIQ", 512, 1024, 0, 0, 0, 512, 0, size)
    # Size and extra size of the blocks, their number, those allocated, identifiers
    header += pack("<IIII", size, 0, 1, 0) + IDENTIFIER * 2
    return align(header, 512) + align(b"\xff" * 4, 512)


@fixture("disk/microsoft_virtual_hard_disk.vhd", opens=tested("vhd"))
def microsoft_virtual_hard_disk() -> bytes:
    """A dynamic disk of 2 MB without any allocated block."""
    size = block = 2 << 20

    def with_checksum(data: bytes, offset: int) -> bytes:
        return data[:offset] + pack(">I", ~sum(data) & 0xFFFFFFFF) + data[offset + 4 :]

    # Features, version, offset of the dynamic header, seconds since 2000, creator and system
    footer = b"conectix" + pack(">IIQI", 2, 0x10000, 512, DATE - 946_684_800)
    footer += b"file" + pack(">I", 0x10000) + b"Wi2k"
    # Original and current sizes, cylinders, heads, sectors, type (dynamic), checksum, identifier
    footer += pack(">QQHBBII", size, size, 60, 4, 17, 3, 0) + IDENTIFIER
    footer = with_checksum(align(footer, 512), 64)
    # Next structure (none), offset of the block table, version, number and size of the blocks
    header = b"cxsparse" + b"\xff" * 8 + pack(">QIIII", 1536, 0x10000, 1, block, 0)
    header = with_checksum(align(header, 1024), 36)
    return footer + header + b"\xff" * 512 + footer


@fixture(
    "disk/microsoft_virtual_hard_disk2.vhdx",
    opens=command("qemu-img", "check", "-f", "vhdx", "{}", output="No errors"),
)
def microsoft_virtual_hard_disk_2() -> bytes:
    """A dynamic disk of 1 MB without any allocated block.

    The format reserves 1 MB for its headers, and as much at least for the table of the blocks and
    for the metadata. Only its log can be empty.
    """
    megabyte = 1 << 20

    def with_checksum(data: bytes) -> bytes:
        """Fills the CRC-32C that follows the signature."""
        value = reflected_crc(data, 0x82F63B78, 0xFFFFFFFF)
        return data[:4] + pack("<I", value ^ 0xFFFFFFFF) + data[8:]

    def header(sequence: int) -> bytes:
        """Returns a header, the current one being that of the highest sequence number."""
        data = b"head" + pack("<IQ", 0, sequence) + IDENTIFIER * 2
        # No identifier of the log, which is empty, versions, size and position of the log
        data += zeros(16) + pack("<HHIQ", 0, 1, 0, megabyte)
        return with_checksum(align(data, 4096))

    regions = b"regi" + pack("<III", 0, 2, 0)
    # Table of the blocks and metadata: identifier, position, size, required
    regions += guid("2dc27766-f623-4200-9d64-115e9bfd4a08")
    regions += pack("<QII", megabyte, megabyte, 1)
    regions += guid("8b7ca206-4790-4b9a-b8fe-575f050f886e")
    regions += pack("<QII", 2 * megabyte, megabyte, 1)
    regions = with_checksum(align(regions, 1 << 16))

    items = {
        # Size of the blocks, no flag
        "caa16737-fa36-4d43-b3b6-33f0aa44e76b": (pack("<II", megabyte, 0), 4),
        # Size of the disk
        "2fa54224-cd1b-4876-b211-5dbed83bf4b8": (pack("<Q", megabyte), 6),
        # Identifier
        "beca12ab-b2e6-4523-93ef-c309e000c746": (IDENTIFIER, 6),
        # Logical and physical sizes of the sectors
        "8141bf1d-a96f-4709-ba47-f233a8faab5f": (pack("<I", 512), 6),
        "cda348c7-445d-4471-9cc9-e9885251c556": (pack("<I", 512), 6),
    }
    table, values = b"metadata" + pack("<HH", 0, len(items)) + zeros(20), b""
    for identifier, (value, flags) in items.items():
        # Position, size, flags (about the disk, required)
        table += guid(identifier) + pack("<IIII", (1 << 16) + len(values), len(value), flags, 0)
        values += value

    headers = [b"vhdxfile" + CREATOR.encode("utf-16-le"), header(1), header(2), regions, regions]
    start = align(b"".join(align(data, 1 << 16) for data in headers), megabyte)
    # The table of the blocks is empty
    return start + zeros(megabyte) + align(align(table, 1 << 16) + values, megabyte)


@fixture("disk/qemu_copy_on_write.qcow2", opens=command("qemu-img", "check", "-f", "qcow2", "{}"))
def qemu_copy_on_write() -> bytes:
    """A disk of 1 MB without any allocated cluster, in version 3 of the format."""
    size, cluster = 1 << 20, 512
    # Version, no parent, logarithm of the size of the clusters, size, no encryption
    header = b"QFI\xfb" + pack(">IQIIQI", 3, 0, 0, 9, size, 0)
    # Size and position of the table of the clusters, that of the uses and its size, no snapshot
    header += pack(">IQQIIQ", size // cluster // 64, 3 * cluster, cluster, 1, 0, 0)
    # No feature, logarithm of the size of the numbers of uses, size of the header, no extension
    header += pack(">QQQIIQ", 0, 0, 0, 4, 104, 0)
    # Each of the four clusters is used once
    clusters = [header, pack(">Q", 2 * cluster), pack(">HHHH", 1, 1, 1, 1), zeros(cluster)]
    return b"".join(align(data, cluster) for data in clusters)


def disk_descriptor(kind: str, extent: str) -> bytes:
    """Returns the text that describes a disk of 1 MB, whose sectors are in a single extent."""
    return f"""\
# Disk DescriptorFile
version=1
CID=fffffffe
parentCID=ffffffff
createType="{kind}"

# Extent description
RW 2048 {extent}

# The Disk Data Base
#DDB

ddb.virtualHWVersion = "4"
ddb.geometry.cylinders = "2"
ddb.geometry.heads = "16"
ddb.geometry.sectors = "63"
ddb.adapterType = "ide"
""".encode()


checked = command("qemu-img", "check", "-f", "vmdk", "{}")


@fixture("disk/virtual_machine_disk_1.vmdk", opens=checked)
def virtual_machine_disk() -> bytes:
    """A disk of 1 MB without any allocated grain.

    Its metadata ends with a "padding to grain align", and the number of sectors of a grain "must be
    a power of 2 and must be greater than 8 (4KB)", as the specification of VMware says.
    """
    capacity, grain = 2048, 16
    descriptor = disk_descriptor("monolithicSparse", 'SPARSE "virtual_machine_disk_1.vmdk"')
    # Version, flags (the ends of lines are checked), numbers of sectors of the disk and of a grain
    header = b"KDMV" + pack("<IIQQ", 1, 1, capacity, grain)
    # Position and size of the descriptor, entries in a table, positions of the copy (none) and of
    # the directory of the tables, sectors before the data, clean, ends of lines, no compression
    header += pack("<QQIQQQ", 1, 1, 512, 0, 2, grain) + b"\0\n \r\n" + pack("<H", 0)
    sectors = b"".join(align(data, 512) for data in (header, descriptor))
    # The directory gives the position of the only table, which is empty
    return align(sectors + pack("<I", 3), 512 * grain)


def with_sectors(path: Path) -> None:
    """Opens the description of a disk next to the file of its sectors, which is made on purpose."""
    with TemporaryDirectory() as directory:
        Path(directory, f"{path.stem}-flat.vmdk").write_bytes(zeros(1 << 20))
        every(checked, tested("vmdk"))(Path(copy(path, directory)))


@fixture("disk/virtual_machine_disk_2.vmdk", opens=with_sectors)
def virtual_machine_disk_descriptor() -> bytes:
    """The description of a disk of 1 MB, whose sectors are alone in another file."""
    return disk_descriptor("monolithicFlat", 'FLAT "virtual_machine_disk_2-flat.vmdk" 0')


# Only sector of the disks that are kept as evidence
SECTOR = align(b"Hello\n", 512)

# Reads such a disk with the library of the author of its specification, and checks its digest
evidence = python(
    "import hashlib, pyewf; disk = pyewf.handle(); disk.open([path]);"
    "data = disk.read_buffer(disk.get_media_size());"
    "assert hashlib.md5(data).hexdigest() == disk.get_hash_value('MD5');"
    "print(disk.get_header_value('description'), len(data), data[:6])",
    "libewf-python",
    output="Fixture 512 b'Hello\\n'",
)


def with_adler32(data: bytes) -> bytes:
    """Returns data followed by their Adler-32 checksum."""
    return data + pack("<I", adler32(data))


def evidence_values(names: str, **values: str | int) -> str:
    """Returns the values that describe an evidence, after the names of all those that exist."""
    rows = names.split(), [str(values.get(name, "")) for name in names.split()]
    # Number of objects, name of the only one, its two rows, end
    return "\n".join(["1", "main", *map("\t".join, rows), "", ""])


@fixture("disk/expert_witness_compression_format_1.e01", opens=evidence)
def expert_witness_compression_format() -> bytes:
    """A disk of one sector that is not compressed, in the layout of FTK Imager.

    The format gives 1,052 bytes to the description of the disk, which comes twice.
    """
    # Signature, start of the fields, rank of the file, end of the fields
    image = b"EVF\t\r\n\xff\0" + pack("<BHH", 1, 1, 0)

    def section(kind: bytes, data: bytes = b"") -> None:
        """Adds a section, which starts with its name, the position of the next one and its size."""
        nonlocal image
        size = 76 + len(data)
        # The last section is its own next one
        following = len(image) + (0 if kind == b"done" else size)
        image += with_adler32(pack("<16sQQ40x", kind, following, size)) + data

    date = "2026 1 1 0 0 0"
    # Case, number, description, examiner, notes, version, system, dates, password, no compression
    values = evidence_values("c n a e t av ov m u p r", a="Fixture", m=date, u=date, p=0, r="n")
    header = zlib_stream(values.encode())
    # Kind (fixed), number of chunks, sectors in a full one, size and number of the sectors
    volume = pack("<B3xIIIQ", 1, 1, 64, 512, 1)
    # Flags (image), no compression, sectors that a read error makes null, identifier
    volume += pack("<12xB15xB3xI4x16s", 1, 0, 64, IDENTIFIER)
    volume = with_adler32(volume.ljust(1048, b"\0"))
    section(b"header", header)
    section(b"header", header)
    section(b"volume", volume)
    section(b"sectors", with_adler32(SECTOR))
    # Number of chunks, base of their positions, then those positions
    table = with_adler32(pack("<I4xQ4x", 1, 0))
    table += with_adler32(pack("<I", image.index(SECTOR)))
    section(b"table", table)
    section(b"table2", table)
    section(b"data", volume)
    section(b"hash", with_adler32(md5(SECTOR).digest() + zeros(16)))
    section(b"done")
    return image


@fixture("disk/expert_witness_compression_format_2.ex01", opens=evidence)
def expert_witness_compression_format_2() -> bytes:
    """A disk of one sector that is not compressed, in the format of EnCase 7."""
    # Signature, version, compression (zlib), rank of the file, identifier
    image = b"EVF2\r\n\x81\0" + pack("<BBHI", 2, 1, 1, 1) + IDENTIFIER
    previous = 0

    def section(kind: int, data: bytes = b"", padding: int = 0) -> None:
        """Adds a section, which ends with its kind, the position of the previous end and a hash."""
        nonlocal image, previous
        padding += -len(data) % 16
        data = align(data, 16)
        image += data
        position = len(image)
        # Kind, flags (hash), previous section, sizes of the data, of this end and of the padding
        end = pack("<IIQQII", kind, 1, previous, len(data), 64, padding) + md5(data).digest()
        image += with_adler32(end + zeros(12))
        previous = position

    def values(names: str, **others: str | int) -> bytes:
        return zlib_stream(f"\ufeff{evidence_values(names, **others)}".encode("utf-16-le"))

    # Number of sectors, kind of the disk (fixed), size of the sectors
    section(1, values("sn md lb ts hs dc dt pid rs ls bp ph", ts=1, dt="f", bp=512))
    # Name, dates, number of chunks, sectors in a full one, sectors that a read error makes null
    case = {"nm": "Fixture", "tt": DATE, "at": DATE, "tb": 1, "sb": 64, "gr": 64}
    section(2, values("nm cn en ex nt av os tt at tb cp sb gr wb", **case))
    sector = with_adler32(SECTOR)
    section(3, sector)
    # First chunk, number of chunks, then position, size and flags (with a checksum) of each one
    table = align(with_adler32(pack("<QI4x", 0, 1)), 16)
    table += with_adler32(pack("<QII", image.index(sector), len(sector), 2))
    # The 12 null bytes before the position count as padding too
    section(4, table, 12)
    section(8, with_adler32(md5(SECTOR).digest()))
    section(9, with_adler32(sha1(SECTOR).digest()))
    section(15)
    return image


def with_null_sum(data: bytes, position: int) -> bytes:
    """Returns data whose 32-bit numbers have a null sum, thanks to the one at a position."""
    total = sum(unpack(f">{len(data) // 4}I", data))
    return data[:position] + pack(">I", -total & 0xFFFFFFFF) + data[position + 4 :]


@fixture(
    "disk/amiga_disk_file.adf",
    opens=command(
        *("uvx", "--from", "amitools", "xdftool", "{}", "type", "hello.txt"), output="Hello"
    ),
)
def amiga_disk_file() -> bytes:
    """A floppy disk that can not start an Amiga, with a text file.

    The format is a copy of all the sectors: "The length of .ADF files for a DD disk is therefore
    512*11*2*80 = 901120 bytes", as its description by Laurent Clévy says.
    """
    count, root = 1760, 880
    days = DATE // 86400 - 2922  # Since 1978-01-01

    def block(fields: dict[int, int | bytes], check: int = 20) -> bytes:
        """Returns a block made of fields at given positions, whose sum is null."""
        data = bytearray(512)
        for position, value in fields.items():
            content = pack(">i", value) if isinstance(value, int) else value
            data[position : position + len(content)] = content
        return with_null_sum(bytes(data), check)

    name = b"hello.txt"
    # The place of a file in the directory comes from its name
    place = len(name)
    for letter in name.upper():
        place = (place * 13 + letter) % 2048
    # Kind, size of the directory, file, state and position of the map, date, name of the disk,
    # dates of the disk, kind of header (root)
    directory = {0: 2, 12: 72, 24 + 4 * (place % 72): root + 2, 312: -1, 316: root + 1, 420: days}
    directory |= {432: b"\7Fixture", 472: days, 484: days, 508: 1}
    # Kind, position, number and position of the blocks, size, date, name, directory, kind (file)
    file = {0: 2, 4: root + 2, 8: 1, 16: root + 3, 308: root + 3, 324: 6, 420: days}
    file |= {432: bytes([len(name)]) + name, 500: root, 508: -3}
    # Kind, position of the file, rank, size
    content = {0: 8, 4: root + 2, 8: 1, 12: 6, 24: b"Hello\n"}
    # A bit is set for each free block after the first two
    free = (1 << count - 2) - 1 ^ 0b1111 << root - 2
    states = pack(">55I", *unpack("<55I", free.to_bytes(220, "little")))

    blocks = block(directory), block({4: states}, 0), block(file), block(content)
    # File system, no sum since nothing starts, position of the directory
    disk = align(b"DOS\0" + pack(">II", 0, root), 512 * root) + b"".join(blocks)
    return disk.ljust(512 * count, b"\0")


@fixture(
    "disk/unsorted_block_images.ubi",
    opens=python(
        "from ubireader.ubi import ubi; from ubireader.ubi_io import ubi_file;"
        "memory = ubi(ubi_file(path, 512)); (name, volume), = memory.images[0].volumes.items();"
        "block, = volume.get_blocks(memory.blocks).values();"
        "print(name, *volume.reader(memory), block.data_crc == block.vid_hdr.data_crc)",
        "ubi_reader",
        output="hello b'Hello\\n' True",
    ),
)
def unsorted_block_images() -> bytes:
    """A volume that holds a text, in a flash memory whose blocks are of 512 bytes."""
    dynamic, static = 1, 2

    def with_crc(data: bytes) -> bytes:
        """Returns data followed by their CRC-32, without its final inversion."""
        return data + pack(">I", crc32(data) ^ 0xFFFFFFFF)

    def block(volume: int, rank: int, kind: int, compatibility: int, data: bytes) -> bytes:
        """Returns a block, which ends with the bytes of an erased memory."""
        # Version, number of erasures, positions of the second header and of the data, identifier
        first = with_crc(b"UBI#" + pack(">B3xQIII32x", 1, 0, 64, 128, 1))
        # Version, kind, not a copy, compatibility, volume, rank in this volume
        second = b"UBI!" + pack(">BBBBII4x", 1, kind, 0, compatibility, volume, rank)
        # Only a static volume gives the size and the check of its data, with its number of blocks
        size, count, check = 0, 0, 0
        if kind == static:
            size, count, check = len(data), 1, crc32(data) ^ 0xFFFFFFFF
        # These three numbers, unused bytes, sequence number
        second += pack(">IIII4xQ12x", size, count, 0, check, 0)
        return (first + with_crc(second) + data).ljust(512, b"\xff")

    # Blocks, alignment, unused bytes, kind, complete, name, flags
    table = with_crc(pack(">IIIBBH128sB23x", 1, 1, 0, static, 0, 5, b"hello", 0))
    # A block has room for a second volume, which does not exist
    table += with_crc(zeros(168))
    # The table has two copies, which are a volume that every program must know
    tables = [block(0x7FFFEFFF, rank, dynamic, 5, table) for rank in range(2)]
    return b"".join(tables) + block(0, 0, static, 0, b"Hello\n")


@fixture(
    "disk/ubi_file_system.ubifs",
    opens=exported(
        *("uvx", "--from", "ubi_reader", "ubireader_extract_files"),
        *("-o", "{directory}/files", "{}"),
        output="files/hello.txt",
        text="Hello\n",
    ),
)
def ubi_file_system() -> bytes:
    """A volume for a flash memory whose pages are of 512 bytes.

    The format needs 11 blocks of 15 KB at least: one for the superblock, two for the master node,
    two for the log, two for the properties of the blocks, one for the orphans, then one for the
    files, one for the garbage collector and one for the index.
    """
    size, page, number = 15 << 10, 512, 64
    # Every node has a higher rank than the previous ones, and than the creation of the files
    rank = creation = 1

    def node(kind: int, data: bytes) -> bytes:
        """Returns a node: signature, CRC-32 without its final inversion, rank, size, kind, data."""
        nonlocal rank
        rank += 1
        content = pack("<QIB3x", rank, 24 + len(data), kind) + data
        return pack("<II", 0x06101831, crc32(content) ^ 0xFFFFFFFF) + content

    def block(*nodes: bytes) -> bytes:
        """Returns a block of nodes, where another one fills the page and the rest is erased."""
        data = b"".join(align(content, 8, b"\xce") for content in nodes)
        if rest := -len(data) % page:
            data = align(data + node(5, pack("<I", rest - 28)), page)
        return data.ljust(size, b"\xff")

    def file(number: int, mode: int, links: int, length: int) -> bytes:
        """Returns the description of a file."""
        # Key, rank of the creation, size, dates (seconds, then nanoseconds)
        data = pack("<I12xQQQQQ12x", number, creation, length, DATE, DATE, DATE)
        # Links, owner, group, mode, then no attribute and no compression
        return node(0, data + pack("<IIII52x", links, 0, 0, mode))

    # The place of a file in the directory comes from its name
    place = 0
    for letter in NAME:
        place = (place + (letter << 4) + (letter >> 4)) * 11
    # Directory, kind of the key and place, number and kind of the file, length of the name
    entry = pack("<II8xQxBH4x", 1, 2 << 29 | place & 0x1FFFFFFF, number, 0, len(NAME))
    entry = node(2, entry + NAME + b"\0")
    # The size of a directory is that of its description and of its entries
    root = file(1, 0o40755, 2, 160 + len(align(entry, 8)))
    # File, kind of the key and rank of this part, size, no compression
    text = node(1, pack("<II8xII", number, 1 << 29, SIZE, 0) + TEXT)
    nodes = root, entry, file(number, 0o100644, 1, SIZE), text
    branches, used = b"", 0
    for content in nodes:
        # Block, position and size of the node, its key
        branches += pack("<III", 8, used, len(content)) + content[24:32]
        used += len(align(content, 8))
    # Number of branches, level
    index = node(9, pack("<HH", len(nodes), 0) + branches)
    indexed = len(align(index, 8))
    erased = b"\xff" * size
    files = [block(*nodes), erased, block(index)]

    def properties(kind: int, *fields: tuple[int, int]) -> bytes:
        """Returns a node of the tree of the properties, after its CRC-16."""
        data = bits((kind, 4), *fields, order="little")
        return pack("<H", reflected_crc(data, 0xA001, 0xFFFF)) + data

    # Free bytes, lost ones and kind (index) of the last three blocks, then of a missing one
    free = size - page
    usage = (free, page - used, 0), (size, 0, 0), (free, page - indexed, 1), (size, 0, 0)
    leaf = properties(
        0, *((unused >> 3 | lost >> 3 << 11 | kind << 22, 23) for unused, lost, kind in usage)
    )
    # Block and position of the only leaf, then of three missing ones
    tree = leaf + properties(1, (0, 16), *[(2, 16)] * 3)
    # Free bytes and lost ones of the two blocks of this tree, which ends with these 10 bytes
    table = properties(2, (free, 14), (page - len(tree) - 10, 14), (size, 14), (0, 14))

    # Highest number of a file, commit, flags (no orphan), start of the log
    master = pack("<QQII", number, 0, 2, 3)
    # Block, position and size of the index, block of the garbage collector, end of the index
    master += pack("<6I", 10, 0, len(index), 9, 10, page)
    # Bytes of the index, free ones, lost ones, those of the files
    master += pack("<4Q", indexed, 2 * free + size, 2 * page - used - indexed, used)
    # Bytes that are too few for a node, then for the largest one, which fills nine pages
    master += pack("<QQ", 0, 2 * 9 * page)
    # Blocks and positions of the root of the tree, of its end and of its table, then of a list that
    # only the large volumes have
    master += pack("<8I", 5, len(leaf), 5, page, 5, len(tree), 0, 0)
    # First block to look at, numbers of the empty blocks, of those of the index and of all of them
    master += pack("<4I", 8, 1, 1, 11)
    masters = [block(node(7, master.ljust(488, b"\0"))) for _ in range(2)]

    # Flags, sizes of the pages and of the blocks, their number now and at most, size of the journal
    header = pack("<4x5IQ", 0, page, size, 11, 24, 3 * size)
    # Blocks for the log, the tree and the orphans, journals, branches of a node, blocks in the list
    # that is missing here, version
    header += pack("<7I", 2, 2, 1, 1, 8, 256, 4)
    # No compression, no reserved space, nanoseconds in the unit of time, identifier
    header += pack("<20xI", 1_000_000_000) + IDENTIFIER
    blocks = [block(node(6, header.ljust(4072, b"\0"))), *masters, block(node(10, zeros(8)))]
    blocks += [erased, (tree + table).ljust(size, b"\xff"), erased, erased, *files]
    return b"".join(blocks)


def journalling_flash_file_system_2(order: str) -> bytes:
    """A text file, with the numbers in the given order."""

    def check(data: bytes) -> bytes:
        """Returns a CRC-32 without its inversions."""
        return pack(f"{order}I", crc32(data, 0xFFFFFFFF) ^ 0xFFFFFFFF)

    def start(kind: int, size: int) -> bytes:
        """Returns the start of a node, `size` being that of its rest."""
        # Signature, kind, size
        data = pack(f"{order}HHI", 0x1985, kind, 12 + size)
        return data + check(data)

    entry = start(0xE001, 28 + len(NAME))
    # Directory (the root), version, number, date, size of the name, kind (regular file)
    entry += pack(f"{order}IIIIBB2x", 1, 0, 2, DATE, len(NAME), 8)
    entry += check(entry) + check(NAME) + NAME
    file = start(0xE002, 56 + SIZE)
    # Number, version, mode, owner, group, size, dates
    file += pack(f"{order}IIIHHIIII", 2, 1, 0o100644, 0, 0, SIZE, DATE, DATE, DATE)
    # Position of this part, stored and original sizes, compression (none), wanted one, flags
    file += pack(f"{order}IIIBBH", 0, SIZE, SIZE, 0, 0, 0)
    file += check(TEXT) + check(file) + TEXT
    # The first node, which has nothing else, tells that the block was erased
    nodes = start(0x2003, 0), entry, file
    return b"".join(align(node, 4, b"\xff") for node in nodes)


for index, order in enumerate("<>", 1):
    fixture(
        f"disk/journalling_flash_file_system2_{index}.jffs2",
        opens=python(
            f"from jefferson import jffs2; jffs2.set_endianness({order!r});"
            f"files, entries = jffs2.scan_fs(open(path, 'rb').read(), {order!r}).values();"
            "((number, entry),) = entries.items(); (file,) = files[number];"
            "checks = entry.node_crc_match, entry.name_crc_match, file.node_crc_match;"
            "print(entry.name, file.data, all(checks) and file.data_crc_match)",
            "jefferson==0.4.8",
            output="b'hello.txt' b'Hello\\n' True",
        ),
    )(partial(journalling_flash_file_system_2, order))


def unpacked(system: str, extractor: str) -> Reader:
    """Returns a reader that extracts a file system with a class of unblob, then reads its text."""
    return python(
        f"from pathlib import Path; from unblob.handlers.filesystem.{system} import {extractor};"
        f"{extractor}().extract(Path(path), Path()); print(Path('hello.txt').read_bytes())",
        "unblob==26.11.26",
        output="b'Hello\\n'",
    )


def yet_another_flash_file_system(order: str) -> bytes:
    """A text file, in version 2 of the format, with the numbers in the given order.

    Its pages are the smallest ones: 1 KB, followed by the 32 spare bytes that describe them.
    """

    def page(data: bytes, file: int, rank: int, size: int) -> bytes:
        """Returns a page of a file, then its description, which ends with an error correction."""
        # Rank of the block, file, rank and size of the page
        tags = pack(f"{order}IIII", 0x1000, file, rank, size)
        # Parities of six halves of the bits, for all the bytes
        total, halves = reduce(xor, tags), (0x55, 0xAA, 0x33, 0xCC, 0x0F, 0xF0)
        code = bits(*(((total & half).bit_count() % 2, 1) for half in halves), order="little")
        # Exclusive or of the ranks of the odd bytes, then of their opposites
        odd = [place for place, byte in enumerate(tags) if byte.bit_count() % 2]
        code += pack(f"{order}3xi", reduce(xor, odd, 0))
        code += pack(f"{order}i", reduce(xor, (~place for place in odd), 0))
        return data.ljust(1024, b"\xff") + (tags + code).ljust(32, b"\xff")

    def header(kind: int, file: int, name: bytes, mode: int, size: int) -> bytes:
        """Returns the page that describes a file of the root directory, or this directory."""
        # Kind, directory, unused check, name
        data = pack(f"{order}IIH256s", kind, 1, 0xFFFF, name) + b"\xff\xff"
        # Mode, owner, group, dates, size, no target of a link, device
        data += pack(f"{order}6Iii160xI", mode, 0, 0, DATE, DATE, DATE, size, -1, 0)
        return page(data, file, 0, 0xFFFF)

    # The root directory is optional, but unblob finds the size of the pages thanks to it
    root, file = header(3, 1, b"", 0o40755, -1), header(1, 257, NAME, 0o100644, SIZE)
    return root + file + page(TEXT, 257, 1, SIZE)


for index, order in enumerate("<>", 1):
    fixture(
        f"disk/yet_another_flash_file_system_{index}.yaffs2",
        opens=unpacked("yaffs", "YAFFSExtractor"),
    )(partial(yet_another_flash_file_system, order))


@fixture("disk/rom_file_system.romfs", opens=unpacked("romfs", "RomfsExtractor"))
def rom_file_system() -> bytes:
    """A volume, which must be padded to a multiple of 1 KB."""
    # Kinds of files, the last one with the bit of those that anyone can execute
    link, file, directory = 0, 2, 1 | 8

    def entry(following: int, kind: int, target: int, name: bytes, content: bytes = b"") -> bytes:
        """Returns a file, whose target is another one."""
        # Position of the next file and kind, position of the target, size, sum, name
        header = pack(">IIII", following | kind, target, len(content), 0) + align(name + b"\0", 16)
        return with_null_sum(header, 12) + align(content, 16)

    # The target of the root directory is its first file, which is itself
    files = entry(64, directory, 32, b".") + entry(96, link, 32, b"..")
    files += entry(0, file, 0, NAME, TEXT)
    # Signature, size, sum of the first 512 bytes, name
    header = b"-rom1fs-" + pack(">II", 32 + len(files), 0) + align(b"Fixture\0", 16)
    return align(with_null_sum(header + files, 12), 1024)


def cramfs(order: str) -> bytes:
    """A text file in a zlib stream, with the numbers in the given order.

    The size is a multiple of 4 KB because Linux only reads whole pages.
    """
    size, start = 4096, 76

    def entry(mode: int, length: int, name: bytes, position: int) -> bytes:
        """Returns the description of a file, whose name and position are aligned to 4 bytes."""
        # Mode, owner, size, group, then size of the name and position, divided by 4
        fields = (mode, 16), (0, 16), (length, 24), (0, 8), (len(name) // 4, 6), (position // 4, 26)
        return bits(*fields, order="little" if order == "<" else "big") + name

    name, stream = align(NAME, 4), zlib_stream(TEXT)
    position = start + 12 + len(name)
    files = entry(0o40755, 12 + len(name), b"", start) + entry(0o100644, SIZE, name, position)
    # Position of the end of the only block
    files += pack(f"{order}I", position + 4 + len(stream)) + stream

    def image(check: int) -> bytes:
        # Signature, size, flags (version 2, sorted directories), second signature
        header = pack(f"{order}III4x", 0x28CD3D45, size, 3) + b"Compressed ROMFS"
        # CRC-32, edition, numbers of blocks and files, name
        header += pack(f"{order}IIII16s", check, 0, 1, 2, b"Fixture")
        return align(header + files, size)

    return image(crc32(image(0)))


for index, order in enumerate("<>", 1):
    fixture(
        f"disk/cramfs_{index}.cramfs",
        opens=every(
            tested("cramfs"), command("7z", "e", "-so", "-tcramfs", "{}", output="Hello\n")
        ),
    )(partial(cramfs, order))


def extended(version: int) -> Reader:
    """Returns a reader that checks an extended file system, its version and its text file."""
    return every(
        command("e2fsck", "-fn", "{}"),
        command("debugfs", "-R", "cat hello.txt", "{}", output="Hello\n"),
        command("blkid", "-p", "-o", "value", "-s", "TYPE", "{}", output=f"ext{version}\n"),
    )


def extended_file_system(version: int) -> bytes:
    """Returns a volume with a text file, whose blocks are of 1 KB, for a version of the format.

    Only the third one has a journal here, and only the fourth one gives the blocks by ranges.
    """
    size, journaled, ranged = 1024, version == 3, version == 4

    def inode(mode: int, links: int, length: int, blocks: int, *places: int) -> bytes:
        """Returns the description of a file, with the places of its blocks."""
        # Mode, owner, size, dates of the last access and of the last changes, not deleted
        data = pack("<HHIIII4x", mode, 0, length, DATE, DATE, DATE)
        # Group, links, number of sectors, flags (ranges)
        data += pack("<HHII4x", 0, links, 2 * blocks, ranged << 19)
        if ranged:
            # Signature, number of ranges, limit, level, then first block, number of blocks, place
            data += pack("<HHHH4xIHHI", 0xF30A, 1, 4, 0, 0, blocks, 0, *places)
        else:
            data += pack(f"<{len(places)}I", *places)
        return data.ljust(128, b"\0")

    def entry(number: int, kind: int, name: bytes, length: int = 12) -> bytes:
        # Number of the file, size of this entry, length of the name, kind
        return (pack("<IHBB", number, length, len(name), kind) + name).ljust(length, b"\0")

    # The root directory is in the block 7 and the text in the block 8
    files = {2: inode(0o40755, 2, size, 1, 7), 11: inode(0o100644, 1, SIZE, 1, 8)}
    journal, tables = [], []
    if journaled:
        # It takes 1,024 blocks at least, and five others hold their places after the first twelve
        journal = list(range(14, 14 + 1024))
        tables = [journal[12:268], [11, 12, 13], *batched(journal[268:], 256)]
        places = *journal[:12], 9, 10
        files[8] = inode(0o100600, 1, 1024 * size, 1024 + len(tables), *places)
    count = 9 + len(tables) + len(journal)

    # Numbers of files and blocks, reserved blocks, free blocks and files, first block, sizes of
    # the blocks and of the fragments (1 KB)
    header = pack("<8I", 16, count, 0, 0, 5, 1, 0, 0)
    # Blocks, fragments and files in a group, dates of the last mount (none) and of the last change
    header += pack("<5I", 8 * size, 8 * size, 16, 0, DATE)
    # Mounts since the last check, no limit, signature, clean, goes on after an error, minor version
    header += pack("<HhHHHH", 0, -1, 0xEF53, 1, 1, 0)
    # Date of the last check, no interval, system (Linux), version, owner of the reserved blocks
    header += pack("<IIIII", DATE, 0, 0, 1, 0)
    # First file that is not reserved, size of its description, group of this copy
    header += pack("<IHH", 11, 128, 0)
    # Features that a program can ignore (journal), those that it must know (kinds of the files in
    # the directories, ranges), those that it must know to write (none), identifier, name
    header += pack("<III", journaled << 2, 1 << 1 | ranged << 6, 0)
    header += IDENTIFIER + b"Fixture".ljust(104, b"\0")
    if journaled:
        # Number of the journal, kind of its copy (places and size), date of creation, copy
        header += pack("<I25xB10xI", 8, 1, DATE) + files[8][40:100] + zeros(4) + files[8][4:8]
    # Places of the maps and of the files, free blocks and files, number of directories
    group = pack("<IIIHHH", 3, 4, 5, 0, 5, 1)
    # In these maps, a bit is set for each used block or file, and for those that do not exist
    maps = b"\xff" * size, b"\xff\7".ljust(size, b"\xff")
    inodes = b"".join(files.get(number, zeros(128)) for number in range(1, 17))
    directory = entry(2, 2, b".") + entry(2, 2, b"..") + entry(11, 1, NAME, size - 24)
    # Nothing comes before the superblock, and the files take two blocks
    blocks = [zeros(size), header, group, *maps, inodes, directory, TEXT]
    blocks += [pack(f"<{len(places)}I", *places) for places in tables]
    if journaled:
        # Signature, kind, rank, sizes of a block and of the journal, first block, next rank, empty,
        # no error, no feature, number of users
        blocks.append(pack(">9I28xI", 0xC03B3998, 4, 0, size, 1024, 1, 1, 0, 0, 1))
    return b"".join(align(block, size) for block in blocks).ljust(count * size, b"\0")


@fixture("disk/second_extended_file_system.ext2", opens=extended(2))
def second_extended_file_system() -> bytes:
    """A volume that has no journal."""
    return extended_file_system(2)


@fixture("disk/third_extended_file_system.ext3", opens=extended(3))
def third_extended_file_system() -> bytes:
    """A volume that has an empty journal, which takes almost all of it."""
    return extended_file_system(3)


@fixture("disk/fourth_extended_file_system.ext4", opens=extended(4))
def fourth_extended_file_system() -> bytes:
    """A volume that gives the blocks of the files by ranges, without a journal."""
    return extended_file_system(4)


def disk_image(kind: int, compressed: Callable[[bytes], bytes]) -> bytes:
    """Returns a volume for MS-DOS with a text file, compressed in a stream of the given kind."""
    # Jump, program, size of the sectors and clusters, sectors before the tables, tables
    volume = b"\xeb\x3c\x90" + CREATOR.encode()[:8] + pack("<HBHB", 512, 1, 1, 1)
    # Entries in the directory, sectors, support, sectors by table, geometry, hidden sectors
    volume += pack("<HHBHHHII", 16, 4, 0xF8, 1, 1, 1, 0, 0)
    # Drive, signature of the following fields, identifier, name, file system
    volume += pack("<BBBI", 0x80, 0, 0x29, 1) + b"FIXTURE    FAT12   "
    volume = align(volume, 510) + b"\x55\xaa"
    # The first two entries of the table are reserved, the third one ends the only file
    volume += align(b"\xf8\xff\xff\xff\x0f", 512)
    # Names, attributes, time, date (2026-01-01), first cluster and size of the volume and the file
    volume += b"FIXTURE    \x08" + zeros(10) + pack("<HHHI", 0, 0x5C21, 0, 0)
    volume += align(b"HELLO   TXT\x20" + zeros(10) + pack("<HHHI", 0, 0x5C21, 2, 6), 480)
    volume += align(b"Hello\n", 512)

    def checksum(data: bytes) -> bytes:
        """Returns a CRC-32 with its kind and its size."""
        return pack(">III", 2, 32, crc32(data)) + zeros(124)

    count, stream = len(volume) // 512, compressed(volume)
    # Version, first sector, number of sectors, position, buffers, rank, reserved fields
    blocks = b"mish" + pack(">IQQQII", 1, 0, count, 0, 520, 0) + zeros(24) + checksum(volume)
    # Kinds (compressed and end), comments, sectors, positions and sizes of the runs of blocks
    blocks += pack(">IIIQQQQ", 2, kind, 0, 0, count, 0, len(stream))
    blocks += pack(">IIQQQQ", 0xFFFFFFFF, 0, count, 0, len(stream), 0)
    entry = "".join(
        f"<key>{key}</key><{kind}>{value}</{kind}>"
        for key, kind, value in (
            ("Attributes", "string", "0x0050"),
            ("Data", "data", b64encode(blocks).decode()),
            ("ID", "string", "0"),
            ("Name", "string", "whole disk (unknown partition : 0)"),
        )
    )
    resources = (
        f'{XML}<plist version="1.0"><dict><key>resource-fork</key><dict><key>blkx</key>'
        f"<array><dict>{entry}</dict></array></dict></dict></plist>"
    ).encode()
    # Version, size, flags, position and size of the data, no resource, segments, identifier
    footer = b"koly" + pack(">IIIQQQQQII", 4, 512, 1, 0, 0, len(stream), 0, 0, 1, 1)
    footer += IDENTIFIER + checksum(stream)
    footer += pack(">QQ", len(stream), len(resources)) + zeros(120)
    # Sum of the sums of the blocks, kind (device), number of sectors
    footer += checksum(pack(">I", crc32(volume))) + pack(">IQ", 1, count) + zeros(12)
    return stream + resources + footer


opened = every(tested("dmg"), seven_zip("HELLO.TXT"))


@fixture("disk/apple_disk_image_1.dmg", opens=opened)
def apple_disk_image() -> bytes:
    """A volume in a zlib stream, which has no signature of its own."""
    return disk_image(0x80000005, zlib_stream)


@fixture("disk/apple_disk_image_2.dmg", opens=opened)
def apple_disk_image_with_xz() -> bytes:
    """The same volume in an XZ stream, so that the file starts like an XZ file."""
    return disk_image(0x80000008, xz_stream)


def decrypted(path: Path) -> None:
    """Decrypts an image, then opens it as the other ones."""
    with TemporaryDirectory() as directory:
        image = Path(directory, "image.dmg")
        python(
            f"""
from unittest.mock import Mock
from archivey_dmg.encrypted_image import EncryptedDmgSource, Unlocker, read_header
from archivey_dmg.udif import RangeSource
data = open(path, "rb").read()
source = RangeSource(lambda start, size: data[start : start + size], len(data))
header = read_header(source)
unlocker = Unlocker(source, header, Mock())
keys, verdict = unlocker.check(b"Fixture")
image = EncryptedDmgSource(source, header, keys, unlocker.ciphers)
open({str(image)!r}, "wb").write(image.read_exact(0, header.data_size))
""",
            *("archivey-dmg==0.7.0", "cryptography"),
        )(path)
        opened(image)


@fixture("disk/apple_disk_image_3.dmg", opens=decrypted)
def apple_disk_image_with_encryption() -> bytes:
    """The same volume, compressed with bzip2, in an image encrypted with the password `Fixture`."""

    def encrypted(key: bytes, vector: bytes, data: bytes) -> bytes:
        """Returns data encrypted with AES, each block being mixed with the previous one."""
        result = b""
        for at in range(0, len(data), 16):
            mixed = zip(data[at : at + 16], vector, strict=True)
            vector = aes_encrypt(key, bytes(a ^ b for a, b in mixed))
            result += vector
        return result

    image = disk_image(0x80000006, bz2.compress)
    size = 512
    # A real image draws its keys, its salt and its vector at random
    secret = sha1(IDENTIFIER).digest()
    key, vector, turns = secret[:16], secret[:8], 1000
    # Keys of the blocks and of their vectors, mark, padding
    keys = align(key + secret + b"CKIE\0", 16, b"\7")
    wrapping = pbkdf2_hmac("sha1", b"Fixture", secret, turns, 24)
    keys = encrypted(wrapping, align(vector, 16), keys)
    # Version, size of the vectors, mode (chained blocks), AES, size of its key, HMAC, size of its
    # key
    header = b"encrcdsa" + pack(">7I", 2, 16, 5, 0x80000001, 128, 91, 160)
    # Identifier, size of the blocks, size and position of the image, number of ways to open it
    header += IDENTIFIER + pack(">IQQI", size, len(image), 1024, 1)
    # Kind (password), position and size of the only way
    header += pack(">IQQ", 1, 96, 616)
    # PBKDF2 with HMAC-SHA1, turns, salt and vector after their sizes
    header += pack(">4I32sI32s", 103, 0, turns, len(secret), secret, len(vector), vector)
    # Size of the key, AES, padding of PKCS #7, mode (chained blocks), keys after their size
    header += pack(">5I", 192, 0x80000001, 7, 6, len(keys)) + keys
    data = b""
    for rank, at in enumerate(range(0, len(image), size)):
        vector = hmac.digest(secret, pack(">I", rank), "sha1")[:16]
        data += encrypted(key, vector, align(image[at : at + size], size))
    return align(header, 1024) + data
