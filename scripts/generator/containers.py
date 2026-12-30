"""Containers and checksums shared by the fixtures, written from their public specifications."""

import struct
import zlib
from collections.abc import Container
from dataclasses import dataclass

pack = struct.pack

# Date written where a format needs one: 2026-01-01 00:00:00 UTC, in seconds since 1970.
DATE = 1_767_225_600

# Name written where a format asks for the program that made the file.
CREATOR = "file-format"

XML = '<?xml version="1.0" encoding="UTF-8"?>\n'


def zeros(count: int) -> bytes:
    """Returns null bytes."""
    return bytes(count)


def align(data: bytes, size: int, filler: bytes = b"\0") -> bytes:
    """Returns data padded to a multiple of a size."""
    return data + filler * (-len(data) % size)


def crc(data: bytes, width: int, polynomial: int, initial: int = 0) -> int:
    """Returns a cyclic redundancy check that takes the most significant bits first."""
    top, mask, value = 1 << (width - 1), (1 << width) - 1, initial
    for byte in data:
        value ^= byte << (width - 8)
        for _ in range(8):
            value = ((value << 1) ^ polynomial if value & top else value << 1) & mask
    return value


def reflected_crc(data: bytes, polynomial: int, value: int = 0) -> int:
    """Returns a cyclic redundancy check that takes the least significant bits first."""
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = value >> 1 ^ (polynomial if value & 1 else 0)
    return value


def varint(value: int) -> bytes:
    """Returns a number by groups of 7 bits, from the least to the most significant ones."""
    data = b""
    while value > 0x7F:
        data += bytes([value & 0x7F | 0x80])
        value >>= 7
    return data + bytes([value])


def bits(*fields: tuple[int, int], order: str = "big", filler: int = 0) -> bytes:
    """Returns values on the given numbers of bits, with a filler up to the next byte.

    `order` tells whether the first bits of a byte are the most (`big`) or the least significant.
    """
    rest = -sum(width for _, width in fields) % 8
    data = size = 0
    for value, width in (*fields, (filler * ((1 << rest) - 1), rest)):
        data = data << width | value if order == "big" else data | value << size
        size += width
    return data.to_bytes(size // 8, order)


# Deflate and PNG


def deflate(data: bytes) -> bytes:
    """Returns a Deflate stream of one stored block, which depends on no compressor."""
    return b"\x01" + pack("<HH", len(data), len(data) ^ 0xFFFF) + data


def zlib_stream(data: bytes) -> bytes:
    """Returns a zlib stream of one stored block."""
    return b"\x78\x01" + deflate(data) + pack(">I", zlib.adler32(data))


def xz_stream(data: bytes) -> bytes:
    """Returns an XZ stream of one uncompressed chunk."""

    def checked(data: bytes) -> bytes:
        return data + pack("<I", zlib.crc32(data))

    # Checksum of the blocks (CRC-32)
    flags = b"\0\1"
    # Size of the header, one filter, LZMA2, size of its options, dictionary of 4 KB
    block = checked(pack("<BBBBB3x", 2, 0, 0x21, 1, 0))
    # Uncompressed chunk that resets the dictionary, end of the chunks
    block += pack(">BH", 1, len(data) - 1) + data + b"\0"
    # One block, its size without its padding, that of the data
    index = checked(align(b"\0\1" + varint(len(block) + 4) + varint(len(data)), 4))
    end = pack("<I", len(index) // 4 - 1) + flags
    footer = pack("<I", zlib.crc32(end)) + end + b"YZ"
    header = b"\xfd7zXZ\0" + checked(flags)
    return header + align(block, 4) + pack("<I", zlib.crc32(data)) + index + footer


def png_chunk(kind: bytes, data: bytes = b"") -> bytes:
    """Returns a PNG chunk."""
    return pack(">I", len(data)) + kind + data + pack(">I", zlib.crc32(kind + data))


def png(*before: bytes, after: bytes = b"") -> bytes:
    """Returns a PNG image of one gray pixel, with more chunks before or after its data."""
    header = png_chunk(b"IHDR", pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
    pixel = png_chunk(b"IDAT", zlib_stream(b"\0\0"))
    chunks = [header, *before, pixel, after, png_chunk(b"IEND")]
    return b"\x89PNG\r\n\x1a\n" + b"".join(chunks)


# ZIP and the formats based on it


def zip_file(entries: dict[str, bytes | str], deflated: Container[str] = ()) -> bytes:
    """Returns a ZIP archive of entries in the given order, stored unless listed as deflated."""
    body = directory = b""
    for path, content in entries.items():
        name = path.encode()
        data = content.encode() if isinstance(content, str) else content
        method, packed = (8, deflate(data)) if path in deflated else (0, data)
        # Version, flags, method, time, date (2026-01-01), CRC-32, sizes, length of the name
        header = pack("<HHHHH", 20, 0, method, 0, 0x5C21)
        header += pack("<IIIHH", zlib.crc32(data), len(packed), len(data), len(name), 0)
        attributes = pack("<HHHII", 0, 0, 0, 0, len(body))
        directory += b"PK\x01\x02" + pack("<H", 20) + header + attributes + name
        body += b"PK\x03\x04" + header + name + packed
    count = len(entries)
    end = pack("<HHHHIIH", 0, 0, count, count, len(directory), len(body), 0)
    return body + directory + b"PK\x05\x06" + end


def open_document(media_type: str, body: str, namespaces: str = "") -> bytes:
    """Returns an OpenDocument package with the given body, such as `<office:text>…`."""
    names = "urn:oasis:names:tc:opendocument:xmlns"
    content = (
        f'{XML}<office:document-content xmlns:office="{names}:office:1.0"'
        f' xmlns:text="{names}:text:1.0" xmlns:table="{names}:table:1.0"'
        f' xmlns:draw="{names}:drawing:1.0"{namespaces} office:version="1.3">'
        f"<office:body>{body}</office:body></office:document-content>"
    )
    manifest = (
        f'{XML}<manifest:manifest xmlns:manifest="{names}:manifest:1.0" manifest:version="1.3">'
        f'<manifest:file-entry manifest:full-path="/" manifest:media-type="{media_type}"/>'
        '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
        "</manifest:manifest>"
    )
    return zip_file(
        {"mimetype": media_type, "META-INF/manifest.xml": manifest, "content.xml": content}
    )


OPEN_XML = "http://schemas.openxmlformats.org"


def relationships(targets: dict[str, str]) -> str:
    """Returns the relationships of a package or of one of its parts.

    Types without a scheme are those of Office Open XML, such as `officeDocument`.
    """
    prefix = f"{OPEN_XML}/officeDocument/2006/relationships/"
    items = "".join(
        f'<Relationship Id="r{index}" Target="{target}"'
        f' Type="{kind if "://" in kind else prefix + kind}"/>'
        for index, (target, kind) in enumerate(targets.items(), 1)
    )
    schema = f"{OPEN_XML}/package/2006/relationships"
    return f'{XML}<Relationships xmlns="{schema}">{items}</Relationships>'


def open_package(parts: dict[str, tuple[str, str]], others: dict[str, bytes | str]) -> bytes:
    """Returns an Open Packaging Conventions package.

    `parts` gives the content type and the content of each part. `others` holds the entries that
    need no content type of their own, starting with the relationships `_rels/.rels`.
    """
    types = "".join(
        f'<Override PartName="/{path}" ContentType="{kind}"/>' for path, (kind, _) in parts.items()
    )
    rels = "application/vnd.openxmlformats-package.relationships+xml"
    content_types = (
        f'{XML}<Types xmlns="{OPEN_XML}/package/2006/content-types">'
        f'<Default Extension="rels" ContentType="{rels}"/>{types}</Types>'
    )
    entries = {path: content for path, (_, content) in parts.items()}
    return zip_file({"[Content_Types].xml": content_types, **others, **entries})


# Compound File Binary


@dataclass
class Entry:
    """A directory entry of a compound file."""

    name: str
    kind: int
    class_id: bytes = zeros(16)
    left: int = 0xFFFFFFFF
    right: int = 0xFFFFFFFF
    child: int = 0xFFFFFFFF
    start: int = 0
    size: int = 0

    def encode(self) -> bytes:
        name = (self.name + "\0").encode("utf-16-le") if self.kind else b""
        # Every node is black, which the specification allows for a simple binary tree
        links = pack("<HBBIII", len(name), self.kind, 1, self.left, self.right, self.child)
        location = pack("<IQ", self.start, self.size)
        return name.ljust(64, b"\0") + links + self.class_id + zeros(20) + location


def guid(text: str) -> bytes:
    """Returns the bytes of a GUID, whose first three fields are in little-endian order."""
    first, second, third, *others = text.split("-")
    ordered = [bytes.fromhex(field)[::-1] for field in (first, second, third)]
    return b"".join(ordered) + bytes.fromhex("".join(others))


def der(tag: int, *content: bytes) -> bytes:
    """Returns a value of ASN.1 with the Distinguished Encoding Rules."""
    data = b"".join(content)
    size = len(data).to_bytes((len(data).bit_length() + 7) // 8)
    if len(data) > 127:
        size = bytes([0x80 | len(size)]) + size
    return bytes([tag]) + size.rjust(1, b"\0") + data


type Storage = dict[str, "bytes | Storage"]


def compound_file(
    content: Storage, class_id: str = "00000000-0000-0000-0000-000000000000"
) -> bytes:
    """Returns a compound file, in which dictionaries are storages and bytes are streams."""
    free, end, table = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD
    entries = [Entry("Root Entry", 5, guid(class_id))]
    streams: list[tuple[Entry, bytes]] = []

    def link(indexes: list[int]) -> int:
        """Links sibling entries, which are sorted, as a balanced binary tree."""
        if not indexes:
            return free
        middle = len(indexes) // 2
        entries[indexes[middle]].left = link(indexes[:middle])
        entries[indexes[middle]].right = link(indexes[middle + 1 :])
        return indexes[middle]

    def add(parent: Entry, storage: Storage) -> None:
        indexes = []
        for name in sorted(storage, key=lambda name: (len(name), name.upper())):
            value = storage[name]
            entry = Entry(name, 1 if isinstance(value, dict) else 2)
            indexes.append(len(entries))
            entries.append(entry)
            if isinstance(value, dict):
                add(entry, value)
            else:
                entry.size = len(value)
                streams.append((entry, value))
        parent.child = link(indexes)

    add(entries[0], content)

    # Streams under 4,096 bytes share the mini stream, by blocks of 64 bytes
    mini, mini_table = b"", []
    for entry, data in streams:
        if len(data) < 4096:
            count = -(-len(data) // 64)
            entry.start = len(mini_table) if count else end
            mini_table += [*range(len(mini_table) + 1, len(mini_table) + count), *[end][:count]]
            mini += align(data, 64)

    sectors, allocation = b"", []

    def store(data: bytes, first: int) -> int:
        """Stores data in the next sectors and returns the number of its first one."""
        nonlocal sectors
        count = -(-len(data) // 512)
        start = first + len(allocation)
        allocation.extend([*range(start + 1, start + count), *[end][:count]])
        sectors += align(data, 512)
        return start if count else end

    # The allocation table comes first, so its size must be known before the other sectors
    entries += [Entry("", 0)] * (-len(entries) % 4)
    table_data = b"".join(pack("<I", value) for value in mini_table)
    sizes = [len(entries) * 128, len(align(table_data, 512)), len(mini)]
    sizes += [len(data) for _, data in streams if len(data) >= 4096]
    others = sum(-(-size // 512) for size in sizes)
    tables = 1
    while tables * 128 < tables + others:
        tables += 1

    entries[0].start, entries[0].size = store(mini, tables), len(mini)
    mini_start = store(align(table_data, 512, b"\xff"), tables)
    for entry, data in streams:
        if len(data) >= 4096:
            entry.start = store(data, tables)
    directory = store(b"".join(entry.encode() for entry in entries), tables)

    links = b"".join(pack("<I", value) for value in [table] * tables + allocation)
    header = bytes.fromhex("d0cf11e0a1b11ae1") + zeros(16)
    # Versions, byte order, sizes of the sectors and of the mini sectors as powers of two
    header += pack("<HHHHH", 0x3E, 3, 0xFFFE, 9, 6) + zeros(10)
    # Number of tables, directory, limit of the mini streams and their table
    mini_count = len(align(table_data, 512)) // 512
    header += pack("<IIIIIIII", tables, directory, 0, 4096, mini_start, mini_count, end, 0)
    header += b"".join(pack("<I", index) for index in range(tables))
    return header.ljust(512, b"\xff") + align(links, 512, b"\xff") + sectors


# RIFF, IFF, ISO base media, EBML and Ogg


def riff_chunk(kind: bytes, data: bytes, order: str = "<") -> bytes:
    """Returns a chunk, whose size is in little-endian order for RIFF and big-endian for IFF."""
    return kind + pack(f"{order}I", len(data)) + align(data, 2)


def riff(form: bytes, *chunks: bytes) -> bytes:
    """Returns a RIFF file."""
    return riff_chunk(b"RIFF", form + b"".join(chunks))


def iff(form: bytes, *chunks: bytes) -> bytes:
    """Returns an IFF file."""
    return riff_chunk(b"FORM", form + b"".join(chunks), ">")


def box(kind: bytes, *content: bytes) -> bytes:
    """Returns a box of the ISO base media file format."""
    data = b"".join(content)
    return pack(">I", len(data) + 8) + kind + data


def full_box(kind: bytes, flags: int, *content: bytes) -> bytes:
    """Returns a box that starts with its version, 0, and its flags."""
    return box(kind, pack(">I", flags), *content)


# Identity matrix of the movie and track headers
MATRIX = pack(">9I", 0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000)

# Header of the media information, by type of track
MEDIA_HEADERS = {
    b"vide": full_box(b"vmhd", 1, zeros(8)),
    b"soun": full_box(b"smhd", 0, zeros(4)),
    b"sbtl": full_box(b"nmhd", 0),
}


def movie(brands: list[bytes], handler: bytes, entry: bytes, sample: bytes, rate: int = 1) -> bytes:
    """Returns a movie with one track of one sample.

    The first of the `brands` is the major one. `handler` is the type of the track, `entry` its
    sample entry and `rate` its number of units per second.
    """
    data_reference = full_box(b"dref", 0, pack(">I", 1), full_box(b"url ", 1))

    def header(offset: int) -> bytes:
        table = box(
            b"stbl",
            full_box(b"stsd", 0, pack(">I", 1), entry),
            full_box(b"stts", 0, pack(">III", 1, 1, 1)),
            full_box(b"stsc", 0, pack(">IIII", 1, 1, 1, 1)),
            full_box(b"stsz", 0, pack(">II", len(sample), 1)),
            full_box(b"stco", 0, pack(">II", 1, offset)),
        )
        information = box(b"minf", MEDIA_HEADERS[handler], box(b"dinf", data_reference), table)
        # Dates, units per second, duration, language (undetermined)
        media_header = full_box(b"mdhd", 0, pack(">IIIIHH", 0, 0, rate, 1, 0x55C4, 0))
        media_handler = full_box(b"hdlr", 0, zeros(4), handler, zeros(13))
        media = box(b"mdia", media_header, media_handler, information)
        # Dates, identifier, duration, layer, group, volume, matrix, width and height
        track_header = pack(">IIIII", 0, 0, 1, 0, 1) + zeros(16) + MATRIX
        track_header += pack(">II", 0x10000, 0x10000)
        track = box(b"trak", full_box(b"tkhd", 3, track_header), media)
        # Dates, units per second, duration, speed, volume, matrix, next identifier
        movie_header = pack(">IIIIIH", 0, 0, rate, 1, 0x10000, 0x100) + zeros(10) + MATRIX
        movie_header += zeros(24) + pack(">I", 2)
        return box(b"moov", full_box(b"mvhd", 0, movie_header), track)

    file_type = box(b"ftyp", brands[0], zeros(4), *brands)
    offset = len(file_type) + len(header(0)) + 8
    return file_type + header(offset) + box(b"mdat", sample)


def descriptor(tag: int, data: bytes) -> bytes:
    """Returns an MPEG-4 descriptor."""
    return bytes([tag, len(data)]) + data


def elementary_stream(object_type: int, stream_type: int, specific: bytes = b"") -> bytes:
    """Returns the box that describes an MPEG-4 stream: 4 for a video one, 5 for an audio one."""
    setup = descriptor(5, specific) if specific else b""
    decoder = descriptor(4, bytes([object_type, stream_type << 2 | 1]) + zeros(11) + setup)
    return full_box(b"esds", 0, descriptor(3, pack(">HB", 1, 0) + decoder + descriptor(6, b"\2")))


def visual_entry(kind: bytes, *boxes: bytes, size: int = 1) -> bytes:
    """Returns the sample entry of a video track, whose pictures are squares."""
    data = zeros(6) + pack(">H", 1) + zeros(16) + pack(">HH", size, size)
    # Resolution of 72 dpi, frames per sample, name of the compressor, depth
    data += pack(">IIIH", 0x480000, 0x480000, 0, 1) + zeros(32) + pack(">Hh", 24, -1)
    return box(kind, data, *boxes)


def element(identifier: str, *content: bytes) -> bytes:
    """Returns an EBML element, whose identifier is in hexadecimal."""
    data = b"".join(content)
    size = bytes([0x80 | len(data)]) if len(data) < 127 else pack(">H", 0x4000 | len(data))
    return bytes.fromhex(identifier) + size + data


def matroska(kind: bytes, track: bytes, sample: bytes) -> bytes:
    """Returns a Matroska file, or another EBML one of the given `kind`, with one track.

    `track` holds the elements of the track, except its number and its identifier.
    """
    versions = element("4286", b"\1") + element("42F7", b"\1")
    limits = element("42F2", b"\4") + element("42F3", b"\x08")
    document = element("4282", kind) + element("4287", b"\4") + element("4285", b"\2")
    creator = element("4D80", CREATOR.encode()) + element("5741", CREATOR.encode())
    information = element("1549A966", element("2AD7B1", pack(">I", 1_000_000)), creator)
    entry = element("AE", element("D7", b"\1"), element("73C5", b"\1"), track)
    block = element("A3", b"\x81\0\0\x80", sample)
    cluster = element("1F43B675", element("E7", b"\0"), block)
    header = element("1A45DFA3", versions, limits, document)
    return header + element("18538067", information, element("1654AE6B", entry), cluster)


def ogg(packets: list[bytes], position: int = 0) -> bytes:
    """Returns an Ogg stream with one page per packet, `position` being that of the last one."""
    pages = b""
    for index, packet in enumerate(packets):
        last = index == len(packets) - 1
        flags = 2 * (index == 0) | 4 * last
        lengths = b"\xff" * (len(packet) // 255) + bytes([len(packet) % 255])
        page = b"OggS" + pack("<BBqII", 0, flags, position * last, 1, index)
        page += zeros(4) + bytes([len(lengths)]) + lengths + packet
        pages += page[:22] + pack("<I", crc(page, 32, 0x04C11DB7)) + page[26:]
    return pages
