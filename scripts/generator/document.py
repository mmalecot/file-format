"""Text documents."""

import hashlib
import tempfile
from collections import Counter
from functools import partial
from pathlib import Path
from zlib import crc32

from containers import (
    CREATOR,
    DATE,
    OPEN_XML,
    XML,
    align,
    compound_file,
    crc,
    guid,
    iff,
    open_document,
    open_package,
    pack,
    relationships,
    riff_chunk,
    zeros,
    zip_file,
)
from office import (
    atom,
    container,
    flat_open_document,
    iwork,
    iwork_text,
    iwork_xml,
    node,
    open_office,
    protobuf,
    reference,
    star_office,
    uniform_office,
)
from readers import bun, command, exported, libreoffice, python, run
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
    ("opendocument_global_text.odm", "-master"),
    ("opendocument_global_text_template.otm", "-master-template"),
):
    fixture(f"document/{name}", opens=written)(partial(open_document_text, suffix))


@fixture("document/opendocument_text_flat_xml.fodt", opens=written)
def opendocument_text_flat_xml() -> bytes:
    """A paragraph."""
    return flat_open_document("text", "<office:text><text:p>Hello</text:p></office:text>")


for name, suffix in (
    ("openoffice_org_xml_text_document.sxw", ""),
    ("openoffice_org_xml_text_document_template.stw", ".template"),
    ("openoffice_org_xml_master_document.sxg", ".global"),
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
    ("open_xml_paper_specification_1.xps", "http://schemas.microsoft.com/xps/2005/06"),
    ("open_xml_paper_specification_2.oxps", "http://schemas.openxps.org/oxps/v1.0"),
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


@fixture(
    "document/indesign_interchange.inx",
    # This command is that of https://github.com/rmraya/OpenXLIFF
    opens=exported(
        *("convert.sh", "-file", "{}", "-srcLang", "en", "-skl", "{directory}/document.skl"),
        *("-xliff", "{directory}/document.xlf"),
        output="document.xlf",
        text="<source>Hello</source>",
    ),
)
def indesign_interchange() -> bytes:
    """A page and a story, for InDesign CS2.

    Elements are the objects of the scripting model, in the order of the technical note of Adobe,
    and attributes their properties: a letter for the type (`o` is a reference), `_`, the value.
    """
    return b"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<?aid style="33" type="document" DOMVersion="4.0" featureSet="256" ?>
<docu Self="rc_d">
\t<colr clmd="e_prss" clsp="e_CMYK" clvl="x_4_D_0_D_0_D_0_D_100" pnam="c_Black" Self="rc_u1"/>
\t<csty pnam="k_[No character style]" Self="rc_u2"/>
\t<psty pnam="k_[No paragraph style]" Self="rc_u3"/>
\t<layr pnam="c_Layer 1" Self="rc_u4"/>
\t<sprd Self="rc_u5">
\t\t<page pnam="c_1" Self="rc_u6"/>
\t</sprd>
\t<cflo Self="rc_u7">
\t\t<txsr prst="o_u3" crst="o_u2" ptsz="U_12" font="c_Arial">
\t\t\t<pcnt>c_Hello</pcnt>
\t\t</txsr>
\t</cflo>
</docu>
"""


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


# Properties of an object of OneNote: their data, or the numbers of the objects or of the spaces
# that they reference. The bits 26 to 30 of an identifier give the type of its property
type Properties = dict[int, bytes | list[int]]

# A section, and the table of contents of the notebook that holds it, which is a directory
SECTION, NOTEBOOK = "microsoft_onenote_1.one", "microsoft_onenote_2.onetoc2"


def drawn(name: str) -> bytes:
    """Returns a GUID, which OneNote draws at random."""
    return hashlib.md5(name.encode()).digest()


def one_note(name: str, parent: bytes, *spaces: dict[int, tuple[int, Properties]]) -> bytes:
    """Returns a section of OneNote or, for the extension `onetoc2`, a table of contents.

    It holds spaces, made of objects that have a number, a type and properties. The first object of
    a space is the root of its content, and the second one of a section gives its metadata.
    """
    section = name.endswith(".one")
    identity, nil = drawn(name), pack("<qI", -1, 0)
    body = entries = b""

    def named(number: int) -> bytes:
        """Returns the identifier of an object, of a space or of its revision."""
        return identity + pack("<I", number)

    def store(data: bytes) -> bytes:
        """Adds data after the header, and returns their position and their size."""
        nonlocal body
        body += data
        return pack("<QI", 1024 + len(body) - len(data), len(data))

    def node(kind: int, data: bytes = b"", target: int = 0) -> bytes:
        """Returns a node, which can start with the position of an object (1) or of a list (2)."""
        # Type, size, format of the position (not compressed), its target, reserved bit
        return pack("<I", kind | 4 + len(data) << 10 | target << 27 | 1 << 31) + data

    def listed(*nodes: bytes) -> bytes:
        """Adds a list of nodes, and returns its position and its size."""
        nonlocal entries
        number = 16 + len(entries) // 8
        entries += pack("<II", number, len(nodes))
        # Signature, number of the list, rank of its only part, nodes, next part (none), end
        header = pack("<QII", 0xA4567AB1F5F7F4C4, number, 0)
        return store(header + b"".join(nodes) + nil + pack("<Q", 0x8BC215C38233BA4B))

    def references(properties: Properties, *types: int) -> list[int]:
        """Returns the numbers that the properties of the given types hold."""
        values = [value for key, value in properties.items() if key >> 26 & 31 in types]
        return [number for value in values for number in value]

    def declared(number: int, kind: int, properties: Properties, count: int) -> bytes:
        """Adds an object, and returns the node that declares it with the count of its users."""
        objects, others = references(properties, 8, 9), references(properties, 11)
        # Number of objects, whether it is the only list, objects, then number of spaces and spaces
        data = pack(f"<{1 + len(objects)}I", len(objects) | (not others) << 31, *objects)
        if others:
            data += pack(f"<{1 + len(others)}I", len(others), *others)
        data += pack(f"<H{len(properties)}I", len(properties), *properties)
        for key, value in properties.items():
            # The texts, the lists and so on come after their size
            data += pack("<I", len(value)) if key >> 26 & 31 in (7, 9, 11) else b""
            data += value if isinstance(value, bytes) else b""
        data = align(data, 8)
        # Whether it references objects and spaces
        flags = bool(objects) | bool(others) << 1
        if not section:
            fields = pack("<IIHB", number, kind & 0x3FF | flags << 16, 0, count)
            return node(0x2D, store(data) + fields, 1)
        fields = pack("<IIBB", number, kind, flags, count)
        # An object that never changes has a digest
        if kind >> 20 & 1:
            return node(0xC4, store(data) + fields + hashlib.md5(data).digest(), 1)
        return node(0xA4, store(data) + fields, 1)

    def revisions(space: int, objects: dict[int, tuple[int, Properties]]) -> bytes:
        """Adds the only revision of a space, and returns the position and the size of its list."""
        roots = [*objects][: 1 + section]
        counts = Counter(roots)
        for _, properties in objects.values():
            counts.update(references(properties, 8, 9))
        # Table of the GUIDs that complete the numbers: start, rank and only GUID, end
        nodes = [node(0x22) if section else node(0x21, b"\0"), node(0x24, zeros(4) + identity)]
        nodes.append(node(0x28))
        nodes += [declared(number, *fields, counts[number]) for number, fields in objects.items()]
        # Identifier, previous revision (none), role (1), not encrypted
        if section:
            start = node(0x1E, named(space) + zeros(20) + pack("<IH", 1, 0))
            group = listed(node(0xB4, named(space)), *nodes, node(0xB8))
            # Changes of the counts (none), then their checksum
            checksum = crc32(b"".join(pack("<I", counts[number]) for number in objects))
            changes = node(0x84, nil + pack("<III", 0, 0, checksum), 1)
            nodes = [node(0xB0, group + named(space), 2), changes]
            nodes += [node(0x5A, named(root) + pack("<I", i)) for i, root in enumerate(roots, 1)]
        else:
            # The same fields, with a date that is not used
            start = node(0x1B, named(space) + zeros(20) + pack("<QIH", 0, 1, 0))
            nodes += [node(0x59, pack("<II", root, i)) for i, root in enumerate(roots, 1)]
        return listed(node(0x14, named(space) + zeros(4)), start, *nodes, node(0x1C))

    # List of the spaces, each of which has a list for its revisions, then the root one
    nodes = []
    for space, objects in enumerate(spaces, 1):
        manifest = listed(node(0x0C, named(space)), node(0x10, revisions(space, objects), 2))
        nodes.append(node(8, manifest + named(space), 2))
    root = listed(*nodes, node(4, named(1)))
    # The only transaction: numbers of the lists and of their nodes, then checksum
    checksum = crc32(entries) if section else crc(entries, 32, 0xAF)
    log = store(entries + pack("<II", 1, checksum) + nil)

    if section:
        kind, version = "7b5c52e4-d88c-4da7-aeb1-5378d02996d3", 42
    else:
        kind, version = "43ff2fa1-efd9-4c76-9ee2-10ea5722765f", 27
    # Type, identifier, previous version of the format (none), format
    header = guid(kind) + identity + zeros(16) + guid("109add3f-911b-49f5-a5d0-1791edc8aed8")
    # Versions of the programs that wrote and that can read it, then number of transactions among
    # the null fields of the previous version of the format
    header += pack("<4I", *[version] * 4) + pack("<8xi4xI12xi12x", -1, 1, -1)
    # Identifier of the notebook, checksum of the name, digests of the objects (none), transactions
    header += parent + pack("<I", crc32(wide(f"{name}\0"))) + nil + log
    # Spaces, unused blocks (none), size of the file, size of the unused blocks
    header += root + nil + pack("<QQ", 1024 + len(body), 0)
    # Identifier and number of the last change, identifier of the last change of the content
    header += drawn("change") + pack("<Q", 1) + drawn("change of the content")
    return header.ljust(1024, b"\0") + body


@fixture(
    f"document/{SECTION}",
    opens=python(
        "from aspose.note import Document, Page, RichText;"
        "pages = Document(path).GetChildNodes(Page);"
        "print([[text.Text for text in page.GetChildNodes(RichText)] for page in pages])",
        "aspose-note-foss",
        output="[['Hello']]",
    ),
)
def microsoft_onenote() -> bytes:
    """A section with a page, which holds a paragraph."""
    # Seconds since 1980, then intervals of 100 nanoseconds since 1601
    changed = {0x14001D7A: pack("<I", DATE - 315_532_800)}
    created = {0x18001C65: pack("<Q", (DATE + 11_644_473_600) * 10_000_000)}
    # Versions of the content that a program needs to read and to change it
    versions = {0x14001D82: pack("<I", 40), 0x1400348B: pack("<I", 40)}
    english = 0x409
    return one_note(
        SECTION,
        drawn(NOTEBOOK),
        {
            # Section: identifier, series of pages
            10: (0x60007, {0x1C001C30: drawn("section"), 0x24001C20: [12], **created}),
            # Metadata of the section: color
            11: (0x20031, {**versions, 0x14001CBE: pack("<I", 0x808080)}),
            # Series of pages: identifier, spaces of the pages
            12: (0x60008, {0x1C001C30: drawn("series"), 0x2C001D63: [2], **created}),
        },
        {
            # Content of the space: page
            20: (0x60037, {0x24001C1F: [22]}),
            # Metadata of the page: identifier, title
            21: (
                0x20030,
                {0x1C001C30: drawn("page"), 0x1C001CF3: wide("Fixture\0"), **versions, **created},
            ),
            # Page: elements, title, margins (in half-inches), outlines that do not overlap
            22: (
                0x6000B,
                {
                    **changed,
                    0x24001C20: [23],
                    0x1C001D3C: wide("Fixture\0"),
                    **{0x14001C4C + side: pack("<f", 1) for side in range(4)},
                    0x88001CDC: b"",
                },
            ),
            # Outline: paragraphs, their level, height and width, number and size of the
            # indentations, alignment, position
            23: (
                0x6000C,
                {
                    **changed,
                    0x24001C20: [24],
                    0x0C001C03: b"\1",
                    0x14001C1C: pack("<f", 1),
                    0x14001C1B: pack("<f", 10),
                    0x1C001C12: pack("<If", 1, 0),
                    0x0C001C13: b"\0",
                    0x14001C14: pack("<f", 1),
                    0x14001C15: pack("<f", 1),
                },
            ),
            # Paragraph: content, level of its children, first and last authors, creation
            24: (
                0x6000D,
                {
                    **changed,
                    0x24001C1F: [25],
                    0x0C001C03: b"\1",
                    0x20001D78: [26],
                    0x20001D79: [26],
                    0x14001D09: changed[0x14001D7A],
                },
            ),
            # Text: styles of its runs, style of the paragraph, characters, language
            25: (
                0x6000E,
                {
                    **changed,
                    0x24001E13: [28],
                    0x2000342C: [27],
                    0x1C001C22: wide("Hello\0"),
                    0x10001CFE: pack("<H", english),
                },
            ),
            # Name of the author, identifier of the style, language of the run
            26: (0x120001, {0x1C001D75: wide(f"{CREATOR}\0")}),
            27: (0x12004D, {0x1C00345A: wide("p\0")}),
            28: (0x12004D, {0x14001C3B: pack("<I", english)}),
        },
    )


# Reads a notebook with its sections
NOTES = """
import { readFileSync } from "fs";
import { dirname, join } from "path";
import { parseOneNoteNotebook } from "@notesnook-importer/onenote@1.1.1";
const read = (name) => readFileSync(join(dirname(path), name));
for (const { section } of (await parseOneNoteNotebook(readFileSync(path), read)).entries)
  console.log(section.displayName, section.pageSeries[0].pages[0].titleText);
"""


@fixture(
    f"document/{NOTEBOOK}",
    opens=bun(NOTES, "microsoft_onenote_1 Hello\n"),
)
def microsoft_onenote_table_of_contents() -> bytes:
    """The contents of a notebook that has the previous section."""
    order = pack("<I", 1)
    return one_note(
        NOTEBOOK,
        zeros(16),
        {
            # Notebook: sections
            10: (0x20001, {0x24001CF6: [11]}),
            # Section: identifier of its file, rank, name of its file
            11: (
                0x20001,
                {0x1C001D94: drawn(SECTION), 0x14001CB9: order, 0x1C001D6B: wide(f"{SECTION}\0")},
            ),
        },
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


@fixture(
    "other/transport_neutral_encapsulation_format.tnef",
    opens=exported("ytnef", "-f", "{directory}", "{}", output="fixture.txt", text="Hello"),
)
def transport_neutral_encapsulation_format() -> bytes:
    """A message with a file attached."""

    def attribute(level: int, identifier: int, data: bytes) -> bytes:
        """Returns an attribute of the message (1) or of its attachment (2)."""
        return pack("<BII", level, identifier, len(data)) + data + pack("<H", sum(data) & 0xFFFF)

    # Signature, key of the first attachment
    header = pack("<IH", 0x223E9F78, 1)
    message = [
        # Version, code page
        attribute(1, 0x89006, pack("<I", 0x10000)),
        attribute(1, 0x69007, pack("<II", 1252, 0)),
        # Class, subject
        attribute(1, 0x78008, b"IPM.Note\0"),
        attribute(1, 0x18004, b"Fixture\0"),
        # Attachment: type (file), no position in the text, size of its icon, encoding
        attribute(2, 0x69002, pack("<HIHHI", 1, 0xFFFFFFFF, 32, 32, 0)),
        # Name, content
        attribute(2, 0x18010, b"fixture.txt\0"),
        attribute(2, 0x6800F, b"Hello"),
    ]
    return header + b"".join(message)


# The web application https://old-file-viewer.bobpritchett.com has no command, so `old-file-viewer`
# stands for a script that prints the text found by its parser
@fixture("document/ami_pro.sam", opens=command("old-file-viewer", "{}", output="Hello"))
def ami_pro() -> bytes:
    """A paragraph, for the version 1.1 and later."""

    def section(name: str, *values: int | str, level: int = 0) -> str:
        """Returns a section, whose values are one tabulation deeper than its name."""
        tabs = "\t" * level
        lines = [
            f"{tabs}[{name}]",
            *(f"{tabs}\t{value}" if value != "" else "" for value in values),
        ]
        return "".join(f"{line}\r\n" for line in lines)

    return "".join(
        [
            # Version of the format, no style sheet, language (English)
            section("ver", 4) + section("sty", "") + section("lang", 1),
            # Footnotes: separator, first number, its length, indentation
            section("fopts", 4, 1, 2880, 0),
            # Lines are not numbered; hyphenation zone, no orphan line
            section("lnopts", 0, "Body Text") + section("docopts", 5, 2),
            # Style of paragraph and its function key: name, size and color of the font, pitch
            section("tag", "Body Text", 2) + section("fnt", "Arial", 240, 0, 16384, level=1),
            # Aligned to the left, unit, indentations
            section("algn", 1, 1, 0, 0, 0, level=1),
            # Single spacing, its size, unit, spacing above and below, unit, tightness
            section("spc", 1, 273, 1, 0, 0, 1, 100, level=1),
            # May break on two pages; no line above nor below, although their looks are given
            section("brk", 4, level=1) + section("line", 8, 0, 1, 0, 1, 1, 1, 10, 10, 1, level=1),
            # No bullet nor outline
            section("spec", 0, 0, "", 0, 1, 1, 0, 0, 0, 0, level=1),
            # Numbers of a table: options, general format, decimals, signs
            section("nfmt", 272, 1, 2, ".", ",", "$", level=1),
            # Layout: same on both pages, A4
            section("lay", "Standard", 512 | 4),
            # Height, width, unit, margins, no line
            section("rght", 16838, 11906, 1, 1440, 1440, 1, 1440, 1440, 0, 0, 0, 0, 0, 2, level=1),
            # One column: left, right, no tabulation
            "\t\t1\r\n\t\t1440\r\n\t\t10466\r\n\t\t0\r\n",
            section("elay") + section("l1", 0) + section("edoc"),
            "@Body Text@Hello\r\n\r\n>\r\n",
        ]
    ).encode()


@fixture("document/lotus_word_pro.lwp", opens=written)
def lotus_word_pro() -> bytes:
    """A paragraph, for Word Pro 97, whose objects are described by the filter of LibreOffice."""
    # Reference to no object, end of a structure
    none, end = zeros(7), zeros(2)

    def name(text: str = "") -> bytes:
        return pack("<HH", len(text) + 2, len(text)) + text.encode()

    def link(number: int) -> bytes:
        """Returns a reference to an object: index of its date, number."""
        return pack("<BH", 1, number)

    # No next, previous, child and parent object, no name
    node = none * 4 + name()
    document = [
        # No property, no division, flags
        node + b"\0" + end + none + end * 2 + zeros(4),
        # Sort keys, properties, macros, merged files, style sheet and flags of the interface
        zeros(29) + end + end * 2 + name() * 3 + zeros(4) + name() * 3 + zeros(6) + name(),
        # Line numbers, dictionaries, printer, versions
        zeros(4) + zeros(14) + end * 3 + zeros(24) + name() * 5 + end * 2 + zeros(6) + end,
        # Objects, markers and footnotes, numbers, bullets, sections and layouts, styles, lists
        zeros(6) + (none + end) + none * 2 + (none + end) * 2 + none * 2 + none * 14 + none * 7,
        # Fields, smart text, contents, fonts, shared properties, default styles
        zeros(4) + none + none * 8 + end + zeros(14) + none * 20 + end + none * 3 + end,
        # Options, footnotes and information, division, author, hints, tabulations, others
        none * 3 + link(2) + name() + none * 3,
    ]
    division = [
        # Neighbors, document, name, layout, flags (with contents, scrollable), external file
        none * 3 + link(1) + name("Body") + none + pack("<H", 3) + name() * 2,
        # Class, first layout, page number, color, filler, type
        name("Body") + link(3) + zeros(2) + zeros(8) + none + zeros(2) + end,
    ]
    page = [
        # No property, attributes, direction, editor, neighbors, class
        node + b"\0" + end + zeros(16) + zeros(4) + none * 2 + end + name() + end,
        # Contents, style, tabulations, no style of its own, geometry, margins and borders
        link(4) + none * 2 + b"\0" + none * 5 + end,
        # Simple use, columns, gutters, joins and shadow, printer
        pack("<H", 1) + none * 4 + end + zeros(2) + name() + zeros(4) + end,
    ]
    story = [
        # Layout, flags, class, neighbors, no notification
        node + link(3) + none + end + zeros(2) + name() + none * 2 + b"\0" + end,
        # First and last paragraph, style
        link(5) * 2 + none + end,
    ]
    paragraph = [
        # Neighbors, simple, flags, style, story
        none * 2 + b"\1" + zeros(2) + none + link(4),
        # Run of text and end of the paragraph (kind, editor, length), no property
        pack("<BBH", 2, 0, 5) + b"Hello" + pack("<BBH", 1, 0, 0) + b"\0SEnd",
    ]

    summary = name("Word Pro Text File")
    # The offsets are relative to the end of the signature
    offset, offsets, data = 50 + len(summary), [], b""
    objects = [(5, document), (7, division), (143, page), (13, story), (0, paragraph)]
    for number, (kind, content) in enumerate(objects, 1):
        offsets.append(offset + len(data))
        fields = b"".join(content)
        # Type, flags (size on two bytes), identifier, references, size
        data += pack("<HB", kind, 0x24) + link(number) + pack("<BH", 1, len(fields)) + fields
    # Identifiers as differences with the first one, offsets, dates
    index = pack("<HIH", len(objects), DATE, 1) + zeros(len(objects) - 1)
    index += pack(f"<{len(offsets)}I", *offsets) + pack("<HI", 1, DATE)
    index = pack("<HBBIHBH", 0xFFFB, 0x24, 0, DATE, len(objects) + 1, 1, len(index)) + index
    # Versions of the program and of the file, build, versions required to read it, document
    header = pack("<5HIHI", 0x701, 15, 1, 0x701, 15, DATE, 1, offset + len(data)) + summary
    # Tag, identifier, version, references, no next version, size
    header = b"LWP7" + zeros(14) + pack("<III", 0xFFFFFFFF, 0, len(header)) + header
    return b"WordPro".ljust(16, b"\0") + header + data + index


@fixture("document/appleworks.cwk", opens=command("mwaw2text", "{}", output="Hello"))
def appleworks() -> bytes:
    """A paragraph, for the version 1, which was called ClarisWorks."""

    def block(*content: bytes) -> bytes:
        """Returns content after its size."""
        data = b"".join(content)
        return pack(">I", len(data)) + data

    # Position, font (Geneva), style, size, color (black)
    font = pack(">IHHBB", 0, 3, 0, 12, 1)
    # Use, alignment to the left and line spacing, margins, no tabulation
    ruler = pack(">hHhhhBB", 1, 0, 0, 0, 28, 0, 0).ljust(92, b"\0")
    # Size of the page, then its margins, on both sides of the text and between two pages
    page = pack(">H8x10h", 1, 842, 595, 72, 72, 72, 72, 0, 0, 698, 451)
    # Print record: version, device, resolutions, page, paper, style, information, job, others
    printing = pack(">7h", 3, 0, 72, 72, 0, 0, 770) + pack(">5h", 523, -36, -36, 806, 559)
    printing += pack(">hhhBB", 0, 1190, 842, 0, 0) + zeros(30) + pack(">hhh", 1, 1, 1)
    # Position of the text on its page, size of the column
    column = pack(">Ihh16x", 0, 698, 451)
    text = b"Hello\r"
    main = [
        # One column, selection, kind (main text), type (text), number
        pack(">HIIBBBBH", 1, 0, 0, 0, 0, 1, 0, 1),
        # Zone that holds it, numbers of characters, of blocks, of paragraphs and of fonts
        pack(">HHIHHH", 0, 0, len(text), 1, 1, 1),
        column,
    ]
    return b"".join(
        [
            # Version, creator
            pack(">BHB4s", 1, 0, 0, b"BOBO"),
            page.ljust(114, b"\0") + ruler + zeros(2) + font,
            # Type of the document (text) and of its display, font
            zeros(16) + b"\1\1" + font + zeros(22),
            # Rulers: number, type, unknown field, size of each, of a header, unknown field
            block(pack(">HhhHHh", 1, 0, 0, len(ruler), 0, 0), ruler),
            pack(">HH", 0, 120) + printing.ljust(120, b"\0"),
            # Numbers of pages, of columns
            (zeros(30) + pack(">hh8xh", 1, 1, 1)).ljust(352, b"\0"),
            b"DSET" + block(*main),
            # Paragraphs (position, ruler), fonts, no token, blocks (position, size), text
            block(pack(">IH", 0, 0)) + block(font) + block(),
            block(pack(">IH4x", 0, len(text))) + block(text),
        ]
    )


@fixture(
    "document/hangul_word_processor_1.hwp",
    opens=command(
        *("uv", "run", "--quiet", "--no-project", "--with", "pyhwp", "--with", "six"),
        *("hwp5txt", "{}"),
        output="Hello",
    ),
)
def hangul_word_processor() -> bytes:
    """A paragraph, in the compound file of Hangul 2000 and later."""

    def item(tag: int, level: int, data: bytes) -> bytes:
        """Returns a record, whose tags are counted from 16."""
        return pack("<I", tag + 16 | level << 10 | len(data) << 20) + data

    def text(value: str) -> bytes:
        return pack("<H", len(value)) + wide(value)

    # Signature, version 5.0.3.0, neither compressed nor encrypted, license, encryption
    header = b"HWP Document File".ljust(32, b"\0") + pack("<III", 0x5000300, 0, 0)
    # Character shape: fonts, width, spacing, size and position for each script
    scripts = zeros(14) + b"\x64" * 7 + zeros(7) + b"\x64" * 7 + zeros(7)
    # Size of the text, attributes, offset of the shadow, colors of the text, of the underline, of
    # the shade (none) and of the shadow, border, color of the strikethrough
    scripts += pack("<IIbbIIIIHI", 1000, 0, 10, 10, 0, 0, 0xFFFFFFFF, 0xC0C0C0, 1, 0)
    # Paragraph shape: aligned to the left, margins, indentation and spacing, old line spacing
    paragraph = pack("<IiiiiiI", 4, 0, 0, 0, 0, 0, 160)
    # Tabulations, numbering, border and its margins, more attributes, line spacing
    paragraph += pack("<HHH4hIII", 0, 0, 1, 0, 0, 0, 0, 0, 0, 160)
    information = [
        # Number of sections, first numbers, position of the cursor
        item(0, 0, pack("<7HIII", 1, 1, 1, 1, 1, 1, 1, 0, 0, 0)),
        # Numbers of embedded files, of fonts for each script, of borders, of character shapes, of
        # tabulations, of numberings, of bullets, of paragraph shapes, of styles and of memos
        item(1, 0, pack("<16I", 0, *[1] * 10, 0, 0, 1, 1, 0)),
        # Font without a substitute
        *[item(3, 1, b"\0" + text("Arial"))] * 7,
        # Border: attributes, types, widths and colors of its sides, diagonal, no filling
        item(4, 1, zeros(40)),
        item(5, 1, scripts),
        # Tabulations: attributes, count
        item(6, 1, zeros(8)),
        item(9, 1, paragraph),
        # Style: names, type (paragraph), next style, language, shapes, unknown field
        item(10, 1, text("Normal") * 2 + pack("<BBHHHH", 0, 0, 1033, 0, 0, 0)),
    ]
    # Definitions of the section and of its column, text, end of the paragraph
    marks = b"".join(wide("\2") + name + zeros(8) + wide("\2") for name in (b"dces", b"dloc"))
    content = marks + wide("Hello\r")
    # Notes: attributes, symbols, first number, line, spacing
    notes = pack("<IHHHHi3HBBI", 0, 0, 0, 41, 1, -1, 850, 567, 283, 1, 1, 0)
    section = [
        # Length of the text (last paragraph), controls, shape, style, new section and column,
        # numbers of character shapes, of tags and of laid out lines, identifier
        item(50, 0, pack("<IIHBB3HI", 1 << 31 | len(content) // 2, 1 << 2, 0, 0, 3, 1, 0, 0, 0)),
        item(51, 1, content),
        # Character shapes: position, shape
        item(52, 1, pack("<II", 0, 0)),
        # Section: attributes, gap between columns, grid, tabulation, numbering, first numbers,
        # language, unknown field
        item(55, 1, b"dces" + pack("<I3HI6H", 0, 1134, 0, 0, 8000, 0, 0, 0, 0, 0, 0) + zeros(6)),
        # Page: size, margins on its four sides, of the header, of the footer and of the binding
        item(57, 2, pack("<9II", 59528, 84188, 8504, 8504, 5668, 4252, 4252, 4252, 0, 0)),
        # Footnotes, endnotes
        *[item(58, 2, notes)] * 2,
        # Borders of both, of even and of odd pages: relative to the paper, margins, border
        *[item(59, 2, pack("<I5H", 1, 1417, 1417, 1417, 1417, 1))] * 3,
        # Column: one of the same width, gap, attributes, line
        item(55, 1, b"dloc" + pack("<HHHBBI", 1 << 12 | 1 << 2, 0, 0, 0, 0, 0)),
    ]
    # Property set: byte order, version, system, class, one section, its format and its offset
    summary = pack("<HHI16xI", 0xFFFE, 0, 0x20000, 1)
    summary += guid("9fa2b660-1061-11d4-b4c6-006097c09d8c") + pack("<I", 48)
    # Size, two properties, identifier and offset of the title and of the dictionary
    summary += pack("<6I", 52, 2, 2, 24, 0, 48)
    # Type (UTF-16), length and value, no name in the dictionary
    summary += pack("<II", 31, 8) + wide("Fixture\0") + zeros(4)
    return compound_file(
        {
            "FileHeader": header.ljust(256, b"\0"),
            "DocInfo": b"".join(information),
            "BodyText": {"Section0": b"".join(section)},
            "\5HwpSummaryInformation": summary,
            "PrvText": wide("Hello"),
        }
    )


@fixture("document/hangul_word_processor_2.hwp", opens=written)
def hangul_word_processor3() -> bytes:
    """A paragraph, for Hangul 3."""
    # Size of the text, fonts, widths and spacing for each script, colors, attributes
    character = pack("<H", 250) + zeros(7) + b"\x64" * 7 + zeros(15)
    # Margins, indentation, spacing of the lines and below, of the words, alignment, no tabulation
    paragraph = pack("<5HBB160x", 0, 0, 0, 160, 0, 0, 1)
    # Number of columns, their line and their gap, shade, border, spacing above
    paragraph += pack("<BBH4xBBBH2x", 1, 0, 0, 0, 0, 0, 0)
    # Position of the cursor, size (A4) and orientation of the page, its height and its width
    information = pack("<HHBBHH", 0, 0, 3, 0, 21047, 14882)
    # Margins, of the header, of the footer and of the binding, protection
    information += pack("<7HIH", 1417, 1063, 2126, 2126, 1063, 1063, 0, 0, 0)
    # Numbers that go on from another file, its name, description, encryption, first page
    information += pack("<BB40x24xHH", 0, 0, 0, 1)
    # Footnotes: first number, spacing, sign and line, borders
    information += pack("<HH3HBB4HH", 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    # Empty lines, frames, compression, revision, size of the information blocks
    information += pack("<BBBBH", 0, 0, 0, 1, 0)
    text = wide("Hello\r")
    return b"".join(
        [
            b"HWP Document File V3.00 \x1a\1\2\3\4\5",
            information,
            # Summary: title, subject, author, date, keywords and notes
            wide("Fixture").ljust(1008, b"\0"),
            # One font for each script, one style
            (pack("<H", 1) + b"Arial".ljust(40, b"\0")) * 7,
            pack("<H", 1) + b"Normal".ljust(20, b"\0") + character + paragraph,
            # Paragraph: own shape, numbers of characters and of lines, no shape for each
            # character, flags, special characters, style
            pack("<BHHBBIB", 0, len(text) // 2, 1, 0, 0, 0, 0) + character + paragraph,
            # Line: start, correction of the spaces, height, no break
            pack("<HHH6xH", 0, 0, 250, 0) + text,
            # Empty paragraph that ends the list
            pack("<BHHBBIB", 1, 0, 0, 0, 0, 0, 0) + character,
        ]
    )


# Checks what Hangul needs and the schemas of the standard
hangul = python(
    "from hwpx import HwpxDocument; from hwpx.tools import package_validator, validator;"
    "issues = package_validator.validate_package(path).issues;"
    "issues += validator.validate_document(path).issues; assert not issues, issues;"
    "print(HwpxDocument.open(path).text.plain())",
    "python-hwpx",
    output="Hello",
)


@fixture("document/open_word_processor_markup_language.hwpx", opens=hangul)
def open_word_processor_markup_language() -> bytes:
    """A paragraph.

    Hangul needs the declarations of all its namespaces in the header and in the section, which
    makes the file larger than 4 KB.
    """
    declaration = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    hancom = "http://www.hancom.co.kr"
    parts = {"ha": "app", "hp": "paragraph", "hs": "section", "hc": "core", "hh": "head"}
    names = {prefix: f"{hancom}/hwpml/2011/{name}" for prefix, name in parts.items()}
    names |= {
        "hhs": f"{hancom}/hwpml/2011/history",
        "hm": f"{hancom}/hwpml/2011/master-page",
        "hp10": f"{hancom}/hwpml/2016/paragraph",
        "hpf": f"{hancom}/schema/2011/hpf",
        "dc": "http://purl.org/dc/elements/1.1/",
        "opf": "http://www.idpf.org/2007/opf/",
        "ooxmlchart": f"{hancom}/hwpml/2016/ooxmlchart",
        "epub": "http://www.idpf.org/2007/ops",
        "config": "urn:oasis:names:tc:opendocument:xmlns:config:1.0",
    }
    namespaces = "".join(f' xmlns:{prefix}="{name}"' for prefix, name in names.items())
    scripts = ("hangul", "latin", "hanja", "japanese", "other", "symbol", "user")

    def values(value: int) -> str:
        """Returns the same value for the characters of each script."""
        return "".join(f' {script}="{value}"' for script in scripts)

    faces = "".join(
        f'<hh:fontface lang="{script.upper()}" fontCnt="1">'
        '<hh:font id="0" face="Arial" type="TTF"/></hh:fontface>'
        for script in scripts
    )
    margins = "".join(
        f'<hh:{side} value="0"/>' for side in ("intent", "left", "right", "prev", "next")
    )
    header = (
        f'{declaration}<hh:head{namespaces} version="1.5" secCnt="1">'
        '<hh:beginNum page="1" footnote="1" endnote="1" pic="1" tbl="1" equation="1"/><hh:refList>'
        f'<hh:fontfaces itemCnt="7">{faces}</hh:fontfaces>'
        '<hh:borderFills itemCnt="1"><hh:borderFill id="1"/></hh:borderFills>'
        '<hh:charProperties itemCnt="1"><hh:charPr id="0" borderFillIDRef="1">'
        f"<hh:fontRef{values(0)}/><hh:ratio{values(100)}/><hh:spacing{values(0)}/>"
        f"<hh:relSz{values(100)}/><hh:offset{values(0)}/></hh:charPr></hh:charProperties>"
        '<hh:tabProperties itemCnt="1"><hh:tabPr id="0"/></hh:tabProperties>'
        '<hh:paraProperties itemCnt="1"><hh:paraPr id="0" tabPrIDRef="0">'
        '<hh:align horizontal="LEFT" vertical="BASELINE"/>'
        '<hh:heading type="NONE" idRef="0" level="0"/>'
        '<hh:breakSetting breakLatinWord="KEEP_WORD" breakNonLatinWord="KEEP_WORD"'
        ' widowOrphan="0" keepWithNext="0" keepLines="0" pageBreakBefore="0" lineWrap="BREAK"/>'
        f'<hh:margin>{margins}</hh:margin><hh:lineSpacing type="PERCENT" value="160"/>'
        '<hh:border borderFillIDRef="1"/><hh:autoSpacing eAsianEng="0" eAsianNum="0"/>'
        '</hh:paraPr></hh:paraProperties><hh:styles itemCnt="1"><hh:style id="0" type="PARA"'
        ' name="Normal" paraPrIDRef="0" charPrIDRef="0" nextStyleIDRef="0" langID="1033"/>'
        '</hh:styles></hh:refList><hh:compatibleDocument targetProgram="HWP201X">'
        "<hh:layoutCompatibility/></hh:compatibleDocument>"
        '<hh:trackchangeConfig flags="0"/></hh:head>'
    )
    section = (
        f'{declaration}<hs:sec{namespaces}><hp:p id="0" paraPrIDRef="0" styleIDRef="0">'
        '<hp:run charPrIDRef="0"><hp:secPr id=""><hp:startNum/><hp:visibility/></hp:secPr>'
        '<hp:ctrl><hp:colPr id="" type="NEWSPAPER" layout="LEFT" colCount="1" sameSz="1"'
        ' sameGap="0"/></hp:ctrl><hp:t>Hello</hp:t></hp:run></hp:p></hs:sec>'
    )
    items = {"header": "Contents/header.xml", "section0": "Contents/section0.xml"}
    manifest = "".join(
        f'<opf:item id="{name}" href="{path}" media-type="application/xml"/>'
        for name, path in items.items()
    )
    spine = "".join(f'<opf:itemref idref="{name}"/>' for name in items)
    return zip_file(
        {
            "mimetype": "application/hwp+zip",
            "version.xml": f'{declaration}<hv:HCFVersion xmlns:hv="{hancom}/hwpml/2011/version"'
            ' tagetApplication="WORDPROCESSOR" major="5" minor="1" micro="1" buildNumber="0"'
            f' xmlVersion="1.5" application="{CREATOR}"/>',
            "META-INF/container.xml": f"{declaration}<ocf:container"
            ' xmlns:ocf="urn:oasis:names:tc:opendocument:xmlns:container"><ocf:rootfiles>'
            '<ocf:rootfile full-path="Contents/content.hpf"'
            ' media-type="application/hwpml-package+xml"/></ocf:rootfiles></ocf:container>',
            "Contents/content.hpf": f'{declaration}<opf:package xmlns:opf="{names["opf"]}"'
            ' version="" unique-identifier="" id=""><opf:metadata><opf:title>Fixture</opf:title>'
            f"</opf:metadata><opf:manifest>{manifest}</opf:manifest>"
            f"<opf:spine>{spine}</opf:spine></opf:package>",
            "Contents/header.xml": header,
            "Contents/section0.xml": section,
            "Preview/PrvText.txt": "Hello",
        }
    )


@fixture("document/apple_pages_1.pages", opens=command("pages2text", "{}", output="Hello"))
def apple_pages09() -> bytes:
    """A paragraph, for Pages '09."""
    page = 'sl:page-width="595" sl:page-height="842" sl:page-scale="1"'
    margins = 'sf:top="72" sf:left="72" sf:bottom="72" sf:right="72" sf:header="36" sf:footer="36"'
    styles = "".join(
        f'<sf:{kind}style sf:ident="{kind}" sfa:ID="{kind}"><sf:property-map/></sf:{kind}style>'
        for kind in ("section", "layout", "paragraph")
    )
    text = '<sf:layout sf:style="layout"><sf:p sf:style="paragraph">Hello</sf:p></sf:layout>'
    return iwork_xml(
        "index.xml",
        "sl:document",
        f"<sl:slprint-info {page}><sf:page-margins {margins}/></sl:slprint-info>"
        f'<sl:stylesheet sfa:ID="styles"><sf:styles>{styles}</sf:styles></sl:stylesheet>'
        '<sf:text-storage sf:kind="body"><sf:stylesheet-ref sfa:IDREF="styles"/><sf:text-body>'
        f'<sf:section sf:name="Fixture" sf:style="section">{text}</sf:section>'
        "</sf:text-body></sf:text-storage>",
    )


@fixture("document/apple_pages_2.pages", opens=command("pages2text", "{}", output="Hello"))
def apple_pages() -> bytes:
    """A paragraph, for Pages 5 (2013) and later."""
    # Stylesheet, body, theme, settings, state of the application
    fields = [(2, reference(3)), (4, reference(5)), (6, reference(6)), (7, reference(7))]
    fields.append((15, protobuf((1, b""))))
    # Size of the page, margins on its four sides, of the header and of the footer
    fields += enumerate([595.0, 842.0, 72.0, 72.0, 72.0, 72.0, 36.0, 36.0], 30)
    # Section of the first character
    section = protobuf((1, protobuf((1, 0), (2, reference(8)))))
    objects = [
        (1, 10000, protobuf(*fields)),
        iwork_text(5, 0, "Hello", (17, section)),
        (6, 10001, protobuf((1, protobuf((1, reference(3)), (3, "Fixture"))))),
        (7, 10012, b""),
        (8, 10011, protobuf((26, "Fixture"))),
    ]
    # Style of paragraph
    return iwork({4: 2022}, ("Document", [], objects))
