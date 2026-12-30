"""Executables, objects and bytecodes."""

import hashlib
import zlib
from pathlib import Path

from containers import CREATOR, DATE, align, guid, pack, zeros
from readers import Reader, command, emulator, every, python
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


@fixture("executable/common_object_file_format_1.coff", opens=disassembled)
def coff_x86_64() -> bytes:
    """An object for x86-64 whose function returns."""
    return coff(0x8664, bytes.fromhex("c3"), 0x60500020)


@fixture("executable/common_object_file_format_2.coff", opens=disassembled)
def coff_arm64() -> bytes:
    """An object for ARM64 whose function returns."""
    return coff(0xAA64, bytes.fromhex("c0035fd6"), 0x60300020)


@fixture(
    "executable/executable_and_linkable_format.elf",
    opens=command("readelf", "--all", "{}", quiet=True),
)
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
    "executable/java_class.class", opens=command("javap", "-verbose", "{}", output="class Fixture")
)
def java_class() -> bytes:
    """An empty class for Java 8."""

    def text(value: str) -> bytes:
        return b"\1" + pack(">H", len(value)) + value.encode()

    constants = b"\7\0\2" + text("Fixture") + b"\7\0\4" + text("java/lang/Object")
    # Flags, this class, parent, then no interface, field, method or attribute
    body = pack(">HHHHHHH", 0x21, 1, 3, 0, 0, 0, 0)
    return pack(">IHHH", 0xCAFEBABE, 0, 52, 5) + constants + body


@fixture("executable/commodore64_program.prg", opens=emulator("vice_x64sc", 2))
def commodore_64_program() -> bytes:
    """A line of BASIC that calls machine code, which writes 42 in memory and returns."""
    # Address of the program, address of the second line, number of the first one
    basic = pack("<HHH", 0x801, 0x80B, 10) + b"\x9e2061\0" + zeros(2)  # 10 SYS2061
    return basic + bytes.fromhex("a92a 8502 60")  # lda #42; sta $02; rts


def dos_program(code: bytes, paragraphs: int) -> bytes:
    """Returns a program for MS-DOS, whose header has the given number of paragraphs of 16 bytes."""
    header = 16 * paragraphs
    size = header + len(code)
    # Bytes in the last page, pages, relocations, paragraphs of the header, least and most memory
    fields = pack("<6H", size % 512, size // 512 + 1, 0, paragraphs, 16, 0xFFFF)
    # Stack, checksum, start of the program, offset of the relocations, overlay
    fields += pack("<7H", 0, 256, 0, 0, 0, header, 0)
    return (b"MZ" + fields).ljust(header, b"\0") + code


@fixture("executable/ms_dos_executable.exe", opens=emulator("dosbox_svn", 0x4F0))
def ms_dos_executable() -> bytes:
    """A program for MS-DOS that writes 42 in the memory reserved for programs and exits."""
    # mov ax, 0x40; mov ds, ax; mov byte [0xf0], 42; mov ax, 0x4c00; int 0x21
    return dos_program(bytes.fromhex("b84000 8ed8 c606f0002a b8004c cd21"), 2)


def with_stub(content: bytes) -> bytes:
    """Returns a program whose content follows a program for MS-DOS that exits with an error."""
    stub = dos_program(bytes.fromhex("b8014c cd21 000000"), 4)  # mov ax, 0x4c01; int 0x21
    return stub[:60] + pack("<I", len(stub)) + stub[64:] + content


def winedump(*texts: str) -> Reader:
    """Returns a reader that describes the tables of a program and looks for each text."""

    def read(path: Path) -> None:
        for text in texts:
            command("winedump", "-x", "{}", output=text)(path)

    return read


def speakeasy(output: str) -> Reader:
    """Returns a reader that runs a program, or a library and its functions, for Windows.

    `output` holds the kind and the name of what runs, then what it returns or its error.
    """
    return python(
        """
import json
from speakeasy import Speakeasy
emulator = Speakeasy()
emulator.run_module(emulator.load_module(path))
for run in json.loads(emulator.get_json_report())["runs"]:
    print(run["type"], run.get("name"), run.get("error", run["return_value"]))
""",
        "speakeasy-emulator",
        output=output,
    )


def portable(
    machine: int, flags: int, system: int, base: int, page: int, code: bytes, exports: bytes = b""
) -> bytes:
    """Returns a program or a library with one section, which starts with its first instruction."""
    wide = base > 0xFFFFFFFF
    size, magic, length = ("Q", 0x20B, 240) if wide else ("I", 0x10B, 224)
    # Machine, sections, date, symbols, size of the optional header, flags
    header = b"PE\0\0" + pack("<HHIIIHH", machine, 1, 0, 0, 0, length, flags)
    # Kind, linker, sizes of the code and data, entry point, start of the code and of the data
    header += pack("<HBBIIIII", magic, 1, 0, 512, 0, 0, page, page) + zeros(0 if wide else 4)
    # Addresses of the image and alignments of its sections, in memory and in the file
    header += pack(f"<{size}II", base, page, 512)
    # Versions of the system, image and subsystem, sizes of the image and of the headers, checksum
    header += pack("<HHHHHHIIII", 6, 0, 0, 0, 6, 0, 0, 2 * page, 512, 0)
    # Subsystem, flags, sizes of the stack and of the heap, then directories: exports, 15 others
    header += pack(f"<HH4{size}II", system, 0x100, 1 << 20, 4096, 1 << 20, 4096, 0, 16)
    header += pack("<II", page + len(code) if exports else 0, len(exports)) + zeros(120)
    # Size and address in memory, size and offset in the file, no relocation, flags
    content = code + exports
    section = pack("<IIIIIIHHI", len(content), page, 512, 512, 0, 0, 0, 0, 0x60000020)
    return align(with_stub(header + b".text\0\0\0" + section), 512) + align(content, 512)


@fixture("executable/portable_executable.exe", opens=speakeasy("module_entry None 0x0\n"))
def portable_executable() -> bytes:
    """A console program for Windows on x86-64 that returns 0."""
    code = bytes.fromhex("31c0 c3")  # xor eax, eax; ret
    return portable(0x8664, 0x22, 3, 0x140000000, 4096, code)


@fixture(
    "executable/dynamic_link_library.dll",
    opens=speakeasy("dll_entry DLL_PROCESS_ATTACH 0x1\nexport DllRegisterServer 0x0\n"),
)
def dynamic_link_library() -> bytes:
    """A library for Windows on x86-64, whose function lets `regsvr32` register it."""
    # Start of the library: mov eax, 1; ret; nop. Function: xor eax, eax; ret; nop
    code = bytes.fromhex("b801000000 c3 6690 31c0 c3 0f1f440000")
    names = 4096 + len(code) + 40 + 10
    # Flags, date, version, name, first number, functions, names, addresses of the three tables
    exports = pack("<IIIIIIIIII", 0, 0, 0, names, 1, 1, 1, names - 10, names - 6, names - 2)
    # Addresses of the function and of its name, number of this name, then both names
    exports += pack("<IIH", 4096 + 8, names + 12, 0) + b"fixture.dll\0DllRegisterServer\0"
    return portable(0x8664, 0x2022, 3, 0x180000000, 4096, code, exports)


@fixture("executable/new_executable.exe", opens=winedump("0: FIXTURE\n", "Length:      00000005\n"))
def new_executable() -> bytes:
    """A program for Windows 3.1 that exits at once."""
    code = bytes.fromhex("b8004c cd21")  # mov ax, 0x4c00; int 0x21
    name = b"\7FIXTURE" + zeros(3)
    # Tables that follow the header: segments, resources (none), names, modules, imports, entries
    segments, names = 64, 80
    entries = names + len(name)
    end = entries + 2
    # Signature, linker, entries and their size, checksum, flags (own data, uses the interface)
    header = b"NE\6\1" + pack("<HHIHH", entries, 2, 0, 0x302, 2)
    # Heap, stack, start in the first segment, stack in the second one, counts and sizes
    header += pack("<HHHHHHHHH", 1024, 8192, 0, 1, 0, 2, 2, 0, 0)
    # Offsets of the tables, no name that stays on the disk, no movable entry, sectors of 16 bytes
    header += pack("<HHHHHIHHH", segments, names, names, entries, entries, 0, 0, 4, 0)
    # System (Windows) and its version
    header += b"\2\0" + zeros(6) + pack("<H", 0x30A)
    start = len(with_stub(header)) + end - 64 + 15 >> 4
    # Sector, size, flags and memory of the segments of code and data
    table = pack("<HHHHHHHH", start, len(code), 0x40, len(code), 0, 0, 0x41, 1)
    return align(with_stub(header + table + name + zeros(2)), 16) + code


def linear(kind: bytes, page_size: int, page: bytes, code: bytes) -> bytes:
    """Returns a program with an object for its code and another one for its stack.

    `page_size` is a field that depends on the kind, as well as the description of the only page.
    """
    name = b"\7FIXTURE" + zeros(3)
    # Tables that follow the header: objects, pages, names and entries, corrections (none)
    pages = 196 + 48
    names = pages + len(page)
    entries = names + len(name)
    corrections = entries + 1
    end = corrections + 8
    # Byte and word orders, level, processor (80386), system (OS/2), version, flags, pages
    header = kind + pack("<HIHHIII", 0, 0, 2, 1, 0, 0x200, 1)
    # Objects and addresses of the start and of the stack, size of the pages
    header += pack("<IIIIII", 1, 0, 2, 8192, 4096, page_size)
    # Sizes and checksums of the corrections and of the tables before them
    header += pack("<IIII", 8, 0, corrections - 196, 0)
    # Offsets and sizes of the tables: objects, pages, repeated pages, resources, names, entries
    header += pack("<IIIIIIII", 196, 2, pages, 0, names, 0, names, entries)
    # Directives, corrections by page and all of them, imported modules and functions, checksums
    header += pack("<IIIIIIII", 0, 0, corrections, end, end, 0, end, 0)
    # Offset of the pages, pages loaded first, other names, object of the data
    header += pack("<IIIIII", 72 + end, 0, 0, 0, 0, 2)
    # Sizes, addresses, flags (readable, then executable or writable, 32 bits), pages, reserved
    objects = pack("<IIIIII", len(code), 0x10000, 0x2005, 1, 1, 0)
    objects += pack("<IIIIII", 8192, 0x20000, 0x2003, 2, 0, 0)
    tables = objects + page + name + b"\0" + zeros(8)
    return with_stub(header.ljust(196, b"\0") + tables + code)


@fixture(
    "executable/linear_executable_1.exe",
    opens=winedump("0: FIXTURE\n", "0001 00010000 00000007 00002005"),
)
def linear_executable_for_dos() -> bytes:
    """A program for the 32-bit extenders of MS-DOS that exits at once."""
    code = bytes.fromhex("b8004c0000 cd21")  # mov eax, 0x4c00; int 0x21
    # Bytes on the last page, then number of the page and its kind
    return linear(b"LE", len(code), pack(">HBB", 0, 1, 0), code)


@fixture("executable/linear_executable_2.exe", opens=command("lx_loader", "{}"))
def linear_executable_for_os_2() -> bytes:
    """A program for OS/2 that returns 0."""
    code = bytes.fromhex("31c0 c3")  # xor eax, eax; ret
    # Alignment of the pages, as a power of two, then offset of the page, its size and its kind
    return linear(b"LX", 0, pack("<IHH", 0, len(code), 0), code)


def dalvik() -> bytes:
    """Returns a class for Android with a function that returns."""
    # Registers, arguments, calls, handlers, debugging, number of instructions: return-void
    data = pack("<HHHHIIH", 0, 0, 0, 0, 0, 1, 14)
    names = b""
    for text in b"LFixture;", b"Ljava/lang/Object;", b"V", b"main":
        names += pack("<I", 192 + len(data))
        data += bytes([len(text)]) + text + b"\0"
    members = 192 + len(data)
    # No field, one function of the class: number, flags (public, static), offset of its code (192)
    data = align(data + bytes([0, 0, 1, 0, 0, 9, 0xC0, 1]), 4)
    end = 192 + len(data)
    # Types by their names, prototype (name, result), function (class, prototype, name)
    tables = names + pack("<III", 0, 1, 2) + pack("<III", 2, 2, 0) + pack("<HHI", 0, 0, 3)
    # Class, flags (public), parent, interfaces, source (none), annotations, members, values
    tables += pack("<IIIIIIII", 0, 1, 1, 0, 0xFFFFFFFF, 0, members, 0)
    # Numbers and offsets of the strings, types, prototypes, fields, functions and classes
    places = {1: (4, 112), 2: (3, 128), 3: (1, 140), 4: (0, 0), 5: (1, 152), 6: (1, 160)}
    # Map of the file, with its header, the code, the strings, the members and the map itself
    others = {0x2001: (1, 192), 0x2002: (4, 210), 0x2000: (1, members), 0x1000: (1, end)}
    entries = [
        pack("<HHII", kind, 0, *place)
        for kind, place in ({0: (1, 0)} | places | others).items()
        if place[0]
    ]
    data += pack("<I", len(entries)) + b"".join(entries)
    # Size of the file and of the header, byte order, no link, offset of the map
    header = pack("<IIIIII", 192 + len(data), 112, 0x12345678, 0, 0, end)
    header += b"".join(pack("<II", *place) for place in places.values())
    content = header + pack("<II", len(data), 192) + tables + data
    signed = hashlib.sha1(content).digest() + content
    return b"dex\n035\0" + pack("<I", zlib.adler32(signed)) + signed


def androguard(package: str, kind: str) -> Reader:
    """Returns a reader that disassembles a class for Android with a version of androguard."""
    return python(
        f"from androguard.core.{kind} as Content\n"
        "for item in Content(open(path, 'rb').read()).get_classes():\n"
        "    for method in item.get_methods():\n"
        "        code = method.get_code().get_bc()\n"
        "        print(*[instruction.get_name() for instruction in code.get_instructions()])",
        package,
        output="return-void\n",
    )


@fixture("executable/dalvik_executable.dex", opens=androguard("androguard", "dex import DEX"))
def dalvik_executable() -> bytes:
    """A class with a function that returns."""
    return dalvik()


# The version 4 of androguard does not open these files any more
@fixture(
    "executable/optimized_dalvik_executable.dey",
    opens=androguard("androguard<4", "bytecodes.dvm import DalvikOdexVMFormat"),
)
def optimized_dalvik_executable() -> bytes:
    """The same class, with the tables that Android 4 added when it installed a program."""
    original = dalvik()
    content = align(original, 8)
    # Date and checksum of the original, version of the virtual machine, no other library
    libraries = pack("<IIII", DATE, zlib.crc32(original), 27, 0)
    name, value = b"LFixture;", 1
    for byte in name:
        value = (value * 31 + byte) & 0xFFFFFFFF
    # Hash of the class, offsets of its name and of its definition
    place = pack("<III", value, original.index(name), 160)
    # Table that finds a class by its hash: sizes, places, then the class at one of them
    tables = b"PKLC" + pack("<III", 32, 32, 2) + (place.rjust(24, b"\0") if value % 2 else place)
    tables = tables.ljust(40, b"\0") + b"DNEA" + zeros(4)
    # Offsets and sizes of the class, of the libraries and of the tables, flags, checksum
    end = 40 + len(content)
    header = b"dey\n036\0" + pack("<IIII", 40, len(original), end, len(libraries))
    header += pack("<III", end + len(libraries), len(tables), 0)
    return header + pack("<I", zlib.adler32(libraries + tables)) + content + libraries + tables


def bits(value: int, width: int) -> str:
    """Returns the bits of a field of LLVM, which starts with the least significant one."""
    return f"{value:0{width}b}"[::-1]


def groups(value: int, width: int) -> str:
    """Returns a field made of groups of bits, whose last bit tells that another group follows."""
    more = 1 << width - 1
    if value < more:
        return bits(value, width)
    return bits(value % more + more, width) + groups(value // more, width)


def record(width: int, code: int, *values: int) -> str:
    """Returns a record, in a block whose abbreviations have the given width."""
    return bits(3, width) + "".join(groups(value, 6) for value in (code, len(values), *values))


def aligned(stream: str) -> str:
    """Returns a stream in which each `|` is replaced with what completes 32 bits."""
    result, *parts = stream.split("|")
    for part in parts:
        result = result.ljust(len(result) + -len(result) % 32, "0") + part
    return result


def block(outer: int, kind: int, width: int, *content: str) -> str:
    """Returns a block, whose abbreviations and those around it have the given widths."""
    data = aligned("".join(content) + bits(0, width) + "|")
    start = bits(1, outer) + groups(kind, 8) + groups(width, 4) + "|"
    return start + bits(len(data) // 32, 32) + data


@fixture("executable/llvm_bitcode.bc", opens=command("lli", "{}", quiet=True))
def llvm_bitcode() -> bytes:
    """A program that returns 0."""
    # Program that wrote the file, epoch
    identification = block(2, 13, 5, record(5, 1, *CREATOR.encode()), record(5, 2, 0))
    # Number of types, integer of 32 bits, function that returns it
    types = block(3, 17, 4, record(4, 1, 2), record(4, 7, 32), record(4, 21, 0, 0))
    # Name in the table of strings, type, then calling convention, definition, linkage and so on
    function = record(3, 8, 0, 4, 1, *[0] * 9)
    # Type of the constants, zero
    constants = block(4, 11, 4, record(4, 1, 0), record(4, 2))
    # Number of blocks of instructions, then the return of the last value
    body = block(3, 12, 4, record(4, 1, 1), constants, record(4, 10, 1))
    module = block(2, 8, 3, record(3, 1, 2), types, function, body)
    # Abbreviation of two fields, the code 1 and raw bytes, then the names with it
    abbreviation = bits(2, 3) + groups(2, 5) + "1" + groups(1, 8) + "0" + bits(5, 3)
    names = "".join(bits(byte, 8) for byte in b"main")
    strings = block(2, 23, 3, abbreviation, bits(4, 3) + groups(4, 6) + "|" + names + "|")
    stream = aligned(identification + module + strings)
    return b"BC\xc0\xde" + int(stream[::-1], 2).to_bytes(len(stream) // 8, "little")


@fixture("executable/lua_bytecode.luac", opens=command("lua", "{}", quiet=True))
def lua_bytecode() -> bytes:
    """A program for Lua 5.5 that returns."""
    # Signature, version, format, then a text that conversions damage
    header = b"\x1bLua\x55\0\x19\x93\r\n\x1a\n"
    # Sizes and samples: integer of C, instruction, integer and number of Lua
    header += b"\4" + pack("<i", -0x5678) + b"\4" + pack("<I", 0x12345678)
    header += b"\x08" + pack("<q", -0x5678) + b"\x08" + pack("<d", -370.5)
    # External variables, first and last lines, parameters, flags (variable), registers
    function = bytes([1, 0, 0, 0, 1, 2])
    # Instructions: VARARGPREP 0, RETURN 0 1 1
    code = align(header + function + b"\2", 4) + pack("<II", 83, 70 | 1 << 16 | 1 << 24)
    # Constants, external variable (global ones), functions, source, lines, variables, names
    return code + b"\0" + bytes([1, 1, 0, 0]) + b"\0" + zeros(2) + zeros(4)


NODE = (
    "WebAssembly.instantiate(fs.readFileSync(process.argv[1])).then(m => m.instance.exports.main())"
)


@fixture("executable/webassembly_binary.wasm", opens=command("node", "-e", NODE, "{}", quiet=True))
def webassembly() -> bytes:
    """A module with a function that returns."""

    def section(kind: int, data: bytes) -> bytes:
        return bytes([kind, len(data)]) + data

    # Type without argument or result, function of this type, its name, its instructions (end)
    sections = section(1, b"\1\x60\0\0") + section(3, b"\1\0")
    sections += section(7, b"\1\4main\0\0") + section(10, b"\1\2\0\x0b")
    return b"\0asm" + pack("<I", 1) + sections


# Processors of macOS, each with its model (any)
INTEL, ARM = (0x1000007, 3), (0x100000C, 0)


def mach(processor: tuple[int, int], kind: int, flags: int, *commands: bytes) -> bytes:
    """Returns the start of a program or of an object of 64 bits for macOS."""
    # Signature, processor and its model, kind, number and size of the commands, flags, reserved
    sizes = len(commands), sum(map(len, commands))
    return pack("<8I", 0xFEEDFACF, *processor, kind, *sizes, flags, 0) + b"".join(commands)


def mach_segment(name: bytes, memory: list[int], file: list[int], *sections: bytes) -> bytes:
    """Returns the command that loads a part of the file at an address, both with their size."""
    protection = 5 if sections else 0
    # Command and its size, name, address and size, offset and size
    segment = pack("<II", 0x19, 72 + 80 * len(sections)) + name.ljust(16, b"\0")
    segment += pack("<QQQQ", *memory, *file)
    # Protections (readable and executable), sections, flags
    return segment + pack("<IIII", protection, protection, len(sections), 0) + b"".join(sections)


def mach_section(address: int, size: int, offset: int) -> bytes:
    """Returns the description of the section of the code."""
    # Address, size, offset, alignment, no correction, flags (instructions), reserved
    location = pack("<QQIIIIIIII", address, size, offset, 2, 0, 0, 0x80000400, 0, 0, 0)
    return b"__text".ljust(16, b"\0") + b"__TEXT".ljust(16, b"\0") + location


@fixture(
    "executable/mach_o_1.mach",
    opens=command("llvm-objdump", "--macho", "--disassemble", "{}", output="syscall", quiet=True),
)
def mach_o() -> bytes:
    """A program for macOS on x86-64 that exits at once. The system refuses less than 4 KB."""
    code = bytes.fromhex("b801000002 31ff 0f05")  # mov eax, 0x2000001; xor edi, edi; syscall
    base, offset = 1 << 32, 32 + 72 + 152 + 184
    text = mach_section(base + offset, len(code), offset)
    # Command, its size, kind and size of the registers, which are null but the program counter
    thread = pack("<IIII", 5, 184, 4, 42) + zeros(128) + pack("<Q", base + offset) + zeros(32)
    commands = [
        mach_segment(b"__PAGEZERO", [0, base], [0, 0]),
        mach_segment(b"__TEXT", [base, 4096], [0, 4096], text),
        thread,
    ]
    return align(mach(INTEL, 2, 1, *commands) + code, 4096)


@fixture(
    "executable/mach_o_2.mach",
    opens=command(
        *("llvm-objdump", "--macho", "--arch=all", "--disassemble", "{}"),
        output="arm64",
        quiet=True,
    ),
)
def mach_o_universal() -> bytes:
    """An object for macOS on x86-64 and ARM64 whose function returns."""
    contents = b""
    # Signature, number of processors
    header = pack(">II", 0xCAFEBABE, 2)
    for processor, code in (INTEL, "c3"), (ARM, "c0035fd6"):  # ret
        instructions = bytes.fromhex(code)
        offset, size = 32 + 152 + 24, len(instructions)
        segment = mach_segment(b"", [0, size], [offset, size], mach_section(0, size, offset))
        # Command, its size, symbols: offset and number, names: offset and size
        end = offset + len(align(instructions, 8))
        symbols = pack("<IIIIII", 2, 24, end, 1, end + 16, 8)
        content = mach(processor, 1, 0, segment, symbols) + align(instructions, 8)
        # Name, kind (defined, external), section, description, address
        content += pack("<IBBHQ", 1, 15, 1, 0, 0) + b"\0_main\0\0"
        # Processor and its model, offset, size, alignment as a power of two
        header += pack(">IIIII", *processor, 48 + len(contents), len(content), 3)
        contents += content
    return header + contents


@fixture(
    "executable/nintendo_switch_executable.nso",
    opens=command("nstool", "-t", "nso", "--verify", "{}"),
)
def nintendo_switch_executable() -> bytes:
    """A program for the Nintendo Switch that exits at once."""
    # b 8; offset of what follows the program; svc #7, which ends the program
    code = pack("<III", 0x14000002, 0x1000, 0xD40000E1)
    # Signature, then offsets of the links, of the empty memory, of the errors and of the module
    module = b"MOD0" + pack("<IIIIII", 0x1000, 0x1010, 0x10E0, 0, 0, 0x1010)
    segments = [code, module, zeros(16)]
    # Signature, version, reserved, flags (the hashes of the three segments must be verified)
    header = b"NSO0" + pack("<III", 0, 0, 0x38)
    offset = 257
    # Offset, address and size of each segment, then offset and size of the name, empty memory
    for index, (segment, extra) in enumerate(zip(segments, (256, 1, 208), strict=True)):
        header += pack("<IIII", offset, index << 12, len(segment), extra)
        offset += len(segment)
    # Identifier, stored sizes, reserved, positions of the interfaces and of the symbols (none)
    header += zeros(32) + pack("<III", *map(len, segments)) + zeros(28) + zeros(24)
    header += b"".join(hashlib.sha256(segment).digest() for segment in segments)
    return header + b"\0" + b"".join(segments)


@fixture(
    "executable/program_database_1.pdb",
    opens=command("llvm-pdbutil", "dump", "--summary", "--types", "{}", output="`Fixture`"),
)
def program_database() -> bytes:
    """The debug information of Visual C++ for a program that uses a structure."""
    identifier = guid("00000000-0000-0000-0000-000000000001")
    # Version, date, age, identifier
    information = pack("<III", 20000404, DATE, 1) + identifier
    # Names of the streams (none): size, then number of entries, capacity, two sets of bits
    information += pack("<IIIII", 0, 0, 1, 0, 0)
    # Kind, number of members, options (declaration), their list, base, methods, size, name
    structure = pack("<HHHIIIH", 0x1505, 0, 0x80, 0, 0, 0, 0) + b"Fixture\0\xf2\xf1"
    # Version, size of this header, first number, last number, size of the types
    types = pack("<IIIII", 20040203, 56, 0x1000, 0x1001, len(structure) + 2)
    # Streams of the hashes (none), size of a hash, number of groups, parts of the hashes
    types += pack("<HHII", 0xFFFF, 0xFFFF, 4, 0x3FFFF) + zeros(24)
    types += pack("<H", len(structure)) + structure
    # Signature, version, age, then streams of the symbols (none) and versions of the linker
    modules = pack("<iIIHHHHHH", -1, 19990903, 1, 0xFFFF, 0x8E00, 0xFFFF, 0, 0xFFFF, 0)
    # Sizes of the lists (none), flags, processor (x86-64), reserved
    modules += zeros(32) + pack("<HHI", 0, 0x8664, 0)
    streams = (b"", information, types, modules)
    # Number of streams, size and block of each one
    directory = pack("<I4I", len(streams), *map(len, streams)) + pack("<III", 5, 6, 7)
    blocks = (
        # Signature, size of a block, map of the free blocks, number of blocks
        b"Microsoft C/C++ MSF 7.00\r\n\x1aDS\0\0\0"
        + pack("<III", 512, 1, 8)
        # Size of the directory, reserved, block that gives its place
        + pack("<III", len(directory), 0, 3),
        # The first eight blocks are used
        b"\0".ljust(512, b"\xff"),
        b"\0".ljust(512, b"\xff"),
        pack("<I", 4),
        directory,
        *streams[1:],
    )
    return b"".join(align(block, 512) for block in blocks)


@fixture(
    "executable/program_database_2.pdb",
    opens=every(
        python(
            "from symbolic.debuginfo import Archive; [file] = Archive.open(path).iter_objects();"
            " print(file.file_format, file.debug_id)",
            "symbolic",
            output="portablepdb 00000000-0000-0000-0000-000000000001-",
        ),
        command(
            *("pwsh", "-NoProfile", "-Command"),
            "$file = [IO.File]::OpenRead('{}');"
            " $file = [Reflection.Metadata.MetadataReaderProvider]::FromPortablePdbStream($file);"
            " $reader = $file.GetMetadataReader(); $method = @($reader.MethodDebugInformation)[0];"
            " $line = @($reader.GetMethodDebugInformation($method).GetSequencePoints())[0];"
            " $reader.GetString($reader.GetDocument($line.Document).Name) + ':' + $line.StartLine",
            output="fixture.cs:1\n",
        ),
    ),
)
def program_database_portable() -> bytes:
    """The debug information of .NET for a method whose code comes from one line."""
    # Identifier, method that starts the program, set of the other tables (methods), their rows
    identity = guid("00000000-0000-0000-0000-000000000001") + pack("<I", DATE)
    identity += pack("<IQI", 0x06000001, 1 << 6, 1)
    # Reserved, version, size of the references, reserved, sets of tables: present, sorted
    tables = pack("<IBBBBQQ", 0, 2, 0, 0, 1, 1 << 0x30 | 1 << 0x31, 0)
    # Rows of each table, then source: name, kind of hash, hash (none), language
    tables += pack("<IIHHHH", 1, 1, 12, 0, 0, 1)
    # Method: source, lines
    tables += pack("<HH", 1, 15)
    # Visual C#
    languages = guid("3f5162f8-07c6-11d3-9053-00c04fa302a1")
    # Part of the name, name without separator, line: variables, offset, size, line, column
    values = b"\0" + b"\x0afixture.cs" + b"\2\0\1" + b"\6\0\0\0\1\1\1"
    streams = {b"#Pdb": identity, b"#~": tables, b"#GUID": languages, b"#Blob": align(values, 4)}
    # Signature, version, reserved, size and text of the version, flags, number of streams
    header = b"BSJB" + pack("<HHII12sHH", 1, 1, 0, 12, b"PDB v1.0", 0, len(streams))
    offset = len(header) + sum(8 + len(align(name + b"\0", 4)) for name in streams)
    for name, stream in streams.items():
        # Offset, size, name
        header += pack("<II", offset, len(stream)) + align(name + b"\0", 4)
        offset += len(stream)
    return header + b"".join(streams.values())


@fixture("executable/hermes_bytecode.hbc", opens=command("hermes", "-b", "{}", output="Hello"))
def hermes_bytecode() -> bytes:
    """A program for version 96 of the virtual machine that prints `Hello`."""
    strings = b"Hello" + b"global" + b"print"
    # GetGlobalObject 0; TryGetById 1, 0, 0, "print"; LoadConstString 2, "Hello"
    code = bytes.fromhex("3000 390100000200 73020000")
    # LoadConstUndefined 0; Call2 0, 1, 0, 2; Ret 0
    code += bytes.fromhex("7600 5300010002 5c00")
    start = 168 + len(strings)
    end = start + len(code) + 3 & ~3
    # Signature, version, hash of the source
    header = pack("<QI", 0x1F1903C103BC1FC6, 96) + hashlib.sha1(b'print("Hello")').digest()
    # Size, first function, functions, runs of strings, names, strings, long strings, their size
    header += pack("<IIIIIIII", end + 48, 0, 1, 2, 1, 3, 0, len(strings))
    # Integers, expressions, arrays, objects, segment, modules, sources (none), debug information
    header += zeros(40) + pack("<I", end) + zeros(20)
    # Offset and parameters, size and name, offset of the information and registers, options
    header += pack("<IIII", start | 1 << 25, len(code) | 1 << 15, end | 11 << 25, 2 << 24)
    # Two strings, then a name and its hash
    header += pack("<III", 2, 1 << 31 | 1, 0xA689F65B)
    # Offset and length of each string
    header += pack("<III", 0 << 1 | 5 << 24, 5 << 1 | 6 << 24, 11 << 1 | 5 << 24)
    # The debug information is empty
    content = align(header + strings + code, 4) + zeros(28)
    return content + hashlib.sha1(content).digest()


@fixture(
    "executable/python_bytecode.pyc",
    opens=command(
        *("uv", "run", "--quiet", "--no-project", "--python", "3.14", "python", "-c"),
        "from importlib.machinery import SourcelessFileLoader as Loader;"
        " exec(Loader('fixture', '{}').get_code('fixture'))",
        output="Hello",
    ),
)
def python_bytecode() -> bytes:
    """A module for Python 3.14 that prints `Hello`."""

    def data(content: bytes) -> bytes:
        # Kind, length, content
        return b"s" + pack("<I", len(content)) + content

    def text(content: bytes) -> bytes:
        # Kind, length, content
        return b"z" + pack("<B", len(content)) + content

    def group(*values: bytes) -> bytes:
        # Kind, number of values, values
        return b")" + pack("<B", len(values)) + b"".join(values)

    # RESUME 0; LOAD_NAME print; PUSH_NULL; LOAD_CONST "Hello"
    instructions = bytes.fromhex("8000 5d00 2100 5200")
    # CALL 1, with room for its cache; POP_TOP; LOAD_CONST None; RETURN_VALUE
    instructions += bytes.fromhex("3401 000000000000 1f00 5201 2300")
    return (
        # Signature, flags, date and size of the source
        pack("<H2sIII", 3627, b"\r\n", 0, DATE, len('print("Hello")\n'))
        # Kind, which others may refer to, arguments (none), size of the stack, flags
        + pack("<BIIIII", ord("c") | 0x80, 0, 0, 0, 3, 0)
        + data(instructions)
        # Constants, names, local variables and their kinds
        + group(text(b"Hello"), b"N")
        + group(text(b"print"))
        + group()
        + data(b"")
        # File, name, full name, first line
        + text(b"fixture.py")
        + text(b"<module>") * 2
        + pack("<I", 1)
        # Lines: 8 words then 3 ones on the first line; exceptions
        + data(bytes.fromhex("ef00 ea00"))
        + data(b"")
    )


@fixture(
    "executable/nintendo_relocatable_object.nro",
    opens=every(
        command(
            "nstool",
            *("-t", "nro", "{}"),
            output="     .text:\n      Offset:     0x0\n      Size:       0x1000\n"
            "    .ro:\n      Offset:     0x1000\n      Size:       0x1000\n"
            "    .data:\n      Offset:     0x2000\n      Size:       0x1000\n",
        ),
        python(
            "from unicorn import Uc, arm64_const as arm; program = open(path, 'rb').read();"
            " cpu = Uc(2, 0); cpu.mem_map(0, len(program)); cpu.mem_write(0, program);"
            " cpu.reg_write(arm.UC_ARM64_REG_X0, 1); cpu.reg_write(arm.UC_ARM64_REG_LR, 64);"
            " cpu.emu_start(0, 64); print('result:', cpu.reg_read(arm.UC_ARM64_REG_X0))",
            "unicorn",
            output="result: 0\n",
        ),
    ),
)
def nintendo_relocatable_object() -> bytes:
    """A homebrew program for the Nintendo Switch that ends at once.

    Its code, its constants and its data must each fill a page of 4 KB.
    """
    page = 4096
    # b 128, which skips the header; offset of the module, reserved
    header = pack("<IIII", 0x14000020, page, 0, 0)
    # Signature, version, size of the file, flags
    header += b"NRO0" + pack("<III", 0, 3 * page, 0)
    # Offset and size of the code, of the constants and of the data, empty memory, reserved
    header += pack("<IIIIIIII", 0, page, page, page, 2 * page, page, 0, 0)
    # Identifier, handle, reserved, then positions of the interfaces and of the symbols (none)
    header += zeros(32) + zeros(8) + zeros(24)
    # ldr w0, the first word of the data (8,064 bytes further); ret
    code = pack("<II", 0x18000000 | 8064 // 4 << 5, 0xD65F03C0)
    # Signature, then offsets of the links, of the empty memory, of the errors and of the module
    module = b"MOD0" + pack("<IIIIII", page, 2 * page, 2 * page, 0, 0, 2 * page)
    return align(header + code, page) + align(module, page) + zeros(page)


@fixture("executable/xbox_executable.xbe", incomplete="the signature of Microsoft")
def xbox_executable() -> bytes:
    """A program for the Xbox that quits. The section starts after the 4 KB of the headers."""
    base, page = 0x10000, 4096
    start = base + page
    # push 2; call [HalReturnToFirmware]; then the number of this function of the system, end
    code = b"\x6a\2\xff\x15" + pack("<III", start + 8, 0x80000031, 0)
    # The header has 376 bytes, then the certificate 464, the only section 56 and its counters 4
    certificate, section, counters = base + 376, base + 840, base + 896
    name = counters + 4
    path = name + len(".text\0")
    names = b".text\0fixture.exe\0" + "fixture.exe\0".encode("utf-16-le")
    # Logo of 100 by 17 pixels in two runs: kind, number of pixels, color (black)
    logo = pack("<HH", 2 | 1023 << 2, 2 | 677 << 2)
    size = counters + 4 + len(names + logo) - base
    # Address and size of the headers, of the image and of this header, date
    header = pack("<IIIII", base, size, page + len(code), 376, DATE)
    # Certificate, sections, options, start of the program (hidden by a key), data of the threads
    header += pack("<IIIIII", certificate, 1, section, 0, start ^ 0xA8FC57AB, 0)
    # Stack, heap, then address, size, checksum and date of the original program
    header += pack("<IIIIIII", 65536, 1 << 20, page, base, page + len(code), 0, DATE)
    # Path, name, wide name, functions of the system (hidden by a key), no other one or library
    header += pack("<IIII", path, path, path + 12, start + 8 ^ 0x5B6D40B6) + zeros(20)
    header += pack("<II", counters + 4 + len(names), len(logo))
    # Size, date, game, title, no other game
    header += pack("<III", 464, DATE, 0) + "Fixture".encode("utf-16-le").ljust(80 + 64, b"\0")
    # Allowed media, regions (all), ratings, number of the disk, version, keys
    header += pack("<IIIII", 0xFF, 7, 0xFFFFFFFF, 0, 1) + zeros(288)
    # Flags (loaded, executable), address and size, offset and size, name, counters, hash
    header += pack("<IIIII", 6, start, len(code), page, len(code))
    header += pack("<IIII", name, 0, counters, counters + 2)
    header += hashlib.sha1(pack("<I", len(code)) + code).digest() + zeros(4) + names + logo
    return align(b"XBEH" + zeros(256) + header, page) + code


@fixture("executable/xbox360_executable.xex", incomplete="the signature of Microsoft")
def xbox_360_executable() -> bytes:
    """A program for the Xbox 360 that returns 0. It starts after the 4 KB of the headers."""
    base, page = 0x82000000, 65536
    # A program for Windows on PowerPC, whose header and section are on two pages
    program = portable(0x1F2, 0x102, 14, base, page, pack(">II", 0x38600000, 0x4E800020))
    pages = [program[:512], program[512:]]
    # Number of pages, kind (data then instructions, read only), hash of the next page
    descriptors, following = b"", zeros(20)
    for content, kind in zip(reversed(pages), (0x11, 0x13), strict=True):
        descriptor = pack(">I", kind) + following
        descriptors = descriptor + descriptors
        following = hashlib.sha1(content.ljust(page, b"\0") + descriptor).digest()
    # Size of what describes the pages, no encryption, no compression, stored and empty bytes
    layout = pack(">IHH", 24, 0, 1) + pack(">II", 512, page - 512) * 2
    security, details = 48, 488
    # Signature, kind (game), offset of the program, reserved, offset of the security, entries
    header = b"XEX2" + pack(">IIIII", 1, 4096, 0, security, 3)
    # Entries: description of the pages, start of the program, address of the image
    header += pack(">IIIIII", 0x3FF, details, 0x10100, base + page, 0x10201, base)
    # Size of the security with its pages, size of the image
    header += pack(">II", 388 + len(descriptors), 2 * page)
    # Allowed media, number of pages and their description
    end = pack(">II", 0xFFFFFFFF, len(pages)) + descriptors + zeros(4) + layout
    end = end.ljust(4096 - security - 380, b"\0")
    # Signature, size, flags (all regions), address, hash, no imported or exported function
    signed = zeros(256) + pack(">III", 372, 0x20000000, base) + following + zeros(60)
    # Hash of the headers without this part, regions
    signed += hashlib.sha1(end + header).digest() + pack(">I", 0xFFFFFFFF)
    return header + signed + end + program
