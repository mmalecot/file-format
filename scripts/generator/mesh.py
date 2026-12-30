"""Model fixtures: the meshes of modelers and of games."""

from math import sqrt
from struct import pack

from containers import zeros
from model import FLOATS, TRIANGLE, assimp, rodeo
from readers import every, python
from registry import Reader, fixture


def lines(row: str) -> str:
    """Formats each point of the triangle with its number `i` and its coordinates."""
    return "".join(row.format(x, y, z, i=i) for i, (x, y, z) in enumerate(TRIANGLE))


@fixture("model/ac3d.ac", opens=every(assimp(), rodeo("ac3d")))
def ac3d() -> bytes:
    """A world that holds a triangle and its material."""
    return (
        "AC3Db\n"
        'MATERIAL "" rgb 1 1 1 amb 1 1 1 emis 0 0 0 spec 0 0 0 shi 0 trans 0\n'
        'OBJECT world\nkids 1\nOBJECT poly\nname "Fixture"\n'
        f"numvert 3\n{lines('{} {} {}\n')}"
        f"numsurf 1\nSURF 0x00\nmat 0\nrefs 3\n{lines('{i} {} {}\n')}kids 0\n"
    ).encode()


@fixture("model/ascii_scene_export.ase", opens=assimp())
def ascii_scene_export() -> bytes:
    """A scene that holds a triangle."""
    return (
        '*3DSMAX_ASCIIEXPORT\t200\n*COMMENT "Fixture"\n'
        '*GEOMOBJECT {\n\t*NODE_NAME "Fixture"\n\t*MESH {\n\t\t*TIMEVALUE 0\n'
        "\t\t*MESH_NUMVERTEX 3\n\t\t*MESH_NUMFACES 1\n"
        f"\t\t*MESH_VERTEX_LIST {{\n{lines('\t\t\t*MESH_VERTEX {i}\t{}\t{}\t{}\n')}\t\t}}\n"
        "\t\t*MESH_FACE_LIST {\n"
        "\t\t\t*MESH_FACE 0: A: 0 B: 1 C: 2 AB: 1 BC: 1 CA: 1\t*MESH_SMOOTHING\t*MESH_MTLID 0\n"
        "\t\t}\n\t}\n}\n"
    ).encode()


@fixture(
    "model/biovision_hierarchy.bvh",
    opens=python(
        "import bvhio; root = bvhio.readAsBvh(path).Root;"
        " print(root.Name, *root.EndSite, *root.Channels, *root.Keyframes[0].Position)",
        "bvhio",
        output="Fixture 0.0 1.0 0.0 Xposition Yposition Zposition"
        " Zrotation Xrotation Yrotation 1.0 2.0 3.0",
    ),
)
def biovision_hierarchy() -> bytes:
    """A bone and its movement of one frame."""
    return (
        b"HIERARCHY\nROOT Fixture\n{\n\tOFFSET 0 0 0\n"
        b"\tCHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation\n"
        b"\tEnd Site\n\t{\n\t\tOFFSET 0 1 0\n\t}\n}\n"
        b"MOTION\nFrames: 1\nFrame Time: 0.033333\n1 2 3 0 0 0\n"
    )


def truespace(mode: str, *chunks: bytes) -> bytes:
    """Builds a little-endian file of trueSpace, in ASCII or in binary."""
    return f"Caligari V00.01{mode}LH".ljust(31).encode() + b"\n" + b"".join(chunks)


@fixture("model/caligari_truespace_1.cob", opens=assimp("2, 1, 0"))
def caligari_truespace_ascii() -> bytes:
    """A triangle."""
    polyhedron = (
        "Name Fixture\ncenter 0 0 0\nx axis 1 0 0\ny axis 0 1 0\nz axis 0 0 1\n"
        "Transform\n1 0 0 0\n0 1 0 0\n0 0 1 0\n0 0 0 1\n"
        f"World Vertices 3\n{lines('{} {} {}\n')}Texture Vertices 1\n0 0\n"
        "Faces 1\nFace verts 3 flags 0 mat 0\n<0,0> <1,0> <2,0>\nDrawFlags 0\n"
    ).encode()
    return truespace(
        "A",
        f"PolH V0.08 Id 1 Parent 0 Size {len(polyhedron):08}\n".encode(),
        polyhedron,
        b"END  V1.00 Id 0 Parent 0 Size        0\n",
    )


@fixture("model/caligari_truespace_2.cob", opens=assimp("2, 1, 0"))
def caligari_truespace_binary() -> bytes:
    """A triangle."""

    def chunk(kind: bytes, major: int, minor: int, number: int, data: bytes) -> bytes:
        # Kind, major version, minor version, number, number of the parent, size
        return pack("<4sHHIII", kind, major, minor, number, 0, len(data)) + data

    polyhedron = (
        # Copy number, length of the name, name
        pack("<HH7s", 0, 7, b"Fixture")
        # Center, axes, first three rows of the transform
        + pack("<12f", 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1)
        + pack("<12f", 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0)
        # Vertices, texture vertices
        + pack("<I", 3)
        + FLOATS
        + pack("<I2f", 1, 0, 0)
        # Number of faces, flags, number of vertices, material, pairs of vertices, draw flags
        + pack("<IBHH6II", 1, 0, 3, 0, 0, 0, 1, 0, 2, 0, 0)
    )
    return truespace("B", chunk(b"PolH", 0, 8, 1, polyhedron), chunk(b"END ", 1, 0, 0, b""))


@fixture("model/md5_mesh.md5mesh", opens=assimp("2, 1, 0"))
def md5_mesh() -> bytes:
    """A triangle attached to a bone."""
    return (
        'MD5Version 10\ncommandline ""\n\nnumJoints 1\nnumMeshes 1\n\n'
        'joints {\n\t"Fixture"\t-1 ( 0 0 0 ) ( 0 0 0 )\n}\n\n'
        'mesh {\n\tshader "Fixture"\n\n'
        f"\tnumverts 3\n{lines('\tvert {i} ( {} {} ) {i} 1\n')}\n"
        "\tnumtris 1\n\ttri 0 0 1 2\n\n"
        f"\tnumweights 3\n{lines('\tweight {i} 0 1 ( {} {} {} )\n')}}}\n"
    ).encode()


@fixture("model/object_file_format.off", opens=every(assimp(), rodeo("off")))
def object_file_format() -> bytes:
    """A triangle."""
    return f"OFF\n3 1 3\n{lines('{} {} {}\n')}3 0 1 2\n".encode()


# The left-handed coordinates of DirectX reverse the faces
directx = every(assimp("2, 1, 0"), rodeo("directx", '"xyz":[0,0,0,0,1,0,1,0,0]'))


@fixture("model/directx_model_1.x", opens=directx)
def directx_model_text() -> bytes:
    """A triangle."""
    points = ",\n".join(f"  {x}.0;{y}.0;{z}.0;" for x, y, z in TRIANGLE)
    return f"xof 0303txt 0032\nMesh Fixture {{\n  3;\n{points};\n  1;\n  3;0,1,2;;\n}}\n".encode()


@fixture("model/directx_model_2.x", opens=directx)
def directx_model_binary() -> bytes:
    """A triangle."""

    def name(text: bytes) -> bytes:
        # Token, length, text
        return pack(f"<HI{len(text)}s", 1, len(text), text)

    def integers(*values: int) -> bytes:
        # Token, number of values, values
        return pack(f"<HI{len(values)}I", 6, len(values), *values)

    return (
        b"xof 0303bin 0032"
        + name(b"Mesh")
        + name(b"Fixture")
        # Opening brace
        + pack("<H", 10)
        + integers(3)
        # Token of the numbers with a fraction, number of values
        + pack("<HI", 7, 9)
        + FLOATS
        + integers(1, 3, 0, 1, 2)
        # Closing brace
        + pack("<H", 11)
    )


@fixture("model/wavefront_object.obj", opens=every(assimp(), rodeo("obj")))
def wavefront_object() -> bytes:
    """A triangle."""
    return f"# Fixture\no Fixture\n{lines('v {} {} {}\n')}f 1 2 3\n".encode()


def vgio(module: str, model: str, version: int) -> Reader:
    """Returns a reader that looks for the triangle and its place in the skin with vgio."""
    return python(
        f"from vgio.{module} import {model}; file = {model}.open(path);"
        " print(file.version, [(point.x, point.y, point.z) for point in file.frames[0].vertexes],"
        " file.triangles[0].vertexes, [(place.s, place.t) for place in file.st_vertexes])",
        "vgio",
        output=f"{version} {[*TRIANGLE]} [0, 1, 2] [(0, 0), (3, 0), (0, 3)]",
    )


# Coordinates of each vertex, number of its normal. Quake and Quake II draw the side of a triangle
# whose vertices turn clockwise, here the one that faces down.
VERTICES = b"".join(pack("<4B", *point, 84) for point in TRIANGLE)


@fixture("model/quake_model.mdl", opens=every(assimp("2, 1, 0"), vgio("quake.mdl", "Mdl", 6)))
def quake_model() -> bytes:
    """A triangle and its skin of 4 by 4 pixels, in one frame."""
    return (
        # Signature, version, scale, origin, radius, position of the eyes
        pack("<4sI3f3ff3f", b"IDPO", 6, 1, 1, 1, 0, 0, 0, 1, 0, 0, 0)
        # Skins, their width and height, vertices, triangles, frames, order, flags, mean area
        + pack("<8If", 1, 4, 4, 3, 1, 1, 0, 0, 0.5)
        # Kind of the skin, colors
        + pack("<I16x", 0)
        # Seam and position of each vertex in the skin
        + pack("<9I", 0, 0, 0, 0, 3, 0, 0, 0, 3)
        # Front of the skin, vertices
        + pack("<4I", 1, 0, 1, 2)
        # Kind of the frame, lowest and highest vertices, name
        + pack("<I4B4B16s", 0, 0, 0, 0, 0, 1, 1, 0, 0, b"fixture")
        + VERTICES
    )


@fixture("model/quake2_model.md2", opens=every(assimp("2, 1, 0"), vgio("quake2.md2", "Md2", 8)))
def quake2_model() -> bytes:
    """A triangle, in one frame."""
    return (
        # Signature, version, width and height of the skins, size of a frame
        pack("<4s4I", b"IDP2", 8, 4, 4, 52)
        # Skins (none), vertices, positions in the skin, triangles, words of commands, frames
        + pack("<6I", 0, 3, 3, 1, 11, 1)
        # Offsets of the skins, of the positions, of the triangles, of the frames, of the commands
        + pack("<6I", 68, 68, 80, 92, 144, 188)
        # Position of each vertex in the skin
        + pack("<6H", 0, 0, 3, 0, 0, 3)
        # Vertices, their positions in the skin
        + pack("<3H3H", 0, 1, 2, 0, 1, 2)
        # Scale, translation, name of the frame
        + pack("<3f3f16s", 1, 1, 1, 0, 0, 0, b"fixture")
        + VERTICES
        # Strip of three vertices: position in the skin and number of each one, then the end
        + pack("<I2fI2fI2fII", 3, 0, 0, 0, 1, 0, 1, 0, 1, 2, 0)
    )


@fixture("model/quake3_model.md3", opens=assimp("0, 2, 1"))
def quake3_model() -> bytes:
    """A triangle, in one frame."""
    return (
        # Signature, version, name, flags, then frames, tags (none), surfaces, skins (none)
        pack("<4sI64s5I", b"IDP3", 15, b"fixture.md3", 0, 1, 0, 1, 0)
        # Offsets of the frames, of the tags, of the surfaces and of the end
        + pack("<4I", 108, 164, 164, 332)
        # Bounds, origin and radius of the frame, name
        + pack("<6f3ff16s", 0, 0, 0, 1, 1, 0, 0, 0, 0, sqrt(2), b"fixture")
        # Surface: signature, name, flags, then frames, shaders (none), vertices, triangles
        + pack("<4s64s5I", b"IDP3", b"Fixture", 0, 1, 0, 3, 1)
        # Offsets of the triangles, of the shaders, of the texture, of the vertices and of the end
        + pack("<5I", 108, 108, 120, 144, 168)
        # Vertices of the triangle, then position of each one in the texture
        + pack("<3I6f", 0, 1, 2, 0, 0, 1, 0, 0, 1)
        # Coordinates of each vertex in sixty-fourths, normal that points down
        + b"".join(pack("<4H", *(64 * number for number in point), 128) for point in TRIANGLE)
    )


@fixture("model/half_life_model.mdl", opens=assimp("2, 1, 0"))
def half_life_model() -> bytes:
    """A triangle attached to a bone, with its skin of 8 by 8 pixels and a still sequence."""
    return (
        # Signature, version, name, size of the file
        pack("<4sI64sI", b"IDST", 10, b"fixture.mdl", 1852)
        # Position of the eyes, then the bounds for the moves and for the clipping, flags
        + pack("<15fI", 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0)
        # Number and offset of the bones, controllers, hit boxes (none), sequences, their groups
        + pack("<10I", 1, 244, 0, 356, 0, 356, 1, 356, 1, 544)
        # Textures, their offset and that of their pixels, skins, their families and their offset
        + pack("<6I", 1, 936, 1020, 1, 1, 1016)
        # Number and offset of the parts and of the attachments (none), sounds, transitions (none)
        + pack("<10I", 1, 648, 0, 724, 0, 0, 0, 0, 0, 724)
        # Bone: name, parent (none), flags, controllers (none), position, scales
        + pack("<32siI6i6f6f", b"Fixture", -1, 0, *[-1] * 6, *[0] * 12)
        # Sequence: name, frames by second, flags, activity, weight, events, frames, pivots
        + pack("<32sfIIIIIIII", b"idle", 1, 0, 0, 0, 0, 532, 1, 0, 532)
        # Kind of the motion, its bone, movement, positions, then the bounds
        + pack("<II3fII6f", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0)
        # Number of animations, their offset, blending, group, transitions, next sequence
        + pack("<II2I4fI5I", 1, 532, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        # Offsets of the moves of the bone (none)
        + pack("<6H", 0, 0, 0, 0, 0, 0)
        # Group of sequences: name, file (this one), reserved
        + pack("<32s64sII", b"default", b"", 0, 0)
        # Part: name, number of models, base, offset of the models
        + pack("<64sIII", b"Fixture", 1, 1, 724)
        # Model: name, kind, radius, meshes, vertices, normals, groups (none)
        + pack("<64sIf10I", b"Fixture", 0, 1, 1, 836, 3, 856, 860, 1, 859, 896, 0, 0)
        # Mesh: triangles, offset of the commands, skin, normals
        + pack("<5I", 1, 908, 0, 1, 0)
        # Bone of each vertex and of the normal, vertices, normal that points down
        + zeros(4)
        + FLOATS
        + pack("<3f", 0, 0, -1)
        # Strip of three vertices: number, normal and position in the skin of each, then the end
        + pack("<h4h4h4hh", 3, 0, 0, 0, 0, 1, 0, 7, 0, 2, 0, 0, 7, 0)
        # Texture: name, flags, width, height, offset
        + pack("<64sIIII", b"fixture.bmp", 0, 8, 8, 1020)
        # Texture of the only skin, pixels, then their 256 colors
        + pack("<Hxx", 0)
        + zeros(64)
        + zeros(768)
    )
