"""Spreadsheets."""

import zlib

from containers import (
    OPEN_XML,
    XML,
    compound_file,
    deflate,
    open_document,
    open_package,
    pack,
    relationships,
    varint,
    zeros,
)
from office import (
    flat_open_document,
    iwork,
    iwork_xml,
    node,
    open_office,
    protobuf,
    record,
    reference,
    star_office,
    uniform_office,
    works,
)
from readers import every, libreoffice, python
from registry import fixture


def beginning(kind: int) -> bytes:
    """Returns the record that begins the globals (5) or a sheet (16), for Excel 97."""
    return record(0x809, pack("<HHHHII", 0x600, kind, 0x0DBB, 0x07CC, 0, 6))


def workbook(number: float, *properties: bytes) -> bytes:
    """Returns an Excel 97 workbook with a number in its only cell, and properties at its start."""
    # Height, flags, color, weight, position, underline, family, character set, name
    font = record(0x31, pack("<HHHHHBBBB", 200, 0, 0x7FFF, 400, 0, 0, 0, 0, 0) + b"\5\0Arial")
    # Font, number format, parent, alignment, rotation, indentation, used attributes, colors
    style = record(0xE0, pack("<HHHBBHIIH", 0, 0, 0xFFF5, 0x20, 0, 0, 0, 0, 0x20C0))
    cell = record(0xE0, pack("<HHHBBHIIH", 0, 0, 1, 0x20, 0, 0, 0, 0, 0x20C0))
    # Position and size of the window, flags, first tab, active sheet, selected sheets, tab ratio
    window = record(0x3D, pack("<9H", 0, 0, 9000, 9000, 0x38, 0, 0, 1, 600))
    end = record(0x0A)

    def globals_(offset: int) -> bytes:
        sheet = record(0x85, pack("<IBB", offset, 0, 0) + b"\5\0Sheet")
        encoding = record(0x42, pack("<H", 1200))
        start = beginning(5) + b"".join(properties) + encoding + window
        return start + font * 4 + style * 15 + cell + sheet + end

    # First and last rows, first and last columns
    dimensions = record(0x200, pack("<IIHHH", 0, 1, 0, 1, 0))
    value = record(0x203, pack("<HHHd", 0, 0, 15, number))
    view = record(0x23E, pack("<HHHHHHI", 0x6B6, 0, 0, 0x40, 0, 0, 0))
    return globals_(len(globals_(0))) + beginning(16) + dimensions + value + view + end


calculated = libreoffice("42", "csv")

# Reader of the formats based on text, in which `42` would also be found if they were not recognized
tabulated = libreoffice("Hello,42", "csv")


@fixture("spreadsheet/microsoft_excel_spreadsheet_1.xls", opens=calculated)
def microsoft_excel_spreadsheet() -> bytes:
    """A number in a cell."""
    return compound_file({"Workbook": workbook(42)}, "00020820-0000-0000-c000-000000000046")


@fixture("spreadsheet/microsoft_excel_spreadsheet_2.xls", opens=calculated)
def microsoft_excel_spreadsheet_without_class() -> bytes:
    """The same spreadsheet without a class, which the xlwt library of Python does not write."""
    return compound_file({"Workbook": workbook(42)})


@fixture("spreadsheet/microsoft_works6_spreadsheet.xlr", opens=calculated)
def microsoft_works6_spreadsheet() -> bytes:
    """A number in a cell, for Works 6 to 9: a workbook of Excel 97 with a stream of settings."""
    # Name of the last user, which is the one of the program
    user = record(0x5C, pack("<HB", 8, 0) + b"MS Works".ljust(109))
    # Size in half points, flags, name
    font = pack("<4H", 20, 0, 0, 0x20) + b"Arial".ljust(33, b"\0")
    # Start, sheet, default font, end
    settings = record(1, pack("<H", 1)) + record(0x100, zeros(2)) + record(0x101, font) + record(2)
    return compound_file({"Workbook": workbook(42, user), "WksSSWorkBook": settings})


@fixture("spreadsheet/microsoft_works_spreadsheet_1.wks", opens=calculated)
def microsoft_works_spreadsheet_for_dos() -> bytes:
    """A number in a cell."""
    # Format, column, row, value
    return works(0, record(0xD, pack("<BHHh", 0xF1, 0, 0, 42)), windows=False)


@fixture("spreadsheet/microsoft_works_spreadsheet_2.wks", opens=calculated)
def microsoft_works_spreadsheet_for_windows() -> bytes:
    """A number in a cell."""
    # Column, row, style, value
    return works(0xFF, record(0xE, pack("<HHHd", 0, 0, 0, 42)))


@fixture("spreadsheet/office_open_xml_spreadsheet.xlsx", opens=calculated)
def office_open_xml_spreadsheet() -> bytes:
    """A number in a cell."""
    kind = "application/vnd.openxmlformats-officedocument.spreadsheetml"
    main = f"{OPEN_XML}/spreadsheetml/2006/main"
    book = (
        f'{XML}<workbook xmlns="{main}" xmlns:r="{OPEN_XML}/officeDocument/2006/relationships">'
        '<sheets><sheet name="Fixture" sheetId="1" r:id="r1"/></sheets></workbook>'
    )
    cells = '<sheetData><row r="1"><c r="A1"><v>42</v></c></row></sheetData>'
    sheet = f'{XML}<worksheet xmlns="{main}">{cells}</worksheet>'
    return open_package(
        {
            "xl/workbook.xml": (f"{kind}.sheet.main+xml", book),
            "xl/worksheets/sheet1.xml": (f"{kind}.worksheet+xml", sheet),
        },
        {
            "_rels/.rels": relationships({"xl/workbook.xml": "officeDocument"}),
            "xl/_rels/workbook.xml.rels": relationships({"worksheets/sheet1.xml": "worksheet"}),
        },
    )


@fixture("spreadsheet/microsoft_excel_binary_workbook.xlsb", opens=calculated)
def microsoft_excel_binary_workbook() -> bytes:
    """A number in a cell."""

    def item(kind: int, data: bytes = b"") -> bytes:
        return varint(kind) + varint(len(data)) + data

    def text(value: str) -> bytes:
        return pack("<I", len(value)) + value.encode("utf-16-le")

    # Visible, number, relationship, name
    sheet = item(156, pack("<II", 0, 1) + text("r1") + text("Fixture"))
    book = item(131) + item(143) + sheet + item(144) + item(132)
    # Row, style, height, flags, number of its ranges of columns, first and last columns
    row = item(0, pack("<IIHHBIII", 0, 0, 300, 0, 0, 1, 0, 0))
    # Column, style, value
    cell = item(5, pack("<IId", 0, 0, 42))
    # The first record in the sheet gives the first and last rows and columns
    cells = item(129) + item(148, zeros(16)) + item(145) + row + cell + item(146) + item(130)

    def cell_format(parent: int) -> bytes:
        # Parent, number format, font, fill, border, rotation, indentation, alignment (at the
        # bottom) and protection, used attributes
        return pack("<5H2x2H", parent, 0, 0, 0, 0, 0x1010, 0)

    # Size, flags, weight, position, underline, family, character set, color, scheme, name
    font = pack("<4H4x8xB", 220, 0, 400, 0, 0) + text("Arial")
    # Format, built-in, identifier, level, name
    style = pack("<IHBB", 0, 1, 0, 0) + text("Normal")
    # Lists of one item: kind of the list, whose end has the next one, kind of the item, item
    lists = [(611, 43, font), (603, 45, zeros(68)), (613, 46, zeros(51))]
    lists += [(626, 47, cell_format(0xFFFF)), (617, 47, cell_format(0)), (619, 48, style)]
    styles = item(278)
    for list_kind, item_kind, data in lists:
        styles += item(list_kind, pack("<I", 1)) + item(item_kind, data) + item(list_kind + 1)
    # No conditional format, no style of table nor default one
    styles += item(505, zeros(4)) + item(506) + item(508, pack("<Iii", 0, -1, -1)) + item(509)
    styles += item(279)

    kind = "application/vnd.ms-excel"
    return open_package(
        {
            "xl/workbook.bin": (f"{kind}.sheet.binary.macroEnabled.main", book),
            "xl/worksheets/sheet1.bin": (f"{kind}.worksheet", cells),
            "xl/styles.bin": (f"{kind}.styles", styles),
        },
        {
            "_rels/.rels": relationships({"xl/workbook.bin": "officeDocument"}),
            "xl/_rels/workbook.bin.rels": relationships(
                {"worksheets/sheet1.bin": "worksheet", "styles.bin": "styles"}
            ),
        },
    )


def open_document_sheet(suffix: str = "") -> bytes:
    """Returns an OpenDocument spreadsheet with a number in a cell."""
    cell = '<table:table-cell office:value-type="float" office:value="42"/>'
    row = f"<table:table-column/><table:table-row>{cell}</table:table-row>"
    return open_document(
        f"application/vnd.oasis.opendocument.spreadsheet{suffix}",
        f"<office:spreadsheet><table:table>{row}</table:table></office:spreadsheet>",
    )


@fixture("spreadsheet/opendocument_spreadsheet.ods", opens=calculated)
def opendocument_spreadsheet() -> bytes:
    """A number in a cell."""
    return open_document_sheet()


@fixture("spreadsheet/opendocument_spreadsheet_template.ots", opens=calculated)
def opendocument_spreadsheet_template() -> bytes:
    """A number in a cell."""
    return open_document_sheet("-template")


@fixture("spreadsheet/opendocument_spreadsheet_flat_xml.fods", opens=tabulated)
def opendocument_spreadsheet_flat_xml() -> bytes:
    """A text and a number in two cells."""
    cells = (
        '<table:table-cell office:value-type="string"><text:p>Hello</text:p></table:table-cell>'
        '<table:table-cell office:value-type="float" office:value="42"/>'
    )
    row = f"<table:table-column/><table:table-row>{cells}</table:table-row>"
    body = f"<office:spreadsheet><table:table>{row}</table:table></office:spreadsheet>"
    return flat_open_document("spreadsheet", body)


def open_office_sheet(suffix: str = "") -> bytes:
    """Returns a number in a cell, `suffix` being the end of its media type."""
    cell = '<table:table-cell table:value-type="float" table:value="42"/>'
    row = f"<table:table-column/><table:table-row>{cell}</table:table-row>"
    table = f"<table:table>{row}</table:table>"
    return open_office(f"application/vnd.sun.xml.calc{suffix}", "spreadsheet", table)


@fixture("spreadsheet/openoffice_org_xml_spreadsheet.sxc", opens=calculated)
def openoffice_org_xml_spreadsheet() -> bytes:
    """A number in a cell."""
    return open_office_sheet()


@fixture("spreadsheet/openoffice_org_xml_spreadsheet_template.stc", opens=calculated)
def openoffice_org_xml_spreadsheet_template() -> bytes:
    """A number in a cell."""
    return open_office_sheet(".template")


@fixture("spreadsheet/uniform_office_format_spreadsheet.uos", opens=calculated)
def uniform_office_format_spreadsheet() -> bytes:
    """A number in a cell."""
    # Text, value, cell, row, content of the sheet, sheet, body
    text = node("字:句", "t0085", node("字:文本串", "t0109", "42", names="标识符"))
    value = node("表:数据", "s0051", text, names="数据类型", 数据类型="number")
    names = "列号 式样引用 超链接引用 合并列数 合并行数"
    cell = node("表:单元格", "s0050", value, names=names, 列号="1")
    row = node("表:行", "s0049", cell, names="行号 隐藏 行高 式样引用 跨度", 行号="1")
    names = "最大行 最大列 缺省行高 缺省列宽"
    cells = node("表:工作表属性", "s0026") + node("表:工作表内容", "s0018", row, names=names)
    names = "标识符 名称 隐藏 背景 式样引用"
    sheet = node("表:工作表", "s0025", cells, names=names, 标识符="sheet", 名称="Fixture")
    body = node("表:公用处理规则", "s0000") + node("表:主体", "s0024", sheet)
    return uniform_office("spreadsheet", node("uof:电子表格", "u0049", body))


@fixture("spreadsheet/apple_numbers_1.numbers", opens=calculated)
def apple_numbers09() -> bytes:
    """A number in a cell, for Numbers '09."""
    styles = "".join(
        f'<sf:{kind}-style sf:ident="{kind}" sfa:ID="{kind}"><sf:property-map/></sf:{kind}-style>'
        for kind in ("cell", "tabular")
    )
    size = 'sfa:w="98" sfa:h="20"'
    geometry = (
        f"<sf:geometry><sf:naturalSize {size}/><sf:size {size}/>"
        '<sf:position sfa:x="0" sfa:y="0"/></sf:geometry>'
    )
    # `ct` is the distance from the previous cell
    grid = (
        '<sf:grid sf:numcols="1" sf:numrows="1">'
        '<sf:columns sf:count="1"><sf:grid-column sf:width="98"/></sf:columns>'
        '<sf:rows sf:count="1"><sf:grid-row sf:height="20"/></sf:rows>'
        '<sf:datasource><sf:n sf:ct="0" sf:s="cell" sf:v="42"/></sf:datasource></sf:grid>'
    )
    style = '<sf:tabular-style-ref sfa:IDREF="tabular"/>'
    table = (
        f"<sf:tabular-info>{geometry}<sf:style>{style}</sf:style>"
        f'<sf:tabular-model sf:name="Fixture" sf:id="table">{style}{grid}</sf:tabular-model>'
        "</sf:tabular-info>"
    )
    page = f"<sf:layers><sf:layer><sf:drawables>{table}</sf:drawables></sf:layer></sf:layers>"
    return iwork_xml(
        "index.xml",
        "ls:document",
        f"<ls:stylesheet><sf:styles>{styles}</sf:styles></ls:stylesheet>"
        '<ls:workspace-array><ls:workspace ls:workspace-name="Fixture">'
        f"<ls:page-info>{page}</ls:page-info></ls:workspace></ls:workspace-array>",
    )


@fixture(
    "spreadsheet/apple_numbers_2.numbers",
    opens=every(
        calculated,
        python(
            "from numbers_parser import Document\n"
            "print(Document(path).sheets[0].tables[0].cell(0, 0).value)",
            "numbers-parser",
            output="42.0",
        ),
    ),
)
def apple_numbers() -> bytes:
    """A number in a cell, for Numbers 3 (2013) and later."""

    def double(number: int, value: float) -> bytes:
        return varint(number << 3 | 1) + pack("<d", value)

    def headers(size: float) -> bytes:
        """Returns the headers of the only row or column."""
        # Number, size, visible, number of cells
        return protobuf((1, 1), (2, protobuf((1, 0), (2, size), (3, 0), (4, 1))))

    # Sheets, stylesheet, order in the sidebar, theme, calculation engine
    fields = [(1, reference(7)), (4, reference(3)), (5, reference(8)), (6, reference(10))]
    document = protobuf(*fields, (8, protobuf((1, b""), (4, reference(20)))))
    # Position, size, sheet, table
    place = protobuf((1, protobuf((1, 0.0), (2, 0.0))), (2, protobuf((1, 98.0), (2, 20.0))))
    drawing = protobuf((1, protobuf((1, place), (2, reference(7)))), (2, reference(12)))

    # Version, type (number), flags, value
    old_cell = pack("<BBHIId", 4, 2, 0, 0x20, 0, 42)
    # The same for the recent versions, whose decimal number of 128 bits has a biased exponent
    cell = pack("<BB6xI", 5, 2, 1) + (6176 << 113 | 42).to_bytes(16, "little")
    # Number, number of cells, cells and their offsets in both versions
    row = protobuf((1, 0), (2, 1), (3, old_cell), (4, zeros(2)), (5, 5), (6, cell), (7, zeros(2)))
    # Last column and row, numbers of cells and of rows, rows, version, presence of its cells
    cells = protobuf((1, 0), (2, 0), (3, 1), (4, 1), (5, row), (6, 5), (7, 1))

    # Lists of the texts, styles, formulas and formats, which are empty: number, field, kind
    lists = [(16, 4, 1), (17, 5, 4), (18, 6, 3), (19, 11, 2)]
    # Rows, columns, cells
    store = [(1, protobuf((1, 1), (2, reference(14)))), (2, reference(15))]
    store.append((3, protobuf((1, protobuf((1, 0), (2, reference(13)))))))
    store += [(field, reference(number)) for number, field, _ in lists]
    # Next strips of rows and of columns, trees of these strips
    store += [(7, 1), (8, 0), (9, protobuf((1, protobuf((1, 0), (2, 0))))), (10, b"")]
    # Identifier, content, numbers of rows and of columns, name, styles of the texts and cells
    table = [(1, "Fixture"), (4, protobuf(*store)), (6, 1), (7, 1), (8, "Fixture")]
    styles = [(24, 4), (25, 4), (26, 4), (27, 4), (18, 5), (19, 5), (20, 5), (21, 5), (3, 6)]
    table += [(field, reference(style)) for field, style in styles]
    # Default height and width
    sizes = double(16, 20) + double(17, 98)

    objects = [
        (1, 1, document),
        (7, 2, protobuf((1, "Fixture"), (2, reference(11)))),
        (8, 205, protobuf((2, reference(9)))),
        (9, 205, protobuf((3, reference(7)))),
        (10, 12009, protobuf((1, protobuf((4, reference(3)))))),
        (11, 6000, drawing),
        (12, 6001, protobuf(*table) + sizes),
        (13, 6002, cells),
        (14, 6006, headers(20.0)),
        (15, 6006, headers(98.0)),
        *((number, 6005, protobuf((1, kind), (2, 1))) for number, _, kind in lists),
    ]
    engine = [(20, 4000, protobuf((2, b"")))]
    # Styles of paragraph, of cell and of table
    return iwork(
        {4: 2022, 5: 6004, 6: 6003},
        ("Document", [20], objects),
        ("CalculationEngine", [], engine),
    )


@fixture("spreadsheet/symbolic_link.slk", opens=tabulated)
def symbolic_link() -> bytes:
    """A text and a number in two cells."""
    # Program, size of the sheet, cells, end
    return b'ID;PFixture\r\nB;Y1;X2\r\nC;Y1;X1;K"Hello"\r\nC;Y1;X2;K42\r\nE\r\n'


@fixture("spreadsheet/data_interchange_format.dif", opens=tabulated)
def data_interchange_format() -> bytes:
    """A text and a number in two cells."""
    # Version and title, numbers of columns and of rows
    header = 'TABLE 0,1 "Fixture" VECTORS 0,2 "" TUPLES 0,1 "" DATA 0,0 ""'
    # Beginning of the row, text, number, end
    values = '-1,0 BOT 1,0 "Hello" 0,42 V -1,0 EOD'
    return "".join(f"{line}\r\n" for line in f"{header} {values}".split()).encode()


# Validates a document with the schema that Gnumeric publishes
gnumeric_schema = python(
    """
import urllib.request
from lxml import etree
site = "https://gitlab.gnome.org/GNOME/gnumeric/-/raw/master/gnumeric.xsd"
schema = etree.XMLSchema(etree.fromstring(urllib.request.urlopen(site).read()))
schema.assertValid(etree.parse(path))
print("valid")
""",
    "lxml",
    output="valid",
)


@fixture("spreadsheet/gnumeric_2.gnumeric", opens=gnumeric_schema)
def gnumeric_xml() -> bytes:
    """A number in a cell, in an uncompressed document."""

    def element(name: str, *content: str, **attributes: float) -> str:
        values = "".join(f' {key}="{value}"' for key, value in attributes.items())
        return f"<gnm:{name}{values}>{''.join(content)}</gnm:{name}>"

    sheet = [
        element("Name", "Fixture"),
        element("Zoom", "1"),
        element("PrintInformation"),
        element("Styles"),
        element("Cols", DefaultSizePts=48),
        element("Rows", DefaultSizePts=12),
        element("Selections", CursorCol=0, CursorRow=0),
        # The type 40 is a real number
        element("Cells", element("Cell", "42", Row=0, Col=0, ValueType=40)),
    ]
    name = '<gnm:SheetName gnm:Cols="256" gnm:Rows="65536">Fixture</gnm:SheetName>'
    content = [
        element("Attributes"),
        element("SheetNameIndex", name),
        element("Sheets", element("Sheet", *sheet)),
        element("UIData", SelectedTab=0),
    ]
    root = 'gnm:Workbook xmlns:gnm="http://www.gnumeric.org/v10.dtd"'
    return f"{XML}<{root}>{''.join(content)}</gnm:Workbook>".encode()


@fixture("spreadsheet/gnumeric_1.gnumeric", opens=calculated)
def gnumeric() -> bytes:
    """The same document, compressed with gzip."""
    document = gnumeric_xml()
    # Signature, method (Deflate), no flags nor date, no particular level, unknown system
    header = b"\x1f\x8b\x08" + zeros(6) + b"\xff"
    return header + deflate(document) + pack("<II", zlib.crc32(document), len(document))


@fixture("spreadsheet/lotus123_worksheet_1.wk1", opens=calculated)
def lotus123_worksheet() -> bytes:
    """A number in a cell, for Lotus 1-2-3 Release 2."""
    # Version, first and last cells, automatic calculation
    start = record(0, pack("<H", 0x406)) + record(6, zeros(8)) + record(2, b"\xff")
    # Format, column, row, value
    return start + record(0xD, pack("<BHHh", 0xF1, 0, 0, 42)) + record(1)


def lotus123(version: int, *records: bytes) -> bytes:
    """Returns a worksheet with a single cell, for Lotus 1-2-3 Release 3 and later."""
    # Version, revision, first and last cells, number of saves, constants
    start = record(0, pack("<HH8xH2xBB8x", version, 4, 1, 1, 2))
    # Sheet, first column, number of columns, first and last rows
    column = record(0x1F, pack("<BBBxHH", 0, 0, 1, 0, 0))
    return start + column + b"".join(records) + record(1)


@fixture("spreadsheet/lotus123_worksheet_2.wk3", opens=calculated)
def lotus123_worksheet3() -> bytes:
    """A number in a cell, for Lotus 1-2-3 Release 3."""
    # Place of the cursor, sheet and width of its columns
    view = record(5, zeros(16)) + record(6, pack("<4xB", 9))
    # Row, sheet, column, value with an extended precision: significand, exponent
    return lotus123(0x1000, view, record(0x17, pack("<HBBQH", 0, 0, 0, 42 << 58, 0x4004)))


@fixture("spreadsheet/lotus123_worksheet_3.123", opens=calculated)
def lotus123_worksheet9() -> bytes:
    """A number in a cell, for Lotus 1-2-3 Release 9."""
    # Constant, sheet, name
    name = record(0x23, pack("<HBB", 14000, 0, 0) + b"Fixture\0")
    # Row, sheet, column, value multiplied by 64
    return lotus123(0x1005, name, record(0x25, pack("<HBBI", 0, 0, 0, 42 << 6)))


@fixture("spreadsheet/quattro_pro_spreadsheet_1.wq1", opens=calculated)
def quattro_pro_spreadsheet_for_dos() -> bytes:
    """A number in a cell, for Quattro Pro 1 to 4, which run on MS-DOS."""
    # Version, first and last cells, automatic calculation
    start = record(0, pack("<H", 0x5120)) + record(6, zeros(8)) + record(2, b"\1")
    # Format, column, row, value
    return start + record(0xD, pack("<BHHh", 0xFF, 0, 0, 42)) + record(1)


@fixture("spreadsheet/quattro_pro_spreadsheet_2.wb2", opens=calculated)
def quattro_pro_spreadsheet_for_windows() -> bytes:
    """A number in a cell, for Quattro Pro 6, which runs on Windows."""
    # Version, first and last cells
    start = record(0, pack("<H", 0x1002)) + record(6, zeros(8))
    # Number of the sheet, its name
    sheet = record(0xCA, b"\0") + record(0xCC, b"A\0")
    # Column, sheet, row, style, value
    cell = record(0xD, pack("<BBHHh", 0, 0, 0, 0, 42))
    return start + sheet + cell + record(0xCB, b"\0") + record(1)


@fixture("spreadsheet/quattro_pro_spreadsheet_3.qpw", opens=calculated)
def quattro_pro_spreadsheet() -> bytes:
    """A number in a cell, for Quattro Pro 9 and later."""
    # Name of the program, version, constants
    content = record(1, b"QPW9" + pack("<5H", 0, 0, 1, 0, 0))

    def add(kind: int, data: bytes, listed: bool = False) -> int:
        """Adds a record, after the list of the ones of its kind, and returns its position."""
        nonlocal content
        if listed:
            # Kind, first and last ones, positions
            content += record(0x101, pack("<HHHI", kind, 0, 0, len(content) + 14))
        position = len(content)
        content += record(kind, data)
        return position

    # Largest numbers of columns and of rows, number of sheets
    book = add(0x401, pack("<18xHI", 256, 1_000_000))
    add(0x430, pack("<H", 1))
    # Number, first and last columns, first and last rows, constant, name
    name = pack("<HB", 7, 0) + b"Fixture\0"
    sheet = add(0x601, pack("<HHHIIhH", 0, 0, 0, 0, 0, -1, 0) + name, listed=True)
    # Number, first and last rows
    column = add(0xA01, pack("<HII", 0, 0, 0), listed=True)
    # First row, number of rows, type (integer), value
    add(0xC01, pack("<IIBh", 0, 1, 3, 42), listed=True)
    # Each end gives the position of the beginning, and that of the file, the one of the last end
    for kind, start in ((0xA02, column), (0x602, sheet), (0x402, book)):
        end = add(kind, pack("<II", start, 0))
    add(2, pack("<II", 0, end))
    return compound_file({"NativeContent_MAIN": content}, "eb626f5c-12a9-4f24-a0fc-01b5c2534c35")


@fixture("spreadsheet/starcalc.sdc", opens=calculated)
def starcalc() -> bytes:
    """A number in a cell, for StarCalc 5. Its styles are the standard ones, as it has none."""
    rows, version = 32000, 0x204

    def zone(kind: int, *content: bytes) -> bytes:
        data = b"".join(content)
        return pack("<HI", kind, len(data)) + data

    def text(value: str) -> bytes:
        return pack("<H", len(value)) + value.encode()

    # Character set (Windows-1252)
    characters = zone(0x422C, b"\0\1")
    # Number of cells, then their row, type (value), flags and value, no variable size
    cells = zone(0x4250, pack("<HHBBd", 1, 0, 1, 0, 42)) + zone(0x4200)
    # Number and content of each column, then their sizes
    columns = zone(0x4240, b"\0", cells) + zone(0x4200, pack("<I", len(cells)))
    # Widths and flags of the columns, heights and flags of the rows, each after its number of uses
    sizes = zone(0x4241, pack("<HHHBHHHB", 256, 1280, 256, 0, rows, 256, rows, 0))
    # Name, scenario, comment, protection, password, outline, style, ranges to print and to repeat
    options = text("Fixture") + b"\0" + text("") + b"\0" + text("") + b"\0" + text("Standard")
    options += b"\0\0\0\1"
    # Version, style, protection, password, language, automatic calculation, visible sheet, version
    flags = pack("<H", version) + text("Standard") + b"\0" + text("")
    flags += pack("<HBHHH", 0x409, 1, 0, version, rows - 1)
    table = zone(0x4222, columns, sizes, zone(0x4242, options))
    return star_office(
        "Spreadsheet",
        "StarCalc 5.0",
        "c6a5b861-85d6-11d1-89cb-008029e4b0b1",
        {
            "SfxStyleSheets": zone(0x4213, characters),
            "StarCalcDocument": zone(0x422D, zone(0x4221, flags), characters, table),
        },
    )
