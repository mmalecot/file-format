"""Geospatial data."""

import json
from functools import partial
from itertools import accumulate
from pathlib import Path
from shutil import copy
from tempfile import TemporaryDirectory
from zlib import crc32

from containers import (
    CREATOR,
    DATE,
    XML,
    align,
    bits,
    deflate,
    pack,
    png,
    reflected_crc,
    zeros,
    zip_file,
)
from data import (
    flat,
    flat_table,
    hdf5_attribute,
    hdf5_file,
    hdf5_group,
    hdf5_integer,
    hdf5_label,
    hdf5_object,
    hdf5_text,
    hdf5_values,
)
from package import message
from readers import command, every, python
from registry import Reader, fixture

# Position written in every format, in degrees, which each of them can represent exactly
LATITUDE, LONGITUDE = 45.0, 22.5

TIME = "2026-01-01T00:00:00Z"


def valid(schema: str, validation: str = "strict") -> Reader:
    """Returns a reader that validates an XML document with its schema.

    `validation` tells how the schema itself is validated.
    """
    return python(
        "import xmlschema;"
        f"xmlschema.XMLSchema({schema!r}, validation={validation!r}).validate(path);"
        "print('valid')",
        "xmlschema",
        output="valid",
    )


@fixture(
    "geospatial/flexible_and_interoperable_data_transfer.fit",
    opens=python(
        "from garmin_fit_sdk import Decoder, Stream;"
        "messages, errors = Decoder(Stream.from_file(path)).read();"
        "print(messages['record_mesgs'][0]['position_lat'], errors)",
        "garmin-fit-sdk",
        output="536870912 []",
    ),
)
def flexible_and_interoperable_data_transfer() -> bytes:
    """An activity with a single position."""
    date = DATE - 631_065_600  # Since 1989-12-31
    # Numbers of the messages, then number, type and value of their fields
    messages = {
        # File: kind (activity), maker (none, in development), product, date
        0: [(0, "B", 4), (1, "H", 255), (2, "H", 0), (4, "I", date)],
        # Record: date, latitude, longitude
        20: [(253, "I", date), (0, "i", LATITUDE), (1, "i", LONGITUDE)],
        # Lap: date, start, durations with the pauses and without them
        19: [(253, "I", date), (2, "I", date), (7, "I", 0), (8, "I", 0)],
        # Session: the same fields, first lap, number of laps
        18: [
            (253, "I", date),
            (2, "I", date),
            (7, "I", 0),
            (8, "I", 0),
            (25, "H", 0),
            (26, "H", 1),
        ],
        # Activity: date, number of sessions, kind (manual), event (activity), its kind (stop)
        34: [(253, "I", date), (1, "H", 1), (2, "B", 0), (3, "B", 26), (4, "B", 1)],
    }
    kinds = {"B": 0, "H": 0x84, "i": 0x85, "I": 0x86}

    def check(data: bytes) -> bytes:
        return pack("<H", reflected_crc(data, 0xA001))

    records = b""
    for number, fields in messages.items():
        definition, data = b"", b"\0"
        for field, kind, value in fields:
            # Angles are fractions of a half-turn
            content = pack(f"<{kind}", int(value * 2**31 / 180) if kind == "i" else value)
            definition += bytes([field, len(content), kinds[kind]])
            data += content
        # Kind (definition), byte order (little-endian), number of the message and of its fields
        records += b"\x40\0\0" + pack("<HB", number, len(fields)) + definition + data
    # Size of the header, versions of the protocol and of the messages, size of the records
    header = pack("<BBHI", 14, 0x10, 21000, len(records)) + b".FIT"
    file = header + check(header) + records
    return file + check(file)


def geography_markup_language(version: str = "") -> str:
    """Returns the observation of a point, in version 3.1 or in a later one."""
    # Every object of the later versions needs an identifier
    names = [f' gml:id="i{index}"' if version else "" for index in range(4)]
    # Latitude, then longitude, in the order of the reference system
    point = f'<gml:Point{names[2]} srsName="urn:ogc:def:crs:EPSG::4326">'
    point += f"<gml:pos>{LATITUDE} {LONGITUDE}</gml:pos></gml:Point>"
    instant = f"<gml:timePosition>{TIME}</gml:timePosition>"
    return (
        f'<gml:FeatureCollection xmlns:gml="http://www.opengis.net/gml{version}"{names[0]}>'
        f"<gml:featureMember><gml:Observation{names[1]}><gml:location>{point}</gml:location>"
        f"<gml:validTime><gml:TimeInstant{names[3]}>{instant}</gml:TimeInstant></gml:validTime>"
        "<gml:resultOf/></gml:Observation></gml:featureMember></gml:FeatureCollection>"
    )


@fixture(
    "geospatial/geography_markup_language_1.gml",
    # The official schema has a type that breaks the rules of the schemas
    opens=valid("http://schemas.opengis.net/gml/3.1.1/base/gml.xsd", "lax"),
)
def geography_markup_language_without_declaration() -> bytes:
    """A point in version 3.1, without XML declaration."""
    return geography_markup_language().encode()


@fixture(
    "geospatial/geography_markup_language_2.gml",
    opens=valid("http://schemas.opengis.net/gml/3.2.1/gml.xsd"),
)
def geography_markup_language_with_declaration() -> bytes:
    """A point in version 3.2, with an XML declaration."""
    return (XML + geography_markup_language("/3.2")).encode()


def gps_exchange_format(version: str) -> str:
    """Returns a point."""
    namespace = f"http://www.topografix.com/GPX/{version.replace('.', '/')}"
    return (
        f'<gpx version="{version}" creator="{CREATOR}" xmlns="{namespace}">'
        f'<wpt lat="{LATITUDE}" lon="{LONGITUDE}"><name>Fixture</name></wpt></gpx>'
    )


@fixture(
    "geospatial/gps_exchange_format_1.gpx", opens=valid("http://www.topografix.com/GPX/1/1/gpx.xsd")
)
def gps_exchange_format_without_declaration() -> bytes:
    """A point in version 1.1, without XML declaration."""
    return gps_exchange_format("1.1").encode()


@fixture(
    "geospatial/gps_exchange_format_2.gpx", opens=valid("http://www.topografix.com/GPX/1/0/gpx.xsd")
)
def gps_exchange_format_with_declaration() -> bytes:
    """A point in version 1.0, with an XML declaration."""
    return (XML + gps_exchange_format("1.0")).encode()


def keyhole_markup_language(namespace: str) -> str:
    """Returns a point."""
    place = f"<Point><coordinates>{LONGITUDE},{LATITUDE}</coordinates></Point>"
    return f'<kml xmlns="{namespace}"><Placemark><name>Fixture</name>{place}</Placemark></kml>'


KML = "http://www.opengis.net/kml/2.2"
valid_kml = valid("http://schemas.opengis.net/kml/2.2.0/ogckml22.xsd")


@fixture("geospatial/keyhole_markup_language_1.kml", opens=valid_kml)
def keyhole_markup_language_without_declaration() -> bytes:
    """A point, without XML declaration."""
    return keyhole_markup_language(KML).encode()


@fixture("geospatial/keyhole_markup_language_2.kml", opens=valid_kml)
def keyhole_markup_language_with_declaration() -> bytes:
    """A point, with an XML declaration."""
    return (XML + keyhole_markup_language(KML)).encode()


@fixture(
    "geospatial/keyhole_markup_language_3.kml",
    opens=valid("https://developers.google.com/kml/schema/kml21.xsd"),
)
def keyhole_markup_language_of_google() -> bytes:
    """A point in version 2.1, which comes before the standard and has another namespace."""
    return (XML + keyhole_markup_language("http://earth.google.com/kml/2.1")).encode()


# Looks for the point that a file contains with GDAL
located = python(
    "import pyogrio; print(pyogrio.read_info(path, force_total_bounds=True)['total_bounds'])",
    "pyogrio",
    output=f"({LONGITUDE}, {LATITUDE}, {LONGITUDE}, {LATITUDE})",
)


@fixture("geospatial/keyhole_markup_language_zip_1.kmz", opens=located)
def keyhole_markup_language_zip() -> bytes:
    """A point."""
    return zip_file({"doc.kml": keyhole_markup_language_with_declaration()})


@fixture("geospatial/keyhole_markup_language_zip_2.kmz", opens=located)
def keyhole_markup_language_zip_with_another_name() -> bytes:
    """The same point, in a document whose name is not the usual one."""
    return zip_file({"fixture.kml": keyhole_markup_language_with_declaration()})


@fixture(
    "geospatial/pmtiles.pmtiles",
    opens=every(
        python(
            "import io; from PIL import Image; from pmtiles.reader import MmapSource, Reader;"
            "tile = Reader(MmapSource(open(path, 'rb'))).get(0, 0, 0);"
            "image = Image.open(io.BytesIO(tile)); image.load(); print(image.format)",
            *("pillow", "pmtiles"),
            output="PNG",
        ),
        command("pmtiles", "verify", "{}", output="Completed verify"),
    ),
)
def pmtiles() -> bytes:
    """A map of the world made of a single tile, which is a gray pixel."""

    def gzip(data: bytes) -> bytes:
        """Returns a stream without date, from an unknown system and without compression."""
        header = b"\x1f\x8b\x08" + zeros(6) + b"\xff"
        return header + deflate(data) + pack("<II", crc32(data), len(data))

    tile = png()
    # Number of tiles, then number, repetitions, size and position more one of the only one
    sections = gzip(bytes([1, 0, 1, len(tile), 1])), gzip(b"{}"), b"", tile
    # Version, positions and sizes of the directory, the metadata, other directories and the tile
    header, position = b"PMTiles\3", 127
    for section in sections:
        header += pack("<QQ", position, len(section))
        position += len(section)
    # Numbers of tiles, sorted, compressions (gzip and none), kind (PNG), first and last zooms
    header += pack("<QQQBBBBBB", 1, 1, 1, 1, 2, 1, 2, 0, 0)
    # West, south, east and north, in units of 100 nanodegrees, then zoom and position of the center
    header += pack("<iiiiBii", -1_800_000_000, -850_511_287, 1_800_000_000, 850_511_287, 0, 0, 0)
    return header + b"".join(sections)


@fixture(
    "geospatial/shapefile.shp",
    opens=python(
        "import shapefile; print(shapefile.Reader(shp=open(path, 'rb')).shapes()[0].points)",
        "pyshp",
        output="[(22.5, 45.0)]",
    ),
)
def shapefile() -> bytes:
    """A point."""
    # Number, size in 16-bit words, type (point), coordinates
    record = pack(">II", 1, 10) + pack("<Idd", 1, LONGITUDE, LATITUDE)
    # Signature, size in 16-bit words, version, type, box, ranges of the unused dimensions
    header = pack(">I", 9994) + zeros(20) + pack(">I", (100 + len(record)) // 2)
    header += pack("<IIdddd", 1000, 1, *(LONGITUDE, LATITUDE) * 2) + zeros(32)
    return header + record


type Row = tuple[bytes | float | int | str | None, ...]
type Table = tuple[str, dict[int, Row], list[list[int]]]


def database(identifier: bytes, version: int, tables: dict[str, Table | str]) -> bytes:
    """Returns an SQLite database that belongs to an application, in a version of its format.

    A table has the definition of its columns, its rows with their numbers, and the ranks of the
    columns in each index that its constraints imply. A view only has its query.
    """
    size = 512

    def number(value: int) -> bytes:
        """Returns a number by groups of 7 bits, from the most to the least significant ones."""
        if value == -1:  # All its 64 bits are set
            return b"\xff" * 9
        data = bytes([value & 0x7F])
        while value := value >> 7:
            data = bytes([value & 0x7F | 0x80]) + data
        return data

    def record(*values: bytes | float | int | str | None) -> bytes:
        """Returns values after the size and the content of the list of their types."""
        types = body = b""
        for value in values:
            match value:
                case None:
                    kind, data = 0, b""
                case int():
                    kind, data = 4, pack(">i", value)
                case float():
                    kind, data = 7, pack(">d", value)
                case str():
                    kind, data = 2 * len(value) + 13, value.encode()
                case _:
                    kind, data = 2 * len(value) + 12, value
            types += number(kind)
            body += data
        return number(len(types) + 1) + types + body

    def rows(values: dict[int, Row]) -> list[bytes]:
        records = {rank: record(*row) for rank, row in values.items()}
        return [number(len(data)) + number(rank) + data for rank, data in records.items()]

    def page(kind: int, cells: list[bytes], start: bytes = b"", last: bytes = b"") -> bytes:
        """Returns a page after a possible start, with the last child of a page that has some."""
        content = b"".join(reversed(cells))
        # Kind, no free block, number of cells, start of their content, no fragment, positions
        data = start + pack(">BHHHB", kind, 0, len(cells), size - len(content), 0) + last
        data += b"".join(pack(">H", size - end) for end in accumulate(map(len, cells)))
        return data.ljust(size - len(content), b"\0") + content

    schema: list[Row] = []
    pages: list[bytes] = []
    for name, table in tables.items():
        if isinstance(table, str):
            schema.append(("view", name, name, 0, f"CREATE VIEW {name} AS {table}"))
            continue
        columns, content, indexes = table
        pages.append(page(13, rows(content)))
        schema.append(("table", name, name, len(pages) + 1, f"CREATE TABLE {name}({columns})"))
        for rank, index in enumerate(indexes, 1):
            entries = [record(*(row[at] for at in index), key) for key, row in content.items()]
            pages.append(page(10, [number(len(entry)) + entry for entry in entries]))
            schema.append(("index", f"sqlite_autoindex_{name}_{rank}", name, len(pages) + 1, None))
    kind, cells, last = 13, rows(dict(enumerate(schema, 1))), b""
    # A position of 2 bytes comes with each cell, after 108 bytes in the first page and 8 elsewhere
    if sum(len(cell) + 2 for cell in cells) > size - 108:
        groups: list[list[bytes]] = [[]]
        for cell in cells:
            if sum(len(other) + 2 for other in (*groups[-1], cell)) > size - 8:
                groups.append([])
            groups[-1].append(cell)
        # Page and last row of each child
        children = [
            pack(">I", len(pages) + rank) + number(end)
            for rank, end in enumerate(accumulate(map(len, groups)), 2)
        ]
        pages += [page(13, group) for group in groups]
        kind, cells, last = 5, children[:-1], children[-1][:4]
    # Size of the pages, versions, reserved space, fractions of the payload
    header = b"SQLite format 3\0" + pack(">HBBBBBB", size, 1, 1, 0, 64, 32, 32)
    # Changes, pages, free list, version and format of the schema, cache, vacuum, encoding (UTF-8)
    header += pack(">9I", 1, len(pages) + 1, 0, 0, 1, 4, 0, 0, 1)
    # Version for the application, no vacuum, application, changes and version of the library
    header += pack(">II", version, 0) + identifier + zeros(20) + pack(">II", 1, 3_045_000)
    return page(kind, cells, header, last) + b"".join(pages)


# Checks the requirements of the standard with the validator of GDAL
conforming = command(
    *("uv", "run", "--quiet", "--no-project"),
    "https://raw.githubusercontent.com/OSGeo/gdal/v3.12.4/swig/python/gdal-utils/osgeo_utils/"
    "samples/validate_gpkg.py",
    *("-k", "{}"),
)


def geopackage(identifier: bytes, version: int = 0) -> bytes:
    """Returns a point."""
    system = "REFERENCES gpkg_spatial_ref_sys(srs_id)"
    definition = (
        'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],'
        'PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433],AUTHORITY["EPSG","4326"]]'
    )
    # Version, flags (little-endian order), reference system, then the Well-Known Binary: order,
    # kind (point), coordinates
    point = b"GP" + pack("<BBiBIdd", 0, 1, 4326, 1, 1, LONGITUDE, LATITUDE)
    box = LONGITUDE, LATITUDE, LONGITUDE, LATITUDE
    return database(
        identifier,
        version,
        {
            "gpkg_spatial_ref_sys": (
                "srs_name TEXT NOT NULL,srs_id INTEGER NOT NULL PRIMARY KEY,"
                "organization TEXT NOT NULL,organization_coordsys_id INTEGER NOT NULL,"
                "definition TEXT NOT NULL,description TEXT",
                {
                    -1: ("Undefined cartesian", None, "NONE", -1, "undefined", None),
                    0: ("Undefined geographic", None, "NONE", 0, "undefined", None),
                    4326: ("WGS 84", None, "EPSG", 4326, definition, None),
                },
                [],
            ),
            "gpkg_contents": (
                "table_name TEXT NOT NULL PRIMARY KEY,data_type TEXT NOT NULL,"
                "identifier TEXT UNIQUE,description TEXT DEFAULT '',last_change DATETIME NOT NULL "
                "DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),min_x DOUBLE,min_y DOUBLE,"
                f"max_x DOUBLE,max_y DOUBLE,srs_id INTEGER,FOREIGN KEY(srs_id){system}",
                {1: ("fixture", "features", "Fixture", "", f"{TIME[:-1]}.000Z", *box, 4326)},
                [[0], [2]],
            ),
            "gpkg_geometry_columns": (
                "table_name TEXT NOT NULL,column_name TEXT NOT NULL,"
                "geometry_type_name TEXT NOT NULL,srs_id INTEGER NOT NULL,z TINYINT NOT NULL,"
                "m TINYINT NOT NULL,PRIMARY KEY(table_name,column_name),UNIQUE(table_name),"
                "FOREIGN KEY(table_name)REFERENCES gpkg_contents(table_name),"
                f"FOREIGN KEY(srs_id){system}",
                {1: ("fixture", "geometry", "POINT", 4326, 0, 0)},
                [[0, 1], [0]],
            ),
            "fixture": (
                "id INTEGER PRIMARY KEY AUTOINCREMENT,geometry POINT",
                {1: (None, point)},
                [],
            ),
            "sqlite_sequence": ("name,seq", {1: ("fixture", 1)}, []),
        },
    )


@fixture("geospatial/geopackage_1.gpkg", opens=every(conforming, located))
def geopackage_of_version_1_0() -> bytes:
    """A point in version 1.0.

    The format needs five tables and four indexes, each of which takes a page of 512 bytes at least,
    and their definitions take five other ones.
    """
    return geopackage(b"GP10")


@fixture("geospatial/geopackage_2.gpkg", opens=every(conforming, located))
def geopackage_of_version_1_3() -> bytes:
    """The same point in version 1.3, whose number has a field of its own since version 1.2."""
    return geopackage(b"GPKG", 10300)


# Decodes the only tile, whose gray gets three colors and an opacity
tiled = python(
    "import rasterio; map = rasterio.open(path);"
    "print(map.driver, map.crs, map.read().ravel().tolist())",
    "rasterio",
    output="MBTiles EPSG:3857 [0, 0, 0, 255]",
)


def mbtiles(identifier: bytes, name: str, **views: str) -> bytes:
    """Returns a map of the world, whose only tile is a gray pixel in a table of the given name."""
    metadata = {1: ("name", "Fixture"), 2: ("format", "png")}
    columns = "zoom_level integer,tile_column integer,tile_row integer,tile_data blob"
    tables = {
        "metadata": ("name text,value text", metadata, []),
        name: (columns, {1: (0, 0, 0, png())}, []),
    }
    return database(identifier, 0, tables | views)


@fixture("geospatial/mbtiles_1.mbtiles", opens=tiled)
def mbtiles_with_identifier() -> bytes:
    """A map of the world, with the optional identifier that SQLite assigned to the format."""
    return mbtiles(b"MPBX", "tiles")


@fixture("geospatial/mbtiles_2.mbtiles", opens=tiled)
def mbtiles_without_identifier() -> bytes:
    """The same map without this identifier and with a view of its tiles, as Tippecanoe does."""
    return mbtiles(zeros(4), "images", tiles="SELECT * FROM images")


POINT = {"type": "Point", "coordinates": [LONGITUDE, LATITUDE]}
PROPERTIES = {"name": "Fixture"}


@fixture(
    "geospatial/geojson.geojson",
    opens=every(
        command(
            *("uvx", "check-jsonschema", "--schemafile", "https://geojson.org/schema/GeoJSON.json"),
            "{}",
        ),
        located,
    ),
)
def geojson() -> bytes:
    """A point."""
    feature = {"type": "Feature", "geometry": POINT, "properties": PROPERTIES}
    return json.dumps({"type": "FeatureCollection", "features": [feature]}).encode()


@fixture(
    "geospatial/topojson.topojson",
    opens=command(
        *("bun", "-e"),
        "import {feature} from 'topojson-client'; import {readFileSync} from 'fs';"
        "const topology = JSON.parse(readFileSync(process.argv[1], 'utf8'));"
        "console.log(JSON.stringify(feature(topology, 'fixture')))",
        "{}",
        output='"geometry":{"type":"Point","coordinates":[22.5,45]}',
    ),
)
def topojson() -> bytes:
    """A point, which shares no line with another object."""
    objects = {"fixture": POINT | {"properties": PROPERTIES}}
    return json.dumps({"type": "Topology", "objects": objects, "arcs": []}).encode()


# Reads the only node of a map
mapped = python(
    "import osmium\n"
    "for node in osmium.FileProcessor(path): print(node.id, node.location, dict(node.tags))",
    "osmium",
    output="1 22.5000000/45.0000000 {'name': 'Fixture'}",
)


@fixture("geospatial/openstreetmap_xml.osm", opens=mapped)
def openstreetmap_xml() -> bytes:
    """A point."""
    return (
        f'{XML}<osm version="0.6" generator="{CREATOR}">'
        f'<node id="1" version="1" lat="{LATITUDE}" lon="{LONGITUDE}">'
        '<tag k="name" v="Fixture"/></node></osm>'
    ).encode()


@fixture("geospatial/openstreetmap_protocolbuffer_binary_format.pbf", opens=mapped)
def openstreetmap_protocolbuffer_binary_format() -> bytes:
    """A point, in blocks that are not compressed."""

    def block(kind: str, content: bytes) -> bytes:
        blob = message((1, content))
        header = message((1, kind), (3, len(blob)))
        return pack(">I", len(header)) + header + blob

    texts = message((1, ""), (1, "name"), (1, "Fixture"))
    # The numbers are doubled because signed ones alternate, and the unit is 100 nanodegrees
    latitude, longitude = (int(angle * 2e7) for angle in (LATITUDE, LONGITUDE))
    # Identifier, ranks of the key and of its value among the texts, coordinates
    node = message((1, 2), (2, b"\1"), (3, b"\2"), (8, latitude), (9, longitude))
    header = message((4, "OsmSchema-V0.6"), (16, CREATOR))
    return block("OSMHeader", header) + block(
        "OSMData", message((1, texts), (2, message((1, node))))
    )


def arithmetic(*symbols: tuple[int, int]) -> bytes:
    """Returns symbols compressed by the arithmetic coder of LASzip.

    Each symbol comes with the size of its alphabet, whose symbols are equally likely at first.
    """
    first, length, size = 0, (1 << 32) - 1, 4
    for symbol, count in symbols:
        # Limits of the symbol in the interval, which is cut into 32,768 parts
        step, part = (1 << 31) // count, length >> 15
        start, end = (part * (step * rank >> 16) for rank in (symbol, symbol + 1))
        first, length = first + start, (length if symbol + 1 == count else end) - start
        while length < 1 << 24:
            first, length, size = first << 8, length << 8, size + 1
    # Any number of the interval, here one that ends with null bytes
    return ((first >> 24) + 1 << 24).to_bytes(size)


def laser(compressed: bool) -> bytes:
    """Returns a cloud of one point, which LASzip can compress."""
    place, unit = (LONGITUDE, LATITUDE, 42), 0.5

    def record(owner: str, number: int, data: bytes) -> bytes:
        # Reserved field, owner, number, size, description
        return pack("<H16sHH32x", 0, owner.encode(), number, len(data)) + data

    # Coordinates, intensity, rank and number of returns of the pulse, class (none), angle, free
    # field, source
    point = pack("<3iH4BH", *(int(value / unit) for value in place), 0, 1 | 1 << 3, 0, 0, 0, 0)
    # Version of the keys and their number, then kind of the system (geographic) and its code
    keys = pack("<12H", 1, 1, 0, 2, 1024, 0, 1, 2, 2048, 0, 1, 4326)
    records = [record("LASF_Projection", 34735, keys)]
    if compressed:
        # Method (chunks of points), coder (arithmetic), version, options, points in a chunk,
        # unused fields, number of items, then type (point), size and version of the only one
        fields = pack("<HHBBHIIqqH", 2, 0, 3, 5, 0, 0, 50000, -1, -1, 1)
        records.append(record("laszip encoded", 22204, fields + pack("<3H", 6, len(point), 2)))
    start = 227 + sum(map(len, records))
    points = point
    if compressed:
        # The first point is not compressed, and there is no other one
        chunk = point + arithmetic()
        # Sizes of the chunks: number of bits of the size less one, then this value
        size = len(chunk) - 1
        width = size.bit_length()
        table = arithmetic((width, 33), (size, 1 << width))
        # Position of the table, chunk, then the table: version, number of chunks, sizes
        points = pack("<q", start + 8 + len(chunk)) + chunk + pack("<II", 0, 1) + table

    # Signature, source, encoding of the dates, project (none), version
    header = b"LASF" + pack("<HH16xBB", 0, 0, 1, 2)
    # System, program, day and year, size of the header, position of the points, number of records
    header += pack("<32s32sHHHII", b"OTHER", CREATOR.encode(), 1, 2026, 227, start, len(records))
    # Format of the points, whose last bit marks the compressed ones, their size and their number,
    # in total then by rank of return
    header += pack("<BHI5I", compressed << 7, len(point), 1, 1, 0, 0, 0, 0)
    # Units, offsets, then highest and lowest values of the coordinates
    header += pack("<12d", *[unit] * 3, *[0] * 3, *(value for value in place for _ in range(2)))
    return header + b"".join(records) + points


# Decompresses the points with LASzip, the library of the author of the format
for name, compressed in (("laser.las", False), ("laszip.laz", True)):
    fixture(
        f"geospatial/{name}",
        opens=python(
            "import laspy; cloud = laspy.read(path); header = cloud.header;"
            "print(header.version, header.parse_crs(), cloud.xyz.tolist())",
            "laspy[laszip,pyproj]",
            output=f"1.2 EPSG:4326 [[{LONGITUDE}, {LATITUDE}, 42.0]]",
        ),
    )(partial(laser, compressed))


@fixture("geospatial/flatgeobuf.fgb", opens=located)
def flatgeobuf() -> bytes:
    """A point, without spatial index."""

    def text(value: bytes) -> bytes:
        return flat(pack("<I", len(value)) + value + b"\0")

    def sized(table: bytes) -> bytes:
        """Returns a table after the size of what follows and its position."""
        data = align(pack("<III", 0, 8, 0) + table, 8)
        return pack("<I", len(data) - 4) + data[4:]

    # Name, type (text)
    column = flat_table([text(b"name")], b"\x0b")
    columns = flat(pack("<II", 1, 0), {4: column})
    # Default organization (EPSG), code
    system = flat_table(None, pack("<i", 4326))
    # Name, geometry (point), columns, number of points, no index, reference system
    header = flat_table(
        *([text(b"fixture")], None, b"\1", *[None] * 4, [columns]),
        *(pack("<Q", 1), pack("<H", 0), [system]),
    )
    geometry = flat_table(None, [flat(pack("<Idd", 2, LONGITUDE, LATITUDE))])
    # Rank of the column, size and content of the text
    properties = pack("<HI", 0, 7) + b"Fixture"
    point = flat_table([geometry], [flat(pack("<I", len(properties)) + properties)])
    return b"fgb\3fgb\1" + sized(header) + sized(point)


def with_rows(path: Path) -> None:
    """Opens a table next to the file of its rows, which is made on purpose."""
    # Version (dBASE III), date, number of rows, sizes of the header and of a row
    rows = pack("<B3BIHH20x", 3, 126, 1, 1, 1, 65, 8)
    # Name, type (text) and width of the column, end of the header, row that is not deleted
    rows += pack("<11sc4xB15x", b"name", b"C", 7) + b"\r Fixture"
    with TemporaryDirectory() as directory:
        Path(directory, f"{path.stem}.dat").write_bytes(rows)
        python(
            "import pyogrio; print(pyogrio.raw.read(path)[3][0])", "pyogrio", output="['Fixture']"
        )(Path(copy(path, directory)))


@fixture("geospatial/mapinfo_table.tab", opens=with_rows)
def mapinfo_table() -> bytes:
    """A table with a text and without map, whose rows are in another file."""
    return b"""\
!table
!version 300
!charset WindowsLatin1

Definition Table
  Type NATIVE Charset "WindowsLatin1"
  Fields 1
    name Char (7) ;
"""


@fixture("geospatial/mapinfo_interchange_format.mif", opens=located)
def mapinfo_interchange_format() -> bytes:
    """A point, whose name is blank without the optional file of the texts."""
    return f"""\
Version 300
Charset "WindowsLatin1"
Columns 1
  name Char(7)
Data

Point {LONGITUDE} {LATITUDE}
""".encode()


@fixture(
    "geospatial/gdal_virtual_format_1.vrt",
    opens=python(
        "import rasterio; map = rasterio.open(path);"
        "print(map.driver, map.crs, map.read().tolist(), map.lnglat())",
        "rasterio",
        output=f"VRT EPSG:4326 [[[42]]] ({LONGITUDE}, {LATITUDE})",
    ),
)
def gdal_virtual_format() -> bytes:
    """The gray pixel of the PNG fixture, whose value it changes from 0 to 42."""
    return f"""\
<VRTDataset rasterXSize="1" rasterYSize="1">
  <SRS>EPSG:4326</SRS>
  <GeoTransform>{LONGITUDE - 0.5}, 1, 0, {LATITUDE + 0.5}, 0, -1</GeoTransform>
  <VRTRasterBand dataType="Byte" band="1">
    <ComplexSource>
      <SourceFilename relativeToVRT="1">../image/portable_network_graphics.png</SourceFilename>
      <ScaleOffset>42</ScaleOffset>
    </ComplexSource>
  </VRTRasterBand>
</VRTDataset>
""".encode()


@fixture("geospatial/gdal_virtual_format_2.vrt", opens=located)
def gdal_virtual_format_of_vectors() -> bytes:
    """A point, written as GeoJSON in place of the name of a file."""
    return f"""\
<OGRVRTDataSource>
  <OGRVRTLayer name="fixture">
    <SrcDataSource>{json.dumps(POINT)}</SrcDataSource>
    <SrcLayer>OGRGeoJSON</SrcLayer>
  </OGRVRTLayer>
</OGRVRTDataSource>
""".encode()


# Opens a project with QGIS, whose image of 800 MB should be pulled before: a reader has 3 minutes
titled = command(
    *("docker", "run", "--rm", "--network", "none", "--volume", "{}:{}:ro"),
    *("--env", "QT_QPA_PLATFORM=offscreen", "qgis/qgis:3.44.17", "python3", "-c"),
    """
import sys
from qgis.core import QgsApplication, QgsProject
application = QgsApplication([], False)
application.initQgis()
project = QgsProject.instance()
print(project.read(sys.argv[1]), project.title(), len(project.mapLayers()))
application.exitQgis()
""",
    "{}",
    output="True Fixture 0\n",
)


@fixture("geospatial/qgis_project.qgs", opens=titled)
def qgis_project() -> bytes:
    """A project with a title and no layer."""
    return b"""\
<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis projectname="Fixture" version="3.44.17-Solothurn">
  <title>Fixture</title>
</qgis>
"""


@fixture("geospatial/qgis_project_zip.qgz", opens=titled)
def qgis_project_zip() -> bytes:
    """The same project."""
    return zip_file({"fixture.qgs": qgis_project()})


def training_center_xml() -> str:
    """Returns an activity with a single position."""
    position = (
        f"<LatitudeDegrees>{LATITUDE}</LatitudeDegrees>"
        f"<LongitudeDegrees>{LONGITUDE}</LongitudeDegrees>"
    )
    point = f"<Trackpoint><Time>{TIME}</Time><Position>{position}</Position></Trackpoint>"
    return (
        '<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2">'
        f'<Activities><Activity Sport="Other"><Id>{TIME}</Id><Lap StartTime="{TIME}">'
        "<TotalTimeSeconds>0</TotalTimeSeconds><DistanceMeters>0</DistanceMeters>"
        "<Calories>0</Calories><Intensity>Active</Intensity><TriggerMethod>Manual</TriggerMethod>"
        f"<Track>{point}</Track></Lap></Activity></Activities></TrainingCenterDatabase>"
    )


valid_tcx = valid("https://www8.garmin.com/xmlschemas/TrainingCenterDatabasev2.xsd")


@fixture("geospatial/training_center_xml_1.tcx", opens=valid_tcx)
def training_center_xml_without_declaration() -> bytes:
    """An activity with a single position, without XML declaration."""
    return training_center_xml().encode()


@fixture("geospatial/training_center_xml_2.tcx", opens=valid_tcx)
def training_center_xml_with_declaration() -> bytes:
    """An activity with a single position, with an XML declaration."""
    return (XML + training_center_xml()).encode()


# Elements of the standard ISO 19139, whose names are paths
type Elements = dict[str, "Elements | list[Elements] | float | str"]


def iso_19139(elements: Elements) -> str:
    """Returns the XML of a description, where the names of the lists of codes end with `Code`."""
    # Two of these lists are only types, without the attributes of the others
    others = "gmd:MD_PixelOrientationCode", "gmd:MD_TopicCategoryCode"
    document = ""
    for path, contents in elements.items():
        names = [name if ":" in name else f"gmd:{name}" for name in path.split("/")]
        for content in contents if isinstance(contents, list) else [contents]:
            text = iso_19139(content) if isinstance(content, dict) else str(content)
            attributes = {"gco:Measure": ' uom="degree"', "gml:Point": ' gml:id="nodes"'}
            if names[-1].endswith("Code") and names[-1] not in others:
                codes = f"gmxCodelists.xml#{names[-1].split(':')[1]}"
                attributes[names[-1]] = f' codeList="{codes}" codeListValue="{text}"'
            for name in reversed(names):
                text = f"<{name}{attributes.get(name, '')}>{text}</{name}>"
            document += text
    return document


def bathymetric_metadata() -> str:
    """Returns the description of a grid of one node, with the elements that BAG requires."""
    systems = (
        'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],'
        'PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]]',
        'VERT_CS["Mean sea level",VERT_DATUM["Mean sea level",2005],UNIT["metre",1]]',
    )
    text = "/gco:CharacterString"
    place = f"{LONGITUDE},{LATITUDE}"
    description = iso_19139(
        {
            "contact/CI_ResponsibleParty": {
                f"individualName{text}": "Fixture",
                "role/CI_RoleCode": "author",
            },
            "dateStamp/gco:Date": TIME[:10],
            "spatialRepresentationInfo/MD_Georectified": {
                "numberOfDimensions/gco:Integer": 2,
                "axisDimensionProperties/MD_Dimension": [
                    {
                        "dimensionName/MD_DimensionNameTypeCode": axis,
                        "dimensionSize/gco:Integer": 1,
                        "resolution/gco:Measure": 1,
                    }
                    for axis in ("row", "column")
                ],
                "cellGeometry/MD_CellGeometryCode": "point",
                "transformationParameterAvailability/gco:Boolean": 0,
                "checkPointAvailability/gco:Boolean": 0,
                # South-western and north-eastern nodes
                "cornerPoints/gml:Point/gml:coordinates": f"{place} {place}",
                "pointInPixel/MD_PixelOrientationCode": "center",
            },
            "referenceSystemInfo/MD_ReferenceSystem/referenceSystemIdentifier/RS_Identifier": [
                {f"code{text}": system, f"codeSpace{text}": "WKT"} for system in systems
            ],
            "identificationInfo/bag:BAG_DataIdentification": {
                "citation/CI_Citation": {
                    f"title{text}": "Fixture",
                    "date/CI_Date": {
                        "date/gco:Date": TIME[:10],
                        "dateType/CI_DateTypeCode": "creation",
                    },
                },
                f"abstract{text}": "Fixture",
                "language/LanguageCode": "eng",
                "topicCategory/MD_TopicCategoryCode": "elevation",
                "extent/EX_Extent/geographicElement/EX_GeographicBoundingBox": {
                    "westBoundLongitude/gco:Decimal": LONGITUDE,
                    "eastBoundLongitude/gco:Decimal": LONGITUDE,
                    "southBoundLatitude/gco:Decimal": LATITUDE,
                    "northBoundLatitude/gco:Decimal": LATITUDE,
                },
                "bag:verticalUncertaintyType/bag:BAG_VertUncertCode": "unknown",
                "bag:depthCorrectionType/bag:BAG_DepthCorrectCode": "unknown",
            },
            "dataQualityInfo/DQ_DataQuality": {
                "scope/DQ_Scope/level/MD_ScopeCode": "dataset",
                "lineage/LI_Lineage/processStep/bag:BAG_ProcessStep": {
                    f"description{text}": "Creation",
                    f"bag:trackingId{text}": 1,
                },
            },
            "metadataConstraints": [
                {"MD_LegalConstraints/useConstraints/MD_RestrictionCode": "copyright"},
                {"MD_SecurityConstraints/classification/MD_ClassificationCode": "unclassified"},
            ],
        }
    )
    standards = "http://www.isotc211.org/2005"
    names = "".join(f' xmlns:{name}="{standards}/{name}"' for name in ("gmi", "gmd", "gco"))
    return (
        f'{XML}<gmi:MI_Metadata{names} xmlns:gml="http://www.opengis.net/gml/3.2" '
        f'xmlns:bag="http://www.opennavsurf.org/schema/bag">{description}</gmi:MI_Metadata>'
    )


@fixture(
    "geospatial/bathymetric_attributed_grid.bag",
    opens=python(
        "import rasterio; grid = rasterio.open(path);"
        "print(grid.driver, grid.descriptions, grid.read().tolist(), grid.lnglat())",
        "rasterio",
        output=f"BAG ('elevation', 'uncertainty') [[[-42.0]], [[1.0]]] ({LONGITUDE}, {LATITUDE})",
    ),
)
def bathymetric_attributed_grid() -> bytes:
    """A depth and its uncertainty. The mandatory metadata takes three quarters of the file."""
    # Class, sign and normalization, size, first bit, number of bits, positions and sizes of the
    # exponent and of the fraction, bias
    real = pack("<BBBxIHH4BI", 0x11, 0x20, 31, 4, 0, 32, 23, 8, 0, 23, 127)

    def layer(name: str, value: float) -> bytes:
        data = pack("<f", value)
        limits = [
            hdf5_attribute(f"{limit} {name} Value", real, data) for limit in ("Minimum", "Maximum")
        ]
        return hdf5_object(*hdf5_values(real, (1, 1), data), *limits)

    # Changes made by hand: name, position and type of each field
    fields = {"row": hdf5_integer(4), "col": hdf5_integer(4), "depth": real, "uncertainty": real}
    fields |= {"track_code": hdf5_integer(1), "list_series": hdf5_integer(2)}
    change, size = b"", 0
    for name, kind in fields.items():
        change += name.encode() + b"\0" + bytes([size]) + kind
        size += kind[4]
    # Class, number of fields, size
    change = pack("<BHxI", 0x36, len(fields), size) + change
    count = hdf5_attribute("Tracking List Length", hdf5_integer(4), zeros(4))

    metadata = bathymetric_metadata().encode()
    children = {
        # An array of texts of one character
        "metadata": hdf5_object(*hdf5_values(hdf5_text(1), (len(metadata),), metadata)),
        "elevation": layer("Elevation", -42),
        "uncertainty": layer("Uncertainty", 1),
        "tracking_list": hdf5_object(*hdf5_values(change, (0,), b""), count),
    }
    root = partial(hdf5_group, children, hdf5_label("Bag Version", "2.0.1"))
    return hdf5_file(partial(hdf5_group, {"BAG_root": root}))


def grib_reader(edition: int) -> Reader:
    """Returns a reader that decodes a humidity with the programs of ECMWF and of GDAL."""
    place = "OfFirstGridPointInDegrees"
    return every(
        python(
            "import eccodes; message = eccodes.codes_grib_new_from_file(open(path, 'rb'));"
            f"keys = 'edition', 'shortName', 'dataDate', 'latitude{place}', 'longitude{place}';"
            "print(*(eccodes.codes_get(message, key) for key in keys),"
            "*eccodes.codes_get_values(message))",
            "eccodes",
            output=f"{edition} r 20260101 {LATITUDE} {LONGITUDE} 42.0",
        ),
        python(
            "import rasterio; grid = rasterio.open(path);"
            "print(grid.driver, grid.read().tolist(), grid.lnglat())",
            "rasterio",
            output=f"GRIB [[[42.0]]] ({LONGITUDE}, {LATITUDE})",
        ),
    )


@fixture("geospatial/grib_1.grib", opens=grib_reader(1))
def grib_edition_1() -> bytes:
    """A humidity at a single point."""
    latitude, longitude = round(LATITUDE * 1000), round(LONGITUDE * 1000)
    # Table, center, model and grid (none), presence of the grid, humidity, ground and its height
    product = pack(">7BH", 2, 255, 255, 255, 128, 52, 1, 0)
    # Date, unit (hour), start, end, kind (analysis), number of averages, missing ones
    product += pack(">9BHB", 26, 1, 1, 0, 0, 1, 0, 0, 1, 0, 0)
    # Century, part of the center, decimal scale
    product += pack(">BBH", 21, 0, 0)
    grid = bits(
        # No list of numbers, kind (latitudes and longitudes), number of points on both axes
        *((0, 8), (255, 8), (0, 8), (1, 16), (1, 16)),
        # First point, no steps, last point, steps, order, reserved
        *((latitude, 24), (longitude, 24), (0, 8), (latitude, 24), (longitude, 24)),
        *((0xFFFF, 16), (0xFFFF, 16), (0, 8), (0, 32)),
    )
    # Number of unused bits, binary scale, minimum (42, as IBM writes it), no bit for each value
    values = pack(">BHIBx", 8, 0, 0x422A0000, 0)
    sections = [(len(data) + 3).to_bytes(3) + data for data in (product, grid, values)]
    data = b"".join(sections) + b"7777"
    return b"GRIB" + (len(data) + 8).to_bytes(3) + b"\1" + data


@fixture("geospatial/grib_2.grib", opens=grib_reader(2))
def grib_edition_2() -> bytes:
    """A humidity at a single point."""
    latitude, longitude = round(LATITUDE * 1_000_000), round(LONGITUDE * 1_000_000)
    none = 0xFFFFFFFF
    sections = {
        # Center and its part (none), versions of the tables, analysis, date, research, analysis
        1: pack(">HHBBBH7B", 0xFFFF, 0xFFFF, 4, 0, 0, 2026, 1, 1, 0, 0, 0, 2, 0),
        # Number of points, no list, kind (latitudes and longitudes), shape of the Earth
        3: pack(">BIBBHB", 0, 1, 0, 0, 0, 6)
        # Its sizes (none), number of points on both axes, angles in millionths of a degree
        + pack(">BIBIBI4I", 255, none, 255, none, 255, none, 1, 1, 0, none)
        # First point, no steps, last point, steps, order
        + pack(">IIB4IB", latitude, longitude, 0, latitude, longitude, none, none, 0),
        # No coordinates, kind (instant), humidity, analysis, model (none), delay, unit, time
        4: pack(">HH5BHBBI", 0, 0, 1, 1, 0, 255, 255, 0, 0, 1, 0)
        # Ground, no second surface
        + pack(">BBIBBI", 1, 0, 0, 255, 255, none),
        # Number of points, kind (simple packing), minimum, scales, no bit for each value, floats
        5: pack(">IHfHHBB", 1, 0, 42, 0, 0, 0, 0),
        # No bitmap
        6: b"\xff",
        7: b"",
    }
    data = b"".join(pack(">IB", len(data) + 5, number) + data for number, data in sections.items())
    # Reserved, meteorology, edition, size
    return b"GRIB" + pack(">HBBQ", 0, 0, 2, len(data) + 20) + data + b"7777"


def nitf_reader(signature: str) -> Reader:
    """Returns a reader that decodes an image and its position."""
    return python(
        "import rasterio; image = rasterio.open(path); point = image.gcps[0][0];"
        "print(image.tags()['NITF_FHDR'], image.read().tolist(), point.x, point.y)",
        "rasterio",
        output=f"{signature} [[[42]]] {LONGITUDE} {LATITUDE}",
    )


def national_imagery_transmission_format(signature: str) -> bytes:
    """An image of one pixel."""
    title, date = "Fixture".ljust(80), "20260101000000"
    # Unclassified, so that the other fields about the secrecy are blank
    secrecy = "U".ljust(167)
    image = [
        # Name, date, target, title, no encryption, source, height and width
        *("IM", title[:10], date, " " * 17, title, secrecy, "0", " " * 42, f"{1:08}" * 2),
        # Integers, black and white, visible light, number of bits and their side
        *("INT", "MONO".ljust(8), "VIS".ljust(8), "08", "R"),
        # Positions of the corners, no comment, no compression, one band
        *("G", "450000N0223000E" * 4, "0", "NC", "1"),
        # Meaning of the band, no filter, no table, no synchronization
        *("M".ljust(8), "N".ljust(4), "0", "0"),
        # Order of the blocks, their numbers and sizes on both axes, number of bits
        *("B", "0001" * 4, "08"),
        # Level, no parent, position, scale, no extensions
        *("001", "000", "0" * 10, "1.0 ", "0" * 10),
    ]
    image = "".join(image).encode()
    header = [
        # Complexity, standard, station, date, title, copies, no encryption, background
        *(signature, "03", "BF01", title[:10], date, title, secrecy, "0" * 11, "\0" * 3),
        # Author, phone, sizes of the file and of the header, one image and its sizes
        *(CREATOR.ljust(24), " " * 18, f"{404 + len(image) + 1:012}{404:06}"),
        *("001", f"{len(image):06}{1:010}"),
        # No graphics, texts or extensions
        "0" * 25,
    ]
    return "".join(header).encode() + image + bytes([42])


fixture(
    "geospatial/national_imagery_transmission_format_1.ntf",
    opens=every(
        nitf_reader("NITF02.10"),
        python(
            "from sarpy.io.general.nitf import NITFDetails; file = NITFDetails(path);"
            "(image,) = file.img_headers; print(file.nitf_header.FL, image.IREP, image.ICAT)",
            "sarpy",
            output="904 MONO VIS",
        ),
    ),
)(partial(national_imagery_transmission_format, "NITF02.10"))
# The version of NATO
fixture("geospatial/national_imagery_transmission_format_2.ntf", opens=nitf_reader("NSIF01.00"))(
    partial(national_imagery_transmission_format, "NSIF01.00")
)


@fixture("geospatial/arcinfo_interchange_file.e00", opens=located)
def arcinfo_interchange_file() -> bytes:
    """A label."""
    point = f"{LONGITUDE:14.7E}{LATITUDE:14.7E}"
    lines = [
        "EXP  0 /FIXTURE.E00",
        # Labels, in single precision
        "LAB  2",
        # Identifier, polygon and position, then two corners of a box that is not used anymore
        f"{1:10}{0:10}{point}",
        point * 2,
        # End of the labels, then of the file
        f"{-1:10}{0:10}{0:14.7E}{0:14.7E}",
        "EOS",
    ]
    return "".join(f"{line}\r\n" for line in lines).encode()


@fixture(
    "geospatial/bsb_nautical_chart.kap",
    opens=python(
        "import rasterio; from rasterio.warp import transform; chart = rasterio.open(path);"
        "(point,), system = chart.gcps;"
        "place = transform(system, 'EPSG:4326', [point.x], [point.y]);"
        "print(chart.driver, chart.read().tolist(), chart.colormap(1)[0], place)",
        "rasterio",
        output=f"BSB [[[0]]] (255, 0, 0, 255) ([{LONGITUDE}], [{LATITUDE}])",
    ),
)
def bsb_nautical_chart() -> bytes:
    """A chart of one red pixel."""
    lines = [
        "!Fixture",
        "VER/3.0",
        # Name, number, width and height, resolution
        "BSB/NA=Fixture,NU=1,RA=1,1,DU=254",
        # Scale, datum, projection and its parameter, unit
        f"KNP/SC=25000,GD=WGS84,PR=MERCATOR,PP={LATITUDE},UN=METERS",
        # Number of bits of a pixel, then the only color
        "IFM/1",
        "RGB/1,255,0,0",
        # Pixel, latitude and longitude
        f"REF/1,0,0,{LATITUDE},{LONGITUDE}",
        "!",
    ]
    # GDAL reads blocks of 1,024 bytes, and wants one at least: the last comment fills it
    header = "\r\n".join(lines).ljust(1008) + "\r\n"
    # End of the text, number of bits of a pixel
    data = header.encode() + b"\x1a\0\1"
    # Number of the row, color and number of pixels less one, end of the row
    row = bytes([1, 1 << 6, 0])
    # Position of the row, then of this list
    return data + row + pack(">II", len(data), len(data) + len(row))
