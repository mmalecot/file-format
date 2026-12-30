"""Cartridges of consoles and computers, whose programs write 42 in memory and then loop."""

import hashlib
import struct
from functools import partial

from containers import pack, reflected_crc, zeros
from readers import emulator, python
from registry import fixture

# Logo of Nintendo, which the Game Boy looks for before it starts a cartridge.
GAME_BOY_LOGO = bytes.fromhex(
    "ceed6666cc0d000b03730083000c000d0008111f8889000edccc6ee6ddddd999bbbb67636e0eecccdddc999f"
    "bbb9333e"
)

# The same one for the Game Boy Advance and the Nintendo DS, compressed.
LOGO = bytes.fromhex(
    "24ffae51699aa2213d84820a84e409ad11248b98c0817f21a352be199309ce2010464a4af82731ec58c7e833"
    "82e3cebf85f4df94ce4b09c194568ac01372a7fc9f844d73a3ca9a615897a327fc039876231dc7610304ae56"
    "bf38840040a70efdff52fe036f9530f197fbc08560d68025a963be03014e38e2f9a234ffbb3e0344780090cb"
    "88113a9465c07c6387f03cafd625e48b380aac7221d4f807"
)


@fixture("rom/atari7800_rom.a78", opens=emulator("prosystem", 0x2000))
def atari_7800() -> bytes:
    """A cartridge of 4 KB, the smallest one, for Europe, where consoles ask for no signature."""
    # Version, signature, title, size, then type of the cartridge, controllers, television (PAL)
    header = b"\3" + b"ATARI7800".ljust(16, b"\0") + b"Fixture".ljust(32, b"\0")
    header += pack(">IHBBB", 4096, 0, 1, 1, 1)
    program = bytes.fromhex("a92a 8d0020 4c05f0")  # lda #42; sta $2000; jmp $f005
    # Region, start of the signed area, then vectors, among which the reset
    vectors = b"\xff\xf7" + pack("<HHH", 0xF000, 0xF000, 0xF000)
    header = header.ljust(100, b"\0") + b"ACTUAL CART DATA STARTS HERE"
    return header + program.ljust(4096 - len(vectors), b"\xff") + vectors


@fixture("rom/commodore64_cartridge.crt", opens=emulator("vice_x64sc", 2))
def commodore_64() -> bytes:
    """A cartridge of 8 KB, the size of the memory that a generic one replaces."""
    # Size of the header, version, type (generic), state of the lines EXROM and GAME
    header = b"C64 CARTRIDGE   " + pack(">IHHBB", 64, 0x100, 0, 0, 1) + zeros(6)
    # Cold and warm starts, signature, then lda #42; sta $02; jmp $800d
    program = pack("<HH", 0x8009, 0x8009) + b"\xc3\xc2\xcd80" + bytes.fromhex("a92a 8502 4c0d80")
    # Size with this header, type (ROM), bank, address and size of the memory
    chip = b"CHIP" + pack(">IHHHH", 8208, 0, 0, 0x8000, 8192)
    return header + b"FIXTURE".ljust(32, b"\0") + chip + program.ljust(8192, b"\0")


def game_boy_cartridge(color: int) -> bytes:
    """Returns a cartridge of 32 KB, the smallest one, with the flag of the Game Boy Color."""
    # Title, flag, licensee, then no other function, chip or memory, sold outside Japan, version
    header = b"FIXTURE".ljust(15, b"\0") + bytes([color]) + b"00" + bytes([0, 0, 0, 0, 1, 0x33, 0])
    header += bytes([-sum(header) - len(header) & 0xFF])
    # nop; jp $0150
    start = zeros(256) + bytes.fromhex("00 c35001") + GAME_BOY_LOGO + header
    program = bytes.fromhex("3e2a ea00c0 18fe")  # ld a, 42; ld [$c000], a; jr @
    checksum = pack(">H", sum(start + program) & 0xFFFF)
    return (start + checksum + program).ljust(32768, b"\0")


# Refuses a wrong header or size too.
pyboy = python(
    "from pyboy import PyBoy; console = PyBoy(path, window='null'); console.tick(300);"
    "print(console.cartridge_title, console.memory[0xC000])",
    "pyboy",
    output="FIXTURE 42\n",
)


@fixture("rom/game_boy_rom.gb", opens=pyboy)
def game_boy() -> bytes:
    """A cartridge for every Game Boy."""
    return game_boy_cartridge(0)


@fixture("rom/game_boy_color_rom.gbc", opens=pyboy)
def game_boy_color() -> bytes:
    """A cartridge for the Game Boy Color only."""
    return game_boy_cartridge(0xC0)


@fixture("rom/nintendo_entertainment_system_rom.nes", opens=emulator("fceumm"))
def nintendo_entertainment_system() -> bytes:
    """A cartridge with one bank of program, whose size is 16 KB."""
    program = bytes.fromhex("a92a 8500 4c04c0")  # lda #42; sta 0; jmp $c004
    # Banks of the program and of the pictures, mapper and mirroring, then vectors
    header = b"NES\x1a" + bytes([1, 0]) + zeros(10)
    return header + program.ljust(0x3FFA, b"\0") + pack("<HHH", 0xC000, 0xC000, 0xC000)


def super_nintendo(bank: int, mapping: int) -> bytes:
    """Returns a cartridge with one bank, whose size in KB depends on its mapping."""
    program = bytes.fromhex("a92a 8500 80fe")  # lda #42; sta 0; bra *
    # Title, mapping, no other chip, size as a power of two, no memory, North America, licensee,
    # version
    header = b"FIXTURE".ljust(21) + bytes([mapping, 0, bank.bit_length() - 1, 0, 1, 0, 0])
    # The console starts in the last 32 KB of the bank, which end with the vectors
    data = zeros((bank - 32) * 1024) + program.ljust(0x7FC0, b"\0") + header
    vectors = pack("<H", 0x8000) * 16
    # The checksum counts itself and its complement, whose bytes always have the same sum
    checksum = sum(data + vectors) + 2 * 0xFF & 0xFFFF
    return data + pack("<HH", checksum ^ 0xFFFF, checksum) + vectors


@fixture("rom/super_nintendo_entertainment_system_rom_1.sfc", opens=emulator("snes9x"))
def super_nintendo_lorom() -> bytes:
    """A cartridge of 32 KB, which is the size of the banks in the mapping named LoROM."""
    return super_nintendo(32, 0x20)


@fixture("rom/super_nintendo_entertainment_system_rom_2.sfc", opens=emulator("snes9x"))
def super_nintendo_hirom() -> bytes:
    """A cartridge of 64 KB, which is the size of the banks in the mapping named HiROM."""
    return super_nintendo(64, 0x21)


# mov r0, #0x2000000; mov r1, #42; strb r1, [r0]; b .
ARM_PROGRAM = pack("<IIII", 0xE3A00402, 0xE3A0102A, 0xE5C01000, 0xEAFFFFFE)


@fixture("rom/game_boy_advance_rom.gba", opens=emulator("mgba"))
def game_boy_advance() -> bytes:
    """A cartridge without any data."""
    # Title, game, licensee, constant, unit, device, reserved, version
    header = b"FIXTURE".ljust(12, b"\0") + b"AFXE" + b"00" + b"\x96" + zeros(10)
    checksum = bytes([-sum(header) - 0x19 & 0xFF])
    # b 0xc0
    return pack("<I", 0xEA00002E) + LOGO + header + checksum + zeros(2) + ARM_PROGRAM


def sega_8_bits(region: int) -> bytes:
    """Returns a cartridge of 32 KB, as all the known ones have their header at this place."""
    program = bytes.fromhex("3e2a 3200c0 18fe")  # ld a, 42; ld ($c000), a; jr $
    program = program.ljust(0x7FF0, b"\0")
    # Signature, reserved, checksum, product and version, region and size (32 KB)
    header = b"TMR SEGA" + pack("<HH", 0, sum(program) & 0xFFFF) + zeros(3)
    return program + header + bytes([region << 4 | 0xC])


@fixture("rom/game_gear_rom.gg", opens=emulator("genesis_plus_gx"))
def game_gear() -> bytes:
    """A cartridge for all the regions."""
    return sega_8_bits(7)


@fixture("rom/sega_master_system_rom.sms", opens=emulator("genesis_plus_gx"))
def master_system() -> bytes:
    """A cartridge for all the regions but Japan."""
    return sega_8_bits(4)


def mega_drive(name: bytes) -> bytes:
    """Returns a cartridge for all the regions, without any data, with the name of the console."""
    program = bytes.fromhex("33fc002a00ff0000 60fe")  # move.w #42, $ff0000; bra.s *
    # Stack, then start of the program and of what handles the exceptions
    vectors = pack(">64I", 0x1000000, *[0x200] * 63)
    header = name.ljust(16) + b"(C)XXXX 2026.JAN" + b"FIXTURE".ljust(48) * 2 + b"GM 00000000-00"
    header += pack(">H", sum(struct.unpack(f">{len(program) // 2}H", program)) & 0xFFFF)
    # Controllers, addresses of the cartridge and of the memory, no other device, regions
    header += b"J".ljust(16) + pack(">IIII", 0, 511 + len(program), 0xFF0000, 0xFFFFFF)
    return vectors + header + b" " * 64 + b"JUE".ljust(16) + program


@fixture("rom/mega_drive_rom_1.md", opens=emulator("genesis_plus_gx"))
def mega_drive_rom() -> bytes:
    """A cartridge with the name that the console has in most of the world."""
    return mega_drive(b"SEGA MEGA DRIVE")


@fixture("rom/mega_drive_rom_2.md", opens=emulator("genesis_plus_gx"))
def genesis_rom() -> bytes:
    """A cartridge with the name that the console has in North America."""
    return mega_drive(b"SEGA GENESIS")


def neo_geo_pocket_cartridge(color: int) -> bytes:
    """Returns a cartridge without any data, with the flag of the Neo Geo Pocket Color."""
    # Start of the program, game, version, flag and title
    header = b" LICENSED BY SNK CORPORATION" + pack("<IHBB", 0x200040, 0, 0, color)
    # ld (0x4000), 42; ld (0x6f), 0x4e, which resets the watchdog; jr to the last instruction
    program = bytes.fromhex("f10040002a 086f4e 68fb")
    return header + b"FIXTURE".ljust(12) + zeros(16) + program


@fixture("rom/neogeo_pocket_rom.ngp", opens=emulator("mednafen_ngp"))
def neo_geo_pocket() -> bytes:
    """A cartridge in shades of gray."""
    return neo_geo_pocket_cartridge(0)


@fixture("rom/neogeo_pocket_color_rom.ngc", opens=emulator("mednafen_ngp"))
def neo_geo_pocket_color() -> bytes:
    """A cartridge in color."""
    return neo_geo_pocket_cartridge(0x10)


def nintendo_64(size: int) -> bytes:
    """Returns a cartridge of 4 KB, whose own boot code is the program.

    `size` is that of the words whose bytes are reversed by the device that read the cartridge.
    """
    # Timings, clock, start of the program, version of the library
    header = pack(">IIII", 0x80371240, 0xF, 0x80000400, 0x1444)
    # Checksums of the first megabyte that follows the boot code, empty here, then reserved
    header += pack(">IIQ", 0xF8CA4DDC, 0xF8CA4DDC * 0x40001 & 0xFFFFFFFF, 0)
    # Title, reserved, medium (cartridge), game, country and version
    header += b"FIXTURE".ljust(20) + zeros(7) + b"NFXE\0"
    # lui t0, 0xa000; addiu t1, zero, 42; sw t1, 0(t0); b .; nop
    program = pack(">IIIII", 0x3C08A000, 0x2409002A, 0xAD090000, 0x1000FFFF, 0)
    data = (header + program).ljust(4096, b"\0")
    return b"".join(data[at : at + size][::-1] for at in range(0, len(data), size))


for index, (extension, size) in enumerate({"z64": 1, "v64": 2, "n64": 4}.items(), 1):
    fixture(
        f"rom/nintendo64_rom_{index}.{extension}",
        incomplete="the boot code of Nintendo, whose checksum the console verifies",
    )(partial(nintendo_64, size))


@fixture("rom/nintendo_ds_rom.nds", opens=emulator("melonds"))
def nintendo_ds() -> bytes:
    """A cartridge of 1 KB without any file, whose second processor runs an endless loop."""
    # Title, game (homemade), licensee, then unit, capacity (128 KB), region and version
    header = b"FIXTURE".ljust(12, b"\0") + b"####" + b"00" + zeros(14)
    # Offset, start, address and size of the programs, the second one being the last instruction
    header += pack("<IIII", 512, 0x2004000, 0x2004000, 16)
    header += pack("<IIII", 524, 0x2380000, 0x2380000, 4)
    # Names of the files, their positions, overlays, then timings of the bus and secure area
    header += pack("<II", 528, 9) + zeros(24) + pack("<IIIHH", 0x586000, 0x1808F8, 0, 0, 0x51E)
    # Sizes of the cartridge and of the header
    header += (
        zeros(16)
        + pack("<II", 1024, 512)
        + zeros(56)
        + LOGO
        + pack("<H", reflected_crc(LOGO, 0xA001, 0xFFFF))
    )
    header += pack("<H", reflected_crc(header, 0xA001, 0xFFFF))
    # Root directory: offset of its files, number of the first one, number of directories, end
    names = pack("<IHH", 8, 0, 1) + b"\0"
    return (header.ljust(512, b"\0") + ARM_PROGRAM + names).ljust(1024, b"\0")


@fixture(
    "rom/nintendo_switch_rom.xci",
    incomplete="the signature, the certificate and the encrypted fields that Nintendo makes",
)
def nintendo_switch() -> bytes:
    """A card without any program, whose first partition always starts after 60 KB."""

    def partition(files: dict[bytes, bytes]) -> bytes:
        entries, names, data = b"", b"", b""
        for name, content in files.items():
            # Offset, size, offset of the name, size of what is hashed, reserved, hash
            entries += pack("<QQIIQ", len(data), len(content), len(names), len(content), 0)
            entries += hashlib.sha256(content).digest()
            names += name + b"\0"
            data += content
        names = names.ljust(496 - len(entries), b"\0")
        return b"HFS0" + pack("<III", len(files), len(names), 0) + entries + names + data

    empty = partition({})
    root = partition({b"update": empty, b"normal": empty, b"secure": empty})
    offset, page = 0xF000, 512
    secure, end = (offset + 3 * page) // page, (offset + len(root)) // page
    package = b"FIXTURE\0"
    # Start of the secure partition, no backup, keys, size (1 GB), version, flags
    header = b"HEAD" + pack("<IIBBBB", secure, 0xFFFFFFFF, 0, 0xFA, 0, 0)
    # Identifier, last page, reserved, vector, offset, size and hash of the first partition
    header += package + pack("<II", end - 1, 0) + zeros(16) + pack("<QQ", offset, page)
    header += hashlib.sha256(root[:page]).digest()
    # Hash of the hidden start of the card, then security, keys and end of the normal area
    header += hashlib.sha256(package.ljust(page, b"\0")).digest() + pack("<IIII", 1, 2, 0, secure)
    return (zeros(256) + header).ljust(offset, b"\0") + root
