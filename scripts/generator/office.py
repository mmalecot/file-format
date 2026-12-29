"""Structures that the documents of office suites share."""

from containers import XML, Storage, compound_file, guid, pack, zeros, zip_file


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
