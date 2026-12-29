"""Spreadsheets."""

from containers import (
    OPEN_XML,
    XML,
    compound_file,
    open_document,
    open_package,
    pack,
    relationships,
    zeros,
)
from office import node, open_office, record, star_office, uniform_office, works
from readers import libreoffice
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


def open_office_sheet(suffix: str = "") -> bytes:
    """Returns a number in a cell, `suffix` being the end of its media type."""
    cell = '<table:table-cell table:value-type="float" table:value="42"/>'
    row = f"<table:table-column/><table:table-row>{cell}</table:table-row>"
    table = f"<table:table>{row}</table:table>"
    return open_office(f"application/vnd.sun.xml.calc{suffix}", "spreadsheet", table)


@fixture("spreadsheet/sun_xml_calc.sxc", opens=calculated)
def sun_xml_calc() -> bytes:
    """A number in a cell."""
    return open_office_sheet()


@fixture("spreadsheet/sun_xml_calc_template.stc", opens=calculated)
def sun_xml_calc_template() -> bytes:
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
