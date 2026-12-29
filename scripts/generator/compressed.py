"""Compressed files."""

import bz2
import hashlib
import lzma
import zlib

from containers import DATE, align, crc, deflate, pack, zeros
from readers import command, python
from registry import Reader, fixture

TEXT = b"Hello\n"


def reflected_crc(data: bytes, polynomial: int, value: int = 0) -> int:
    """Returns a cyclic redundancy check that takes the least significant bits first."""
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = value >> 1 ^ (polynomial if value & 1 else 0)
    return value


def crc32c(data: bytes, value: int) -> int:
    """Returns the check of Castagnoli, before its final inversion."""
    return reflected_crc(data, 0x82F63B78, value)


def raw_crc32(data: bytes) -> int:
    """Returns the usual check of 32 bits without its initial and final inversions."""
    return ~zlib.crc32(data, 0xFFFFFFFF) & 0xFFFFFFFF


def decompressed(program: str, *options: str, text: str = "Hello") -> Reader:
    """Returns a reader that decompresses a fixture and looks for its text."""
    return command(program, *options, "--decompress", "--stdout", "{}", output=text)


@fixture("compressed/sample.bz", opens=command("bzip", "-d", "-c", "{}", output="Hello"))
def bzip() -> bytes:
    """A text in the format that preceded bzip2, whose coder is arithmetic."""
    low, size, bits = 0, 1 << 25, 26

    def encode(symbol: int, weights: list[int], step: int = 0) -> None:
        """Narrows the interval to the share of a symbol, whose weight then grows by a step."""
        nonlocal low, size, bits
        unit, start = size // sum(weights), sum(weights[:symbol])
        low += unit * start
        # The last symbol also takes what the division leaves
        last = symbol == len(weights) - 1
        size = size - unit * start if last else unit * weights[symbol]
        while size <= 1 << 24:
            low, size, bits = low << 1, size << 1, bits + 1
        weights[symbol] += step

    def encode_number(value: int) -> None:
        for byte in pack(">I", value & 0xFFFFFFFF):
            encode(byte, [1] * 256)

    # A star ends the last block, whose rotations are then sorted
    block = TEXT + b"*"
    rotations = sorted(range(len(block)), key=lambda start: block[start:] + block[:start])
    # Rank of the original rotation from 1, negated in the last block
    encode_number(~rotations.index(0))
    # Each byte before a rotation becomes the number of others seen since its last occurrence. The
    # first symbol gives the size of this number in bits, and the second one its lower bits. Runs of
    # null numbers have codes of their own, but this text has none.
    sizes, recent = [12] * 11, list(range(256))
    numbers = {count: [weight] * (1 << count) for count, weight in enumerate([0, 4, 3, 3, 3, 3, 2])}
    for start in rotations:
        distance = recent.index(block[start - 1])
        recent.insert(0, recent.pop(distance))
        count = distance.bit_length()
        encode(count + 1, sizes, 12)
        if count > 1:
            weights = numbers[count - 1]
            encode(distance - (1 << count - 1), weights, weights[0])
    encode(10, sizes)
    encode_number(~crc(TEXT, 32, 0x04C11DB7, 0xFFFFFFFF))
    return b"BZ09" + (low << -bits % 8).to_bytes((bits + 7) // 8)


@fixture("compressed/sample1.bz2", opens=decompressed("bzip2"))
def bzip2() -> bytes:
    """A text."""
    return bz2.compress(TEXT)


@fixture("compressed/sample2.bz2", opens=command("bzip2", "--test", "{}"))
def bzip2_empty() -> bytes:
    """An empty file, which has no block."""
    return bz2.compress(b"")


@fixture(
    "compressed/sample.bz3",
    opens=python("import bz3; print(bz3.open(path).read())", "bzip3", output="Hello"),
)
def bzip3() -> bytes:
    """A text in one block, which is stored because it is shorter than 64 bytes."""
    # Checksum, position in the sorted block (none, which means stored)
    block = pack("<II", crc32c(TEXT, 1), 0xFFFFFFFF) + TEXT
    # Greatest size of the blocks (the least allowed), sizes of this one
    return b"BZ3v1" + pack("<III", 65 << 10, len(block), len(TEXT)) + block


@fixture("compressed/sample.gz", opens=decompressed("gzip"))
def gzip() -> bytes:
    """A text in one stored block."""
    # Method (Deflate), flags, date, level and system (unknown)
    header = b"\x1f\x8b" + pack("<BBIBB", 8, 0, 0, 0, 255)
    return header + deflate(TEXT) + pack("<II", zlib.crc32(TEXT), len(TEXT))


def unlzfse(text: str) -> Reader:
    """Returns a reader that decompresses a fixture and looks for its text."""
    code = "import liblzfse; print(liblzfse.decompress(open(path, 'rb').read()))"
    return python(code, "pyliblzfse", output=text)


@fixture("compressed/sample1.lzfse", opens=unlzfse("Hello"))
def lzfse_stored() -> bytes:
    """A text in one uncompressed block, followed by the block that ends the stream."""
    return b"bvx-" + pack("<I", len(TEXT)) + TEXT + b"bvx$"


@fixture("compressed/sample2.lzfse", opens=unlzfse("Hello"))
def lzfse_small() -> bytes:
    """A text in one block for the simpler LZVN, which is used under 4 KB."""
    # Code of up to 15 literals, end of the block
    block = bytes([0xE0 | len(TEXT)]) + TEXT + b"\6" + zeros(7)
    return b"bvxn" + pack("<II", len(TEXT), len(block)) + block + b"bvx$"


@fixture("compressed/sample3.lzfse", opens=unlzfse("HHHH"))
def lzfse_compressed() -> bytes:
    """Four times the same letter, whose codes take no bit since each table has a single symbol."""
    tables = size = 0
    # Symbols and states of the lengths of literals, of matches, of the distances and the literals
    for symbols, states, used in (20, 64, 4), (20, 64, 0), (64, 256, 1), (256, 1024, ord("H")):
        # The weight of a symbol takes 2 null bits when it is unused, else 4 bits and its value
        tables |= (0xF | states - 24 << 4) << size + 2 * used
        size += 2 * symbols + 12
    # Literals, matches (one, whose length is null), size of their codes, size of the header. The 7
    # tell that no bit of the last byte of the codes is unused.
    fields = pack("<QQQ", 4 | 1 << 40 | 7 << 60, 8 << 40 | 7 << 60, 32 + size // 8)
    header = b"bvx2" + pack("<I", 4) + fields + tables.to_bytes(size // 8, "little")
    # The codes always start with 8 null bytes
    return header + zeros(8) + b"bvx$"


unlzma = decompressed("xz", "--format=lzma")


def lzma1(dictionary: int) -> bytes:
    """Returns a raw LZMA stream, with 3 literal context bits and 2 position bits."""
    filters = [{"id": lzma.FILTER_LZMA1, "dict_size": dictionary}]
    return lzma.compress(TEXT, lzma.FORMAT_RAW, filters=filters)


@fixture("compressed/sample1.lzma", opens=unlzma)
def lzma_streamed() -> bytes:
    """A text whose size is not given, with the default dictionary of 8 MB."""
    return lzma.compress(TEXT, lzma.FORMAT_ALONE)


@fixture("compressed/sample2.lzma", opens=unlzma)
def lzma_with_size() -> bytes:
    """A text whose size is given, with a dictionary of 64 MB."""
    dictionary = 1 << 26
    # Properties (3 literal context bits, no literal position bit, 2 position bits)
    return pack("<BIQ", 0x5D, dictionary, len(TEXT)) + lzma1(dictionary)


@fixture("compressed/sample.lrz", opens=command("lrzcat", "{}", output="Hello"))
def long_range_zip() -> bytes:
    """A text without any compression, in the format of lrzip 0.6."""
    size = len(TEXT)

    def block(data: bytes, following: int) -> bytes:
        """Returns a block of a stream, whose sizes and offsets fit in one byte."""
        # Type (stored), sizes, offset of the next block of the stream
        return pack("<BBBB", 3, len(data), len(data), following) + data

    # Literal of the whole text, empty one that ends the stream, checksum
    commands = pack("<BHBHI", 0, size, 0, 0, raw_crc32(TEXT))
    # Version, size, unused fields and options of LZMA, final MD5, no encryption
    header = b"LRZI" + pack("<BBQ7xBBx", 0, 6, size, 1, 0)
    # Bytes in each size, last chunk, size, then the empty first blocks of the two streams
    chunk = pack("<BBB", 1, 1, size) + block(b"", 8) + block(b"", 12 + len(commands))
    return header + chunk + block(commands, 0) + block(TEXT, 0) + hashlib.md5(TEXT).digest()


@fixture("compressed/sample1.lz4", opens=decompressed("lz4"))
def lz4() -> bytes:
    """A text in one uncompressed block."""
    # Version 1 with independent blocks, of 64 KB at most, then the checksum of these two bytes
    header = pack("<IBBB", 0x184D2204, 0x60, 0x40, 0x82)
    return header + pack("<I", 1 << 31 | len(TEXT)) + TEXT + zeros(4)


@fixture("compressed/sample2.lz4", opens=decompressed("lz4"))
def lz4_legacy() -> bytes:
    """A text in the first format of LZ4, which Linux still uses for its kernel."""
    # Number of literals that end the block, in its upper bits
    block = bytes([len(TEXT) << 4]) + TEXT
    return pack("<II", 0x184C2102, len(block)) + block


@fixture("compressed/sample.lz", opens=decompressed("xz", "--format=lzip"))
def lzip() -> bytes:
    """A text, with a dictionary of 4 KB."""
    # Version, size of the dictionary as a power of two
    header = b"LZIP" + pack("<BB", 1, 12)
    data = lzma1(1 << 12)
    return header + data + pack("<IQQ", zlib.crc32(TEXT), len(TEXT), len(data) + 26)


@fixture(
    "compressed/sample.lzo",
    opens=python(
        "import lzo; print(lzo.lzop_decompress(open(path, 'rb').read()))",
        "python-lzo",
        output="Hello",
    ),
)
def lzop() -> bytes:
    """A text in one uncompressed block."""
    # Versions of the program, of the library and needed to decompress, method (LZO1X-1), level
    header = pack(">HHHBB", 0x1040, 0x20A0, 0x940, 1, 5)
    # Flags (Unix, Adler-32 of the blocks), mode, date, name
    header += pack(">IIIIB", 3 << 24 | 1, 0o100644, DATE, 0, 5) + b"hello"
    block = pack(">III", len(TEXT), len(TEXT), zlib.adler32(TEXT)) + TEXT
    signature = b"\x89LZO\0\r\n\x1a\n"
    return signature + header + pack(">I", zlib.adler32(header)) + block + zeros(4)


@fixture("compressed/sample.rz", opens=command("rzip", "-d", "-k", "-o", "hello", "{}"))
def rzip() -> bytes:
    """A text without any compression."""

    def block(data: bytes, following: int) -> bytes:
        # Type (stored), sizes, offset of the next block of the stream
        return pack("<BIII", 3, len(data), len(data), following) + data

    # Literal of the whole text, empty one that ends the stream, checksum
    commands = pack("<BHBHI", 0, len(TEXT), 0, 0, raw_crc32(TEXT))
    header = b"RZIP" + pack(">BBI14x", 2, 1, len(TEXT))
    # The two streams start with empty blocks
    start = block(b"", 26) + block(b"", 39 + len(commands))
    return header + start + block(commands, 0) + block(TEXT, 0)


@fixture(
    "compressed/sample.sz",
    opens=python(
        "import snappy; print(snappy.StreamDecompressor().decompress(open(path, 'rb').read()))",
        "python-snappy",
        output="Hello",
    ),
)
def snappy() -> bytes:
    """A text in one uncompressed chunk of the framing format."""

    def chunk(kind: int, data: bytes) -> bytes:
        return pack("<I", kind | len(data) << 8) + data

    # The checksum is rotated by 15 bits, then a constant is added
    check = ~crc32c(TEXT, 0xFFFFFFFF) & 0xFFFFFFFF
    masked = (check >> 15 | check << 17) + 0xA282EAD8 & 0xFFFFFFFF
    return chunk(0xFF, b"sNaPpY") + chunk(1, pack("<I", masked) + TEXT)


@fixture("compressed/sample1.Z", opens=decompressed("gzip"))
def unix_compress() -> bytes:
    """A text whose bytes are written as they are, in codes of 9 bits."""
    codes = sum(byte << 9 * index for index, byte in enumerate(TEXT))
    # Codes of 16 bits at most, one of them clearing the dictionary
    return b"\x1f\x9d" + pack("<B", 0x80 | 16) + codes.to_bytes(-(-9 * len(TEXT) // 8), "little")


@fixture("compressed/sample2.Z", opens=decompressed("gzip", text="HHHHHH"))
def unix_compress_with_huffman_codes() -> bytes:
    """Six times the same letter, as the option `-H` of SCO UNIX compresses it."""
    # Number of codes in 16 bits, then tables of a single symbol, which takes no bit: 10 bits for
    # the lengths of the codes, 18 for the bytes, 8 for the distances. A null number ends the data.
    return b"\x1f\xa0" + (6 << 56 | ord("H") << 28).to_bytes(9)


@fixture("compressed/sample.xz", opens=decompressed("xz"))
def xz() -> bytes:
    """A text in one uncompressed chunk."""

    def checked(data: bytes) -> bytes:
        return data + pack("<I", zlib.crc32(data))

    # Checksum of the blocks (CRC-32)
    flags = b"\0\1"
    # Size of the header, one filter, LZMA2, size of its options, dictionary of 4 KB
    block = checked(pack("<BBBBB3x", 2, 0, 0x21, 1, 0))
    # Uncompressed chunk that resets the dictionary, end of the chunks
    block += pack(">BH", 1, len(TEXT) - 1) + TEXT + b"\0"
    # One block, its size without its padding, that of the text
    index = checked(align(bytes([0, 1, len(block) + 4, len(TEXT)]), 4))
    end = pack("<I", len(index) // 4 - 1) + flags
    footer = pack("<I", zlib.crc32(end)) + end + b"YZ"
    header = b"\xfd7zXZ\0" + checked(flags)
    return header + align(block, 4) + pack("<I", zlib.crc32(TEXT)) + index + footer


@fixture("compressed/sample.zst", opens=decompressed("zstd"))
def zstandard() -> bytes:
    """A text in one raw block."""
    # Single segment without checksum or dictionary, size of the text in one byte
    header = pack("<IBB", 0xFD2FB528, 0x20, len(TEXT))
    # Last block, raw, and its size
    return header + pack("<I", 1 | len(TEXT) << 3)[:3] + TEXT
