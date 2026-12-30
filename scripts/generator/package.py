"""Packages of applications and of extensions."""

import base64
import hashlib
import json
from string import ascii_lowercase, ascii_uppercase, digits

from containers import (
    DATE,
    OPEN_XML,
    XML,
    Storage,
    align,
    compound_file,
    der,
    guid,
    open_package,
    pack,
    png,
    relationships,
    zeros,
    zip_file,
)
from executable import ARM, mach, mach_section, mach_segment
from readers import command, every, python, seven_zip
from registry import Reader, fixture


def sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def encode(data: bytes) -> str:
    return base64.b64encode(data).decode()


# Signatures

# A real key is made of secret prime numbers: these ones are famous, so the key protects nothing
PRIMES = 2**521 - 1, 2**607 - 1
MODULUS, EXPONENT = PRIMES[0] * PRIMES[1], 65537

# Identifiers of the algorithms, then of the contents that PKCS #7 defines
RSA, SHA256_WITH_RSA = "2a864886f70d010101", "2a864886f70d01010b"
SHA1, SHA256 = "2b0e03021a", "608648016503040201"
DATA, SIGNED_DATA = "2a864886f70d010701", "2a864886f70d010702"


def integer(value: int) -> bytes:
    """Returns an integer of ASN.1."""
    return der(2, value.to_bytes(value.bit_length() // 8 + 1))


def algorithm(identifier: str) -> bytes:
    """Returns the identifier of an algorithm without parameters."""
    return der(0x30, der(6, bytes.fromhex(identifier)), der(5))


PUBLIC_KEY = der(
    0x30, algorithm(RSA), der(3, b"\0", der(0x30, integer(MODULUS), integer(EXPONENT)))
)

# The signer is known by its common name only
SIGNER = der(0x30, der(0x31, der(0x30, der(6, b"\x55\4\3"), der(12, b"Fixture"))))


def sign(content: bytes, identifier: str = SHA256) -> bytes:
    """Returns the RSA signature of a content, as defined by PKCS #1 v1.5."""
    digest = hashlib.sha1(content).digest() if identifier == SHA1 else sha256(content)
    information = der(0x30, algorithm(identifier), der(4, digest))
    size = (MODULUS.bit_length() + 7) // 8
    padded = b"\0\1" + b"\xff" * (size - len(information) - 3) + b"\0" + information
    private = pow(EXPONENT, -1, (PRIMES[0] - 1) * (PRIMES[1] - 1))
    return pow(int.from_bytes(padded), private, MODULUS).to_bytes(size)


def certificate() -> bytes:
    """Returns a certificate that signs itself and is meant for programs."""
    validity = der(0x30, der(0x17, b"260101000000Z"), der(0x18, b"99991231235959Z"))
    signature = algorithm(SHA256_WITH_RSA)
    # Extended usage of the key, which is to sign code
    usage = der(4, der(0x30, der(6, bytes.fromhex("2b06010505070303"))))
    extensions = der(0xA3, der(0x30, der(0x30, der(6, b"\x55\x1d\x25"), usage)))
    # Version (3), serial number, algorithm, issuer, dates and subject
    body = der(0xA0, integer(2)) + integer(1) + signature + SIGNER + validity + SIGNER
    body = der(0x30, body, PUBLIC_KEY, extensions)
    return der(0x30, body, signature, der(3, b"\0", sign(body)))


def detached_signature(content: bytes) -> bytes:
    """Returns the signature of a content with its certificate, as defined by PKCS #7."""
    # Version, issuer and serial number of the certificate, algorithms, signature
    signer = integer(1) + der(0x30, SIGNER, integer(1)) + algorithm(SHA256) + algorithm(RSA)
    signer = der(0x31, der(0x30, signer, der(4, sign(content))))
    # Version, algorithms, kind of the content, certificates, signers
    body = integer(1) + der(0x31, algorithm(SHA256)) + der(0x30, der(6, bytes.fromhex(DATA)))
    body = der(0x30, body, der(0xA0, certificate()), signer)
    return der(0x30, der(6, bytes.fromhex(SIGNED_DATA)), der(0xA0, body))


# Android


def message(*fields: tuple[int, bytes | str | int]) -> bytes:
    """Returns a message of Protocol Buffers, made of numbered fields."""

    def varint(value: int) -> bytes:
        return bytes([value]) if value < 128 else bytes([value & 127 | 128]) + varint(value >> 7)

    data = b""
    for index, value in fields:
        if isinstance(value, int):
            data += varint(index << 3) + varint(value)
        else:
            value = value.encode() if isinstance(value, str) else value
            data += varint(index << 3 | 2) + varint(len(value)) + value
    return data


ANDROID = "http://schemas.android.com/apk/res/android"

# Attributes that Android defines, with their identifiers
ATTRIBUTES = {
    "hasCode": 0x101000C,
    "minSdkVersion": 0x101020C,
    "versionCode": 0x101021B,
    "versionName": 0x101021C,
    "targetSdkVersion": 0x1010270,
}

# Elements of a manifest, the first one being the parent of the others
MANIFEST: list[tuple[str, dict[str, str | int]]] = [
    ("manifest", {"versionCode": 1, "versionName": "1.0", "package": "com.example.fixture"}),
    ("uses-sdk", {"minSdkVersion": 24, "targetSdkVersion": 36}),
    ("application", {"hasCode": False}),
]


def binary_manifest() -> bytes:
    """Returns the manifest in the binary XML of Android."""
    strings = [*ATTRIBUTES, "android", ANDROID]
    for name, attributes in MANIFEST:
        texts = [value for value in attributes.values() if isinstance(value, str)]
        strings += [text for text in (name, *attributes, *texts) if text not in strings]

    def chunk(kind: int, header: bytes, data: bytes) -> bytes:
        return pack("<HHI", kind, 8 + len(header), 8 + len(header) + len(data)) + header + data

    def node(kind: int, *references: int, data: bytes = b"") -> bytes:
        """Returns a node at the first line, without comment."""
        return chunk(kind, pack("<Ii", 1, -1), pack("<ii", *references) + data)

    def start(name: str, attributes: dict[str, str | int]) -> bytes:
        # Position, size and number of the attributes, none being an identifier, a class or a style
        data = pack("<HHHHHH", 20, 20, len(attributes), 0, 0, 0)
        for key, value in attributes.items():
            kind = {str: 3, int: 0x10, bool: 0x12}[type(value)]
            raw = strings.index(value) if isinstance(value, str) else -1
            space = strings.index(ANDROID) if key in ATTRIBUTES else -1
            # Namespace, name, text, then size, type and content of the value
            data += pack("<iiiHBB", space, strings.index(key), raw, 8, 0, kind)
            data += pack("<i", raw if raw >= 0 else value)
        return node(0x102, -1, strings.index(name), data=data)

    def end(name: str) -> bytes:
        return node(0x103, -1, strings.index(name))

    offsets = texts = b""
    for string in strings:
        offsets += pack("<I", len(texts))
        # Number of characters and of bytes
        texts += bytes([len(string)] * 2) + string.encode() + b"\0"
    # Number of strings and of styles, flags (UTF-8), positions of the strings and of the styles
    header = pack("<IIIII", len(strings), 0, 0x100, 28 + len(offsets), 0)
    pool = chunk(1, header, offsets + align(texts, 4))
    identifiers = chunk(0x180, b"", pack(f"<{len(ATTRIBUTES)}I", *ATTRIBUTES.values()))
    (root, attributes), *children = MANIFEST
    body = b"".join(start(*child) + end(child[0]) for child in children)
    namespace = strings.index("android"), strings.index(ANDROID)
    body = node(0x100, *namespace) + start(root, attributes) + body + end(root)
    return chunk(3, b"", pool + identifiers + body + node(0x101, *namespace))


@fixture(
    "package/android_package.apk",
    opens=every(
        python(
            "from aapt2 import aapt; print(aapt.get_apk_info(path)['package_name'])",
            "aapt2",
            output="com.example.fixture",
        ),
        command("uvx", "apksigtool", "verify", "{}", output="v2 verified"),
    ),
)
def android_package() -> bytes:
    """An application without code, with a signature of the second version."""

    def sized(*items: bytes) -> bytes:
        return b"".join(pack("<I", len(item)) + item for item in items)

    archive = zip_file({"AndroidManifest.xml": binary_manifest()})
    directory = int.from_bytes(archive[-6:-2], "little")
    files, entries, end = archive[:directory], archive[directory:-22], archive[-22:]
    # The archive is hashed by blocks of 1 MB, then the digests of the three blocks together
    blocks = b"".join(sha256(b"\xa5" + sized(block)) for block in (files, entries, end))
    method = pack("<I", 0x103)  # RSA with SHA-256
    digest = method + sized(sha256(b"\x5a" + pack("<I", 3) + blocks))
    # Digests, certificates and attributes, then their signatures and the key
    signed = sized(sized(digest), sized(certificate()), b"")
    signer = sized(signed, sized(method + sized(sign(signed))), PUBLIC_KEY)
    # Size and identifier of the signature, between two sizes of the whole
    signature = pack("<I", 0x7109871A) + sized(sized(signer))
    signature = pack("<Q", len(signature)) + signature
    size = pack("<Q", len(signature) + 24)
    signature = size + signature + size + b"APK Sig Block 42"
    # The position of the directory is after the signature
    end = end[:16] + pack("<IH", directory + len(signature), 0)
    return files + signature + entries + end


@fixture(
    "package/android_app_bundle.aab",
    opens=command("bundletool", "validate", "--bundle={}", output="Feature modules"),
)
def android_app_bundle() -> bytes:
    """A module without code, whose manifest is a message of Protocol Buffers."""

    def element(name: str, attributes: dict[str, str | int], *children: bytes) -> bytes:
        fields = [(3, name)]
        for key, value in attributes.items():
            text = str(value).lower()
            if key in ATTRIBUTES:
                attribute = [(1, ANDROID), (2, key), (3, text), (5, ATTRIBUTES[key])]
            else:
                attribute = [(2, key), (3, text)]
            if not isinstance(value, str):
                # Primitive value, either a boolean or a decimal number
                primitive = message((8 if isinstance(value, bool) else 6, value))
                attribute.append((6, message((7, primitive))))
            fields.append((4, message(*attribute)))
        fields += [(5, child) for child in children]
        if name == "manifest":
            fields.insert(0, (1, message((1, "android"), (2, ANDROID))))
        return message((1, message(*fields)))

    root, *children = MANIFEST
    manifest = element(*root, *(element(*child) for child in children))
    # Version of the program that would have made the bundle
    configuration = message((1, message((2, "1.0.0"))))
    return zip_file(
        {"BundleConfig.pb": configuration, "base/manifest/AndroidManifest.xml": manifest}
    )


# Java


def java_method(flags: int, name: int, kind: int, code: bytes) -> bytes:
    """Returns a method, whose name, type and code refer to the constants of its class."""
    # Stack, variables, size of the code, then no exception and no attribute
    code = pack(">HHI", 1, 1, len(code)) + code + pack(">HH", 0, 0)
    # Flags, name, type, a single attribute, which is the code
    return pack(">HHHHHI", flags, name, kind, 1, 9, len(code)) + code


def java_class(parent: str, *texts: str, method: bytes = b"", attribute: bytes = b"") -> bytes:
    """Returns a class for Java 8, with a method or an attribute besides its constructor.

    They find their texts among the constants from the tenth one.
    """
    texts = ("Fixture", parent, "<init>", "()V", "Code", *texts)
    # Class, its parent, name and type of the constructor, then the one of the parent
    constants = pack(">BHBHBHHBHH", 7, 5, 7, 6, 12, 7, 8, 10, 2, 3)
    constants += b"".join(b"\1" + pack(">H", len(text)) + text.encode() for text in texts)
    # The constructor calls the one of the parent, then returns
    methods = java_method(1, 7, 8, b"\x2a\xb7\0\4\xb1") + method
    # Flags, class, parent, no interface, no field, number of methods
    body = pack(">HHHHHH", 0x21, 1, 2, 0, 0, 2 if method else 1) + methods
    body += pack(">H", 1 if attribute else 0) + attribute
    return pack(">IHHH", 0xCAFEBABE, 0, 52, len(texts) + 5) + constants + body


@fixture("package/java_archive.jar", opens=command("java", "-jar", "{}", quiet=True))
def java_archive() -> bytes:
    """A program that does nothing."""
    manifest = "Manifest-Version: 1.0\r\nMain-Class: Fixture\r\n\r\n"
    # Public and static method that returns at once
    main = java_method(9, 10, 11, b"\xb1")
    program = java_class("java/lang/Object", "main", "([Ljava/lang/String;)V", method=main)
    return zip_file({"META-INF/MANIFEST.MF": manifest, "Fixture.class": program})


JAKARTA = "https://jakarta.ee/xml/ns/jakartaee"


def jakarta(descriptor: str, schema: str) -> Reader:
    """Returns a reader that validates the descriptor of an application for Jakarta EE."""
    return python(
        "import xmlschema, zipfile; archive = zipfile.ZipFile(path);"
        f"xmlschema.validate(archive.open({descriptor!r}), '{JAKARTA}/{schema}.xsd');"
        "print(archive.testzip())",
        "xmlschema",
        output="None",
    )


@fixture("package/web_application_archive_1.war", opens=jakarta("WEB-INF/web.xml", "web-app_6_0"))
def web_application_archive() -> bytes:
    """A page."""
    descriptor = (
        f'{XML}<web-app xmlns="{JAKARTA}" version="6.0"><display-name>Fixture</display-name>'
        "<welcome-file-list><welcome-file>index.html</welcome-file></welcome-file-list></web-app>"
    )
    return zip_file({"WEB-INF/web.xml": descriptor, "index.html": "Hello"})


@fixture(
    "package/web_application_archive_2.war",
    opens=every(
        seven_zip("Fixture.class"),
        command(
            *("javap", "-verbose", "jar:file:{}!/WEB-INF/classes/Fixture.class"),
            output='value=["/fixture"]',
        ),
    ),
)
def web_application_archive_without_descriptor() -> bytes:
    """A servlet that does nothing, declared by an annotation instead of a descriptor."""
    annotation = "Ljakarta/servlet/annotation/WebServlet;", "value", "/fixture"
    # Kind and size of the attribute, one annotation, its type, one value, its name, list, one text
    attribute = pack(">HIHHHHBHBH", 10, 14, 1, 11, 1, 12, ord("["), 1, ord("s"), 13)
    servlet = java_class(
        "jakarta/servlet/http/HttpServlet",
        *("RuntimeVisibleAnnotations", *annotation),
        attribute=attribute,
    )
    return zip_file(
        {
            "META-INF/MANIFEST.MF": "Manifest-Version: 1.0\r\n\r\n",
            "WEB-INF/classes/Fixture.class": servlet,
        }
    )


@fixture(
    "package/enterprise_application_archive.ear",
    opens=jakarta("META-INF/application.xml", "application_10"),
)
def enterprise_application_archive() -> bytes:
    """A web application."""
    web = "<web><web-uri>fixture.war</web-uri><context-root>/</context-root></web>"
    descriptor = (
        f'{XML}<application xmlns="{JAKARTA}" version="10"><display-name>Fixture</display-name>'
        f"<module>{web}</module></application>"
    )
    return zip_file(
        {"META-INF/application.xml": descriptor, "fixture.war": web_application_archive()}
    )


# Extensions of browsers

EXTENSION = {"manifest_version": 3, "name": "Fixture", "version": "1.0"}


@fixture(
    "package/google_chrome_extension.crx",
    opens=python(
        "import json, zipfile; from crx3 import verifier; print(verifier.verify(path)[0]);"
        "json.load(zipfile.ZipFile(path).open('manifest.json'))",
        "crx3",
        output="OK_FULL",
    ),
)
def google_chrome_extension() -> bytes:
    """An empty extension with a signature of the third version."""
    archive = zip_file({"manifest.json": json.dumps(EXTENSION)})
    # The extension is identified by the digest of its key
    data = message((1, sha256(PUBLIC_KEY)[:16]))
    signature = sign(b"CRX3 SignedData\0" + pack("<I", len(data)) + data + archive)
    header = message((2, message((1, PUBLIC_KEY), (2, signature))), (10000, data))
    return b"Cr24" + pack("<II", 3, len(header)) + header + archive


@fixture(
    "package/xpinstall_1.xpi",
    opens=every(
        command("jarsigner", "-verify", "{}", output="jar verified"),
        command("bunx", "addons-linter", "--output", "json", "{}", output='"errors":0,'),
    ),
)
def xpinstall() -> bytes:
    """An empty extension, signed as Mozilla does but with another key."""
    settings = {"id": "fixture@example.com", "data_collection_permissions": {"required": ["none"]}}
    extension = EXTENSION | {"browser_specific_settings": {"gecko": settings}}
    content = json.dumps(extension)
    digests = f"Name: manifest.json\nSHA256-Digest: {encode(sha256(content.encode()))}\n\n"
    manifest = f"Manifest-Version: 1.0\n\n{digests}"
    digest = encode(sha256(manifest.encode()))
    signature = f"Signature-Version: 1.0\nSHA256-Digest-Manifest: {digest}\n\n"
    return zip_file(
        {
            "manifest.json": content,
            "META-INF/manifest.mf": manifest,
            "META-INF/mozilla.sf": signature,
            "META-INF/mozilla.rsa": detached_signature(signature.encode()),
        }
    )


@fixture(
    "package/xpinstall_2.xpi",
    opens=python(
        "from mozprofile.addons import AddonManager; print(AddonManager.addon_details(path)['id'])",
        "mozprofile",
        output="fixture@example.com",
    ),
)
def xpinstall_without_signature() -> bytes:
    """An empty extension for Firefox until version 56, which describes it with RDF."""
    # Identifier and versions of the application
    target = "<em:id>{ec8030f7-c20a-464f-9b0e-13a3a9e97384}</em:id>"
    target += "<em:minVersion>4.0</em:minVersion><em:maxVersion>56.*</em:maxVersion>"
    # The type 2 is an extension
    description = (
        "<em:id>fixture@example.com</em:id><em:version>1.0</em:version><em:type>2</em:type>"
        "<em:name>Fixture</em:name><em:targetApplication>"
        f"<rdf:Description>{target}</rdf:Description></em:targetApplication>"
    )
    manifest = (
        f'{XML}<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"'
        ' xmlns:em="http://www.mozilla.org/2004/em-rdf#">'
        '<rdf:Description rdf:about="urn:mozilla:install-manifest">'
        f"{description}</rdf:Description></rdf:RDF>"
    )
    return zip_file({"install.rdf": manifest})


# Adobe and Microsoft

# Checks the signature of a package for Adobe AIR, then each digest that it covers
AIR_SIGNATURE = """
from base64 import b64decode
from hashlib import sha256
from zipfile import ZipFile
from cryptography.hazmat.primitives.asymmetric.padding import PKCS1v15
from cryptography.hazmat.primitives.hashes import SHA1
from cryptography.x509 import load_der_x509_certificate
from lxml import etree

def canonical(name):
    copy = etree.fromstring(etree.tostring(root.find(f".//{{*}}{name}"), with_tail=False))
    return etree.tostring(copy, method="c14n")

def value(element, name):
    return b64decode(element.findtext(f".//{{*}}{name}"))

archive = ZipFile(path)
files = {name: archive.read(name) for name in archive.namelist()}
root = etree.fromstring(files["META-INF/signatures.xml"])
key = load_der_x509_certificate(value(root, "X509Certificate")).public_key()
key.verify(value(root, "SignatureValue"), canonical("SignedInfo"), PKCS1v15(), SHA1())
manifest, *references = root.iterfind(".//{*}Reference")
assert value(manifest, "DigestValue") == sha256(canonical("Manifest")).digest()
for reference in references:
    assert value(reference, "DigestValue") == sha256(files[reference.get("URI")]).digest()
assert files.pop("META-INF/AIR/hash") == sha256(b"".join(files.values())).digest()
print("verified", [reference.get("URI") for reference in references])
"""


@fixture(
    "package/adobe_integrated_runtime.air",
    opens=python(
        AIR_SIGNATURE,
        *("cryptography", "lxml"),
        output="verified ['mimetype', 'META-INF/AIR/application.xml', 'index.html']",
    ),
)
def adobe_integrated_runtime() -> bytes:
    """A page, with the signature that the format requires."""
    descriptor = (
        f'{XML}<application xmlns="http://ns.adobe.com/air/application/2.5"><id>Fixture</id>'
        "<versionNumber>1.0</versionNumber><filename>Fixture</filename>"
        "<initialWindow><content>index.html</content></initialWindow></application>"
    )
    before = {
        "mimetype": "application/vnd.adobe.air-application-installer-package+zip",
        "META-INF/AIR/application.xml": descriptor,
    }
    after = {"index.html": "Hello"}

    # Every element is written in its canonical form, which is the one that is signed
    names = 'xmlns="http://www.w3.org/2000/09/xmldsig#"'
    canonical = 'Algorithm="http://www.w3.org/TR/2001/REC-xml-c14n-20010315"'

    def reference(target: str, content: str, transforms: str = "") -> str:
        method = 'Algorithm="http://www.w3.org/2001/04/xmlenc#sha256"'
        return (
            f'<Reference URI="{target}">{transforms}<DigestMethod {method}></DigestMethod>'
            f"<DigestValue>{encode(sha256(content.encode()))}</DigestValue></Reference>"
        )

    references = "".join(reference(*item) for item in (before | after).items())
    manifest = f'<Manifest {names} Id="PackageContents">{references}</Manifest>'
    transforms = f"<Transforms><Transform {canonical}></Transform></Transforms>"
    signed = (
        f"<SignedInfo {names}><CanonicalizationMethod {canonical}></CanonicalizationMethod>"
        '<SignatureMethod Algorithm="http://www.w3.org/TR/xmldsig-core#rsa-sha1"></SignatureMethod>'
        f"{reference('#PackageContents', manifest, transforms)}</SignedInfo>"
    )
    signature = (
        f'<signatures><Signature {names} Id="PackageSignature">{signed}'
        '<SignatureValue Id="PackageSignatureValue">'
        f"{encode(sign(signed.encode(), SHA1))}</SignatureValue><KeyInfo><X509Data>"
        f"<X509Certificate>{encode(certificate())}</X509Certificate></X509Data></KeyInfo>"
        f"<Object>{manifest}</Object></Signature></signatures>"
    )
    after["META-INF/signatures.xml"] = signature
    contents = "".join((before | after).values())
    return zip_file(before | {"META-INF/AIR/hash": sha256(contents.encode())} | after)


APPX = "http://schemas.microsoft.com/appx"
IDENTITY = '<Identity Name="Fixture" Publisher="CN=Fixture" Version="1.0.0.0"/>'


def app_package(parts: dict[str, tuple[str, bytes]], package: bytes = b"") -> bytes:
    """Returns a package with the digests of its parts, or a bundle that holds a package."""
    # Size of the header in the ZIP archive, then digest of the only block
    items = "".join(
        '<File Name="{}" Size="{}" LfhSize="{}"><Block Hash="{}"/></File>'.format(
            path.replace("/", "\\"), len(data), 30 + len(path), encode(sha256(data))
        )
        for path, (_, data) in parts.items()
    )
    method = 'HashMethod="http://www.w3.org/2001/04/xmlenc#sha256"'
    digests = f'{XML}<BlockMap xmlns="{APPX}/2010/blockmap" {method}>{items}</BlockMap>'
    content = {"fixture.appx": ("application/vnd.ms-appx", package)} if package else {}
    content |= parts | {"AppxBlockMap.xml": ("application/vnd.ms-appx.blockmap+xml", digests)}
    return open_package(content, {})


@fixture(
    "package/windows_app_package.appx",
    opens=command("makemsix", "unpack", "-p", "{}", "-d", ".", "-ss"),
)
def windows_app_package() -> bytes:
    """A page, before the signature that Windows needs to install it."""
    logos = "".join(f' Square{size}x{size}Logo="a.png"' for size in (150, 44))
    manifest = (
        f'{XML}<Package xmlns="{APPX}/manifest/foundation/windows10"'
        f' xmlns:uap="{APPX}/manifest/uap/windows10">{IDENTITY}<Properties>'
        "<DisplayName>Fixture</DisplayName><PublisherDisplayName>Fixture</PublisherDisplayName>"
        '<Logo>a.png</Logo></Properties><Resources><Resource Language="en"/></Resources>'
        '<Dependencies><TargetDeviceFamily Name="Windows.Universal" MinVersion="10.0.0.0"'
        ' MaxVersionTested="10.0.0.0"/></Dependencies><Applications>'
        '<Application Id="App" StartPage="a.html"><uap:VisualElements DisplayName="Fixture"'
        f' Description="Fixture" BackgroundColor="white"{logos}/></Application></Applications>'
        "</Package>"
    )
    return app_package(
        {
            "AppxManifest.xml": ("application/vnd.ms-appx.manifest+xml", manifest.encode()),
            "a.html": ("text/html", b"Hello"),
            "a.png": ("image/png", png()),
        }
    )


@fixture(
    "package/windows_app_bundle.appxbundle",
    opens=command("makemsix", "unbundle", "-p", "{}", "-d", ".", "-ss", "-extract-all"),
)
def windows_app_bundle() -> bytes:
    """The package of a page, before the signature that Windows needs to install it."""
    package = windows_app_package()

    def bundle(offset: int) -> bytes:
        manifest = (
            f'{XML}<Bundle xmlns="{APPX}/2013/bundle" SchemaVersion="1.0">{IDENTITY}<Packages>'
            f'<Package Type="application" Version="1.0.0.0"'
            f' FileName="fixture.appx" Offset="{offset}" Size="{len(package)}"><Resources>'
            '<Resource Language="en"/></Resources></Package></Packages></Bundle>'
        )
        kind = "application/vnd.ms-appx.bundlemanifest+xml"
        path = "AppxMetadata/AppxBundleManifest.xml"
        return app_package({path: (kind, manifest.encode())}, package)

    return bundle(bundle(0).index(package))


@fixture(
    "package/microsoft_visual_studio_extension.vsix",
    opens=every(
        seven_zip("extension.vsixmanifest"),
        command(
            *("code", "--install-extension", "{}", "--extensions-dir", ".", "--user-data-dir", "."),
            output="successfully installed",
        ),
    ),
)
def microsoft_visual_studio_extension() -> bytes:
    """An empty extension for Visual Studio Code."""
    description = {"name": "fixture", "publisher": "fixture", "version": "1.0.0"}
    description["engines"] = {"vscode": "^1.0.0"}
    code = "Microsoft.VisualStudio.Code"
    manifest = (
        f'{XML}<PackageManifest xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011"'
        ' Version="2.0.0"><Metadata><Identity Language="en-US" Id="fixture" Version="1.0.0"'
        ' Publisher="fixture"/><DisplayName>Fixture</DisplayName><Description>Fixture'
        f'</Description></Metadata><Installation><InstallationTarget Id="{code}"/></Installation>'
        f'<Dependencies/><Assets><Asset Type="{code}.Manifest" Path="extension/package.json"'
        ' Addressable="true"/></Assets></PackageManifest>'
    )
    return open_package(
        {
            "extension.vsixmanifest": ("text/xml", manifest),
            "extension/package.json": ("application/json", json.dumps(description)),
        },
        {},
    )


# Opens a package with the libraries of NuGet and of the Open Packaging Conventions, for which it
# fetches .NET
NUGET = """
import io, os, tarfile
from urllib.request import urlopen
from zipfile import ZipFile
site = "https://builds.dotnet.microsoft.com/dotnet/Runtime/10.0.16"
with urlopen(f"{site}/dotnet-runtime-10.0.16-linux-x64.tar.gz") as runtime:
    tarfile.open(fileobj=runtime, mode="r|gz").extractall(filter="data")
os.environ |= {"DOTNET_ROOT": os.getcwd(), "DOTNET_SYSTEM_GLOBALIZATION_INVARIANT": "1"}
import pythonnet
pythonnet.load("coreclr")
import clr
names = "Common", "Configuration", "Frameworks", "Packaging", "Versioning"
for library in *(f"NuGet.{name}/7.0.1" for name in names), "System.IO.Packaging/10.0.16":
    with urlopen(f"https://www.nuget.org/api/v2/package/{library}") as file:
        package = ZipFile(io.BytesIO(file.read()))
    clr.AddReference(package.extract(f"lib/net8.0/{os.path.dirname(library)}.dll"))
from NuGet.Packaging import PackageArchiveReader
from System.IO import FileAccess, FileMode, FileShare, StreamReader
from System.IO.Packaging import Package
package = PackageArchiveReader(path)
text = StreamReader(package.GetStream("content/hello.txt")).ReadToEnd()
properties = Package.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read).PackageProperties
print(package.GetIdentity(), properties.Identifier, properties.Version, text)
"""


@fixture(
    "package/nuget_package.nupkg",
    opens=python(NUGET, "pythonnet", output="Fixture.1.0.0 Fixture 1.0.0 Hello"),
)
def nuget_package() -> bytes:
    """A text."""
    manifest = (
        f'{XML}<package xmlns="http://schemas.microsoft.com/packaging/2010/07/nuspec.xsd">'
        "<metadata><id>Fixture</id><version>1.0.0</version><authors>Fixture</authors>"
        "<description>Fixture</description></metadata></package>"
    )
    names = f"{OPEN_XML}/package/2006/metadata/core-properties"
    properties = (
        f'{XML}<coreProperties xmlns="{names}" xmlns:dc="http://purl.org/dc/elements/1.1/">'
        "<dc:creator>Fixture</dc:creator><dc:description>Fixture</dc:description>"
        "<dc:identifier>Fixture</dc:identifier><version>1.0.0</version></coreProperties>"
    )
    path = "package/services/metadata/core-properties/00000000000000000000000000000001.psmdcp"
    kind = "application/vnd.openxmlformats-package.core-properties+xml"
    links = {
        "/Fixture.nuspec": "http://schemas.microsoft.com/packaging/2010/07/manifest",
        f"/{path}": f"{OPEN_XML}/package/2006/relationships/metadata/core-properties",
    }
    return open_package(
        {
            "Fixture.nuspec": ("application/octet", manifest),
            "content/hello.txt": ("application/octet", "Hello\n"),
            path: (kind, properties),
        },
        {"_rels/.rels": relationships(links)},
    )


INSTALLER_PROPERTIES = {
    "Manufacturer": "Fixture",
    "ProductCode": "{00000001-0000-0000-0000-000000000000}",
    "ProductLanguage": "1033",
    "ProductName": "Fixture",
    "ProductVersion": "1.0.0",
}

# Standard actions, with their usual ranks
INSTALLER_ACTIONS = {
    "CostInitialize": 800,
    "FileCost": 900,
    "CostFinalize": 1000,
    "InstallValidate": 1400,
    "InstallInitialize": 1500,
    "InstallFinalize": 6600,
}

# Columns of each table, with the code of their type, then rows
INSTALLER_TABLES: dict[str, tuple[dict[str, int], list[tuple[str | int, ...]]]] = {
    "InstallExecuteSequence": (
        # Texts of 72 (key) and 255 (optional) characters, then a number of 16 bits (optional)
        {"Action": 0x2D48, "Condition": 0x1DFF, "Sequence": 0x1502},
        [(action, "", rank) for action, rank in INSTALLER_ACTIONS.items()],
    ),
    # Texts of 72 characters (key) and of any length (translatable)
    "Property": ({"Property": 0x2D48, "Value": 0x0F00}, list(INSTALLER_PROPERTIES.items())),
}


@fixture(
    "package/windows_installer_package.msi",
    opens=python(
        "from pathlib import Path; from pymsi import Package; package = Package(Path(path));"
        "print(package.summary.languages(), [row['Value'] for row in package['Property']][-1])",
        "pymsi",
        output="[1033] 1.0.0",
    ),
)
def windows_installer_package() -> bytes:
    """A package that installs nothing."""
    texts, uses = [""], [0]

    def cell(value: str | int) -> int:
        """Returns the rank of a text, or a number whose upper bit is inverted."""
        if isinstance(value, int):
            return value ^ 0x8000
        if value not in texts:
            texts.append(value)
            uses.append(0)
        uses[texts.index(value)] += value != ""
        return texts.index(value)

    def table(rows: list[tuple[str | int, ...]]) -> bytes:
        """Returns the cells of a table column by column, the rows being sorted by key."""
        cells = sorted([cell(value) for value in row] for row in rows)
        return b"".join(
            pack("<H", value) for column in zip(*cells, strict=True) for value in column
        )

    def stream(name: str) -> str:
        """Returns the name of the stream of a table, where a character holds two of them."""
        codes = [(digits + ascii_uppercase + ascii_lowercase + "._").index(char) for char in name]
        # The value after the last code stands for the absence of a second character
        pairs = zip(codes[::2], [*codes[1::2], 64], strict=False)
        return "\u4840" + "".join(chr(0x3800 + first + (second << 6)) for first, second in pairs)

    content: Storage = {stream(name): table(rows) for name, (_, rows) in INSTALLER_TABLES.items()}
    columns: list[tuple[str | int, ...]] = [
        (name, rank, column, kind)
        for name, (columns, _) in INSTALLER_TABLES.items()
        for rank, (column, kind) in enumerate(columns.items(), 1)
    ]
    content[stream("_Columns")] = table(columns)
    content[stream("_Tables")] = table([(name,) for name in INSTALLER_TABLES])
    # Encoding, then length and uses of each text
    sizes = b"".join(pack("<HH", len(text), use) for text, use in zip(texts, uses, strict=True))
    content[stream("_StringPool")] = pack("<I", 1252) + sizes[4:]
    content[stream("_StringData")] = "".join(texts).encode()

    # Encoding, platform and language, identifier, version of the installer, compressed files
    properties = {1: 1252, 7: ";1033", 9: "{00000002-0000-0000-0000-000000000000}", 14: 200, 15: 2}
    index = values = b""
    for identifier, value in properties.items():
        index += pack("<II", identifier, 8 + 8 * len(properties) + len(values))
        if isinstance(value, str):
            values += pack("<II", 30, len(value) + 1) + align(value.encode() + b"\0", 4)
        else:
            values += pack("<II", 2 if identifier == 1 else 3, value)
    # Byte order, version, system, class, number of sets, then format and position of the only one
    summary = pack("<HHI", 0xFFFE, 0, 0x2000A) + zeros(16) + pack("<I", 1)
    summary += guid("f29f85e0-4ff9-1068-ab91-08002b27b3d9") + pack("<I", 48)
    summary += pack("<II", 8 + len(index + values), len(properties)) + index + values
    content["\5SummaryInformation"] = summary
    return compound_file(content, "000c1084-0000-0000-c000-000000000046")


def silverlight_library() -> bytes:
    """Returns a library for .NET, whose only class is an empty application for Silverlight."""
    texts, blobs = b"\0", b"\0"

    def text(value: str) -> int:
        """Stores a name and returns its position."""
        nonlocal texts
        texts += value.encode() + b"\0"
        return texts.index(b"\0" + value.encode() + b"\0") + 1

    def blob(value: str) -> int:
        """Stores a value given in hexadecimal and returns its position."""
        nonlocal blobs
        blobs += bytes([len(value) // 2]) + bytes.fromhex(value)
        return len(blobs) - 1 - len(value) // 2

    constructor, signature = text(".ctor"), blob("200001")  # void, without argument
    windows, application = text("System.Windows"), text("Application")
    base, start = 0x400000, 0x2000
    code = bytes.fromhex("1e 02 280100000a 2a")  # Size; ldarg.0; call Application(); ret
    tables = {
        # Generation, name, identifier
        0x00: [pack("<HHHHH", 0, text("Fixture.dll"), 1, 0, 0)],
        # External class: assembly, name, namespace
        0x01: [pack("<HHH", 1 << 2 | 2, application, windows)],
        # Classes: flags (public), name, namespace, parent, first field, first method
        0x02: [
            pack("<IHHHHH", 0, text("<Module>"), 0, 0, 1, 1),
            pack("<IHHHHH", 1, text("App"), text("Fixture"), 1 << 2 | 1, 1, 1),
        ],
        # Method: position, kind, flags (public and special), name, signature, first parameter
        0x06: [pack("<IHHHHH", start + 80, 0, 0x1886, constructor, signature, 1)],
        # External method: class, name, signature
        0x0A: [pack("<HHH", 1 << 3 | 1, constructor, signature)],
        # Assembly: method of digest, version, flags, key, name, culture
        0x20: [pack("<IHHHHIHHH", 0x8004, 1, 0, 0, 0, 0, 0, text("Fixture"), 0)],
        # External assembly: version, flags, token of its key, name, culture, digest
        0x23: [pack("<HHHHIHHHH", 2, 0, 5, 0, 0, blob("7cec85d7bea7798e"), windows, 0, 0)],
    }
    # Version, sizes of the indexes (16 bits), tables that exist, sorted ones, numbers of rows
    rows = pack("<IBBBBQQ", 0, 2, 0, 0, 1, sum(1 << kind for kind in tables), 0)
    rows += b"".join(pack("<I", len(table)) for table in tables.values())
    rows += b"".join(row for table in tables.values() for row in table)
    streams = {b"#~": rows, b"#Strings": texts, b"#Blob": blobs, b"#GUID": b"Fixture library."}
    # Signature, version of the format, version of .NET, number of streams
    metadata = b"BSJB" + pack("<HHII12sHH", 1, 1, 0, 12, b"v2.0.50727", 0, len(streams))
    position = len(metadata) + sum(8 + len(align(name + b"\0", 4)) for name in streams)
    for name, data in streams.items():
        metadata += pack("<II", position, len(align(data, 4))) + align(name + b"\0", 4)
        position += len(align(data, 4))
    metadata += b"".join(align(data, 4) for data in streams.values())

    # The library asks for the only function that a library for .NET can import
    imports = start + 88 + len(metadata)
    function = imports + 48
    imported = pack("<IIIII", imports + 40, 0, 0, function + 14, start) + zeros(20)
    imported += pack("<II", function, 0) + b"\0\0_CorDllMain\0mscoree.dll\0"
    entry = imports + len(imported)
    imported += b"\xff\x25" + pack("<I", base + start)  # jmp [function]
    # Size, version, position and size of the metadata, flags (no native code)
    header = pack("<IHHIII", 72, 2, 5, start + 88, len(metadata), 1) + zeros(52)
    text_section = pack("<II", function, 0) + header + code + metadata + imported
    # The address of the function moves with the library
    relocations = pack("<IIHH", entry & ~0xFFF, 12, 0x3000 | entry + 2 & 0xFFF, 0)

    dos = b"MZ" + zeros(58) + pack("<I", 64)
    # Machine, sections, date, symbols, size of the optional header, flags (library)
    file = b"PE\0\0" + pack("<HHIIIHH", 0x14C, 2, 0, 0, 0, 224, 0x2102)
    # Kind (32 bits), linker, sizes, entry point, start of the code and of the data, base
    optional = pack("<HBBIIIIIII", 0x10B, 8, 0, 1024, 512, 0, entry, start, 0x4000, base)
    # Alignments, versions of the system, image and subsystem, sizes of the image and headers
    optional += pack("<IIHHHHHHIIII", 0x2000, 512, 4, 0, 0, 0, 4, 0, 0, 0x6000, 512, 0)
    # Subsystem (console), flags, sizes of the stack and of the heap, number of directories
    optional += pack("<HHIIIIII", 3, 0x8540, 1 << 20, 4096, 1 << 20, 4096, 0, 16)
    places = {1: (imports, 40), 5: (0x4000, 12), 12: (start, 8), 14: (start + 8, 72)}
    optional += b"".join(pack("<II", *places.get(index, (0, 0))) for index in range(16))
    sections = b""
    for name, place, data, offset, flags in (
        (b".text", start, text_section, 512, 0x60000020),
        (b".reloc", 0x4000, relocations, 1536, 0x42000040),
    ):
        size = len(align(data, 512))
        sections += pack("<8sIIIIIIHHI", name, len(data), place, size, offset, 0, 0, 0, 0, flags)
    contents = dos + file + optional + sections, text_section, relocations
    return b"".join(align(data, 512) for data in contents)


@fixture(
    "package/silverlight_application_package.xap",
    opens=python(
        "import dnfile, zipfile; from xml.etree import ElementTree;"
        "archive = zipfile.ZipFile(path); manifest = archive.read('AppManifest.xaml');"
        "manifest = ElementTree.fromstring(manifest);"
        "library = archive.read(manifest.find('.//{*}AssemblyPart').get('Source'));"
        "classes = dnfile.dnPE(data=library).net.mdtables.TypeDef;"
        "names = [f'{item.TypeNamespace}.{item.TypeName}' for item in classes];"
        "print(manifest.get('EntryPointType') in names)",
        "dnfile",
        output="True",
    ),
)
def silverlight_application_package() -> bytes:
    """An empty application for Silverlight 5."""
    manifest = (
        '<Deployment xmlns="http://schemas.microsoft.com/client/2007/deployment"'
        ' xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" EntryPointAssembly="Fixture"'
        ' EntryPointType="Fixture.App" RuntimeVersion="5.0.61118.0"><Deployment.Parts>'
        '<AssemblyPart x:Name="Fixture" Source="Fixture.dll"/></Deployment.Parts></Deployment>'
    )
    return zip_file({"AppManifest.xaml": manifest, "Fixture.dll": silverlight_library()})


# Linux


def squashfs(files: dict[str, tuple[int, bytes]]) -> bytes:
    """Returns a SquashFS image of files, sorted by name and given with their permissions."""

    def metadata(data: bytes) -> bytes:
        """Returns a block of metadata, whose upper bit tells that it is not compressed."""
        return pack("<H", 0x8000 | len(data)) + data

    contents = inodes = b""
    # Number of entries less one, block and number of the first inode
    listing = pack("<III", len(files) - 1, 0, 1)
    for number, (name, (mode, content)) in enumerate(files.items(), 1):
        # Position of the inode, number after the first one, type, length of the name less one
        listing += pack("<HhHH", len(inodes), number - 1, 2, len(name) - 1) + name.encode()
        # Type (file), permissions, owner, group, date, number, position of the content
        inodes += pack("<HHHHIII", 2, mode, 0, 0, DATE, number, 96 + len(contents))
        # No fragment, size, size of the only block, which is not compressed
        inodes += pack("<iIII", -1, 0, len(content), 1 << 24 | len(content))
        contents += content
    root, number = len(inodes), len(files) + 1
    inodes += pack("<HHHHII", 1, 0o755, 0, 0, DATE, number)
    # Block of the listing, links, size (3 bytes too many), position, number of the parent
    inodes += pack("<IIHHI", 0, 2, len(listing) + 3, 0, number + 1)

    tables, positions = b"", []
    for table in (inodes, listing, zeros(4)):
        positions.append(96 + len(contents) + len(tables))
        tables += metadata(table)
    # The table of the owners ends with the position of its only block
    owners = 96 + len(contents) + len(tables)
    # Inodes, date, size of the blocks, fragments
    header = b"hsqs" + pack("<IIII", number, DATE, 1 << 17, 0)
    # Compression (zlib), logarithm of the size, flags (nothing compressed), owners, version
    header += pack("<HHHHHH", 1, 17, 0xA1B, 1, 4, 0)
    # Root, size, owners, attributes, inodes, listings, fragments and exports
    header += pack("<QQQqQQqq", root, owners + 8, owners, -1, *positions[:2], positions[2], -1)
    return header + contents + tables + pack("<Q", positions[2])


@fixture(
    "package/appimage.AppImage",
    opens=every(
        command("readelf", "--all", "{}", quiet=True),
        command("unsquashfs", "-offset", "192", "-cat", "{}", "AppRun", output="echo Hello"),
    ),
)
def appimage() -> bytes:
    """A script, after a program that only exits, where the usual one runs the script."""
    code = bytes.fromhex("31ff b03c 0f05")  # xor edi, edi; mov al, 60; syscall
    base, size = 0x400000, 120 + len(code)
    # Signatures of the program and of the format, whose version is 2
    program = b"\x7fELF\2\1\1\0AI\2" + zeros(5)
    # Type (executable), machine, version, entry point, positions of the segments and sections
    program += pack("<HHIQQQ", 2, 62, 1, base + 120, 64, 128)
    # Flags, sizes and numbers of the headers, no names
    program += pack("<IHHHHHH", 0, 64, 56, 1, 64, 1, 0)
    # Loadable segment, readable and executable
    program += pack("<IIQQQQQQ", 1, 5, 0, base, base, size, size, 0x1000)
    # The mandatory empty section marks the end of the program, hence the start of the image
    program = align(program + code, 128) + zeros(64)
    entry = "[Desktop Entry]\nType=Application\nName=Fixture\nExec=AppRun\nIcon=fixture\n"
    return program + squashfs(
        {
            ".DirIcon": (0o644, png()),
            "AppRun": (0o755, b"#!/bin/sh\necho Hello\n"),
            "fixture.desktop": (0o644, f"{entry}Categories=Utility;\n".encode()),
            "fixture.png": (0o644, png()),
        }
    )


@fixture(
    "package/debian_package.deb", opens=command("dpkg-deb", "--raw-extract", "{}", ".", quiet=True)
)
def debian_package() -> bytes:
    """A package without files."""

    def tar(name: str, content: str = "") -> bytes:
        """Returns an archive of one file, or of one directory whose name ends with a slash."""
        kind, mode = (b"5", 0o755) if name.endswith("/") else (b"0", 0o644)
        # Name, permissions, owner, group, size, date
        header = name.encode().ljust(100, b"\0") + b"%07o\0" % mode + b"0000000\0" * 2
        header += b"%011o\0%011o\0" % (len(content), DATE)
        end = kind + zeros(100) + b"ustar\00000root".ljust(40, b"\0") + b"root"
        checksum = b"%06o\0 " % (sum(header + end) + 8 * ord(" "))
        return align(header + checksum + end, 512) + align(content.encode(), 512) + zeros(1024)

    control = (
        "Package: fixture\nVersion: 1.0\nArchitecture: all\n"
        "Maintainer: Fixture <fixture@example.com>\nDescription: Fixture\n"
    )
    package = b"!<arch>\n"
    for name, data in {
        "debian-binary": b"2.0\n",
        "control.tar": tar("./control", control),
        "data.tar": tar("./"),
    }.items():
        # Name, date, owner, group, permissions, size
        package += b"%-16s%-12d0     0     100644  %-10d`\n" % (name.encode(), DATE, len(data))
        package += data
    return package


@fixture(
    "package/rpm_package_manager.rpm",
    opens=command(
        *("rpmkeys", "--checksig", "--nosignature", "--verbose", "{}"),
        output="Payload SHA256 digest: OK",
    ),
)
def rpm_package_manager() -> bytes:
    """A package without files."""

    def header(region: int, tags: dict[int, int | str | list[str] | bytes]) -> bytes:
        """Returns a header, whose region is a tag that covers the others."""
        index = store = b""
        for tag, value in tags.items():
            count = 1
            if isinstance(value, int):
                kind, data = 4, pack(">I", value)
                store = align(store, 4)
            elif isinstance(value, list):
                kind, data = 8, b"".join(text.encode() + b"\0" for text in value)
                count = len(value)
            elif isinstance(value, bytes):
                kind, data, count = 7, value, len(value)
            else:
                # Translatable strings have a type of their own
                kind, data = 9 if tag in (1004, 1005, 1016) else 6, value.encode() + b"\0"
            index += pack(">IIII", tag, kind, len(store), count)
            store += data
        size = 16 * (len(tags) + 1)
        index = pack(">IIII", region, 7, len(store), 16) + index
        store += pack(">IIiI", region, 7, -size, 16)
        # Signature and version, number of tags, size of their values
        return b"\x8e\xad\xe8\1" + zeros(4) + pack(">II", len(tags) + 1, len(store)) + index + store

    # Archive for cpio, which only has its mandatory last entry
    payload = b"070701" + b"00000000" * 4 + b"00000001" + b"00000000" * 6 + b"0000000B" + b"0" * 8
    payload = align(payload + b"TRAILER!!!\0", 4)
    # Languages, name, version, release, summary, description, date, size, license, group
    tags = {100: ["C"], 1000: "fixture", 1001: "1.0", 1002: "1", 1004: "Fixture", 1005: "Fixture"}
    tags |= {1006: DATE, 1009: 0, 1014: "MIT", 1016: "Unspecified"}
    # System, architecture, source, format of the payload, its digest and the algorithm (SHA-256)
    tags |= {1021: "linux", 1022: "noarch", 1044: "fixture-1.0-1.src.rpm", 1124: "cpio"}
    tags |= {5092: [sha256(payload).hex()], 5093: 8}
    main = header(63, tags)
    # Digests of the header, size and digest of the header with the payload, size of the payload
    checks = {269: hashlib.sha1(main).hexdigest(), 273: sha256(main).hex()}
    checks |= {1000: len(main + payload), 1004: hashlib.md5(main + payload).digest()}
    signature = header(62, checks | {1007: len(payload)})
    # Signature, version, type (binary), architecture, name, system, type of the signature (header)
    lead = b"\xed\xab\xee\xdb\3\0" + pack(">HH", 0, 1) + b"fixture-1.0-1".ljust(66, b"\0")
    lead += pack(">HH", 1, 5) + zeros(16)
    return lead + align(signature, 8) + main + payload


# Consoles and phones


@fixture(
    "package/nintendo_submission_package.nsp",
    incomplete="the archives of the game, which Nintendo encrypts and signs",
)
def nintendo_submission_package() -> bytes:
    """The description of a game, which the tools of Nintendo put beside its archives."""
    name = b"00000000000000000000000000000001.cnmt.xml\0"
    content = (
        f"{XML}<ContentMeta><Type>Application</Type><Id>0x0100000000000001</Id>"
        "<Version>0</Version></ContentMeta>"
    ).encode()
    # The names are padded so that the files start at a multiple of 32 bytes
    names = align(zeros(40) + name, 32)[40:]
    # Files, size of the names, then position and size of the file, position of its name
    header = b"PFS0" + pack("<IIIQQII", 1, len(names), 0, 0, len(content), 0, 0)
    return header + names + content


def ios_program() -> bytes:
    """Returns a program for ARM64 that returns 0, without its signature."""
    code = bytes.fromhex("00008052 c0035fd6")  # mov w0, #0; ret
    base, offset = 1 << 32, 32 + 72 + 152 + 32 + 24 + 24 + 56
    text = mach_section(base + offset, len(code), offset)
    commands = [
        mach_segment(b"__PAGEZERO", [0, base], [0, 0]),
        mach_segment(b"__TEXT", [base, 1 << 14], [0, offset + len(code)], text),
        # Linker, whose name follows its position
        pack("<III20s", 14, 32, 12, b"/usr/lib/dyld"),
        # System (iOS), its version and that of the development kit, no tool
        pack("<IIIIII", 50, 24, 2, 15 << 16, 15 << 16, 0),
        # Entry point, size of the stack (the usual one)
        pack("<IIQQ", 0x80000028, 24, offset, 0),
        # Library: position of its name, date, versions
        pack("<IIIIII32s", 12, 56, 24, 0, 1 << 16, 1 << 16, b"/usr/lib/libSystem.B.dylib"),
    ]
    return mach(ARM, 2, 0x200085, *commands) + code


@fixture(
    "package/ios_app_store_package.ipa",
    opens=python(
        "import lief, plistlib, zipfile; folder = zipfile.Path(path, 'Payload/Fixture.app/');"
        "about = plistlib.loads((folder / 'Info.plist').read_bytes());"
        "program = lief.parse(list((folder / about['CFBundleExecutable']).read_bytes()));"
        "code = bytes(program.get_section('__text').content).hex();"
        "print(program.build_version.platform, code)",
        "lief",
        output="PLATFORMS.IOS 00008052c0035fd6",
    ),
)
def ios_app_store_package() -> bytes:
    """A program that returns 0, without the signature that needs a certificate of Apple."""
    keys = {
        "CFBundleExecutable": "Fixture",
        "CFBundleIdentifier": "com.example.fixture",
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": "Fixture",
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": "1.0",
        "CFBundleVersion": "1",
        "MinimumOSVersion": "15.0",
    }
    items = "".join(f"<key>{key}</key><string>{value}</string>" for key, value in keys.items())
    items += "<key>LSRequiresIPhoneOS</key><true/>"
    about = f'{XML}<plist version="1.0"><dict>{items}</dict></plist>'
    folder = "Payload/Fixture.app"
    return zip_file({f"{folder}/Info.plist": about, f"{folder}/Fixture": ios_program()})
