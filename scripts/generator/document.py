"""Text documents."""

import tempfile
from functools import partial
from pathlib import Path

from containers import (
    OPEN_XML,
    XML,
    align,
    compound_file,
    iff,
    open_document,
    open_package,
    pack,
    relationships,
    riff_chunk,
    zeros,
    zip_file,
)
from office import atom, container, node, open_office, star_office, uniform_office
from readers import command, libreoffice, python, run
from registry import fixture

# The text follows the byte order mark at once, unlike that of a file taken for plain text
written = libreoffice("\ufeffHello")


def wide(text: str) -> bytes:
    """Returns text in UTF-16."""
    return text.encode("utf-16-le")


def property_page(run: bytes, properties: bytes = b"", size: int = 128) -> bytes:
    """Returns a page of properties: a run of text, its properties, then the number of runs."""
    return run.ljust(size - 1 - len(properties), b"\0") + properties + b"\1"


# Text formats


def abiword(template: str, head: str) -> bytes:
    """Returns an AbiWord document with a paragraph."""
    attributes = 'xmlns="http://www.abisource.com/awml.dtd" fileformat="1.1"'
    body = "<section><p>Hello</p></section>"
    return f'{head}<abiword template="{template}" {attributes}>{body}</abiword>\n'.encode()


for name, extension, template in (("abiword", "abw", "false"), ("abiword_template", "awt", "true")):
    doctype = '"-//ABISOURCE//DTD AWML 1.0 Strict//EN" "http://www.abisource.com/awml.dtd"'
    for index, head in enumerate(("", f"{XML}<!DOCTYPE abiword PUBLIC {doctype}>\n"), 1):
        path = f"document/{name}_{index}.{extension}"
        reader = command("abw2text", "{}", output="Hello")
        fixture(path, opens=reader)(partial(abiword, template, head))


def latex(first: str) -> bytes:
    """Returns a LaTeX document with a paragraph, `first` being its first command."""
    return f"\\{first}{{article}}\n\\begin{{document}}\nHello\n\\end{{document}}\n".encode()


# LaTeX2e, then LaTeX 2.09
for index, name in enumerate(("documentclass", "documentstyle"), 1):
    reader = command("tectonic", "--outdir", ".", "{}")
    fixture(f"document/latex_{index}.tex", opens=reader)(partial(latex, name))


@fixture(
    "document/postscript.ps",
    opens=command("gs", "-q", "-sDEVICE=txtwrite", "-o", "-", "{}", output="Hello"),
)
def postscript() -> bytes:
    """A page with a text."""
    return b"""%!PS-Adobe-3.0
%%Pages: 1
%%EndComments
%%Page: 1 1
/Helvetica findfont 12 scalefont setfont
72 72 moveto (Hello) show
showpage
%%EOF
"""


def pdf(*objects: bytes, trailer: bytes = b"") -> bytes:
    """Returns a PDF document, whose first object is the catalog."""
    content, offsets = b"%PDF-1.4\n", []
    for index, data in enumerate(objects, 1):
        offsets.append(len(content))
        content += b"%d 0 obj\n%s\nendobj\n" % (index, data)
    table = b"0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % at for at in offsets)
    size = len(objects) + 1
    end = b"trailer\n<</Size %d/Root 1 0 R%s>>\nstartxref\n%d\n%%%%EOF\n"
    return content + b"xref\n0 %d\n" % size + table + end % (size, trailer, len(content))


BLANK_PAGE = (
    b"<</Type/Catalog/Pages 2 0 R>>",
    b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
    b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 9 9]/Resources<<>>>>",
)


@fixture(
    "document/portable_document_format.pdf", opens=command("qpdf", "--check", "{}", quiet=True)
)
def portable_document_format() -> bytes:
    """A blank page."""
    return pdf(*BLANK_PAGE)


@fixture("document/rich_text_format.rtf", opens=written)
def rich_text_format() -> bytes:
    """A paragraph."""
    return b"{\\rtf1\\ansi\\deff0{\\fonttbl{\\f0 Arial;}}\\f0 Hello\\par}"


@fixture("document/uniform_office_format_text.uot", opens=written)
def uniform_office_format_text() -> bytes:
    """A paragraph."""
    text = node("字:句", "t0085", node("字:文本串", "t0109", "Hello", names="标识符"))
    body = node("字:主体", "t0016", node("字:段落", "t0051", text, names="标识符"))
    rules = node("字:公用处理规则", "t0000")
    return uniform_office("text", node("uof:文字处理", "u0047", rules, body))


# Packages


@fixture("document/office_open_xml_document.docx", opens=written)
def office_open_xml_document() -> bytes:
    """A paragraph."""
    namespace = f"{OPEN_XML}/wordprocessingml/2006/main"
    text = "<w:p><w:r><w:t>Hello</w:t></w:r></w:p>"
    kind = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
    body = f'{XML}<w:document xmlns:w="{namespace}"><w:body>{text}</w:body></w:document>'
    return open_package(
        {"word/document.xml": (kind, body)},
        {"_rels/.rels": relationships({"word/document.xml": "officeDocument"})},
    )


def open_document_text(suffix: str) -> bytes:
    """Returns an OpenDocument text with a paragraph, `suffix` being the end of its media type."""
    attribute = ' text:global="true"' if "master" in suffix else ""
    return open_document(
        f"application/vnd.oasis.opendocument.text{suffix}",
        f"<office:text{attribute}><text:p>Hello</text:p></office:text>",
    )


for name, suffix in (
    ("opendocument_text.odt", ""),
    ("opendocument_text_template.ott", "-template"),
    ("opendocument_text_master.odm", "-master"),
    ("opendocument_text_master_template.otm", "-master-template"),
):
    fixture(f"document/{name}", opens=written)(partial(open_document_text, suffix))


for name, suffix in (
    ("sun_xml_writer.sxw", ""),
    ("sun_xml_writer_template.stw", ".template"),
    ("sun_xml_writer_global.sxg", ".global"),
):
    fixture(f"document/{name}", opens=written)(
        partial(
            open_office,
            f"application/vnd.sun.xml.writer{suffix}",
            "text",
            "<text:p>Hello</text:p>",
        )
    )


def xml_paper_specification(schema: str) -> bytes:
    """Returns a document of one black page."""

    def part(name: str, content: str, attributes: str = "") -> tuple[str, str]:
        kind = f"application/vnd.ms-package.xps-{name.lower()}+xml"
        return kind, f'{XML}<{name} xmlns="{schema}"{attributes}>{content}</{name}>'

    black = '<Path Data="M 0,0 H 9 V 9 H 0 Z" Fill="#000000"/>'
    return open_package(
        {
            "FixedDocSeq.fdseq": part(
                "FixedDocumentSequence", '<DocumentReference Source="/Documents/1/FixedDoc.fdoc"/>'
            ),
            "Documents/1/FixedDoc.fdoc": part(
                "FixedDocument", '<PageContent Source="/Documents/1/Pages/1.fpage"/>'
            ),
            "Documents/1/Pages/1.fpage": part(
                "FixedPage", black, ' Width="9" Height="9" xml:lang="en"'
            ),
        },
        {"_rels/.rels": relationships({"/FixedDocSeq.fdseq": f"{schema}/fixedrepresentation"})},
    )


# The namespaces of Microsoft and of the standard ECMA-388
for name, schema in (
    ("openxps_1.xps", "http://schemas.microsoft.com/xps/2005/06"),
    ("openxps_2.oxps", "http://schemas.openxps.org/oxps/v1.0"),
):
    code = "import pymupdf; page = pymupdf.open(path, filetype='xps')[0]"
    reader = python(f"{code}\nassert page.get_pixmap().pixel(3, 3) == (0, 0, 0)", "pymupdf")
    fixture(f"document/{name}", opens=reader)(partial(xml_paper_specification, schema))


def scribus(path: Path) -> None:
    """Checks that Scribus opens a publication and finds the text of its frame."""
    code = "import scribus, sys\nscribus.openDoc(sys.argv[1])\n"
    code += "print(*[scribus.getAllText(item[0]) for item in scribus.getPageItems()], flush=True)"
    with tempfile.TemporaryDirectory() as directory:
        script = Path(directory, "text.py")
        script.write_text(code)
        command("scribus", "-g", "-ns", "-py", str(script), "{}", output="Hello")(path)


@fixture("document/indesign_markup_language.idml", opens=scribus)
def indesign_markup_language() -> bytes:
    """A frame with a text, on a page."""
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    packaging = "http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging"
    names = f'xmlns:idPkg="{packaging}" DOMVersion="8.0"'

    def part(kind: str, content: str) -> str:
        return f"{head}<idPkg:{kind} {names}>{content}</idPkg:{kind}>"

    version = 'style="50" type="document" readerVersion="6.0" featureSet="257" product="8.0(370)"'
    points = "".join(
        f'<PathPointType Anchor="{at}" LeftDirection="{at}" RightDirection="{at}"/>'
        for at in ("0 0", "0 72", "72 72", "72 0")
    )
    path = f"<PathPointArray>{points}</PathPointArray>"
    path = f'<GeometryPathType PathOpen="false">{path}</GeometryPathType>'
    matrix = 'ItemTransform="1 0 0 1 0 0"'
    frame = (
        f'<TextFrame Self="frame" ParentStory="story" ContentType="TextType" {matrix}>'
        f"<Properties><PathGeometry>{path}</PathGeometry></Properties></TextFrame>"
    )
    page = f'<Page Self="page" Name="1" GeometricBounds="0 0 72 72" {matrix}/>'
    text = "<CharacterStyleRange><Content>Hello</Content></CharacterStyleRange>"
    text = f"<ParagraphStyleRange>{text}</ParagraphStyleRange>"
    return zip_file(
        {
            "mimetype": "application/vnd.adobe.indesign-idml-package",
            "designmap.xml": f"{head}<?aid {version} ?>\n"
            f'<Document {names} Self="document" StoryList="story">'
            '<idPkg:Spread src="Spreads/Spread_spread.xml"/>'
            '<idPkg:Story src="Stories/Story_story.xml"/></Document>',
            "Spreads/Spread_spread.xml": part(
                "Spread", f'<Spread Self="spread" PageCount="1">{page}{frame}</Spread>'
            ),
            "Stories/Story_story.xml": part("Story", f'<Story Self="story">{text}</Story>'),
        }
    )


# Binary formats


@fixture(
    "document/adobe_indesign_document.indd",
    # This command is that of https://github.com/storytold/indd-utils
    opens=command("indd", "convert", "{}", "converted.idml", quiet=True),
)
def adobe_indesign_document() -> bytes:
    """A frame with a text, on a page, for InDesign CS6.

    The layout of its database is private, and known only from the analysis of real files, except
    the checksums of the pages, which are missing. It takes nine pages of 4,096 bytes: two headers
    that are updated in turn, two tables of pages, three lists of objects, the objects themselves
    and the metadata.
    """
    text = "Hello\r"

    def numbers(*values: int) -> bytes:
        return pack(f"<{len(values)}I", *values)

    def several(*values: int) -> bytes:
        return numbers(len(values), *values)

    def string(value: str) -> bytes:
        # Type, script, length, then the number of characters of one byte, with a flag
        return pack("<BBHH", 2, 0, len(value), 1 << 14 | len(value)) + value.encode()

    def layer(name: str) -> dict[int, bytes]:
        # Locked, visible, printable, guides locked, unknown field, color (none), shown, unknown
        # fields, name, no text wrapped around what is hidden
        fields = pack("<5HI2HB", 0, 1, 1, 0, 1, 0, 1, 1, 0)
        return {0x304: fields + string(name) + zeros(2)}

    def style(kind: int, name: str) -> dict[int, bytes]:
        # Next style, parent and unknown fields, kind, not imported, standard name
        return {0x230: zeros(20) + pack("<HHB", kind, 0, 1) + string(name)}

    def runs(kind: int, strand: int, value: bytes) -> dict[int, bytes]:
        # Kind, strand, number of runs, size of the run, its length and its value, whole length
        fields = pack("<IIHII", kind, strand, 1, len(value) + 4, len(text))
        return {0x262: fields + value + numbers(len(text))}

    matrix = pack("<6d", 1, 0, 0, 1, 0, 0)
    # Number of paths and of points, then the type (corner) and the place of each one, closed path
    corners = [pack("<Idd", 2, x, y) for x, y in ((0, 0), (0, 72), (72, 72), (72, 0))]
    path = numbers(1, 4) + b"".join(corners) + zeros(2)
    # Classes of the objects, which are numbered from 1, and their properties
    objects = [
        # Document: layers, current one, spreads, stories, story of the XML structure (none)
        (
            0xE01,
            {
                0x301: several(2, 3),
                0x313: numbers(3),
                0x501: several(4),
                0x222: several(8) + several(),
            },
        ),
        (0x302, layer("Pages")),
        (0x302, layer("Layer 1")),
        # Spread: itself, its parent (none) and its layers
        (0x501, {0x503: numbers(4, 0) + several(5, 6)}),
        # Its layers: layer of the document, then the spread, the parent and the content
        (0x301, {0x302: pack("<IH", 2, 0), 0x303: numbers(4, 4) + several(7)}),
        (0x301, {0x302: pack("<IH", 3, 0), 0x303: numbers(4, 4) + several(9)}),
        # Page: position and sides
        (0x50F, {0x5CC: matrix, 0x5DD: pack("<4d", 0, 0, 72, 72)}),
        # Story: length, unknown field, strands
        (0x201, {0x223: pack("<IHI", len(text), 1, 13) + several(14, 15)}),
        # Frame of the text: position, path, then the spread, the parent and the content
        (0x6201, {0x151: matrix, 0x162B: path, 0x15B: numbers(4, 6) + several(10)}),
        (0x263, {0x15B: numbers(4, 9) + several(11)}),
        # Its column, and the list of the columns of the story
        (0x227, {0x15B: numbers(4, 10) + several(), 0x220: numbers(12)}),
        (0x228, {0x205: numbers(8) + several(11)}),
        # Strands: number of parts, length and object of the part
        *[
            (kind, {0x261: pack("<HII", 1, len(text), part)})
            for kind, part in ((0x236, 16), (0x235, 17), (0x234, 18))
        ],
        # Paragraph: style, attributes (none), number of paragraphs and their lengths
        (0x27F, runs(0x204, 13, pack("<IHHI", 19, 0, 1, len(text)))),
        (0xCA17, runs(0x203, 14, pack("<IH", 20, 0))),
        (0xCA18, runs(0x202, 15, pack("<H", 1 << 14 | len(text)) + text.encode())),
        (0x205, style(1, "NormalParagraphStyle")),
        (0x205, style(0, "[No character style]")),
    ]

    records, offsets, places, classes = b"", [], b"", b""
    for number, (kind, properties) in enumerate(objects, 1):
        data = b"".join(numbers(key, len(value)) + value for key, value in properties.items())
        # Part, object, slot and size, page of the records
        places += numbers(1, number, number << 16 | len(data), 4)
        classes += numbers(0, number, kind, 0)
        offsets.append(len(records))
        data = align(data, 4)
        # Size and slot
        records += pack("<HH", len(data) + 4, number) + data
    count, capacity = len(objects), 32
    # Each free slot gives the next one
    slots = numbers(*reversed([*offsets, *range(count + 2, capacity + 1), 0]))
    # Number of slots, used ones, first free one, end of the records, free space
    free = 4060 - len(slots) - len(records)
    slots += numbers(capacity, count, count + 1, len(records), free, 0)

    def page(kind: int, number: int, content: bytes) -> bytes:
        return content.ljust(4084, b"\0") + numbers(kind, number, 0)

    def table(kind: int, number: int, full: int, *pages: int) -> bytes:
        # Number of entries that are not full, map of these entries, then the pages
        entries = (1 << 989) - (1 << full)
        return page(
            kind, number, numbers(989 - full) + entries.to_bytes(124, "little") + numbers(*pages)
        )

    pages = [
        # Directory of the tables that number the pages, then its only table
        table(4, 2, 0, 3),
        table(5, 3, 5, 0, 4, 5, 6, 7),
        # Places of the objects, their classes, then the objects without a class (none)
        page(6, 1, numbers(count) + places),
        page(6, 2, numbers(count) + classes),
        page(6, 3, numbers(0)),
        page(9, 4, records.ljust(4084 - len(slots), b"\0") + slots),
    ]

    def header(update: int) -> bytes:
        # Signature, type, byte order, largest size of a record, version
        data = bytes.fromhex("0606edf5d81d46e5bd31efe7fe74b71d") + b"DOCUMENT"
        data += pack("<B3I", 1, 3952, 8, 0)
        # Number of the update, number of pages, directory
        data = data.ljust(0x108, b"\0") + pack("<Q8xI", update, len(pages) + 2)
        data = data.ljust(0x3A8, b"\0") + numbers(2)
        # Lists of the objects and number of their entries
        data = data.ljust(0xB7C, b"\0") + pack("<3I3Q", 1, 2, 3, count, count, 0)
        return data.ljust(4096, b"\0")

    metadata = (
        '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">'
        "<dc:format>application/x-indesign</dc:format></rdf:Description></rdf:RDF></x:xmpmeta>"
        '<?xpacket end="w"?>'
    ).encode()
    metadata = numbers(len(metadata)) + metadata
    # Object, class, size, checksum (none), between the markers of the start and of the end
    fields = numbers(0x80000001, 0xC0000000, len(metadata), 0xFFFFFFFF)
    metadata = bytes.fromhex("de39397951884b6c8e63eef8aee0dd38") + fields + metadata
    metadata += bytes.fromhex("fdcedb70f7864b4fa4d3c728b3417106") + fields
    return header(1) + header(2) + b"".join(pages) + align(metadata, 4096)


@fixture("document/djvu_1.djvu", opens=command("ddjvu", "-format=ppm", "{}", "page.ppm"))
def djvu_page() -> bytes:
    """A blank page."""
    # Width, height, version, then resolution, gamma and orientation
    page = pack(">HHBB", 9, 9, 24, 0) + pack("<HBB", 300, 22, 1)
    return b"AT&T" + iff(b"DJVU", riff_chunk(b"INFO", page, ">"))


@fixture(
    "document/djvu_2.djvu",
    opens=command("ddjvu", "-format=ppm", "-page=2", "{}", "page.ppm"),
    tool="djvm",
)
def djvu_document() -> bytes:
    """Two blank pages, after a directory that DjVuLibre compresses."""
    with tempfile.TemporaryDirectory() as directory:
        Path(directory, "page.djvu").write_bytes(djvu_page())
        run(["djvm", "-c", "document.djvu", "page.djvu", "page.djvu"], directory)
        return Path(directory, "document.djvu").read_bytes()


@fixture("document/microsoft_word_document.doc", opens=written)
def microsoft_word_document() -> bytes:
    """A paragraph.

    It exceeds 4,096 bytes because its header takes 900 bytes, the preferences 500 and the
    properties of the text and of the paragraph a page of 512 bytes each.
    """
    text = b"Hello\r"
    start, end = 900, 900 + len(text)

    # Name, size and style of the paragraph, size of the properties of the text, twice their font
    style = pack("<H", 6) + wide("Normal\0") + pack("<HH", 2, 0) + pack("<HHH", 4, 0x4A43, 24)
    # Identifier, kind (paragraph) without parent, number of property lists, size, flags
    style = pack("<5H", 0, 0xFFF1, 2, len(style) + 10, 0) + style
    # Size of the header, styles, size of their fixed part, flags, limits of the built-in ones,
    # fonts, then the size of each style, 0 for the missing ones
    styles = pack("<10H", 18, 15, 10, 1, 91, 15, 0, 0, 0, 0)
    styles += pack("<H", len(style)) + style + zeros(28)
    # Pitch and family, weight, character set, other name, class, scripts and the name
    font = pack("<BHBB", 0x26, 400, 0, 0) + bytes.fromhex("020b0604020202020204")
    font += pack("<6I", 1, 0, 0, 0, 1, 0) + wide("Arial\0")
    tables = {
        1: styles,
        # Limits of the section, then offset of its properties, which are empty
        6: pack("<IIHIHI", 0, len(text), 0, end, 0, 0),
        # Limits of the text, number of the page of its properties, then of the paragraph
        12: pack("<III", start, end, 2),
        13: pack("<III", start, end, 3),
        # Number of fonts, size of their extra data, size of the font
        15: pack("<HHB", 1, 0, len(font)) + font,
        # Preferences, of which only the distance between tabulations is set
        31: zeros(10) + pack("<H", 720) + zeros(488),
        # Names of the author, of the template and so on, all empty
        32: pack("<HHH", 0xFFFF, 18, 0) + zeros(36),
        # Pieces: type and size of the table, limits, flags, offset of the characters of one byte
        33: pack("<BI", 2, 16) + pack("<IIHIH", 0, len(text), 0, start * 2 | 1 << 30, 0),
    }
    table = locations = b""
    for index in range(93):
        data = tables.get(index, b"")
        locations += pack("<II", len(table) if data else 0, len(data))
        table += align(data, 2)

    # Identifier, version, language, flags (second table), older version, limits of the text
    header = pack("<7H", 0xA5EC, 0xC1, 0, 0x409, 0, 0x1200, 0xBF) + zeros(10)
    header += pack("<II", start, end)
    # Three lists of fields, after their number: languages, sizes, then offsets and sizes
    header += pack("<15H", 14, *[0] * 13, 0x409)
    header += pack("<H22I", 22, 2048, 0, 0, len(text), *[0] * 18)
    header += pack("<H", 93) + locations + zeros(2)
    # Limits of the run, half the offset of its properties: none, then their size and the style
    characters = property_page(pack("<IIB", start, end, 0), size=512)
    paragraphs = property_page(pack("<IIB", start, end, 253), b"\0\1" + zeros(3), 512)
    main = align(header + text + zeros(2), 512) + characters + paragraphs
    class_id = "00020906-0000-0000-c000-000000000046"
    return compound_file({"WordDocument": main, "1Table": table}, class_id)


@fixture(
    "document/microsoft_works_word_processor_1.wps",
    # The font comes from the last table of the file
    opens=command("wps2raw", "{}", output="font-name: Elite)\n          insertText(text: Hello)"),
)
def microsoft_works2_word_processor() -> bytes:
    """A line of text, for DOS."""
    text = b"Hello\r\n"
    start, end = 256, 256 + len(text)
    # Length, attributes, given fields (font and size), font, underline, twice the size
    font = pack("<6B", 5, 0, 0x18, 0, 0, 24)
    # Limits of the run, offset of its properties
    characters = property_page(pack("<IIB", start, end, 127 - len(font)), font)
    paragraphs = property_page(pack("<IIB", start, end, 0))
    # Limits of the text, number of the page of its properties, then of those of its paragraphs
    tables = pack("<IIH", start, end, 3) + pack("<IIH", start, end, 4)
    # Number, class and length of the name of the font
    tables += pack("<BBB", 0, 0, 5) + b"Elite"
    body = align(text, 128) + characters + paragraphs + tables

    # Version, signature, program, unknown fields, 16 times the code page, unknown field, distance
    # between tabulations, unknown field
    header = pack("<BBH12xH2xH4x", 1, 0xFE, 0x4755, 437 << 4, 720)
    # Start of the text, ends of the heading, of the footing and of the text, size of the file
    header += pack("<5I", start, start, start, end, 256 + len(body))
    # Offsets and sizes: both tables, headings, notes, bookmarks and links (none), fonts
    header += pack("<IHIH36xIH", 640, 10, 650, 10, 660, 8)
    # Margins, height, width, first page, unknown fields, margins of the heading and of the footing
    header += pack("<6H", 1440, 1440, 1800, 1800, 15840, 12240) + pack("<3H2H", 1, 0, 0, 720, 720)
    return header.ljust(256, b"\0") + body


def listing(*items: bytes) -> bytes:
    """Returns a list in the text of Works 8 and of Publisher."""
    offsets = data = b""
    for item in items:
        offsets += pack("<I", 4 * len(items) + len(data))
        data += item
    # Size, number of items, unknown fields
    return pack("<II12x", len(offsets + data), len(items)) + offsets + data


def quill(signature: bytes, version: int, *others: tuple[str, str, bytes]) -> bytes:
    """Returns the text of Works 8, whose container is also that of Publisher.

    `others` holds the names, the types and the contents of more chunks.
    """
    text = wide("Hello\r")
    # The first chunks are two pages of 512 bytes, after a header of the same size
    start, end = 0x600, 0x600 + len(text)

    def page(properties: bytes) -> bytes:
        # Number of runs, flag, limits of the run, offset of its properties (0 for none)
        offset = 512 - len(properties) if properties else 0
        run = pack("<HHIIH", 1, 1, start, end, offset)
        return run.ljust(512 - len(properties), b"\0") + properties

    # Size of the record, unknown field, then the size of the font in 12700ths of a point
    size = pack("<HHHI", 10, 0, 0x220C, 12 * 12700)
    # Length and name of the font, unknown field
    font = pack("<H", 7) + wide("Courier") + zeros(4)
    chunks = [
        ("FDPP", "FDPP", page(b"")),
        ("FDPC", "FDPC", page(size)),
        ("TEXT", "TEXT", text),
        # Number of runs, size of their data, flags, limits of the run, then its page
        ("BTEP", "PLC ", pack("<6I", 1, 4, 0, 0, end, 0x200)),
        ("BTEC", "PLC ", pack("<6I", 1, 4, 0, 0, end, 0x400)),
        ("FONT", "FONT", listing(font)),
        # Number of texts, size of their data, flags, lengths, then a record: main text
        ("STRS", "PLC ", pack("<5I", 1, 8, 0, 6, 0) + pack("<HHHI", 10, 0, 0x2200, 1)),
        *others,
    ]
    index = data = b""
    names: list[str] = []
    for name, kind, content in chunks:
        # Size of the entry, name, number among those of this name, unknown fields, type, place
        fields = names.count(name), 1, 0, kind.encode(), 512 + len(data), len(content)
        index += pack("<H4sHHH4sII", 24, name.encode(), *fields)
        names.append(name)
        data += content
    # Unknown field, version, number of chunks, unknown fields, end of the file
    header = signature + pack("<6HI", 4, version, len(chunks), 0x300, 0x200, 0, 512 + len(data))
    # Size of the index, number of its entries, offset of the next one (none)
    header += pack("<HHI", 0x1F8, len(chunks), 0xFFFFFFFF) + index
    return header.ljust(512, b"\0") + data


@fixture(
    "document/microsoft_works_word_processor_2.wps", opens=command("wps2text", "{}", output="Hello")
)
def microsoft_works8_word_processor() -> bytes:
    """A paragraph, on a page whose left and right margins are given."""
    margins = pack("<HHI", 0, 0x2203, 1143000) + pack("<HI", 0x2205, 1143000)
    properties = "DOP ", "DOP ", pack("<H", 2 + len(margins)) + margins
    class_id = "0ea45ab2-9e0a-11d1-a407-00c04fb932ba"
    return compound_file({"CONTENTS": quill(b"CHNKWKS ", 8, properties)}, class_id)


@fixture("document/microsoft_write.wri", opens=command("wps2text", "{}", output="Hello"))
def microsoft_write() -> bytes:
    """A paragraph."""
    text = b"Hello"
    end = 128 + len(text)
    # Length, reserved field, attributes, twice the size
    font = pack("<4B", 3, 1, 0, 20)
    # Limits of the run, offset of its properties, counted from the fifth byte. The paragraph ends
    # after an implied line break
    characters = property_page(pack("<IIH", 128, end, 123 - len(font)), font)
    paragraphs = property_page(pack("<IIH", 128, end + 2, 0xFFFF))
    # Number of fonts, then the length, the family and the name of the first one, end of the list
    fonts = pack("<HHB", 1, 7, 0x20) + b"Arial\0" + zeros(2)
    # Signature, type, program, reserved fields, end of the text
    header = pack("<HHH8xI", 0xBE31, 0, 0xAB00, end)
    # Pages of the paragraphs, then of the notes, sections, pages and fonts, number of pages
    header += pack("<6H66xH", 3, 4, 4, 4, 4, 4, 5)
    return b"".join(align(part, 128) for part in (header, text, characters, paragraphs, fonts))


@fixture(
    "document/microsoft_publisher_document.pub", opens=command("pub2raw", "{}", output="Hello")
)
def microsoft_publisher_document() -> bytes:
    """A text box, on a page of 3 by 2 inches.

    It exceeds 4,096 bytes because its objects are numbered from 256, which takes as many empty
    entries in their directory, and because its text alone takes three pages of 512 bytes.
    """
    inch = 914400

    def short(identifier: int, kind: int, value: int) -> bytes:
        return pack("<BBH", identifier, kind, value)

    def number(identifier: int, kind: int, value: int) -> bytes:
        return pack("<BBI", identifier, kind, value)

    def sized(*content: bytes) -> bytes:
        data = b"".join(content)
        return pack("<I", len(data) + 4) + data

    def block(identifier: int, kind: int, *content: bytes) -> bytes:
        return bytes([identifier, kind]) + sized(*content)

    # Kinds of the objects, numbers of their parents and their properties
    objects = [
        # Document: list of its pages, then their width and their height
        (
            0x44,
            None,
            [
                block(2, 0xA0, number(0, 0x70, 0x101)),
                block(0x12, 0x88, number(1, 0x20, 3 * inch), number(2, 0x20, 2 * inch)),
            ],
        ),
        # Page: list of its shapes
        (0x43, 0x100, [block(2, 0xA0, number(0, 0x70, 0x102))]),
        # Shape: number of its text, width, height
        (1, 0x101, [number(0x27, 0x20, 1), number(0xAA, 0x20, inch), number(0xAB, 0x20, inch)]),
    ]
    start, body, directory = 42, b"", b"\0\x78" * 256
    for kind, parent, properties in objects:
        fields = short(2, 0x18, kind) + number(4, 0xB8, start + len(body))
        fields += number(5, 0x68, parent) if parent else b""
        directory += block(0, 0x88, fields)
        body += sized(*properties)
    # Next number, last one, directory
    trailer = sized(number(1, 0x20, 0x103), number(2, 0x20, 0x102), block(3, 0x90, directory))
    # Signature, size of the header, unknown fields, size of the file, offset of the directory
    end = start + len(body)
    header = pack("<4HI14xI12x", 0xACE8, 0x2C, 1000, 0x105, end + len(trailer), end)

    # Sides of the text box, from the center of the page
    sides = enumerate((-inch, -inch // 2, inch, inch // 2), 0x2001)
    records = {
        0xF010: b"".join(pack("<Hi", side, position) for side, position in sides),
        # Number of the shape, then of its text
        0xF011: pack("<HI", 0x6801, 0x102),
        0xF00D: pack("<HI", 0x2001, 1),
    }
    box = [atom(kind, sized(data), 21, 10) for kind, data in records.items()]
    # Number and flags of each shape, the first one being the group of all of them
    group = container(
        0xF004,
        atom(0xF009, zeros(16), version=1),
        atom(0xF00A, pack("<II", 0x400, 5), version=2),
    )
    box = container(0xF004, atom(0xF00A, pack("<II", 0x401, 0xA00), 202, 2), *box)
    # Last shape, clusters plus 1, shapes, drawings, then the drawing and the size of the cluster
    drawing = container(0xF000, atom(0xF006, pack("<6I", 0x402, 2, 2, 1, 1, 2))) + pack("<I", 1)
    # Number of shapes and last one
    summary = atom(0xF008, pack("<II", 2, 0x401), 1)
    drawing += container(0xF002, summary, container(0xF003, group, box)) + zeros(4)

    text = quill(
        b"CHNKINK ",
        7,
        # Names of the styles, then properties of the text and of the paragraphs, all empty
        ("STSH", "STSH", listing(pack("<Hi", 0, -1))),
        ("STSH", "STSH", listing(pack("<HI", 0, 4), pack("<HI", 0, 4))),
        # Last number, number of texts, number of the text
        ("SYID", "SYID", pack("<III", 1, 1, 1)),
    )
    return compound_file(
        {
            "Contents": header + body + trailer,
            "Quill": {"QuillSub": {"CONTENTS": text}},
            "Escher": {"EscherStm": drawing},
        },
        "00021201-0000-0000-00c0-000000000046",
    )


@fixture("document/starwriter.sdw", opens=command("sd2text", "{}", output="Hello"))
def starwriter() -> bytes:
    """A paragraph, for StarWriter 5."""

    def record(kind: bytes, *content: bytes) -> bytes:
        data = b"".join(content)
        return kind + (len(data) + 4).to_bytes(3, "little") + data

    text, style = b"Hello", b"Standard"
    # Signature, size of the header, version, flags (no layout), flags of the document
    header = b"SW5HDR" + pack("<BBHHII", 0, 46, 0x217, 1, 0, 0) + zeros(24)
    # Character set (Windows-1252), system, date and time in decimal digits
    header += pack("<BBII", 1, 0, 2026_01_01, 0)
    # Character set and number of the names of the styles, then the number and size of the name
    names = record(b"!", pack("<BHHH", 1, 1, 0x800, len(style)), style)
    # Size of the fields, style, style of a condition (none), size of the text
    paragraph = record(b"T", pack("<BHHH", 4, 0, 0xFFFE, len(text)), text)
    # Size of the field, number of paragraphs
    content = record(b"N", pack("<BI", 4, 1), paragraph) + record(b"Z")
    return star_office(
        "Text",
        "StarWriter 5.0",
        "c20cf9d1-85ae-11d1-aab4-006097da561a",
        {"StarWriterDocument": header + names + content},
    )


def wordperfect(version: int) -> bytes:
    """Returns a WordPerfect document with a paragraph."""

    def name(text: str) -> bytes:
        return wide(f"{text}\0")

    # Average width, ascender, height of the lowercase letters, descender, slant, family (Courier)
    font = pack("<6H", 60, 0x1E14, 0x170C, 0x0A8C, 0, 1)
    # Script, characters, width, weight, attributes, characteristics, serifs, filler, type, source
    font += pack("<10B", 1, 0, 0x70, 0x60, 0, 0x25, 0, 0, 0, 0x10)
    font += pack("<H", len(name("Courier"))) + name("Courier")
    title = name("Document")
    # Number of children, next style (none), number of texts, their offset and their sizes
    style = pack("<HHHIIIII", 1, 0, 4, 32 + 2 * len(title), 0, 0, 0, 0)
    # Type (open), flags (system), number, offset of the description, name and description
    style += pack("<BBHH", 1, 2, 1, 32 + len(title)) + title * 2
    packets = [
        (8, 0x55, font),
        # First font: number of children, the font, size in 3600ths of an inch
        (9, 0x25, pack("<HHH", 1, 1, 600)),
        (11, 0x30, style),
    ]
    # Flags, reserved byte, number of entries with this one
    index, data = pack("<BBH10x", 2, 0, len(packets) + 1), b""
    start = 512 + 14 * (len(packets) + 1)
    for flags, kind, packet in packets:
        # Flags, type, number of functions that use it, then of the hidden ones, size, offset
        index += pack("<BBHHII", flags, kind, 1, 0, len(packet), start + len(data))
        data += packet

    def function(kind: int, flags: int, content: bytes) -> bytes:
        size = len(content) + 8
        return pack("<BBHB", 0xDD, kind, size, flags) + content + pack("<HB", size, 0xDD)

    # The initial style surrounds what precedes the text: number of packets, then those of the
    # style, size of the other fields, hash. The end of the paragraph is a single byte
    text = function(10, 0x83, pack("<BHHHB", 1, 3, 3, 1, 33)) + function(11, 3, pack("<HB", 0, 4))
    text += b"Hello\xcc"
    # Signature, offset of the text, product, type (document), version, key (none), offset of the
    # index, unknown field, size of the file
    offset = start + len(data)
    header = b"\xffWPC" + pack("<IBBBBHH", offset, 1, 10, 2, version, 0, 512)
    header += pack("<II", 5, offset + len(text))
    return header.ljust(512, b"\0") + index + data + text


@fixture("document/wordperfect_document_1.wpd", opens=command("wpd2text", "{}", output="Hello"))
def wordperfect6_document() -> bytes:
    """A paragraph, for WordPerfect 6."""
    return wordperfect(1)


@fixture("document/wordperfect_document_2.wpd", opens=command("wpd2text", "{}", output="Hello"))
def wordperfect8_document() -> bytes:
    """A paragraph, in the compound file that WordPerfect 7 and later can make."""
    return compound_file(
        {"PerfectOffice_MAIN": wordperfect(2), "PerfectOffice_OBJECTS": {}},
        "519873ff-2dad-0220-1937-0000929679cd",
    )
