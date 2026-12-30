"""Diagrams, charts and circuits."""

import tempfile
from functools import partial
from pathlib import Path

from containers import (
    CREATOR,
    OPEN_XML,
    XML,
    compound_file,
    open_package,
    pack,
    relationships,
    zeros,
)
from office import star_office
from readers import Refused, command, exported, python, run
from registry import fixture

CIRCUIT_DIAGRAM = "http://schemas.circuit-diagram.org/circuitDiagramDocument/2012"


def circuit(path: Path) -> None:
    """Draws a circuit with the program of Circuit Diagram, which needs a description of wires."""
    wire = f"""<component version="1.0" xmlns="{CIRCUIT_DIAGRAM}/component/xml"><declaration>
<meta name="name" value="Wire"/><meta name="guid" value="6353882b-5208-4f88-a83b-2271cc82b94f"/>
</declaration><render><group><line start="_Start" end="_End"/></group></render></component>"""
    with tempfile.TemporaryDirectory() as directory:
        Path(directory, "wire.xml").write_text(wire)
        options = ["--components", directory, "--output", "circuit.png"]
        command("circuit-diagram-cli", "circuit", *options, "{}")(path)


@fixture("diagram/circuit_diagram_document.cddx", opens=circuit)
def circuit_diagram_document() -> bytes:
    """A circuit made of a single wire."""
    size = "<properties><width>40</width><height>20</height></properties>"
    wire = '<elements><w x="10" y="10" o="h" sz="20" flp="false"/></elements>'
    root = f'circuit xmlns="{CIRCUIT_DIAGRAM}/document" version="1.3"'
    content = f"{XML}<{root}>{size}<definitions/>{wire}</circuit>"
    path = "circuitdiagram/Document.xml"
    kind = f"{CIRCUIT_DIAGRAM}/relationships/circuitDiagramDocument"
    return open_package(
        {path: ("application/vnd.circuitdiagram.document.main+xml", content)},
        {"_rels/.rels": relationships({path: kind})},
    )


# Its desktop application, which can export from the command line
draw_io_desktop = exported(
    *("drawio", "--export", "--format", "svg", "--output", "converted.svg", "{}"),
    output="converted.svg",
    text=">Hello<",
)


@fixture("diagram/draw_io_1.drawio", opens=draw_io_desktop)
def draw_io() -> bytes:
    """A rectangle with a text, without XML declaration."""
    geometry = '<mxGeometry width="80" height="40" as="geometry"/>'
    cells = (
        '<mxCell id="0"/><mxCell id="1" parent="0"/>'
        f'<mxCell id="2" value="Hello" parent="1" vertex="1">{geometry}</mxCell>'
    )
    model = f"<mxGraphModel><root>{cells}</root></mxGraphModel>"
    page = f'<diagram id="page" name="Fixture">{model}</diagram>'
    return f'<mxfile host="{CREATOR}">{page}</mxfile>'.encode()


@fixture("diagram/draw_io_2.drawio", opens=draw_io_desktop)
def draw_io2() -> bytes:
    """A rectangle with a text, with an XML declaration."""
    return XML.encode() + draw_io()


visio = command("vsd2text", "{}", output="Hello")


def visio_document(version: int) -> bytes:
    """Returns the main stream of a drawing, whose page has a text, for Visio 6 (2000) or 11 (2003).

    Its layout is private, and known from libvisio and Apache POI. Pointers form a tree of streams,
    and the last streams hold a tree of chunks.
    """
    none = 0xFFFFFFFF
    # What follows each chunk
    gap = zeros(4 if version == 11 else 0)

    def chunk(kind: int, number: int, level: int, flags: int, data: bytes) -> bytes:
        """Returns a chunk without children."""
        # Type, number, children, size, level and flags
        header = pack("<IIIIHB", kind, number, 0, len(data), level, flags)
        return header + data + (gap if level == 3 else b"")

    def group(kind: int, number: int, level: int, fields: bytes, *children: bytes) -> bytes:
        """Returns a chunk with children, whose order is given for the lists (level 2)."""
        order = b"".join(pack("<I", i) for i in range(len(children))) if level == 2 else b""
        size = len(fields) + len(order)
        header = pack("<IIIIHB", kind, number, len(children), size, level, 0x54 if level else 0)
        sizes = pack("<II", len(fields), len(order))
        return header + sizes + fields + order + gap + b"".join(children)

    def children(kind: int, number: int, *chunks: bytes) -> bytes:
        """Returns a list of chunks."""
        return group(kind, number, 2, zeros(16) + pack("<II", *[len(chunks)] * 2), *chunks)

    def sheet(kind: int, number: int, *lists: bytes) -> bytes:
        """Returns the properties of a style, of a page or of a shape."""
        # Flags, then parent, master page and master shape (none), styles for fills, lines and texts
        links = pack("<H12I", 0, *[none] * 6, *[0, none] * 3)
        return group(kind, number, 1, links.ljust(68, b"\0"), *lists)

    def cells(unit: int, *values: float) -> bytes:
        return b"".join(pack("<Bd", unit, value) for value in values)

    # Unit (inches), size of the page, offset of the shadows, scales of the page and of the drawing
    size = chunk(0x92, 0, 3, 0x55, cells(65, 4, 2, 0, 0, 1, 1).ljust(132, b"\0"))
    # Number and type of the only shape
    shapes = chunk(0x83, 0, 3, 0x55, pack("<IIH", 1, 0x48, 0))
    # Position in the page, size, center, then angle (radians) and flips
    place = chunk(0x9B, 0, 3, 0x55, cells(65, 2, 1, 2, 1, 1, 0.5) + cells(80, 0) + zeros(6))
    text = "Hello\n".encode("utf-16-le") if version == 11 else b"Hello\0"
    shape = sheet(0x48, 1, children(0x68, 0, place), chunk(0x0E, 1, 2, 0x50, zeros(8) + text))
    # Background (none), properties, shape
    fields = pack("<I", none).ljust(96 if version == 11 else 80, b"\0")
    properties = sheet(0x46, 0, children(0x68, 0, size), children(0x65, 1, shapes))
    page = group(0x15, none, 0, fields, properties, shape)

    # The header and the pointer to the last stream come first
    body = bytearray(54)

    def store(kind: int, flags: int, data: bytes) -> bytes:
        """Adds a stream and returns its pointer."""
        # Type, address in memory, position, size, flags
        pointer = pack("<IIIIH", kind, 0, len(body), len(data), flags)
        body.extend(data)
        return pointer

    def pointers(kind: int, start: int, streams: list[bytes], order: bytes = b"") -> bytes:
        """Adds a list of streams, whose pointers take 22 bytes in memory."""
        fields = pack("<II", start, 22 * len(streams) + len(order)).ljust(start - 4, b"\0")
        # Number of ordered streams, of streams, unknown
        counts = pack("<III", len(order) // 4, len(streams), 0)
        return store(kind, 0x54, fields + counts + b"".join(streams) + order)

    # Size, unknown, number of colors, then red, green and blue of the black and of the white
    colors = pack("<IHBB", 12, 0, 2, 0) + b"\0\0\0\0\xff\xff\xff\0"
    # Each kind of stream has its own place
    streams = [zeros(18)] * 20
    streams[0] = store(0x16, 0x44, colors)
    streams[5] = store(0x1A, 0xD4, group(0x1A, none, 0, zeros(28), sheet(0x4A, 0)))
    streams[13] = pointers(0x27, 20, [store(0x15, 0xD5, page)], zeros(4))
    trailer = pointers(0x14, 256, streams)
    # Signature, version, size, unknown
    header = b"Visio (TM) Drawing\r\n".ljust(26, b"\0") + pack("<HII", version, len(body), 0x18400)
    body[:54] = header + trailer
    return bytes(body)


def microsoft_visio_drawing(version: int, class_id: str) -> bytes:
    """Returns a drawing with its main stream and the versions of its content."""
    # Byte order, versions
    information = pack("<HHHH", 0xFFFE, 0, 4, 2) + zeros(20)
    streams = {"VisioDocument": visio_document(version), "VisioInformation": information}
    return compound_file(streams, f"{class_id}-0000-0000-c000-000000000046")


for index, (version, class_id) in enumerate({6: "00021a13", 11: "00021a14"}.items(), 1):
    fixture(f"diagram/microsoft_visio_drawing_{index}.vsd", opens=visio)(
        partial(microsoft_visio_drawing, version, class_id)
    )


@fixture("diagram/microsoft_visio2013_drawing.vsdx", opens=visio)
def microsoft_visio2013_drawing() -> bytes:
    """A page with a text."""

    def cells(**values: float) -> str:
        return "".join(f'<Cell N="{name}" V="{value}"/>' for name, value in values.items())

    def part(name: str, root: str, content: str = "") -> tuple[str, str]:
        """Returns the type and the content of a part."""
        names = (
            'xmlns="http://schemas.microsoft.com/office/visio/2012/main"'
            f' xmlns:r="{OPEN_XML}/officeDocument/2006/relationships"'
        )
        kind = f"application/vnd.ms-visio.{name}+xml"
        return kind, f"{XML}<{root} {names}>{content}</{root}>"

    size = f"<PageSheet>{cells(PageWidth=4, PageHeight=2)}</PageSheet>"
    page = f'<Page ID="0" Name="Fixture">{size}<Rel r:id="r1"/></Page>'
    place = cells(PinX=2, PinY=1, Width=2, Height=1, LocPinX=1, LocPinY=0.5)
    shape = f'<Shape ID="1" Type="Shape">{place}<Text>Hello</Text></Shape>'
    links = "http://schemas.microsoft.com/visio/2010/relationships"
    return open_package(
        {
            "visio/document.xml": part("drawing.main", "VisioDocument", "<DocumentSettings/>"),
            "visio/pages/pages.xml": part("pages", "Pages", page),
            "visio/pages/page1.xml": part("page", "PageContents", f"<Shapes>{shape}</Shapes>"),
        },
        {
            "_rels/.rels": relationships({"visio/document.xml": f"{links}/document"}),
            "visio/_rels/document.xml.rels": relationships({"pages/pages.xml": f"{links}/pages"}),
            "visio/pages/_rels/pages.xml.rels": relationships({"page1.xml": f"{links}/page"}),
        },
    )


@fixture(
    "diagram/chemdraw_exchange.cdx",
    # RDKit decodes the file with the library of the publisher of ChemDraw
    opens=python(
        "from rdkit import Chem; (molecule,) = Chem.MolsFromCDXMLFile(path);"
        "print(Chem.MolToSmiles(molecule), molecule.GetConformer().GetPositions().tolist())",
        "rdkit",
        output="CO [[1.5, -1.5, 0.0], [3.0, -1.5, 0.0]]",
    ),
)
def chemdraw_exchange() -> bytes:
    """A molecule of two atoms and one bond."""

    def item(kind: int, number: int, *content: bytes) -> bytes:
        """Returns an object: type, number, properties then other objects, end."""
        return pack("<HI", kind, number) + b"".join(content) + zeros(2)

    def value(kind: int, layout: str, *values: int) -> bytes:
        """Returns a property: type, size, values."""
        data = pack(f"<{layout}", *values)
        return pack("<HH", kind, len(data)) + data

    # Length of the bonds: 30 points, whose fractions have 16 bits
    length = 30 << 16
    # Vertical then horizontal position. An atom is a carbon by default
    carbon = item(0x8004, 3, value(0x200, "2i", length, length))
    # Chemical element, number of hydrogens
    label = value(0x402, "H", 8) + value(0x42B, "H", 1)
    oxygen = item(0x8004, 4, value(0x200, "2i", length, 2 * length), label)
    # Numbers of the atoms at both ends
    bond = item(0x8005, 5, value(0x604, "I", 3), value(0x605, "I", 4))
    page = item(0x8001, 1, item(0x8003, 2, carbon, oxygen, bond))
    # Signature, byte order, reserved field
    header = b"VjCD0100" + pack("<I10x", 0x01020304)
    # Document, end of the file
    return header + item(0x8000, 0, value(0x805, "i", length), page) + zeros(2)


def staroffice(path: Path) -> None:
    """Reads a chart with LibreOffice 3.6, the last release with the import code of StarOffice.

    It cannot convert a chart from the command line, so a macro prints its values.
    """
    macro = """<script:module xmlns:script="http://openoffice.org/2000/script"
 script:name="Module1" script:language="StarBasic">
Sub Main(source, target)
  On Error GoTo Finish
  Set document = StarDesktop.loadComponentFromURL(source, "_blank", 0, Array())
  Open target For Output As #1
  Print #1, document.Title.String, document.Data.ColumnDescriptions(0), document.Data.Data(0)(0)
Finish:
  StarDesktop.terminate()
End Sub
</script:module>"""
    with tempfile.TemporaryDirectory() as directory:
        office = ["libreoffice3.6", f"-env:UserInstallation=file://{directory}", "--headless"]
        # The first start creates the profile, whose macros can then be replaced
        run([*office, "--terminate_after_init"], directory)
        Path(directory, "user/basic/Standard/Module1.xba").write_text(macro)
        output = Path(directory, "output")
        run([*office, f"macro:///Standard.Module1.Main({path.as_uri()},{output})"], directory)
        values = output.read_text().split() if output.exists() else []
    if values != ["Fixture", "Hello", "1"]:
        raise Refused(f"unexpected title, column and value: {values}")


@fixture("diagram/starchart.sds", opens=staroffice)
def starchart() -> bytes:
    """A column chart with a title and one value, for StarOffice 5."""

    def string(text: str = "") -> bytes:
        return pack("<H", len(text)) + text.encode()

    # Pools of attributes and styles, all empty

    def record(tag: int, content: bytes) -> bytes:
        # Tag, then size on 24 bits
        return pack("<I", len(content) << 8 | tag) + content

    def extended(kind: int, tag: int, content: bytes) -> bytes:
        # Kind, version, tag
        return record(0, pack("<BBH", kind, 0, tag) + content)

    # Number of items, position of their table
    nothing = pack("<HI", 0, 0)

    def pool(name: str) -> bytes:
        # Version and name, versions of the identifiers, items, default items
        header = record(0x10, pack("<H", 0) + string(name))
        lists = [extended(kind, tag, nothing) for kind, tag in ((3, 0x20), (7, 0x30), (7, 0x50))]
        return record(1, header + b"".join(lists))

    # Tag, version 2.0, tag, unused
    styles = pack("<HBBHI", 0xBBBB, 2, 0, 0xFFFF, 0)
    styles += b"".join(map(pool, ("XOutdevItemPool", "EditEngineItemPool", "SchItemPool")))
    # Character set (Windows), styles
    styles += record(3, extended(1, 0x10, pack("<H", 1)) + extended(3, 0x20, nothing))

    # Drawing, with an empty page: the chart is drawn again from its data

    def block(content: bytes) -> bytes:
        return pack("<I", len(content) + 4) + content

    def drawing(name: bytes, content: bytes) -> bytes:
        data = block(b"JoeM" + content)
        # Name, version, size
        return b"Dr" + name + pack("<HI", 16, len(data) + 10) + data

    # Dates of creation, of the last change and of the last reading: date, time, character set
    information = block(pack("<IIB3x", 20260101, 0, 1) * 3)
    # Statistics (none), compression and byte order of the numbers
    options = block(b"") + block(pack("<HH", 0, 0))
    # Scale, unit (1/100 mm), compression, reserved, then names of the color, dash, arrow, hatch,
    # gradient and bitmap tables
    options += pack("<iiHHBB", 1, 1, 0, 0, 0, 0) + string() * 6
    # Scale and unit of the interface, height of the text, tabulators, page of the preview (none)
    options += pack("<iiHiiH", 1, 1, 0, 847, 1250, 0xFFFF)
    # Size, borders, name, then end of the shapes and background (none)
    page = block(pack("<6iH", 8000, 7000, 0, 0, 0, 0, 0)) + b"DrXX\0"
    model = drawing(b"Md", block(information + options) + drawing(b"Pg", page) + b"DrXX")

    # Version, columns, rows, value, character set
    data = pack("<HhhdH", 2, 1, 1, 1, 1)
    # Titles of the chart (main, sub, X, Y, Z), of the column and of the row
    data += string("Fixture") + string() * 4 + string("Hello") + string("Value")
    # Type of the numbers, order of the column and of the row, not transposed
    data = block(data + pack("<hiii", 0, 0, 0, 0))

    # Version, direction of the light, kind of data
    chart = pack("<H3dh", 17, 1, 1, 1, 1) + data
    # Not a copy, lowest value, column chart, symbols of the lines, colors
    chart += pack("<Bdh9h12H", 0, 0, 3, *range(9), *range(12))
    # Gap, overlap, length of the marks, area, height and segments of the pie
    chart += pack("<iii4iih", 10, 0, 100, 0, 0, 7999, 6999, 0, 0)
    # Rotation, character set, then titles, preceded by their visibility
    chart += pack("<hhhH", 0, 0, 0, 1) + b"\1" + string("Fixture") + (b"\0" + string()) * 4
    # Visibility of the axis, main grid, secondary grid and labels, for X, Y and Z
    chart += bytes((1, 0, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0))
    # Attributes of the titles, axes, grids, walls and legend, which all keep their default value
    chart += zeros(2 * 21)
    # Attributes of the row, of the point, and of the point once transposed
    chart += pack("<hH", 1, 0) * 3
    # Labels (none), symbols, transposition, formats of the numbers
    chart += pack("<hBB4I", 0, 0, 0, 0, 0, 0, 0)
    # Minimum, maximum, steps and origin of the axes, highest value, no more data
    chart += pack("<5d", 0, 1, 1, 1, 0) * 3 + pack("<dI", 1, 1)
    # Width of the columns, color set, lines, last formats, attributes of the stock charts
    chart += pack("<h6i", 100, 0, 0, -1, -1, -1, -1) + zeros(2 * 3)
    # No other axis, gaps and overlaps of the columns, layout not changed by the user
    chart += pack("<i4iB", -1, 100, 0, 100, 0, 0)

    # Version, no items, no printer, then version and attributes of the chart
    document = block(pack("<HIH", 1, 0, 0)) + model + block(pack("<H", 0) + block(chart))
    return star_office(
        "StarChart 5.0",
        "StarChart 5.0",
        "bf884321-85dd-11d1-89d0-008029e4b0b1",
        {"SfxStyleSheets": styles, "StarChartDocument": document},
    )
