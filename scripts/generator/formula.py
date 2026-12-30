"""Mathematical formulas, all of the same fraction."""

from containers import XML, pack, zip_file
from office import star_office
from readers import exported, libreoffice
from registry import Reader, fixture

fraction = libreoffice("<mfrac>", "mml")


def math_export(program: str, *options: str) -> Reader:
    """Returns a reader that has an office suite convert a formula to MathML."""
    profile = "-env:UserInstallation=file://{directory}"
    conversion = ["--headless", *options, "--convert-to", "mml", "{}"]
    return exported(program, profile, *conversion, output="{stem}.mml", text="a over b")


def formula(annotation: str = "") -> str:
    """Returns the MathML of the fraction, `annotation` being what StarMath adds to it."""
    content = f"<mfrac><mi>a</mi><mi>b</mi></mfrac>{annotation}"
    if annotation:
        content = f"<semantics>{content}</semantics>"
    return f'<math xmlns="http://www.w3.org/1998/Math/MathML">{content}</math>'


@fixture("formula/mathematical_markup_language_1.mathml", opens=fraction)
def mathematical_markup_language() -> bytes:
    """A fraction, without XML declaration."""
    return formula().encode()


@fixture("formula/mathematical_markup_language_2.mathml", opens=fraction)
def mathematical_markup_language2() -> bytes:
    """A fraction, with an XML declaration and the document type of MathML 2."""
    url = "http://www.w3.org/Math/DTD/mathml2/mathml2.dtd"
    kind = f'<!DOCTYPE math PUBLIC "-//W3C//DTD MathML 2.0//EN" "{url}">\n'
    return f"{XML}{kind}{formula()}".encode()


def formula_package(media_type: str, schema: str, version: str = "") -> bytes:
    """Returns a formula in a package of OpenDocument or of OpenOffice.org 1.

    The root of its content is an element of MathML, unlike that of the other documents.
    """
    entries = "".join(
        f'<manifest:file-entry manifest:full-path="{path}" manifest:media-type="{kind}"/>'
        for path, kind in (("/", media_type), ("content.xml", "text/xml"))
    )
    root = f'manifest:manifest xmlns:manifest="{schema}"{version}'
    annotation = '<annotation encoding="StarMath 5.0">a over b</annotation>'
    return zip_file(
        {
            "mimetype": media_type,
            "META-INF/manifest.xml": f"{XML}<{root}>{entries}</manifest:manifest>",
            "content.xml": XML + formula(annotation),
        }
    )


def open_document_formula(suffix: str = "") -> bytes:
    """Returns an OpenDocument formula."""
    return formula_package(
        f"application/vnd.oasis.opendocument.formula{suffix}",
        "urn:oasis:names:tc:opendocument:xmlns:manifest:1.0",
        ' manifest:version="1.3"',
    )


@fixture("formula/opendocument_formula.odf", opens=fraction)
def opendocument_formula() -> bytes:
    """A fraction."""
    return open_document_formula()


# LibreOffice does not know this media type, so it must be told which filter to use
@fixture(
    "formula/opendocument_formula_template.otf", opens=math_export("soffice", "--infilter=math8")
)
def opendocument_formula_template() -> bytes:
    """A fraction."""
    return open_document_formula("-template")


@fixture("formula/openoffice_org_xml_formula.sxm", opens=fraction)
def openoffice_org_xml_formula() -> bytes:
    """A fraction."""
    return formula_package("application/vnd.sun.xml.math", "http://openoffice.org/2001/manifest")


# The release 3.6 is the last one that has the import code of StarOffice
@fixture("formula/starmath.smf", opens=math_export("libreoffice3.6"))
def starmath() -> bytes:
    """A fraction, for StarOffice 5."""
    text = b"a over b"
    # Signature, version 1.1, tag and length of the text, text, end
    content = b"0304" + pack("<IcH", 0x10001, b"T", len(text)) + text + b"\0"
    return star_office(
        "StarMath 5.0",
        "StarMath 5.0",
        "ffb5e640-85de-11d1-89d0-008029e4b0b1",
        {"StarMathDocument": content},
    )
