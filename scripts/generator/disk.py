"""Disk images."""

from containers import CREATOR, DATE, align, pack, zeros
from readers import command, seven_zip
from registry import fixture


@fixture("disk/sample.iso", opens=seven_zip("A.TXT"))
def iso9660() -> bytes:
    """A volume with one text file. The format reserves the first 32 KB for the system."""
    sector = 2048

    def both(value: int, size: str = "I") -> bytes:
        """Returns a number in little-endian and then big-endian order."""
        return pack(f"<{size}", value) + pack(f">{size}", value)

    def record(name: bytes, start: int, size: int, flags: int) -> bytes:
        """Returns a directory record, dated 2026-01-01."""
        data = b"\0" + both(start) + both(size) + bytes([126, 1, 1, 0, 0, 0, 0, flags, 0, 0])
        data = align(data + both(1, "H") + bytes([len(name)]) + name + b"\0", 2, b"")
        data += b"\0" * ((len(data) + 1) % 2)
        return bytes([len(data) + 1]) + data

    root = record(b"\0", 20, sector, 2)
    # Type, identifier, version, names of the system and of the volume, number of sectors
    volume = b"\1CD001\1\0" + b" " * 32 + b"FIXTURE".ljust(32) + zeros(8) + both(22) + zeros(32)
    # Volumes in the set, sector size, size and locations of the path tables, root directory
    volume += both(1, "H") * 2 + both(sector, "H") + both(10) + pack("<II", 18, 0)
    volume += pack(">II", 19, 0) + root + b" " * (4 * 128 + 3 * 37)
    volume += (b"0" * 16 + b"\0") * 4 + b"\1"
    path_tables = [b"\1\0" + pack(f"{order}IH", 20, 1) + zeros(2) for order in "<>"]
    directory = root + record(b"\1", 20, sector, 2) + record(b"A.TXT;1", 21, 6, 0)
    sectors = [volume, b"\xffCD001\1", *path_tables, directory, b"Hello\n"]
    return zeros(16 * sector) + b"".join(align(data, sector) for data in sectors)


@fixture("disk/sample.vdi", opens=command("qemu-img", "check", "-f", "vdi", "{}"))
def virtualbox_virtual_disk_image() -> bytes:
    """A dynamic disk of 1 MB without any allocated block."""
    size = 1 << 20
    # Free text, signature, version, size of the header, type (dynamic), flags and description
    header = f"<<< {CREATOR} disk image >>>\n".encode().ljust(64, b"\0")
    header += pack("<IIIII", 0xBEDA107F, 0x10001, 400, 1, 0) + zeros(256)
    # Offsets of the block map and of the data, unused geometry, sizes of the sectors and the disk
    header += pack("<IIIIIIIQ", 512, 1024, 0, 0, 0, 512, 0, size)
    # Size and extra size of the blocks, their number, those allocated, identifiers
    header += pack("<IIII", size, 0, 1, 0) + f"{CREATOR} disk".encode().ljust(16, b"\0") * 2
    return align(header, 512) + align(b"\xff" * 4, 512)


@fixture("disk/sample.vhd", opens=command("qemu-img", "map", "-f", "vpc", "{}", quiet=True))
def microsoft_virtual_hard_disk() -> bytes:
    """A dynamic disk of 2 MB without any allocated block."""
    size = block = 2 << 20

    def with_checksum(data: bytes, offset: int) -> bytes:
        return data[:offset] + pack(">I", ~sum(data) & 0xFFFFFFFF) + data[offset + 4 :]

    # Features, version, offset of the dynamic header, seconds since 2000, creator and system
    footer = b"conectix" + pack(">IIQI", 2, 0x10000, 512, DATE - 946_684_800)
    footer += b"file" + pack(">I", 0x10000) + b"Wi2k"
    # Original and current sizes, cylinders, heads, sectors, type (dynamic), checksum, identifier
    footer += pack(">QQHBBII", size, size, 60, 4, 17, 3, 0) + f"{CREATOR} disk".encode()
    footer = with_checksum(align(footer, 512), 64)
    # Next structure (none), offset of the block table, version, number and size of the blocks
    header = b"cxsparse" + b"\xff" * 8 + pack(">QIIII", 1536, 0x10000, 1, block, 0)
    header = with_checksum(align(header, 1024), 36)
    return footer + header + b"\xff" * 512 + footer
