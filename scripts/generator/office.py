"""Structures that the documents of office suites share."""

import plistlib

from containers import (
    CREATOR,
    XML,
    Storage,
    compound_file,
    guid,
    pack,
    varint,
    zeros,
    zip_file,
)


def record(kind: int, data: bytes = b"") -> bytes:
    """Returns a record of the Binary Interchange File Format."""
    return pack("<HH", kind, len(data)) + data


def works(kind: int, *contents: bytes, windows: bool = True) -> bytes:
    """Returns a document of Works 2 to 4, whose records extend the ones of Lotus 1-2-3."""
    # Version of Lotus 1-2-3, which a database does not have
    start = record(kind, pack("<H", 0 if kind >> 8 else 0x404))
    # Version of Works, first and last cells
    start += record(0x5405, pack("<H", 0x57A9 if windows else 0xDA1)) + record(6, zeros(8))
    if windows:
        # Attributes of the font, name, type, size in half points
        start += record(0x5456, zeros(2) + b"Arial".ljust(32, b"\0") + pack("<HH", 0x20, 20))
        # Format of the style (general), alignment, flags, font, flags, borders
        start += record(0x545A, pack("<BBHHHH", 5, 0, 0, 0, 0x2000, 0))
    return start + b"".join(contents) + record(1)


def node(name: str, identifier: str, *content: str, names: str = "", **attributes: str) -> str:
    """Returns an element of the Uniform Office Format.

    The standard gives each element an identifier, and lists the names of its attributes.
    """
    lists = f' uof:attrList="{names}"' if names else ""
    prefix = name.split(":")[0]
    values = "".join(f' {prefix}:{key}="{value}"' for key, value in attributes.items())
    return f'<{name} uof:locID="{identifier}"{lists}{values}>{"".join(content)}</{name}>'


def uniform_office(kind: str, *content: str) -> bytes:
    """Returns a Uniform Office Format 1 document, whose elements have Chinese names."""
    names = "http://schemas.uof.org/cn/2003"
    root = (
        f'{XML}<uof:UOF xmlns:uof="{names}/uof" xmlns:图="{names}/graph"'
        f' xmlns:字="{names}/uof-wordproc" xmlns:表="{names}/uof-spreadsheet"'
        f' xmlns:演="{names}/uof-slideshow" uof:language="cn" uof:version="1.0"'
        f' uof:locID="u0000" uof:mimetype="vnd.uof.{kind}">'
    )
    metadata = node("uof:元数据", "u0001", node("uof:标题", "u0002", "Fixture"))
    return f"{root}{metadata}{''.join(content)}</uof:UOF>".encode()


def open_office(media_type: str, kind: str, body: str) -> bytes:
    """Returns an OpenOffice.org 1 package, `kind` being the class of its document.

    The templates made here have the media type that LibreOffice and freedesktop.org list for them.
    Those of OpenOffice.org 1 had the type of a document, so nothing in them told them apart.
    """
    names = "http://openoffice.org/2000"
    content = (
        f'{XML}<office:document-content xmlns:office="{names}/office" xmlns:text="{names}/text"'
        f' xmlns:table="{names}/table" xmlns:draw="{names}/drawing"'
        f' xmlns:svg="http://www.w3.org/2000/svg" office:class="{kind}" office:version="1.0">'
        f"<office:body>{body}</office:body></office:document-content>"
    )
    manifest = (
        f'{XML}<manifest:manifest xmlns:manifest="http://openoffice.org/2001/manifest">'
        f'<manifest:file-entry manifest:media-type="{media_type}" manifest:full-path="/"/>'
        '<manifest:file-entry manifest:media-type="text/xml" manifest:full-path="content.xml"/>'
        "</manifest:manifest>"
    )
    return zip_file(
        {
            "mimetype": media_type,
            "content.xml": content,
            "META-INF/manifest.xml": manifest,
        }
    )


def flat_open_document(kind: str, body: str, namespaces: str = "") -> bytes:
    """Returns an OpenDocument document in one XML file, with a body such as `<office:text>…`."""
    names = "urn:oasis:names:tc:opendocument:xmlns"
    return (
        f'{XML}<office:document xmlns:office="{names}:office:1.0"'
        f' xmlns:text="{names}:text:1.0" xmlns:table="{names}:table:1.0"'
        f' xmlns:draw="{names}:drawing:1.0"{namespaces} office:version="1.3"'
        f' office:mimetype="application/vnd.oasis.opendocument.{kind}">'
        f"<office:body>{body}</office:body></office:document>"
    ).encode()


def star_office(kind: str, program: str, class_id: str, streams: Storage) -> bytes:
    """Returns a StarOffice 5 document, with the name that its format has in the clipboard."""
    names = b"".join(pack("<I", len(name) + 1) + name.encode() + b"\0" for name in (kind, program))
    # Marker, version, marker, class, names, no program
    description = pack("<III", 0xFFFE0001, 0xA03, 0xFFFFFFFF) + guid(class_id) + names + zeros(4)
    return compound_file({"\1CompObj": description, **streams}, class_id)


def star_drawing() -> bytes:
    """Returns the drawing that StarDraw 5 and StarImpress 5 share.

    It has a page with a text, the handout, the notes and the master page of each of them.
    """

    def block(*content: bytes) -> bytes:
        """Returns content after its size, which includes these 4 bytes."""
        data = b"".join(content)
        return pack("<I", len(data) + 4) + data

    def section(kind: bytes, *content: bytes) -> bytes:
        """Returns a section of the drawing: identifier, version, size with this header."""
        data = b"".join(content)
        return b"Dr" + kind + pack("<HI", 14, len(data) + 10) + data

    def name(value: str) -> bytes:
        return pack("<H", len(value)) + value.encode()

    def page(kind: bytes, number: int, width: int, height: int, *shapes: bytes) -> bytes:
        """Returns a page, whose number is also the one of its master."""
        # Master page and visible layers
        master = section(b"ML", pack("<H", 1), section(b"MD", pack("<H", number) + b"\xff" * 32))
        # Size, margins, unused field
        size = block(pack("<6iH", width, height, 0, 0, 0, 0, 0))
        content = [b"JoeM", size, b"" if kind == b"MP" else master, *shapes, b"DrXX"]
        # Name, markers, version, no control
        controls = name("") + pack("<IIH", 0x11051967, 0x19670511, 1) + block(zeros(4))
        # Version, flags, no layout, speed and effect of the transition, manual change, duration
        slide = pack("<H3BHIIBI", 7, 1, 1, 1, 20, 1, 0, 1, 1)
        # Sound, exclusion, name of the layout, no placeholder
        slide += zeros(2) + name("Fixture~LT~Outline") + zeros(4)
        # Kind (slide, notes or handout), calls, character set, names of the sound, of the file and
        # of its page, paper source, orientation, change
        slide += pack("<HI7H", (number - 1) % 3, 0, 1, 0, 0, 0, 0xFFFF, width > height, 0)
        return section(
            kind, block(zeros(2)), block(*content), block(controls), block(zeros(8)), block(slide)
        )

    # Position in hundredths of a millimeter
    place = pack("<4i", 1000, 1000, 9000, 3000)
    # Version, no attribute, character set, number of paragraphs, text, style and attributes, unit
    text = pack("<HBHH", 501, 0, 1, 1) + name("Hello") + name("") + zeros(6) + b"\xff\xff"
    # Number of paragraphs, version, type and size of the text, depth, flag
    text = pack("<IIHI", 1, 0x42345678, 0x31, len(text)) + text + zeros(3)
    shape = [
        # Position, layer, anchor, flags
        block(place, zeros(18)),
        # No attribute, no style
        block(b"\xf0\xff" * 6, zeros(2)),
        # Type (text), position, rotation and slant, text
        block(b"\x10", place, zeros(8), b"\1", block(text), b"\0"),
        # Nothing more for a rectangle
        block(),
    ]
    size = 16 + sum(len(part) for part in shape)
    shape = [b"DrOb", pack("<HI", 14, size), b"SVDr", pack("<H", 16), *shape]

    # Dates and character set of the creation, of the last change and of the last access, print
    information = block(pack("<IIB3x", 20260101, 0, 1) * 3 + zeros(8))
    # Statistics, compression and byte order, scale and unit, names of the six tables
    settings = [block(), block(pack("<HH", 0, 0xFFFF)), pack("<iiHHH", 1, 1, 0, 0, 0), zeros(12)]
    # Scale and unit of the interface, size of the text, tabulation, no preview
    settings.append(pack("<iiHiiH", 1, 1, 2, 847, 1250, 0xFFFF))
    names = ["LAYOUT", "BCKGRND", "BCKGRNDOBJ", "CONTROLS", "MEASURELINES"]
    layers = [
        section(b"Ly", bytes([index]), name(f"LAYER_{layer}"), zeros(2))
        for index, layer in enumerate(names)
    ]
    sizes = [(0, 21000, 29700), (1, 28000, 21000), (2, 21000, 29700)]
    pages = [page(b"MP", *size) for size in sizes]
    pages += [page(b"Pg", *size, *(shape if size[0] == 1 else [])) for size in sizes]
    model = section(
        b"Md",
        block(b"JoeM", block(information, *settings), *layers, *pages, b"DrXX"),
        # Design of the controls
        block(zeros(2)),
    )
    # Version, flags of the show, first slide
    show = block(pack("<H6BH", 0, 1, 1, 0, 0, 1, 0, 1))
    return model + show


def atom(kind: int, data: bytes = b"", instance: int = 0, version: int = 0) -> bytes:
    """Returns a record of PowerPoint or of its drawings."""
    return pack("<HHI", instance << 4 | version, kind, len(data)) + data


def container(kind: int, *records: bytes, instance: int = 0) -> bytes:
    """Returns a record that holds other records."""
    return atom(kind, b"".join(records), instance, 15)


def iwork_xml(name: str, root: str, body: str) -> bytes:
    """Returns a document of iWork '09: the name of its XML file, its root and its content."""
    names = "http://developer.apple.com/namespaces"
    prefix = root.split(":")[0]
    schema = "keynote2" if prefix == "key" else prefix
    content = (
        f'<?xml version="1.0"?>\n<{root} xmlns:sfa="{names}/sfa" xmlns:sf="{names}/sf"'
        f' xmlns:{prefix}="{names}/{schema}" {prefix}:version="92008102400">{body}</{root}>'
    )
    history = plistlib.dumps([CREATOR])
    return zip_file({name: content, "buildVersionHistory.plist": history}, deflated=[name])


def protobuf(*fields: tuple[int, int | float | str | bytes]) -> bytes:
    """Returns a message of Protocol Buffers: the number and the value of its fields."""
    message = b""
    for number, value in fields:
        if isinstance(value, int):
            message += varint(number << 3) + varint(value)
        elif isinstance(value, float):
            message += varint(number << 3 | 5) + pack("<f", value)
        else:
            data = value.encode() if isinstance(value, str) else value
            message += varint(number << 3 | 2) + varint(len(data)) + data
    return message


def reference(number: int) -> bytes:
    """Returns the message that refers to an object of an iWork 2013 document."""
    return protobuf((1, number))


def iwork_text(number: int, kind: int, text: str, *others: tuple[int, bytes]) -> tuple:
    """Returns the object of a text of an iWork 2013 document, whose paragraph has the style 4."""
    # Place of the first character, style
    style = protobuf((1, protobuf((1, 0), (2, reference(4)))))
    # Kind, stylesheet, text, styles of the paragraphs, part of the document
    fields = [(1, kind), (2, reference(3)), (3, text), (5, style), (10, 1)]
    return number, 2001, protobuf(*fields, *others)


def iwork_archive(*objects: tuple[int, int, bytes]) -> bytes:
    """Returns a component of an iWork 2013 document: number, type and message of its objects."""
    data = b""
    for number, kind, message in objects:
        # Type, version and size of the message
        details = protobuf((1, kind), (2, b"\1\0\5"), (3, len(message)))
        header = protobuf((1, number), (2, details))
        data += varint(len(header)) + header + message
    # Snappy: size, then one run of literal bytes, whose size less one fits in its tag or follows it
    size = len(data) - 1
    more = size.to_bytes((size.bit_length() + 7) // 8, "little") if size > 59 else b""
    tag = 59 + len(more) if more else size
    block = varint(len(data)) + bytes([tag << 2]) + more + data
    # Type of the chunk (compressed), size on three bytes
    return pack("<I", len(block) << 8) + block


def iwork(
    styles: dict[int, int],
    *components: tuple[str, list[int], list[tuple[int, int, bytes]]],
    nested: bool = False,
) -> bytes:
    """Returns a document of iWork 2013: the name, the links and the objects of its components.

    The first versions put the components in another archive, when they are `nested`.

    A component has the number of its first object, and lists the other components that it uses.
    The object 1 is the document, 2 describes the package, and 3 is the stylesheet, which every
    component uses and whose styles, given by their number and type, set no property.
    """
    style = protobuf((1, protobuf((5, reference(3)))))
    sheet = (3, 401, protobuf(*((1, reference(number)) for number in styles)))
    definitions = [sheet, *((number, kind, style) for number, kind in styles.items())]
    version = b"\1\2\0"
    package = []
    entries: dict[str, bytes | str] = {}
    for name, links, objects in (*components, ("DocumentStylesheet", [], definitions)):
        entries[f"Index/{name}.iwa"] = iwork_archive(*objects)
        # Component, and its object when it is not the first one
        used = [reference(link) for link in links]
        if objects is not definitions:
            used += [reference(3), *(protobuf((1, 3), (2, number)) for number in styles)]
        # Number, name, versions of the format, objects of other components
        fields = [(1, objects[0][0]), (2, name), (4, version), (5, version)]
        package.append(protobuf(*fields, *((6, link) for link in used)))
    last = max(number for _, _, objects in components for number, _, _ in objects)
    metadata = [(1, last), *((3, component) for component in package), (5, version), (6, version)]
    entries["Index/Metadata.iwa"] = iwork_archive((2, 11006, protobuf(*metadata)))
    identifier = "00000000-0000-4000-8000-000000000001"
    properties = {"documentUUID": identifier, "fileFormatVersion": "1.5.0", "isMultiPage": True}
    if nested:
        entries = {"Index.zip": zip_file(entries)}
    entries["Metadata/DocumentIdentifier"] = identifier
    entries["Metadata/Properties.plist"] = plistlib.dumps(properties, fmt=plistlib.FMT_BINARY)
    entries["Metadata/BuildVersionHistory.plist"] = plistlib.dumps([CREATOR])
    return zip_file(entries)
