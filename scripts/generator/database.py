"""Databases, tables of statistical programs and serialized objects."""

import base64
import hashlib
import hmac
import math
import string
import sys
from collections.abc import Iterable
from itertools import accumulate, zip_longest
from struct import iter_unpack

from archive import WINDOWS_DATE
from ciphers import aes_encrypt
from containers import (
    CREATOR,
    DATE,
    align,
    compound_file,
    open_document,
    pack,
    zeros,
    zlib_stream,
)
from office import record, works
from readers import command, every, libreoffice, python
from registry import Reader, fixture

# Size of the pages of Access, sizes of its types and formats of the ones whose size is fixed:
# boolean, integers, date, bytes, text, object, long text
PAGE = 4096
SIZES = {1: 1, 3: 2, 4: 4, 8: 8, 9: 510, 10: 510, 11: 0, 12: 0}
FORMATS = {3: "<H", 4: "<I", 8: "<d"}

# Columns of the catalog of Access and of its table of rights, with their types
CATALOG = {"Id": 4, "ParentId": 4, "Name": 10, "Type": 3, "DateCreate": 8, "DateUpdate": 8}
CATALOG |= {"Owner": 9, "Flags": 4, "Database": 12, "Connect": 12, "ForeignName": 10}
CATALOG |= {"RmtInfoShort": 9, "RmtInfoLong": 11, "Lv": 11, "LvProp": 11, "LvModule": 11}
CATALOG |= {"LvExtra": 11}
RIGHTS = {"ObjectId": 4, "SID": 9, "ACM": 4, "FInheritable": 1}

# Weights that sort the letters in the indexes of Access
WEIGHTS = bytes.maketrans(
    b"abcdefghijklmnopqrstuvwxyz",
    bytes.fromhex("4a4c4d4f51535557595b5c5e6062646668696b6d6f7173757678"),
)

# A field of a Works database is a named range: name, first column and row, last column and row
FIELD = record(0xB, b"Name".ljust(16, b"\0") + pack("<4H", 0, 0, 0, 0xFFF))

# Asks an instance of LibreOffice for the query of an OpenDocument database
QUERY = """
import os, signal, subprocess, sys, time, uno
address = f"pipe,name=fixture{os.getpid()};urp"
options = ["--headless", f"-env:UserInstallation=file://{os.getcwd()}/profile"]
office = subprocess.Popen(["soffice", *options, f"--accept={address}"], start_new_session=True)
create = uno.getComponentContext().ServiceManager.createInstance
resolver = create("com.sun.star.bridge.UnoUrlResolver")
try:
    for attempt in range(60):
        try:
            context = resolver.resolve(f"uno:{address};StarOffice.ComponentContext")
            break
        except Exception:
            time.sleep(1)
    databases = context.ServiceManager.createInstance("com.sun.star.sdb.DatabaseContext")
    queries = databases.getByName("file://" + sys.argv[1]).QueryDefinitions
    print(queries.getByName("Fixture").Command)
finally:
    os.killpg(office.pid, signal.SIGKILL)
"""


def dbase_table(row: str, value: str) -> Reader:
    """Returns a reader that looks for the only row of a dBASE table, then for its value."""
    code = "from dbfread import DBF; print([dict(row) for row in DBF(path)])"
    return every(python(code, "dbfread", output=row), libreoffice(value, "csv"))


def statistics(kind: str, value: str = "Hello") -> Reader:
    """Returns a reader that looks for the only value of a table with a function of ReadStat."""
    code = f"import pyreadstat; print(pyreadstat.read_{kind}(path)[0].to_csv())"
    return python(code, "pyreadstat", "pandas", output=f"\n0,{value}")


def dbase(version: int, page: int, field: bytes, value: bytes, link: bytes = b"") -> bytes:
    """Returns a dBASE table with a value in its only field.

    The header may end with a link to the database of the table.
    """
    # Version, date (since 1900), rows, sizes of the header and of a row, code page
    size = 65 + len(link)
    header = pack("<BBBBIHH17xBxx", version, 126, 1, 1, 1, size, 1 + len(value), page)
    # A row starts with a space, or with a star when it is deleted
    return header + field + b"\r" + link + b" " + value + b"\x1a"


@fixture("database/dbase_1.dbf", opens=dbase_table("[{'TEXT': 'Hello'}]", "Hello"))
def dbase3() -> bytes:
    """A text, for dBASE III."""
    # Name, type, size, decimals
    return dbase(3, 0, pack("<11sc4xBB14x", b"TEXT", b"C", 5, 0), b"Hello")


@fixture("database/dbase_2.dbf", opens=dbase_table("[{'NUMBER': 42}]", "42"))
def visual_foxpro() -> bytes:
    """A number, for Visual FoxPro, in a table that belongs to no database."""
    # Name, type, position, size, decimals
    field = pack("<11scIBB14x", b"NUMBER", b"I", 1, 4, 0)
    return dbase(0x30, 3, field, pack("<i", 42), zeros(263))


@fixture(
    "database/duckdb.duckdb",
    opens=python(
        "import duckdb; print(duckdb.connect(path, read_only=True).sql('pragma database_size'))",
        "duckdb",
        output="262144",
    ),
)
def duckdb() -> bytes:
    """An empty database, whose three headers take 4,096 bytes each."""

    def header(content: bytes) -> bytes:
        """Returns a header, which starts with its checksum."""
        content = content.ljust(4088, b"\0")
        checksum = 5381
        for (value,) in iter_unpack("<Q", content):
            checksum ^= value * 0xBF58476D1CE4E5B9 % 2**64
        return pack("<Q", checksum) + content

    # Signature, version of the storage, flags, version of the program
    main = header(b"DUCK" + pack("<Q32x", 64) + b"v1.0.0")
    # Writes, first block, free blocks, number of blocks, sizes of a block and of a vector
    database = header(pack("<QqqQQQ", 0, -1, -1, 0, 1 << 18, 2048))
    return main + database * 2


@fixture(
    "database/keepass_database.kdbx",
    opens=python(
        "from pykeepass import PyKeePass; print(PyKeePass(path, password='test').entries[0].title)",
        "pykeepass",
        output="Hello",
    ),
)
def keepass_database() -> bytes:
    """An entry in a KDBX 4 database, whose password is `test`."""

    def sha256(data: bytes) -> bytes:
        return hashlib.sha256(data).digest()

    def sha512(data: bytes) -> bytes:
        return hashlib.sha512(data).digest()

    def field(kind: int, data: bytes) -> bytes:
        return bytes([kind]) + pack("<I", len(data)) + data

    def parameter(kind: int, name: bytes, value: bytes) -> bytes:
        return field(kind, name) + pack("<I", len(value)) + value

    # A real database draws these values at random
    seed, vector, salt = sha256(b"seed"), sha256(b"vector")[:16], sha256(b"salt")

    # The key of the password goes through a single round of AES
    key = sha256(sha256(b"test"))
    key = sha256(b"".join(aes_encrypt(salt, key[at : at + 16]) for at in (0, 16)))
    derivation = pack("<H", 0x100)
    derivation += parameter(0x42, b"$UUID", bytes.fromhex("c9d9f39a628a4460bf740d08c18a4fea"))
    derivation += parameter(5, b"R", pack("<Q", 1)) + parameter(0x42, b"S", salt) + b"\0"

    # Signatures, version, cipher (AES), no compression, seeds, key derivation, end
    header = bytes.fromhex("03d9a29a67fb4bb5") + pack("<I", 0x40000)
    header += field(2, bytes.fromhex("31c1f2e6bf714350be5805216afc5aff")) + field(3, zeros(4))
    header += field(4, seed) + field(7, vector) + field(11, derivation) + field(0, b"\r\n\r\n")

    def identifier(value: int) -> str:
        return base64.b64encode(bytes([value]) * 16).decode()

    entry = (
        f"<Entry><UUID>{identifier(2)}</UUID>"
        "<String><Key>Title</Key><Value>Hello</Value></String></Entry>"
    )
    group = f"<Group><UUID>{identifier(1)}</UUID><Name>Root</Name>{entry}</Group>"
    document = f'<?xml version="1.0"?><KeePassFile><Meta/><Root>{group}</Root></KeePassFile>'
    # Cipher of the protected values (ChaCha20) and its key, end, document, padding
    body = field(1, pack("<I", 3)) + field(2, sha512(b"stream")) + field(0, b"")
    body += document.encode()
    padding = 16 - len(body) % 16
    body += bytes([padding]) * padding

    block, encrypted = vector, b""
    for at in range(0, len(body), 16):
        mixed = bytes(a ^ b for a, b in zip(block, body[at : at + 16], strict=True))
        block = aes_encrypt(sha256(seed + key), mixed)
        encrypted += block

    def sign(index: int, data: bytes) -> bytes:
        """Authenticates a block, the header being the last possible one."""
        block_key = sha512(pack("<Q", index) + sha512(seed + key + b"\1"))
        return hmac.digest(block_key, data, "sha256")

    def signed(index: int, data: bytes) -> bytes:
        size = pack("<I", len(data))
        return sign(index, pack("<Q", index) + size + data) + size + data

    authentication = sha256(header) + sign(2**64 - 1, header)
    return header + authentication + signed(0, encrypted) + signed(1, b"")


@fixture(
    "database/sqlite3.sqlite",
    opens=command(
        *("sqlite3", "{}", "pragma integrity_check; select * from fixture"), output="ok\nHello"
    ),
)
def sqlite3() -> bytes:
    """A table with a text."""

    def leaf(row: bytes, start: bytes = b"") -> bytes:
        """Returns a page with a row, which is stored at its end after its size and its number."""
        at = 510 - len(row)
        # Leaf of a table: free blocks, rows, start of their content, fragments, positions
        page = start + b"\x0d" + pack(">HHHBH", 0, 1, at, 0, at)
        return page.ljust(at, b"\0") + bytes([len(row), 1]) + row

    # Page size, versions, reserved space, fractions of the payload
    header = b"SQLite format 3\0" + pack(">HBBBBBB", 512, 1, 1, 0, 64, 32, 32)
    # Changes, pages, free list, schema version, schema format, cache, vacuum, encoding (UTF-8)
    header += pack(">12I", 1, 2, 0, 0, 1, 4, 0, 0, 1, 0, 0, 0) + zeros(20)
    # Changes when the version was written, version of the library
    header += pack(">II", 1, 3_045_000)
    # A row starts with the size of this list and with its types: 13 and twice the size for a text,
    # 1 for a byte
    command = b"CREATE TABLE fixture(text)"
    # Type, name, table, page, command
    schema = bytes([6, 23, 27, 27, 1, 65]) + b"table" + b"fixture" * 2 + b"\2" + command
    return leaf(schema, header) + leaf(bytes([2, 23]) + b"Hello")


@fixture(
    "database/windows_registry_hive.hiv",
    # The first library checks the blocks of the file, the second one also reads the rights
    opens=every(
        python(
            "import pyregf; file = pyregf.file(); file.open(path); key = file.get_root_key();"
            "(value,) = key.values;"
            "print(file.is_corrupted(), key.name, value.name, value.get_data_as_string())",
            "libregf-python",
            output="False Fixture Text Hello",
        ),
        python(
            "from regipy.registry import RegistryHive; key = RegistryHive(path).root;"
            "(value,) = key.iter_values(); rights = key.get_security_key_info();"
            "print(value.value, rights['owner'], [right['sid'] for right in rights['dacl']])",
            "regipy",
            output="Hello S-1-5-32-544 ['S-1-5-32-544']",
        ),
    ),
)
def windows_registry_hive() -> bytes:
    """A key with a text."""

    def cell(content: bytes) -> bytes:
        """Returns a cell in use, whose size is negative."""
        data = align(zeros(4) + content, 8)
        return pack("<i", -len(data)) + data[4:]

    title, name, text = b"Fixture", b"Text", "Hello\0".encode("utf-16-le")
    # Administrators: version, count of the numbers, authority, numbers
    group = pack(">BBHI", 1, 2, 0, 5) + pack("<II", 32, 544)
    # Type (allowed), inherited by the keys below, size, every right
    right = pack("<BBHI", 0, 2, 8 + len(group), 0xF003F) + group
    # Version, size, count
    rights = pack("<HHI", 2, 8 + len(right), 1) + right
    # Version, flags (rights, positions rather than addresses), then the positions of the owner, of
    # its group, of the audited accesses (none) and of the rights
    descriptor = pack("<HHIIII", 1, 0x8004, 20, 36, 0, 52) + group * 2 + rights

    # The positions, which the first turn finds, do not change the sizes
    places = [0] * 5
    for _ in range(2):
        first, security, values, value, data = places
        # Flags (first key, permanent, name in ASCII), date, accesses, no parent
        key = b"nk" + pack("<HQIi", 0x2C, WINDOWS_DATE, 0, -1)
        # Numbers of keys below, on the disk and in memory, then their lists (none)
        key += pack("<IIii", 0, 0, -1, -1)
        # Number of values, their list, rights, no class
        key += pack("<IIIi", 1, values, security, -1)
        # Longest name and class of a key below, name in UTF-16 and content of a value, unused
        key += pack("<5I", 0, 0, 2 * len(name), len(text), 0)
        # Sizes of the name and of the class
        key += pack("<HH", len(title), 0) + title
        contents = [
            key,
            # Next and previous rights (the same ones), number of keys that have them, size
            b"sk" + pack("<HIIII", 0, security, security, 1, len(descriptor)) + descriptor,
            pack("<I", value),
            # Size of the name, size, position and type (text) of the content, name in ASCII
            b"vk" + pack("<HIIIHH", len(name), len(text), data, 1, 1, 0) + name,
            text,
        ]
        cells = [cell(content) for content in contents]
        places = list(accumulate(map(len, cells), initial=32))[:-1]
    # Position, size, date
    block = b"hbin" + pack("<II8xQ4x", 0, 4096, WINDOWS_DATE) + b"".join(cells)
    # The size of a free cell is positive
    block = (block + pack("<I", 4096 - len(block))).ljust(4096, b"\0")

    # Changes begun and done, date, version, kind (main file), format, first key, size of the
    # blocks, size of the sectors divided by 512, then name of the file
    header = b"regf" + pack("<IIQ7I", 1, 1, WINDOWS_DATE, 1, 5, 0, 1, first, len(block), 1)
    header = (header + "fixture.hiv".encode("utf-16-le")).ljust(508, b"\0")
    checksum = 0
    for (number,) in iter_unpack("<I", header):
        checksum ^= number
    return (header + pack("<I", checksum)).ljust(4096, b"\0") + block


# Date in seconds since 1960, and mask of the page numbers of a SAS file, which is drawn at random
SAS_DATE = DATE + 315_619_200
SAS_MASK = 0xFEDCBA98


def sas_file(kind: str, windows: bool, *pages: bytes) -> bytes:
    """Returns a file in the 32-bit format of SAS 9, whose pages start with room for their number.

    Numbers of 64 bits are aligned on 8 bytes for Windows, but only on 4 bytes for Unix.
    """
    # Identifier and character set (UTF-8, or none for a catalog)
    identifier, characters = {"DATA": ("60", "14"), "CATALOG": ("63", "00")}[kind]
    # Alignment (32 bits), byte order (little-endian), system
    system = "2222003333010232" if windows else "2222003222010231"
    header = bytes.fromhex(
        f"{'00' * 12}c2ea81{identifier}b31411cfbd92080009c7318c181f1011{system}"
        # Constants, among which the character set
        f"04000000000000{characters}00000301181f1011{system}"
        f"04{'33012333' if windows else '32012222'}00{characters * 2}00100301{'00' * 8}"
    )
    header += b"SAS FILE" + b"FIXTURE".ljust(32) + zeros(32) + kind.ljust(8).encode()
    # Creation, modification, offsets from the universal time, sizes of the header and of a page
    header += zeros(4 * windows) + pack("<4d", SAS_DATE, SAS_DATE, 0, 0)
    header += pack("<3I8x", 1024, len(pages[0]), len(pages))
    header += b"9.0401M5" + (b"X64_10PRO" if windows else b"Linux").ljust(64, b"\0")
    # Lowest bits of the creation date, which mask the three passwords (none)
    date = pack("<d", SAS_DATE)[:4]
    header += date + bytes(a ^ b for a, b in zip(date, b"LNoe", strict=True)) * 3
    # Mask of the page numbers, creation
    header += pack("<16xI4xd", SAS_MASK, SAS_DATE)
    numbered = (pack("<I", SAS_MASK ^ rank) + page[4:] for rank, page in enumerate(pages, 1))
    return header.ljust(1024, b"\0") + b"".join(numbered)


@fixture("database/sas_data_set.sas7bdat", opens=statistics("sas7bdat"))
def sas_data_set() -> bytes:
    """A row with a text, in the 32-bit format of SAS 9."""
    page_size, row = 2048, b"Hello"
    # Rows that fit in this page, then in one without description: each one also takes one bit in
    # a list of the deleted ones
    first, others = 188, 8 * (page_size - 24) // (8 * len(row) + 1)

    def reference(offset: int, length: int) -> bytes:
        """Returns a reference to the texts: number of their part, offset, length."""
        return pack("<3H", 0, offset, length)

    def variable(signature: int, content: bytes) -> bytes:
        """Returns a part of the description whose size varies: signature, size, content."""
        return pack("<IH6x", signature, len(content) + 8) + content + zeros(8)

    # Character set (UTF-8), comment, type of the table, procedure that made it, name of the column
    texts = zeros(3) + b"\x14" + b" " * 16 + b"DATASTEP" + b"Text"
    # Signature, constant, parts of the description, flags, size and number of the rows, no deleted
    # one, no index, formats of the columns, size of their names
    size = pack("<3I4x9I", 0xF7F7F7F7, 651, 10, 0x4223011, len(row), 1, 0, 0, 1, 0, 0, 4)
    # Size of the page, rows that it can have, unused field, number of the page
    size += pack("<I4xIq148xI40x", page_size, first, -1, SAS_MASK ^ 1)
    # Page and position of the second and last parts, of the first and last rows, of a format
    size += pack("<10I40x", 1, 2, 1, 7, 1, 9, 1, 9, 1, 7)
    # Character set, label, type of the table, compression, comment, procedure
    size += reference(8, 4) + zeros(6) + reference(20, 8) + zeros(6)
    size += reference(12, 8) + reference(28, 8) + zeros(36)
    # Constants, parts with texts, size of the longest name, rows of a page, rows, no padding
    size += pack("<4H14xH8xI15xB12x", 4, 1, 1, 4, others, 1, 1)
    # Signature, size of the largest part, types of the parts, known types, constant
    counts = pack("<4I40xI4x", 0xFFFFFC00, len(texts) + 8, 3, 7, 1804)
    for signature, position in ((0xFFFFFFFC, 6), (0xFFFFFFFD, 4), (0xFFFFFFFF, 5)):
        # Page and position of the first and last parts of this type
        counts += pack("<5I", signature, 1, position, 1, position)
    counts += b"".join(pack("<I16x", 0xFFFFFF00 + kind) for kind in (0xFE, 0xFB, 0xFA, 0xF9))
    parts = [
        size,
        # Signature, number of columns
        pack("<II4x", 0xF6F6F6F6, 1),
        counts.ljust(304, b"\0"),
        variable(0xFFFFFFFD, texts),
        # Name of the column
        variable(0xFFFFFFFF, reference(36, 4) + zeros(2)),
        # Position in the row, size, length of the name (8 at most), type (text)
        variable(0xFFFFFFFC, pack("<IIHBx", 0, len(row), 0x400, 2)),
        # Signature, no format nor label
        pack("<I48x", 0xFFFFFBFE),
    ]
    pointers, offset = b"", page_size
    for part in parts:
        offset -= len(part)
        # Position, size, compression, type
        pointers += pack("<IIBB2x", offset, len(part), 0, part[0] in (0xFC, 0xFD, 0xFF))
    pointers += pack("<IIBB2x", offset, 0, 1, 0)
    free = offset - 24 - len(pointers) - len(row) - 1
    # Unused bytes, type (description and rows), blocks, parts of the description
    page = pack("<12xIHHH2x", free, 0x200, 9, 8) + pointers + row
    return sas_file("DATA", False, page.ljust(offset, b"\0") + b"".join(reversed(parts)))


@fixture(
    "database/sas_catalog.sas7bcat",
    opens=python(
        "import pyreadstat; catalog = pyreadstat.read_sas7bcat(path)[1];"
        "print(catalog.table_name, catalog.value_labels)",
        *("pandas", "pyreadstat"),
        output="FIXTURE {'FIXTURE.': {42.0: 'Hello'}}",
    ),
)
def sas_catalog() -> bytes:
    """A format that shows the number 42 as a text.

    The layout comes from ReadStat and, for all that it ignores, from what the files of SAS have in
    common: pages of 4,096 bytes, for the directory, the descriptions of the entries, the map of the
    pages and the entries.
    """
    size, start, text, tolerance = 4096, 864, b"Hello", 1e-12
    pages, descriptions = [], b""

    def entry(room: int, flags: int, records: dict[int, bytes], *details: bytes) -> None:
        """Adds an entry, made of records by type, on a page of its own, and its description."""
        nonlocal descriptions
        page, sizes = len(pages) + 3, [len(content) for content in records.values()]
        data = b"".join(pack("<HI", kind, len(records[kind])) + records[kind] for kind in records)
        # No next part, size, then page, position and room of this part
        pages.append((pack("<22xHIHH", len(data), page, 16, room) + data).ljust(size, b"\0"))
        # Signature, page, position, creation, modification
        descriptions += pack("<4sII4xdd", b"XLSR", page, 16, SAS_DATE, SAS_DATE)
        # Flags, number of the records, their size, that of the longest one, size of the page
        descriptions += pack("<5I2x", flags, len(sizes), sum(sizes), max(sizes), size)
        # Attributes, page and position of the last part, letter, numbers of pages, comment
        attributes, letter, comment = details
        descriptions += pack("<18s4xII31x", attributes.ljust(18), page, 16)
        descriptions += pack("<9sII44x40s", letter.ljust(9), 1, 1, comment)

    # Map of the pages, with a bit for each one that has room, except for the last one
    entry(size - 16, 20, {106: zeros(256)}, b"", b"\0", b"")
    # Name, date, type (numbers), lowest, highest and usual widths, size of the label, numbers of
    # the values and of the labels, tolerance
    widths = 1, 40, len(text), len(text)
    settings = pack("<2x8s6xd5H2xII4xd", b"FIXTURE ", SAS_DATE, 1, *widths, 1, 1, tolerance)
    # Constant, sizes of all the labels and of all the values, largest sizes of both ends of a value
    # and of a label, constants
    settings += pack("<2xH8xII16x5H18x", 4, 16, 48, 16, 16, len(text), 1, 0x200)
    # Type (number), rank of the label, then both ends without and with the tolerance, which are in
    # big-endian order and have the opposite sign
    value = pack("<I4xI4x", 1, 0) + pack(">4d", -42, -42, tolerance - 42, -tolerance - 42)
    # Constant, size, label
    label = pack("<HH", 6, len(text)) + text + b"\0"
    # The largest sizes come again as text, and the room is a multiple of 255 bytes
    attributes = f"O{16:04X}{16:04X}{len(text):04X}{0:04X}".encode()
    entry(255, 0, {3: settings, 4: value, 5: label}, attributes, b"F", b" " * 40)

    # Kind, name, page and position of the description, flag of the system, size of the name
    names = [(b"SYSRESR ", b"PGBITMAP", start, 16), (b"FORMAT  ", b"FIXTURE", start + 216, 0)]
    directory = b"".join(
        pack("<8s32sIHBB4x", kind, name, 2, position, flag, len(name))
        for kind, name, position, flag in names
    )
    # Constant, size of the page, number of names with one more and without, free bytes
    free = size - 28 - len(directory)
    header = pack("<12xI4H4x", 1, size, len(names) + 1, len(names), free)
    # Signature, end of the last page, size of a page, their number, free bytes of the last one
    index = pack("<16x4s264xI4x3I", b"XLCH", 16 + 255, size, 4, size - 16 - 255)
    # Constant, page and end of the descriptions, constant, size of a comment, number of formats,
    # twice
    index += pack("<3I8xI2xHII", 1, 2, start + len(descriptions), 1, 40, 1, 1)
    first = header.ljust(size - len(directory), b"\0") + directory
    second = (index.ljust(start, b"\0") + descriptions).ljust(size, b"\0")
    return sas_file("CATALOG", True, first, second, *pages)


@fixture("database/sas_transport_file.xpt", opens=statistics("xport"))
def sas_transport_file() -> bytes:
    """A row with a text, in the version 5 of the format, made of records of 80 characters."""
    date = "01JAN26:00:00:00"

    def header(kind: str, values: str = "") -> str:
        return f"HEADER RECORD*******{kind:8}HEADER RECORD!!!!!!!{values:0<30}  "

    def description(name: str, kind: str) -> str:
        """Returns the program, name, kind, version, system, creation and modification."""
        return f"{'SAS':8}{name:8}{kind:8}{'9.4':8}{'Linux':32}{date}{date:80}"

    # The last field of the second header is the size of the description of a variable
    text = header("LIBRARY") + description("SAS", "SASLIB")
    text += header("MEMBER", f"{'16':0>19}{'140':0>11}") + header("DSCRPTR")
    text += description("FIXTURE", "SASDATA") + header("NAMESTR", "0000000001")
    # Type (text), hash, size, number, name, label, format, its size, decimals and alignment
    variable = pack(">4H8s40s8s3H2x", 2, 0, 5, 1, b"TEXT    ", b" " * 40, b" " * 8, 0, 0, 0)
    # Format to read it, its size and decimals, position
    variable += pack(">8sHHI52x", b" " * 8, 0, 0, 0)
    return text.encode() + variable.ljust(160) + header("OBS").encode() + b"Hello".ljust(80)


def spss(signature: bytes, compression: int) -> bytes:
    """Returns the description of an SPSS table with a text of 5 characters in its only row."""
    program = b"@(#) SPSS DATA FILE Fixture"
    # Layout, values of a row, compression, no weight, rows, bias of the compressed numbers
    header = signature + program.ljust(60) + pack("<5id", 2, 1, compression, 0, 1, 100)
    # Date, time, label
    header += b"01 Jan 26" + b"00:00:00" + b"Fixture".ljust(64) + zeros(3)
    # Kind of record, size, no label, no missing value, formats (A5), name
    variable = pack("<6i8s", 2, 5, 0, 0, 0x10500, 0x10500, b"TEXT    ")
    # Kind of record, kind of information, size and number of the values, version of the program,
    # machine, numbers (IEEE 754), compression, byte order (little-endian), character set (UTF-8)
    machine = pack("<12i", 7, 3, 4, 8, 1, 0, 0, -1, 1, 1, 2, 65001)
    # The same, then missing, highest and lowest values
    highest = sys.float_info.max
    numbers = pack("<4i3d", 7, 4, 8, 3, -highest, highest, math.nextafter(-highest, 0))
    return header + variable + machine + numbers + pack("<ii", 999, 0)


@fixture("database/spss_data_file_1.sav", opens=statistics("sav"))
def spss_data_file() -> bytes:
    """A row with a text."""
    return spss(b"$FL2", 0) + b"Hello   "


@fixture("database/spss_data_file_2.zsav", opens=statistics("sav"))
def spss_compressed_data_file() -> bytes:
    """The same row, compressed with zlib, for SPSS 21 and later."""
    description = spss(b"$FL3", 2)
    # A block of 8 codes (the value follows, end of the file), then the value
    data = bytes([253, 252]) + zeros(6) + b"Hello   "
    block = zlib_stream(data)
    # Positions of this header and of the trailer, size of the trailer
    start = len(description)
    header = pack("<3q", start, start + 24 + len(block), 48)
    # Bias, zero, size and number of the blocks
    trailer = pack("<qqii", -100, 0, 0x3FF000, 1)
    # Positions of the block without and with compression, sizes without and with it
    trailer += pack("<qqii", start, start + 24, len(data), len(block))
    return description + header + block + trailer


@fixture("database/spss_portable_file.por", opens=statistics("por", "42.0"))
def spss_portable_file() -> bytes:
    """A row with a number, as a text in lines of 80 characters."""
    digits = string.digits + string.ascii_uppercase

    def field(value: str) -> str:
        """Returns a text after its length, which is in base 30 as every number."""
        return f"{digits[len(value)]}/{value}"

    # Characters that the file can use, by position, a zero replacing the ones that it cannot
    table = "0" * 64 + digits + string.ascii_lowercase
    table += " .<(+0&[]!$*);^-/|,%_>?`:#@'=\"".ljust(36, "0")
    table += "~".ljust(22, "0") + "{}\\".ljust(72, "0")
    # Signature, version, date, time, program
    text = f"SPSSPORTA{field('20260101')}{field('000000')}1{field(CREATOR)}"
    # Number of variables, of digits, then variable: size (none for a number), name, formats (F8.0)
    text += f"41/5B/70/{field('NUMBER')}{'5/8/0/' * 2}"
    # Values (42), end
    text += "F1C/Z"
    # The title is in EBCDIC, in ASCII, then in three obsolete sets that ASCII can replace
    title = "ASCII SPSS PORT FILE".ljust(40)
    data = align(title.encode("cp037") + (title * 4 + table + text).encode(), 80, b"Z")
    return b"".join(data[at : at + 80] + b"\r\n" for at in range(0, len(data), 80))


@fixture("database/stata_data_file_1.dta", opens=statistics("dta"))
def stata_data_file() -> bytes:
    """A row with a text, for Stata 14 and later."""

    def part(name: str, content: bytes = b"") -> bytes:
        return f"<{name}>".encode() + content + f"</{name}>".encode()

    # Numbers of variables and of rows, no label, no date
    counts = part("K", pack("<H", 1)) + part("N", pack("<Q", 1))
    counts += part("label", zeros(2)) + part("timestamp", b"\0")
    parts = [
        b"<stata_dta>"
        + part("header", part("release", b"118") + part("byteorder", b"LSF") + counts),
        part("map", zeros(112)),
        # The type of a text is its size
        part("variable_types", pack("<H", 5)),
        part("varnames", b"Text".ljust(129, b"\0")),
        part("sortlist", zeros(4)),
        part("formats", b"%9s".ljust(57, b"\0")),
        part("value_label_names", zeros(129)),
        part("variable_labels", zeros(321)),
        part("characteristics"),
        part("data", b"Hello"),
        part("strls"),
        part("value_labels"),
        b"</stata_dta>",
    ]
    # Positions of the parts and of the end
    parts[1] = part("map", pack("<14Q", *accumulate(map(len, parts), initial=0)))
    return b"".join(parts)


@fixture("database/stata_data_file_2.dta", opens=statistics("dta"))
def stata12_data_file() -> bytes:
    """The same row, for Stata 12."""
    # Version, byte order (little-endian), constant, variables, rows, no label, no date
    header = pack("<BBBxHI99x", 115, 2, 1, 1, 1)
    # Type (size of the text), name, not sorted, format, no labels, no other description
    return header + pack("<B33s4x49s119x", 5, b"Text", b"%9s") + b"Hello"


def rc4(key: bytes, data: bytes) -> bytes:
    """Encrypts or decrypts at most 255 bytes with RC4."""
    state, j = list(range(256)), 0
    for i in range(256):
        j = (j + state[i] + key[i % len(key)]) % 256
        state[i], state[j] = state[j], state[i]
    output, j = [], 0
    for i, byte in enumerate(data, 1):
        j = (j + state[i]) % 256
        state[i], state[j] = state[j], state[i]
        output.append(byte ^ state[(state[i] + state[j]) % 256])
    return bytes(output)


def access(engine: bytes, version: int, build: int) -> bytes:
    """Returns an Access database without any table, except the two that its engine requires.

    They are the catalog and the rights on its objects. This engine refuses less than ten pages:
    header, free pages, definitions of both tables, their pages, three indexes, their rows.
    """
    date, maps = DATE / 86400 + 25569, []

    def bitmap(pages: Iterable[int]) -> bytes:
        """Returns a map with a bit for each page."""
        return zeros(5) + sum(1 << page for page in pages).to_bytes(64, "little")

    def used(*pages: int) -> bytes:
        """Adds a map to the fifth page and returns its position."""
        maps.append(bitmap(pages))
        return pack("<I", 0x400 + len(maps) - 1)

    def text(value: str) -> bytes:
        return pack("<H", 2 * len(value)) + value.encode("utf-16le")

    def definition(columns: dict[str, int], rows: int, page: int, *indexes: tuple) -> bytes:
        """Returns the page that defines a table, whose rows are on another `page`.

        An index has a name, a page, flags, a kind (1 when it is primary) and columns.
        """
        offset, variable, values = 0, 0, b""
        body = pack("<4xI4x", rows) * len(indexes)
        for number, (name, kind) in enumerate(columns.items()):
            # Hidden and updatable, of fixed size, identifier of a user
            flags = 0x12 | (kind <= 8) | (name in ("Owner", "SID")) << 5
            # Type, tag, number, previous columns of variable size, language, flags, position, size
            body += pack("<BIHH2xI", kind, 1625, number, variable, 0x409)
            body += pack("<B5xHH", flags, offset, SIZES[kind])
            offset += SIZES[kind] if kind <= 8 else 0
            variable += kind > 8
            # Pages of the long values
            values += pack("<H", number) + used() + used() if kind > 10 else b""
        body += b"".join(map(text, columns))
        for _, at, flags, _, keys in indexes:
            # Tag, at most ten columns in ascending order, map, page, flags
            order = b"".join(pack("<HB", key, 1) for key in keys) + b"\xff\xff\0" * 10
            body += pack("<I", 1923) + order[:30] + used(at) + pack("<I4xB5x", at, flags)
        for number, (_, _, _, kind, _) in enumerate(indexes):
            # Tag, numbers, no relationship, kind
            body += pack("<IIIxi4x3B4x", 1625, number, number, -1, 4, 4, kind)
        body += b"".join(text(name) for name, *_ in indexes) + values + b"\xff\xff"
        size = 63 + len(body)
        # Type of the page, free space, size, tag, rows, automatic numbers, type (system)
        header = pack("<HH4xIII4xI12xc", 0x102, PAGE - 8 - size, size, 1625, rows, 1, b"S")
        # Columns, among which those of variable size, columns, indexes, pages and free pages
        header += pack("<3H2I", len(columns), variable, len(columns), len(indexes), len(indexes))
        return (header + used(page) + used(page) + body).ljust(PAGE, b"\0")

    def index(table: int, page: int, keys: Iterable[bytes]) -> bytes:
        """Returns the page of an index, whose keys are the ones of the rows of another `page`."""
        entries = sorted(key + pack(">I", page << 8 | row) for row, key in enumerate(keys))
        ends = list(accumulate(map(len, entries)))
        # Type of the page, free space, table, no other page, bits that mark the end of the entries
        header = pack("<HHI19x", 0x104, PAGE - 480 - ends[-1], table)
        header += sum(1 << end for end in ends).to_bytes(453, "little")
        return (header + b"".join(entries)).ljust(PAGE, b"\0")

    def number_key(value: int) -> bytes:
        return b"\x7f" + pack(">I", value ^ 1 << 31)

    def text_key(value: str) -> bytes:
        return b"\x7f" + value.lower().encode().translate(WEIGHTS) + b"\1\0"

    def data(table: int, rows: list[bytes]) -> bytes:
        """Returns a page of rows, which are stored from its end."""
        starts = [PAGE - end for end in accumulate(map(len, rows))]
        # Type of the page, free space, table, number and positions of the rows
        header = pack("<HHI4xH", 0x101, starts[-1] - 14 - 2 * len(rows), table, len(rows))
        header += pack(f"<{len(rows)}H", *starts)
        return header.ljust(starts[-1], b"\0") + b"".join(reversed(rows))

    def row(columns: dict[str, int], values: list) -> bytes:
        """Returns a row, whose last values can be missing."""
        fixed, variable, ends, known = pack("<H", len(columns)), b"", [], 0
        for number, (kind, value) in enumerate(zip_longest(columns.values(), values)):
            # The bit of a value says that it is not null or, for a boolean, that it is true
            known |= bool(value) << number
            if kind in FORMATS:
                fixed += pack(FORMATS[kind], value)
            elif kind > 8:
                ends.append(len(variable))
                variable += value or b""
        # End of the values of variable size, positions from the last one, number
        ends = [len(fixed) + end for end in (*ends, len(variable))]
        positions = pack(f"<{len(ends) + 1}H", *reversed(ends), len(ends) - 1)
        return fixed + variable + positions + known.to_bytes((len(columns) + 7) // 8, "little")

    # Position of the map of the free pages, another one, tables, character set, version of the
    # engine, language, date
    header = pack("<4I20xH44xIId30x", 0x100, 0x101, 2, 3, 1252, build, 0x409, date)
    # The key that encrypts the identifiers of the users comes from the date, from the password
    # and from what follows it
    key = int.from_bytes(header[90:94], "little")
    for at, byte in enumerate(header[42::2]):
        key ^= byte << at % 24
    administrator = rc4(pack("<I", key), b"\3\1")
    # The password is empty, but the date masks it
    header = header[:42] + pack("<I", int(date)) * 10 + header[82:]
    header = rc4(bytes.fromhex("c7da396b"), header) + pack("<I4s", 1620, b"4.0")
    header = pack("<I", 0x100) + engine.ljust(16, b"\0") + pack("<I", version) + header
    # State of each of the 256 users
    header = header.ljust(PAGE - 512, b"\0") + b"\0\1" * 256

    # Identifier, parent and type of each object
    objects = {
        "Tables": (0xF000001, 0xF000000, 3),
        "Databases": (0xF000002, 0xF000000, 3),
        "Relationships": (0xF000003, 0xF000000, 3),
        "MSysDb": (0x10000000, 0xF000002, 2),
        "MSysObjects": (2, 0xF000001, 1),
        "MSysACEs": (3, 0xF000001, 1),
    }
    catalog = [
        [identifier, parent, name.encode("utf-16le"), kind, date, date, administrator, 1 << 31]
        for name, (identifier, parent, kind) in objects.items()
    ]
    # Every right on each object, then on what a container has
    rights = [
        [identifier, administrator, 0xFFFFF, inherited]
        for identifier, _, kind in objects.values()
        for inherited in range(1 + (kind == 3))
    ]
    names = [number_key(parent) + text_key(name) for name, (_, parent, _) in objects.items()]
    pages = [
        header,
        data(0, [bitmap(range(10, 512)), bitmap([])]),
        definition(
            *(CATALOG, len(catalog), 8),
            *(("ParentIdName", 5, 0x81, 0, [1, 2]), ("Id", 6, 0x81, 1, [0])),
        ),
        definition(RIGHTS, len(rights), 9, ("ObjectId", 7, 0x88, 0, [0])),
        data(0, maps),
        index(2, 8, names),
        index(2, 8, [number_key(identifier) for identifier, *_ in catalog]),
        index(3, 9, [number_key(identifier) for identifier, *_ in rights]),
        data(2, [row(CATALOG, values) for values in catalog]),
        data(3, [row(RIGHTS, values) for values in rights]),
    ]
    return b"".join(pages)


# The last row of the catalog
cataloged = command(
    *("mdb-export", "{}", "MSysObjects"),
    output='3,251658241,"MSysACEs",1,"01/01/26 00:00:00","01/01/26 00:00:00"',
)


@fixture("database/microsoft_access_database.mdb", opens=cataloged)
def microsoft_access_database() -> bytes:
    """An empty database, for Access 2000."""
    return access(b"Standard Jet DB", 1, 8015)


@fixture("database/microsoft_access2007_database.accdb", opens=cataloged)
def microsoft_access2007_database() -> bytes:
    """An empty database, for Access 2007."""
    return access(b"Standard ACE DB", 2, 4518)


@fixture("database/microsoft_works_database_1.wdb", opens=libreoffice("Hello", "csv"))
def microsoft_works_database_for_dos() -> bytes:
    """A record with a text."""
    # Format, column, row, text
    text = record(0xF, pack("<BHH", 0xF1, 0, 0) + b"'Hello\0")
    return works(0x5420, FIELD, text, windows=False)


@fixture("database/microsoft_works_database_2.wdb", opens=libreoffice("Hello", "csv"))
def microsoft_works_database_for_windows() -> bytes:
    """A record with a text, for Works 4."""
    # Column, row, style, text
    text = record(0xF, pack("<HHH", 0, 0, 0) + b"Hello\0")
    return compound_file(
        {"MN0": works(0x54FF, FIELD, text)}, "28cddbc3-0ae2-11ce-a29a-00aa004a1a72"
    )


# Checks the instructions of a serialized object, then runs them
unpickled = python(
    "import pickle, pickletools\n"
    "data = open(path, 'rb').read()\n"
    "pickletools.dis(data)\n"
    "print(pickle.loads(data))",
    output="{'Hello': 42}",
)


@fixture("other/python_pickle_1.pkl", opens=unpickled)
def python_pickle() -> bytes:
    """A dictionary of a text and a number, with the protocol 3."""
    # Protocol, empty dictionary, text, each one being stored in the memo, then number
    values = b"\x80\3" + b"}q\0" + b"X" + pack("<I", 5) + b"Hello" + b"q\1" + b"K\x2a"
    # Addition to the dictionary, end
    return values + b"s."


@fixture("other/python_pickle_2.pkl", opens=unpickled)
def python_framed_pickle() -> bytes:
    """The same dictionary, with the protocol 4, which groups its instructions in frames."""
    # Empty dictionary, text, each one being stored in the memo, then number, addition, end
    frame = b"}\x94" + b"\x8c\5Hello" + b"\x94" + b"K\x2a" + b"s."
    return b"\x80\4" + b"\x95" + pack("<Q", len(frame)) + frame


@fixture(
    "database/opendocument_database.odb",
    opens=command("python3", "-c", QUERY, "{}", output="SELECT Hello FROM world"),
)
def opendocument_database() -> bytes:
    """A query on the CSV files of the directory of the database."""
    names = (
        ' xmlns:db="urn:oasis:names:tc:opendocument:xmlns:database:1.0"'
        ' xmlns:xlink="http://www.w3.org/1999/xlink"'
    )
    source = (
        "<db:data-source><db:connection-data><db:database-description>"
        '<db:file-based-database xlink:type="simple" xlink:href="." db:media-type="text/csv"/>'
        "</db:database-description></db:connection-data></db:data-source>"
    )
    query = '<db:query db:name="Fixture" db:command="SELECT Hello FROM world"/>'
    body = f"<office:database>{source}<db:queries>{query}</db:queries></office:database>"
    return open_document("application/vnd.oasis.opendocument.base", body, names)
