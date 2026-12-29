"""Compressed files."""

import lzma

from containers import pack
from readers import command
from registry import fixture

TEXT = b"Hello\n"

unlzma = command("xz", "--format=lzma", "--decompress", "--stdout", "{}", output="Hello")


@fixture("compressed/sample1.lzma", opens=unlzma)
def lzma_streamed() -> bytes:
    """A text whose size is not given, with the default dictionary of 8 MB."""
    return lzma.compress(TEXT, lzma.FORMAT_ALONE)


@fixture("compressed/sample2.lzma", opens=unlzma)
def lzma_with_size() -> bytes:
    """A text whose size is given, with a dictionary of 64 MB."""
    dictionary = 1 << 26
    data = lzma.compress(
        TEXT, lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA1, "dict_size": dictionary}]
    )
    # Properties (3 literal context bits, no literal position bit, 2 position bits)
    return pack("<BIQ", 0x5D, dictionary, len(TEXT)) + data
