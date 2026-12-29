"""Text documents."""

from containers import OPEN_XML, XML, open_package, relationships
from readers import command, libreoffice
from registry import fixture


@fixture("document/sample.docx", opens=libreoffice("Hello"))
def office_open_xml_document() -> bytes:
    """A paragraph."""
    namespace = f"{OPEN_XML}/wordprocessingml/2006/main"
    text = "<w:p><w:r><w:t>Hello</w:t></w:r></w:p>"
    kind = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
    body = f'{XML}<w:document xmlns:w="{namespace}"><w:body>{text}</w:body></w:document>'
    return open_package(
        {"word/document.xml": (kind, body)},
        {"_rels/.rels": relationships({"word/document.xml": "officeDocument"})},
    )


def pdf(*objects: bytes, trailer: bytes = b"") -> bytes:
    """Returns a PDF document, whose first object is the catalog."""
    content, offsets = b"%PDF-1.4\n", []
    for index, data in enumerate(objects, 1):
        offsets.append(len(content))
        content += b"%d 0 obj\n%s\nendobj\n" % (index, data)
    table = b"0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % at for at in offsets)
    size = len(objects) + 1
    end = b"trailer\n<</Size %d/Root 1 0 R%s>>\nstartxref\n%d\n%%%%EOF\n"
    return content + b"xref\n0 %d\n" % size + table + end % (size, trailer, len(content))


BLANK_PAGE = (
    b"<</Type/Catalog/Pages 2 0 R>>",
    b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
    b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 9 9]/Resources<<>>>>",
)


@fixture("document/sample.pdf", opens=command("qpdf", "--check", "{}", quiet=True))
def portable_document_format() -> bytes:
    """A blank page."""
    return pdf(*BLANK_PAGE)
