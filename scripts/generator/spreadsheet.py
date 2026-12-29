"""Spreadsheets."""

from containers import compound_file, pack
from readers import libreoffice
from registry import fixture


def record(kind: int, data: bytes = b"") -> bytes:
    """Returns a record of the Binary Interchange File Format."""
    return pack("<HH", kind, len(data)) + data


def beginning(kind: int) -> bytes:
    """Returns the record that begins the globals (5) or a sheet (16), for Excel 97."""
    return record(0x809, pack("<HHHHII", 0x600, kind, 0x0DBB, 0x07CC, 0, 6))


def workbook(number: float) -> bytes:
    """Returns an Excel 97 workbook with a number in its only cell."""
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
        return beginning(5) + encoding + window + font * 4 + style * 15 + cell + sheet + end

    # First and last rows, first and last columns
    dimensions = record(0x200, pack("<IIHHH", 0, 1, 0, 1, 0))
    value = record(0x203, pack("<HHHd", 0, 0, 15, number))
    view = record(0x23E, pack("<HHHHHHI", 0x6B6, 0, 0, 0x40, 0, 0, 0))
    return globals_(len(globals_(0))) + beginning(16) + dimensions + value + view + end


@fixture("spreadsheet/sample.xls", opens=libreoffice("42", "csv"))
def microsoft_excel_spreadsheet() -> bytes:
    """A number in a cell."""
    return compound_file({"Workbook": workbook(42)}, "00020820-0000-0000-c000-000000000046")
