"""Binary data: tables, captures, multimedia without audio or video, archives of mails and so on."""

import base64
import hashlib
import hmac
import lzma
import struct
import zlib
from collections.abc import Callable
from functools import partial
from itertools import accumulate

from archive import WINDOWS_DATE
from containers import (
    CREATOR,
    DATE,
    MATRIX,
    XML,
    Storage,
    align,
    box,
    compound_file,
    crc,
    element,
    full_box,
    guid,
    movie,
    pack,
    varint,
    zeros,
    zip_file,
    zlib_stream,
)
from other import armor, der_certificate, notes, rows
from package import message
from readers import bun, command, every, python, seven_zip
from registry import Reader, fixture

# Plain data and generic containers


# A program that identifies files must find nothing in this one
@fixture(
    "other/arbitrary_binary_data.bin",
    opens=command("file", "--mime", "{}", output="application/octet-stream; charset=binary"),
)
def arbitrary_binary_data() -> bytes:
    """Bytes that mean nothing."""
    return bytes.fromhex("0001020380818283fcfdfeff")


@fixture("other/empty.empty", opens=command("cmp", "{}", "/dev/null"))
def empty() -> bytes:
    """Nothing."""
    return b""


@fixture(
    "other/compound_file_binary.cfb",
    opens=python(
        "import olefile; file = olefile.OleFileIO(path, raise_defects=olefile.DEFECT_UNSURE);"
        "print(file.openstream('Fixture').read())",
        "olefile",
        output="b'Hello'",
    ),
)
def compound_file_binary() -> bytes:
    """A stream."""
    return compound_file({"Fixture": b"Hello"})


# Reads EBML documents whose root holds a text
ebml_text = python(
    """
import ebmlite
tags = "4286 42F7 42F2 42F3 4287 4285".split()
numbers = "".join(f"<UIntegerElement name='Tag{tag}' id='0x{tag}'/>" for tag in tags)
schema = ebmlite.parseSchema(f'''<Schema>
<MasterElement name="EBML" id="0x1A45DFA3">
    {numbers}<StringElement name="DocType" id="0x4282"/>
</MasterElement>
<MasterElement name="Root" id="0x81"><UnicodeElement name="Text" id="0x82"/></MasterElement>
</Schema>''', "fixture")
data = open(path, "rb").read()
schema.verify(data)
print(schema.loads(data).dump())
""",
    "ebmlite",
    output="'Hello'",
)


@fixture("other/extensible_binary_meta_language.ebml", opens=ebml_text)
def extensible_binary_meta_language() -> bytes:
    """A text in a document of a kind of our own."""
    versions = element("4286", b"\1") + element("42F7", b"\1")
    limits = element("42F2", b"\4") + element("42F3", b"\x08")
    document = element("4282", b"fixture") + element("4287", b"\1") + element("4285", b"\1")
    return element("1A45DFA3", versions, limits, document) + element("81", element("82", b"Hello"))


@fixture(
    "other/property_list_binary.plist",
    opens=python(
        "import plistlib; print(plistlib.load(open(path, 'rb')))", output="{'Name': 'Fixture'}"
    ),
)
def property_list_binary() -> bytes:
    """A dictionary with a text."""
    # Kind and size of each object: a pair and the numbers of its texts, then these texts
    objects = [b"\xd1\1\2", b"\x54Name", b"\x57Fixture"]
    data, places = b"bplist00", b""
    for content in objects:
        places += bytes([len(data)])
        data += content
    # Sizes of the places and of the numbers, count, main object, position of the places
    return data + places + pack(">6xBBQQQ", 1, 1, len(objects), 0, len(data))


def apple_file(signature: int, system: bytes, *parts: tuple[int, bytes]) -> bytes:
    """Returns the parts of a file of a Macintosh, from their kinds and their contents."""
    # Signature, version, system that the file comes from, number of parts
    header = pack(">II16sH", signature, 0x20000, system, len(parts))
    start, contents = len(header) + 12 * len(parts), b""
    for kind, content in parts:
        header += pack(">III", kind, start + len(contents), len(content))
        contents += content
    return header + contents


@fixture(
    "other/applesingle.as",
    opens=every(
        command("cp2", "list", "{}", output="Fixture"),
        command("cp2", "print", "{}", output="Hello"),
    ),
)
def applesingle() -> bytes:
    """A file with its name."""
    return apple_file(0x51600, b"", (3, b"Fixture"), (1, b"Hello"))


@fixture(
    "metadata/appledouble.adf", opens=command("exiftool", "-XAttrFixture", "{}", output=": Hello")
)
def appledouble() -> bytes:
    """An attribute that macOS keeps next to a file, on a system that has no place for it."""
    name, value = b"fixture\0", b"Hello"
    # Positions count from the beginning of the file, where its header, the places of both parts,
    # the information for the Finder and a padding come first
    start = 26 + 2 * 12 + 32 + 2
    size = 36 + 11 + len(name)
    size += -size % 4
    place = start + size
    # Number of the file, end, place and size of the values, flags, number of attributes
    attributes = b"ATTR" + pack(">4I12xHH", 0, place + len(value), place, len(value), 0, 1)
    # Place and size of the value, flags, size of the name
    attributes += pack(">IIHB", place, len(value), 0, len(name)) + name
    information = zeros(34) + attributes.ljust(size, b"\0") + value
    # The second part, for the resources, is empty
    return apple_file(0x51607, b"Mac OS X".ljust(16), (9, information), (2, b""))


# Tables


@fixture(
    "database/apache_avro.avro",
    opens=python(
        "from avro import datafile, io;"
        "print(list(datafile.DataFileReader(open(path, 'rb'), io.DatumReader())))",
        "avro",
        output="[{'text': 'Hello'}]",
    ),
)
def apache_avro() -> bytes:
    """A record with a text."""

    def text(value: bytes) -> bytes:
        """Returns a text after its length, doubled because signed numbers alternate."""
        return varint(2 * len(value)) + value

    field = b'{"name":"text","type":"string"}'
    schema = b'{"type":"record","name":"Fixture","fields":[%s]}' % field
    # Metadata: number of pairs, pairs, end. A real file draws the marker at random.
    metadata = varint(2 * 1) + text(b"avro.schema") + text(schema) + varint(0)
    marker = hashlib.md5(b"marker").digest()
    # Number of records, size, records
    block = varint(2 * 1) + text(text(b"Hello"))
    return b"Obj\1" + metadata + marker + block + marker


def flat(content: bytes, references: dict[int, bytes] | None = None) -> bytes:
    """Returns a FlatBuffers object, followed by those it refers to from the given positions.

    Every object starts 4 bytes after a multiple of 8, to align the numbers of 64 bits.
    """
    data = align(content, 8)
    for position, target in (references or {}).items():
        data = data[:position] + pack("<I", len(data) - position) + data[position + 4 :] + target
    return data


def flat_table(*fields: bytes | list[bytes] | None) -> bytes:
    """Returns a FlatBuffers table.

    A field is a number, a list of one object, or None when it is missing.
    """
    content, positions, references = zeros(4), [], {}
    for field in fields:
        data = zeros(4) if isinstance(field, list) else field or b""
        content += zeros(-(len(content) + 4) % max(len(data), 1))
        positions.append(len(content) if field else 0)
        if isinstance(field, list):
            references[len(content)] = field[0]
        content += data
    size = len(content)
    content = align(content, 4)
    # Opposite of the distance to the positions of the fields, which follow two sizes
    header = pack("<HH", 4 + 2 * len(fields), size) + pack(f"<{len(fields)}H", *positions)
    return flat(pack("<i", -len(content)) + content[4:] + header, references)


@fixture(
    "database/apache_arrow_ipc_file.arrow",
    opens=python(
        "from pyarrow import feather; table = feather.read_table(path);"
        "table.validate(full=True); print(table.to_pylist())",
        "pyarrow",
        output="[{'text': 'Hello'}]",
    ),
)
def apache_arrow_ipc_file() -> bytes:
    """A column with a text."""
    version, text, record = pack("<H", 4), b"\5", b"\3"

    def message(kind: bytes, content: bytes, body: bytes = b"") -> bytes:
        """Returns a message made of metadata and of a body."""
        table = flat_table(version, kind, [content], pack("<Q", len(body)))
        metadata = align(pack("<I", 4) + table, 8)
        return pack("<iI", -1, len(metadata)) + metadata + body

    # Name after its size, not nullable, type and its details, no dictionary, no child
    name = flat(pack("<I", 4) + b"text\0")
    field = flat_table([name], None, text, [flat_table()], None, [flat(zeros(4))])
    # Byte order (little-endian), number of columns and position of the only one
    schema = flat_table(None, [flat(pack("<II", 1, 0), {4: field})])
    beginning = align(b"ARROW1", 8) + message(b"\1", schema)

    # Positions of the texts, texts
    body = pack("<II", 0, 5) + align(b"Hello", 8)
    # Values and missing ones, then position and size of each buffer, the first one being unused
    nodes, buffers = pack("<IQQ", 1, 1, 0), pack("<I6Q", 3, 0, 0, 0, 8, 8, 5)
    batch = flat_table(pack("<Q", 1), [flat(nodes)], [flat(buffers)])
    records = message(record, batch, body)

    # Position of the records, sizes of their metadata and of their body
    blocks = pack("<IQIIQ", 1, len(beginning), len(records) - len(body), 0, len(body))
    footer = pack("<I", 4) + flat_table(version, [schema], None, [flat(blocks)])
    end = pack("<iI", -1, 0) + footer + pack("<I", len(footer))
    return beginning + records + end + b"ARROW1"


type Thrift = tuple[int, bytes]


def thrift(fields: dict[int, Thrift]) -> Thrift:
    """Returns a structure of the compact protocol of Thrift."""
    data, previous = b"", 0
    for identifier, (kind, value) in fields.items():
        data += bytes([(identifier - previous) << 4 | kind]) + value
        previous = identifier
    return 12, data + b"\0"


def thrift_list(*items: Thrift) -> Thrift:
    """Returns a list of items of the same type."""
    return 9, bytes([len(items) << 4 | items[0][0]]) + b"".join(value for _, value in items)


def thrift_text(value: bytes) -> Thrift:
    """Returns a text after its length."""
    return 8, varint(len(value)) + value


def i32(value: int) -> Thrift:
    """Returns a positive number, doubled because signed numbers alternate."""
    return 5, varint(2 * value)


def i64(value: int) -> Thrift:
    """Returns a positive number too, of the larger type."""
    return 6, varint(2 * value)


@fixture(
    "database/apache_parquet.parquet",
    opens=python(
        "import fastparquet; file = fastparquet.ParquetFile(path, verify=True);"
        "print(file.to_pandas().to_dict('records'))",
        *("fastparquet", "pandas"),
        output="[{'text': 'Hello'}]",
    ),
)
def apache_parquet() -> bytes:
    """A column with a text."""
    texts, plain, runs = i32(6), i32(0), i32(3)
    name = thrift_text(b"text")
    values = pack("<I", 5) + b"Hello"
    # Values, their encoding, encodings of the definition and repetition levels
    details = thrift({1: i32(1), 2: plain, 3: runs, 4: runs})
    # Type (data), sizes before and after compression
    _, header = thrift({1: i32(0), 2: i32(len(values)), 3: i32(len(values)), 5: details})
    page = header + values
    # Type, encodings, path, no compression, values, sizes, position
    column = {1: texts, 2: thrift_list(plain, runs), 3: thrift_list(name), 4: i32(0), 5: i64(1)}
    column |= {6: i64(len(page)), 7: i64(len(page)), 9: i64(4)}
    chunks = thrift_list(thrift({2: i64(4), 3: thrift(column)}))
    rows = thrift({1: chunks, 2: i64(len(page)), 3: i64(1)})
    root = thrift({4: thrift_text(b"fixture"), 5: i32(1)})
    # Type, repetition (required), name, meaning (UTF-8)
    leaf = thrift({1: texts, 3: i32(0), 4: name, 6: i32(0)})
    # Version, schema, rows, groups of rows, creator
    creator = thrift_text(CREATOR.encode())
    _, footer = thrift(
        {1: i32(1), 2: thrift_list(root, leaf), 3: i64(1), 4: thrift_list(rows), 6: creator}
    )
    return b"PAR1" + page + footer + pack("<I", len(footer)) + b"PAR1"


@fixture(
    "database/apache_orc.orc",
    opens=python(
        "from pyarrow import orc; print(orc.read_table(path).to_pylist())",
        "pyarrow",
        output="[{'text': 'Hello'}]",
    ),
)
def apache_orc() -> bytes:
    """A column with a text."""
    # Text, then a run of one length
    streams = b"Hello", b"\xff\5"
    data = b"".join(streams)
    # Kinds (data, lengths), column and size of the streams, encodings of both columns (direct)
    end = message(
        *((1, message((1, kind), (2, 1), (3, len(part)))) for kind, part in enumerate(streams, 1)),
        *[(2, message((1, 0)))] * 2,
    )
    magic = b"ORC"
    body = magic + data + end
    # Position, sizes of the index, of the data and of their description, number of rows
    stripe = message((1, len(magic)), (2, 0), (3, len(data)), (4, len(end)), (5, 1))
    # Structure, with its only field, which is a text
    types = message((1, 12), (2, b"\1"), (3, b"text")), message((1, 7))
    # Sizes of the signature and of the body, stripes, types, number of rows, no index
    footer = message((1, len(magic)), (2, len(body)), (3, stripe), *((4, kind) for kind in types))
    footer += message((6, 1), (8, 0))
    # Size of the footer, no compression, version (0.12), no statistics, signature
    postscript = message((1, len(footer)), (2, 0), (4, b"\0\x0c"), (5, 0), (8000, magic))
    return body + footer + postscript + bytes([len(postscript)])


@fixture(
    "other/android_resource_table.arsc",
    opens=python(
        "from androguard.core.axml import ARSCParser; file = ARSCParser(open(path, 'rb').read());"
        "print(file.get_string_resources('fixture').decode())",
        "androguard",
        output='<string name="text">Hello</string>',
    ),
)
def android_resource_table() -> bytes:
    """A text named `text`, for every configuration."""

    def chunk(kind: int, header: bytes, *content: bytes) -> bytes:
        size = 8 + len(header) + sum(map(len, content))
        return pack("<HHI", kind, 8 + len(header), size) + header + b"".join(content)

    def pool(text: bytes) -> bytes:
        """Returns a pool of one string."""
        # Size in characters and in bytes, text
        data = align(bytes([len(text), len(text)]) + text + b"\0", 4)
        # Strings, styles, flags (UTF-8), positions of the strings and of the styles
        return chunk(1, pack("<5I", 1, 0, 0x100, 32, 0), pack("<I", 0), data)

    types, names = pool(b"string"), pool(b"text")
    # Identifier of the type, tables of values, number of entries, then what each one depends on
    specification = chunk(0x202, pack("<BBHI", 1, 0, 1, 1), pack("<I", 0))
    # Identifier of the type, flags, number of entries, their position, configuration (any)
    header = pack("<BBHII", 1, 0, 0, 1, 88) + pack("<I", 64) + zeros(60)
    # Position of the entry, then its size, flags and name, then size, type (string) and value
    values = chunk(0x201, header, pack("<I", 0), pack("<HHI", 8, 0, 0), pack("<HBBI", 8, 0, 3, 0))
    # Identifier of an application, name, positions of the pools and their public strings
    header = pack("<I", 0x7F) + "fixture".encode("utf-16-le").ljust(256, b"\0")
    header += pack("<5I", 288, 1, 288 + len(types), 1, 0)
    package = chunk(0x200, header, types, names, specification, values)
    return chunk(2, pack("<I", 1), pool(b"Hello"), package)


# Pictures and measures


def dicom(elements: dict[str, str | int | bytes]) -> bytes:
    """Returns DICOM elements, whose keys give the group, the number and the type."""
    encoded = b""
    for key, value in elements.items():
        kind = key[8:]
        data = value.encode() if isinstance(value, str) else value
        data = pack("<H", data) if isinstance(data, int) else data
        data = align(data, 2, b"\0" if kind in ("UI", "OB") else b" ")
        size = pack("<HI", 0, len(data)) if kind == "OB" else pack("<H", len(data))
        encoded += pack("<HH", int(key[:4], 16), int(key[4:8], 16)) + kind.encode() + size + data
    return encoded


@fixture(
    "image/digital_imaging_and_communications_in_medicine.dcm",
    opens=python(
        "import pydicom; pydicom.config.settings.reading_validation_mode = pydicom.config.RAISE;"
        "image = pydicom.dcmread(path); print(image.PatientName, image.pixel_array)",
        *("pydicom", "numpy"),
        output="Fixture [[255]]",
    ),
)
def digital_imaging_and_communications_in_medicine() -> bytes:
    """A white pixel that comes from no device."""
    study, series, image, program = (f"2.25.{number}" for number in range(1, 5))
    kind = "1.2.840.10008.5.1.4.1.1.7"
    # Version, kind and identifier of the image
    meta = {"00020001OB": b"\0\1", "00020002UI": kind, "00020003UI": image}
    # Encoding (explicit types, little-endian), program
    meta |= {"00020010UI": "1.2.840.10008.1.2.1", "00020012UI": program}
    # Kind and identifier of the image, date and time of the study
    data = {"00080016UI": kind, "00080018UI": image, "00080020DA": "", "00080030TM": ""}
    # Access number, modality (other), origin (synthetic), manufacturer
    data |= {"00080050SH": "", "00080060CS": "OT", "00080064CS": "SYN", "00080070LO": ""}
    # Physician, then name, identifier and birth date of the patient
    data |= {"00080090PN": "", "00100010PN": "Fixture", "00100020LO": "", "00100030DA": ""}
    # Sex of the patient, identifiers of the study and of the series, number of the study
    data |= {"00100040CS": "", "0020000DUI": study, "0020000EUI": series, "00200010SH": ""}
    # Numbers of the series and of the image, orientation, samples per pixel
    data |= {"00200011IS": "", "00200013IS": "", "00200020CS": "", "00280002US": 1}
    # Colors, rows, columns, stored bits
    data |= {"00280004CS": "MONOCHROME2", "00280010US": 1, "00280011US": 1, "00280100US": 8}
    # Used bits, highest one, sign, pixels
    data |= {"00280101US": 8, "00280102US": 7, "00280103US": 0, "7FE00010OB": b"\xff"}
    size = {"00020000UL": pack("<I", len(dicom(meta)))}
    return zeros(128) + b"DICM" + dicom(size | meta | data)


@fixture(
    "image/flexible_image_transport_system.fits",
    opens=python(
        "from astropy.io import fits; file = fits.open(path); file.verify('exception');"
        "print(file[0].header['OBJECT'])",
        "astropy",
        output="Fixture",
    ),
)
def flexible_image_transport_system() -> bytes:
    """A header without data, in the only block of 2,880 bytes."""
    cards = {
        "SIMPLE": f"{'T':>20}",
        "BITPIX": f"{8:>20}",
        "NAXIS": f"{0:>20}",
        "OBJECT": "'Fixture '",
    }
    header = "".join(f"{name:8}= {value}".ljust(80) for name, value in cards.items())
    return align(f"{header}END".encode(), 2880, b" ")


@fixture(
    "other/icc_profile.icc",
    opens=python(
        "from PIL import Image, ImageCms as cms; profile = cms.getOpenProfile(path);"
        "transform = cms.buildTransform(profile, cms.createProfile('sRGB'), 'L', 'RGB');"
        "pixel = cms.applyTransform(Image.new('L', (1, 1), 255), transform).getpixel((0, 0));"
        "print(cms.getProfileDescription(profile), pixel)",
        "pillow",
        output="Fixture\n (255, 255, 255)",
    ),
)
def icc_profile() -> bytes:
    """A gray display whose values are linear."""

    def text(value: str) -> bytes:
        # One text, records of 12 bytes, language, size and offset
        data = value.encode("utf-16-be")
        return b"mluc" + pack(">III", 0, 1, 12) + b"enUS" + pack(">II", len(data), 28) + data

    # Light at 5,000 K, which is white in every profile
    white = pack(">III", 0xF6D6, 0x10000, 0xD32D)
    tags = {b"cprt": text("CC0"), b"desc": text("Fixture"), b"kTRC": b"curv" + zeros(8)}
    tags[b"wtpt"] = b"XYZ " + zeros(4) + white
    table, body = pack(">I", len(tags)), b""
    for name, data in tags.items():
        table += name + pack(">II", 128 + 4 + 12 * len(tags) + len(body), len(data))
        body += align(data, 4)
    # Size, module, version, class, colors, connection, date (2026-01-01), signature
    header = pack(">III", 128 + len(table + body), 0, 0x04400000) + b"mntrGRAYXYZ "
    header += pack(">6H", 2026, 1, 1, 0, 0, 0) + b"acsp"
    # Platform, flags, manufacturer, model, attributes, intent, white, creator, identifier
    header += zeros(28) + white + zeros(4)
    identifier = hashlib.md5(header.ljust(128, b"\0") + table + body).digest()
    return (header + identifier).ljust(128, b"\0") + table + body


# Scientific data

# Messages that describe an object of Hierarchical Data Format 5: kind and content
type Message = tuple[int, bytes]

# Address of what does not exist
UNDEFINED = b"\xff" * 8


def hdf5_integer(size: int, signed: bool = False) -> bytes:
    """Returns the type of a number, from its size in bytes."""
    # Class, sign, size, first bit, number of bits
    return pack("<BB2xIHH", 0x10, 8 * signed, size, 0, 8 * size)


def hdf5_text(size: int) -> bytes:
    """Returns the type of a text, from its size."""
    return pack("<B3xI", 0x13, size)


def hdf5_space(*sizes: int) -> Message:
    """Returns the dimensions of an array, or those of a single value."""
    return 1, pack(f"<BB6x{len(sizes)}Q", 1, len(sizes), *sizes)


def hdf5_attribute(name: str, kind: bytes, value: bytes) -> Message:
    """Returns an attribute with a single value."""
    _, space = hdf5_space()
    # Version, sizes of the name, of the type and of the dimensions, encoding (ASCII)
    sizes = pack("<BxHHHx", 3, len(name) + 1, len(kind), len(space))
    return 12, sizes + name.encode() + b"\0" + kind + space + value


def hdf5_label(name: str, text: str) -> Message:
    """Returns an attribute with a text."""
    return hdf5_attribute(name, hdf5_text(len(text)), text.encode())


def hdf5_values(kind: bytes, sizes: tuple[int, ...], data: bytes) -> list[Message]:
    """Returns the description of an array, with its values."""
    # Default value: version, early allocation, written at that time, defined, empty
    default = pack("<4BI", 2, 1, 0, 1, 0)
    # Version, place (here), size
    return [hdf5_space(*sizes), (3, kind), (5, default), (8, pack("<BBH", 3, 0, len(data)) + data)]


def hdf5_object(*messages: Message) -> bytes:
    """Returns the description of an object, in the version that most programs write."""
    data = b""
    for kind, content in messages:
        content = align(content, 8)
        data += pack("<HHB3x", kind, len(content), 0) + content
    # Version, number of messages, references, size
    return pack("<BxHII4x", 1, len(messages), 1, len(data)) + data


def hdf5_group(
    children: dict[str, bytes | Callable[..., bytes]], *attributes: Message, address: int
) -> bytes:
    """Returns a group of at most four objects, followed by them.

    Those that are groups themselves are functions, which expect their `address` too.
    """
    # The names start with an empty one and end with a free block: no other one, size
    places, names = {}, zeros(8)
    for name in sorted(children):
        places[name] = len(names)
        names += align(name.encode() + b"\0", 8)
    free = len(names)
    names += pack("<QQ", 1, 16)

    tree = address + len(hdf5_object((17, zeros(16)), *attributes))
    heap = tree + 64
    node = heap + 32 + len(names)
    position, entries, objects = node + 8 + 4 * 40, b"", b""
    for name, place in places.items():
        child = children[name]
        content = child if isinstance(child, bytes) else child(address=position)
        # Name, address, nothing cached
        entries += pack("<QQ24x", place, position)
        objects += content
        position += len(content)
    header = hdf5_object((17, pack("<QQ", tree, heap)), *attributes)
    # Kind (group), level, number of nodes, siblings, first name, node, last name, free room
    header += b"TREE" + pack("<BBH", 0, 0, 1) + UNDEFINED * 2
    header += pack("<QQQ16x", 0, node, max(places.values()))
    # Version, size, first free block, address of the names
    header += b"HEAP" + pack("<B3xQQQ", 0, len(names), free, heap + 32) + names
    # Version, number of objects
    return header + b"SNOD" + pack("<BxH", 1, len(children)) + entries.ljust(160, b"\0") + objects


def lookup3(data: bytes) -> bytes:
    """Returns the checksum of the latest structures, a function of Bob Jenkins."""
    mask = 0xFFFFFFFF

    def rotate(value: int, count: int) -> int:
        return (value << count | value >> 32 - count) & mask

    a = b = c = 0xDEADBEEF + len(data) & mask
    words = list(struct.iter_unpack("<3I", align(data, 12)))
    for index, (first, second, third) in enumerate(words, 1):
        a, b, c = a + first & mask, b + second & mask, c + third & mask
        for count in (4, 6, 8, 16, 19, 4) if index < len(words) else ():
            a = a - c & mask ^ rotate(c, count)
            a, b, c = b, c + b & mask, a
    for count in (14, 11, 25, 16, 4, 14, 24):
        a, b, c = b, (c ^ b) - rotate(b, count) & mask, a
    return pack("<I", b)


def hdf5_file(root: Callable[..., bytes], version: int = 0, base: int = 0) -> bytes:
    """Returns a file from its main group, a function that expects its `address`.

    The first structure has the version 0 or 2. `base` is the position of the file in another one.
    """
    signature, address = b"\x89HDF\r\n\x1a\n", 48 if version else 96
    content = root(address=address)
    end = pack("<Q", base + address + len(content))
    if version:
        # Version, size of the addresses and of the sizes, flags, base, no extension
        header = signature + pack("<4BQ", version, 8, 8, 0, base) + UNDEFINED
        header += end + pack("<Q", address)
        return header + lookup3(header) + content
    # Versions, size of the addresses and of the sizes, halves of the capacities of the groups
    header = signature + pack("<5xBBxHH4x", 8, 8, 2, 1)
    # Base, no free space, end, no driver, then no name, address of the main group, nothing cached
    header += pack("<Q", base) + UNDEFINED + end + UNDEFINED
    return header + pack("<QQ24x", 0, address) + content


@fixture(
    "other/hierarchical_data_format5.h5",
    opens=python("import h5py; print(h5py.File(path)['text'][()])", "h5py", output="b'Hello'"),
)
def hierarchical_data_format_5() -> bytes:
    """A text."""
    text = hdf5_object(*hdf5_values(hdf5_text(5), (), b"Hello"))
    return hdf5_file(partial(hdf5_group, {"text": text}))


@fixture(
    "other/hierarchical_data_format4.hdf",
    opens=python(
        "from pyhdf.SD import SD; print(SD(path).select('Data-Set-1').get())",
        *("pyhdf", "numpy"),
        output="[42]",
    ),
)
def hierarchical_data_format_4() -> bytes:
    """An array of one number."""
    kind, sizes, values, group = 106, 701, 702, 720
    # Version, type and size in bits of the numbers, byte order (big-endian)
    objects = {kind: pack(">4B", 1, 24, 32, 1)}
    # Number of dimensions, length of the only one, types of the values and of their scale
    objects[sizes] = pack(">HI4H", 1, 1, *(kind, 1) * 2)
    objects[values] = pack(">I", 42)
    objects[group] = pack(">4H", sizes, 1, values, 1)
    # Number of objects, no other list of them
    header, content = b"\x0e\x03\x13\x01" + pack(">HI", len(objects), 0), b""
    start = len(header) + 12 * len(objects)
    for tag, data in objects.items():
        header += pack(">HHII", tag, 1, start + len(content), len(data))
        content += data
    return header + content


def network_common_data_form(version: int) -> bytes:
    """A number, in one of the versions of the classic format."""
    # The second version has larger positions, and the last one larger sizes too
    size, place = "Q" if version == 5 else "I", "I" if version == 1 else "Q"

    def text(value: str) -> bytes:
        return pack(f">{size}", len(value)) + align(value.encode(), 4)

    none, one = pack(f">I{size}", 0, 0), pack(f">{size}", 1)
    # No record nor dimension, attributes: name, type (text), value
    header = b"CDF" + bytes([version]) + pack(f">{size}", 0) + none
    header += pack(">I", 12) + one + text("title") + pack(">I", 2) + text("Fixture")
    # Variables: name, no dimension nor attribute, type (integer), size, position
    header += pack(">I", 11) + one + text("number") + pack(f">{size}", 0) + none
    header += pack(f">I{size}", 4, 4)
    return header + pack(f">{place}", len(header) + struct.calcsize(place)) + pack(">I", 42)


def network_common_data_form_4(version: int) -> bytes:
    """A number, in the format based on HDF5, whose first structure has the given version."""

    def ordered(attributes: list[Message], *messages: Message) -> bytes:
        """Returns the description of an object that keeps the order of its attributes."""
        # Version, order tracked and indexed, count, no index since there are few of them
        count = (21, pack("<BBH", 0, 3, len(attributes)) + UNDEFINED * 3)
        parts = [(0, *part) for part in (*messages, count)]
        parts += [(order, *attribute) for order, attribute in enumerate(attributes)]
        data = b"".join(
            pack("<BHBH", kind, len(content), 0, order) + content for order, kind, content in parts
        )
        # Version, order tracked and indexed, size
        header = b"OHDR" + pack("<BBH", 2, 0b1101, len(data)) + data
        return header + lookup3(header)

    def root(address: int) -> bytes:
        attributes = [hdf5_label("title", "Fixture")]
        attributes.append(hdf5_label("_NCProperties", f"version=2,{CREATOR}=1"))
        number = ordered([], *hdf5_values(hdf5_integer(4, signed=True), (), pack("<I", 42)))

        def group(place: int) -> bytes:
            # Version, order tracked and indexed, count, no index
            links = [(2, pack("<BBQ", 0, 3, 1) + UNDEFINED * 3), (10, b"\0\0")]
            # Version, with an order, order, size of the name, name, address
            links.append((6, pack("<BBQB6sQ", 1, 4, 0, 6, b"number", place)))
            return ordered(attributes, *links)

        return group(address + len(group(0))) + number

    return hdf5_file(root, version)


def dataset(model: str) -> Reader:
    """Returns a reader that finds the number, in a file of the given model."""
    return python(
        "import netCDF4; file = netCDF4.Dataset(path);"
        "print(file.data_model, file.title, file['number'][...])",
        "netCDF4",
        output=f"{model} Fixture 42",
    )


models = {1: "NETCDF3_CLASSIC", 2: "NETCDF3_64BIT_OFFSET", 5: "NETCDF3_64BIT_DATA"}
for index, (version, model) in enumerate(models.items(), 1):
    fixture(f"other/network_common_data_form_{index}.nc", opens=dataset(model))(
        partial(network_common_data_form, version)
    )
# The first structure has the version 2 since the release 4.9 of the library, and 0 before
for index, version in enumerate((2, 0), 4):
    fixture(f"other/network_common_data_form_{index}.nc", opens=dataset("NETCDF4"))(
        partial(network_common_data_form_4, version)
    )


def common_data_format(version: int, release: int) -> bytes:
    """A text."""
    # The third version has larger sizes, positions and names
    place, name = ("q", "256s") if version == 3 else ("i", "64s")

    def record(kind: int, layout: str, *values: int | bytes) -> bytes:
        data = pack(f">i{layout.replace('*', place)}", kind, *values)
        return pack(f">{place}", struct.calcsize(place) + len(data)) + data

    # The positions, which the first turn finds, do not change the sizes
    places = [0] * 5
    for _ in range(2):
        summary, variable, index, values, end = places
        records = [
            # Summary, version, encoding (little-endian), flags (single file, rows first), reserved,
            # program (Python), reserved, no copyright notice of the library
            record(1, "*9i256s", summary, version, release, 6, 3, 0, 0, 0, 2, -1, b""),
            # First variables of both kinds, first attribute, end, numbers of variables and of
            # attributes, last record, no dimension, number of the others, no free record, reserved
            record(2, "4*5i*3i", 0, variable, 0, end, 0, 0, -1, 0, 1, 0, 0, -1, -1),
            # Next variable, type (text), last record, indexes, flags (it varies), reserved, length,
            # number, no compression, records by block, name, no dimension
            record(
                *(8, f"*2i2*7i*i{name}i", 0, 51, 0, index, index),
                *(1, 0, 0, -1, -1, 5, 0, -1, 1, b"text", 0),
            ),
            # Next index, room and number of the entries, first and last records, their position
            record(6, "*4i*", 0, 1, 1, 0, 0, values),
            record(7, "5s", b"Hello"),
        ]
        places = list(accumulate(map(len, records), initial=8))[1:]
    # The second number tells that the file is not compressed
    return pack(">II", 0xCDF30001 if version == 3 else 0xCDF26002, 0xFFFF) + b"".join(records)


for index, (version, release) in enumerate(((3, 9), (2, 7)), 1):
    fixture(
        f"other/common_data_format_{index}.cdf",
        opens=python(
            "import cdflib; file = cdflib.CDF(path); print(file.cdf_info().Version, file['text'])",
            "cdflib",
            output=f"{version}.{release}.0 ['Hello']",
        ),
    )(partial(common_data_format, version, release))


def matlab_header(level: str, version: int) -> bytes:
    """Returns the beginning of a MAT-file: a text, the version and the byte order."""
    text = f"MATLAB {level} MAT-file, written by {CREATOR}"
    return text.encode().ljust(116) + zeros(8) + pack("<H", version) + b"IM"


@fixture(
    "other/matlab_mat_file_1.mat",
    opens=python(
        "from scipy import io; file = io.loadmat(path);"
        "print(file['__header__'], file['__version__'], file['number'])",
        "scipy",
        output=f"b'MATLAB 5.0 MAT-file, written by {CREATOR}' 1.0 [[42]]",
    ),
)
def matlab_mat_file_5() -> bytes:
    """A number."""

    def part(kind: int, data: bytes) -> bytes:
        return pack("<II", kind, len(data)) + align(data, 8)

    # Class (32-bit integers), dimensions, name, values
    matrix = part(6, pack("<II", 12, 0)) + part(5, pack("<II", 1, 1))
    matrix += part(1, b"number") + part(5, pack("<I", 42))
    return matlab_header("5.0", 0x100) + part(14, matrix)


@fixture(
    "other/matlab_mat_file_2.mat",
    opens=python(
        "import mat73; from scipy.io.matlab import matfile_version;"
        "print(matfile_version(path), mat73.loadmat(path))",
        *("mat73", "scipy"),
        output="(2, 0) {'number': array(42, dtype=int32)}",
    ),
)
def matlab_mat_file_7_3() -> bytes:
    """A number, in the version based on HDF5."""
    values = hdf5_values(hdf5_integer(4, signed=True), (1, 1), pack("<I", 42))
    number = hdf5_object(*values, hdf5_label("MATLAB_class", "int32"))
    header = matlab_header("7.3", 0x200).ljust(512, b"\0")
    return header + hdf5_file(partial(hdf5_group, {"number": number}), base=len(header))


@fixture(
    "other/numpy_array.npy",
    opens=python(
        "import numpy; print(repr(numpy.load(path)))", "numpy", output="array([42], dtype=int32)"
    ),
)
def numpy_array(number: int = 42) -> bytes:
    """An array of one number."""
    # Type (32-bit integers, little-endian), order of the values, dimensions, then spaces, so that
    # the values start at a multiple of 64 bytes
    header = b"{'descr': '<i4', 'fortran_order': False, 'shape': (1,), }".ljust(117) + b"\n"
    # Signature, version, size of the header
    return b"\x93NUMPY" + pack("<BBH", 1, 0, len(header)) + header + pack("<i", number)


@fixture(
    "other/numpy_array_zip.npz",
    opens=python(
        "import numpy; arrays = numpy.load(path); print({name: arrays[name] for name in arrays})",
        "numpy",
        output="{'arr_0': array([1], dtype=int32), 'arr_1': array([42], dtype=int32)}",
    ),
)
def numpy_array_zip() -> bytes:
    """Two arrays of one number, under the names that NumPy gives by default."""
    return zip_file({"arr_0.npy": numpy_array(1), "arr_1.npy": numpy_array()})


@fixture(
    "other/litert.tflite",
    opens=python(
        "import numpy; from ai_edge_litert.interpreter import Interpreter;"
        "model = Interpreter(path); model.allocate_tensors();"
        "(number,), (double,) = model.get_input_details(), model.get_output_details();"
        "model.set_tensor(number['index'], numpy.int32([21])); model.invoke();"
        "print(number['name'], double['name'], model.get_tensor(double['index']))",
        "ai-edge-litert",
        output="number double [42]",
    ),
)
def litert() -> bytes:
    """A model that adds a number to itself."""

    def numbers(*values: int) -> list[bytes]:
        return [flat(pack(f"<{len(values) + 1}I", len(values), *values))]

    def tables(*items: bytes) -> list[bytes]:
        places = zeros(4 * len(items))
        references = {4 * rank: item for rank, item in enumerate(items, 1)}
        return [flat(pack("<I", len(items)) + places, references)]

    def tensor(name: bytes) -> bytes:
        """Returns the description of an array of one number, which the model does not hold."""
        # Dimensions, type (32-bit integers), no value, name
        text = flat(pack("<I", len(name)) + name + b"\0")
        return flat_table(numbers(1), b"\2", None, [text])

    # Operator (the first one), terms, sum, type of the options (addition), options
    addition = flat_table(None, numbers(0, 0), numbers(1), b"\x0b", [flat_table()])
    tensors = tables(tensor(b"number"), tensor(b"double"))
    # Arrays, those that the model takes and gives, operations
    graph = flat_table(tensors, numbers(0), numbers(1), tables(addition))
    # An operator is an addition by default, and the first content of the arrays must be empty
    operators = contents = tables(flat_table())
    # Version, operators, graphs, no description, contents
    model = flat_table(pack("<I", 3), operators, tables(graph), None, contents)
    # Position of the model, signature, padding
    return pack("<I4s4x", 12, b"TFL3") + model


# Translations


def gettext_machine_object(order: str) -> bytes:
    """A translation, with its numbers in the given order."""
    texts = {b"": b"Content-Type: text/plain; charset=UTF-8\n", b"Hello": b"Bonjour"}
    # Signature, revision, number of texts, offsets of the tables, no table of hashes
    header = pack(f"{order}7I", 0x950412DE, 0, len(texts), 28, 28 + 8 * len(texts), 0, 0)
    tables, body = b"", b""
    start = len(header) + 16 * len(texts)
    for text in (*texts, *texts.values()):
        tables += pack(f"{order}II", len(text), start + len(body))
        body += text + b"\0"
    return header + tables + body


for index, order in enumerate("<>", 1):
    fixture(
        f"other/gettext_machine_object_{index}.mo",
        opens=command("msgunfmt", "{}", output='msgstr "Bonjour"', quiet=True),
    )(partial(gettext_machine_object, order))


# Multimedia


def probe(output: str) -> Reader:
    """Returns a reader that takes the packets out of a multimedia file and looks for a text.

    It then gives the brand of the file, without which FFmpeg would read a movie all the same.
    """
    options = ("-show_packets", "-show_data", "-show_entries", "format_tags=major_brand")
    return command("ffprobe", "-v", "error", *options, "{}", output=output, quiet=True)


@fixture("other/advanced_systems_format.asf", opens=probe("T.E.X.T...H.e.l."))
def advanced_systems_format() -> bytes:
    """A stream of commands, which gives a text to show."""

    def part(identifier: str, *content: bytes) -> bytes:
        data = b"".join(content)
        return guid(identifier) + pack("<Q", 24 + len(data)) + data

    # Kind of command and its parameter
    payload = "TEXT\0Hello\0".encode("utf-16-le")
    # No error correction, sizes of the next fields, date, duration, stream (key frame), object,
    # offset, size of the next two fields, size of the object, date
    data = pack("<BBIHBBIBII", 0, 0x5D, 0, 0, 0x81, 0, 0, 8, len(payload), 0) + payload
    file, moment = hashlib.md5(b"file").digest(), (DATE + 11_644_473_600) * 10_000_000
    packets = part("75b22636-668e-11cf-a6d9-00aa0062ce6c", file, pack("<QH", 1, 0x101), data)
    # Commands, without error correction, date, sizes of the empty details, number of the stream
    kinds = "59dacfc0-59e6-11d0-a3ac-00a0c90348f6", "20fb5700-5b55-11cf-a8fd-00805f5c442b"
    stream = part(
        *("b7dc0791-a9b7-11cf-8ee6-00c00c205365", *map(guid, kinds)), pack("<QIIHI", 0, 0, 0, 1, 0)
    )
    extension = part(
        "5fbf03b5-a92e-11cf-8ee3-00c00c205365",
        guid("abd3d211-a9ba-11cf-8ee6-00c00c205365"),
        pack("<HI", 6, 0),
    )
    # Size of the file, date, packets, durations, delay, flags (seekable), sizes of the packets,
    # bits per second. The size of the properties and of the header are 104 and 30 bytes.
    size = 30 + 104 + len(stream + extension + packets)
    numbers = pack("<6Q4I", size, moment, 1, 10**7, 10**7, 0, 2, *[len(data)] * 2, 8 * len(data))
    properties = part("8cabdca1-a947-11cf-8ee4-00c00c205365", file, numbers)
    # Number of parts, reserved
    header = part(
        *("75b22630-668e-11cf-a6d9-00aa0062ce6c", pack("<IBB", 3, 1, 2)),
        *(properties, stream, extension),
    )
    return header + packets


@fixture(
    "other/mpeg4_part14_1.mp4", opens=probe("Hello\n\n[/PACKET]\n[FORMAT]\nTAG:major_brand=isom")
)
def mpeg4_part14() -> bytes:
    """A track of metadata, with a text."""
    # Reference of the data, no encoding, media type
    entry = box(b"mett", zeros(6), pack(">H", 1), b"\0text/plain\0")
    # The track only differs from one of subtitles by its type
    return movie([b"isom"], b"sbtl", entry, b"Hello").replace(b"sbtl", b"meta")


@fixture(
    "other/mpeg4_part14_2.mp4", opens=probe("Hello\n\n[/PACKET]\n[FORMAT]\nTAG:major_brand=cmfc")
)
def common_media_application_format() -> bytes:
    """A track of metadata too, made of a header without samples, then of a fragment with one."""
    data = b"Hello"
    # Reference of the data, address that stands for the kind of metadata
    entry = box(b"urim", zeros(6), pack(">H", 1), full_box(b"uri ", 0, b"urn:example:text\0"))
    # Description of the samples, then their empty lists
    table = full_box(b"stsd", 0, pack(">I", 1), entry)
    for kind, size in {b"stts": 4, b"stsc": 4, b"stsz": 8, b"stco": 4}.items():
        table += full_box(kind, 0, zeros(size))
    reference = full_box(b"dref", 0, pack(">I", 1), full_box(b"url ", 1))
    information = full_box(b"nmhd", 0) + box(b"dinf", reference) + box(b"stbl", table)
    # Dates, units per second, no duration, language (undetermined)
    media = full_box(b"mdhd", 0, pack(">IIIIHH", 0, 0, 1, 0, 0x55C4, 0))
    media += full_box(b"hdlr", 0, zeros(4), b"meta", zeros(13)) + box(b"minf", information)
    # Dates, identifier, no duration, layer, group, volume, matrix, no width nor height
    track = full_box(b"tkhd", 3, pack(">5I", 0, 0, 1, 0, 0), zeros(16), MATRIX, zeros(8))
    # Dates, units per second, no duration, speed, volume, matrix, next identifier
    header = pack(">5IH", 0, 0, 1, 0, 0x10000, 0x100) + zeros(10) + MATRIX + zeros(24)
    header = full_box(b"mvhd", 0, header, pack(">I", 2))
    # Track, its description, then nothing by default for the samples
    extension = full_box(b"trex", 0, pack(">5I", 1, 1, 0, 0, 0))
    header += box(b"trak", track, box(b"mdia", media)) + box(b"mvex", extension)

    def fragment(offset: int) -> bytes:
        # Track, whose positions start at the fragment, then its date
        track = full_box(b"tfhd", 0x20000, pack(">I", 1)) + full_box(b"tfdt", 0, zeros(4))
        # Number of samples, position of the first one, then its duration and size
        track += full_box(b"trun", 0x301, pack(">IiII", 1, offset, 1, len(data)))
        return box(b"moof", full_box(b"mfhd", 0, pack(">I", 1)), box(b"traf", track))

    file_type = box(b"ftyp", b"cmfc", zeros(4), b"cmfc", b"iso6")
    content = fragment(len(fragment(0)) + 8) + box(b"mdat", data)
    return file_type + box(b"moov", header) + content


@fixture("other/realmedia.rm", opens=probe("Hello"))
def realmedia() -> bytes:
    """A stream of texts."""

    def part(kind: bytes, *content: bytes) -> bytes:
        data = b"".join(content)
        return kind + pack(">IH", len(data) + 10, 0) + data

    text = b"Hello"
    # Version, size, stream, date, group, flags (key frame)
    data = pack(">HHHIBB", 0, 12 + len(text), 0, 0, 0, 2) + text
    # Highest and average bits per second, highest and average sizes of the packets
    rates = pack(">4I", 8 * len(text), 8 * len(text), len(data), len(data))
    # Number, rates, date, delay, duration, name, media type, no detail
    stream = part(
        *(b"MDPR", pack(">H", 0), rates, pack(">III", 0, 0, 1000)),
        *(b"\x07Fixture", b"\x0atext/plain", zeros(4)),
    )
    # Version, number of headers
    header = part(b".RMF", pack(">II", 0, 3))
    # Number of packets, duration, delay, no index, position of the packets, streams, flags (none)
    position = len(header) + 50 + len(stream)
    numbers = pack(">5I2H", 1, 1000, 0, 0, position, 1, 0)
    properties = part(b"PROP", rates, numbers)
    return header + properties + stream + part(b"DATA", pack(">II", 1, 0), data)


@fixture(
    "other/ogg_multiplex_profile.ogx",
    opens=command(
        *("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", "{}", "-f", "null", "-"), quiet=True
    ),
)
def ogg_multiplex_profile() -> bytes:
    """A silent Opus packet of 20 ms, with the Skeleton stream that describes the other one."""

    def page(serial: int, sequence: int, flags: int, packet: bytes, position: int = 0) -> bytes:
        """Returns a page of one packet, whose flags are 2 for the first one and 4 for the last."""
        data = b"OggS" + pack("<BBqII", 0, flags, position, serial, sequence)
        data += zeros(4) + bytes([1, len(packet)]) + packet
        return data[:22] + pack("<I", crc(data, 32, 0x04C11DB7)) + data[26:]

    # Version, times of the presentation and of the base as fractions, date, size, position
    skeleton = b"fishead\0" + pack("<HHQQQQ", 4, 0, 0, 1000, 0, 1000) + zeros(36)
    # Offset of the fields, stream, number of its headers, units per second, first unit, packets
    # to decode before the first one, precision
    fields = b"Content-Type: audio/ogg; codecs=opus\r\nRole: audio/main\r\nName: fixture\r\n"
    details = b"fisbone\0" + pack("<IIIQQQIB", 44, 2, 2, 48000, 1, 0, 4, 0) + zeros(3) + fields
    # Version, channels, samples to skip, original rate, gain, mapping
    head = b"OpusHead" + pack("<BBHIhB", 1, 1, 0, 48000, 0, 0)
    tags = b"OpusTags" + pack("<I", len(CREATOR)) + CREATOR.encode() + zeros(4)
    pages = page(1, 0, 2, skeleton) + page(2, 0, 2, head) + page(1, 1, 0, details)
    return pages + page(2, 1, 0, tags) + page(1, 2, 4, b"") + page(2, 2, 4, b"\xf8\xff\xfe", 960)


def small_web_format(signature: bytes, version: int) -> bytes:
    """A blank picture of one pixel."""
    # Numbers of 6 bits after that size: sides of the picture, in twentieths of a pixel
    sides = int(f"{6:05b}{0:06b}{20:06b}{0:06b}{20:06b}000", 2)
    # Pictures per second, number of pictures
    data = pack(">I", sides) + pack("<HH", 1 << 8, 1)
    # Tags, with their type and size: attributes (since version 8), picture, end
    attributes = pack("<HI", 69 << 6 | 4, 0) if version >= 8 else b""
    data += attributes + pack("<HH", 1 << 6, 0)
    header = signature + pack("<BI", version, 8 + len(data))
    if signature == b"CWS":
        data = zlib_stream(data)
    elif signature == b"ZWS":
        options = {"id": lzma.FILTER_LZMA1, "dict_size": 1 << 16}
        data = lzma.compress(data, lzma.FORMAT_RAW, filters=[options])
        # Size, properties (3 literal context bits, 2 position bits), dictionary
        data = pack("<IBI", len(data), 0x5D, 1 << 16) + data
    return header + data


# The compressions with zlib and LZMA came with versions 6 and 13
for index, (signature, version) in enumerate({b"FWS": 5, b"CWS": 6, b"ZWS": 13}.items(), 1):
    fixture(
        f"other/small_web_format_{index}.swf",
        opens=command("ffdec", "-swf2xml", "{}", "/dev/stdout", output="ShowFrameTag"),
    )(partial(small_web_format, signature, version))


def fla_convert(output: str, quiet: bool = False) -> Reader:
    """Returns a reader that converts a project with JPEXS FLA Convert, `fla_convert.jar`."""
    options = ("--format", "CS6", "{}", "converted.fla")
    return command("fla_convert", "convert", *options, output=output, quiet=quiet)


@fixture("other/flash_cs5_document.fla", opens=fla_convert("OK (CS6", quiet=True))
def flash_cs5_document() -> bytes:
    """A blank stage of 20 by 20 pixels, as XML."""
    frame = '<DOMFrame index="0"><elements/></DOMFrame>'
    layer = f'<DOMLayer name="Layer"><frames>{frame}</frames></DOMLayer>'
    document = (
        '<DOMDocument xmlns="http://ns.adobe.com/xfl/2008/" width="20" height="20"'
        f' creatorInfo="{CREATOR}" xflVersion="2.0"><timelines>'
        f'<DOMTimeline name="Scene"><layers>{layer}</layers></DOMTimeline>'
        "</timelines></DOMDocument>"
    )
    kind = "application/vnd.adobe.xfl"
    # The second entry is the one that Flash opens once the project is unpacked
    return zip_file(
        {"mimetype": kind, "Fixture.xfl": "PROXY-CS5", "DOMDocument.xml": XML + document}
    )


def flash_object(name: bytes) -> bytes:
    """Returns the beginning of an object of Flash, whose class was not used before."""
    return pack("<HHH", 0xFFFF, 1, len(name)) + name


def flash_stage() -> bytes:
    """Returns the settings of a stage of 20 by 20 pixels, the same in every version."""
    side = 20 * 20
    # Left, right, top and bottom in twentieths of a pixel, spacing of the grid, preview and view
    stage = pack("<iiiiI", 0, side, 0, side, side << 16) + zeros(5)
    # Margins on paper, options, scale, settings and name of the printer
    stage += pack("<5iIHH", *[360] * 4, 0, 1 << 16, 0, 0)
    # Colors of the background and of the grid, pictures per second, storyboard of one column
    return stage + b"\xff" * 4 + b"\0\0\0\xff" + pack("<IHBI", 12 << 16, 0, 1, 0)


# Point of an object of Flash that no transformation uses
NOWHERE = pack("<ii", -(1 << 31), -(1 << 31))


# The report of the converter would begin with the errors, before the missing color of the layer
@fixture("other/flash_document_1.fla", opens=fla_convert("backup.\n\nLAYER_COLOR"))
def flash_document() -> bytes:
    """A blank stage, for Flash 2."""

    def text(value: bytes) -> bytes:
        return bytes([len(value)]) + value

    end = zeros(2)
    # Version, name of its stream and its own one, identifier, kind (scene)
    scene = (
        flash_object(b"CDocumentPage")
        + b"\3"
        + text(b"Page 1")
        + text(b"Scene")
        + pack("<IB", 0, 0)
    )
    # Version, no OLE object, scenes, next numbers of a scene and of an item, current scene (2)
    contents = pack("<BI", 0x11, 0) + scene + end + pack("<HHH", 2, 1, 2)
    # Symbols and media, with their next numbers, unit of the rulers (pixel), no grid
    contents += end + pack("<H", 1) + end + pack("<HHB", 1, 5, 0) + flash_stage()

    # Versions, matrix, version of the shape, no fill, line or edge
    shape = NOWHERE + b"\1" + pack("<6i", 1 << 16, 0, 0, 1 << 16, 0, 0) + b"\3" + zeros(9)
    # Version, duration, kind, easing, sound and its settings, then an empty action
    sound = zeros(2 + 2 + 2 + 1 + 4) + pack("<IH", 0x3FFFFFFF, 0xFFFF)
    frame = shape + b"\x08" + pack("<HHH", 1, 0, 0) + sound + b"\1" + zeros(8)
    # Version, name, state, type, mask
    layer = NOWHERE + b"\2" + text(b"Layer") + b"\3" + zeros(4)
    page = b"\1" + flash_object(b"CPicPage") + b"\1\0" + flash_object(b"CPicLayer") + b"\1\0"
    page += flash_object(b"CPicFrame") + b"\1\0" + end + frame + end + layer + end
    # Version, next layer
    page += NOWHERE + b"\1" + pack("<H", 2)
    class_id = "597caa70-72aa-11cf-831e-524153480000"
    return compound_file({"Contents": contents, "Page 1": page}, class_id)


def flash_cs4_project(program: int, class_id: str) -> bytes:
    """The same stage, for Flash CS4, saved by the given version of Flash."""

    def text(value: str) -> bytes:
        return b"\xff\xfe\xff" + bytes([len(value)]) + value.encode("utf-16-le")

    def part(*children: bytes) -> bytes:
        """Returns the beginning of an object of a scene: version, flags, children, options."""
        return b"\5\0" + b"".join(children) + zeros(2) + NOWHERE + zeros(2)

    empty, end = text(""), zeros(2)
    stream = f"P 1 {DATE}"
    # Version, no link to another document, names, export, then version, names and dates of its
    # source, kind of import, base class
    link = b"\7" + zeros(4) + empty * 3 + zeros(1)
    link += pack("<I", 2) + empty * 2 + zeros(12 + 1) + empty
    # Version, no component, its hint, icon and locks, class, then version, name and size of its
    # three movies
    component = b"\7" + zeros(4) + empty + zeros(12) + empty + (b"\3" + empty + zeros(8)) * 3
    # Description, version and number of the parameters, properties, tasks and icon, picture to
    # edit, player and language that it needs
    component += empty + b"\2" + zeros(8) + empty + zeros(12 + 4) + empty + zeros(8)
    # Version, name of its stream and its own one, identifier and kind (scene), former name
    scene = flash_object(b"CDocumentPage") + bytes([0x19, len(stream)]) + stream.encode("utf-16-le")
    scene += text("Scene") + zeros(5) + empty + zeros(4)
    # Version, folder, item and attributes in the library, link, no other data, date
    scene += pack("<I", 6) + zeros(12) + link + zeros(1) + pack("<I", DATE)
    # Former description and parameters, link, component, template
    scene += empty * 2 + b"\2" + zeros(8 + 4) + link + component + empty * 2
    # Last identifier, link to data, guides of the scale, center, kinds of class
    scene += zeros(4) + empty + zeros(20 + 9 + 2)

    # Version, no OLE object, scenes, next numbers of a scene and of an item, current scene (2)
    contents = b"\x47" + zeros(8 + 22) + scene + end + pack("<HHH", 2, 1, 2)
    # Symbols and media, with their next numbers, unit of the rulers (pixel), no grid
    contents += end + pack("<H", 1) + end + pack("<HHB", 1, 5, 0) + flash_stage()
    # Publication: settings of the document, then the only profile, which has a name
    profile = pack("<H", 1) + text("PublishProfileProperties::name") + text("Default")
    contents += end + pack("<I", 1) + profile + zeros(4) + empty * 2 + zeros(4)
    # Extensions, two lists of colors with their version, view of the library with its version
    contents += end + (end + b"\1\0") * 2 + pack("<I", 3) + zeros(40)
    # Folders, objects of the document and of the profile, next symbol, guides, fonts
    contents += zeros(8) + end * 2 + pack("<H", 1) + zeros(7 + 8)
    # Shared library, snapping, spacing of the grid, template, preview, pixels, accessibility
    contents += empty + zeros(10) + pack("<I", 20 * 20 << 16) + empty * 2 + zeros(4 + 8 + 4)
    # Next media, alignment, screens, data, order of the fields, language (ActionScript 3)
    contents += pack("<I", 1) + zeros(16 + 1 + 1 + 4) + pack("<I", 4)
    # Languages and schemas, metadata, mobiles, replacement of the texts, later processing
    contents += zeros(8 + 4) + empty * 2 + zeros(4 + 4)
    # Timeline, shared libraries, then version and description of the program
    writer = f"Saved by {CREATOR}\0".encode()
    contents += zeros(8 + 5) + pack("<5H", program, 0, 0, 0, len(writer)) + writer
    # Angle and vanishing point in three dimensions, which follow the stage
    contents += pack("<diiI", 55, 200, 200, 1)

    # Versions and matrix, without fill, line, edge nor curve
    shape = b"\6" + pack("<6i", 1 << 16, 0, 0, 1 << 16, 0, 0) + b"\5" + zeros(13)
    # Version, duration, kind, easing
    frame = flash_object(b"CPicFrame") + part() + shape + b"\x1d" + pack("<HHH", 1, 0x2600, 0)
    # Sound (none), points of its volume, times it plays, mode, start, end, zoom, then name
    frame += pack("<HHHBIIH", 0, 0, 1, 0, 0, 0x3FFFFFFF, 0xFFFF) + empty
    # Version of the script, kind (text), identifier, breakpoints, folded lines, text
    frame += pack("<5I", 5, 1, 0, 0, 0) + empty
    # Rotation, kind of name, shape tween, settings of the sound, effect, easing
    frame += zeros(8 + 4 + 6 + 2) + empty + zeros(12 + 8)
    # Version, name, state (current), height, color and use of the outline, zoom, kind, parent
    layer = flash_object(b"CPicLayer") + part(frame) + b"\x0d" + text("Layer") + b"\1\0\0"
    layer += b"\xff" * 4 + b"\0\0\0\xff" + pack("<IIB", 0, 1, 0) + end + zeros(3)
    # Version, next layer and folder, current picture, guides
    page = b"\1" + flash_object(b"CPicPage") + part(layer) + pack("<BHHII", 7, 2, 1, 0, 0)
    return compound_file({"Contents": contents, stream: page}, class_id)


# The class depends on the program that saves the document: Flash CS4, then Flash CS5 when it saves
# one for the former, then Flash CS4 on Mac, which gives none
programs = {
    "b4f235fe-dca6-4803-b7b2-c25a453c836b": 10,
    "08fcfece-b230-461b-9f84-d72f31db07ae": 11,
    "00000000-0000-0000-0000-000000000000": 10,
}
for index, (class_id, program) in enumerate(programs.items(), 2):
    fixture(f"other/flash_document_{index}.fla", opens=fla_convert("backup.\n\nEXPORT_SCOPE"))(
        partial(flash_cs4_project, program, class_id)
    )


# Captures of a network


def packet() -> bytes:
    """Returns a UDP datagram in an IPv4 packet, from a machine to itself."""

    def checksum(data: bytes) -> bytes:
        total = sum(int.from_bytes(data[at : at + 2]) for at in range(0, len(data), 2))
        return pack(">H", ~(total % 0xFFFF) & 0xFFFF)

    addresses = bytes([127, 0, 0, 1]) * 2
    data = b"Hello\n"
    # Ports, size
    ports = pack(">HHH", 9, 9, 8 + len(data))
    # The checksum covers the addresses, the protocol and the size too
    ports += checksum(addresses + pack(">HH", 17, 8 + len(data)) + ports + data)
    # Version and size of the header, service, size, identifier, fragment, lifetime, protocol
    header = pack(">BBHHHBB", 0x45, 0, 28 + len(data), 0, 0, 64, 17)
    return header + checksum(header + addresses) + addresses + ports + data


def capture(order: str, magic: int) -> bytes:
    """A packet, with the numbers in the given order and the unit of time given by the signature."""
    data = packet()
    # Signature, version, time zone, precision, largest packet, kind of packets (IPv4)
    header = pack(f"{order}IHHIIII", magic, 2, 4, 0, 0, 65535, 228)
    # Date, fraction of a second, captured and original sizes
    return header + pack(f"{order}IIII", DATE, 0, len(data), len(data)) + data


def next_generation_capture(order: str) -> bytes:
    """A packet, with the numbers in the given order."""
    data = packet()

    def block(kind: int, content: bytes) -> bytes:
        size = pack(f"{order}I", len(content) + 12)
        return pack(f"{order}I", kind) + size + content + size

    # Order, version, unknown size of the section
    section = block(0x0A0D0D0A, pack(f"{order}IHHq", 0x1A2B3C4D, 1, 0, -1))
    # Kind of packets (IPv4), reserved, largest packet
    interface = block(1, pack(f"{order}HHI", 228, 0, 65535))
    # Interface, date in microseconds, captured and original sizes
    high, low = divmod(DATE * 1_000_000, 1 << 32)
    header = pack(f"{order}IIIII", 0, high, low, len(data), len(data))
    return section + interface + block(6, header + align(data, 4))


received = python(
    "from scapy.all import rdpcap; (packet,) = rdpcap(path); data = bytes(packet.load);"
    "sent = bytes(packet); del packet['IP'].chksum, packet['UDP'].chksum;"
    "print(data, int(packet.time), bytes(packet) == sent)",
    "scapy",
    output=rf"b'Hello\n' {DATE} True",
)

for index, order in enumerate("<>", 1):
    fixture(f"other/pcap_now_generic_capture_{index}.pcapng", opens=received)(
        partial(next_generation_capture, order)
    )
    # Microseconds, then nanoseconds
    for number, magic in enumerate((0xA1B2C3D4, 0xA1B23C4D)):
        path = f"other/pcap_capture_{index + 2 * number}.pcap"
        fixture(path, opens=received)(partial(capture, order, magic))


# Logs


def logged(name: str) -> Reader:
    """Returns a reader that finds the only event of a log with a library of the libyal project."""
    module = f"py{name}"
    code = (
        f"import {module}; file = {module}.file(); file.open(path); (event,) = file.records;"
        "print(file.is_corrupted(), event.source_name, event.event_identifier,"
        "event.computer_name, event.written_time, *event.strings)"
    )
    output = "False Fixture 1 localhost 2026-01-01 00:00:00 Hello"
    return python(code, f"lib{name}-python", output=output)


@fixture("other/windows_event_log.evt", opens=logged("evt"))
def windows_event_log() -> bytes:
    """An event with a text, for Windows XP and earlier."""

    def record(*content: bytes) -> bytes:
        """Returns a record, whose size comes both first and last."""
        data = align(b"".join(content), 4)
        size = pack("<I", len(data) + 8)
        return size + data + size

    signature = b"LfLe"
    # Source and computer, then the text of the event
    names, text = "Fixture\0localhost\0".encode("utf-16-le"), "Hello\0".encode("utf-16-le")
    place = 56 + len(names)
    # Number, dates of creation and of writing, identifier, type (information), number of texts,
    # category, reserved
    numbers = pack("<4I4HI", 1, DATE, DATE, 1, 4, 1, 0, 0, 0)
    # Position of the texts, then size and position of the user and of the data (none)
    numbers += pack("<5I", place, 0, place, 0, place + len(text))
    event = record(signature, numbers, names, text)
    # Positions of the first event and of the end, numbers of the next event and of the first one
    places = pack("<4I", 48, 48 + len(event), 2, 1)
    # Version, places, largest size of the file, no flag, events that newer ones can replace
    header = record(signature, pack("<II", 1, 1), places, pack("<III", 1 << 16, 0, 0))
    # The end has a signature of its own
    end = record(pack("<4I", *(0x11111111 * number for number in range(1, 5))), places)
    return header + event + end


@fixture("other/windows_xml_event_log.evtx", opens=logged("evtx"))
def windows_xml_event_log() -> bytes:
    """The same event, for Windows Vista and later, in the only chunk of 64 KB."""
    names, templates = [0] * 64, [0] * 32

    def link(table: list[int], key: bytes, place: int) -> tuple[int, int]:
        """Adds a place to a table, by hash of its key.

        Returns the place that it replaces there, which it must then refer to, and the hash.
        """
        value = 0
        for (unit,) in struct.iter_unpack("<H", key):
            value = value * 65599 + unit & 0xFFFFFFFF
        rank = value % len(table)
        replaced, table[rank] = table[rank], place
        return replaced, value & 0xFFFF

    def name(value: str, at: int) -> bytes:
        """Returns the position of a name, then the name itself, since none is used twice."""
        key = value.encode("utf-16-le")
        # Position, the one that it replaces in the table, hash, length, name
        return pack("<IIHH", at + 4, *link(names, key, at + 4), len(value)) + key + zeros(2)

    def text(value: str) -> bytes:
        # Token, type (text), length
        return pack("<BBH", 5, 1, len(value)) + value.encode("utf-16-le")

    def variable(rank: int, kind: int) -> bytes:
        """Returns a reference to a value that the event gives to its template."""
        return pack("<BHB", 13, rank, kind)

    def element(
        tag: str, *children: bytes | Callable[[int], bytes], **attribute: bytes
    ) -> Callable[[int], bytes]:
        """Returns an element with at most one attribute, as a function of its position."""

        def make(at: int) -> bytes:
            start = at + 7
            content = name(tag, start)
            for key, value in attribute.items():
                # Size, token, name, value
                data = b"\6" + name(key, start + len(content) + 5) + value
                content += pack("<I", len(data)) + data
            # Each tag ends with a token, and so does the element unless it is empty
            content += b"\2" if children else b"\3"
            for child in children:
                content += child if isinstance(child, bytes) else child(start + len(content))
            content += b"\4" if children else b""
            # Token, no dependency on a value, size
            return pack("<BHI", 0x41 if attribute else 1, 0xFFFF, len(content)) + content

        return make

    event = element(
        "Event",
        element(
            "System",
            element("Provider", Name=text("Fixture")),
            element("EventID", variable(0, 6)),
            element("TimeCreated", SystemTime=variable(1, 17)),
            element("Computer", text("localhost")),
        ),
        element("EventData", element("Data", variable(2, 1))),
        xmlns=text("http://schemas.microsoft.com/win/2004/08/events/event"),
    )
    # Types (16-bit integer, date, text) and contents of the values
    values = [(6, pack("<H", 1)), (17, pack("<Q", WINDOWS_DATE)), (1, "Hello".encode("utf-16-le"))]

    # Token, version and flags of a document
    start = b"\x0f\1\1\0"
    # The template follows the headers of the chunk, of the record and of the document, then the
    # reference to it
    place = 512 + 24 + len(start) + 10
    template = start + event(place + 24 + len(start)) + b"\0"
    # Any identifier suits, as long as it is unique
    identifier = hashlib.md5(b"template").digest()
    link(templates, identifier, place)
    # Token, constant, beginning of the identifier, position
    document = start + pack("<BB4sI", 12, 1, identifier, place)
    # No other template in the table, identifier, size
    document += pack("<I16sI", 0, identifier, len(template)) + template
    # Number of values, their sizes and types, their contents, end
    document += pack("<I", len(values))
    document += b"".join(pack("<HBx", len(content), kind) for kind, content in values)
    document += b"".join(content for _, content in values) + b"\0"

    size = len(align(document + zeros(28), 8))
    # Signature, size, number, date
    record = b"**\0\0" + pack("<IQQ", size, 1, WINDOWS_DATE) + document
    record = record.ljust(size - 4, b"\0") + pack("<I", size)
    # First and last events by number, then by identifier, size of the header, last event, end
    chunk = b"ElfChnk\0" + pack("<4Q3I", 1, 1, 1, 1, 128, 512, 512 + size)
    chunk += pack("<I64x", zlib.crc32(record))
    tables = pack("<96I", *names, *templates)
    # Flag that every chunk has, checksum
    chunk += pack("<II", 1, zlib.crc32(chunk + tables)) + tables + record
    # First and last chunks, next event, size of the header, version, size of its block, chunks
    header = b"ElfFile\0" + pack("<3QI3HI74x", 0, 0, 2, 128, 1, 3, 4096, 1)
    # No flag, checksum
    header += pack("<II", 0, zlib.crc32(header))
    return header.ljust(4096, b"\0") + chunk.ljust(1 << 16, b"\0")


# Secrets


def chacha20(key: bytes, count: int, nonce: bytes) -> bytes:
    """Returns the block of 64 bytes at the given position of the ChaCha20 stream."""
    initial = struct.unpack("<16I", b"expand 32-byte k" + key + pack("<I", count) + nonce)
    state = list(initial)
    columns = [(0, 4, 8, 12), (1, 5, 9, 13), (2, 6, 10, 14), (3, 7, 11, 15)]
    diagonals = [(0, 5, 10, 15), (1, 6, 11, 12), (2, 7, 8, 13), (3, 4, 9, 14)]
    for a, b, c, d in (columns + diagonals) * 10:
        for first, second, third, shift in (a, b, d, 16), (c, d, b, 12), (a, b, d, 8), (c, d, b, 7):
            state[first] = state[first] + state[second] & 0xFFFFFFFF
            mixed = state[third] ^ state[first]
            state[third] = (mixed << shift | mixed >> 32 - shift) & 0xFFFFFFFF
    return pack("<16I", *(a + b & 0xFFFFFFFF for a, b in zip(state, initial, strict=True)))


def chacha20_poly1305(key: bytes, nonce: bytes, data: bytes) -> bytes:
    """Encrypts and signs at most 64 bytes."""
    encrypted = bytes(a ^ b for a, b in zip(data, chacha20(key, 1, nonce), strict=False))
    secret = int.from_bytes(chacha20(key, 0, nonce)[:32], "little")
    factor, total = secret & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF, 0
    signed = align(encrypted, 16) + pack("<QQ", 0, len(data))
    for at in range(0, len(signed), 16):
        total += int.from_bytes(signed[at : at + 16] + b"\1", "little")
        total = total * factor % ((1 << 130) - 5)
    return encrypted + (total + (secret >> 128) & (1 << 128) - 1).to_bytes(16, "little")


decrypted = python(
    "import pyrage; print(pyrage.passphrase.decrypt(open(path, 'rb').read(), 'test'))",
    "pyrage",
    output="Hello",
)


@fixture("other/age_1.age", opens=decrypted)
def age() -> bytes:
    """A text encrypted with the passphrase `test`."""
    # A real file draws these values at random
    key, salt, nonce = (hashlib.md5(name).digest() for name in (b"key", b"salt", b"nonce"))

    def derive(salt: bytes, purpose: bytes) -> bytes:
        """Derives a key from that of the file."""
        return hmac.digest(hmac.digest(salt, key, "sha256"), purpose + b"\1", "sha256")

    def encode(data: bytes) -> bytes:
        return base64.b64encode(data).rstrip(b"=")

    prefix = b"age-encryption.org/v1"
    wrapping = hashlib.scrypt(b"test", salt=prefix + b"/scrypt" + salt, n=1 << 10, r=8, p=1)[:32]
    header = b"%s\n-> scrypt %s 10\n" % (prefix, encode(salt))
    header += encode(chacha20_poly1305(wrapping, zeros(12), key)) + b"\n---"
    signature = encode(hmac.digest(derive(b"", b"header"), header, "sha256"))
    # The nonce of the only block of data holds its number and marks it as the last one
    data = chacha20_poly1305(derive(nonce, b"payload"), zeros(11) + b"\1", b"Hello\n")
    return header + b" " + signature + b"\n" + nonce + data


@fixture("other/age_2.age", opens=decrypted)
def armored_age() -> bytes:
    """The same file as text."""
    return armor("AGE ENCRYPTED FILE", *rows(age()))


def java_keystore(signature: int) -> bytes:
    """A trusted certificate, in a store whose password is `test`."""

    def text(value: bytes) -> bytes:
        return pack(">H", len(value)) + value

    certificate = der_certificate()
    # Signature, version, entries, then kind of the first one (certificate), name, date, content
    store = pack(">IIII", signature, 2, 1, 2) + text(b"fixture") + pack(">Q", DATE * 1000)
    store += text(b"X.509") + pack(">I", len(certificate)) + certificate
    # The phrase is part of the format
    secret = "test".encode("utf-16-be") + b"Mighty Aphrodite"
    return store + hashlib.sha1(secret + store).digest()


# The second kind came with the cryptography extension of Java
for index, (kind, signature) in enumerate({"JKS": 0xFEEDFEED, "JCEKS": 0xCECECECE}.items(), 1):
    options = ("-list", "-v", "-storetype", kind, "-storepass", "test", "-keystore", "{}")
    fixture(
        f"other/java_keystore_{index}.jks", opens=command("keytool", *options, output="CN=Fixture")
    )(partial(java_keystore, signature))


# Documents


@fixture(
    "other/activemime.mso",
    opens=python(
        "import olefile; from oletools import olevba;"
        "file = olefile.OleFileIO(olevba.mso_file_extract(open(path, 'rb').read()));"
        "print(file.openstream('Fixture').read())",
        "oletools",
        output="b'Hello'",
    ),
)
def activemime() -> bytes:
    """A compound file, compressed."""
    content = compound_file({"Fixture": b"Hello"})
    data = zlib_stream(content)
    # Version, size of the next field, unused, flags, size of the data
    header = b"ActiveMime\0\0" + pack("<HIiII", 0xF001, 4, -1, 0xF0070000, len(data))
    # Sizes of the next two fields, unused, kind of content, size once decompressed
    return header + pack("<IIIII", 4, 4, 0, 2, len(content)) + data


@fixture("document/microsoft_compiled_html_help.chm", opens=seven_zip("index.htm"))
def microsoft_compiled_html_help() -> bytes:
    """A page, without compression."""

    def setting(code: int, data: bytes) -> bytes:
        return pack("<HH", code, len(data)) + data

    # Most files have a directory made of blocks of 4,096 bytes, but Microsoft reads any size
    english, block = 0x409, 512
    # Version, then program, language and options of the search, default page, title
    system = pack("<I", 3) + setting(9, CREATOR.encode() + b"\0")
    system += setting(4, pack("<I", english) + zeros(32))
    system += setting(2, b"index.htm\0") + setting(3, b"Fixture\0")
    # Size in characters, number of sections, then size and name of the first one
    names = pack("<HHH", 16, 1, 12) + "Uncompressed\0".encode("utf-16-le")
    page = b"<html><head><title>Fixture</title></head><body>Hello</body></html>"
    files = {"/": b"", "/#ITBITS": b"", "/#SYSTEM": system, "/index.htm": page}
    files["::DataSpace/NameList"] = names

    listing = content = b""
    for name, data in files.items():
        # Name, section, position and size, where numbers are made of groups of 7 bits
        high, low = divmod(len(content), 128)
        position = bytes([high | 0x80, low] if high else [low])
        listing += bytes([len(name)]) + name.encode() + b"\0" + position + bytes([len(data)])
        content += data
    # Free space, reserved, previous and next blocks, files, then their number at the end
    listing = b"PMGL" + pack("<IIii", block - 20 - len(listing), 0, -1, -1) + listing
    listing = listing.ljust(block - 2, b"\0") + pack("<H", len(files))
    # Version, sizes of the header and of the blocks, density of their index, depth of the tree,
    # its root, first and last lists, unused, number of blocks, language
    directory = b"ITSP" + pack("<IIIIIIiIIiII", 1, 84, 10, block, 2, 1, -1, 0, 0, -1, 1, english)
    directory += guid("5d02926a-212e-11d0-9df9-00a0c922e6ec") + pack("<Iiii", 84, -1, -1, -1)
    directory += listing
    start = 96 + 24 + len(directory)
    # Version, size of the header, date, language
    header = b"ITSF" + pack("<IIIII", 3, 96, 1, 0, english)
    header += guid("7c01fd10-7baa-11d0-9e0c-00a0c922e6ec")
    header += guid("7c01fd11-7baa-11d0-9e0c-00a0c922e6ec")
    # Positions and sizes of the next two parts, position of the files
    header += pack("<QQQQQ", 96, 24, 120, len(directory), start)
    size = pack("<IIQQ", 0x1FE, 0, start + len(content), 0)
    return header + size + directory + content


def project_moment(hour: int) -> bytes:
    """Returns a time in tenths of a minute, then the number of days since the end of 1983."""
    return pack("<HH", hour * 600, DATE // 86400 - 5112)


# Length of a day of work in tenths of a minute, and unit of a duration in days
DAY, DAYS = 4800, 7


def project_settings(values: dict[int, bytes]) -> bytes:
    """Returns settings of a project, by number."""
    # Size, number, type (2 or 4 for a number, by its size), value
    data = b"".join(
        pack("<III", len(value), key, {2: 2, 4: 4}.get(len(value), 0)) + align(value, 2)
        for key, value in values.items()
    )
    return pack("<IIIHH", len(data) + 12, len(data) + 12, 0, len(values), 0) + data


def project_day(others: dict[int, bytes]) -> bytes:
    """Returns the settings of a project of one day, followed by others."""
    # Start, finish, scheduled from the start, title, calendar, units, minutes by day and week
    values = {2: project_moment(8), 3: project_moment(17), 4: pack("<H", 1)}
    values |= {8: "Fixture\0".encode("utf-16-le"), 14: "Standard\0".encode("utf-16-le")}
    values |= {21: pack("<H", DAYS), 22: pack("<H", 2), 29: pack("<I", 480), 30: pack("<I", 2400)}
    return project_settings({0x2400000 | key: value for key, value in (values | others).items()})


def project_file(class_id: str, names: tuple[bytes, ...], content: Storage) -> bytes:
    """Returns a project, from its class, the names of the latter and its content."""

    def summary(kind: str) -> bytes:
        """Returns a set of properties that only gives its encoding, Windows-1252."""
        # Byte order, versions, no class, number of sets, kind and position of the only one
        header = pack("<HHI", 0xFFFE, 0, 0x20006) + zeros(16) + pack("<I", 1) + guid(kind)
        # Size, number of properties, identifier, position, type and value of the only one
        return header + pack("<7I", 48, 24, 1, 1, 16, 2, 1252)

    # Reserved, class, program, format, name of the class, then the same in Unicode (none)
    kind = pack("<IIi", 0xFFFE0001, 0xA03, -1) + guid(class_id)
    for name in names:
        kind += pack("<I", len(name) + 1) + name + b"\0"
    streams = {
        "\1CompObj": kind + pack("<4I", 0x71B239F4, 0, 0, 0),
        "\5SummaryInformation": summary("f29f85e0-4ff9-1068-ab91-08002b27b3d9"),
        "\5DocumentSummaryInformation": summary("d5cdd502-2e9c-101b-9397-08002b2cf9ae"),
    }
    return compound_file(streams | content, class_id)


def project_table(
    kind: int, sizes: tuple[int, int], rows: dict[int, tuple[str, bytes, bytes]]
) -> Storage:
    """Returns a table of a project, from the name and the two parts of its rows by identifier.

    `kind` is that of the objects and `sizes` are those of the descriptions of both parts.
    """
    signature, streams = 0xFADFADBA, {}
    table = texts = b""
    for identifier, (name, _, _) in rows.items():
        # Object, position, field (14 for the name of a task, 1 for the others)
        table += pack("<IIHH", identifier, len(texts), 14 if kind == 0xB40 else 1, kind)
        text = f"{name}\0".encode("utf-16-le")
        texts += pack("<I", len(text)) + text
    streams["VarMeta"] = pack("<6I", signature, 0, len(rows), 0, 0, len(texts)) + table
    streams["Var2Data"] = texts
    for part, prefix, size in (1, "Fixed", sizes[0]), (2, "Fixed2", sizes[1]):
        content = [row[part] for row in rows.values()]
        if content:
            # The first three rows are reserved
            empty = [pack("<HH", index, 0xFFFF) + zeros(12) for index in range(3)]
            content = (empty if part == 1 else [zeros(len(content[0]))] * 3) + content
        descriptions = data = b""
        for index, row in enumerate(content):
            descriptions += pack("<II", 4 * (part == 1 and index < 3), len(data)).ljust(size, b"\0")
            data += row
        header = pack("<4I", signature, 4, len(content), len(data))
        streams |= {f"{prefix}Meta": header + descriptions, f"{prefix}Data": data}
    return streams


planned = python(
    "import mpxj, jpype; jpype.startJVM(); from org.mpxj.reader import UniversalProjectReader;"
    "from org.mpxj import TimeUnit; project = UniversalProjectReader().read(path);"
    "task = project.getTaskByUniqueID(1); start = task.getStart(); finish = task.getFinish();"
    "work = project.getDefaultCalendar().getWork(start, finish, TimeUnit.DAYS);"
    "print(task.getID(), task.getName(), start, task.getDuration(), work,"
    "project.getIgnoredErrors())",
    "mpxj",
    output="1 Hello 2026-01-01T08:00 1.0d 1.0d []",
)


@fixture("other/microsoft_project_plan_1.mpp", opens=planned)
def microsoft_project_plan() -> bytes:
    """A task of one day, for Project 2010. The tables of a project need some forty streams.

    Microsoft never published this format, so the file holds what MPXJ knows about it.
    """
    start, finish, never = project_moment(8), project_moment(17), b"\xff" * 4
    tasks = {}
    # The first task sums the project up
    for identifier, name in enumerate(["Fixture", "Hello"]):
        # Identifier, number, early finish, late start, interruption, slacks, parent, level
        row = pack("<II", identifier, identifier) + finish + start + never * 2 + zeros(12)
        row += pack("<iH", identifier - 1, identifier)
        # Duration and its unit, done and remaining ones, constraint, delay and its unit (days)
        row += pack("<IHIIHIH", DAY, DAYS, 0, DAY, 0, 0, 8) + start + finish + never * 4
        # Priority, percentages, type, accrual of the costs, creation, reserved
        row += pack("<5H", 500, 0, 0, 0, 3) + start + zeros(4) + start + finish + never * 3
        # Unique identifier, which a real file draws at random, and rank
        others = hashlib.md5(name.encode()).digest() + pack("<d", identifier)
        tasks[identifier] = name, row + zeros(80), others + zeros(40)
    # Identifier, no parent, no resource
    calendar = pack("<Iii", 1, -1, -1), hashlib.md5(b"calendar").digest() + zeros(32)
    # A day of work: number of periods, first hour, hours and lengths of the periods, sum so far
    work = pack("<HHIHH8xII12xII12x", 0, 2, DAY, DAY, DAY + 3000, 2400, 2400, 2400, 4800)
    project = {
        "Props": project_day({5000: zeros(60) + work * 5 + zeros(60)}),
        "TBkndCal": project_table(0xD40, (10, 9), {1: ("Standard", *calendar)}),
        "TBkndTask": project_table(0xB40, (47, 92), tasks),
        # Resources, their assignments, links between the tasks and codes of the outline
        "TBkndRsc": project_table(0xC40, (37, 50), {}),
        "TBkndAssn": project_table(0xF40, (34, 53), {}),
        "TBkndCons": project_table(0xE40, (10, 9), {}),
        "TBkndOutlCode": project_table(0x1640, (10, 10), {}),
    }
    settings = project_settings({0x3540000C: "14,0,0,0\0".encode("utf-16-le")})
    return project_file(
        "74b78f3a-c8c8-11d1-be11-00c04fb6faf1",
        (b"Microsoft.Project 14.0", b"MSProject.MPP14", b"MSProject.Project.9"),
        # Settings, data, then views (none)
        {"Props14": settings, "   114": project, "   214": {}},
    )


@fixture("other/microsoft_project_plan_2.mpp", opens=planned)
def microsoft_project_98_plan() -> bytes:
    """The same task, for Project 98, whose tables need some twenty streams."""
    start, finish, never = project_moment(8), project_moment(17), b"\xff" * 4

    def table(size: int, *rows: tuple[dict[int, bytes], int, str]) -> Storage:
        """Returns a table, from the size of its rows and from the parts of each one by position.

        A row also gives the position of its name, which is stored apart.
        """
        if not rows:
            return {"FixFix   0": b""}
        # The first three rows are reserved
        content = b"".join(pack("<HH", index, 0xFFFF).ljust(size, b"\0") for index in range(3))
        names = never
        for parts, position, name in rows:
            row = bytearray(size)
            for at, part in (parts | {position: pack("<i", -1 - len(names))}).items():
                row[at : at + len(part)] = part
            content += row
            # Next block (none), size, then 28 bytes
            text = f"{name}\0".encode("utf-16-le")
            names += never + pack("<I", len(text)) + text.ljust(28, b"\0")
        return {"FixFix   0": content, "FixDeferFix   0": names}

    tasks = []
    for identifier, name in enumerate(["Fixture", "Hello"]):
        # Identifier, number, then early finish, late start, interruption, then parent, level
        parts = {0: pack("<II", identifier, identifier), 20: finish + start + never * 2}
        parts |= {44: pack("<iH", identifier - 1, identifier)}
        # Duration and its unit, done, remaining and planned ones, constraint, delay and its unit
        parts[68] = pack("<IHIIIHHIH", DAY, DAYS, 0, DAY, 0, DAYS, 0, 0, 8)
        # Dates, then priority, percentages, type, accrual of the costs, creation, other dates
        parts[96] = start + finish + never * 6 + pack("<5H", 4, 0, 0, 0, 3) + start + zeros(2)
        parts[144] = never * 2 + zeros(4) + start + finish + never
        tasks.append((parts, 264, name))
    project = {
        "Props": project_day({}),
        # Identifier, no parent, no resource
        "TBkndCal": table(36, ({0: pack("<Iii", 1, -1, -1)}, 20, "Standard")),
        "TBkndTask": table(316, *tasks),
        # Resources, their assignments and links between the tasks
        "TBkndRsc": table(196),
        "TBkndAssn": table(204),
        "TBkndCons": table(36),
    }
    return project_file(
        "72fd3320-9a05-11cf-85a4-00a0c904de5f",
        (b"Microsoft Project 8.0", b"MSProject.MPP8", b"MSProject.Project.8"),
        # Data, then views (none)
        {"   1": project, "   2": {}},
    )


@fixture(
    "other/wordperfect_macro.wpm",
    unconfirmed="its only free reader, Old File Viewer, is a web page, where it did open",
)
def wordperfect_macro() -> bytes:
    """A macro for WordPerfect 5.1 that types a text."""
    description = b"Fixture\0"
    # Kind of the index, its entries, size, no other index, then description: kind, size, position
    index = pack("<HHHI", 0xFFFB, 4, 40, 0) + pack("<HII", 1, len(description), 56) + zeros(20)
    # Position of the commands, product (WordPerfect), kind of file, version, no encryption
    header = b"\xffWPC" + pack("<IBBBBHH", 56 + len(description), 1, 1, 1, 1, 0, 0)
    # Each character is preceded by its set, after which come two null bytes
    return header + index + description + "Hello\0".encode("utf-16-le")


def score_zip(name: str, content: bytes, media_type: str = "") -> bytes:
    """Returns the archive of a score, whose container gives its name."""
    kind = f' media-type="{media_type}+xml"' if media_type else ""
    root = f'<rootfile full-path="{name}"{kind}/>'
    container = f"{XML}<container><rootfiles>{root}</rootfiles></container>"
    entries = {"mimetype": media_type} if media_type else {}
    return zip_file(entries | {"META-INF/container.xml": container, name: content})


def musicxml_zip(name: str, media_type: str = "") -> bytes:
    """A whole note."""
    return score_zip(name, (XML + notes()).encode(), media_type)


# The media type came with MusicXML 3.1, but MuseScore and others still write files without it
for index, arguments in enumerate(
    (("score.musicxml", "application/vnd.recordare.musicxml"), ("score.xml",)), 1
):
    fixture(
        f"other/musicxml_zip_{index}.mxl",
        opens=python(
            "import verovio, zipfile; assert not zipfile.ZipFile(path).testzip();"
            "tool = verovio.toolkit(); tool.loadFile(path); print(tool.getMEI())",
            "verovio",
            output='oct="4" pname="c"',
        ),
    )(partial(musicxml_zip, *arguments))


# Opens a score with MuseScore 4, compiled for browsers. Without `fetch`, it reads its own files
# from the disk.
engraved = bun(
    """
globalThis.fetch = undefined;
const { default: MuseScore } = await import("webmscore@1.2.1");
await MuseScore.ready;
const data = new Uint8Array(await Bun.file(path).arrayBuffer());
const score = await MuseScore.load(path.split(".").at(-1), data);
const [, step, octave] = (await score.saveXml()).match(/<step>(.)<\\/step>\\s*<octave>(.)/);
console.log(await score.title(), step, octave);
""",
    "Fixture C 4\n",
)


@fixture("other/musescore.mscx", opens=engraved)
def musescore() -> bytes:
    """A title and a whole note, for MuseScore 4."""
    return f"""\
{XML}<museScore version="4.00">
  <programVersion>4.0.0</programVersion>
  <Score>
    <Division>480</Division>
    <metaTag name="workTitle">Fixture</metaTag>
    <Part>
      <Staff id="1"/>
      <Instrument id="piano">
        <Channel><program value="0"/></Channel>
      </Instrument>
    </Part>
    <Staff id="1">
      <Measure>
        <voice>
          <TimeSig><sigN>4</sigN><sigD>4</sigD></TimeSig>
          <Chord>
            <durationType>whole</durationType>
            <Note><pitch>60</pitch><tpc>14</tpc></Note>
          </Chord>
        </voice>
      </Measure>
    </Staff>
  </Score>
</museScore>
""".encode()


@fixture("other/musescore_zip.mscz", opens=every(engraved, seven_zip("fixture.mscx")))
def musescore_zip() -> bytes:
    """The same score."""
    return score_zip("fixture.mscx", musescore())


@fixture(
    "other/music_encoding_initiative.mei",
    opens=python(
        """
from urllib.request import urlopen
import verovio
from lxml import etree
schema = etree.RelaxNG(etree.parse(urlopen("https://music-encoding.org/schema/5.1/mei-all.rng")))
tool = verovio.toolkit()
tool.loadFile(path)
score = etree.fromstring(tool.getMEI().encode())
title, note = score.findtext(".//{*}title"), score.find(".//{*}note")
print(schema.validate(etree.parse(path)), title, note.get("pname"), note.get("oct"))
""",
        *("lxml", "verovio"),
        output="True Fixture c 4\n",
    ),
)
def music_encoding_initiative() -> bytes:
    """A title and a whole note, in version 5.1 of the format."""
    return f"""\
{XML}<mei xmlns="http://www.music-encoding.org/ns/mei" meiversion="5.1">
  <meiHead>
    <fileDesc>
      <titleStmt><title>Fixture</title></titleStmt>
      <pubStmt/>
    </fileDesc>
  </meiHead>
  <music>
    <body>
      <mdiv>
        <score>
          <scoreDef>
            <staffGrp><staffDef n="1" lines="5" clef.shape="G" clef.line="2"/></staffGrp>
          </scoreDef>
          <section>
            <measure n="1">
              <staff n="1"><layer n="1"><note pname="c" oct="4" dur="1"/></layer></staff>
            </measure>
          </section>
        </score>
      </mdiv>
    </body>
  </music>
</mei>
""".encode()


# Mails


def heap(kind: int, *items: bytes) -> bytes:
    """Returns the heap of a mailbox, whose items are known by 32 times their rank from 1."""
    offsets = [12 + sum(map(len, items[:count])) for count in range(len(items) + 1)]
    # Position of the table of items, signature, kind of content, main item, room left (enough)
    header = pack("<HBBII", offsets[-1] + offsets[-1] % 2, 0xEC, kind, 32, 0)
    table = pack(f"<HH{len(offsets)}H", len(items), 0, *offsets)
    return align(header + b"".join(items), 2) + table


def mail_properties(values: dict[int, int | bytes]) -> bytes:
    """Returns the properties of an object of a mailbox, by tag: identifier, then type."""
    records, items = b"", []
    for tag, value in values.items():
        if isinstance(value, bytes):
            items.append(value)
            value = 32 * (len(items) + 2)
        records += pack("<HHI", tag >> 16, tag & 0xFFFF, value)
    # Signature, sizes of the identifiers and of the values, depth of the tree, its records
    return heap(0xBC, pack("<4BI", 0xB5, 2, 6, 0, 64), records, *items)


def mail_table(tags: str, rows: dict[int, dict[int, int | bytes]]) -> bytes:
    """Returns a table of a mailbox, with a column for each tag and a row for each identifier."""

    def size(tag: int) -> int:
        return {0x0B: 1, 0x14: 8, 0x40: 8}.get(tag & 0xFFFF, 4)

    # Identifier and version of the row, then the columns of 8, 4 and 1 byte
    others = sorted((int(tag, 16) for tag in tags.split()), key=lambda tag: (-size(tag), tag))
    order = [0x67F20003, 0x67F30003, *others]
    width = sum(map(size, order))
    aligned, bitmap = width - sum(size(tag) == 1 for tag in order), -(-len(order) // 8)
    columns, position = [], 0
    for rank, tag in enumerate(order):
        columns.append((tag, position, size(tag), rank))
        position += size(tag)
    index, matrix, items = b"", b"", []
    for rank, (identifier, values) in enumerate(rows.items()):
        index += pack("<II", identifier, rank)
        row = values | {0x67F20003: identifier, 0x67F30003: 0}
        for tag in order:
            value = row.get(tag, 0)
            if isinstance(value, bytes):
                items.append(value)
                value = 32 * (len(items) + 4)
            matrix += value.to_bytes(size(tag), "little")
        present = "".join("01"[tag in row] for tag in order)
        matrix += int(present.ljust(8 * bitmap, "0"), 2).to_bytes(bitmap)
    # Signature, columns, ends of those of 4, 2 and 1 byte and of the bitmap, index, rows, unused
    header = pack("<BB4H", 0x7C, len(order), aligned, aligned, width, width + bitmap)
    header += pack("<III", 64, 128 * bool(rows), 0)
    header += b"".join(pack("<IHBB", *column) for column in sorted(columns))
    # Signature, sizes of the identifiers and of the ranks, depth of the tree, its records
    tree = pack("<4BI", 0xB5, 4, 4, 0, 96 * bool(rows))
    return heap(0x7C, header, tree, *([index, matrix] if rows else []), *items)


@fixture(
    "other/personal_storage_table.pst",
    opens=python(
        "import pypff; file = pypff.file(); file.open(path); root = file.get_root_folder();"
        "mailbox = root.get_sub_folder(0);"
        "print(mailbox.name, [folder.name for folder in mailbox.sub_folders])",
        "libpff-python",
        output="Top of Personal Folders ['Deleted Items']",
    ),
)
def personal_storage_table() -> bytes:
    """A mailbox with its mandatory folders, but without mail.

    The format reserves the first 17 KB. Outlook would also add free space, up to 265 KB.
    """
    root, spam, mailbox, search, deleted = 0x122, 0x2223, 0x8022, 0x8042, 0x8062
    # Name, parent and children of the folders
    folders = {
        root: ("", root, [mailbox, search, spam]),
        spam: ("SPAM Search Folder 2", root, []),
        mailbox: ("Top of Personal Folders", root, [deleted]),
        search: ("Search Root", root, []),
        deleted: ("Deleted Items", mailbox, []),
    }

    def details(identifier: int) -> dict[int, int | bytes]:
        """Returns the name of a folder, its items, those that are unread and its children."""
        name, _, children = folders[identifier]
        counts = {0x36020003: len(children), 0x36030003: 0, 0x360A000B: bool(children)}
        return {0x3001001F: name.encode("utf-16-le") or 0} | counts

    # Tables of folders, mails, hidden items, results of a search, attached files and recipients
    tables = {
        0x60D: "0E300003 0E330014 0E340102 0E380003 3001001F 36020003 36030003 360A000B 36130102"
        " 66350003 66360003",
        0x60E: "00170003 001A001F 00360003 0037001F 00390040 0042001F 0057000B 0058000B 0070001F"
        " 00710102 0E03001F 0E04001F 0E060040 0E070003 0E080003 0E170003 0E300003 0E330014"
        " 0E340102 0E380003 0E3C0102 0E3D0102 10970003 30080040 65C60003",
        0x60F: "001A001F 0E070003 0E170003 3001001F 6800001F 6803000B 68051003 70030003 70040102"
        " 70050102 7006001F 70070003",
        0x610: "00170003 001A001F 00360003 0037001F 0042001F 0057000B 0E03001F 0E04001F 0E05001F"
        " 0E060040 0E070003 0E080003 0E170003 0E2A000B 30080040 67F10003",
        0x671: "0E200003 3704001F 37050003 370B0003",
        0x692: "0C150003 0E0F000B 0FF90102 0FFE0003 0FFF0102 3001001F 3002001F 3003001F 300B0102"
        " 39000003 39FF001F 3A40000B",
    }

    def checksum(data: bytes) -> int:
        return ~zlib.crc32(data, 0xFFFFFFFF) & 0xFFFFFFFF

    # A real file draws its identifier at random
    key, text = hashlib.md5(b"mailbox").digest(), "Fixture".encode("utf-16-le")
    links = {0x35E00102: mailbox, 0x35E30102: deleted, 0x35E70102: search}
    store = {0x0FF90102: key, 0x3001001F: text}
    store |= {tag: zeros(4) + key + pack("<I", folder) for tag, folder in links.items()}
    # Names of the custom properties: number of buckets, sets, entries and texts, then the bucket
    # of the only one, which has a text for name and belongs to the first set (3)
    kind = 3 << 1 | 1
    names = {0x10003: 251, 0x20102: key, 0x30102: pack("<IHH", 0, kind, 0)}
    names[0x40102] = align(pack("<I", len(text)) + text, 4)
    bucket = 0x1000 + (checksum(text) ^ kind) % 251
    names[bucket << 16 | 0x102] = pack("<IHH", checksum(text), kind, 0)
    # Settings, names, queues of the searches
    nodes = {0x21: (mail_properties(store), 0), 0x61: (mail_properties(names), 0)}
    nodes |= {0x1E1: (b"", 0), 0x201: (b"", 0)}
    nodes |= {identifier: (mail_table(tags, {}), 0) for identifier, tags in tables.items()}
    for identifier, (_, parent, children) in folders.items():
        nodes[identifier] = mail_properties(details(identifier)), parent
        if identifier != spam:
            rows = {child: details(child) for child in children}
            nodes[identifier + 11] = mail_table(tables[0x60D], rows), 0
            nodes[identifier + 12], nodes[identifier + 13] = nodes[0x60E], nodes[0x60F]

    def signature(position: int, number: int) -> int:
        mixed = position ^ number
        return (mixed >> 16 ^ mixed) & 0xFFFF

    def page(kind: int, data: bytes, position: int, number: int = 0) -> bytes:
        """Returns a page, whose number is its position in the maps of the free space."""
        sign = signature(position, number) if number else 0
        return data + pack("<BBHIQ", kind, kind, sign, checksum(data), number or position)

    def tree(kind: int, level: int, entries: list[bytes], number: int) -> bytes:
        """Returns a page of a tree, whose number gives the position."""
        size = len(entries[0])
        data = b"".join(entries).ljust(488, b"\0")
        # Entries, room for them, size of each one, level, padding
        data += pack("<BBBBI", len(entries), 488 // size, size, level, 0)
        return page(kind, data, 0x4600 + 512 * number, number)

    # Blocks that hold the nodes, which share those with the same content
    contents = [data for data, _ in nodes.values() if data]
    numbers, blocks, body = {b"": 0}, [], b""
    for data in dict.fromkeys(contents):
        number, position = 4 * len(numbers), 0x5000 + len(body)
        numbers[data] = number
        # Number, position, size, references
        blocks.append(pack("<QQHHI", number, position, len(data), contents.count(data) + 1, 0))
        trailer = (len(data), signature(position, number), checksum(data), number)
        body += data + zeros(-(len(data) + 16) % 64) + pack("<HHIQ", *trailer)
    # Identifier, data, no other node, parent
    entries = [
        pack("<QQQII", identifier, numbers[data], 0, parent, 0)
        for identifier, (data, parent) in sorted(nodes.items())
    ]
    leaves = [entries[:15], entries[15:]]
    pages = tree(0x80, 0, blocks, 1)
    pages += b"".join(tree(0x81, 0, leaf, number) for number, leaf in enumerate(leaves, 2))
    # First identifier, number and position of the pages
    pages += tree(
        0x81,
        1,
        [leaf[0][:8] + pack("<QQ", at, 0x4600 + 512 * at) for at, leaf in enumerate(leaves, 2)],
        4,
    )
    size = 0x5000 + len(body)
    used = (size - 0x4400) // 64
    # Space by blocks of 64 bytes, then an obsolete map
    bits = ((1 << used) - 1 << 3968 - used).to_bytes(496)
    maps = page(0x84, bits, 0x4400) + page(0x83, b"\xff" * 496, 0x4600)

    # Signature of the program, versions, platforms, reserved, next page, number of changes
    header = b"SM" + pack("<HHBBIIQQI", 23, 19, 1, 1, 0, 0, 0, 5, 1)
    # Last identifier of each type: folders, folders of results, mails and hidden items
    last = {2: deleted >> 5, 3: 0x4000, 4: 0x10000, 8: 0x8000}
    header += b"".join(pack("<I", last.get(kind, 0x400)) for kind in range(32))
    # Size of the file, last map, free space, trees of the nodes and of the blocks, valid maps
    header += pack("<QIQQQQ", 0, 0, size, 0x4400, 64 * (3968 - used), 0)
    header += pack("<QQQQII", 4, 0x4E00, 1, 0x4800, 2, 0) + b"\xff" * 256
    # Sentinel, no encryption, next block
    header += pack("<BBHQ", 0x80, 0, 0, 4 * len(numbers))
    header = b"!BDN" + pack("<I", checksum(header[:471])) + header + pack("<I", checksum(header))
    return header.ljust(0x4400, b"\0") + maps + pages + body


@fixture(
    "other/outlook_item.msg",
    opens=python(
        "import extract_msg; mail = extract_msg.openMsg(path);"
        "print(mail.subject, mail.sender, mail.to, int(mail.date.timestamp()), mail.body)",
        "extract-msg",
        output=f"Fixture Alice Bob <bob@example.org> {DATE} Hello",
    ),
)
def outlook_item() -> bytes:
    """A mail with a recipient."""

    def item(header: bytes, properties: dict[int, int | str]) -> Storage:
        """Returns an object from its properties, by tag: identifier, then type."""
        streams: Storage = {}
        for tag, value in properties.items():
            if isinstance(value, str):
                data = value.encode("utf-16-le")
                streams[f"__substg1.0_{tag:08X}"] = data
                # The size counts a final null character, which is not stored
                value = len(data) + 2
            # Tag, flags (readable and writable), value or its size
            header += pack("<IIQ", tag, 2 | 4, value)
        return streams | {"__properties_version1.0": header}

    # Class, subject, date, then name, type of address and address of the sender
    mail = {0x001A001F: "IPM.Note", 0x0037001F: "Fixture", 0x00390040: WINDOWS_DATE}
    mail |= {0x0C1A001F: "Alice", 0x0C1E001F: "SMTP", 0x0C1F001F: "alice@example.org"}
    # Flags (read), body, encoding of the texts (Unicode)
    mail |= {0x0E070003: 1, 0x1000001F: "Hello", 0x340D0003: 0x40000}
    # Type (main recipient), rank, then name, type of address and address
    recipient = {0x0C150003: 1, 0x30000003: 0}
    recipient |= {0x3001001F: "Bob", 0x3002001F: "SMTP", 0x3003001F: "bob@example.org"}
    # Next recipient, next attached file, numbers of both
    content = item(pack("<8x4I8x", 1, 0, 1, 0), mail)
    content["__recip_version1.0_#00000000"] = item(zeros(8), recipient)
    # Sets, entries and texts of the custom properties (none)
    content["__nameid_version1.0"] = {f"__substg1.0_000{part}0102": b"" for part in (2, 3, 4)}
    return compound_file(content, "00020d0b-0000-0000-c000-000000000046")
