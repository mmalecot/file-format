"""Books."""

import tempfile
from functools import partial
from pathlib import Path
from xml.dom.minidom import Element, Text, parseString

from containers import CREATOR, DATE, XML, align, guid, pack, zeros, zip_file, zlib_stream
from readers import Refused, command, python, run
from registry import fixture


def calibre(path: Path) -> None:
    """Checks that calibre converts a book and finds its text."""
    with tempfile.TemporaryDirectory() as directory:
        process = run(["ebook-convert", str(path), "book.txt"], directory)
        converted = Path(directory, "book.txt")
        if not converted.exists():
            raise Refused(process.stderr.strip()[-300:])
        if converted.read_text().strip() != "Hello":
            raise Refused("the text is missing")


@fixture(
    "ebook/electronic_publication.epub",
    opens=python(
        "from epubcheck import EpubCheck; print(EpubCheck(path).messages)", "epubcheck", output="[]"
    ),
)
def electronic_publication(media_type: str = "application/epub+zip") -> bytes:
    """A table of contents, which is the only page of the book."""
    container = (
        f'{XML}<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">'
        '<rootfiles><rootfile full-path="book.opf"'
        ' media-type="application/oebps-package+xml"/></rootfiles></container>'
    )
    package = (
        f'{XML}<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:identifier id="id">fixture</dc:identifier><dc:title>Fixture</dc:title>'
        "<dc:language>en</dc:language>"
        '<meta property="dcterms:modified">2026-01-01T00:00:00Z</meta></metadata>'
        '<manifest><item id="page" href="page.xhtml" media-type="application/xhtml+xml"'
        ' properties="nav"/></manifest><spine><itemref idref="page"/></spine></package>'
    )
    page = (
        f'{XML}<html xmlns="http://www.w3.org/1999/xhtml"'
        ' xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Fixture</title></head><body>'
        '<nav epub:type="toc"><ol><li><a href="page.xhtml">Hello</a></li></ol></nav></body></html>'
    )
    return zip_file(
        {
            "mimetype": media_type,
            "META-INF/container.xml": container,
            "book.opf": package,
            "page.xhtml": page,
        }
    )


@fixture(
    "ebook/apple_ibooks.ibooks",
    # The media type, which is not that of EPUB, is all that the checker finds wrong
    opens=python(
        "from epubcheck import EpubCheck; print([m.id for m in EpubCheck(path).messages])",
        "epubcheck",
        output="['PKG-007']",
    ),
)
def apple_ibooks() -> bytes:
    """The same book, under the media type of iBooks Author."""
    return electronic_publication("application/x-ibooks+zip")


def fictionbook(head: str = XML) -> bytes:
    """Returns a book with a paragraph."""
    author = f"<author><nickname>{CREATOR}</nickname></author>"
    return (
        f'{head}<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"><description>'
        f"<title-info><genre>reference</genre>{author}<book-title>Fixture</book-title>"
        f"<lang>en</lang></title-info><document-info>{author}<date>2026-01-01</date>"
        "<id>fixture</id><version>1.0</version></document-info></description>"
        "<body><section><p>Hello</p></section></body></FictionBook>\n"
    ).encode()


for index, head in enumerate(("", XML), 1):
    code = "import pypandoc; print(pypandoc.convert_file(path, 'plain', format='fb2'))"
    reader = python(code, "pypandoc_binary", output="Hello")
    fixture(f"ebook/fictionbook_{index}.fb2", opens=reader)(partial(fictionbook, head))


@fixture("ebook/fictionbook_zip.fbz", opens=command("ebook2text", "{}", output="Hello"))
def fictionbook_zip() -> bytes:
    """A book with a paragraph."""
    return zip_file({"book.fb2": fictionbook()})


@fixture("ebook/broad_band_ebook.lrf", opens=command("ebook2text", "{}", output="Hello"))
def broad_band_ebook() -> bytes:
    """A page with a paragraph."""

    def tag(kind: int, form: str = "", *values: int) -> bytes:
        return pack(f"<H{form}", 0xF500 | kind, *values)

    def stream(data: bytes) -> bytes:
        # Flags (not compressed), size, data
        return tag(0x54, "H", 0) + tag(4, "I", len(data)) + tag(5) + data + tag(6)

    text = "Hello".encode("utf-16-le")
    # The paragraph and its text, whose size precedes it
    paragraph = tag(0xA1, "I", 0) + tag(0xCC, "H", len(text)) + text + tag(0xA2)
    # Types and tags of the objects, which are numbered from 1
    objects = [
        # Book: list of its pages, which is the next object
        (0x1C, tag(0x7B, "I", 2)),
        (1, tag(0x5C, "HI", 1, 3)),
        # Page: style, objects that it needs, block, list of pages
        (
            2,
            tag(3, "I", 4)
            + tag(0x0B, "H5I", 5, 4, 5, 6, 7, 8)
            + stream(tag(3, "I", 5))
            + tag(0x7C, "I", 2),
        ),
        # Its style: height and width of the text
        (5, tag(0x25, "H", 700) + tag(0x26, "H", 500)),
        # Block: style, text
        (6, tag(3, "I", 6) + stream(tag(3, "I", 7))),
        # Its style: width and height
        (7, tag(0x31, "H", 500) + tag(0x32, "H", 700)),
        # Text: style, paragraph
        (0x0A, tag(3, "I", 8) + stream(paragraph)),
        # Its style: size in tenths of a point
        (0x0B, tag(0x11, "h", 100)),
    ]
    information = (
        f'{XML}<Info version="1.1"><BookInfo><Title reading="">Fixture</Title>'
        f'<Author reading="">{CREATOR}</Author><BookID>FB01234567890123</BookID></BookInfo>'
        f"<DocInfo><Language>en</Language><Creator>{CREATOR}</Creator>"
        "<CreationDate>2026-01-01</CreationDate><SumPage>1</SumPage></DocInfo></Info>"
    ).encode()
    packed = zlib_stream(information)
    start, body, index = 88 + len(packed), b"", b""
    for number, (kind, tags) in enumerate(objects, 1):
        data = tag(0, "IH", number, kind) + tags + tag(1)
        # Number, offset, size, reserved field
        index += pack("<4I", number, start + len(body), len(data), 0)
        body += data
    # Signature, version, key (none), first object, number of objects, offset of their index
    header = "LRF\0".encode("utf-16-le")
    header += pack("<HHIQQ4x", 999, 0, 1, len(objects), start + len(body))
    # Order of the pages, resolution, width, height, depth, table of contents (none)
    header += pack("<HIHHH20xII", 1, 1660, 600, 800, 24, 0, 0)
    # Size of the information, type of the thumbnail (none), its size, size before compression
    header += pack("<HHII", len(packed) + 4, 0x14, 0, len(information))
    return header + packed + body + index


@fixture("ebook/microsoft_reader.lit", opens=calibre)
def microsoft_reader() -> bytes:
    """A page with a paragraph, neither compressed nor sealed.

    The chunks of its directory are smaller than the usual ones, of 8,192 bytes.
    """
    none = 2**64 - 1

    def number(value: int) -> bytes:
        """Returns a number by groups of 7 bits, the first one being the most significant."""
        data = bytes([value & 0x7F])
        while value := value >> 7:
            data = bytes([value & 0x7F | 0x80]) + data
        return data

    # Codes of the tags of a page, of the tags of a package, then of the attributes
    codes = {"html": 50, "head": 48, "title": 101, "body": 16, "p": 74}
    codes |= {"package": 1, "metadata": 20, "dc-metadata": 21, "dc:Title": 2, "dc:Identifier": 29}
    codes |= {"dc:Language": 31, "manifest": 16, "item": 17, "spine": 18, "itemref": 19}
    codes |= {"unique-identifier": 19, "xmlns:dc": 11, "id": 6, "href": 7, "media-type": 8}
    codes |= {"idref": 10}

    def binary(node: Element | Text) -> str:
        """Returns the markup that replaces the names by their codes."""
        if isinstance(node, Text):
            return node.data
        attributes = ""
        for name, value in node.attributes.items():
            # The first character says that a link is the identifier of a page of the book
            value = f"\2{value}" if name == "href" else value
            attributes += chr(codes[name]) + chr(len(value) + 1) + value
        content = "".join(map(binary, node.childNodes))
        # The flags say that a tag is an opening one, then a closing one
        return f"\0\1{chr(codes[node.nodeName])}{attributes}\0{content}\0\2\0"

    def compiled(document: str) -> bytes:
        return binary(parseString(document).documentElement).encode()

    def text(value: str) -> bytes:
        return bytes([len(value)]) + value.encode()

    def directory(size: int, unknown: int, *entries: bytes) -> bytes:
        """Returns a directory of one chunk, `size` being that of its chunks."""
        data = b"".join(entries)
        # Offsets of one entry out of five, backwards, then the number of entries
        offsets = [len(b"".join(entries[:index])) for index in range(5, len(entries), 5)]
        index = b"".join(pack("<H", offset) for offset in reversed(offsets))
        index += pack("<H", len(entries))
        space = size - 48 - len(data)
        # Version, size of the chunks, unknown fields, number of chunks
        header = b"IFCM" + pack("<IIIQQ", 1, size, unknown, none, 1)
        # Size of the index, number of the chunk, previous one, next one, first entry, unknown field
        header += b"AOLL" + pack("<IQQQQQ", space, 0, none, none, 0, 1)
        return header + data + index.rjust(space, b"\0")

    page = "<html><head><title>Fixture</title></head><body><p>Hello</p></body></html>"
    package = (
        '<package unique-identifier="id"><metadata>'
        '<dc-metadata xmlns:dc="http://purl.org/dc/elements/1.0/"><dc:Title>Fixture</dc:Title>'
        '<dc:Identifier id="id">fixture</dc:Identifier><dc:Language>en</dc:Language></dc-metadata>'
        '</metadata><manifest><item id="page" href="page" media-type="text/x-oeb1-document"/>'
        '</manifest><spine><itemref idref="page"/></spine></package>'
    )
    # Number of roots and their separator, number of pages in the order of the book, then the
    # offset, the name, the path and the type of this page. Other pages, style sheets and images
    manifest = b"\1\\" + pack("<II", 1, 0) + text("page") + text("page.htm")
    manifest += text("application/xhtml+xml") + b"\0" + pack("<III", 0, 0, 0)
    section = "Uncompressed"
    files = {
        "/": b"",
        "/data/": b"",
        "/data/page/": b"",
        # Anchors, then unknown data
        "/data/page/ahc": b"\0",
        "/data/page/aht": zeros(4),
        "/data/page/content": compiled(page),
        "/manifest": manifest,
        "/meta": compiled(package),
        "/Version": pack("<HH", 8, 1),
        # Size in words, number of sections, then the length of the name and the name
        "::DataSpace/NameList": pack("<HHH", 16, 1, len(section))
        + f"{section}\0".encode("utf-16-le"),
    }
    entries, content = [], b""
    for name, data in files.items():
        # Length of the name, name, section, offset, size
        place = number(0) + number(len(content) if data else 0) + number(len(data))
        entries.append(number(len(name)) + name.encode() + place)
        content += data

    sizes = 1024, 512
    unknown = 0x100000, 0x20000
    # First entry, number of entries and number of the only chunk of the directory
    counts = number(0) + number(len(files)) + number(0)
    pieces = [
        # Unknown field, then the size of the file
        b"",
        directory(sizes[0], unknown[0], *entries),
        directory(sizes[1], unknown[1], counts),
        guid("0A9007C3-4076-11D3-8789-0000F8105754"),
        guid("0A9007C4-4076-11D3-8789-0000F8105754"),
    ]
    start = 40 + 16 * len(pieces) + 232
    size = start + 24 + len(b"".join(pieces) + content)
    pieces[0] = pack("<QQ8x", 0x1FE, size)

    # Version, size of the header, number of pieces, size of the second header
    header = b"ITOLITLS" + pack("<4I", 1, 40, len(pieces), 232)
    header += guid("0A9007C1-4076-11D3-8789-0000F8105754")
    offset = start
    for piece in pieces:
        header += pack("<QQ", offset, len(piece))
        offset += len(piece)
    # Version, size of what follows
    header += pack("<II", 2, 152)
    # For both directories: index (none), first and last chunks, size of the chunks, density of
    # their index, depth, number of entries
    header += pack("<4Q4IQQ", none, 0, 0, 0, sizes[0], 2, 0, 1, 0, len(files))
    header += pack("<4Q4IQQ", none, 0, 0, 0, sizes[1], 2, 0, 1, 0, 1)
    header += pack("<II8x", *unknown)
    # Version, size with the next block, unknown fields, then the same values
    header += b"CAOL" + pack("<II8x4I12x", 2, 80, *sizes, *unknown)
    # Version, size, unknown field, offset of the content, date (none), language
    header += b"ITSF" + pack("<IIIQII", 4, 32, 1, offset, 0, 0x409)
    return header + b"".join(pieces) + content


@fixture("ebook/mobipocket.mobi", opens=calibre)
def mobipocket() -> bytes:
    """A page with a paragraph."""
    text = b"<html><head><guide></guide></head><body><p>Hello</p></body></html>"
    title = b"Fixture"
    none = 0xFFFFFFFF
    # Compression (none), size of the text, number of its records and their largest size, key (none)
    header = pack(">HHIHHHH", 1, 0, len(text), 1, 4096, 0, 0)
    # Size of the header, type (book), encoding (UTF-8), identifier, version, indexes (none)
    header += b"MOBI" + pack(">15I", 232, 2, 65001, 1, 6, *[none] * 10)
    # First record after the text, offset and length of the title, language, those of a dictionary
    header += pack(">6I", 2, 248, len(title), 9, 0, 0)
    # Oldest version that can read it, first image, dictionary of the compression, more metadata
    header += pack(">7I", 6, 2, 0, 0, 0, 0, 0) + zeros(32)
    # Unknown field, offset, number, size and flags of the keys
    header += pack(">5I", none, none, none, 0, 0) + zeros(8)
    # First and last records of the text, unknown field, two optional records and their numbers
    header += pack(">HH5I", 1, 1, 1, none, 0, none, 0) + zeros(8)
    # Unknown field, sources (none), unknown field, what follows each record, table of contents
    header += pack(">6I", none, 0, none, none, 0, none)
    records = [header + align(title + zeros(2), 4), text, b"\xe9\x8e\r\n"]

    # Palm database: name, attributes, version, dates, backup, changes, information, type, creator
    database = title.ljust(32, b"\0") + pack(">HH6I", 0, 0, DATE, DATE, 0, 0, 0, 0) + b"BOOKMOBI"
    # Next identifier, next list of records (none), number of records
    database += pack(">IIH", 2 * len(records), 0, len(records))
    offset = 80 + 8 * len(records)
    for index, record in enumerate(records):
        # Offset, attributes and identifier
        database += pack(">II", offset, 2 * index)
        offset += len(record)
    return database + zeros(2) + b"".join(records)
