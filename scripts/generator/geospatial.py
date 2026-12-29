"""Geospatial data."""

from zlib import crc32

from containers import CREATOR, DATE, XML, deflate, pack, png, reflected_crc, zeros, zip_file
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


# Looks for the document as GDAL does, then for its point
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
