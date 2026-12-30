"""Presentations."""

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
    star_drawing,
    star_office,
    uniform_office,
)
from readers import command, libreoffice, python
from registry import Reader, fixture

presented = libreoffice("Hello", "pdf")


def drawing(number: int, *shapes: tuple[int, bytes]) -> bytes:
    """Returns a drawing, with the type and the content of its shapes."""
    # Shapes are numbered by clusters of 1,024
    first = number << 10

    def shape(index: int, kind: int, flags: int, *content: bytes) -> bytes:
        properties = atom(0xF00A, pack("<II", first + index, flags), kind, 2)
        return container(0xF004, *content[:-1], properties, content[-1])

    # Group of all the shapes, with its own coordinates
    group = shape(0, 0, 5, atom(0xF009, zeros(16), version=1), b"")
    children = [shape(index, kind, 0xA00, data) for index, (kind, data) in enumerate(shapes, 1)]
    # The background is filled with the first color of the scheme
    last = len(shapes) + 1
    color = atom(0xF00B, pack("<HI", 0x181, 0x08000000), 1, 3)
    background = shape(last, 1, 0xC00, color)
    # Number of shapes and last one
    summary = atom(0xF008, pack("<II", last + 1, first + last), number)
    return container(
        0x40C, container(0xF002, summary, container(0xF003, group, *children), background)
    )


@fixture("presentation/microsoft_powerpoint_presentation.ppt", opens=presented)
def microsoft_powerpoint_presentation() -> bytes:
    """A slide with a text, and its master slide."""
    white, gray, black = 0xFFFFFF, 0x808080, 0
    # Background, text, shadow, title, fill, accent, link, followed link
    colors = pack("<8I", white, black, gray, black, gray, gray, black, gray)
    scheme = atom(0x7F0, colors, 1)
    # Styles of a kind of text: number of levels, then the properties that the first one sets (none)
    styles = [atom(0xFA3, pack("<HII", 1, 0, 0), kind) for kind in (0, 1, 2, 4)]

    def anchor(top: int, left: int, right: int, bottom: int) -> bytes:
        return atom(0xF010, pack("<4h", top, left, right, bottom))

    def placeholder(position: int, kind: int) -> tuple[int, bytes]:
        """Returns a placeholder of the master slide, with its position and its type."""
        properties = atom(0xF00B, instance=0, version=3)
        data = container(0xF011, atom(0xBC3, pack("<IBBH", position, kind, 0, 0)))
        return 1, properties + anchor(position * 700, 100, 5000, position * 700 + 600) + data

    # Title, body, date, footer and number of the slide
    kinds = [1, 2, 7, 9, 8]
    # Layout, placeholders, master slide (none), notes (none), what follows the master slide
    layout = atom(0x3EF, pack("<I8sIIHH", 1, bytes(kinds), 0, 0, 0, 0), version=2)
    shapes = [placeholder(position, kind) for position, kind in enumerate(kinds)]
    master = container(0x3F8, layout, *styles[:3], drawing(1, *shapes), scheme)

    # Type of the text (other), characters
    text = container(0xF00D, atom(0xF9F, pack("<I", 4)), atom(0xFA8, b"Hello"))
    box = atom(0xF00B, instance=0, version=3) + anchor(500, 500, 3000, 1500) + text
    layout = atom(0x3EF, pack("<I8sIIHH", 16, b"", 1 << 31, 0, 7, 0), version=2)
    slide = container(0x3EE, layout, drawing(2, (202, box)), scheme)

    # Sizes of the slides and of the notes, zoom, notes and handouts (none), first number, flags
    settings = atom(0x3E9, pack("<8IHHI", 5760, 4320, 4320, 5760, 1, 1, 0, 0, 1, 0, 0), version=1)
    # Name, character set, flags, technology (TrueType), family
    font = atom(0xFB7, "Arial".encode("utf-16-le").ljust(64, b"\0") + b"\0\0\4\x22")
    # The language of the text is not set
    texts = container(0x3F2, container(0x7D5, font), atom(0xFA9, zeros(4)), styles[3])
    # Last shape, clusters plus 1, shapes, drawings, then the drawing and the size of each cluster
    clusters = atom(0xF006, pack("<8I", 0x802, 3, 10, 2, 1, 7, 2, 3))
    # Colors of the menus: fill, line, shadow and depth
    menus = atom(0xF11E, pack("<4I", 0x08000004, 0x08000001, 0x08000002, 0x100000F7), 4)
    drawings = container(0x40B, container(0xF000, clusters, atom(0xF00B, version=3), menus))
    # Persistent object, flags (more than text), number of texts, identifier
    masters = container(0xFF0, atom(0x3F3, pack("<5I", 2, 4, 0, 1 << 31, 0)), instance=1)
    slides = container(0xFF0, atom(0x3F3, pack("<5I", 3, 4, 0, 256, 0)))
    document = container(
        0x3E8, settings, texts, drawings, masters, container(0x7D0), slides, atom(0x3EA)
    )

    # First persistent object and their number, then their offsets
    offsets = [0, len(document), len(document + master)]
    objects = document + master + slide
    directory = atom(0x1772, pack("<4I", 3 << 20 | 1, *offsets))
    # Last slide, version, previous edit (none), directory, document, last object, view (slide)
    edit = pack("<IHBBIIIIHH", 256, 0, 0, 3, 0, len(objects), 1, 3, 1, 0)
    name = "Fixture"
    # Size, token (not encrypted), last edit, size of the name, versions, name, release
    user = pack("<IIIHHBBH", 20, 0xE391C05F, len(objects + directory), len(name), 0x3F4, 3, 0, 0)
    user += name.encode() + pack("<I", 8) + name.encode("utf-16-le")
    return compound_file(
        {
            "Current User": atom(0xFF6, user),
            "PowerPoint Document": objects + directory + atom(0xFF5, edit),
        },
        "64818d10-4f9b-11cf-86ea-00aa00b929e8",
    )


@fixture("presentation/office_open_xml_presentation.pptx", opens=presented)
def office_open_xml_presentation() -> bytes:
    """A slide with a text, and the layout, the master slide and the theme that it needs.

    These parts and their relationships take more than 4,096 bytes.
    """
    drawing_ml, main = f"{OPEN_XML}/drawingml/2006/main", f"{OPEN_XML}/presentationml/2006/main"
    names = (
        f'xmlns:a="{drawing_ml}" xmlns:p="{main}"'
        f' xmlns:r="{OPEN_XML}/officeDocument/2006/relationships"'
    )

    def sheet(name: str, shapes: str = "", others: str = "") -> str:
        """Returns a slide, a layout or a master slide."""
        group = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        tree = f"<p:cSld><p:spTree>{group}<p:grpSpPr/>{shapes}</p:spTree></p:cSld>"
        return f"{XML}<p:{name} {names}>{tree}{others}</p:{name}>"

    shape = (
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Text"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>'
        '<a:xfrm><a:off x="0" y="0"/><a:ext cx="3000000" cy="900000"/></a:xfrm>'
        '<a:prstGeom prst="rect"/></p:spPr>'
        "<p:txBody><a:bodyPr/><a:p><a:r><a:t>Hello</a:t></a:r></a:p></p:txBody></p:sp>"
    )
    accents = [*(f"accent{index}" for index in range(1, 7)), "hlink", "folHlink"]
    colors = {"dk1": "000000", "lt1": "FFFFFF", "dk2": "000000", "lt2": "FFFFFF"}
    colors |= dict.fromkeys(accents, "808080")
    palette = "".join(
        f'<a:{name}><a:srgbClr val="{color}"/></a:{name}>' for name, color in colors.items()
    )
    fonts = "".join(
        f'<a:{name}><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:{name}>'
        for name in ("majorFont", "minorFont")
    )
    fills = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>' * 3
    effects = "<a:effectStyle><a:effectLst/></a:effectStyle>" * 3
    theme = (
        f'{XML}<a:theme xmlns:a="{drawing_ml}"><a:themeElements>'
        f'<a:clrScheme name="Fixture">{palette}</a:clrScheme>'
        f'<a:fontScheme name="Fixture">{fonts}</a:fontScheme>'
        f"<a:fmtScheme><a:fillStyleLst>{fills}</a:fillStyleLst>"
        f"<a:lnStyleLst>{'<a:ln/>' * 3}</a:lnStyleLst>"
        f"<a:effectStyleLst>{effects}</a:effectStyleLst>"
        f"<a:bgFillStyleLst>{fills}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>"
    )
    roles = [("bg1", "lt1"), ("tx1", "dk1"), ("bg2", "lt2"), ("tx2", "dk2")]
    roles += [(accent, accent) for accent in accents]
    mapping = "".join(f' {role}="{color}"' for role, color in roles)
    layouts = '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="r1"/></p:sldLayoutIdLst>'
    presentation = (
        f"{XML}<p:presentation {names}>"
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="r1"/></p:sldMasterIdLst>'
        '<p:sldIdLst><p:sldId id="256" r:id="r2"/></p:sldIdLst>'
        '<p:sldSz cx="9144000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/>'
        "</p:presentation>"
    )
    kind = "application/vnd.openxmlformats-officedocument"
    layout, master = "slideLayouts/slideLayout1.xml", "slideMasters/slideMaster1.xml"
    links = {
        "_rels/.rels": {"ppt/presentation.xml": "officeDocument"},
        "ppt/_rels/presentation.xml.rels": {master: "slideMaster", "slides/slide1.xml": "slide"},
        "ppt/slides/_rels/slide1.xml.rels": {f"../{layout}": "slideLayout"},
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": {f"../{master}": "slideMaster"},
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": {
            f"../{layout}": "slideLayout",
            "../theme/theme1.xml": "theme",
        },
    }
    parts = {
        "ppt/presentation.xml": ("presentation.main", presentation),
        "ppt/slides/slide1.xml": ("slide", sheet("sld", shape)),
        f"ppt/{layout}": ("slideLayout", sheet("sldLayout")),
        f"ppt/{master}": ("slideMaster", sheet("sldMaster", "", f"<p:clrMap{mapping}/>{layouts}")),
    }
    return open_package(
        {name: (f"{kind}.presentationml.{part}+xml", data) for name, (part, data) in parts.items()}
        | {"ppt/theme/theme1.xml": (f"{kind}.theme+xml", theme)},
        {name: relationships(targets) for name, targets in links.items()},
    )


SVG = ' xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0"'

TEXT = "<draw:text-box><text:p>Hello</text:p></draw:text-box>"
FRAME = f'<draw:frame svg:width="9cm" svg:height="9cm">{TEXT}</draw:frame>'
PAGE = f'<draw:page draw:master-page-name="">{FRAME}</draw:page>'


def open_document_slide(suffix: str = "") -> bytes:
    """Returns an OpenDocument presentation of one slide with a text."""
    return open_document(
        f"application/vnd.oasis.opendocument.presentation{suffix}",
        f"<office:presentation>{PAGE}</office:presentation>",
        SVG,
    )


@fixture("presentation/opendocument_presentation.odp", opens=presented)
def opendocument_presentation() -> bytes:
    """A slide with a text."""
    return open_document_slide()


@fixture("presentation/opendocument_presentation_template.otp", opens=presented)
def opendocument_presentation_template() -> bytes:
    """A slide with a text."""
    return open_document_slide("-template")


@fixture("presentation/opendocument_presentation_flat_xml.fodp", opens=presented)
def opendocument_presentation_flat_xml() -> bytes:
    """A slide with a text."""
    body = f"<office:presentation>{PAGE}</office:presentation>"
    return flat_open_document("presentation", body, SVG)


@fixture("image/opendocument_graphics_flat_xml.fodg", opens=presented)
def opendocument_graphics_flat_xml() -> bytes:
    """A page with a text."""
    return flat_open_document("graphics", f"<office:drawing>{PAGE}</office:drawing>", SVG)


def open_office_slide(suffix: str = "") -> bytes:
    """Returns a slide with a text, `suffix` being the end of its media type."""
    text = "<text:p>Hello</text:p>"
    box = f'<draw:text-box svg:width="9cm" svg:height="9cm">{text}</draw:text-box>'
    page = f'<draw:page draw:master-page-name="">{box}</draw:page>'
    return open_office(f"application/vnd.sun.xml.impress{suffix}", "presentation", page)


@fixture("presentation/openoffice_org_xml_presentation.sxi", opens=presented)
def openoffice_org_xml_presentation() -> bytes:
    """A slide with a text."""
    return open_office_slide()


@fixture(
    "presentation/openoffice_org_xml_presentation_template.sti",
    unconfirmed="LibreOffice refuses the media type of a template, OpenOffice.org 1 wrote another",
)
def openoffice_org_xml_presentation_template() -> bytes:
    """A slide with a text."""
    return open_office_slide(".template")


@fixture("presentation/uniform_office_format_presentation.uop", opens=presented)
def uniform_office_format_presentation() -> bytes:
    """A slide with a text."""
    # Text, paragraph, text box, its class, shape
    text = node("字:句", "t0085", node("字:文本串", "t0109", "Hello", names="标识符"))
    paragraph = node("字:段落", "t0051", text, names="标识符")
    names = (
        "文本框 左边距 右边距 上边距 下边距 水平对齐 垂直对齐"
        " 文字排列方向 自动换行 大小适应文字 前一链接 后一链接"
    )
    box = node("图:文本内容", "g0002", paragraph, names=names, 文本框="true")
    kind = node("图:预定义图形", "g0005", node("图:类别", "g0006", "3"))
    names = "层次 标识符 组合列表 其他对象"
    shape = node("图:图形", "g0000", kind, box, names=names, 标识符="text", 层次="1")
    # Position of the shape, slide, master slide
    names = "x坐标 y坐标 宽度 高度 图形引用 随动方式 缩略图 占位符"
    place = {"x坐标": "1", "y坐标": "1", "宽度": "9", "高度": "9", "图形引用": "text"}
    anchor = node("uof:锚点", "u0064", names=names, **place)
    names = "名称 标识符 母版引用 配色方案引用 页面版式引用 显示 显示背景 显示背景对象"
    slide = node("演:幻灯片", "p0040", anchor, names=names, 标识符="slide", 母版引用="master")
    names = "标识符 名称 类型 页面设置引用 配色方案引用 页面版式引用 文本式样引用"
    master = node("演:母版", "p0036", names=names, 标识符="master", 类型="slide")
    slides = node("演:母版集", "p0035", master) + node("演:幻灯片集", "p0039", slide)
    rules = node("演:公用处理规则", "p0000", node("演:度量单位", "p0055", "cm"))
    body = node("uof:演示文稿", "u0048", rules, node("演:主体", "p0034", slides))
    return uniform_office("presentation", node("uof:对象集", "u0033", shape), body)


def synchronized(dtd: str) -> Reader:
    """Returns a reader that validates a presentation with a DTD of the W3C and finds its media."""
    code = f"""
import os, urllib.request
from lxml import etree
class Online(etree.Resolver):
    def resolve(self, url, identifier, context):
        return self.resolve_string(urllib.request.urlopen(url).read(), context, base_url=url)
parser = etree.XMLParser(load_dtd=True, no_network=False, resolve_entities=True)
parser.resolvers.add(Online())
root = etree.fromstring('<!DOCTYPE smil SYSTEM "https://www.w3.org/{dtd}"><smil/>', parser)
presentation = etree.parse(path)
print(root.getroottree().docinfo.externalDTD.validate(presentation))
os.chdir(os.path.dirname(path))
print(*map(os.path.exists, presentation.xpath("//@src")))
"""
    return python(code, "lxml", output="True\nTrue True\n")


def slides(attributes: str = "") -> str:
    """Returns a sequence of a text and an image, which last two seconds each."""
    return f"""\
<smil{attributes}>
  <body>
    <seq>
      <text src="../other/plain_text.txt" dur="2s"/>
      <img src="../image/portable_network_graphics.png" dur="2s"/>
    </seq>
  </body>
</smil>
"""


@fixture(
    "presentation/synchronized_multimedia_integration_language_1.smil",
    opens=synchronized("2008/SMIL30/SMIL30Language.dtd"),
)
def synchronized_multimedia_integration_language_3_0() -> bytes:
    """A sequence for SMIL 3.0, with an XML declaration."""
    names = ' xmlns="http://www.w3.org/ns/SMIL" version="3.0" baseProfile="Language"'
    return (XML + slides(names)).encode()


@fixture(
    "presentation/synchronized_multimedia_integration_language_2.smil",
    opens=synchronized("TR/1998/REC-smil-19980615/SMIL10.dtd"),
)
def synchronized_multimedia_integration_language_1_0() -> bytes:
    """The same sequence for SMIL 1.0, which has no namespace, without XML declaration."""
    return slides().encode()


@fixture("presentation/starimpress.sdd", opens=presented)
def starimpress() -> bytes:
    """A slide with a text, for StarImpress 5."""
    return star_office(
        "Presentation",
        "StarImpress 5.0",
        "565c7221-85bc-11d1-89d0-008029e4b0b1",
        {"StarDrawDocument3": star_drawing()},
    )


def wordperfect(product: int, kind: int, version: int, others: bytes = b"") -> bytes:
    """Returns the header that all the WordPerfect programs share, followed by optional fields."""
    # Offset of the content, product, type of file, version, key and index (none)
    fields = pack("<IBBHHH", 16 + len(others), product, kind, version, 0, 0)
    return b"\xffWPC" + fields + others


def perfect_presentation(version: int) -> bytes:
    """Returns a presentation of WordPerfect or Corel, with a slide of a rectangle and a text.

    Its layout is private, and known only from the analysis of real files. The version 3 replaced
    the text and the drawings of WordPerfect 5 by those of WordPerfect 6. The version 7 moved the
    whole to the stream of a compound file.
    """
    width, height, inch = 13200, 10200, 1200

    def table(start: int, entries: list[bytes]) -> bytes:
        """Returns the number of entries, the size of a row, then their offsets and sizes."""
        rows = pack("<HH", len(entries), 8)
        for entry in entries:
            rows += pack("<II", start, len(entry))
            start += len(entry)
        return rows

    def stream(kind: int, *entries: bytes, prefix: bytes = b"") -> bytes:
        start = 6 + 8 * len(entries) + len(prefix)
        return pack("<H", kind) + table(start, [*entries]) + prefix + b"".join(entries)

    # Both sizes, for the slides and for the printed pages: margins, height and width
    paper = pack("<7H", *[inch] * 4, 0, height, width).ljust(58, b"\0")
    page = pack("<H", 124) + zeros(8) + paper * 2 + pack("<H", 12) + zeros(12)
    # State of the slide: flags, master slide (none), type, then the number of its drawing
    state = pack("<IHH", 7, 0xFFFF, 1) + b"\x0b\2\0\0"
    if version == 2:
        # Function of WordPerfect 5: group, size, size of the previous state (none), state
        size = pack("<H", len(state) + 6)
        text = b"\xe0\0" + size + zeros(2) + state + size + b"\0\xe0Hello"
        texts = stream(0, text, prefix=wordperfect(1, 10, 2))
        # Records of WPG 1: version and size of the drawing, rectangle, end
        drawing = wordperfect(1, 22, 1) + b"\x0f\6" + pack("<HHH", 1, width, height)
        drawing += b"\7\x08" + pack("<4H", *[inch] * 4) + b"\x10\0"
    else:
        # Function of WordPerfect 6: group, size, flags, size of the state, end of the line
        size = pack("<H", len(state) + 12)
        text = b"\xe1\x1c" + size + b"\0" + pack("<HH", len(state) + 2, 0) + state
        text += size + b"\xe1Hello\xcc"
        # Index of the text: flags, number of entries (itself)
        texts = stream(0, text, prefix=wordperfect(1, 10, 2, pack("<HH10x", 2, 1)))
        # Records of WPG 2: class, type, extensions (none), size
        corners = [0, 0, width, height]
        records = {
            # Units per inch, precision, area shown and size of the drawing
            1: pack("<HHB8h", inch, inch, 0, *corners, *corners),
            # Flags (framed), corners and radius of the rectangle
            0x18: pack("<H6h", 1 << 15, inch, inch, 2 * inch, 2 * inch, 0, 0),
            2: b"",
        }
        drawing = wordperfect(1, 22, 2)
        drawing += b"".join(bytes([4, kind, 0, len(data)]) + data for kind, data in records.items())
    # Page, texts, master slides, unknown streams, drawings, whose first field is their type
    empty = [stream(kind) for kind in (2, 2, 2, 2, 2, 4)]
    masters = [stream(3, b""), stream(3, b""), stream(2, b"")]
    streams = [page, texts, *masters, *empty, stream(2, zeros(2) + drawing)]
    start = 16 if version == 2 else 26
    content = table(start + 4 + 8 * len(streams), streams) + b"".join(streams)
    if version == 2:
        return wordperfect(15, 10, 2) + content
    fields = pack("<IIH", 3, start + len(content), 0)
    return wordperfect(15, 15, 1 if version == 3 else 2, fields) + content


@fixture(
    "presentation/corel_presentations.shw",
    unconfirmed="its layout is private, and no free program reads this version",
)
def corel_presentations() -> bytes:
    """A slide with a rectangle and a text, for the version 3."""
    return perfect_presentation(3)


@fixture(
    "presentation/corel_presentations7.shw",
    unconfirmed="its layout is private, and no free program reads this version",
)
def corel_presentations7() -> bytes:
    """A slide with a rectangle and a text, for the version 7."""
    return compound_file(
        {"PerfectOffice_MAIN": perfect_presentation(7), "PerfectOffice_OBJECTS": {}},
        "402efe62-1999-101b-99ae-04021c007002",
    )


# The web application https://old-file-viewer.bobpritchett.com has no command, so `old-file-viewer`
# stands for a script that prints the text found by its parser
@fixture(
    "presentation/wordperfect_presentations.shw",
    opens=command("old-file-viewer", "{}", output="Hello"),
)
def wordperfect_presentations() -> bytes:
    """A slide with a rectangle and a text, for the version 2."""
    return perfect_presentation(2)


@fixture("presentation/apple_keynote_1.key", opens=command("key2text", "{}", output="Hello"))
def apple_keynote09() -> bytes:
    """A slide with a title, for Keynote '09."""
    size = 'sfa:w="1024" sfa:h="768"'

    def sheet(name: str, content: str) -> str:
        """Returns a stylesheet and the reference to the only style of slide."""
        style = '<key:style-ref sfa:IDREF="style"/>'
        return f'<key:stylesheet sfa:ID="{name}">{content}</key:stylesheet>{style}'

    def layer(kind: str, drawables: str = "") -> str:
        return (
            f'<sf:layer sfa:ID="{kind}"><sf:type><sf:string sfa:string="BG{kind}Layer"/></sf:type>'
            f"<sf:drawables>{drawables}</sf:drawables></sf:layer>"
        )

    def page(*layers: str) -> str:
        return f"<key:page><sf:layers>{''.join(layers)}</sf:layers></key:page>"

    geometry = (
        '<sf:geometry><sf:naturalSize sfa:w="800" sfa:h="200"/><sf:size sfa:w="800" sfa:h="200"/>'
        '<sf:position sfa:x="100" sfa:y="100"/></sf:geometry>'
    )
    styles = (
        '<key:slide-style sfa:ID="style"><sf:property-map/></key:slide-style>'
        '<sf:paragraphstyle sfa:ID="text"><sf:property-map/></sf:paragraphstyle>'
        '<sf:placeholder-style sfa:ID="place"><sf:property-map>'
        f"<sf:geometry>{geometry}</sf:geometry></sf:property-map></sf:placeholder-style>"
    )
    master = (
        '<key:master-slide sfa:ID="master" key:name="Fixture">'
        + sheet("inherited", '<sf:parent-ref sfa:IDREF="styles"/>')
        + f"{page(layer('MasterSlide'))}</key:master-slide>"
    )
    theme = (
        f'<key:theme key:name="Fixture"><key:size {size}/>'
        f'<key:stylesheet sfa:ID="styles"><sf:styles>{styles}</sf:styles></key:stylesheet>'
        f"<key:master-slides>{master}</key:master-slides></key:theme>"
    )
    title = (
        f'<key:title-placeholder sfa:ID="title">{geometry}'
        '<sf:style><sf:placeholder-style-ref sfa:IDREF="place"/></sf:style>'
        '<key:text><sf:text-storage sf:kind="textbox"><sf:stylesheet-ref sfa:IDREF="own"/>'
        '<sf:text-body><sf:p sf:style="text">Hello</sf:p></sf:text-body></sf:text-storage>'
        "</key:text></key:title-placeholder>"
    )
    proxy = '<sf:proxy-master-layer><sf:layer-ref sfa:IDREF="MasterSlide"/></sf:proxy-master-layer>'
    drawing = layer("SlideForeground", '<key:title-placeholder-ref sfa:IDREF="title"/>')
    slide = (
        '<key:slide sfa:ID="slide" key:depth="0">'
        + sheet("own", '<sf:parent-ref sfa:IDREF="inherited"/>')
        + title
        + page(layer("SlideBackground"), proxy, drawing)
        + '<key:master-ref sfa:IDREF="master"/></key:slide>'
    )
    return iwork_xml(
        "index.apxl",
        "key:presentation",
        f"<key:size {size}/><key:theme-list>{theme}</key:theme-list>"
        f"<key:slide-list>{slide}</key:slide-list><key:ui-state/>",
    )


def keynote(nested: bool) -> bytes:
    """Returns a slide with a title, for Keynote 6 (2013) and later."""

    def point(x: float, y: float) -> bytes:
        return protobuf((1, x), (2, y))

    def slide_node(number: int, field: int, target: int) -> tuple[int, int, bytes]:
        """Returns a node of the tree of slides, which has a child (1) or a slide (2)."""
        # Hidden, collapsed, with builds, with a transition
        return number, 4, protobuf((field, reference(target)), (4, 0), (5, 0), (6, 0), (7, 0))

    def slide(number: int, *fields: tuple[int, bytes]) -> tuple[int, int, bytes]:
        # Style, attributes of the transition, part of the document
        fields = ((1, reference(5)), (4, protobuf((2, b""))), *fields, (19, 1))
        return number, 5, protobuf(*fields)

    # Theme, root of the tree of slides, size, stylesheet
    show = [(2, reference(7)), (3, protobuf((1, reference(8)))), (4, point(1024.0, 768.0))]
    show.append((5, reference(3)))
    objects = [
        # Show, state of the application
        (1, 1, protobuf((2, reference(6)), (3, protobuf((1, b""))))),
        (6, 2, protobuf(*show)),
        # Stylesheet and name, master slide
        (7, 10, protobuf((1, protobuf((1, reference(3)), (3, "Fixture"))), (2, reference(10)))),
        slide_node(8, 1, 9),
        slide_node(9, 2, 11),
        slide_node(10, 2, 12),
    ]
    # Position, size, valid width and height, angle
    geometry = [(1, point(100.0, 100.0)), (2, point(800.0, 200.0)), (3, 3), (4, 0.0)]
    shape = protobuf((1, protobuf((1, protobuf(*geometry)), (2, reference(11)))))
    title = protobuf((1, protobuf((1, shape), (2, reference(14)))), (2, 2))
    # Styles of paragraph and of slide
    return iwork(
        {4: 2022, 5: 9},
        ("Document", [11, 12], objects),
        # Title, master slide
        (
            "Slide",
            [12],
            [
                slide(11, (5, reference(13)), (17, reference(12))),
                (13, 7, title),
                iwork_text(14, 3, "Hello"),
            ],
        ),
        ("MasterSlide", [], [slide(12)]),
        nested=nested,
    )


@fixture("presentation/apple_keynote_2.key", opens=command("key2text", "{}", output="Hello"))
def apple_keynote() -> bytes:
    """A slide with a title, for the versions since 2013."""
    return keynote(nested=False)


@fixture("presentation/apple_keynote_3.key", opens=presented)
def apple_keynote_with_nested_index() -> bytes:
    """The same slide, with its components in another archive, as some versions write them."""
    return keynote(nested=True)
