"""Executables, objects and bytecodes."""

from containers import align, pack, zeros
from readers import command
from registry import fixture


def coff(machine: int, code: bytes, alignment: int) -> bytes:
    """Returns an object with one function, `main`."""
    # Sections, date, offset and number of the symbols, size of the optional header, flags
    header = pack("<HHIIIHH", machine, 1, 0, 60 + len(code), 1, 0, 0)
    # Address, size and offset of the code, no relocation or line number, flags
    section = b".text\0\0\0" + pack("<IIIIIIHHI", 0, 0, len(code), 60, 0, 0, 0, 0, alignment)
    # Value, section, type (function), class (external), no auxiliary symbol
    symbol = b"main".ljust(8, b"\0") + pack("<IhHBB", 0, 1, 0x20, 2, 0)
    return header + section + code + symbol + pack("<I", 4)


disassembled = command("llvm-objdump", "--disassemble", "{}", output="ret", quiet=True)


@fixture("executable/sample1.coff", opens=disassembled)
def coff_x86_64() -> bytes:
    """An object for x86-64 whose function returns."""
    return coff(0x8664, bytes.fromhex("c3"), 0x60500020)


@fixture("executable/sample2.coff", opens=disassembled)
def coff_arm64() -> bytes:
    """An object for ARM64 whose function returns."""
    return coff(0xAA64, bytes.fromhex("c0035fd6"), 0x60300020)


@fixture("executable/sample.elf", opens=command("readelf", "--all", "{}", quiet=True))
def executable_and_linkable_format() -> bytes:
    """A program for Linux on x86-64 that exits at once."""
    code = bytes.fromhex("31ff b03c 0f05")  # xor edi, edi; mov al, 60; syscall
    base, size = 0x400000, 120 + len(code)
    # 64 bits, little-endian, type (executable), machine, version, entry point, offsets, sizes
    header = b"\x7fELF\2\1\1" + zeros(9)
    header += pack("<HHIQQQIHHHHHH", 2, 62, 1, base + 120, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    # Loadable segment, readable and executable
    segment = pack("<IIQQQQQQ", 1, 5, 0, base, base, size, size, 0x1000)
    return header + segment + code


@fixture(
    "executable/sample.class", opens=command("javap", "-verbose", "{}", output="class Fixture")
)
def java_class() -> bytes:
    """An empty class for Java 8."""

    def text(value: str) -> bytes:
        return b"\1" + pack(">H", len(value)) + value.encode()

    constants = b"\7\0\2" + text("Fixture") + b"\7\0\4" + text("java/lang/Object")
    # Flags, this class, parent, then no interface, field, method or attribute
    body = pack(">HHHHHHH", 0x21, 1, 3, 0, 0, 0, 0)
    return pack(">IHHH", 0xCAFEBABE, 0, 52, 5) + constants + body


@fixture("executable/sample4.exe", opens=command("objdump", "--disassemble", "{}", output="ret"))
def portable_executable() -> bytes:
    """A console program for Windows on x86-64 that returns 0."""
    code = bytes.fromhex("31c0 c3")  # xor eax, eax; ret
    dos = b"MZ" + zeros(58) + pack("<I", 64)
    # Machine, sections, date, symbols, size of the optional header, flags
    file = b"PE\0\0" + pack("<HHIIIHH", 0x8664, 1, 0, 0, 0, 240, 0x22)
    # Kind (64 bits), linker, sizes of the code and data, entry point, start of the code, base
    optional = pack("<HBBIIIII", 0x20B, 1, 0, 512, 0, 0, 0x1000, 0x1000)
    optional += pack("<QII", 0x140000000, 0x1000, 512)
    # Versions of the system, image and subsystem, sizes of the image and of the headers, checksum
    optional += pack("<HHHHHHIIII", 6, 0, 0, 0, 6, 0, 0, 0x2000, 512, 0)
    # Subsystem (console), flags, sizes of the stack and of the heap, empty directories
    optional += pack("<HHQQQQII", 3, 0x100, 1 << 20, 4096, 1 << 20, 4096, 0, 16) + zeros(128)
    location = pack("<IIIIIIHHI", len(code), 0x1000, 512, 512, 0, 0, 0, 0, 0x60000020)
    return align(dos + file + optional + b".text\0\0\0" + location, 512) + align(code, 512)
