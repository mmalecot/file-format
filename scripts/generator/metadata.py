"""Metadata and files that describe or locate others."""

import hashlib
from functools import partial

from containers import CREATOR, DATE, XML, align, guid, pack, riff, riff_chunk, zeros
from readers import command, python
from registry import fixture


@fixture(
    "other/android_binary_xml.xml",
    opens=python(
        "from androguard.core.axml import AXMLPrinter;"
        "print(AXMLPrinter(open(path, 'rb').read()).get_xml(pretty=False).decode())",
        "androguard",
        output='<manifest package="org.example"/>',
    ),
)
def android_binary_xml() -> bytes:
    """The compiled form of `<manifest package="org.example"/>`."""
    none = 0xFFFFFFFF

    def chunk(kind: int, header: bytes, body: bytes = b"") -> bytes:
        return pack("<HHI", kind, 8 + len(header), 8 + len(header) + len(body)) + header + body

    def node(kind: int, body: bytes) -> bytes:
        """Returns a node of the document, on its first line and without comment."""
        return chunk(kind, pack("<II", 1, none), body)

    offsets = strings = b""
    for text in ("manifest", "package", "org.example"):
        offsets += pack("<I", len(strings))
        # Lengths in characters and in bytes, text, end
        strings += bytes([len(text)] * 2) + text.encode() + b"\0"
    # Strings, styles, flags (UTF-8), positions of the strings and of the styles
    pool = pack("<IIIII", len(offsets) // 4, 0, 0x100, 28 + len(offsets), 0)
    # Namespace, name, position, size and number of the attributes, identifier, class and style
    element = pack("<IIHHHHHH", none, 0, 20, 20, 1, 0, 0, 0)
    # Namespace, name, raw value, then size, type (string) and data of the typed value
    attribute = pack("<IIIHBBI", none, 1, 2, 8, 0, 3, 2)
    nodes = node(0x102, element + attribute) + node(0x103, pack("<II", none, 0))
    return chunk(3, b"", chunk(1, pool, offsets + align(strings, 4)) + nodes)


@fixture(
    "metadata/bittorrent.torrent",
    opens=python(
        "import libtorrent; torrent = libtorrent.torrent_info(path);"
        "print(torrent.name(), torrent.total_size(), torrent.hash_for_piece(0).hex())",
        "libtorrent",
        output=f"hello.txt 6 {hashlib.sha1(b'Hello\n').hexdigest()}",
    ),
)
def bittorrent() -> bytes:
    """The description of a text file of one piece."""

    def encode(value: object) -> bytes:
        """Encodes a value, whose dictionaries must have sorted keys."""
        match value:
            case int():
                return b"i%de" % value
            case str():
                return encode(value.encode())
            case bytes():
                return b"%d:%s" % (len(value), value)
            case dict():
                return b"d" + b"".join(encode(k) + encode(v) for k, v in value.items()) + b"e"
        raise TypeError(value)

    text = b"Hello\n"
    file = {"length": len(text), "name": "hello.txt", "piece length": 16384}
    pieces = {"pieces": hashlib.sha1(text).digest()}
    return encode({"announce": "http://localhost/announce", "info": {**file, **pieces}})


@fixture(
    "metadata/cd_audio.cda",
    opens=python(
        "from pymediainfo import MediaInfo; track = MediaInfo.parse(path).general_tracks[0];"
        "print(track.format, track.track_name_position, track.duration)",
        "pymediainfo",
        output="CDDA 1 2000",
    ),
)
def cd_audio() -> bytes:
    """The entry that Windows shows for the first track of a disc, which lasts 2 seconds."""
    start, length = 150, 150

    def time(frames: int) -> bytes:
        """Returns a time in frames, seconds and minutes."""
        return bytes([frames % 75, frames // 75 % 60, frames // 4500, 0])

    # Version, track, identifier of the disc, start (without the first 2 seconds) and length
    position = pack("<HHIII", 1, 1, 0x12345678, start - 150, length) + time(start) + time(length)
    return riff(b"CDDA", riff_chunk(b"fmt ", position))


def extensible_metadata_platform() -> str:
    """Returns the title of a document."""
    return """\
<x:xmpmeta xmlns:x="adobe:ns:meta/">
  <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
    <rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">
      <dc:title>
        <rdf:Alt><rdf:li xml:lang="x-default">Fixture</rdf:li></rdf:Alt>
      </dc:title>
    </rdf:Description>
  </rdf:RDF>
</x:xmpmeta>
"""


# Exiv2 decodes the metadata with the library of Adobe
titled = command(
    *("exiv2", "-K", "Xmp.dc.title", "-Pt", "{}"), output='lang="x-default" Fixture\n', quiet=True
)


@fixture("metadata/extensible_metadata_platform_1.xmp", opens=titled)
def extensible_metadata_platform_in_packet() -> bytes:
    """A title, in the packet that lets programs find it in any file."""
    # Byte order mark, identifier of all the packets, then whether the packet can be changed
    start = '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
    return f'{start}\n{extensible_metadata_platform()}<?xpacket end="w"?>\n'.encode()


@fixture("metadata/extensible_metadata_platform_2.xmp", opens=titled)
def extensible_metadata_platform_without_packet() -> bytes:
    """A title, after an XML declaration."""
    return (XML + extensible_metadata_platform()).encode()


def id3v2(version: int) -> bytes:
    """Returns a tag with a title, for ID3v2.2 to 2.4."""
    # Encoding (ISO-8859-1), text
    title = b"\0Hello"
    if version == 2:
        # Identifier, size on 24 bits
        frame = b"TT2" + pack(">BH", 0, len(title)) + title
    else:
        # Identifier, size, flags
        frame = b"TIT2" + pack(">IH", len(title), 0) + title
    # Version, flags, size, which would need 7 bits per byte if it were above 127
    return b"ID3" + pack(">BBBI", version, 0, 0, len(frame)) + frame


for index, version in enumerate((2, 3, 4), 1):
    code = "from mutagen.id3 import ID3; tag = ID3(path); print(tag.version, tag['TIT2'])"
    reader = python(code, "mutagen", output=f"(2, {version}, 0) Hello")
    fixture(f"metadata/id3v2_{index}.mp3", opens=reader)(partial(id3v2, version))


@fixture(
    "metadata/macos_alias.alias",
    opens=python(
        "import struct; from mac_alias import Bookmark; data = open(path, 'rb').read();"
        "assert data[:16] == b'book' + bytes(4) + b'mark' + bytes(4);"
        "start, _, size = struct.unpack_from('<III', data, 16); assert start + size == len(data);"
        # The library reads bookmarks, whose header is not the one of the files
        "header = struct.pack('<4sIII32x', b'book', 48 + size, 0x10040000, 48);"
        "bookmark = Bookmark.from_bytes(header + data[start:]);"
        "print(bookmark[0x1004], bookmark[0x2002])",
        "mac_alias",
        output="['Users', 'hello.txt'] /",
    ),
)
def macos_alias() -> bytes:
    """The location of a file on the startup volume."""
    body = zeros(4)

    def item(kind: int, data: bytes) -> int:
        """Adds an item and returns its offset."""
        nonlocal body
        offset = len(body)
        body += pack("<II", len(data), kind) + align(data, 4)
        return offset

    path = [item(0x101, name) for name in (b"Users", b"hello.txt")]
    # Path of the file as an array of names, path of the volume as a string
    entries = {0x1004: item(0x601, pack("<II", *path)), 0x2002: item(0x101, b"/")}
    table = pack("<I", len(body))
    # Size, signature, identifier, next table (none), number of entries, then the entries
    body += pack("<IIIII", 12 + 12 * len(entries), 0xFFFFFFFE, 1, 0, len(entries))
    body += b"".join(pack("<III", key, offset, 0) for key, offset in entries.items())
    # Offset of the body, twice, its size, version
    header = b"book\0\0\0\0mark\0\0\0\0" + pack("<IIII", 56, 56, len(body), 0x10040000)
    return header.ljust(56, b"\0") + table + body[4:]


def meta_information_encapsulation(order: int) -> bytes:
    """Returns the title of a document, `order` being the type of the groups for a byte order."""

    def element(kind: int, name: str, data: bytes) -> bytes:
        return b"~" + bytes([kind, len(name), len(data)]) + name.encode() + data

    def group(name: str, *elements: bytes) -> bytes:
        """Returns a group, with its terminator."""
        return element(order, name, b"".join(elements) + b"~\0\0\0")

    title = element(0x20, "Title", b"Hello")
    return group("0MIE", element(0x20, "0Vers", b"1.1"), group("Meta", group("Document", title)))


# Big-endian, then little-endian
for index, order in enumerate((0x10, 0x18), 1):
    options = ("-validate", "-Title", "-s3")
    reader = command("exiftool", *options, "{}", output="OK\nHello", quiet=True)
    fixture(f"metadata/meta_information_encapsulation_{index}.mie", opens=reader)(
        partial(meta_information_encapsulation, order)
    )


@fixture(
    "metadata/navigation_control_file.ncx",
    opens=python(
        """
from urllib.request import urlopen
from epub.ncx import parse_toc
from lxml import etree
grammar = etree.DTD(urlopen("https://dl.daisy.org/standards/z3986/2005/ncx-2005-1.dtd"))
contents = parse_toc(open(path).read())
(chapter,) = contents.nav_map.nav_point
((label, _, _),) = chapter.labels
print(grammar.validate(etree.parse(path)), contents.title, label, chapter.src)
""",
        *("epub", "lxml"),
        output="True Fixture Hello chapter.xhtml",
    ),
)
def navigation_control_file() -> bytes:
    """The table of contents of a book of one chapter, from ANSI/NISO Z39.86."""
    # The standard requires these four properties, the last two being 0 without printed pages
    return f"""\
{XML}<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="fixture"/>
    <meta name="dtb:depth" content="1"/>
    <meta name="dtb:totalPageCount" content="0"/>
    <meta name="dtb:maxPageNumber" content="0"/>
  </head>
  <docTitle><text>Fixture</text></docTitle>
  <navMap>
    <navPoint id="chapter" playOrder="1">
      <navLabel><text>Hello</text></navLabel>
      <content src="chapter.xhtml"/>
    </navPoint>
  </navMap>
</ncx>
""".encode()


@fixture(
    "metadata/tasty.tasty",
    opens=command("scalac", "-decompile", "-color:never", "{}", output="trait tasty"),
)
def tasty() -> bytes:
    """The syntax tree of `trait tasty`, named after the file as Scala needs."""

    def number(value: int) -> bytes:
        """Returns a number below 128, or the length of what follows, as a last digit."""
        return bytes([0x80 | value])

    def sized(data: bytes) -> bytes:
        return number(len(data)) + data

    texts = ["ASTs", "<empty>", "tasty", "Object", "java", "lang", "<init>", "Unit", "scala"]
    names = b"".join(b"\1" + sized(text.encode()) for text in texts)
    # Qualified name: java.lang
    names += b"\2" + sized(number(4) + number(5))

    def package(name: int) -> bytes:
        return b"\x40" + number(name)

    def type_(name: int, prefix: int) -> bytes:
        return b"\x75" + number(name) + package(prefix)

    # Constructor without parameters, which returns scala.Unit
    constructor = b"\x82" + sized(number(6) + b"\x2d" + type_(7, 8))
    # Template of a class that extends java.lang.Object
    template = b"\x9c" + sized(type_(3, 9) + constructor)
    # Definition of a type, with a modifier (trait), in the empty package
    definition = b"\x83" + sized(number(2) + template + b"\x14")
    tree = b"\x80" + sized(package(1) + definition)
    # Signature, version (28.0, stable), program, identifier, which is usually a hash
    header = b"\x5c\xa1\xab\x1f" + number(28) + number(0) + number(0) + sized(CREATOR.encode())
    header += f"{CREATOR} uuid".encode()
    return header + sized(names) + number(0) + sized(tree)


@fixture(
    "metadata/windows_shortcut.lnk",
    opens=python(
        "from LnkParse3.lnk_file import LnkFile; link = LnkFile(open(path, 'rb')).get_json();"
        "print(link['link_info']['local_base_path'], link['data']['relative_path'])",
        "LnkParse3",
        output=r"C:\hello.txt .\hello.txt",
    ),
)
def windows_shortcut() -> bytes:
    """A shortcut to a file on the system disk."""
    # Intervals of 100 nanoseconds since 1601
    date = (DATE + 11_644_473_600) * 10_000_000
    # Flags (location, relative path, Unicode), attributes (archive), dates, size of the target
    header = pack("<I", 76) + guid("00021401-0000-0000-c000-000000000046")
    header += pack("<IIQQQI", 0x8A, 0x20, date, date, date, 6)
    # Icon, window (normal), keyboard shortcut
    header += pack("<iIH", 0, 1, 0) + zeros(10)
    # Size, type (fixed), serial number and label of the volume
    volume = pack("<IIII", 17, 3, 0x12345678, 16) + b"\0"
    path = b"C:\\hello.txt\0"
    # Size of the header, flags (local path), offsets of the volume, path, network and suffix
    start, end = 28 + len(volume), 28 + len(volume) + len(path)
    location = pack("<IIIIII", 28, 1, 28, start, 0, end) + volume + path + b"\0"
    relative = ".\\hello.txt"
    text = pack("<H", len(relative)) + relative.encode("utf-16-le")
    return header + pack("<I", 4 + len(location)) + location + text + zeros(4)
