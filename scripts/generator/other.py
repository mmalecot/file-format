"""Markup, scripts, certificates, keys and other files, most of which are texts."""

import base64
import hashlib
import hmac
import json
import shutil
from collections import Counter
from collections.abc import Callable
from functools import partial
from pathlib import Path

from archive import WINDOWS_DATE
from ciphers import aes_encrypt
from compressed import huffman_codes
from containers import CREATOR, DATE, XML, align, der, pack, zeros, zlib_stream
from readers import MissingProgram, bun, command, every, python, xmllint
from registry import Reader, fixture

type Text = Callable[[], str]

# Markup


def schema(url: str, output: str = "Hello") -> Reader:
    """Returns a reader that validates a document with the official schema of its format."""
    code = f"import xmlschema; print(xmlschema.XMLSchema({url!r}).to_dict(path))"
    return python(code, "xmlschema", output=output)


def document(extension: str, opens: Reader) -> Callable[[Text], Text]:
    """Registers a document without and then with the XML declaration, which is optional."""

    def register(make: Text) -> Text:
        name = f"other/{make.__name__}"
        fixture(f"{name}_1.{extension}", opens=opens)(lambda: make().encode())
        fixture(f"{name}_2.{extension}", opens=opens)(lambda: (XML + make()).encode())
        return make

    return register


@document(
    "atom",
    python(
        "import atoma; feed = atoma.parse_atom_file(path); entry = feed.entries[0];"
        "print(feed.title.value, feed.updated.year, entry.id_, entry.updated.year,"
        "feed.authors[0].name, entry.content.value)",
        "atoma",
        output=f"Fixture 2026 https://example.org/1 2026 {CREATOR} Hello",
    ),
)
def atom() -> str:
    """A feed of one entry."""
    return f"""\
<feed xmlns="http://www.w3.org/2005/Atom">
  <id>https://example.org/</id>
  <title>Fixture</title>
  <updated>2026-01-01T00:00:00Z</updated>
  <author><name>{CREATOR}</name></author>
  <link rel="self" href="https://example.org/feed"/>
  <entry>
    <id>https://example.org/1</id>
    <title>Hello</title>
    <updated>2026-01-01T00:00:00Z</updated>
    <content>Hello</content>
  </entry>
</feed>
"""


@fixture("other/extensible_markup_language.xml", opens=xmllint)
def extensible_markup_language() -> bytes:
    """An element."""
    return f"{XML}<greeting>Hello</greeting>\n".encode()


@document("xsl", command("xsltproc", "{}", "{}", output="Hello", quiet=True))
def xsl_transformations() -> str:
    """A stylesheet that turns any document into the same text."""
    return """\
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="text"/>
  <xsl:template match="/">Hello</xsl:template>
</xsl:stylesheet>
"""


@fixture(
    "other/hypertext_markup_language_1.html",
    opens=python(
        "import html5lib; page = html5lib.HTMLParser(strict=True).parse(open(path, 'rb'));"
        "print(*page.itertext())",
        "html5lib",
        output="Hello",
    ),
)
def hypertext_markup_language() -> bytes:
    """A page with a title and a paragraph."""
    return b"""\
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <title>Fixture</title>
  </head>
  <body>
    <p>Hello</p>
  </body>
</html>
"""


@fixture(
    "other/hypertext_markup_language_2.html",
    # The validator of the W3C chooses the syntax from the extension
    opens=python(
        "import shutil; from html5validator.validator import Validator;"
        "shutil.copy(path, 'copy.xhtml'); sys.exit(Validator().validate(['copy.xhtml']))",
        "html5validator",
    ),
)
def hypertext_markup_language_as_xml() -> bytes:
    """A page in the XML syntax, with a drawing."""
    return f"""\
{XML}<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" lang="en" xml:lang="en">
  <head><title>Fixture</title></head>
  <body>
    <p>Hello</p>
    <svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>
  </body>
</html>
""".encode()


@fixture(
    "other/hypertext_markup_language_3.html",
    opens=python(
        "import html5lib; parser = html5lib.HTMLParser(); page = parser.parse(open(path, 'rb'));"
        "print([error for _, error, _ in parser.errors], *''.join(page.itertext()).split())",
        "html5lib",
        output="['expected-doctype-but-got-start-tag'] Fixture Hello",
    ),
)
def hypertext_markup_language_without_type() -> bytes:
    """A page without its type and optional tags, after an empty line and a comment."""
    return b"""
<!-- Fixture -->
<title>Fixture</title>
<p>Hello</p>
"""


@fixture(
    "other/property_list_xml.plist",
    opens=every(
        xmllint, command("plistutil", "-i", "{}", "-f", "json", output='"Name": "Fixture"')
    ),
)
def property_list_xml() -> bytes:
    """A dictionary of one key."""
    return f"""\
{XML}<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" \
"http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Name</key>
  <string>Fixture</string>
</dict>
</plist>
""".encode()


@fixture(
    "other/xml_schema_definition.xsd",
    opens=python(
        "import xmlschema; valid = xmlschema.XMLSchema(path).is_valid;"
        "print(valid('<greeting>Hello</greeting>'), valid('<farewell>Hello</farewell>'))",
        "xmlschema",
        output="True False",
    ),
)
def xml_schema_definition() -> bytes:
    """A schema of the documents that contain a greeting."""
    return f"""\
{XML}<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">
  <xs:element name="greeting" type="xs:string"/>
</xs:schema>
""".encode()


def notes(order: str = "partwise") -> str:
    """Returns a score of one bar, filled with a note of four beats.

    A `partwise` score puts the bars in the parts, a `timewise` one the parts in the bars.
    """
    outer, inner = ('part id="P1"', 'measure number="1"')[:: 1 if order == "partwise" else -1]
    return f"""\
<score-{order} version="4.0">
  <part-list>
    <score-part id="P1"><part-name>Fixture</part-name></score-part>
  </part-list>
  <{outer}>
    <{inner}>
      <attributes><divisions>1</divisions></attributes>
      <note>
        <pitch><step>C</step><octave>4</octave></pitch>
        <duration>4</duration>
      </note>
    </{inner.split()[0]}>
  </{outer.split()[0]}>
</score-{order}>
"""


score = schema("https://raw.githubusercontent.com/w3c/musicxml/v4.0/schema/musicxml.xsd", "Fixture")


@fixture("other/musicxml_1.musicxml", opens=score)
def musicxml() -> bytes:
    """A note."""
    return notes().encode()


@fixture("other/musicxml_2.musicxml", opens=score)
def musicxml_with_document_type() -> bytes:
    """A note, after the XML declaration and the document type that most programs write."""
    system = "http://www.musicxml.org/dtds/partwise.dtd"
    public = "-//Recordare//DTD MusicXML 4.0 Partwise//EN"
    return f'{XML}<!DOCTYPE score-partwise PUBLIC "{public}" "{system}">\n{notes()}'.encode()


@fixture("other/musicxml_3.musicxml", opens=score)
def musicxml_by_time() -> bytes:
    """A note, in a score whose bars hold the parts."""
    return (XML + notes("timewise")).encode()


@document(
    "rss",
    python(
        "import atoma; feed = atoma.parse_rss_file(path); item = feed.items[0];"
        "print(feed.title, feed.link, feed.description, item.title, item.guid)",
        "atoma",
        output="Fixture https://example.org/ Fixture Hello https://example.org/1",
    ),
)
def really_simple_syndication() -> str:
    """A feed of one item."""
    return """\
<rss version="2.0">
  <channel>
    <title>Fixture</title>
    <link>https://example.org/</link>
    <description>Fixture</description>
    <item>
      <title>Hello</title>
      <guid>https://example.org/1</guid>
    </item>
  </channel>
</rss>
"""


SOAP_1_1 = "http://schemas.xmlsoap.org/soap/envelope/"


def envelope(namespace: str, prefix: str = "soap") -> str:
    """Returns a SOAP message, whose namespace gives its version and whose prefix is free."""
    return f"""\
<{prefix}:Envelope xmlns:{prefix}="{namespace}">
  <{prefix}:Body>
    <greeting xmlns="https://example.org/">Hello</greeting>
  </{prefix}:Body>
</{prefix}:Envelope>
"""


@fixture(
    "other/simple_object_access_protocol_1.soap",
    opens=schema("http://www.w3.org/2003/05/soap-envelope/"),
)
def simple_object_access_protocol_1_2() -> bytes:
    """A message for SOAP 1.2."""
    return envelope("http://www.w3.org/2003/05/soap-envelope").encode()


@fixture("other/simple_object_access_protocol_2.soap", opens=schema(SOAP_1_1))
def simple_object_access_protocol_1_1() -> bytes:
    """A message for SOAP 1.1, after an XML declaration."""
    return (XML + envelope(SOAP_1_1)).encode()


@fixture("other/simple_object_access_protocol_3.soap", opens=schema(SOAP_1_1))
def simple_object_access_protocol_1_1_of_java() -> bytes:
    """The same message with the prefix that Java writes."""
    return (XML + envelope(SOAP_1_1, "SOAP-ENV")).encode()


@document(
    "tmx",
    python(
        "import pathlib, pytiled_parser; tiled = pytiled_parser.parse_map(pathlib.Path(path));"
        "print(tiled.layers[0].data, tiled.tilesets[1].name, tiled.tilesets[1].image.exists())",
        "pytiled-parser",
        output="[[1]] Fixture True",
    ),
)
def tile_map_xml() -> str:
    """A map of one tile, which comes from the tileset below."""
    return """\
<map version="1.10" tiledversion="1.12.2" orientation="orthogonal" renderorder="right-down"\
 width="1" height="1" tilewidth="1" tileheight="1" infinite="0" nextlayerid="2" nextobjectid="1">
 <tileset firstgid="1" source="tile_set_xml_1.tsx"/>
 <layer id="1" name="Hello" width="1" height="1">
  <data encoding="csv">1</data>
 </layer>
</map>
"""


@document(
    "tsx",
    python(
        "import pathlib, pytiled_parser; tiles = pytiled_parser.parse_tileset(pathlib.Path(path));"
        "print(tiles.name, tiles.tile_count, tiles.image)",
        "pytiled-parser",
        output="Fixture 1 ../image/portable_network_graphics.png",
    ),
)
def tile_set_xml() -> str:
    """A tileset of one tile, which is the PNG fixture."""
    return """\
<tileset version="1.10" tiledversion="1.12.2" name="Fixture" tilewidth="1" tileheight="1"\
 tilecount="1" columns="1">
 <image source="../image/portable_network_graphics.png" width="1" height="1"/>
</tileset>
"""


OASIS = "https://docs.oasis-open.org/xliff"


@fixture(
    "other/xml_localization_interchange_file_format_1.xlf",
    opens=schema(f"{OASIS}/xliff-core/v2.0/os/schemas/xliff_core_2.0.xsd"),
)
def xml_localization_interchange_file_format_2_0() -> bytes:
    """A text to translate, for XLIFF 2.0."""
    return b"""\
<xliff xmlns="urn:oasis:names:tc:xliff:document:2.0" version="2.0" srcLang="en">
  <file id="1">
    <unit id="1">
      <segment><source>Hello</source></segment>
    </unit>
  </file>
</xliff>
"""


@fixture(
    "other/xml_localization_interchange_file_format_2.xlf",
    opens=schema(f"{OASIS}/v1.2/os/xliff-core-1.2-strict.xsd"),
)
def xml_localization_interchange_file_format_1_2() -> bytes:
    """A text to translate, for XLIFF 1.2, after an XML declaration."""
    return f"""\
{XML}<xliff xmlns="urn:oasis:names:tc:xliff:document:1.2" version="1.2">
  <file original="sample.txt" source-language="en" datatype="plaintext">
    <body>
      <trans-unit id="1"><source>Hello</source></trans-unit>
    </body>
  </file>
</xliff>
""".encode()


# Calendars, contacts and other data


def lines(*items: str) -> bytes:
    """Returns lines that end as Windows and the Internet formats require."""
    return "".join(f"{item}\r\n" for item in items).encode()


def calendar(version: str, *dates: str) -> bytes:
    """Returns a calendar of one event."""
    return lines(
        *("BEGIN:VCALENDAR", f"VERSION:{version}", f"PRODID:{CREATOR}"),
        *("BEGIN:VEVENT", "UID:1", *dates, "SUMMARY:Hello", "END:VEVENT", "END:VCALENDAR"),
    )


def event(version: str, validate: bool) -> Reader:
    """Returns a reader that looks for the event of a calendar, and can validate it as iCalendar."""
    return python(
        f"import vobject; calendar = vobject.readOne(open(path), validate={validate});"
        "print(calendar.version.value, calendar.vevent.summary.value, calendar.vevent.dtstart)",
        "vobject",
        output=f"{version} Hello",
    )


@fixture("other/icalendar.ics", opens=event("2.0", validate=True))
def icalendar() -> bytes:
    """An event."""
    return calendar("2.0", "DTSTAMP:20260101T000000Z", "DTSTART:20260101T000000Z")


@fixture("other/vcalendar.vcs", opens=event("1.0", validate=False))
def vcalendar() -> bytes:
    """An event, for the format before iCalendar."""
    return calendar("1.0", "DTSTART:20260101T000000Z")


@fixture(
    "other/vcard.vcf",
    opens=python(
        "from vcard.vcard_validator import validate_file; sys.exit(validate_file(path, True) or 0)",
        "vcard",
        output="FN:Fixture",
    ),
)
def vcard() -> bytes:
    """A name."""
    return lines("BEGIN:VCARD", "VERSION:3.0", "N:Fixture;;;;", "FN:Fixture", "END:VCARD")


@fixture(
    "other/internet_message_format.eml",
    opens=python(
        "from email import message_from_binary_file; from email.policy import strict;"
        "mail = message_from_binary_file(open(path, 'rb'), policy=strict);"
        "print(mail['from'].addresses[0].addr_spec, mail['to'].addresses[0].addr_spec,"
        "mail['subject'], mail['date'].datetime.year, mail.get_content())",
        output="sender@example.org receiver@example.org Fixture 2026 Hello",
    ),
)
def internet_message_format() -> bytes:
    """A mail."""
    return lines(
        "From: Sender <sender@example.org>",
        "To: Receiver <receiver@example.org>",
        "Subject: Fixture",
        "Date: Thu, 01 Jan 2026 00:00:00 +0000",
        "Message-ID: <1@example.org>",
        "MIME-Version: 1.0",
        "Content-Type: text/plain; charset=utf-8",
        "Content-Transfer-Encoding: 7bit",
        *("", "Hello"),
    )


def parsed(output: str) -> Reader:
    """Returns a reader that parses a JSON text strictly and writes it on one line."""
    code = "console.log(JSON.stringify(JSON.parse(fs.readFileSync('{}'))))"
    return command("node", "-e", code, output=output)


@fixture(
    "other/javascript_object_notation_1.json",
    opens=parsed(
        r'{"string":"\"Hello\", é\n","number":-0.25,"object":{},"array":[1,2],'
        '"true":true,"false":false,"null":null}'
    ),
)
def javascript_object_notation() -> bytes:
    """An object with a value of each type, on several lines."""
    return rb"""{
  "string": "\"Hello\", \u00e9\n",
  "number": -2.5e-1,
  "object": {},
  "array": [1, 2],
  "true": true,
  "false": false,
  "null": null
}
"""


@fixture("other/javascript_object_notation_2.json", opens=parsed('[{"id":1,"name":"Fixture"}]\n'))
def javascript_object_notation_array() -> bytes:
    """An array on one line, without any space."""
    return b'[{"id":1,"name":"Fixture"}]'


@fixture(
    "other/json_lines.jsonl",
    opens=python(
        "import jsonlines; print(*jsonlines.open(path))",
        "jsonlines",
        output="{'id': 1, 'name': 'Fixture'} {'id': 2, 'name': 'Hello'}\n",
    ),
)
def json_lines() -> bytes:
    """Two objects, one on each line."""
    return b"""\
{"id":1,"name":"Fixture"}
{"id":2,"name":"Hello"}
"""


@fixture(
    "document/jupyter_notebook.ipynb",
    opens=python(
        "import nbformat; notebook = nbformat.read(path, nbformat.NO_CONVERT);"
        "nbformat.validate(notebook); print(notebook.nbformat, notebook.cells[0].source)",
        "nbformat",
        output="4 Hello",
    ),
)
def jupyter_notebook() -> bytes:
    """A notebook of one text, whose keys are in the order in which Jupyter sorts them."""
    cell = {"cell_type": "markdown", "id": "fixture", "metadata": {}, "source": ["Hello"]}
    notebook = {"cells": [cell], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    return f"{json.dumps(notebook, indent=1)}\n".encode()


# Feed of one item
FEED = {
    "version": "https://jsonfeed.org/version/1.1",
    "title": "Fixture",
    "items": [{"id": "1", "content_text": "Hello"}],
}

followed = python(
    "import atoma; feed = atoma.parse_json_feed_file(path); item = feed.items[0];"
    "print(feed.version, feed.title, item.id_, item.content_text)",
    "atoma",
    output="https://jsonfeed.org/version/1.1 Fixture 1 Hello",
)


@fixture("other/json_feed_1.json", opens=followed)
def json_feed() -> bytes:
    """A feed on several lines."""
    return f"{json.dumps(FEED, indent=2)}\n".encode()


@fixture("other/json_feed_2.json", opens=followed)
def json_feed_on_one_line() -> bytes:
    """A feed on one line, with the spaces that Python writes by default."""
    return f"{json.dumps(FEED)}\n".encode()


# Lists the folders of a Visual Studio solution, whose project needs no other file.
folders = command("dotnet", "sln", "{}", "list", "--solution-folders", output="Hello")

SOLUTION = lines(
    "Microsoft Visual Studio Solution File, Format Version 12.00",
    "# Visual Studio Version 17",
    # Type (folder), name, path and identifier of the project
    'Project("{2150E333-8FDC-42A3-9474-1A3956D46DE8}") = "Hello", "Hello",'
    ' "{00000000-0000-0000-0000-000000000001}"',
    *("EndProject", "Global", "EndGlobal"),
)


@fixture("other/microsoft_visual_studio_solution_1.sln", opens=folders)
def microsoft_visual_studio_solution() -> bytes:
    """A folder, after the byte order mark and the empty line that Visual Studio writes."""
    return b"\xef\xbb\xbf\r\n" + SOLUTION


@fixture("other/microsoft_visual_studio_solution_2.sln", opens=folders)
def microsoft_visual_studio_solution_bare() -> bytes:
    """A folder, without a byte order mark."""
    return SOLUTION


@fixture(
    "other/webassembly_text.wat",
    opens=python(
        "from wasmtime import Instance, Module, Store; store = Store();"
        "module = Module.from_file(store.engine, path);"
        "print(Instance(store, module, []).exports(store)['answer'](store))",
        "wasmtime",
        output="42",
    ),
)
def webassembly_text() -> bytes:
    """A function that returns a number."""
    return b"""\
(module
  (func (export "answer") (result i32)
    i32.const 42))
"""


@fixture("other/plain_text.txt", opens=command("iconv", "--from-code=UTF-8", "{}", output="Hello"))
def plain_text() -> bytes:
    """A word."""
    return b"Hello\n"


# Scripts


def shell(program: str, code: str, output: str = "Hello") -> Reader:
    """Returns a reader that runs shell code, in which `$0` is the path of the fixture.

    The code needs a program and must print `output`.
    """

    def read(path: Path) -> None:
        if shutil.which(program) is None:
            raise MissingProgram(program)
        command("sh", "-c", code, "{}", output=output)(path)

    return read


# Links the libraries of Wine as those of the system, because it takes a minute to install them
WINE = """
libraries=/usr/lib/wine/x86_64-windows
test -d $libraries && mkdir -p drive_c/windows && ln -s $libraries drive_c/windows/system32 &&
    echo disable > .update-timestamp
export WINEPREFIX="$PWD" WINEDEBUG=-all WINEDLLOVERRIDES=winemenubuilder.exe=d
wine cmd /c "$0"
status=$?
wineserver --kill
exit $status
"""


@fixture("other/ms_dos_batch_1.bat", opens=shell("wine", WINE))
def ms_dos_batch() -> bytes:
    """A script that prints a word."""
    return lines("@echo off", "echo Hello")


@fixture("other/ms_dos_batch_2.bat", opens=shell("wine", WINE))
def ms_dos_batch_capitalized() -> bytes:
    """The same script with capital letters, which the commands ignore."""
    return lines("@Echo Off", "Echo Hello")


# First line after its mark, which names a program, and code that prints a word
SCRIPTS = {
    "clojure_script.clj": ("/usr/bin/env clojure", '(println "Hello")'),
    "lua_script.lua": ("/usr/bin/env lua", 'print("Hello")'),
    "perl_script.pl": ("/usr/bin/env perl", 'print "Hello\\n";'),
    "python_script.py": ("/usr/bin/env python3", 'print("Hello")'),
    "ruby_script.rb": ("/usr/bin/env ruby", 'puts "Hello"'),
    "shell_script_1.sh": ("/usr/bin/env sh", "echo Hello"),
    # Autoconf writes a space before the path
    "shell_script_2.sh": (" /bin/sh", "echo Hello"),
    "tool_command_language_script.tcl": ("/usr/bin/env tclsh", "puts Hello"),
}

for name, (first, code) in SCRIPTS.items():
    # The system runs an executable copy with the program that the first line names
    fixture(f"other/{name}", opens=shell(first.split()[-1], 'install "$0" copy && ./copy'))(
        f"#!{first}\n{code}\n".encode
    )


# Resources and variables of programs


@fixture(
    "other/windows_resource.res",
    opens=every(
        command("x86_64-w64-mingw32-windres", "-J", "res", "{}", output='0, "Hello"'),
        shell(
            "llvm-cvtres",
            'llvm-cvtres /machine:x64 /out:copy.obj "$0" && llvm-readobj --coff-resources copy.obj',
            output="Type: STRINGTABLE (ID 6)",
        ),
    ),
)
def windows_resource() -> bytes:
    """A table of strings, whose first one is a word."""

    def entry(kind: int, name: int, flags: int, language: int, data: bytes) -> bytes:
        """Returns a resource, whose type and name are numbers."""
        # Sizes of the data and of this header, type and name after the marks of numbers
        header = pack("<IIHHHH", len(data), 32, 0xFFFF, kind, 0xFFFF, name)
        # Version of the data, flags, language, version and characteristics of the resource
        return header + pack("<IHHII", 0, flags, language, 0, 0) + align(data, 4)

    # A table holds sixteen strings, each one after its length
    strings = pack("<H", 5) + "Hello".encode("utf-16-le") + zeros(15 * 2)
    # An empty entry tells the format from that of Windows 3. The table is movable, pure and
    # discardable, and in American English.
    return entry(0, 0, 0, 0, b"") + entry(6, 1, 0x1030, 0x409, strings)


@fixture(
    "other/idl_save.sav",
    opens=python(
        "from scipy.io import readsav; print(readsav(path))", "scipy", output="{'text': b'Hello'}"
    ),
)
def idl_save() -> bytes:
    """A variable with a text, in the layout of IDL 4, to which the next versions add records.

    The format is private, and known from the specification of Craig Markwardt:
    https://cow.physics.wisc.edu/~craigm/idl/savefmt/
    """

    def text(value: bytes = b"") -> bytes:
        """Returns a text after its size."""
        return pack(">I", len(value)) + align(value, 4)

    # Unknown content, date, names of the user and of the computer
    origin = zeros(1024) + text(b"Thu Jan  1 00:00:00 2026") + text() * 2
    # Name, type (text) and flags, mark of the value, which repeats its size
    variable = text(b"TEXT") + pack(">4I", 7, 0, 7, 5) + text(b"Hello")
    data = b"SR\0\4"
    for kind, content in (10, origin), (2, variable):
        # Type of the record, position of the next one on 64 bits, the lowest ones first
        data += pack(">4I", kind, len(data) + 16 + len(content), 0, 0) + content
    # Mark of the end
    return data + pack(">4I", 6, 0, 0, 0)


# Traces of programs


def prefetch(version: int) -> bytes:
    """Returns the trace of a program that ran once, from the root of its volume.

    Its format is private, and known from the documentation of libscca:
    https://github.com/libyal/libscca/tree/main/documentation
    """
    new = version >= 30

    def text(value: str) -> bytes:
        """Returns a text followed by its end."""
        return f"{value}\0".encode("utf-16-le")

    program, device = "FIXTURE.EXE", "\\DEVICE\\HARDDISKVOLUME1"
    # Windows 10 names a volume after its creation date and its serial number
    volume = f"\\VOLUME{{{WINDOWS_DATE:016x}-{1:08x}}}" if new else device
    path = f"{volume}\\{program}"
    # Hash of the path from the device, which also ends the name of the file in Windows
    hashed, number = text(f"{device}\\{program}"), 314159
    for byte in hashed[:-2]:
        number = (37 * number + byte) % 2**32

    # Only file: first block and number of blocks, those to load before the next run, position and
    # length of the name, flags (executable), reference in the file system (none)
    files = pack("<6IQ", 0, 1, 1, 0, len(path), 0x200, 0)
    # Only block: position, flags (executable), unknown field, last runs that used it and that
    # loaded it before
    blocks = pack("<I4B", 0, 2, 1, 1, 0)
    if not new:
        # Next block of the file (none)
        blocks = pack("<i", -1) + blocks
    names = text(path)
    # Windows 10 also keeps the path that gives the hash, with two ends
    origin = hashed + zeros(2) if new else b""
    data = align(files + blocks + names + origin, 8)

    # Sizes of what precedes these data and of the description of a volume
    start, size = (296, 96) if new else (240, 104)
    label = align(text(volume), 8)
    place = size + len(label)
    # Position and length of the name, creation date, serial number
    volumes = pack("<IIQI", size, len(volume), WINDOWS_DATE, 1)
    # Position and size of the references, position and number of the directories (none because the
    # root does not count), number of files
    volumes += pack("<5I", place, 24, place + 24, 0, 1)
    # Kind and number of the references, unknown field, reference (none), padding
    volumes = volumes.ljust(size, b"\0") + label + pack("<II24x", 3, 1)

    # Positions of the files, of the blocks, of the names and of the volumes, with their numbers and
    # their sizes
    first = start + len(files + blocks)
    fields = pack("<6I", start, 1, start + len(files), 1, first, len(names))
    fields += pack("<3I", start + len(data), 1, len(volumes))
    # Number of directories, unknown field, date of the last run, those of the previous ones (none)
    fields += pack("<IIQ", 0, 1, WINDOWS_DATE) + zeros(64 if new else 16)
    # Number of runs, unknown fields, position and size of the path that gives the hash
    fields += pack("<5I", 1, 1, 0, first + len(names) if new else 0, len(origin))
    # Version, signature, unknown field, size, name of the program, hash, no flag
    header = pack("<I4sII", version, b"SCCA", 0x11, start + len(data + volumes))
    header += text(program).ljust(60, b"\0") + pack("<II", number, 0)
    return (header + fields).ljust(start, b"\0") + data + volumes


def lzxpress_huffman(data: bytes) -> bytes:
    """Returns data compressed with LZXPRESS and Huffman codes, from the document MS-XCA.

    A repetition has at most 17 bytes, because longer ones need bytes in the middle of the codes.
    """
    symbols, at = [], 0
    while at < len(data):
        symbol, rest, size = data[at], "", 1
        for length in range(3, min(17, len(data) - at) + 1):
            start = data.rfind(data[at : at + length], 0, at + length - 1)
            if start < 0:
                break
            # The symbol of a repetition holds its length and the size of its distance, whose bits
            # follow it without the first one
            distance = f"{at - start:b}"
            symbol, rest = 256 | len(distance) - 1 << 4 | length - 3, distance[1:]
            size = length
        symbols.append((symbol, rest))
        at += size
    # End of the data
    symbols.append((256, ""))

    # Sizes in bits of the codes, which grow each time that the two rarest groups of symbols merge
    sizes = [0] * 512
    counts = Counter(symbol for symbol, _ in symbols)
    groups = [(count, [symbol]) for symbol, count in counts.items()]
    while len(groups) > 1:
        (first, left), (second, right), *groups = sorted(groups)
        for symbol in left + right:
            sizes[symbol] += 1
        groups.append((first + second, left + right))
    table = bytes(low | high << 4 for low, high in zip(sizes[::2], sizes[1::2], strict=True))

    codes, stream = huffman_codes(sizes), ""
    for symbol, rest in symbols:
        # Here a code starts from its most significant bit
        code, size = codes[symbol]
        stream += f"{code:0{size}b}"[::-1] + rest
    # Words of 16 bits, then an empty one because a decoder reads the next word in advance
    words = [int(stream[at : at + 16].ljust(16, "0"), 2) for at in range(0, len(stream), 16)]
    return table + pack(f"<{len(words)}H2x", *words)


def prefetched(version: int, volume: str) -> Reader:
    """Returns a reader that looks for the runs of the program, for its files and its volumes."""
    code = (
        "import pyscca; file = pyscca.open(path); print(file.format_version,"
        " file.executable_filename, file.run_count, file.get_last_run_time(0), *file.filenames,"
        " *(volume.device_path for volume in file.volumes))"
    )
    runs = "FIXTURE.EXE 1 2026-01-01 00:00:00"
    output = f"{version} {runs} {volume}\\FIXTURE.EXE {volume}\n"
    return python(code, "libscca-python", output=output)


@fixture("other/windows_prefetch_1.pf", opens=prefetched(23, r"\DEVICE\HARDDISKVOLUME1"))
def windows_prefetch() -> bytes:
    """The trace that Windows 7 keeps of a program."""
    return prefetch(23)


@fixture(
    "other/windows_prefetch_2.pf",
    opens=prefetched(30, r"\VOLUME{01dc7ab192810000-00000001}"),
)
def windows_prefetch_compressed() -> bytes:
    """The trace that Windows 10 keeps of a program, which it compresses."""
    data = prefetch(30)
    # Method (LZXPRESS with Huffman codes), size
    return b"MAM\4" + pack("<I", len(data)) + lzxpress_huffman(data)


# Palettes, gradients and scores


def gimp(kind: str, queries: str, output: str) -> Reader:
    """Returns a reader that loads a resource in GIMP, which the queries call `item`.

    The profile of the program holds nothing else but the interpreter of scripts.
    """
    code = f"""
mkdir {kind}s plug-ins && cp "$0" {kind}s &&
    ln -s /usr/lib/gimp/3.0/plug-ins/script-fu plug-ins || exit
printf '(%s-path "%s")' {kind} "$PWD/{kind}s" plug-in "$PWD/plug-ins" > gimprc
export HOME="$PWD" GIMP3_DIRECTORY="$PWD"
gimp-console -i -f --quit --batch-interpreter plug-in-script-fu-eval -b '
(let* ((item (car (gimp-{kind}-get-by-name "Fixture"))) (port (open-output-string)))
  (write (list {queries}) port)
  (gimp-message (get-output-string port)))'
"""
    return shell("gimp-console", code, output)


@fixture(
    "other/gimp_palette.gpl",
    opens=gimp(
        "palette",
        "(gimp-palette-get-columns item) (gimp-palette-get-entry-name item 0)"
        " (gimp-palette-get-entry-color item 0)",
        '((1) ("Red") ((255 0 0)))',
    ),
)
def gimp_palette() -> bytes:
    """A palette of one color, on one column."""
    return b"""\
GIMP Palette
Name: Fixture
Columns: 1
#
255   0   0\tRed
"""


@fixture(
    "other/gimp_gradient.ggr",
    opens=gimp(
        "gradient",
        "(gimp-gradient-get-number-of-segments item)"
        " (gimp-gradient-segment-get-left-color item 0)"
        " (gimp-gradient-segment-get-right-color item 0)",
        "((1) ((255 0 0 255)) ((0 0 255 255)))",
    ),
)
def gimp_gradient() -> bytes:
    """A gradient of one segment, from red to blue."""
    # Start, middle and end of the segment, both colors with their opacity, then the blending
    # (linear), the model of the colors (RGB) and the kinds of both colors (fixed)
    return b"""\
GIMP Gradient
Name: Fixture
1
0.000000 0.500000 1.000000 1.000000 0.000000 0.000000 1.000000 0.000000 0.000000 1.000000 1.000000\
 0 0 0 0
"""


def guitar_pro(version: str) -> bytes:
    """Returns a tablature of one track and one bar, filled with a note of four beats.

    Its format is private, and known from the documentation of DGuitar and from PyGuitarPro.
    """
    new = version >= "5"

    def field(text: str, size: int) -> bytes:
        """Returns a text after its size, in a field of a fixed size."""
        return bytes([len(text)]) + text.encode().ljust(size, b"\0")

    def string(text: str = "") -> bytes:
        """Returns a text after its size and, before, the size of both."""
        return pack("<I", len(text) + 1) + field(text, len(text))

    data = field(f"FICHIER GUITAR PRO v{version}", 30) + string("Fixture")
    # Subtitle, artist, album, author, composer (version 5), copyright, transcriber, advice
    data += string() * (8 if new else 7)
    # Number of comments, swing (which is a property of the bars since the version 5)
    data += zeros(4 if new else 5)
    if version >= "4":
        # Lyrics: track (none), then first bar and size of each of the five lines
        data += zeros(4 + 5 * 8)
    if new:
        # Volume (%), unknown field, equalizer
        data += pack("<I15x", 100)
        # Page (mm): width, height, left, right, top and bottom margins, scale (%), what it shows
        data += pack("<7IH", 210, 297, 10, 10, 15, 10, 100, 0)
        # Texts of the header and of the footer, name of the tempo
        data += string() * 10 + string()
    # Tempo, whether it is hidden (version 5), key (C) and its octave (since the version 4)
    data += pack("<I", 120) + zeros(4 + (version >= "4") + new)
    # Channels of the four MIDI ports: instrument (steel guitar), volume, balance, effects (none)
    data += pack("<IBB6x", 25, 13, 8) * 64
    if new:
        # Bars of the jumps such as Da Capo (none), reverberation
        data += pack("<19hI", *[-1] * 19, 0)
    # Number of bars and of tracks, then given fields of the bar and its signature
    data += pack("<II3B", 1, 1, 3, 4, 4)
    if new:
        # Eighth notes under each beam, other endings, swing, unknown field
        data += pack("<7B", *[2] * 4, 0, 0, 0)
    # Flags of the track (visible, since the version 5), name
    data += bytes([8 if new else 0]) + field("Guitar", 40)
    # Number of strings, their notes from the highest one and an unused one, MIDI port
    data += pack("<9I", 6, 64, 59, 55, 50, 45, 40, 0, 1)
    # Channels of the notes and of the effects, number of frets, capo, color
    data += pack("<4I4B", 1, 2, 24, 0, 255, 0, 0, 0)
    if new:
        # What it shows (tablature and score), accents, bank, humanized playing, unknown fields
        data += pack("<HBBB24x", 3, 0, 0, 0)
        # Instrument (none), unknown field, bank and effect (none), equalizer, names of the effect
        data += pack("<4i4x", -1, 0, -1, -1) + string() * 2
        # Line break before the bar (none)
        data += b"\0"
    # Number of beats, flags, duration (whole note), strings (second one)
    data += pack("<IBbB", 1, 0, -2, 1 << 5)
    # Flags of the note (fret), type (normal), fret
    data += bytes([1 << 5, 1, 1])
    if new:
        # Flags of the note and of the beat, then second voice: number of beats, flags (status),
        # status (empty), duration, strings, flags
        data += zeros(3) + pack("<I6B", 1, 1 << 6, 0, 0, 0, 0, 0)
    elif version < "4":
        # Number of diagrams of chords
        data += zeros(4)
    return data


# Prints the names, the tempo and the only note of a tablature: its duration and its pitch
TABLATURE = """
import { importer, Settings } from "@coderline/alphatab@1.10.0";
const data = new Uint8Array(await Bun.file(path).arrayBuffer());
const score = importer.ScoreLoader.loadScoreFromBytes(data, new Settings());
const [beat] = score.tracks[0].staves[0].bars[0].voices[0].beats;
console.log(score.title, score.tempo, score.tracks[0].name, beat.duration, beat.notes[0].realValue);
"""

for index, version in enumerate(("3.00", "4.06", "5.10"), 1):
    code = (
        "import guitarpro; song = guitarpro.parse(path); track = song.tracks[0];"
        "note = track.measures[0].voices[0].beats[0].notes[0];"
        "print(song.version, song.title, song.tempo, track.name, note.string, note.value)"
    )
    reader = python(code, "pyguitarpro", output=f"v{version} Fixture 120 Guitar 2 1")
    path = f"other/guitar_pro_{index}.gp{version[0]}"
    fixture(path, opens=every(reader, bun(TABLATURE, "Fixture 120 Guitar 1 60")))(
        partial(guitar_pro, version)
    )


def converted(code: str, output: str) -> Reader:
    """Returns a reader that runs JavaScript, which converts a score to MusicXML as `score`.

    It prints its title, its instruments, then the pitches and the durations of its notes.
    """
    fields = "work-title|credit-words|part-name|step|octave|type"
    code += f"""
const fields = score.matchAll(/<(?:{fields})(?: [^>]*)?>([^<]*)/g);
console.log(...Array.from(fields, ([, value]) => value));
"""
    return bun(code, output)


# Opens a score with MuseScore, whose package mistakes its own files for URLs when it can fetch
MUSESCORE = """
globalThis.fetch = undefined;
const { default: MuseScore } = await import("webmscore@1.2.1");
await MuseScore.ready;
const file = await MuseScore.load("ptb", await Bun.file(path).bytes());
const score = await file.saveXml();
"""

# Prints the title of a score, then the string and the fret of its only note, with ptabtools
PTABTOOLS = """
commit=8c8b63ab1b50701ac799a442c0ea365c57e61f3d
curl -fsSO "https://raw.githubusercontent.com/jelmer/ptabtools/$commit/{ptb.c,ptb.h,dlinklist.h}"
cat > main.c <<END
#include <stdint.h>
#include <stdio.h>
#include "ptb.h"
int main(int count, char **names) {
    ptb_set_asserts_fatal(1);
    struct ptbf *file = ptb_read_file(names[1]);
    struct ptb_linedata *note = file->instrument->sections->staffs->positions[0]->linedatas;
    printf("%s %d ", file->hdr.class_info.song.title, note->detailed.string);
    printf("%d", note->detailed.fret);
}
END
cc -w -D HAVE_STDINT_H -D HAVE_UNISTD_H main.c ptb.c && ./a.out "$0"
"""


@fixture(
    "other/power_tab.ptb",
    opens=every(
        converted(MUSESCORE, "Fixture Guitar Bass C 4 whole"),
        shell("cc", PTABTOOLS, "Fixture 1 1"),
    ),
)
def power_tab() -> bytes:
    """A tablature of a note of four beats, for Power Tab Editor 1.7.

    Its format is private, and known from Power Tab Editor 2 and from ptabtools. It has a score for
    the guitars and another for the basses, each one with at least an instrument.
    """
    # Classes of the objects, in the order in which they appear
    classes = ["CGuitar", "CGuitarIn", "CSection", "CStaff", "CPosition", "CLineData"]
    empty = zeros(2)

    def string(value: str = "") -> bytes:
        """Returns a text after its size."""
        return bytes([len(value)]) + value.encode()

    def item(kind: str, content: bytes, known: bool = False) -> bytes:
        """Returns a list of one object, after its class: a name at first, then a number."""
        # Classes and objects share their numbers, and here an object follows each new class
        number = pack("<H", 0x8001 + 2 * classes.index(kind))
        name = pack("<HHH", 0xFFFF, 1, len(kind)) + kind.encode()
        return pack("<H", 1) + (number if known else name) + content

    def score(name: str, instrument: int, strings: bytes, notes: bytes = b"") -> bytes:
        """Returns the score of the guitar, or that of the bass, which has no note."""
        bass, count = not notes, len(strings)
        one = partial(item, known=bass)
        # Number, name, instrument, volume, balance (center), effects (none), capo
        player = b"\0" + string(name) + bytes([instrument, 104, 64, 0, 0, 0, 0, 0])
        # Tuning: name, notation (with sharps), number of strings, their notes from the highest one
        player += string("Standard") + bytes([1, count]) + strings
        # Section, staff and position from which it plays, not for the rhythms but for the notes
        start = pack("<H4B", 0, 0, 0, 0, 1)
        # Place in the page, type of the last bar, spaces between the notes and around the staff
        section = pack("<4I5B", 50, 20, 800, 89 + 9 * count, 0, 20, 0, 0, 0)
        # First bar: position, type, key (C), signature (4/4), pulses, no rehearsal sign
        section += pack("<3BI3B", 0, 0, 0x10, 0x1A118000, 4, 0x7F, 0)
        # Clef and number of strings, spaces, notes of both voices
        staff = bytes([bass << 4 | count, 9, 9, 17, 0]) + (notes or empty) + empty
        # Directions, chords, rhythms, staves, other bars
        section += empty * 3 + one("CStaff", staff) + empty
        # Instruments, diagrams, texts, starts, tempos, dynamics, endings, sections
        parts = one("CGuitar", player), empty * 2, one("CGuitarIn", start), empty * 3
        return b"".join(parts) + one("CSection", section)

    # String (second one) and fret, no effect
    note = item("CLineData", bytes([1 << 5 | 1]) + zeros(3))
    # Position, no beam, no effect, duration (whole note)
    notes = item("CPosition", pack("<BHIB", 0, 0, 1 << 24, 0) + note)
    # Signature, version (1.7), kind (song), content (guitar)
    data = b"ptab" + pack("<HBB", 4, 0, 1)
    # Title, artist, release (none), author (known)
    data += string("Fixture") + string() + b"\3\0"
    # Composer, lyricist, arranger, transcribers and copyright, lyrics, remarks on both scores
    data += string() * 9
    data += score("Guitar", 25, bytes([64, 59, 55, 50, 45, 40]), notes)
    data += score("Bass", 33, bytes([43, 38, 33, 28]))
    # Fonts of the chords, of the notes and of the lyrics: name, size, weight, effects, color
    data += (string("Arial") + pack("<II3BI", 8, 400, 0, 0, 0, 0)) * 3
    # Space between the strings, duration of the fades at the start and at the end
    return data + pack("<III", 9, 0, 0)


# Reads a score with the converter of Notably, https://github.com/zz85/nwc-viewer
NOTABLY = """
const commit = "fa7d8f9c9cc1363dc30b188092d5643836cc6d0f";
const site = `https://raw.githubusercontent.com/zz85/nwc-viewer/${commit}/lib/nwc2xml`;
const names = ["constants", "index", "nwctxt-parser", "objects", "parser", "reader", "writer"];
for (const name of names) await Bun.write(`${name}.js`, await fetch(`${site}/${name}.js`));
const { convertNWCToMusicXML } = await import(`${process.cwd()}/index.js`);
const score = convertNWCToMusicXML(await Bun.file(path).bytes());
"""

noteworthy = every(
    python(
        "from music21 import converter; score = converter.parse(path); [note] = score['Note'];"
        "print(score.metadata.title, note.nameWithOctave, note.quarterLength)",
        "music21",
        output="Fixture C4 4.0",
    ),
    converted(NOTABLY, "Fixture Piano C 4 whole"),
)


@fixture("other/noteworthy_composer_1.nwc", opens=noteworthy)
def noteworthy_composer() -> bytes:
    """A score of a note of four beats, for NoteWorthy Composer 1.75.

    Its format is private, and known from nwc2xml, https://github.com/mzealey/nwc2xml
    """
    # Signatures, version, unknown field
    data = b"[NoteWorthy ArtWare]\0\0\0[NoteWorthy Composer]\0" + pack("<HI", 0x14B, 2)
    # Name of the user, mark of the license, unknown fields
    data += b"N/A\0A\0" + zeros(8) + pack("<H", 16)
    # Title, author, two copyrights, comment
    data += b"Fixture\0" + zeros(4)
    # Last system (not extended), notes (not spaced), unknown field, bars (without number, from 1)
    data += b"NN_\0F2\0" + pack("<BBH", 0, 0, 1)
    # Margins, which are the same on all pages, unknown field
    data += b" ".join([b"1.00000000"] * 4) + b"\0" + pack("<BH", 0, 8)
    # Staves that are shown, without layers, height of a staff
    data += pack("<I28xBH", 1, 0, 16)
    # Fonts: name, style, size, unknown field, character set
    data += (b"Arial\0" + pack("<BBBB", 0, 8, 0, 0)) * 12
    # Title page, labels of the staves (none), number of the first page, number of staves
    data += pack("<BBHH", 255, 0, 1, 1)
    # Name and group of the staff; last bar, channel and instrument, which are the first ones
    data += b"Piano\0Standard\0" + zeros(13)
    # Kind (standard), limits and lines, no layer, transposition, volume, balance (center), color
    data += pack("<HhhBHHHHB", 0, -12, 12, 5, 0, 0, 127, 64, 0)
    # Place and number of the lyrics, unknown field, number of objects, which counts two more
    data += pack("<4H", 0, 0, 0, 2 + 2)
    # Clef: type, visibility, key (G), octave
    data += pack("<HBHH", 0, 0, 0, 0)
    # Note: type, visibility, duration (whole), no effect, lines below the middle one, no accidental
    return data + pack("<HBB5xbB", 8, 0, 0, 6, 5)


@fixture("other/noteworthy_composer_2.nwc", opens=noteworthy)
def noteworthy_composer_compressed() -> bytes:
    """The same score, compressed."""
    return b"[NWZ]\0" + zlib_stream(noteworthy_composer())


# Keys and signatures of Ed25519, from RFC 8032

PRIME = 2**255 - 19
ORDER = 2**252 + 27742317777372353535851937790883648493
CURVE = -121665 * pow(121666, -1, PRIME) % PRIME
BASE = (0x216936D3CD6E53FEC0A4E231FDD6DC5C692CC7609525A7B2C9562D608F25D51A, 4 * pow(5, -1, PRIME))


def sha512(*data: bytes) -> bytes:
    """Returns the digest of a content."""
    return hashlib.sha512(b"".join(data)).digest()


type Point = tuple[int, int]


def times(factor: int, point: Point, add: Callable[[Point, Point], Point]) -> Point:
    """Returns a multiple of a point, from the addition of its curve."""
    total = point
    for bit in f"{factor:b}"[1:]:
        total = add(total, total)
        if bit == "1":
            total = add(total, point)
    return total


def multiple(factor: int) -> bytes:
    """Returns the encoding of a multiple of the base point of the curve."""

    def add(first: Point, second: Point) -> Point:
        (a, b), (c, d) = first, second
        product = CURVE * a * b * c * d
        x = (a * d + b * c) * pow(1 + product, -1, PRIME)
        y = (b * d + a * c) * pow(1 - product, -1, PRIME)
        return x % PRIME, y % PRIME

    x, y = times(factor, BASE, add)
    return (y | (x & 1) << 255).to_bytes(32, "little")


# A real private key is drawn at random
PRIVATE_KEY = hashlib.sha256(b"key").digest()
SCALAR = int.from_bytes(sha512(PRIVATE_KEY)[:32], "little") & (1 << 254) - 8 | 1 << 254
PUBLIC_KEY = multiple(SCALAR)


def sign(message: bytes) -> bytes:
    """Returns the signature of a message."""
    nonce = int.from_bytes(sha512(sha512(PRIVATE_KEY)[32:], message), "little") % ORDER
    commitment = multiple(nonce)
    challenge = int.from_bytes(sha512(commitment, PUBLIC_KEY, message), "little")
    return commitment + ((nonce + challenge * SCALAR) % ORDER).to_bytes(32, "little")


def rows(data: bytes) -> list[str]:
    """Returns the lines of a content in Base64."""
    text = base64.b64encode(data).decode()
    return [text[at : at + 64] for at in range(0, len(text), 64)]


def armor(label: str, *content: str) -> bytes:
    """Returns lines between the two markers of PEM and OpenPGP."""
    return "\n".join([f"-----BEGIN {label}-----", *content, f"-----END {label}-----", ""]).encode()


# Certificates and keys of X.509


ED25519 = der(0x30, bytes.fromhex("06032b6570"))
PUBLIC_KEY_INFORMATION = der(0x30, ED25519, der(3, b"\0", PUBLIC_KEY))
# Version, algorithm, key
PRIVATE_KEY_INFORMATION = der(0x30, b"\2\1\0", ED25519, der(4, der(4, PRIVATE_KEY)))
KEY_IDENTIFIER = hashlib.sha1(PUBLIC_KEY).digest()

# Common name
NAME = der(0x30, der(0x31, der(0x30, bytes.fromhex("0603550403"), der(12, b"Fixture"))))
# Beginning, then no end
DATES = der(23, b"260101000000Z") + der(24, b"99991231235959Z")


def signed(*content: bytes) -> bytes:
    """Returns a content followed by its signature."""
    data = der(0x30, *content)
    return der(0x30, data, ED25519, der(3, b"\0", sign(data)))


def extension(identifier: int, value: bytes, critical: bool = False) -> bytes:
    """Returns an extension of a certificate or of a list of revoked ones."""
    mark = b"\1\1\xff" if critical else b""
    return der(0x30, b"\6\3\x55\x1d" + bytes([identifier]), mark, der(4, value))


# Verifies a certificate that signs itself
verified = command("openssl", "verify", "-x509_strict", "-check_ss_sig", "-trusted", "{}", "{}")


@fixture("other/der_certificate.der", opens=verified)
def der_certificate() -> bytes:
    """A certificate that signs itself, without an end."""
    # The key belongs to an authority, only signs certificates and has an identifier
    extensions = extension(19, der(0x30, b"\1\1\xff"), critical=True)
    extensions += extension(15, b"\3\2\2\4", critical=True) + extension(14, der(4, KEY_IDENTIFIER))
    # Version (3), serial number, algorithm of the signature, issuer, validity, subject, key
    return signed(
        *(der(0xA0, b"\2\1\2"), b"\2\1\1", ED25519, NAME, der(0x30, DATES), NAME),
        *(PUBLIC_KEY_INFORMATION, der(0xA3, der(0x30, extensions))),
    )


@fixture("other/pem_certificate_1.crt", opens=verified)
def pem_certificate() -> bytes:
    """The same certificate as text."""
    return armor("CERTIFICATE", *rows(der_certificate()))


@fixture(
    "other/pem_certificate_2.crt",
    opens=command(
        *("openssl", "x509", "-noout", "-text", "-in", "{}"),
        output="Trusted Uses:\n  TLS Web Server Authentication\nNo Rejected Uses.\nAlias: Fixture",
    ),
)
def pem_certificate_of_openssl() -> bytes:
    """The same certificate with the trust settings of OpenSSL: a use and a name."""
    # Authentication of servers
    uses = der(0x30, bytes.fromhex("06082b06010505070301"))
    settings = der(0x30, uses, der(12, b"Fixture"))
    return armor("TRUSTED CERTIFICATE", *rows(der_certificate() + settings))


@fixture(
    "other/pem_certificate_revocation_list.crl",
    opens=shell(
        "openssl",
        'openssl crl -noout -CAfile "$(dirname "$0")/pem_certificate_1.crt" -in "$0"',
        output="verify OK",
    ),
)
def pem_certificate_revocation_list() -> bytes:
    """An empty list, signed by the certificate."""
    # Key of the signature, number of the list
    extensions = extension(35, der(0x30, der(0x80, KEY_IDENTIFIER))) + extension(20, b"\2\1\1")
    # Version (2), algorithm of the signature, issuer, dates of the list and of the next one
    content = signed(b"\2\1\1", ED25519, NAME, DATES, der(0xA0, der(0x30, extensions)))
    return armor("X509 CRL", *rows(content))


def request(label: str) -> bytes:
    """Returns a request without attributes."""
    # Version (1), subject, key, attributes
    content = signed(b"\2\1\0", NAME, PUBLIC_KEY_INFORMATION, der(0xA0))
    return armor(label, *rows(content))


requested = command("openssl", "req", "-verify", "-noout", "-in", "{}", output="OK")


@fixture("other/pem_certificate_signing_request_1.csr", opens=requested)
def pem_certificate_signing_request() -> bytes:
    """A request for the key below."""
    return request("CERTIFICATE REQUEST")


@fixture("other/pem_certificate_signing_request_2.csr", opens=requested)
def pem_certificate_signing_request_of_java() -> bytes:
    """The same request with the label that Java writes."""
    return request("NEW CERTIFICATE REQUEST")


@fixture(
    "other/pem_private_key_1.key", opens=command("openssl", "pkey", "-check", "-noout", "-in", "{}")
)
def pem_private_key() -> bytes:
    """A private key without a password."""
    return armor("PRIVATE KEY", *rows(PRIVATE_KEY_INFORMATION))


def prefixed(*items: bytes) -> bytes:
    """Returns contents after their sizes, for OpenSSH."""
    return b"".join(pack(">I", len(item)) + item for item in items)


SSH_KEY = prefixed(b"ssh-ed25519", PUBLIC_KEY)


@fixture(
    "other/pem_private_key_2.key",
    # The program refuses the private keys that other users can read
    opens=shell(
        "ssh-keygen",
        'install -m 600 "$0" copy && ssh-keygen -y -f copy',
        output=f"ssh-ed25519 {base64.b64encode(SSH_KEY).decode()} Fixture",
    ),
)
def pem_private_key_of_openssh() -> bytes:
    """The same private key in the format of OpenSSH, without a password."""
    # Twice the same number, which a real key draws at random, then the key and its name
    private = pack(">II", 1, 1) + SSH_KEY + prefixed(PRIVATE_KEY + PUBLIC_KEY, b"Fixture")
    private += bytes(range(1, 1 + -len(private) % 8))
    # Cipher, derivation of its key and options of the latter (none), number of keys
    content = b"openssh-key-v1\0" + prefixed(b"none", b"none", b"") + pack(">I", 1)
    return armor("OPENSSH PRIVATE KEY", *rows(content + prefixed(SSH_KEY, private)))


@fixture(
    "other/pem_private_key_3.key",
    opens=command("openssl", "ec", "-check", "-noout", "-in", "{}", output="EC Key valid."),
)
def pem_private_key_of_openssl() -> bytes:
    """A private key of the curve P-256, after the parameters of the curve, as OpenSSL writes it."""
    prime = 2**256 - 2**224 + 2**192 + 2**96 - 1
    base = (
        0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
        0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5,
    )

    def add(first: Point, second: Point) -> Point:
        (a, b), (c, d) = first, second
        # Slope of the line through both points, or of the tangent
        rise, run = (3 * a * a - 3, 2 * b) if first == second else (d - b, c - a)
        slope = rise * pow(run, -1, prime)
        x = (slope * slope - a - c) % prime
        return x, (slope * (a - x) - b) % prime

    curve = bytes.fromhex("06082a8648ce3d030107")
    x, y = times(int.from_bytes(PRIVATE_KEY), base, add)
    # The public key is a whole point, whose mark is 4
    public = der(3, b"\0\4", x.to_bytes(32), y.to_bytes(32))
    # Version, key, curve, public key
    key = der(0x30, b"\2\1\1", der(4, PRIVATE_KEY), der(0xA0, curve), der(0xA1, public))
    return armor("EC PARAMETERS", *rows(curve)) + armor("EC PRIVATE KEY", *rows(key))


@fixture(
    "other/pem_public_key.pub",
    opens=command("openssl", "pkey", "-pubin", "-pubcheck", "-noout", "-in", "{}"),
)
def pem_public_key() -> bytes:
    """The public key of the certificate."""
    return armor("PUBLIC KEY", *rows(PUBLIC_KEY_INFORMATION))


@fixture(
    "other/privacy_enhanced_mail.pem",
    opens=every(
        command("openssl", "dhparam", "-check", "-noout", "-in", "{}", output="ok"),
        command("openssl", "dhparam", "-text", "-noout", "-in", "{}", output="(768 bit)"),
    ),
)
def privacy_enhanced_mail() -> bytes:
    """Parameters for the key exchange of Diffie and Hellman: the first group of RFC 2409."""
    prime = bytes.fromhex(
        "ffffffffffffffffc90fdaa22168c234c4c6628b80dc1cd129024e088a67cc74"
        "020bbea63b139b22514a08798e3404ddef9519b3cd3a431b302b0a6df25f1437"
        "4fe1356d6d51c245e485b576625e7ec6f44c42e9a63a3620ffffffffffffffff"
    )
    # Prime number, generator
    return armor("DH PARAMETERS", *rows(der(0x30, der(2, b"\0", prime), b"\2\1\2")))


# Decrypts a store whose password is `test`
unlocked = partial(command, "openssl", "pkcs12", "-noenc", "-passin", "pass:test", "-in", "{}")


@fixture(
    "other/pkcs12.p12",
    opens=every(
        unlocked("-nokeys", output=pem_certificate().decode()),
        unlocked("-nocerts", output=pem_private_key().decode()),
        # This program shows the certificate only when it finds that of the key
        command(
            "keytool", "-list", "-v", "-storepass", "test", "-keystore", "{}", output="CN=Fixture"
        ),
    ),
)
def pkcs12() -> bytes:
    """The certificate and its private key, behind the password `test`, from RFC 7292."""

    def rsa(*numbers: int) -> bytes:
        """Returns an identifier from the PKCS documents of RSA."""
        return der(6, bytes.fromhex("2a864886f70d"), bytes(numbers))

    # A real file draws these values at random
    salt, vector, turns = hashlib.md5(b"salt").digest(), hashlib.md5(b"vector").digest(), 2048
    count = der(2, pack(">H", turns))
    key = hashlib.pbkdf2_hmac("sha256", b"test", salt, turns)
    # Derivation of the key (PBKDF2 with HMAC-SHA256), then cipher (AES-256, by chained blocks)
    options = der(0x30, der(4, salt), count, der(0x30, rsa(2, 9), b"\5\0"))
    derivation = der(0x30, rsa(1, 5, 12), options)
    cipher = der(0x30, bytes.fromhex("060960864801650304012a"), der(4, vector))
    algorithm = der(0x30, rsa(1, 5, 13), der(0x30, derivation, cipher))

    def encrypted(data: bytes) -> bytes:
        """Returns data encrypted with AES, each block being mixed with the previous one."""
        padding = 16 - len(data) % 16
        data += bytes([padding]) * padding
        block, result = vector, b""
        for at in range(0, len(data), 16):
            mixed = zip(block, data[at : at + 16], strict=True)
            block = aes_encrypt(key, bytes(a ^ b for a, b in mixed))
            result += block
        return result

    def bag(kind: int, value: bytes) -> bytes:
        """Returns a list of one key (2) or of one certificate (3), linked by the same number."""
        link = der(0x30, rsa(1, 9, 21), der(0x31, der(4, b"\1")))
        return der(0x30, der(0x30, rsa(1, 12, 10, 1, kind), der(0xA0, value), der(0x31, link)))

    def content(kind: int, data: bytes) -> bytes:
        """Returns data (1), or data with its cipher (6), after its type."""
        return der(0x30, rsa(1, 7, kind), der(0xA0, data))

    # Type (X.509) and content of the certificate
    certificate = der(0x30, rsa(1, 9, 22, 1), der(0xA0, der(4, der_certificate())))
    hidden = der(0x80, encrypted(bag(3, certificate)))
    private_key = der(0x30, algorithm, der(4, encrypted(PRIVATE_KEY_INFORMATION)))
    # Version, type of the data that is encrypted, cipher
    first = content(6, der(0x30, b"\2\1\0", der(0x30, rsa(1, 7, 1), algorithm, hidden)))
    contents = der(0x30, first, content(1, der(4, bag(2, private_key))))

    # Key of the authentication, from its purpose, the salt and the password, by blocks of 64 bytes
    secret = b"\3" * 64 + salt * 4 + ("test\0".encode("utf-16-be") * 7)[:64]
    for _ in range(turns):
        secret = hashlib.sha256(secret).digest()
    sha256 = der(0x30, bytes.fromhex("0609608648016503040201"), b"\5\0")
    digest = der(0x30, sha256, der(4, hmac.digest(secret, contents, "sha256")))
    authentication = der(0x30, digest, der(4, salt), count)
    # Version (3), contents, authentication
    return der(0x30, b"\2\1\3", content(1, der(4, contents)), authentication)


# Messages, keys and signatures of OpenPGP, from RFC 9580


def packet(kind: int, *content: bytes) -> bytes:
    """Returns a packet of less than 192 bytes."""
    data = b"".join(content)
    return bytes([0xC0 | kind, len(data)]) + data


def integer(data: bytes) -> bytes:
    """Returns a number after its size in bits, without its first null bits."""
    value = int.from_bytes(data)
    size = value.bit_length()
    return pack(">H", size) + value.to_bytes((size + 7) // 8)


def pgp(label: str, content: bytes) -> bytes:
    """Returns packets as text."""
    return armor(f"PGP {label}", "", *rows(content))


# Version, creation date, algorithm (EdDSA), curve (Ed25519) and point
KEY = pack(">BIB", 4, DATE, 22) + bytes.fromhex("092b06010401da470f01")
KEY += integer(b"\x40" + PUBLIC_KEY)
FRAMED_KEY = b"\x99" + pack(">H", len(KEY)) + KEY
FINGERPRINT = hashlib.sha1(FRAMED_KEY).digest()


def signature(kind: int, content: bytes, usage: bytes = b"") -> bytes:
    """Returns the signature of a file (0), of a text (1) or of the owner of a key (0x13)."""
    # Date, fingerprint and identifier of the key
    details = b"\5\2" + pack(">I", DATE) + b"\x16\x21\4" + FINGERPRINT
    details += b"\x09\x10" + FINGERPRINT[-8:] + usage
    # Version, type, algorithms (EdDSA and SHA-512)
    header = pack(">BBBBH", 4, kind, 22, 10, len(details)) + details
    digest = sha512(content, header, b"\4\xff", pack(">I", len(header)))
    value = sign(digest)
    return packet(2, header, b"\0\0", digest[:2], integer(value[:32]), integer(value[32:]))


OWNER = b"Fixture"
# The key can sign other keys and data
OWNERSHIP = packet(13, OWNER) + signature(
    0x13, FRAMED_KEY + b"\xb4" + pack(">I", len(OWNER)) + OWNER, usage=b"\2\x1b\3"
)


def sequoia(expression: str, output: str) -> Reader:
    """Returns a reader that evaluates Python code with Sequoia.

    `data` is the content of the fixture, `text` the plain text one and `keys` the public key.
    """
    return python(
        "from pysequoia import *; from pathlib import Path; path = Path(path);"
        "data = path.read_bytes(); text = path.with_name('plain_text.txt').read_bytes();"
        "keys = lambda _: [Cert.from_file(str(path.with_name('pgp_public_key_block.asc')))];"
        f"print({expression})",
        "pysequoia",
        output=output,
    )


@fixture(
    "other/pgp_message.asc",
    opens=sequoia("decrypt(data, passwords=['test']).bytes", output="Hello"),
)
def pgp_message() -> bytes:
    """A word encrypted with the password `test`."""
    # A real message draws these values at random
    salt, prefix = b"fixture!", hashlib.sha256(b"prefix").digest()[:16]
    # The key is a digest of the first 1,024 bytes of the repeated salt and password
    key = hashlib.sha256(((salt + b"test") * 86)[:1024]).digest()[:16]
    # Format (binary), no name, no date
    data = prefix + prefix[-2:] + packet(11, b"b\0", zeros(4), b"Hello\n") + b"\xd3\x14"
    data += hashlib.sha1(data).digest()
    block, encrypted = zeros(16), b""
    for at in range(0, len(data), 16):
        block = bytes(
            a ^ b for a, b in zip(data[at : at + 16], aes_encrypt(key, block), strict=False)
        )
        encrypted += block
    # Version, cipher (AES-128), derivation of the key (salted and iterated, with SHA-256)
    session = packet(3, b"\4\7\3\x08", salt, b"\0")
    return pgp("MESSAGE", session + packet(18, b"\1", encrypted))


@fixture(
    "other/pgp_private_key_block.asc",
    opens=sequoia("verify(sign(Tsk.from_bytes(data).signer(), text), keys).bytes", output="Hello"),
)
def pgp_private_key_block() -> bytes:
    """A private key without a password."""
    secret = integer(PRIVATE_KEY)
    key = packet(5, KEY, b"\0", secret, pack(">H", sum(secret)))
    return pgp("PRIVATE KEY BLOCK", key + OWNERSHIP)


@fixture(
    "other/pgp_public_key_block.asc",
    opens=sequoia("Cert.from_bytes(data).user_ids", output="Fixture"),
)
def pgp_public_key_block() -> bytes:
    """The public key of the signatures."""
    return pgp("PUBLIC KEY BLOCK", packet(6, KEY) + OWNERSHIP)


@fixture(
    "other/pgp_signature.asc",
    opens=sequoia("verify(text, keys, signature=Sig.from_bytes(data)).valid_sigs", output="Valid"),
)
def pgp_signature() -> bytes:
    """The signature of the plain text fixture."""
    return pgp("SIGNATURE", signature(0, plain_text()))


@fixture("other/pgp_signed_message.asc", opens=sequoia("verify(data, keys).bytes", output="Hello"))
def pgp_signed_message() -> bytes:
    """A word followed by its signature."""
    message = b"-----BEGIN PGP SIGNED MESSAGE-----\nHash: SHA512\n\nHello\n"
    return message + pgp("SIGNATURE", signature(1, b"Hello"))
