"""Models and drawings in two or three dimensions."""

import json
import re
from base64 import b64encode
from functools import partial
from struct import unpack
from zlib import adler32, crc32

from containers import (
    CREATOR,
    DATE,
    OPEN_XML,
    XML,
    align,
    bits,
    compound_file,
    deflate,
    guid,
    iff,
    open_package,
    pack,
    reflected_crc,
    relationships,
    riff_chunk,
    zeros,
    zip_file,
    zlib_stream,
)
from readers import command, every, python, seven_zip
from registry import Reader, fixture

# The models hold this triangle, its outline when they are made of curves, or a single point
TRIANGLE = ((0, 0, 0), (1, 0, 0), (0, 1, 0))
NUMBERS = [number for point in TRIANGLE for number in point]
TEXT = " ".join(map(str, NUMBERS))
FLOATS = pack("<9f", *NUMBERS)
VERTICES = "[[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]"


def assimp(indices: str = "0, 1, 2", before: str = "") -> Reader:
    """Returns a reader that looks for the triangle with the Open Asset Import Library."""
    code = (
        f"{before}import assimp_py; mesh = assimp_py.import_file(path, 0).meshes[0];"
        " print([number + 0 for number in mesh.vertices], list(mesh.indices))"
    )
    return python(code, "assimp-py", output=f"{[*map(float, NUMBERS)]} [{indices}]")


def rodeo(package: str, output: str = '"xyz":[0,0,0,1,0,0,0,1,0]') -> Reader:
    """Returns a reader that looks for the triangle, or for `output`, with a package of Rodeo."""
    code = (
        f'import {{ {package} as format }} from "@rodeo.build/{package}@0.2.0";'
        ' const file = new Uint8Array(await Bun.file("{}").arrayBuffer());'
        " const numbers = (_, value) => (ArrayBuffer.isView(value) ? [...value] : value);"
        ' console.log(JSON.stringify(await format.read(file, { name: "" }), numbers));'
    )
    return command("bun", "-e", code, output=output)


def cadmpeg(output: str, *options: str) -> Reader:
    """Returns a reader that decodes a model with the crate cadmpeg and looks for its content."""
    return command("cadmpeg", "check", "--verbose", *options, "{}", output=output)


def solidseas(output: str) -> Reader:
    """Returns a reader that decodes a document with SolidSeas, checksums included.

    It looks for the kind, the version, the number of warnings and the content of the document.
    """
    archive = "https://github.com/SolidSeasOrg/Solidseas/archive"
    code = """
from solidseas import open_document
with open_document(path) as document:
    for stream in document.streams():
        document.read_stream(stream.name)
    match document.doc_type:
        case "part":
            content = [body.body_type for body in document.parasolid() if body.valid]
        case "assembly":
            content = [component.name for component in document.components().children]
        case "drawing":
            content = [sheet.name for sheet in document.sheets()]
    kind = document.doc_type, document.doc_type_source, document.saved_version.release
    print(*kind, len(document.warnings), *content)
"""
    package = f"solidseas @ {archive}/7e7b82041bd5924602c8339b9b47f351a79c718b.zip"
    return python(code, package, output=f"{output}\n")


def additive_manufacturing_file_format(start: str) -> bytes:
    """A triangle, with or without an XML declaration."""
    vertices = "".join(
        f"<vertex><coordinates><x>{x}</x><y>{y}</y><z>{z}</z></coordinates></vertex>"
        for x, y, z in TRIANGLE
    )
    volume = "<volume><triangle><v1>0</v1><v2>1</v2><v3>2</v3></triangle></volume>"
    return (
        f'{start}<amf unit="millimeter" version="1.1"><object id="1"><mesh>'
        f"<vertices>{vertices}</vertices>{volume}</mesh></object></amf>\n"
    ).encode()


def collaborative_design_activity(start: str) -> bytes:
    """A COLLADA 1.4 scene with one triangle, with or without an XML declaration."""
    axes = "".join(f'<param name="{axis}" type="float"/>' for axis in "XYZ")
    source = (
        f'<source id="points"><float_array id="numbers" count="9">{TEXT}</float_array>'
        f'<technique_common><accessor source="#numbers" count="3" stride="3">{axes}</accessor>'
        "</technique_common></source>"
    )
    mesh = (
        f'<mesh>{source}<vertices id="vertices"><input semantic="POSITION" source="#points"/>'
        '</vertices><triangles count="1"><input semantic="VERTEX" source="#vertices" offset="0"/>'
        "<p>0 1 2</p></triangles></mesh>"
    )
    node = '<node><instance_geometry url="#mesh"/></node>'
    date = "2026-01-01T00:00:00Z"
    return (
        f'{start}<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">'
        f"<asset><created>{date}</created><modified>{date}</modified></asset>"
        f'<library_geometries><geometry id="mesh">{mesh}</geometry></library_geometries>'
        f'<library_visual_scenes><visual_scene id="scene">{node}</visual_scene>'
        '</library_visual_scenes><scene><instance_visual_scene url="#scene"/></scene></COLLADA>\n'
    ).encode()


def extensible3d(start: str) -> bytes:
    """An X3D 3.3 scene with one triangle, with or without an XML declaration and a DTD."""
    return (
        f'{start}<X3D profile="Interchange" version="3.3"'
        ' xmlns:xsd="http://www.w3.org/2001/XMLSchema-instance"'
        ' xsd:noNamespaceSchemaLocation="http://www.web3d.org/specifications/x3d-3.3.xsd">'
        '<Scene><Shape><IndexedFaceSet coordIndex="0 1 2 -1">'
        f'<Coordinate point="{TEXT}"/></IndexedFaceSet></Shape></Scene></X3D>\n'
    ).encode()


# Validates a scene with the schema of COLLADA and prints its triangle
COLLADA = python(
    "import collada, collada.schema; from lxml import etree;"
    " valid = collada.schema.ColladaValidator().validate(etree.parse(path));"
    " triangles = collada.Collada(path).geometries[0].primitives[0];"
    " print(valid, triangles.vertex.tolist(), triangles.vertex_index.tolist())",
    *("pycollada", "lxml"),
    output=f"True {VERTICES} [[0, 1, 2]]",
)

# Validates a scene with the schema of the Web3D Consortium
VALID_X3D = python(
    "import xmlschema;"
    " xmlschema.XMLSchema('https://www.web3d.org/specifications/x3d-3.3.xsd').validate(path)",
    "xmlschema",
)

DOCUMENT_TYPE = (
    '<!DOCTYPE X3D PUBLIC "ISO//Web3D//DTD X3D 3.3//EN"'
    ' "http://www.web3d.org/specifications/x3d-3.3.dtd">\n'
)

for extension, make, reader, start in (
    ("amf", additive_manufacturing_file_format, assimp(), XML),
    ("dae", collaborative_design_activity, COLLADA, XML),
    ("x3d", extensible3d, every(assimp(), VALID_X3D), XML + DOCUMENT_TYPE),
):
    fixture(f"model/{make.__name__}_1.{extension}", opens=reader)(partial(make, ""))
    fixture(f"model/{make.__name__}_2.{extension}", opens=reader)(partial(make, start))


# Prints the vertices with the program of the author, https://gitlab.com/bztsrc/model3d
MODEL3D = command(
    *("m3dconv", "-D", "{}"),
    output="".join(
        f"  /* {index}. */ {{ x:{x}, y:{y}, z:{z}, w:1, color:0x00000000, skinid:-1 }}, \n"
        for index, (x, y, z) in enumerate(TRIANGLE)
    ),
)


@fixture("model/model3d_ascii.a3d", opens=MODEL3D)
def model3d_ascii() -> bytes:
    """A triangle."""
    points = "".join(f"{x} {y} {z} 1\r\n" for x, y, z in TRIANGLE)
    # Name, license, author and description, then the vertices and the face
    header = f"3dmodel 1\r\nFixture\r\nMIT\r\n{CREATOR}\r\n{CREATOR}\r\n\r\n"
    return f"{header}Vertex\r\n{points}\r\nMesh\r\n0 1 2\r\n\r\nEnd\r\n".encode()


# The program of the author, https://github.com/lsalzman/iqm, makes a model that assimp reads
@fixture(
    "model/inter_quake_export.iqe",
    opens=every(
        command("iqm", "out.iqm", "{}"),
        assimp(
            "0, 2, 1",
            "import subprocess; subprocess.run(['iqm', 'out.iqm', path]); path = 'out.iqm'; ",
        ),
    ),
)
def inter_quake_export() -> bytes:
    """A triangle."""
    points = "".join(f"vp {x} {y} {z}\n" for x, y, z in TRIANGLE)
    header = "# Inter-Quake Export\n\nmesh Fixture\nmaterial Fixture\n"
    return f"{header}{points}fm 0 1 2\n".encode()


STL = python(
    "from stl import mesh; print(mesh.Mesh.from_file(path).vectors.tolist())",
    "numpy-stl",
    output=f"[{VERTICES}]",
)


@fixture("model/stereolithography_ascii.stl", opens=STL)
def stereolithography_ascii() -> bytes:
    """A triangle."""
    points = "".join(f"      vertex {x} {y} {z}\n" for x, y, z in TRIANGLE)
    return (
        "solid Fixture\n  facet normal 0 0 1\n    outer loop\n"
        f"{points}    endloop\n  endfacet\nendsolid Fixture\n"
    ).encode()


@fixture("model/stereolithography_binary.stl", opens=STL)
def stereolithography_binary() -> bytes:
    """A triangle, after 80 bytes whose content is free."""
    # Number of triangles; normal, corners and attribute of the first one
    return align(b"Fixture", 80) + pack("<I3f", 1, 0, 0, 1) + FLOATS + zeros(2)


@fixture("model/virtual_reality_modeling_language.wrl", opens=rodeo("vrml"))
def virtual_reality_modeling_language() -> bytes:
    """A VRML 97 scene with one triangle."""
    coordinates = f"coord Coordinate {{ point [ {TEXT} ] }} coordIndex [ 0 1 2 -1 ]"
    shape = f"Shape {{ geometry IndexedFaceSet {{ {coordinates} }} }}"
    return f"#VRML V2.0 utf8\n{shape}\n".encode()


def polygon(kind: str) -> str:
    """Returns the header of a PLY file with three vertices and one face."""
    axes = "".join(f"property float {axis}\n" for axis in "xyz")
    return (
        f"ply\nformat {kind} 1.0\nelement vertex 3\n{axes}"
        "element face 1\nproperty list uchar int vertex_indices\nend_header\n"
    )


PLY = python(
    "from plyfile import PlyData; elements = PlyData.read(path);"
    " print(elements['vertex'].data.tolist(), elements['face'].data[0][0].tolist())",
    "plyfile",
    output="[(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)] [0, 1, 2]",
)


@fixture("model/polygon_file_format_ascii.ply", opens=PLY)
def polygon_file_format_ascii() -> bytes:
    """A triangle."""
    points = "".join(f"{x} {y} {z}\n" for x, y, z in TRIANGLE)
    return f"{polygon('ascii')}{points}3 0 1 2\n".encode()


@fixture("model/polygon_file_format_binary.ply", opens=PLY)
def polygon_file_format_binary() -> bytes:
    """A triangle."""
    return polygon("binary_little_endian").encode() + FLOATS + pack("<B3i", 3, 0, 1, 2)


@fixture(
    "model/visualization_toolkit.vtk",
    opens=python(
        "from vtkmodules.vtkIOLegacy import vtkPolyDataReader; reader = vtkPolyDataReader();"
        " reader.SetFileName(path); reader.Update(); triangle = reader.GetOutput().GetCell(0);"
        " points = [triangle.GetPoints().GetPoint(index) for index in range(3)];"
        " print(reader.GetHeader(), triangle.GetClassName(), points)",
        "vtk",
        output="Fixture vtkTriangle [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]",
    ),
)
def visualization_toolkit() -> bytes:
    """A triangle."""
    points = "".join(f"{x} {y} {z}\n" for x, y, z in TRIANGLE)
    # Version, title, encoding, points, number of polygons and of their values, then the polygon
    header = "# vtk DataFile Version 3.0\nFixture\nASCII\nDATASET POLYDATA\n"
    return f"{header}POINTS 3 float\n{points}POLYGONS 1 4\n3 0 1 2\n".encode()


def cloud(encoding: str) -> bytes:
    """Returns the header of a cloud of one point, in version 0.7 of the format."""
    # Fields of a point with their sizes in bytes, their types and their numbers of values, sizes of
    # the cloud, position and rotation of the sensor, number of points
    return f"""\
VERSION 0.7
FIELDS x y z
SIZE 4 4 4
TYPE F F F
COUNT 1 1 1
WIDTH 1
HEIGHT 1
VIEWPOINT 0 0 0 1 0 0 0
POINTS 1
DATA {encoding}
""".encode()


PCD = python(
    "from pypcd4 import PointCloud; cloud = PointCloud.from_path(path);"
    " print(cloud.metadata.version, cloud.fields, cloud.numpy().tolist())",
    "pypcd4",
    output="0.7 ('x', 'y', 'z') [[1.0, 2.0, 3.0]]",
)


@fixture("model/point_cloud_data_1.pcd", opens=PCD)
def point_cloud_data_ascii() -> bytes:
    """A point, after the comment that the Point Cloud Library writes."""
    return b"# .PCD v0.7 - Point Cloud Data file format\n" + cloud("ascii") + b"1 2 3\n"


@fixture("model/point_cloud_data_2.pcd", opens=PCD)
def point_cloud_data_binary() -> bytes:
    """The same point, without this comment, which PDAL does not write."""
    return cloud("binary") + pack("<3f", 1, 2, 3)


# Atoms of glycine, without its hydrogens as usual, and their coordinates in angstroms
GLYCINE = {
    "N": (-0.527, 1.372, 0.0),
    "CA": (0.0, 0.0, 0.0),
    "C": (1.53, 0.0, 0.0),
    "O": (2.117, 1.104, 0.0),
    "OXT": (2.117, -1.104, 0.0),
}


def glycine(information: dict[str, str]) -> Reader:
    """Returns a reader that looks for the information of a header, then for these atoms."""
    code = (
        "import gemmi; file = gemmi.read_pdb(path); (residue,) = file[0][0];"
        " print(dict(file.info), residue.name, {atom.name: (*atom.pos,) for atom in residue})"
    )
    return python(code, "gemmi", output=f"{information} GLY {GLYCINE}")


def protein_data_bank(*header: str) -> bytes:
    """Returns the atoms of glycine after a possible header, in lines of 80 characters."""
    lines = [*header]
    for number, (name, (x, y, z)) in enumerate(GLYCINE.items(), 1):
        # Number, name, residue, chain, number of the residue, coordinates
        line = f"ATOM  {number:5}  {name:3} GLY A   1    {x:8.3f}{y:8.3f}{z:8.3f}"
        # Occupancy, temperature factor, element
        lines.append(f"{line}{1:6.2f}{0:6.2f}{name[0]:>12}")
    # End of the chain, with the number that follows and its last residue
    lines += [f"TER   {len(GLYCINE) + 1:5}      GLY A   1", "END"]
    return "".join(f"{line:80}\n" for line in lines).encode()


@fixture(
    "model/protein_data_bank_1.pdb",
    opens=glycine(
        {
            "_entry.id": "1ABC",
            "_pdbx_database_status.recvd_initial_deposition_date": "2026-01-01",
            "_struct_keywords.pdbx_keywords": "PEPTIDE",
        }
    ),
)
def protein_data_bank_with_header() -> bytes:
    """Glycine, after the first line of an entry of the bank."""
    # Classification, date, identifier, which the bank has not assigned
    return protein_data_bank(f"HEADER    {'PEPTIDE':40}01-JAN-26   1ABC")


@fixture("model/protein_data_bank_2.pdb", opens=glycine({}))
def protein_data_bank_without_header() -> bytes:
    """Glycine alone, as many programs export a molecule."""
    return protein_data_bank()


@fixture(
    "model/chemical_markup_language.cml",
    opens=python(
        "from openbabel import pybel; (molecule,) = pybel.readfile('cml', path);"
        " print(molecule.title, molecule.formula, *(atom.coords for atom in molecule))",
        "openbabel-wheel",
        output="Fixture H2O (0.0, 0.0, 0.0) (0.757, 0.586, 0.0) (-0.757, 0.586, 0.0)",
    ),
)
def chemical_markup_language() -> bytes:
    """A molecule of water."""
    return f"""\
{XML}<cml xmlns="http://www.xml-cml.org/schema">
  <molecule title="Fixture">
    <atomArray>
      <atom id="a1" elementType="O" x3="0" y3="0" z3="0"/>
      <atom id="a2" elementType="H" x3="0.757" y3="0.586" z3="0"/>
      <atom id="a3" elementType="H" x3="-0.757" y3="0.586" z3="0"/>
    </atomArray>
    <bondArray>
      <bond atomRefs2="a1 a2" order="1"/>
      <bond atomRefs2="a1 a3" order="1"/>
    </bondArray>
  </molecule>
</cml>
""".encode()


# Tags of a drawing of AutoCAD R12 that holds the triangle, whose last corner is there twice
DXF_TAGS = [
    *((0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"), (1, "AC1009"), (0, "ENDSEC")),
    *((0, "SECTION"), (2, "ENTITIES"), (0, "3DFACE"), (8, "0")),
    *(
        (10 * (axis + 1) + index, float(point[axis]))
        for index, point in enumerate((*TRIANGLE, TRIANGLE[2]))
        for axis in range(3)
    ),
    *((0, "ENDSEC"), (0, "EOF")),
]

DXF = python(
    "import ezdxf; drawing = ezdxf.readfile(path); face = drawing.modelspace()[0];"
    " print(len(drawing.audit().errors), *map(str, face.wcs_vertices()))",
    "ezdxf",
    output="0 (0.0, 0.0, 0.0) (1.0, 0.0, 0.0) (0.0, 1.0, 0.0)",
)


@fixture("model/drawing_interchange_format_ascii.dxf", opens=DXF)
def drawing_interchange_format_ascii() -> bytes:
    """A triangle."""
    return "".join(f"{code:3}\r\n{value}\r\n" for code, value in DXF_TAGS).encode()


@fixture("model/drawing_interchange_format_binary.dxf", opens=DXF)
def drawing_interchange_format_binary() -> bytes:
    """A triangle."""
    data = b"AutoCAD Binary DXF\r\n\x1a\0"
    for code, value in DXF_TAGS:
        number = isinstance(value, float)
        data += bytes([code]) + (pack("<d", value) if number else value.encode() + b"\0")
    return data


def open_cascade(kind: str) -> Reader:
    """Returns a reader that measures the outline of the triangle with Open Cascade."""
    code = f"""
from OCP.{kind}Control import {kind}Control_Reader
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
reader, properties = {kind}Control_Reader(), GProp_GProps()
reader.ReadFile(path)
reader.TransferRoots()
BRepGProp.LinearProperties_s(reader.OneShape(), properties)
print(round(properties.Mass(), 3))
"""
    return python(code, "cadquery-ocp-novtk", output="3.414")


@fixture("model/standard_for_the_exchange_of_product_model_data.step", opens=open_cascade("STEP"))
def standard_for_the_exchange_of_product_model_data() -> bytes:
    """A product whose shape, in AP214, is the outline of the triangle."""
    points = "".join(
        f"#{index}=CARTESIAN_POINT('',({x}.,{y}.,{z}.));\n"
        for index, (x, y, z) in enumerate(TRIANGLE, 13)
    )
    return f"""ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('Fixture'),'2;1');
FILE_NAME('Fixture','2026-01-01T00:00:00',(''),(''),'{CREATOR}','{CREATOR}','');
FILE_SCHEMA(('AUTOMOTIVE_DESIGN {{ 1 0 10303 214 1 1 1 1 }}'));
ENDSEC;
DATA;
#1=APPLICATION_CONTEXT('automotive design');
#2=PRODUCT_CONTEXT('',#1,'mechanical');
#3=PRODUCT('Fixture','Fixture','',(#2));
#4=PRODUCT_DEFINITION_FORMATION('','',#3);
#5=PRODUCT_DEFINITION_CONTEXT('part definition',#1,'design');
#6=PRODUCT_DEFINITION('design','',#4,#5);
#7=PRODUCT_DEFINITION_SHAPE('','',#6);
#8=(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.));
#9=(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.));
#10=(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT());
#11=UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-6),#8,'','');
#12=(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#11))\
GLOBAL_UNIT_ASSIGNED_CONTEXT((#8,#9,#10))REPRESENTATION_CONTEXT('',''));
{points}#16=POLYLINE('',(#13,#14,#15,#13));
#17=GEOMETRIC_CURVE_SET('',(#16));
#18=GEOMETRICALLY_BOUNDED_WIREFRAME_SHAPE_REPRESENTATION('',(#17),#12);
#19=SHAPE_DEFINITION_REPRESENTATION(#7,#18);
ENDSEC;
END-ISO-10303-21;
""".encode()


@fixture("model/initial_graphics_exchange_specification.igs", opens=open_cascade("IGES"))
def initial_graphics_exchange_specification() -> bytes:
    """An IGES 5.3 file with the outline of the triangle."""

    def section(letter: str, *rows: str, end: str = "") -> str:
        """Returns the lines of a section, which are numbered."""
        return "".join(
            f"{row:{72 - len(end)}}{end}{letter}{number:7}\n" for number, row in enumerate(rows, 1)
        )

    def wrapped(parameters: str, width: int = 72) -> list[str]:
        """Returns the lines of parameters, which are only broken after a delimiter."""
        rows = [""]
        for parameter in re.findall("[^,;]*[,;]", parameters):
            if len(rows[-1]) + len(parameter) > width:
                rows.append("")
            rows[-1] += parameter
        return rows

    def string(text: str) -> str:
        return f"{len(text)}H{text}"

    date, name, creator = map(string, ("20260101.000000", "Fixture", CREATOR))
    # Delimiters, product, file, programs, sizes of the numbers, product, scale, unit (mm)
    parameters = f"1H,,1H;,{name},{name},{creator},{creator},32,38,6,308,15,{name},1.,2,2HMM,"
    # Line weights, date, precision, largest number, author, organization, versions, date
    parameters += f"1,0.01,{date},1.E-6,1.,,,11,0,{date};"
    # Type (closed planar curve), data, structure, line font, level, view, matrix, label, status
    entry = [106, 1, 0, 1, 0, 0, 0, 0, "00000000"]
    # Type, line weight, color, number of lines, form, reserved, label, subscript
    entry += [106, 1, 0, 1, 63, "", "", "", 0]
    directory = "".join(f"{value:>8}" for value in entry)
    points = ",".join(f"{x}.,{y}." for x, y, _ in (*TRIANGLE, TRIANGLE[0]))
    sections = {
        "S": section("S", "Fixture"),
        "G": section("G", *wrapped(parameters)),
        "D": section("D", directory[:72], directory[72:]),
        # Data of the entry on line 1: type, kind of tuples (pairs), their number, common depth
        "P": section("P", *wrapped(f"106,1,4,0.,{points};", 64), end=f"{1:8}"),
    }
    lines = "".join(f"{letter}{text.count(chr(10)):7}" for letter, text in sections.items())
    return ("".join(sections.values()) + section("T", lines)).encode()


# Validates a stage and prints its triangle
USD = python(
    """
from pxr import Usd, UsdGeom, UsdValidation
stage = Usd.Stage.Open(path)
validators = UsdValidation.ValidationRegistry().GetOrLoadAllValidators()
errors = UsdValidation.ValidationContext(validators).Validate(stage)
print(len(errors), *UsdGeom.Mesh.Get(stage, "/Fixture").GetPointsAttr().Get())
""",
    "usd-core",
    output="0 (0, 0, 0) (1, 0, 0) (0, 1, 0)",
)


@fixture("model/universal_scene_description_ascii.usda", opens=USD)
def universal_scene_description_ascii() -> bytes:
    """A stage with one triangle."""
    points = ", ".join(map(str, TRIANGLE))
    return f"""#usda 1.0
(
    defaultPrim = "Fixture"
    metersPerUnit = 1
    upAxis = "Y"
)

def Mesh "Fixture"
{{
    int[] faceVertexCounts = [3]
    int[] faceVertexIndices = [0, 1, 2]
    point3f[] points = [{points}]
}}
""".encode()


@fixture("model/universal_scene_description_zip.usdz", opens=every(USD, seven_zip("Fixture")))
def universal_scene_description_zip() -> bytes:
    """A stage with one triangle, whose name is long enough to align its data on 64 bytes."""
    name = "Fixture".ljust(29, "_")
    return zip_file({f"{name}.usda": universal_scene_description_ascii()})


@fixture("model/universal_scene_description_binary.usdc", opens=USD)
def universal_scene_description_binary() -> bytes:
    """A stage with one triangle, in the version 0.8 of the crate format."""

    def compressed(data: bytes) -> bytes:
        """Returns data as a single chunk, whose LZ4 block has no reference."""
        length, rest = min(len(data), 15) << 4, len(data) - 15
        block = bytes([0, length]) + (b"\xff" * (rest // 255) + bytes([rest % 255])) * (rest >= 0)
        block += data
        return pack("<Q", len(block)) + block

    def integers(values: list[int]) -> bytes:
        """Returns the differences between integers, which are all coded on 32 bits."""
        differences = [value - last for last, value in zip([0, *values], values, strict=False)]
        # The most common difference, which stays unused, then the size of each one
        codes = zeros(4) + b"\xff" * -(-len(values) // 4)
        return compressed(codes + pack(f"<{len(values)}i", *differences))

    tokens, values = [""], b""

    def token(name: str) -> int:
        if name not in tokens:
            tokens.append(name)
        return tokens.index(name)

    def inline(kind: int, value: int) -> int:
        return 1 << 62 | kind << 48 | value

    def stored(kind: int, count: int, data: bytes, array: int = 0) -> int:
        """Stores a value after the header of 88 bytes and returns its description."""
        nonlocal values
        offset = 88 + len(values)
        values += align(pack("<Q", count) + data, 8)
        return array << 63 | kind << 48 | offset

    def names(*items: str) -> int:
        return stored(41, len(items), pack(f"<{len(items)}I", *map(token, items)))

    attributes = {
        "faceVertexCounts": ("int[]", stored(3, 1, pack("<i", 3), 1)),
        "faceVertexIndices": ("int[]", stored(3, 3, pack("<3i", 0, 1, 2), 1)),
        "points": ("point3f[]", stored(24, 3, FLOATS, 1)),
    }
    root = {"defaultPrim": inline(11, token("Fixture")), "metersPerUnit": inline(9, 0x3F800000)}
    root |= {"upAxis": inline(11, token("Y")), "primChildren": names("Fixture")}
    mesh = {"specifier": inline(42, 0), "typeName": inline(11, token("Mesh"))}
    mesh |= {"properties": names(*attributes)}
    # Name, kind (stage, prim or attribute) and fields of each object
    specs = [("", 7, root), ("Fixture", 6, mesh)]
    for name, (kind, value) in attributes.items():
        specs.append((name, 1, {"typeName": inline(11, token(kind)), "default": value}))

    fields: list[tuple[int, int]] = []
    sets, starts = [], []
    for _, _, content in specs:
        starts.append(len(sets))
        sets += [*range(len(fields), len(fields) + len(content)), -1]
        fields += [(token(field), value) for field, value in content.items()]
    indexes, count = list(range(len(specs))), pack("<Q", len(specs))
    # An attribute has a negative name; the jumps lead to the next child or sibling, or end there
    paths = [indexes, [token(name) * (-1 if kind == 1 else 1) for name, kind, _ in specs]]
    paths.append([-1, -1, 0, 0, -2])
    text = b"".join(name.encode() + b"\0" for name in tokens)
    contents = b"".join(pack("<Q", value) for _, value in fields)
    sections = {
        "TOKENS": pack("<QQ", len(tokens), len(text)) + compressed(text),
        "STRINGS": zeros(8),
        "FIELDS": pack("<Q", len(fields)) + integers([name for name, _ in fields]),
        "FIELDSETS": pack("<Q", len(sets)) + integers(sets),
        "PATHS": count * 2 + b"".join(map(integers, paths)),
        "SPECS": count + b"".join(map(integers, [indexes, starts, [spec[1] for spec in specs]])),
    }
    sections["FIELDS"] += compressed(contents)
    body, table = values, pack("<Q", len(sections))
    for name, data in sections.items():
        table += pack("<16sqq", name.encode(), 88 + len(body), len(data))
        body += data
    # Signature, version, offset of the table of contents
    header = b"PXR-USDC" + bytes([0, 8, 0]) + zeros(5) + pack("<q", 88 + len(body)) + zeros(64)
    return header + body + table


@fixture(
    "model/three_dimensional_manufacturing_format.3mf",
    opens=python(
        """
import lib3mf
model = lib3mf.get_wrapper().CreateModel()
reader = model.QueryReader("3mf")
reader.SetStrictModeActive(True)
reader.ReadFromFile(path)
meshes = model.GetMeshObjects()
meshes.MoveNext()
vertices = meshes.GetCurrentMeshObject().GetVertices()
print(reader.GetWarningCount(), [list(vertex.Coordinates) for vertex in vertices])
""",
        "lib3mf",
        output=f"0 {VERTICES}",
    ),
)
def threed_manufacturing_format() -> bytes:
    """A triangle, which is a surface since a solid needs at least four of them."""
    vertices = "".join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in TRIANGLE)
    mesh = (
        f"<mesh><vertices>{vertices}</vertices>"
        '<triangles><triangle v1="0" v2="1" v3="2"/></triangles></mesh>'
    )
    schema = "http://schemas.microsoft.com/3dmanufacturing"
    model = (
        f'{XML}<model unit="millimeter" xml:lang="en-US" xmlns="{schema}/core/2015/02">'
        f'<resources><object id="1" type="surface">{mesh}</object></resources>'
        '<build><item objectid="1"/></build></model>'
    )
    kind = "application/vnd.ms-package.3dmanufacturing-3dmodel+xml"
    links = {"/3D/3dmodel.model": f"{schema}/2013/01/3dmodel"}
    return open_package({"3D/3dmodel.model": (kind, model)}, {"_rels/.rels": relationships(links)})


@fixture(
    "model/three_dimensional_xml.3dxml",
    opens=python(
        "import trimesh; mesh = trimesh.load(path).geometry['Fixture'];"
        " print(mesh.vertices.tolist(), mesh.faces.tolist())",
        *("lxml", "networkx", "trimesh"),
        output=f"{VERTICES} [[0, 1, 2]]",
    ),
)
def threed_xml() -> bytes:
    """A part whose shape is the triangle, in version 4.3 of the format."""
    manifest = (
        f"{XML}<Manifest><Root>fixture.3dxml</Root><WithAuthoringData>false</WithAuthoringData>"
        "<Date>2026-01-01</Date></Manifest>"
    )
    schemas = (
        'xmlns="http://www.3ds.com/xsd/3DXML" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
    )
    # Part, its shape, link between them
    structure = (
        '<Reference3D xsi:type="Reference3DType" id="1" name="Fixture"/>'
        '<ReferenceRep xsi:type="ReferenceRepType" id="2" format="TESSELLATED" version="1.2"'
        ' associatedFile="urn:3DXML:fixture.3DRep"/><InstanceRep xsi:type="InstanceRepType" id="3">'
        "<IsAggregatedBy>1</IsAggregatedBy><IsInstanceOf>2</IsInstanceOf></InstanceRep>"
    )
    model = (
        f"{XML}<Model_3dxml {schemas}><Header><SchemaVersion>4.3</SchemaVersion></Header>"
        f'<ProductStructure root="1">{structure}</ProductStructure></Model_3dxml>'
    )
    points = ",".join(f"{x} {y} {z}" for x, y, z in TRIANGLE)
    normals = ",".join(["0 0 1"] * 3)
    shape = (
        f'{XML}<XMLRepresentation {schemas} version="1.2"><Root xsi:type="BagRepType">'
        '<Rep xsi:type="PolygonalRepType"><Faces><Face triangles="0 1 2"/></Faces><VertexBuffer>'
        f"<Positions>{points}</Positions><Normals>{normals}</Normals></VertexBuffer></Rep></Root>"
        "</XMLRepresentation>"
    )
    return zip_file({"Manifest.xml": manifest, "fixture.3dxml": model, "fixture.3DRep": shape})


def studio_chunk(kind: int, *content: bytes, parent: bool = False) -> bytes:
    """Returns a chunk of 3D Studio, whose size has a flag in 3ds Max when it holds others."""
    data = b"".join(content)
    return pack("<HI", kind, len(data) + 6 | parent << 31) + data


@fixture("model/three_dimensional_studio.3ds", opens=assimp())
def threed_studio() -> bytes:
    """A triangle."""
    # Number of vertices; number of faces, corners and visible edges of the first one
    vertices = studio_chunk(0x4110, pack("<H", 3), FLOATS)
    faces = studio_chunk(0x4120, pack("<5H", 1, 0, 1, 2, 7))
    mesh = studio_chunk(0x4000, b"Fixture\0", studio_chunk(0x4100, vertices, faces))
    version = pack("<I", 3)
    return studio_chunk(
        0x4D4D, studio_chunk(2, version), studio_chunk(0x3D3D, studio_chunk(0x3D3E, version), mesh)
    )


def lightwave(form: bytes, chunks: dict[bytes, bytes]) -> bytes:
    """Returns an object of LightWave, or a scene of Modo, which has the same chunks."""
    return iff(form, *(riff_chunk(kind, data, ">") for kind, data in chunks.items()))


# Points, limits and polygons, as LightWave writes them since its version 6
LIGHTWAVE = {
    b"PNTS": pack(">9f", *NUMBERS),
    b"BBOX": pack(">6f", 0, 0, 0, 1, 1, 0),
    # Kind, number of corners, corners
    b"POLS": b"FACE" + pack(">4H", 3, 0, 1, 2),
}


# Sees the triangle from the other side, as LightWave does
LIGHTWAVE_READER = every(
    assimp("2, 1, 0"), rodeo("lwo", '"name":"Fixture","xyz":[0,0,0,0,1,0,1,0,0]')
)


@fixture("model/lightwave_object_1.lwo", opens=LIGHTWAVE_READER)
def lightwave_object() -> bytes:
    """A triangle and its surface, in the format of LightWave 5 and earlier."""
    return lightwave(
        b"LWOB",
        {
            b"PNTS": LIGHTWAVE[b"PNTS"],
            b"SRFS": b"Fixture\0",
            # Number of corners, corners, surface, the first of which is 1
            b"POLS": pack(">5H", 3, 0, 1, 2, 1),
            # Name, color
            b"SURF": b"Fixture\0COLR" + pack(">H4B", 4, 200, 200, 200, 0),
        },
    )


@fixture("model/lightwave_object_2.lwo", opens=LIGHTWAVE_READER)
def lightwave_object_2() -> bytes:
    """A triangle and its surface, in the format of LightWave 6 and later."""
    # Number, flags, pivot, empty name, no parent
    layer = pack(">HH3fHh", 0, 0, 0, 0, 0, 0, -1)
    # Kind, polygon, tag
    tags = b"SURF" + pack(">HH", 0, 0)
    # Name, no source, color and its envelope
    surface = b"Fixture\0\0\0COLR" + pack(">H3fH", 14, 0.8, 0.8, 0.8, 0)
    chunks = {b"TAGS": b"Fixture\0", b"LAYR": layer} | LIGHTWAVE
    return lightwave(b"LWO2", chunks | {b"PTAG": tags, b"SURF": surface})


@fixture("model/modo_scene.lxo", opens=assimp("2, 1, 0"))
def modo_scene() -> bytes:
    """A mesh of one triangle."""
    # Version, application
    version = pack(">II", 2, 1) + align(CREATOR.encode() + b"\0", 2)
    # Number, flags, pivot, empty name, no parent, refinement of the surfaces and of the curves
    layer = pack(">HH3fHh2f", 0, 1, 0, 0, 0, 0, -1, 2, 0.0872665)
    # Matrix, item, refinement of the patches, reserved
    layer += pack(">9fI4H", 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 16, 0, 0, 0)
    # Kind, polygon, tag
    tags = b"MATR" + pack(">HH", 0, 0)
    # Kind, name, identifier; layer, flags, color
    mesh = b"mesh\0\0Fixture\0" + pack(">I", 0)
    mesh += b"LAYR" + pack(">HII4B", 12, 0, 1, 200, 200, 200, 255)
    chunks = {b"VRSN": version, b"TAGS": b"Fixture\0", b"LAYR": layer} | LIGHTWAVE
    return lightwave(b"LXOB", chunks | {b"PTAG": tags, b"ITEM": mesh})


@fixture("model/three_ds_max.max", opens=rodeo("max"))
def three_ds_max() -> bytes:
    """A triangle.

    Autodesk does not document this format: this is what other programs know of it.
    """

    # Identifier, category and name of the classes
    classes = {
        (2, 0, 1): "RootNode",
        (1, 0, 1): "Node",
        (0xE44F10B3, 0, 0x10): "Editable Mesh",
    }
    directory = b"".join(
        studio_chunk(
            0x2040,
            studio_chunk(0x2060, pack("<iIII", -1, *identifier)),
            studio_chunk(0x2042, name.encode("utf-16-le")),
            parent=True,
        )
        for identifier, name in classes.items()
    )
    # Number of vertices; number of faces, then corners, smoothing groups and flags of the first
    points = studio_chunk(0x0914, pack("<I", 3), FLOATS)
    faces = studio_chunk(0x0912, pack("<6I", 1, 0, 1, 2, 1, 0))
    mesh = studio_chunk(0x08FE, points, faces, parent=True)
    # References (one, to the third object), parent and flags, name
    node = studio_chunk(0x2035, pack("<III", 2, 1, 2)) + studio_chunk(0x0960, pack("<II", 0, 0x800))
    node += studio_chunk(0x0962, "Fixture".encode("utf-16-le"))
    # The objects follow the order of their classes
    objects = [
        studio_chunk(0),
        studio_chunk(1, node, parent=True),
        studio_chunk(2, mesh, parent=True),
    ]
    streams = {
        "Scene": studio_chunk(0x2012, *objects, parent=True),
        "ClassDirectory3": directory,
        "ClassData": b"",
        "Config": studio_chunk(0x2090, zeros(4)),
        "DllDirectory": studio_chunk(0x21C0, zeros(4)),
        "VideoPostQueue": studio_chunk(0x0050, zeros(4)),
    }
    return compound_file(streams, "1CDD8C7B-81C0-45A0-9FED-04143144CC1E")


@fixture(
    "model/google_draco.drc",
    opens=python(
        "import DracoPy; mesh = DracoPy.decode(open(path, 'rb').read());"
        " print(mesh.points.tolist(), mesh.faces.tolist())",
        *("DracoPy", "numpy"),
        output=f"{VERTICES} [[0, 1, 2]]",
    ),
)
def google_draco() -> bytes:
    """A triangle, without compression."""
    # Version, type (mesh), method (sequential), flags
    header = b"DRACO" + pack("<BBBBH", 2, 2, 1, 0, 0)
    # Numbers of faces and of points, raw indices
    connectivity = bytes([1, 3, 1, 0, 1, 2])
    # Numbers of decoders and of attributes, position, floats, components, raw values
    return header + connectivity + bytes([1, 1, 0, 9, 3, 0, 0, 0]) + FLOATS


@fixture("model/filmbox.fbx", opens=assimp())
def filmbox() -> bytes:
    """An FBX 7.4 scene with one triangle, in its binary form."""

    class Long(int):
        """An integer stored on 64 bits."""

    def value(item: object) -> bytes:
        """Returns a property, whose type is a letter."""
        match item:
            case bytes():
                return b"R" + pack("<I", len(item)) + item
            case str():
                return b"S" + pack("<I", len(item)) + item.encode()
            case Long():
                return b"L" + pack("<q", item)
            case int():
                return b"I" + pack("<i", item)
            case float():
                return b"D" + pack("<d", item)
            case _:
                kind = "d" if isinstance(item[0], float) else "i"
                data = pack(f"<{len(item)}{kind}", *item)
                return kind.encode() + pack("<III", len(item), 0, len(data)) + data

    def node(start: int, name: str, *content: object) -> bytes:
        """Returns a node that starts at an offset, whose tuples are nodes themselves."""
        values = [value(item) for item in content if not isinstance(item, tuple)]
        size = sum(map(len, values))
        # Number and size of the values, name, values, nodes, null node
        data = pack("<IIB", len(values), size, len(name)) + name.encode() + b"".join(values)
        nodes = [item for item in content if isinstance(item, tuple)]
        for item in nodes:
            data += node(start + 4 + len(data), *item)
        data += zeros(13) * bool(nodes)
        return pack("<I", start + 4 + len(data)) + data

    def footer_code(date: bytes) -> bytes:
        """Returns the code that binds the end of the file to its date."""
        code = bytes.fromhex("58aba9f06ca2d83f4d4749a3b4b2e73d")
        for mask in (date, bytes.fromhex("e24f7b5fcde4c86ddbd8fbd74058c678"), date):
            last, mixed = 64, []
            for byte, other in zip(code, mask, strict=True):
                last ^= byte ^ other
                mixed.append(last)
            code = bytes(mixed)
        return code

    version, mesh, model, root = 7400, Long(1), Long(2), Long(0)
    date = {"Version": 1000, "Year": 2026, "Month": 1, "Day": 1, "Hour": 0}
    date |= {"Minute": 0, "Second": 0, "Millisecond": 0}
    creator = ("Creator", CREATOR)
    versions = [("FBXHeaderVersion", 1003), ("FBXVersion", version), ("EncryptionType", 0)]
    unit = ("Properties70", ("P", "UnitScaleFactor", "double", "Number", "", 1.0))
    kinds = [("ObjectType", kind, ("Count", 1)) for kind in ("Geometry", "Model")]
    shape = [("GeometryVersion", 124), ("Vertices", [float(number) for number in NUMBERS])]
    # The last corner of a face is the complement of its index
    shape.append(("PolygonVertexIndex", [0, 1, ~2]))
    data = b"Kaydara FBX Binary  \0\x1a\0" + pack("<I", version)
    for item in (
        ("FBXHeaderExtension", *versions, ("CreationTimeStamp", *date.items()), creator),
        ("FileId", bytes.fromhex("28b32aebb624ccc2bfc8b02aa92bfcf1")),
        ("CreationTime", "2026-01-01 00:00:00:000"),
        creator,
        ("GlobalSettings", ("Version", 1000), unit),
        ("Definitions", ("Version", 100), ("Count", 2), *kinds),
        (
            "Objects",
            ("Geometry", mesh, "Fixture\0\1Geometry", "Mesh", *shape),
            ("Model", model, "Fixture\0\1Model", "Mesh", ("Version", 232)),
        ),
        ("Connections", ("C", "OO", mesh, model), ("C", "OO", model, root)),
    ):
        data += node(len(data), *item)
    # Second, month, hour, day, hundredths, year and minute
    data += zeros(13) + footer_code(b"0001000100202600") + zeros(4)
    data += zeros(16 - len(data) % 16) + pack("<I", version) + zeros(120)
    return data + bytes.fromhex("f85a8c6adef5d97eece90ce3758f290b")


def gltf_scene(**buffer: str) -> bytes:
    """Returns a glTF 2.0 scene with one triangle, whose vertices are in a buffer."""
    limits = {"min": [0, 0, 0], "max": [1, 1, 0]}
    document = {
        "asset": {"version": "2.0", "generator": CREATOR},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        # Three vectors of floats, used as vertices
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"} | limits
        ],
        "bufferViews": [{"buffer": 0, "byteLength": 36, "target": 34962}],
        "buffers": [{"byteLength": 36} | buffer],
    }
    return json.dumps(document, separators=(",", ":")).encode()


# Validates a scene with the validator of Khronos
GLTF = command(
    *("bun", "-e"),
    'import validator from "gltf-validator@2.0.0-dev.3.10";'
    ' const file = new Uint8Array(await Bun.file("{}").arrayBuffer());'
    " const { issues, info } = await validator.validateBytes(file);"
    " const { numErrors, numWarnings, numInfos, numHints } = issues;"
    " console.log(numErrors, numWarnings, numInfos, numHints, info.totalTriangleCount);",
    output="0 0 0 0 1",
)


@fixture("model/gl_transmission_format.gltf", opens=GLTF)
def gl_transmission_format() -> bytes:
    """A glTF 2.0 scene with one triangle, whose vertices are in a data URL."""
    data = b64encode(FLOATS).decode()
    return gltf_scene(uri=f"data:application/octet-stream;base64,{data}") + b"\n"


@fixture("model/gl_transmission_format_binary.glb", opens=GLTF)
def gl_transmission_format_binary() -> bytes:
    """A glTF 2.0 scene with one triangle."""
    text = align(gltf_scene(), 4, b" ")
    chunks = pack("<I", len(text)) + b"JSON" + text + pack("<I", 36) + b"BIN\0" + FLOATS
    return b"glTF" + pack("<II", 2, len(chunks) + 12) + chunks


@fixture("model/inter_quake_model.iqm", opens=assimp("0, 2, 1"))
def inter_quake_model() -> bytes:
    """A triangle, which is seen from the other side than in most formats."""
    text = align(b"\0Fixture\0", 4)
    # Name and material, first vertex, number of vertices, first triangle, number of triangles
    mesh = pack("<6I", 1, 1, 0, 3, 0, 1)
    texts, meshes, arrays, points, triangles, end = (
        124 + size for size in (0, 12, 36, 56, 92, 104)
    )
    # Position, flags, floats, components, offset
    array = pack("<5I", 0, 0, 7, 3, points)
    # Version, size, flags; text, meshes, vertex arrays, vertices and triangles; nothing else
    header = b"INTERQUAKEMODEL\0" + pack("<3I", 2, end, 0)
    header += pack("<9I", len(text), texts, 1, meshes, 1, 3, arrays, 1, triangles)
    return header + zeros(60) + text + mesh + array + FLOATS + pack("<3I", 0, 1, 2)


@fixture("model/model3d_binary.m3d", opens=MODEL3D)
def model3d_binary() -> bytes:
    """A triangle."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return kind + pack("<I", len(data) + 8) + data

    # Floats for the coordinates, bytes for the indices, 3 for the kinds of data that are absent
    types = 2 | sum(3 << shift for shift in (6, 8, 10, 14, 16, 18, 20, 22))
    texts = f"Fixture\0MIT\0{CREATOR}\0{CREATOR}\0".encode()
    body = chunk(b"HEAD", pack("<fI", 1, types) + texts)
    body += chunk(b"VRTS", b"".join(pack("<4f", *point, 1) for point in TRIANGLE))
    # Polygon of three vertices, without texture nor normal
    body += chunk(b"MESH", bytes([0x30, 0, 1, 2])) + b"OMD3"
    return chunk(b"3DMO", body)


@fixture("model/blitz3d.b3d", opens=assimp("2, 1, 0"))
def blitz3d() -> bytes:
    """A triangle."""

    def chunk(kind: bytes, *content: bytes) -> bytes:
        data = b"".join(content)
        return kind + pack("<I", len(data)) + data

    # Flags, number and size of the texture coordinates; positions
    vertices = chunk(b"VRTS", zeros(12), FLOATS)
    # No brush, corners
    triangles = chunk(b"TRIS", pack("<4i", -1, 0, 1, 2))
    mesh = chunk(b"MESH", pack("<i", -1), vertices, triangles)
    # Name, position, scale, rotation, which is a quaternion
    node = chunk(b"NODE", b"Fixture\0", pack("<10f", 0, 0, 0, 1, 1, 1, 1, 0, 0, 0), mesh)
    return chunk(b"BB3D", pack("<i", 1), node)


@fixture(
    "model/milkshape3d.ms3d",
    opens=every(assimp(), rodeo("ms3d", '"name":"Fixture","xyz":[0,0,0,1,0,0,0,1,0]')),
)
def milkshape3d() -> bytes:
    """A triangle, in a group without material."""
    data = b"MS3D000000" + pack("<iH", 4, 3)
    # Flags, position, no bone, number of triangles that use the vertex
    data += b"".join(pack("<B3fbB", 0, *point, -1, 1) for point in TRIANGLE)
    # Number of triangles; flags, corners, normals, texture coordinates, smoothing group, group
    data += pack("<5H15f2B", 1, 0, 0, 1, 2, *(0, 0, 1) * 3, *(0, 1, 0), *(1, 1, 0), 1, 0)
    # Number of groups; flags, name, number of triangles and triangle, no material
    data += pack("<HB32sHHb", 1, 0, b"Fixture", 1, 0, -1)
    # Number of materials; frames per second, current time, number of frames; number of joints
    data += pack("<HffiH", 0, 24, 1, 30, 0)
    # Version of the comments, numbers of those of the groups, materials, joints and model
    data += pack("<5i", 1, 0, 0, 0, 0)
    # Version of the weights; no more bones, weights, free value
    data += pack("<i", 2) + pack("<3b3BI", -1, -1, -1, 0, 0, 0, 0) * 3
    # Version of the colors of the joints; version, size of the joints, transparency, its limit
    return data + pack("<iifif", 1, 1, 1, 0, 0.5)


@fixture("model/quick3d.q3o", opens=assimp())
def quick3d() -> bytes:
    """A triangle and its material, which ends with a texture that the specification forgets."""
    # Numbers of vertices and of faces; corners and material of the first face
    mesh = pack("<I", 3) + FLOATS + pack("<IH4I", 1, 3, 0, 1, 2, 0)
    # Normals, no texture coordinate; center of mass, limits of each axis
    mesh += pack("<I9fI", 3, *(0, 0, 1) * 3, 0) + pack("<9f", 1 / 3, 1 / 3, 0, 0, 1, 0, 1, 0, 0)
    # Name; ambient, diffuse and specular colors, transparency, no texture
    material = b"Fixture\0" + pack("<10fi", *(0.2, 0.2, 0.2), *(0.8, 0.8, 0.8), 1, 1, 1, 0, -1)
    # Numbers of meshes, of materials and of textures
    return b"quick3Do30" + pack("<3I", 1, 1, 0) + b"m" + mesh + b"c" + material


@fixture(
    "model/e57.e57",
    opens=every(
        python(
            "import pye57; points = pye57.E57(path).read_scan_raw(0);"
            " print(*(points[f'cartesian{axis}'].tolist() for axis in 'XYZ'))",
            "pye57",
            output="[0.0, 1.0, 0.0] [0.0, 0.0, 1.0] [0.0, 0.0, 0.0]",
        ),
        rodeo("e57"),
    ),
)
def e57() -> bytes:
    """The corners of the triangle as a scan of three points, in a single page."""
    # Kind, flags, size minus one, number of fields; size of each field, then their values
    values = b"".join(pack("<3f", *axis) for axis in zip(*TRIANGLE, strict=True))
    points = pack("<2B2H3H", 1, 0, 47, 3, 12, 12, 12) + values
    # Kind, flags, size minus one, number of entries, level; first point and offset of an entry
    index = pack("<2B2HB9x2Q", 0, 0, 31, 1, 0, 0, 80)
    # Kind, size, offsets of the points and of the index
    section = pack("<B7x3Q", 1, 112, 80, 128) + points + index
    axes = "".join(f'<cartesian{axis} type="Float" precision="single"/>' for axis in "XYZ")
    text = (
        f'{XML}<e57Root type="Structure" xmlns="http://www.astm.org/COMMIT/E57/2010-e57-v1.0">'
        '<formatName type="String">ASTM E57 3D Imaging Data File</formatName>'
        '<guid type="String">{00000000-0000-0000-0000-000000000001}</guid>'
        '<versionMajor type="Integer">1</versionMajor><versionMinor type="Integer">0</versionMinor>'
        '<data3D type="Vector" allowHeterogeneousChildren="1"><vectorChild type="Structure">'
        '<guid type="String">{00000000-0000-0000-0000-000000000002}</guid>'
        '<name type="String">Fixture</name>'
        '<points type="CompressedVector" fileOffset="48" recordCount="3">'
        f'<prototype type="Structure">{axes}</prototype>'
        '<codecs type="Vector" allowHeterogeneousChildren="1"/></points></vectorChild></data3D>'
        "</e57Root>\n"
    )
    document = align(text.encode(), 4, b" ")
    # Version, size of the file, offset and size of the document, size of a page
    header = b"ASTM-E57" + pack("<2I4Q", 1, 0, 1024, 160, len(document), 1024)
    page = align(header + section + document, 1020)
    # A page ends with its CRC-32C
    return page + pack(">I", ~reflected_crc(page, 0x82F63B78, 0xFFFFFFFF) & 0xFFFFFFFF)


def jupiter_mesh() -> bytes:
    """Returns the triangle as a mesh of JT 9, closed by a second triangle that is not real."""
    mask = 0xFFFFFFFF

    def packet(values: list[int]) -> bytes:
        """Returns integers, written as their limits then their differences from the least one."""
        if not values:
            return zeros(4)
        limits = min(values), max(values)
        # The limits are signed, and the first bit says that all the differences have the same size
        sizes = [max(value, ~value).bit_length() + 1 for value in limits]
        fields = [(0, 1), *((size, 6) for size in sizes)]
        fields += [
            (value & (1 << size) - 1, size) for value, size in zip(limits, sizes, strict=True)
        ]
        fields += [(value - limits[0], (limits[1] - limits[0]).bit_length()) for value in values]
        words = align(bits(*fields), 4)
        text = b"".join(words[start : start + 4][::-1] for start in range(0, len(words), 4))
        # Number of values, method, number of bits
        return pack("<IBI", len(values), 1, sum(size for _, size in fields)) + text

    def hashed(values: list[int], previous: int, size: int | None = None) -> int:
        """Returns the hash of Bob Jenkins of 32-bit integers, or of `size` shorter ones."""
        first = second = 0x9E3779B9
        for start in range(0, len(values) + 1, 3):
            group = values[start : start + 3]
            if len(group) < 3:
                group = [*group, 0, 0][:2] + [len(values) if size is None else size]
            first, second, previous = first + group[0], second + group[1], previous + group[2]
            for right, left, last in (13, 8, 13), (12, 16, 5), (3, 10, 15):
                first = (first - second - previous & mask) ^ (previous & mask) >> right
                second = (second - previous - first ^ first << left) & mask
                previous = (previous - first - second & mask) ^ second >> last
        return previous

    symbols = [
        # Triangles around each vertex, by context
        *([2, 2], [2], [], [], [], [], [], []),
        # Corners, group and flag of each triangle
        *([3, 3], [0, -1], [0, 1]),
        # Changes of attributes around each vertex, by context; vertices visited twice
        *([0, 0, 0], *[[]] * 12),
    ]
    # Versions, kind of the coordinates, version, object of the vertices, version
    mesh = pack("<2HQHIH", 1, 1, 2, 1, 1, 1) + b"".join(map(packet, symbols))
    check = 0
    for number, values in enumerate(symbols):
        # The flags are the only integers of 16 bits
        check = hashed([1 << 16], check, 2) if number == 10 else hashed(values, check)
    # Hash, kind of the coordinates, no quantization, number of vertices, no attribute
    mesh += pack("<IQ4B2I", check, 2, 0, 0, 0, 0, 3, 0)
    # Number of vertices, number of axes; limits and quantization of each axis
    mesh += pack("<IB", 3, 3) + b"".join(pack("<2fB", 0, limit, 0) for limit in (1, 1, 0))
    check = 0
    for axis in zip(*TRIANGLE, strict=True):
        # Exponents and mantissas of the coordinates, which are 0 or 1
        mesh += packet([127 * value for value in axis]) + packet([0, 0, 0])
        for value in axis:
            check = hashed([0x3F800000 * value], check)
    # Hash, version
    return mesh + pack("<IH", check, 1)


@fixture(
    "model/jupiter_tessellation.jt",
    opens=rodeo("jt", '"name":"Fixture.part","xyz":[0,0,0,1,0,0,0,1,0]'),
)
def jupiter_tessellation() -> bytes:
    """A part made of one triangle, in the format of JT 9.5."""
    kinds = "10dd10{}-2ac8-11d1-9b6b-0080c7bb5997"
    identifiers = {kind: guid(f"00000000-0000-0000-0000-{kind:012}") for kind in (1, 6)}

    def item(identifier: str, base: int, number: int, body: bytes) -> bytes:
        return pack("<I", len(body) + 21) + guid(identifier) + pack("<BI", base, number) + body

    def segment(kind: int, data: bytes) -> bytes:
        return identifiers[kind] + pack("<2I", kind, len(data) + 24) + data

    def text(number: int, value: str) -> bytes:
        """Returns a property, which is a text."""
        body = pack("<HIHI", 1, 0, 1, len(value)) + value.encode("utf-16-le")
        return item(kinds.format("6e"), 5, number, body)

    def node(*children: int) -> bytes:
        """Returns the start of a node: version, flags, attributes, version and children."""
        return pack("<H2IHI", 1, 0, 0, 1, len(children)) + pack(f"<{len(children)}I", *children)

    end = pack("<I", 16) + b"\xff" * 16
    # Limits; area, ranges of the numbers of vertices, of nodes and of polygons
    box, counts = pack("<6f", 0, 0, 0, 1, 1, 0), pack("<f6I", 0.5, 3, 3, 1, 1, 1, 1)
    # Flags, name of the file
    tree = item(kinds.format("3e"), 1, 1, node(2) + pack("<2I", 1, 0) + box + counts + box)
    # Versions
    tree += item("ce357244-38fb-11d1-a506-006097bdc6e1", 1, 2, node(3) + pack("<2HI", 1, 1, 0))
    # Size in memory, compression, version, kind of the coordinates, quantization
    body = pack("<H2IH", 1, 0, 0, 1) + box * 2 + counts + pack("<IfHQ4B", 0, 0, 1, 2, 0, 0, 0, 0)
    tree += item(kinds.format("77"), 2, 3, body) + end
    names = "JT_PROP_MEASUREMENT_UNITS", "millimeters", "JT_PROP_NAME", "Fixture.part"
    for number, name in enumerate((*names, "JT_LLPROP_SHAPEIMPL"), 4):
        tree += text(number, name)
    # Version, flags, version, segment of the shape, its kind, its object, reserved
    link = pack("<HIH", 1, 0, 1) + identifiers[6] + pack("<3I", 6, 10, 1)
    tree += item("e0b05be5-fbbd-11d1-a3a7-00aa00d10954", 8, 9, link) + end
    # Version, number of objects, then the names and the values of their properties
    tree += pack("<HI", 1, 2) + pack("<6I", 2, 4, 5, 6, 7, 0) + pack("<4I", 3, 8, 9, 0)

    # Version, no property
    shape = item(kinds.format("ab"), 4, 0, jupiter_mesh()) + end + pack("<HI", 1, 0)
    # Compression, size, method
    data = zlib_stream(tree)
    segments = {6: segment(6, shape), 1: segment(1, pack("<2IB", 2, len(data) + 1, 2) + data)}
    # Version, order of the bytes, reserved, offset of the table, segment of the tree
    header = f"Version 9.5 JT  {CREATOR}".ljust(75).encode() + b" \n\r\n "
    header += pack("<B2I", 0, 0, 105) + identifiers[1]
    table, offset = pack("<I", len(segments)), 105 + 4 + 28 * len(segments)
    for kind, content in segments.items():
        table += identifiers[kind] + pack("<3I", offset, len(content), kind << 24)
        offset += len(content)
    return header + table + b"".join(segments.values())


def mikumikudance(kind: str, position: str) -> Reader:
    """Returns a reader that writes a model of MikuMikuDance again and looks for the same bytes.

    `position` is the attribute that holds the position of a vertex.
    """
    code = (
        f"import io; from pymeshio.{kind} import reader, writer;"
        " model, copy = reader.read_from_file(path), io.BytesIO(); writer.write(copy, model);"
        " print(copy.getvalue() == open(path, 'rb').read(), model.indices,"
        f" *(vertex.{position}.to_tuple() for vertex in model.vertices))"
    )
    points = "(0.0, 0.0, 0.0) (1.0, 0.0, 0.0) (0.0, 1.0, 0.0)"
    return python(code, "pymeshio", output=f"True [0, 1, 2] {points}")


@fixture("model/polygon_model_extended.pmx", opens=mikumikudance("pmx", "position"))
def polygon_model_extended() -> bytes:
    """A triangle with its material, its bone and the two groups that every model has."""

    def texts(*values: str) -> bytes:
        encoded = [value.encode("utf-16-le") for value in values]
        return b"".join(pack("<I", len(text)) + text for text in encoded)

    # Version; UTF-16, no more texture coordinates, size of the six kinds of indexes
    data = b"PMX " + pack("<f9B", 2, 8, 0, 0, 1, 1, 1, 1, 1, 1)
    # Names and comments, in Japanese then in English, as everywhere
    data += texts("Fixture", "Fixture", "", "") + pack("<I", 3)
    # Position, normal, texture coordinates, a single bone, scale of the edge
    data += b"".join(pack("<8fBbf", *point, 0, 0, 1, 0, 0, 0, 0, 1) for point in TRIANGLE)
    # Corners; numbers of textures and of materials
    data += pack("<I3B2I", 3, 0, 1, 2, 0, 1) + texts("Fixture", "Fixture")
    # Diffuse and specular colors, shininess, ambient color
    data += pack("<11f", *(0.8, 0.8, 0.8, 1), 0, 0, 0, 5, 0.4, 0.4, 0.4)
    # Flags; color and size of the edge; no texture nor sphere, shared shading; number of corners
    data += pack("<B5f2b3B", 0, 0, 0, 0, 1, 1, -1, -1, 0, 1, 0) + texts("") + pack("<I", 3)
    # Bone that can move: position, no parent, layer, flags, position of its end
    data += pack("<I", 1) + texts("Fixture", "Fixture")
    data += pack("<3fbiH3f", 0, 0, 0, -1, 0, 0x1E, 0, 0, 1)
    # No morph; groups, which are special, with the bone and nothing
    data += pack("<2I", 0, 2) + texts("Root", "Root") + pack("<BI2B", 1, 1, 0, 0)
    data += texts("表情", "Exp") + pack("<BI", 1, 0)
    # Numbers of rigid bodies and of joints
    return data + pack("<2I", 0, 0)


@fixture("model/polygon_model_data.pmd", opens=mikumikudance("pmd", "pos"))
def polygon_model_data() -> bytes:
    """A triangle with its material and its bone."""
    data = b"Pmd" + pack("<f20s256sI", 1, b"Fixture", b"", 3)
    # Position, normal, texture coordinates, bones, weight of the first one, no edge
    data += b"".join(pack("<8f2H2B", *point, 0, 0, 1, 0, 0, 0, 0, 100, 1) for point in TRIANGLE)
    # Corners; number of materials
    data += pack("<I3HI", 3, 0, 1, 2, 1)
    # Diffuse color, opacity, shininess, specular and ambient colors
    data += pack("<11f", 0.8, 0.8, 0.8, 1, 5, 0, 0, 0, 0.4, 0.4, 0.4)
    # Shading, no edge, number of corners, texture
    data += pack("<2BI20s", 0, 0, 3, b"")
    # Number of bones; name, no parent, no end, kind, no inverse kinematics, position
    data += pack("<H20s2HBH3f", 1, b"Fixture", 0xFFFF, 0xFFFF, 1, 0, 0, 0, 0)
    # Numbers of inverse kinematics and of expressions, then in the lists: expressions and groups
    data += pack("<HHBBI", 0, 0, 0, 0, 0)
    # English name and comment, English name of the bone
    data += pack("<B20s256s20s", 1, b"Fixture", b"", b"Fixture")
    # Textures of the shadings; numbers of rigid bodies and of joints
    data += b"".join(pack("100s", b"toon%02d.bmp" % index) for index in range(1, 11))
    return data + pack("<2I", 0, 0)


@fixture(
    "model/universal3d.u3d",
    opens=command(
        *("uv", "run", "--quiet", "--no-project", "--python", "3.13", "--with", "aspose-3d"),
        *("python", "-c"),
        "import os; os.environ['DOTNET_SYSTEM_GLOBALIZATION_INVARIANT'] = '1';"
        " from aspose.threed import FileFormat, Scene;"
        " Scene.from_file('{}').save('out.obj', FileFormat.WAVEFRONT_OBJ);"
        " print(*(line.strip() for line in open('out.obj') if line[:2] in ('v ', 'f ')))",
        output="v 0 0 0 v 1 0 0 v 0 1 0 f 1//1 2//1 3//1",
    ),
)
def universal3d() -> bytes:
    """A triangle, without compression."""

    def text(value: str) -> bytes:
        return pack("<H", len(value)) + value.encode()

    def block(kind: int, data: bytes) -> bytes:
        return pack("<III", kind, len(data), 0) + align(data, 4)

    def chain(kind: int, modifier: bytes) -> bytes:
        """Returns a chain with a single modifier."""
        return block(0xFFFFFF14, align(name + pack("<II", kind, 0), 4) + pack("<I", 1) + modifier)

    name = text("Fixture")
    identity = pack("<16f", *(index % 5 == 0 for index in range(16)))
    # Parent (the world) and position, resource, visible sides (both)
    node = name + pack("<I", 1) + text("") + identity + name + pack("<I", 3)
    # Position in the chain, attributes, faces, positions, normals, colors, textures, shadings
    mesh = name + pack("<9I", 0, 0, 1, 3, 1, 0, 0, 0, 1)
    # Shading: attributes, textures, identifier; resolutions, qualities
    mesh += pack("<8I", 0, 0, 0, 3, 3, 0, 0, 0)
    # Quantization of positions, normals, textures and colors, then parameters of the normals
    mesh += pack("<8fI", 1, 1, 1, 1, 1, 0, 0, 0, 0)
    declarations = chain(0, block(0xFFFFFF22, node)) + chain(1, block(0xFFFFFF31, mesh))
    # Position in the chain, faces, positions, normals, colors, textures, base positions
    base = name + pack("<7I", 0, 1, 3, 1, 0, 0, 0) + FLOATS + pack("<3f", 0, 0, 1)
    # Shading, then position and normal of each corner
    base = block(0xFFFFFF3B, base + pack("<7I", 0, 0, 0, 1, 0, 2, 0))
    # Version, profile (no compression), size of the declarations and of the file, UTF-8
    size = len(declarations) + 36
    header = block(0x00443355, pack("<hhIIQI", 0, 0, 4, size, size + len(base), 106))
    return header + declarations + base


@fixture(
    "model/magicavoxel.vox",
    opens=python(
        "from pyvox.parser import VoxParser; print(VoxParser(path).parse().models)",
        "py-vox-io",
        output="Voxel(x=0, y=0, z=0, c=1)",
    ),
)
def magicavoxel() -> bytes:
    """A single voxel."""

    def chunk(kind: bytes, content: bytes, children: bytes = b"") -> bytes:
        return kind + pack("<II", len(content), len(children)) + content + children

    # Size of the model; number of voxels, position and color of the first one
    size, voxels = pack("<3I", 1, 1, 1), pack("<IBBBB", 1, 0, 0, 0, 1)
    model = chunk(b"MAIN", b"", chunk(b"SIZE", size) + chunk(b"XYZI", voxels))
    return b"VOX " + pack("<I", 150) + model


def blender(version: int) -> bytes:
    """An empty object in the file of a version of Blender, whose headers are longer since 5.0.

    A real file describes about a thousand structures, this one only those that Blender needs.
    """
    long = version >= 500
    # Sizes of the simple types, whose order is fixed, then sizes and members of the structures
    simple = {"char": 1, "uchar": 1, "short": 2, "ushort": 2, "int": 4, "long": 4, "ulong": 4}
    simple |= {"float": 4, "double": 8, "int64_t": 8, "uint64_t": 8, "void": 0}
    versions = "short subversion, short minversion, short minsubversion"
    structures = {
        "Link": (16, "Link *next, Link *prev"),
        "ListBase": (16, "void *first, void *last"),
        "FileGlobal": (12, f"char subvstr[4], {versions}, short pad"),
        "ID": (68, "char name[66], short flag"),
        "Library": (72, "ID id, ushort flag, short pad"),
        "Object": (96, "ID id, short type, short pad, float loc[3], float size[3]"),
    }
    sizes = [*simple.values(), *(size for size, _ in structures.values())]
    types, names, table = [*simple, *structures], [], b""
    for structure, (_, members) in structures.items():
        fields = [member.split() for member in members.split(", ")]
        table += pack("<hh", types.index(structure), len(fields))
        for kind, name in fields:
            names += [name] * (name not in names)
            table += pack("<hh", types.index(kind), names.index(name))

    def strings(kind: bytes, values: list[str]) -> bytes:
        data = b"".join(value.encode() + b"\0" for value in values)
        return align(kind + pack("<i", len(values)) + data, 4)

    def block(code: bytes, structure: str, address: int, data: bytes) -> bytes:
        """Returns a block that holds one structure."""
        index = list(structures).index(structure)
        if long:
            return pack("<4siQqq", code, index, address, len(data), 1) + data
        return pack("<4siQii", code, len(data), address, index, 1) + data

    catalog = b"SDNA" + strings(b"NAME", names) + strings(b"TYPE", types)
    catalog += align(b"TLEN" + pack(f"<{len(sizes)}h", *sizes), 4)
    catalog += b"STRC" + pack("<i", len(structures)) + table
    # Name and flag of the object, type (empty), padding, position, scale
    empty = b"OBFixture".ljust(66, b"\0") + pack("<3h6f", 0, 0, 0, 1, 2, 3, 1, 1, 1)
    # Size of the pointers and byte order, after the size of the header and its version since 5.0
    header = f"BLENDER17-01v{version:04}" if long else f"BLENDER-v{version}"
    data = header.encode()
    data += block(b"GLOB", "FileGlobal", 1, pack("<4s4h", b"0000", 0, version, 0, 0))
    data += block(b"OB\0\0", "Object", 2, empty) + block(b"DNA1", "Link", 3, catalog)
    return data + block(b"ENDB", "Link", 0, b"")


for number, version in enumerate((405, 503), 1):
    fixture(
        f"model/blender_{number}.blend",
        opens=command(
            *("blender", "--background", "--factory-startup", "{}", "--python-expr"),
            "import bpy; print(*((item.name, *item.location) for item in bpy.data.objects))",
            output="('Fixture', 1.0, 2.0, 3.0)\n",
        ),
    )(partial(blender, version))


@fixture(
    "model/cinema4d.c4d",
    opens=rodeo("c4d", '"Fixture","xyz":[0.5,0.5,-0.5,0.5,0.5,0.5,-0.5,0.5,0.5,-0.5,0.5,-0.5,'),
)
def cinema4d() -> bytes:
    """A cube with sides of 1 cm.

    Maxon does not document this format: this is what other programs know of it.
    """

    def chunk(kind: int, level: int, *values: bytes) -> bytes:
        return b"\1" + pack(">II", kind, level) + b"".join(values) + b"\2"

    def integer(value: int) -> bytes:
        return b"\x0f" + pack(">i", value)

    def vector(*values: float) -> bytes:
        return b"\x17" + pack(">3d", *values)

    release, name = 2026_000, "Fixture".encode("utf-16-be")
    # Type (cube) and name, then position, scale, rotation and matrix
    record = chunk(110064, 0, integer(5159), b"\x82" + pack(">I", len(name)) + name)
    matrix = b"\x19" + pack(">12d", *(0, 0, 0), *(1, 0, 0), *(0, 1, 0), *(0, 0, 1))
    placement = chunk(110052, 0, vector(0, 0, 0), vector(1, 1, 1), vector(0, 0, 0), matrix)
    # Parameters: lengths of the sides
    lengths = chunk(132, 0, integer(-1), integer(1100), integer(23), vector(1, 1, 1))
    cube = chunk(5154, 0, record, placement, chunk(110050, 0, lengths))
    document = chunk(110059, 0, chunk(110024, 2, integer(release), cube))
    return b"QC4DC4D6" + pack(">IB", release, 0) + document


# Prints the triangle that the parsers of the Maya Scene IO add-on find in a scene
MAYA = python(
    """
import sys
from urllib.request import urlretrieve
source = "https://raw.githubusercontent.com/MenuuTUX/maya-scene-io"
source += "/076671765ae70e732017dfc44fd2715bbef101ab/maya_scene_importer"
for name in ("ma_parser", "mb_parser"):
    urlretrieve(f"{source}/{name}.py", f"{name}.py")
sys.path.insert(0, ".")
import ma_parser, mb_parser
scene = (mb_parser if path.endswith(".mb") else ma_parser).parse_file(path)
for name, _, values in scene.nodes["FixtureShape"].set_attrs:
    print(name[:2], *(value if isinstance(value, str) else f"{value:g}" for value in values))
""",
    output=f"vt {TEXT}\ned 0 1 0 1 2 0 2 0 0\nfc f 3 0 1 2\n",
)


@fixture("model/maya_ascii.ma", opens=MAYA)
def maya_ascii() -> bytes:
    """A triangle."""
    return f"""//Maya ASCII 2026 scene
//Name: Fixture.ma
//Codeset: 1252
requires maya "2026";
currentUnit -l centimeter -a degree -t film;
fileInfo "application" "{CREATOR}";
createNode transform -n "Fixture";
createNode mesh -n "FixtureShape" -p "Fixture";
	setAttr -s 3 ".vt[0:2]"  {TEXT};
	setAttr -s 3 ".ed[0:2]"  0 1 0 1 2 0 2 0 0;
	setAttr -s 1 ".fc[0]" -type "polyFaces"
		f 3 0 1 2;
// End of Fixture.ma
""".encode()


def maya_binary(version: int) -> bytes:
    """A triangle in the scene of a version of Maya, whose sizes have 64 bits since 2014."""
    size, padding = (">I", 4) if version < 2014 else (">4xQ", 8)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return kind + pack(size, len(data)) + align(data, padding)

    def group(kind: bytes, *chunks: bytes) -> bytes:
        data = kind + b"".join(chunks)
        return b"FOR%d" % padding + pack(size, len(data)) + data

    # The nodes have an identifier since Maya 2016
    identifier = (bytes(15) + b"\1") * (version >= 2016)
    header = group(
        b"HEAD",
        chunk(b"VERS", str(version).encode()),
        *(chunk(kind, unit) for kind, unit in ((b"LUNI", b"cm"), (b"TUNI", b"film"))),
        *(chunk(b"AUNI", b"deg"), chunk(b"FINF", f"application\0{CREATOR}\0".encode())),
    )
    # Vertices; edges, which are hard; edges of the face, until its last one; normals, textures
    hard, last = 1 << 31, 3 << 29
    record = pack(">I9f", 9, *NUMBERS) + pack(">7I", 6, hard, 1, hard | 1, 2, hard | 2, 0)
    record += pack(">4I", 3, 0, 1, last | 2) + zeros(8)
    transform = group(b"XFRM", chunk(b"CREA", b"\0Fixture\0" + identifier))
    names = b"\0FixtureShape\0Fixture\0"
    mesh = group(b"DMSH", chunk(b"CREA", names + identifier), chunk(b"MESH", b"o\0\0" + record))
    return group(b"Maya", header, transform, mesh)


for number, version in enumerate((2013, 2026), 1):
    fixture(f"model/maya_binary_{number}.mb", opens=MAYA)(partial(maya_binary, version))


@fixture(
    "model/opennurbs.3dm",
    opens=python(
        "import rhino3dm; file = rhino3dm.File3dm.Read(path);"
        " print(file.ArchiveVersion, *(item.Geometry.Location for item in file.Objects))",
        "rhino3dm",
        output="50 1,2,3\n",
    ),
)
def rhinoceros_3d() -> bytes:
    """A point, in the version 5 of the openNURBS archive."""

    def short(kind: int, value: int = 0) -> bytes:
        """Returns a chunk that only holds a number, in place of its size."""
        return pack("<Iq", kind, value)

    def chunk(kind: int, data: bytes, *children: bytes) -> bytes:
        """Returns a chunk, whose data is followed by a CRC-32 when its type asks for one."""
        content = data + b"".join(children)
        content += pack("<I", crc32(data)) * (kind >> 15 & 1)
        return short(kind, len(content)) + content

    def table(kind: int, *records: bytes) -> bytes:
        return chunk(0x10000000 | kind, b"", *records, short(0xFFFFFFFF))

    # Class of the point, position after a version, end of the class
    identifier = chunk(0x2FFFB, guid("C3101A1D-F157-11D3-BFE7-0010830122F0"))
    position = chunk(0x2FFFC, b"\x10" + pack("<3d", 1, 2, 3))
    point = chunk(0x27FFA, b"", identifier, position, short(0x80027FFF))
    # Type of the object (point), object, end of the record
    record = chunk(0x20008070, b"", short(0x82000071, 1), point, short(0x8200007F))
    data = f"3D Geometry File Format {50:8}".encode() + chunk(1, CREATOR.encode() + b"\x1a\0")
    # Properties, with the version of the library
    data += table(0x14, short(0xA0000026, 2026_01_01_8))
    # Settings, bitmaps, textures, materials, lines, layers, groups, fonts, dimensions, lights,
    # hatches and blocks
    for kind in (0x15, 0x16, 0x25, 0x10, 0x23, 0x11, 0x18, 0x19, 0x20, 0x12, 0x22, 0x21):
        data += table(kind)
    # Objects, history, size of the file
    data += table(0x13, record) + table(0x26)
    return data + chunk(0x7FFF, pack("<Q", len(data) + 20))


def framed(text: str) -> bytes:
    """Returns a text the way the library MFC of Microsoft writes it."""
    return b"\xff\xfe\xff" + bytes([len(text)]) + text.encode("utf-16-le")


def declared(name: str, version: int = 1) -> bytes:
    """Returns the declaration of a class, the way the same library writes it."""
    return pack("<3H", 0xFFFF, version, len(name)) + name.encode()


@fixture(
    "model/sketchup.skp",
    opens=python(
        "import json, skpwright; run = json.loads(skpwright.open(path).mesh_json())['runs'][0];"
        " print(run['vertices_m'], run['faces'][0]['outer'])",
        "skpwright",
        output="[[0.0, 0.0, 0.0], [0.0254, 0.0, 0.0], [0.0, 0.0254, 0.0]] [1, 2, 0]",
    ),
)
def sketchup() -> bytes:
    """A triangle, in the format of SketchUp 2025.

    Trimble does not document this format, and SketchUp asks for styles that are missing here.
    """

    def record(tag: int, *content: bytes) -> bytes:
        data = b"".join(content)
        return pack("<HI", tag, len(data)) + data

    def entity(number: int) -> bytes:
        return record(0x05DC, record(0x05DE, bytes([number])))

    def drawn(number: int) -> bytes:
        """Returns the identifier and the flags of an entity that is drawn."""
        return record(0x07D0, entity(number), record(0x07D3, b"\6"))

    # The layer is the entity 1; the vertices follow, then the edges, then the face
    layer = record(0x3C8C, entity(1), record(0x3C8D, b"Layer0"), record(0x3C8E, b"\0"))
    vertices, edges, uses = b"", b"", b""
    for number, point in enumerate(TRIANGLE):
        vertices += record(0x09C4, entity(2 + number), record(0x09C5, pack("<3d", *point)))
        ends = [record(0x0BB9 + end, bytes([2 + (number + end) % 3])) for end in range(2)]
        edges += record(0x0BB8, drawn(5 + number), *ends)
        # Edge of the outline, which keeps its direction
        uses += record(0x0FA0, record(0x0FA1, bytes([5 + number])), record(0x0FA2, b"\0"))
    plane = record(0x0DAD, pack("<4d", 0, 0, 1, 0))
    outline = record(0x0DAE, record(0x1194, record(0x1195, uses)))
    face = record(0x0DAC, drawn(8), plane, outline)
    entities = record(
        0x1388, *(record(0x1389, vertices), record(0x138A, edges)), record(0x138B, face)
    )
    model = record(
        0x01F4,
        *(record(0x0063, zeros(4)), record(0x020A, b"meta/meta.dat")),
        # Next identifier, layers with the current one, entities
        record(0x01F5, record(0x03E8, record(0x03E9, b"\x09"))),
        record(0x01F8, record(0x3A98, record(0x3A99, layer), record(0x3A9A, b"\1"))),
        record(0x01F6, entities),
    )
    version = "25.0.571"
    metadata = record(
        0x0064,
        record(0x0075, version.encode()),
        # Year of the release, versions of the container and of the model, identifier, unit
        *(record(tag, pack("<H", value)) for tag, value in ((0x76, 24), (0x73, 1), (0x74, 17))),
        *(record(0x0066, bytes(15) + b"\1"), record(0x006D, b"Inches")),
    )
    # The checksum covers the CRC-32 of both members, the first inverted, the second less 42
    checksum = crc32(pack("<II", crc32(metadata) ^ 0xFFFFFFFF, crc32(model) - 42))
    # Size of this header, versions of the container and of the model, checksum
    header = b"VFF" + pack("<HHHI", 8, 1, 17, checksum)
    container = zip_file({"meta/meta.dat": metadata, "model.dat": model})
    return framed("SketchUp Model") + framed(f"{{{version}}}") + header + container


def acis() -> bytes:
    """Returns a body made of an isolated point, in the binary form of the Autodesk kernel."""

    def text(value: str, kind: bytes = b"\x07") -> bytes:
        return kind + bytes([len(value)]) + value.encode()

    def link(index: int = -1) -> bytes:
        return pack("<Bi", 12, index)

    def record(kind: str, *fields: bytes) -> bytes:
        """Returns a record without attribute, history nor owner."""
        history = pack("<Bi", 4, -1)
        return text(kind, b"\x0d") + link() + history + link() + b"".join(fields) + b"\x11"

    records = [
        text("asmheader", b"\x0d") + link() + pack("<Bi", 4, -1) + text("227.0.0.0") + b"\x11",
        # First lump, first wire, transformation
        record("body", link(2), link(), link()),
        # Next lump, first shell, body
        record("lump", link(), link(3), link(1)),
        # Next shell, first group, first face, first wire, lump
        record("shell", link(), link(), link(), link(4), link(2)),
        # Next wire, first edge, shell, vertex, side (outside)
        record("wire", link(), link(), link(3), link(5), b"\x0b"),
        # Edge or wire, its rank, point
        record("vertex", link(4), pack("<Bi", 4, -1), link(6)),
        record("point", b"\x13" + pack("<3d", 1, 2, 3)),
    ]
    # Version, number of records, of entities, flags
    header = b"ASM BinaryFile4" + pack("<IIII", 22700, len(records), 2, 0)
    header += text(CREATOR) + text(CREATOR) + text("Thu Jan 01 00:00:00 2026")
    # Millimeters in a unit, tolerances of the positions and of the directions
    header += b"".join(b"\6" + pack("<d", value) for value in (10, 1e-6, 1e-10))
    end = b"".join(text(value, b"\x0e") for value in ("End", "of", "ASM")) + text("data", b"\x0d")
    return header + b"".join(records) + end


def counted(text: str, encoding: str = "utf-16-le") -> bytes:
    """Returns a text that follows its length."""
    return pack("<I", len(text)) + text.encode(encoding)


def fusion(asset: str) -> bytes:
    """A design whose only body is a point.

    Autodesk does not document this format, and the history of the design is missing here.
    """
    identifiers = [f"00000000-0000-0000-0000-{number:012}" for number in range(6)]

    # Versions, type of the document, extension, names, identifiers of the document
    document = counted("3-2-0-0", "ascii") + counted("FusionDocType", "ascii")
    document += b"".join(map(counted, (".f3d", "Fixture", "", *identifiers[1:3])))
    # Build, then nothing; active asset, folder of the only asset, no other folder
    document += pack("<5I", 1234, 0, 0, 0, 0) + counted(identifiers[3])
    document += pack("<I", 1) + counted(asset) + pack("<I", 0)
    # Folder, identifiers of the asset, type, revision, no capability, second type
    manifest = b"".join(map(counted, (asset, *identifiers[3:5]))) + counted(
        "FusionAssetType", "ascii"
    )
    manifest += pack("<II", 20, 0) + counted("Neutron3DAssetType", "ascii") + b"\0" + pack("<I", 0)
    folder = f"{asset}[Active]"
    return zip_file(
        {f"{folder}/{name}": b"" for name in ("", "Previews/", "Breps.BlobParts/", "Design1/")}
        | {"Manifest.dat": document, f"{folder}/Manifest.dat": manifest}
        | {f"{folder}/Breps.BlobParts/BREP.{identifiers[5]}.smb": acis()}
    )


for name, asset, options in (
    ("fusion360.f3d", "FusionAssetName", ()),
    ("autodesk123d.123dx", "Fusion", ("--input-format", "f3d")),
):
    fixture(
        f"model/{name}",
        opens=every(cadmpeg("points: 1", *options), seven_zip("Manifest.dat")),
    )(partial(fusion, asset))


def inventor(segment: str, identifier: str, body: bytes = b"") -> bytes:
    """A document of Inventor 2021, whose database has one segment."""

    def table(size: int, *rows: bytes) -> bytes:
        return pack("<I", len(rows)) + b"".join(rows) + pack("<I", 4 + size * len(rows))

    # Revision, minor and major versions, state; identifier that a real file draws at random
    release, own = bytes([0, 0, 25]) + zeros(5), bytes(15) + b"\1"
    date = pack("<Q", (DATE + 11_644_473_600) * 10_000_000)
    # Identifier, schema, creation, last save, note
    database = own + pack("<I", 31) + 2 * (release + date) + counted("")
    # Number of segments; name, identifiers, counters and states, type, state, version; the rest
    name = f"{segment}Segment"
    registry = pack("<I", 1) + counted(name) + own + zeros(48) + counted(f"{name}Type")
    registry += zeros(8) + release + zeros(16)
    records, kinds = [], []
    if body:
        # State, type, value, schema, body, selected key, history and end
        record = pack("<IHII", 0, 0, 0, 25) + body
        records.append(record + pack("<I?iBII", 0, False, -1, 0, 0, 0xFFFFFFFF))
        # Type of the record: the kernel
        kinds.append(bytes.fromhex("5c5945f6d5113313100060a6bba647b5") + zeros(12))
    # Sizes of the records, blocks, properties and types; empty sections, then the last one
    tables = zeros(14) + table(4, *(pack("<I", 1 << 31 | len(record)) for record in records))
    tables += table(10) + table(28) + table(28, *kinds) + pack("<I", 0xFFFFFFFF)
    tables += pack("<II", 4, 0) * 5 + pack("<II", 4, 18) + zeros(72) + own
    metadata = counted("RSe Meta Stream Version 8", "ascii")
    metadata += pack("<9H", 8, 0, 0, 0, 0, 25, 0, 0, 0)
    metadata += counted(name) + own + zeros(20) + b"\1" + zlib_stream(tables)
    # Selector of the type, record, its size again, end of its trailer
    data = b"".join(pack("<I", 0x100) + record + pack("<IB", len(record), 0) for record in records)
    data = zeros(16) + b"\0\1" + zlib_stream(data + pack("<I", 0xFFFFFFFF))
    streams = {"RSeDbRevisionInfo": pack("<II", 3, 0), "RSeSegInfo": registry}
    streams |= {"Mfixture": metadata, "Bfixture": data, "V31": {"RSeDb": database}}
    return compound_file({"RSeStorage": streams}, identifier)


@fixture("model/autodesk_inventor_part.ipt", opens=cadmpeg("points: 1"))
def autodesk_inventor_part() -> bytes:
    """A part whose body is a point.

    Autodesk does not document this format, and the segments of the history are missing here.
    """
    return inventor("PmBrep", "4D29B490-49B2-11D0-93C3-7E0706000000", acis())


for name, segment, identifier, missing in (
    ("assembly.iam", "AmDc", "E60F81E1-49B3-11D0-93C3-7E0706000000", "components"),
    ("drawing.idw", "DlDocDc", "BBF9FDF1-52DC-11D0-8C04-0800090BE8EC", "sheets"),
    ("presentation.ipn", "DxDocDc", "76283A80-50DD-11D3-A7E3-00C04F79D7BC", "views"),
):
    fixture(
        f"model/autodesk_inventor_{name}",
        incomplete=f"the {missing}, since Autodesk does not document the segments of its database",
    )(partial(inventor, segment, identifier))


def parasolid() -> bytes:
    """Returns a partition of Parasolid 14 whose only body is a point, framed as SolidWorks does."""

    def node(kind: int, index: int, form: str, *fields: object) -> bytes:
        """Returns the first node of a type, which has the fields that it had in Parasolid 13."""
        return pack(f">HBH{form}", kind, 0xFF, index, *fields)

    version = b": TRANSMIT FILE (partition) created by modeller version 1400068"
    schema = b"SCH_1400068_14000_13006"
    data = b"PS\0\0" + pack(">H", len(version)) + version + pack(">I", len(schema)) + schema
    # Number of the types of nodes, size of the fields of the user
    data += pack(">HI", 102, 0)
    # The index of a node is stored plus one, so that 1 stands for none
    null, world, body, region, shell, vertex, point = range(1, 8)
    # Assembly, attribute, body, transformation, surface, curve, point; changed since its start;
    # definition of attributes, highest and current marks
    data += node(101, world, "7H?H2I", *[null] * 2, body, *[null] * 4, True, null, 1, 1)
    # Highest identifier; attributes, chains, surface, curve, point and key; size and precision;
    # instance, next, previous; state, owner, type (wire), state of the geometry; shell, then
    # surfaces, curves and points of the boundary; region, edge, vertex
    owners = [*[null] * 3, 1, world, 2, 1, *(shell, null, null, point), *(region, null, vertex)]
    data += node(12, body, "I6H2d3HBHBBH3H3H", 5, *[null] * 6, 1000, 1e-8, *owners)
    # Identifier, attributes, body, next, previous, shell, type (void)
    data += node(19, region, "I5Hc", 2, null, body, null, null, shell, b"V")
    # Identifier, attributes, body, next, face, edge, vertex, region, front face
    data += node(13, shell, "I8H", 3, null, body, null, null, null, vertex, region, null)
    # Identifier, attributes, fin, previous, next, point, tolerance (none), owner
    data += node(18, vertex, "I5HdH", 4, *[null] * 4, point, -3.14158e13, shell)
    # Identifier, attributes, owner, next, previous, position in meters
    data += node(29, point, "I4H3d", 5, null, vertex, null, null, 1, 2, 3) + pack(">HH", 1, null)
    stream = zlib_stream(data)
    # Identifier of the frame, sizes, compressed data, end
    frame = guid("71D51D23-81DA-A248-A858-98B21B89EF99") + pack("<II", len(data), len(stream))
    frame += stream + zeros(8)
    return pack("<I", len(frame)) + frame


def solidworks_archive(members: dict[str, bytes]) -> bytes:
    """Returns the container of SolidWorks since 2015, a ZIP archive with other signatures.

    They come from a key at its start, which its offsets do not count, and the halves of each byte
    of its names are swapped. Decoys surround the records of most real files: they are missing
    here, since no reader needs them.
    """
    # Low bytes of the numbers that rand gives in Windows; a real file takes any sixteen of them
    state, numbers = 1, []
    for _ in range(32):
        state = (state * 214013 + 2531011) % (1 << 32)
        numbers.append(state >> 16 & 0xFF)
    key, *signatures = (bytes(numbers[at : at + 4]) for at in range(16, 32, 4))
    local, central, end = (signature[::-1] for signature in signatures)
    body = directory = b""
    for path, content in sorted(members.items()):
        name = bytes(byte >> 4 | byte << 4 & 0xF0 for byte in path.encode())
        data = deflate(content)
        # Version, flags, method, time, date (2026-01-01), CRC-32, sizes, length of the name
        header = pack("<HHHHH", 20, 6, 8, 0, 0x5C21)
        header += pack("<IIIHH", crc32(content), len(data), len(content), len(name), 0)
        directory += central + zeros(2) + header + pack("<HHHII", 0, 0, 0, 0, len(body)) + name
        body += local + header + name + data
    count = len(members)
    end += pack("<HHHHIIH", 0, 0, count, count, len(directory), len(body), 0)
    return key + b"\0\0\0\4" + body + directory + end


def solidworks(
    version: int, number: int, members: dict[str, bytes], settings: bytes = b"\0\0\0\1"
) -> bytes:
    """Returns a document of SolidWorks 2014 (version 7000) or 2024 (17000).

    Its kind is a number in its class. The older container takes up to 4.6 KB, since it is made of
    sectors of 512 bytes. The newer one lacks the description of its package and its previews, as
    some real parts do.
    """
    identifier = f"83A33D{number}-27C5-11CE-BFD4-00400513BB57"
    users = declared("su_CStringArray", 0) + pack("<H", 1) + framed(CREATOR)
    # Number of versions, unknown values, date, note, version
    history = declared("moVersionHistory_c") + pack("<I3HI", 1, 0, 0, 0, DATE) + framed("")
    # Number of builds, the only one (day 1 of 2026), end
    history += pack("<I", version) + declared("moDateCodeHistory_c")
    history += pack("<III", 1, 1 << 24 | 2026_001, 0) + b"\xff" * 4 + zeros(14)
    members |= {
        # Unknown values, class, start of the settings
        "Contents/Definition": pack("<5I", 7, 0, 50, 1, 1) + guid(identifier) + settings,
        "Header2": declared("moHeader_c") + pack("<I", 1) * (version > 10000) + users,
        # Number of sessions
        f"_MO_VERSION_{version}/Biography": declared("moBiography_c") + zeros(4),
        f"_MO_VERSION_{version}/History": history,
    }
    if version < 8000:
        storages: dict = {}
        for path, content in members.items():
            folder, _, name = path.rpartition("/")
            (storages.setdefault(folder, {}) if folder else storages)[name] = content
        return compound_file(storages, identifier)
    schema = f"{OPEN_XML}/officeDocument/2006"
    properties = (
        f'{XML}<Properties xmlns="{schema}/custom-properties" xmlns:vt="{schema}/docPropsVTypes">'
        '<propertySection xmlns="" name="UserDefinedProperties"'
        ' fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}"/></Properties>'
    )
    keywords = f'{XML}<Keywords id="{DATE}" Name="Fixture"/>'
    members |= {
        # Date and number of changes
        "ModelStamps": pack("<III", DATE, 1, 1),
        "docProps/custom.xml": properties.encode(),
        "swXmlContents/KeyWords": b"\x86" + keywords.encode(),
    }
    return solidworks_archive(members)


def solidworks_model(version: int, kind: str, extension: str, part: bool = False) -> bytes:
    """Returns the description of a document, which may have a part as its component."""
    files = f'<swFile id="1" swDocType="{kind}" swPath="Fixture.{extension}"/>'
    models = component = ""
    if part:
        files += '<swFile id="2" swDocType="PART" swPath="Part.SLDPRT"/>'
        models = '<swModel id="4" swName="Part" swConfigurationName="Default" swFileRef="2"/>'
        component = (
            '<swReference id="5" swName="Part" swReferenceNumber="1" swModelRef="4"'
            ' swTransform="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>'
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\r\n<swSolidWorks'
        f' xmlns="http://www.solidworks.com/sw2003/schema" swVersion="{version}">'
        f'<swHeader>{files}</swHeader><swModelList>{models}<swModel id="3" swName="Fixture"'
        f' swConfigurationName="Default" swFileRef="1">{component}</swModel></swModelList>'
        '<swConfigurationList><swConfiguration id="6" swName="Default"'
        ' swMostRecentConfiguration="YES" swModelRef="3"/></swConfigurationList></swSolidWorks>'
    ).encode()


def solidworks_part(version: int) -> bytes:
    """A part whose body is a point.

    Dassault Systèmes does not document this format, and the history of the part is missing here.
    """
    members = {"swXmlContents/Features": solidworks_model(version, "PART", "SLDPRT")}
    return solidworks(version, 30, members | {"Contents/Config-0-Partition": parasolid()})


def solidworks_assembly(version: int) -> bytes:
    """An assembly of one part, which is another file, without any constraint on its position.

    Dassault Systèmes does not document this format, and the settings of the assembly are missing
    here.
    """
    tree = solidworks_model(version, "ASSEMBLY", "SLDASM", part=True)
    # Index of the next object, number of constraints
    constraints = pack("<IH", 1, 0)
    members = {"swXmlContents/COMPINSTANCETREE": tree, "Contents/Config-0-MatesList": constraints}
    return solidworks(version, 36, members)


def solidworks_drawing(version: int) -> bytes:
    """A drawing of one empty sheet.

    Dassault Systèmes does not document this format: only the name and the size of the sheet are
    here.
    """
    members = {
        # Number of sheets, name, index of the current one
        "SheetPreviews/SheetNames": pack("<H", 1) + framed("Fixture") + zeros(4),
        "DWG/DWG_HEADER": b"\0\0\2\0",
        # Number of views
        "Contents/VBLists": zeros(8),
    }
    # Width and height, state, format of the sheet
    sheet = declared("moDrawing_c") + pack("<dd", 1, 1) + b"\1" + zeros(7) + framed("*.drt")
    return solidworks(version, 34, members, sheet)


for number, version in enumerate((7000, 17000), 1):
    release = f"definition SOLIDWORKS {2007 + version // 1000} 0"
    for extension, make, decoded, content in (
        ("sldprt", solidworks_part, "points: 1", f"part {release} wire"),
        ("sldasm", solidworks_assembly, "occurrences: 1", f"assembly {release} Part-1"),
        ("slddrw", solidworks_drawing, "1 named sheet", f"drawing {release} Fixture"),
    ):
        fixture(
            f"model/{make.__name__}_{number}.{extension}",
            opens=every(cadmpeg(decoded), solidseas(content)),
        )(partial(make, version))


@fixture(
    "model/spaceclaim_document.scdoc",
    incomplete="the settings and the signature of the design, which Ansys does not document",
)
def spaceclaim_document() -> bytes:
    """A design with an empty part."""
    site = "http://www.spaceclaim.com"
    properties = (
        f'{XML}<Properties xmlns="{site}/designDocument/appProperties"><Application>SpaceClaim'
        "</Application><LengthType>MM</LengthType><AppVersion>1.0.0.0</AppVersion></Properties>"
    )
    document = (
        f'{XML}<Document version="1.590" xmlns="urn:core"><nextId>5</nextId>'
        '<Design Id="0:1" xmlns="urn:nom"><nextId>1</nextId><PartDef Id="0:2"><type>Normal</type>'
        '</PartDef></Design><PresentationDef Id="0:3" xmlns="urn:nom"><RootCaptionDef Id="0:4">'
        "<subjectId>0:2</subjectId><name>Fixture</name></RootCaptionDef></PresentationDef>"
        "</Document>"
    )
    parts = {"docProps/app.xml": properties, "SpaceClaim/document.xml": document}
    links = {
        "/docProps/app.xml": f"{site}/relationships/internal/appProperties",
        "/SpaceClaim/document.xml": f"{site}/relationships/internal/mainDocument",
    }
    return open_package(
        {name: ("application/xml", part) for name, part in parts.items()},
        {"_rels/.rels": relationships(links)},
    )


@fixture(
    "model/autodesk_alias_1.wire",
    incomplete="the scene, since Autodesk does not document the packets that describe it",
)
def autodesk_alias() -> bytes:
    """A file of Alias 2024 without any scene, whose format dates from StudioTools 10.

    Its structure was worked out from the sample files that Autodesk publishes.
    """
    fields = {"product": "AutoStudio", "release": 0, "version": "V10.0", "cut": 202601010000}
    fields |= {"written": DATE, "coord": 0, "screenx": 0, "screeny": 0, "author": ""}
    fields |= {"checksummed": 1, "compressed": 1}
    header = "StudioPacketFile\neliFtekcaPoidutS\n1\nmodelFile\n@\n"
    header += "".join(f"{name} {value}\n" for name, value in fields.items()) + "@\n"
    # Versions, sizes of the types of the C language, names of the packets
    data = b"^@\n1\n1 1 1\n1 2 4 8 4 8 8\n@\n   0 packetFile_string\n   1 packetFile_EOF\n@\n"
    # Type, version, size, number and content of a text, then type, version and size of the end
    data += pack("<4I", 0, 1, 12, 1) + b"Fixture\0" + pack("<3I", 1, 0, 0)
    # Stream of the program compress, with a code of 9 bits for each byte and for the end
    bits = sum(code << 9 * index for index, code in enumerate([*data, 257]))
    data = b"\x1f\x9d\x90" + bits.to_bytes(9 * len(data) // 8 + 2, "little")
    # Size, its complement and the sum of the words, before each 4 KB of the stream
    words = unpack(f">{(len(data) + 1) // 2}H", align(data, 2))
    packet = pack(">IIH", len(data), len(data) ^ 0xFFFFFFFF, sum(words) % 0xFFFF) + data
    return b"\x8f" + header.encode() + packet


@fixture(
    "model/autodesk_alias_2.wire",
    incomplete="everything after the header, since Autodesk does not document this format",
)
def autodesk_alias_studio() -> bytes:
    """The header of a scene of Alias Studio 9: twelve unknown bytes, the program, its version."""
    return zeros(12) + b"Alias Studio".ljust(24, b"\0") + b"09.0"


def plot(description: str, drawing: str, kind: str) -> tuple[str, str]:
    """Returns the manifest of a DWF package and the description of its only page."""
    role = 'role="2d streaming graphics"'
    manifest = (
        f'{XML}<dwf:Manifest xmlns:dwf="DWF-Manifest:6.0" version="6.0" objectId="1">'
        '<dwf:Interfaces><dwf:Interface name="ePlot" href="http://www.autodesk.com/viewers"'
        ' objectId="715941D4-1AC2-4545-8185-BC40E053B551"/></dwf:Interfaces><dwf:Sections>'
        '<dwf:Section type="com.autodesk.dwf.ePlot" name="Fixture" title="Fixture">'
        f'<dwf:Source href="Fixture" provider="{CREATOR}"/><dwf:Toc>'
        f'<dwf:Resource role="descriptor" mime="text/xml" href="{description}"/>'
        f'<dwf:Resource {role} mime="{kind}" href="{drawing}"/>'
        "</dwf:Toc></dwf:Section></dwf:Sections></dwf:Manifest>"
    )
    page = (
        f'{XML}<ePlot:Page xmlns:ePlot="DWF-ePlot:6.0" version="6.0" name="Fixture" plotOrder="1">'
        '<ePlot:Paper units="mm" width="1" height="1" clip="0 0 1 1"/><ePlot:Resources>'
        f'<ePlot:GraphicResource {role} mime="{kind}" href="{drawing}"/>'
        "</ePlot:Resources></ePlot:Page>"
    )
    return manifest, page


def ezdwf(figure: str) -> Reader:
    """Returns a reader that looks for a figure in a drawing without any defect."""
    code = (
        "import ezdwf; drawing = ezdwf.readfile(path); figure = drawing.query('*')[0];"
        " points = [(point.x, point.y) for point in figure.points];"
        " print(len(drawing.diagnostics), figure.kind, points)"
    )
    return python(code, "ezdwf", output=f"0 {figure}")


@fixture(
    "model/design_web_format.dwf",
    opens=ezdwf("POLYLINE [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (0.0, 0.0)]"),
)
def design_web_format() -> bytes:
    """A DWF 6 package with the outline of the triangle."""
    names = "Fixture/descriptor.xml", "Fixture/drawing.w2d"
    manifest, page = plot(*names, "application/x-w2d")
    points = " ".join(f"{x},{y}" for x, y, _ in (*TRIANGLE, TRIANGLE[0]))
    drawing = f"(W2D V06.00)\r\nP 4 {points}\r\n(EndOfDWF)\r\n"
    parts = dict(zip(names, (page, drawing), strict=True))
    return b"(DWF V06.00)" + zip_file({"manifest.xml": manifest} | parts)


@fixture(
    "model/design_web_format_xps.dwfx", opens=ezdwf("PATH [(0.0, 96.0), (1.0, 96.0), (0.0, 95.0)]")
)
def design_web_format_xps() -> bytes:
    """A DWFx package with the triangle, which is an XPS document too.

    It takes 4.8 KB, since a drawing needs eleven parts and since `zip_file` compresses nothing.
    """
    autodesk = "http://schemas.autodesk.com/dwfx/2007/relationships"
    microsoft = "http://schemas.microsoft.com/xps/2005/06"
    package = "application/vnd.openxmlformats-package"
    kinds = {"rels": f"{package}.relationships+xml", "xml": "text/xml"}
    for extension, name in ("fdseq", "documentsequence"), ("fdoc", "document"), ("fpage", "page"):
        kinds[extension] = f"application/vnd.ms-package.xps-fixed{name}+xml"
    kinds["dwfseq"] = "application/vnd.adsk-package.dwfx-dwfdocumentsequence+xml"
    types = "".join(
        f'<Default Extension="{extension}" ContentType="{kind}"/>'
        for extension, kind in kinds.items()
    )
    folder, sequence = "dwf/documents/1", "DWFDocumentSequence.dwfseq"
    drawing = f"/{folder}/page.fpage"
    manifest, page = plot(f"/{folder}/descriptor.xml", drawing, kinds["fpage"])
    path = '<Path Fill="#000000" Data="M 0,0 L 1,0 0,1 Z"/>'
    return zip_file(
        {
            "[Content_Types].xml": f'<Types xmlns="{OPEN_XML}/package/2006/content-types">'
            f"{types}</Types>",
            "_rels/.rels": relationships(
                {
                    "/s.fdseq": f"{microsoft}/fixedrepresentation",
                    f"/{sequence}": f"{autodesk}/documentsequence",
                }
            ),
            "s.fdseq": f'<FixedDocumentSequence xmlns="{microsoft}">'
            '<DocumentReference Source="/d.fdoc"/></FixedDocumentSequence>',
            "d.fdoc": f'<FixedDocument xmlns="{microsoft}"><PageContent Source="{drawing}"/>'
            "</FixedDocument>",
            drawing[1:]: f'<FixedPage xmlns="{microsoft}" xml:lang="und" Width="96" Height="96">'
            f"{path}</FixedPage>",
            sequence: '<DWFDocumentSequence xmlns="http://schemas.dwf.autodesk.com/dwfx/2006/11">'
            f'<ManifestReference Source="/{folder}/manifest.xml"/></DWFDocumentSequence>',
            f"_rels/{sequence}.rels": relationships(
                {f"/{folder}/manifest.xml": f"{autodesk}/document"}
            ),
            f"{folder}/manifest.xml": manifest,
            f"{folder}/_rels/manifest.xml.rels": relationships(
                {f"/{folder}/descriptor.xml": f"{autodesk}/section"}
            ),
            f"{folder}/descriptor.xml": page,
            f"{folder}/_rels/descriptor.xml.rels": relationships(
                {drawing: f"{autodesk}/graphics2dresource"}
            ),
        }
    )


# Looks for the outline of the triangle in a design of either format
MICROSTATION = every(
    python(
        """
import ezdgn
design = ezdgn.open_document(path)
if isinstance(design, ezdgn.V8Document):
    [shape] = design.models[0].entities
    points = [point.master[:2] for point in shape.data.vertices]
else:
    [shape] = design.entities
    points = shape.vertices_master
print(shape.dxftype(), *points)
""",
        "ezdgn",
        output="SHAPE (0.0, 0.0) (1.0, 0.0) (0.0, 1.0) (0.0, 0.0)",
    ),
    rodeo("dgn", '"points":[{"x":0,"y":0},{"x":1,"y":0},{"x":0,"y":1}'),
)


@fixture("model/microstation_design_1.dgn", opens=MICROSTATION)
def microstation_design() -> bytes:
    """The outline of the triangle, in the format of MicroStation 95.

    The settings, whose size is fixed, only hold the units.
    """

    def integer(value: int) -> bytes:
        """Returns a 32-bit integer, whose most significant half comes first."""
        return pack("<HH", value >> 16, value & 0xFFFF)

    def item(kind: int, level: int, data: bytes) -> bytes:
        """Returns an element, whose size is in 16-bit words without the first two ones."""
        return pack("<BBH", level, kind, len(data) // 2) + data

    # Subunits per unit, positions per subunit, names of the units
    settings = zeros(1108) + integer(1000) + integer(1) + b"m mm" + zeros(412)
    # The limits of an element have the opposite of their sign bit
    limits = b"".join(integer(value | 1 << 31) for value in (0, 0, 0, 1000, 1000, 0))
    corners = (*TRIANGLE, TRIANGLE[0])
    points = b"".join(integer(1000 * x) + integer(1000 * y) for x, y, _ in corners)
    # Group, words before the attributes, properties, style and weight, color, number of corners
    shape = limits + pack("<3HBBH", 0, 19, 0, 0, 0, 4) + points
    # Settings, digitizer, symbology of the levels
    header = item(9, 8, settings) + item(8, 0, zeros(352)) + item(10, 0, zeros(152))
    return header + item(6, 1, shape) + b"\xff\xff"


def zlib_runs(data: bytes) -> bytes:
    """Returns a zlib stream that only shortens null bytes, which depends on no compressor."""
    # Last block, whose codes are fixed
    codes = "110"
    for run in re.findall(rb"\0{4,}|.", data, re.DOTALL):
        codes += f"{run[0] + 0x30:08b}" if run[0] < 144 else f"{run[0] + 0x100:09b}"
        rest = len(run) - 1
        while rest:
            # Copies of the last byte, by 258 or by 3 to 10
            size = 258 if rest == 258 or rest > 260 else min(rest, 10)
            size -= 2 * (rest - size in (1, 2))
            codes += "1100010100000" if size == 258 else f"{size - 2:07b}00000"
            rest -= size
    codes += "0000000"
    stream = int(codes[::-1], 2).to_bytes((len(codes) + 7) // 8, "little")
    return b"\x78\x01" + stream + pack(">I", adler32(data))


@fixture("model/microstation_design_2.dgn", opens=MICROSTATION)
def microstation_design_v8() -> bytes:
    """The outline of the triangle, in the format of MicroStation V8.

    Bentley does not document this format: this is what other programs know of it. It takes 5 KB,
    since a compound file stores its thirteen entries by sectors of 512 bytes.
    """

    def block(size: int, fields: dict[int, bytes]) -> bytes:
        """Returns null bytes, with fields at some offsets."""
        data = bytearray(size)
        for offset, field in fields.items():
            data[offset : offset + len(field)] = field
        return bytes(data)

    def item(
        kind: int, group: int, size: int, fields: dict[int, bytes], texts: dict[int, str]
    ) -> bytes:
        """Returns an element, followed by its texts."""
        links = b""
        for number, text in texts.items():
            # Size in 16-bit words without the first one, kind, number, size of the text
            words = (len(text) + 19) // 8 * 4
            links += pack("<2BH2I", words - 1, 0x10, 0x56D2, number, len(text)) + text.encode()
            links = align(links, 8)
        # Kind and flags, sizes in 16-bit words with and without the texts, group, identifier, date
        start = pack("<4IQd", kind, (size + len(links)) // 2, size // 2, group, kind & 0xFF, date)
        return zeros(4) + block(size, {0: start} | fields) + links

    def page(*items: bytes) -> bytes:
        # Number of elements, version, number of the page, number of elements
        return pack("<4I", len(items), 2, 1, len(items)) + zlib_runs(b"".join(items))

    date, scale, level = 1000.0 * DATE, 1000, 64
    limits = pack("<6q", 0, 0, 0, scale, scale, 0)
    # Version 5 of the format, last identifier, date
    header = {0x114: pack("<3I", 8, 5, 2), 0x128: pack("<I", 96), 0x130: pack("<d", date)}
    # Number of models; flags, number, date, sizes of the entry, of its name and of its description
    index = pack("<4I", 0xAA00BA11, 4, 1, 0) + pack("<2Id4H8x", 0, 0, date, 46, 14, 0, 0)
    settings = {
        0x3C: pack("<5I", 10, 17, 1, 17, 17),
        # Meter and millimeter, as numbers of them in a meter
        0x50: pack("<4d", 1, 1, 1000, 1),
        0x88: pack("<d", date),
        0x90: limits,
        # Positions per meter
        0xE0: pack("<3d", scale, 1, 1),
        0x168: pack("<3d", 1000, 1000, 1),
    }
    # The high bits of a kind tell a drawing in two dimensions, a graphic, a table and its entries
    model = item(0x800042, 32, 0x1F0, settings, {1: "Fixture", 19: "m", 20: "mm"})
    corners = [scale * number for point in (*TRIANGLE, TRIANGLE[0]) for number in point[:2]]
    outline = {0x38: limits, 0x68: pack("<I", 4), 0x70: pack("<8d", *corners)}
    # Number, no parent, displayed and printed
    layer = {0x20: pack("<IiI", level, -1, 0x600000)}
    return compound_file(
        {
            "Dgn~H": pack("<I16x", 0x40001) + zlib_runs(block(1576, header)),
            "Dgn~S": b"\xff" * 208,
            "Dgn~Mf": zlib_runs(block(276, {0: pack("<H", 0x110)})),
            "Dgn^Ix": {"Dgn~Mix": zlib_runs(index + "Fixture".encode("utf-16-le"))},
            "Dgn-Md": {
                "#000000": {
                    # Number of pages
                    "Dgn~Mh": zlib_runs(block(0x1000, {0: pack("<I", 1)}) + model),
                    "Dgn^G": {"$1": page(item(0x10000006, level, 176, outline, {}))},
                }
            },
            "Dgn^Nm": {
                "$1": page(
                    item(0x20000060, 1, 64, {0x20: pack("<I", 1)}, {}),
                    item(0x4000005F, 1, 104, layer, {1: "Default"}),
                )
            },
        }
    )


def dwg_bits(fields: str) -> str:
    """Returns the bits of fields, each made of a letter, a value and `:count` when it is repeated.

    The letters stand for bits (b), a byte (c), a double (r), a double, a 16-bit integer and a
    32-bit integer that have a short form (d, s, l), a text (t), and a handle (h), whose kind of
    reference is before the dot.
    """

    def binary(data: bytes) -> str:
        return "".join(f"{byte:08b}" for byte in data)

    stream = ""
    for field in fields.split():
        field, _, count = field.partition(":")
        kind, value = field[0], field[1:]
        match kind:
            case "b":
                bits = value
            case "c":
                bits = f"{int(value):08b}"
            case "r":
                bits = binary(pack("<d", float(value)))
            case "d":
                number = float(value)
                bits = {0: "10", 1: "01"}.get(number) or "00" + binary(pack("<d", number))
            case "t":
                bits = dwg_bits(f"s{len(value)}") + binary(value.encode())
            case "h":
                code, _, handle = value.partition(".")
                size = (int(handle).bit_length() + 7) // 8
                bits = binary(bytes([int(code) << 4 | size]) + int(handle).to_bytes(size))
            case _:
                number = int(value)
                bits = {0: "10", 256: "11"}.get(number)
                if bits is None and 0 < number < 256:
                    bits = f"01{number:08b}"
                bits = bits or "00" + binary(pack("<h" if kind == "s" else "<i", number))
        stream += bits * int(count or 1)
    return stream


@fixture(
    "model/autocad_drawing.dwg",
    opens=command(
        *("bun", "-e"),
        'import { LibreDwg } from "@mlightcad/libredwg-web@0.10.4";'
        " const reader = await LibreDwg.create(), program = reader.wasmInstance;"
        ' program.FS.writeFile("file", new Uint8Array(await Bun.file("{}").arrayBuffer()));'
        ' const { error, data } = program.dwg_read_file("file");'
        " const { type, corner1, corner2, corner3 } = reader.convert(data).entities[0];"
        " console.log(JSON.stringify([error, type, corner1, corner2, corner3]));",
        output='[0,"3DFACE",{"x":0,"y":0,"z":0},{"x":1,"y":0,"z":0},{"x":0,"y":1,"z":0}]',
    ),
)
def autocad_drawing() -> bytes:
    """A triangle, in the format of AutoCAD 2000, with the objects that every drawing needs."""

    def crc16(data: bytes, initial: int = 0xC0C1) -> int:
        return reflected_crc(data, 0xA001, initial)

    def checked(data: bytes) -> bytes:
        return data + pack("<H", crc16(data))

    def aligned(bits: str) -> bytes:
        bits += "0" * (-len(bits) % 8)
        return int(f"1{bits}", 2).to_bytes(len(bits) // 8 + 1)[1:]

    def section(start: str, data: bytes) -> bytes:
        """Returns a section between two sentinels, which are the opposite of each other."""
        sentinel = bytes.fromhex(start)
        content = checked(pack("<I", len(data)) + data)
        return sentinel + content + bytes(byte ^ 0xFF for byte in sentinel)

    def item(kind: int, handle: int, fields: str, handles: str) -> bytes:
        """Returns an object, which has no extended data."""
        # Type, size in bits before the handles, own handle, extended data
        start, data = dwg_bits(f"s{kind}"), dwg_bits(f"h0.{handle} s0 {fields}")
        size = "".join(f"{byte:08b}" for byte in pack("<I", len(start) + 32 + len(data)))
        content = aligned(start + size + data + dwg_bits(handles))
        return checked(pack("<H", len(content)) + content)

    def difference(value: int, signed: bool) -> bytes:
        """Returns an integer in groups of 7 bits, or 6 bits and a sign for the last one."""
        data, rest, limit = b"", abs(value), 0x40 if signed else 0x80
        while rest >= limit:
            data += bytes([rest & 0x7F | 0x80])
            rest >>= 7
        return data + bytes([rest | 0x40 * (value < 0)])

    # Tables by the type of their object, then handles of the other objects
    tables = {48: 1, 50: 2, 52: 3, 56: 5, 60: 6, 62: 7, 64: 8, 66: 9, 68: 10, 70: 11}
    root, groups, multilines, layer, style, by_layer, by_block, continuous = range(12, 20)
    application, dimension, paper, model, face, seed = 20, 21, 22, 25, 28, 29

    def table(kind: int, *entries: int, special: tuple[int, ...] = ()) -> tuple:
        links = "".join(f" h2.{entry}" for entry in entries)
        links += "".join(f" h3.{entry}" for entry in special)
        fields = f"l0 l{len(entries)}" + " c0" * (kind == 68)
        return kind, tables[kind], fields, f"h4.0 h3.0{links}"

    def entry(name: str) -> str:
        """Returns the first fields of an entry of a table."""
        return f"l0 t{name} b0 s0 b0"

    def entity(mode: str) -> str:
        """Returns the fields that every entity has: no preview, space, color, line, width."""
        return f"b0 {mode} l0 b1 s256 d1 b00 b00 s0 c29"

    def block(handle: int, name: str, content: int = 0) -> list[tuple]:
        """Returns a block, whose header is followed by its first and its last entities."""
        links = f"h4.{handle} h3.0 h5.{layer}"
        ends = f"h4.1 h3.0 h5.0 h3.{handle + 1} h4.{content} h4.{content} h3.{handle + 2} h5.0"
        return [
            (49, handle, f"{entry(name)} b0:5 d0:3 t c0 t l0", ends),
            (4, handle + 1, f"{entity('b00')} t{name}", links),
            (5, handle + 2, entity("b00"), links),
        ]

    # Variables of the dimensions, which a style repeats: sizes, switches, units and tolerances
    sizes = "t t d1 d.18 d.0625 d.38 d.18 d0:4 b0:2 b1:2 b0:2 s0:3 d.18 d.09 d0 d25.4 d1 d0 d1 d.09"
    sizes += " d0 b0 s2 b0:4 s0:4 s4:2 s2:2 s0:2 s2 s46 s0:2 b0:2 s1 s0:3 b0 s3"
    lines = {by_layer: "ByLayer", by_block: "ByBlock", continuous: "Continuous"}
    # Type, handle, fields and related handles of the objects
    objects = [
        table(48, special=(model, paper)),
        *(table(50, layer), table(52, style)),
        table(56, continuous, special=(by_layer, by_block)),
        *(table(60), table(62), table(64), table(66, application), table(68, dimension), table(70)),
        # Dictionaries
        (
            42,
            root,
            "l0 l2 s1 c0 tACAD_GROUP tACAD_MLINESTYLE",
            f"h4.0 h3.0 h2.{groups} h2.{multilines}",
        ),
        *((42, handle, "l0 l0 s1 c0", f"h4.{root} h3.0") for handle in (groups, multilines)),
        (51, layer, f"{entry('0')} s944 s7", f"h4.2 h3.0 h5.0:2 h5.{continuous} h5.0"),
        (53, style, f"{entry('Standard')} b0:2 d0 d1 d0 c0 d.2 ttxt t", "h4.3 h3.0 h5.0"),
        *(
            (57, handle, f"{entry(name)} t d0 c65 c0 c0:256", "h4.5 h3.0 h5.0")
            for handle, name in lines.items()
        ),
        (67, application, f"{entry('ACAD')} c0", "h4.9 h3.0 h5.0"),
        (
            69,
            dimension,
            f"{entry('Standard')} {sizes} s-2:2 b0",
            f"h4.10 h3.0 h5.0 h5.{style} h5.0:4",
        ),
        *(*block(paper, "*Paper_Space"), *block(model, "*Model_Space", face)),
        # First corner, on the ground, then the changes from each corner to the next one
        (
            28,
            face,
            f"{entity('b10')} b1:2 r0:2 b11 r1 b00:2 b11 r0 b11 r1 b00:4",
            f"h3.0 h5.{layer}",
        ),
    ]

    day = DATE // 86400 + 2440588
    # Origin, limits and grid of a space, its coordinate system and its elevation
    space = "d0:3 d1e20:3 d-1e20:3 r0 r0 r12 r9 d0 d0:3 d1 d0:3 d1 d0 h5.0:2 s0 h5.0 d0:18"
    current = " ".join(f"h5.{handle}" for handle in (layer, style, by_layer, dimension))
    blocks = " ".join(f"h5.{handle}" for handle in (paper, model, *lines))
    variables = (
        # Unknown values, current view
        "d412148564080 d1:3 t:4 l24 l0 h5.0"
        # Switches, counts and units, lengths and angles
        " b1:2 b0:2 b1:2 b0 b1 b0 b1 b0:3 b1:3 b0 b1 b0:2 s1"
        " s3020 s2 s4 s0:2 s1 s0:6 s8 s6:6 s3 s70 s0 s64 s4 s0 s50"
        " d1 d.2 d.05 d.1 d0:14 d.5 d1:2 t."
        # Dates, times, color, next handle, current objects, scale
        f" l{day} l0 l{day} l0:5 s256 h0.{seed} {current} h5.0 d0"
        # Paper space and model space, dimensions
        f" {space} {space} {sizes} h5.{style} h5.0:4 s-2:2"
        # Tables, dictionaries, stacked texts, addresses, options, identifiers
        f" {' '.join(f'h3.{handle}' for handle in tables.values())}"
        f" h5.{groups} h5.{multilines} h3.{root} s1 s70 t:2 h5.0:3 l10781 s0:2 t:2 {blocks} s0:4"
    )
    header = section("cf7b1f23fdde38a95f7c68b84e6d335f", aligned(dwg_bits(variables)))
    classes = section("8da1c4b8c4a9f8c5c0dcf45fe7cfb68a", b"")

    # Version, preview, application, code page, number of sections, sections, checksum, sentinel
    start = 25 + 5 * 9 + 2 + 16
    first = start + len(header) + len(classes)
    body, places = b"", {}
    for kind, handle, fields, handles in objects:
        places[handle] = first + len(body)
        body += item(kind, handle, fields, handles)
    # The map of the objects gives the differences between their handles and their positions
    pairs, last, position = b"", 0, 0
    for handle, place in sorted(places.items()):
        pairs += difference(handle - last, False) + difference(place - position, True)
        last, position = handle, place
    directory = b""
    for page in (pairs, b""):
        data = pack(">H", len(page) + 2) + page
        directory += data + pack(">H", crc16(data))
    # Number of objects, date, position of the first one, limits of the handles
    free = pack("<IIIIIB", 0, len(objects), day, 0, first, 4)
    free += pack("<8I", 0x32, 0, 0x64, 0, 0x200, 0, 0xFFFFFFFF, 0)
    data = b"AC1015" + zeros(6) + b"\1" + zeros(4) + pack("<BBHI", 27, 0, 30, 5)
    position, sections = start, (header, classes, body, directory, free, zeros(4))
    number = 0
    for part in sections:
        if part is not body:
            data += pack("<BII", number, position, len(part))
            number += 1
        position += len(part)
    data += pack("<H", crc16(data, 0) ^ 0x3CC4)
    return data + bytes.fromhex("95a04e2899821ae55e41e05f9d3a4d00") + b"".join(sections)
