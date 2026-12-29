"""Databases."""

import base64
import hashlib
import hmac

from ciphers import aes_encrypt
from containers import pack, zeros
from readers import command, python
from registry import fixture


@fixture(
    "database/sample.kdbx",
    opens=python(
        "from pykeepass import PyKeePass; print(PyKeePass(path, password='test').entries[0].title)",
        "pykeepass",
        output="Hello",
    ),
)
def keepass_database() -> bytes:
    """An entry in a KDBX 4 database, whose password is `test`."""

    def sha256(data: bytes) -> bytes:
        return hashlib.sha256(data).digest()

    def sha512(data: bytes) -> bytes:
        return hashlib.sha512(data).digest()

    def field(kind: int, data: bytes) -> bytes:
        return bytes([kind]) + pack("<I", len(data)) + data

    def parameter(kind: int, name: bytes, value: bytes) -> bytes:
        return field(kind, name) + pack("<I", len(value)) + value

    # A real database draws these values at random
    seed, vector, salt = sha256(b"seed"), sha256(b"vector")[:16], sha256(b"salt")

    # The key of the password goes through a single round of AES
    key = sha256(sha256(b"test"))
    key = sha256(b"".join(aes_encrypt(salt, key[at : at + 16]) for at in (0, 16)))
    derivation = pack("<H", 0x100)
    derivation += parameter(0x42, b"$UUID", bytes.fromhex("c9d9f39a628a4460bf740d08c18a4fea"))
    derivation += parameter(5, b"R", pack("<Q", 1)) + parameter(0x42, b"S", salt) + b"\0"

    # Signatures, version, cipher (AES), no compression, seeds, key derivation, end
    header = bytes.fromhex("03d9a29a67fb4bb5") + pack("<I", 0x40000)
    header += field(2, bytes.fromhex("31c1f2e6bf714350be5805216afc5aff")) + field(3, zeros(4))
    header += field(4, seed) + field(7, vector) + field(11, derivation) + field(0, b"\r\n\r\n")

    def identifier(value: int) -> str:
        return base64.b64encode(bytes([value]) * 16).decode()

    entry = (
        f"<Entry><UUID>{identifier(2)}</UUID>"
        "<String><Key>Title</Key><Value>Hello</Value></String></Entry>"
    )
    group = f"<Group><UUID>{identifier(1)}</UUID><Name>Root</Name>{entry}</Group>"
    document = f'<?xml version="1.0"?><KeePassFile><Meta/><Root>{group}</Root></KeePassFile>'
    # Cipher of the protected values (ChaCha20) and its key, end, document, padding
    body = field(1, pack("<I", 3)) + field(2, sha512(b"stream")) + field(0, b"")
    body += document.encode()
    padding = 16 - len(body) % 16
    body += bytes([padding]) * padding

    block, encrypted = vector, b""
    for at in range(0, len(body), 16):
        mixed = bytes(a ^ b for a, b in zip(block, body[at : at + 16], strict=True))
        block = aes_encrypt(sha256(seed + key), mixed)
        encrypted += block

    def sign(index: int, data: bytes) -> bytes:
        """Authenticates a block, the header being the last possible one."""
        block_key = sha512(pack("<Q", index) + sha512(seed + key + b"\1"))
        return hmac.digest(block_key, data, "sha256")

    def signed(index: int, data: bytes) -> bytes:
        size = pack("<I", len(data))
        return sign(index, pack("<Q", index) + size + data) + size + data

    authentication = sha256(header) + sign(2**64 - 1, header)
    return header + authentication + signed(0, encrypted) + signed(1, b"")


@fixture(
    "database/sample.sqlite", opens=command("sqlite3", "{}", "pragma integrity_check", output="ok")
)
def sqlite3() -> bytes:
    """An empty database of one page."""
    # Page size, versions, reserved space, fractions of the payload
    header = b"SQLite format 3\0" + pack(">HBBBBBB", 512, 1, 1, 0, 64, 32, 32)
    # Changes, pages, free list, schema version, schema format, cache, vacuum, encoding (UTF-8)
    header += pack(">12I", 1, 1, 0, 0, 0, 4, 0, 0, 1, 0, 0, 0) + zeros(20)
    # Changes when the version was written, version of the library
    header += pack(">II", 1, 3_045_000)
    # Leaf of a table: free blocks, cells, start of their content (the end), fragments
    page = b"\x0d" + pack(">HHHB", 0, 0, 512, 0)
    return (header + page).ljust(512, b"\0")
