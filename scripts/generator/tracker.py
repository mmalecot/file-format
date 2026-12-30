"""Modules of music trackers, each of which plays one note at the end of one pattern."""

import ctypes
import ctypes.util
import zlib
from pathlib import Path

from containers import CREATOR, align, pack, riff, riff_chunk, zeros, zlib_stream
from readers import MissingProgram, Refused, command, every
from registry import Reader, fixture

NAME = b"Fixture"

# Eight-bit samples of a steady sound, signed and unsigned, and as the differences between them
SIGNED = b"\x40" * 16
UNSIGNED = b"\xc0" * 16
DELTAS = b"\x40".ljust(16, b"\0")
SIZE = len(SIGNED)

# Rate at which the middle C plays a sample
RATE = 8363


def played(time: float = 7.56) -> Reader:
    """Returns a reader that finds when the note starts with two players, libopenmpt and libxmp.

    By default, 63 rows of 0.12 seconds come before. The players may differ by a tick.
    """
    openmpt = command(
        *("ffmpeg", "-nostdin", "-i", "{}", "-af", "silencedetect", "-f", "null", "-"),
        output=f"silence_end: {time:g}",
    )
    return every(openmpt, libxmp(time))


def libxmp(time: float = 7.56) -> Reader:
    """Returns a reader that finds when the note starts with libxmp only."""

    def read(path: Path) -> None:
        library = ctypes.util.find_library("xmp")
        if library is None:
            raise MissingProgram("libxmp")
        xmp = ctypes.CDLL(library)
        xmp.xmp_create_context.restype = ctypes.c_void_p
        player = ctypes.c_void_p(xmp.xmp_create_context())
        if xmp.xmp_load_module(player, bytes(path)) != 0:
            raise Refused("not a module for libxmp")
        # Eight seconds of 16-bit stereo sound
        sound = ctypes.create_string_buffer(8 * 44100 * 4)
        xmp.xmp_start_player(player, 44100, 0)
        xmp.xmp_play_buffer(player, sound, len(sound), 1)
        xmp.xmp_free_context(player)
        silence = (len(sound) - len(sound.raw.lstrip(b"\0"))) / 4 / 44100
        if abs(silence - time) > 0.02:
            raise Refused(f"libxmp plays the note after {silence:.3f} seconds")

    return read


def chunk(kind: bytes, data: bytes) -> bytes:
    """Returns a chunk, whose size may be odd contrary to those of RIFF."""
    return kind + pack("<I", len(data)) + data


@fixture("audio/multitracker_module.mtm", opens=played())
def multitracker_module() -> bytes:
    """A pattern of one channel."""
    # Version (1.0), name, saved tracks, last pattern and order, comment, samples, attribute
    header = b"MTM\x10" + NAME.ljust(20, b"\0") + pack("<HBBHBB", 1, 0, 0, 0, 1, 0)
    # Rows of a track, channels, then their panning
    header += pack("<BB", 64, 1) + b"\x08".ljust(32, b"\0")
    # Name, size, loop (none), tuning, volume, type (8 bits)
    sample = NAME.ljust(22, b"\0") + pack("<IIIbBB", SIZE, 0, 0, 0, 64, 0)
    # Empty rows, then the pitch (C-2) on 6 bits, the sample on 6 bits and no effect
    track = zeros(63 * 3) + (24 << 18 | 1 << 12).to_bytes(3, "big")
    # Order of the patterns, then the track of each channel, whose number is 32 at most
    return header + sample + zeros(128) + track + pack("<H62x", 1) + UNSIGNED


@fixture("audio/farandole_composer_module.far", opens=played(3.875))
def farandole_composer_module() -> bytes:
    """A pattern of 32 rows, which last 0.125 seconds each."""
    rows = 32
    # Channels that play, state of the editor, tempo, panning, block, grid and mode, no text
    song = b"\1" * 16 + zeros(9) + b"\4" + b"\x08" * 16 + b"\0\0\4\0" + zeros(2)
    # Order of the patterns, their number, length of the order, restart
    song += b"\0".ljust(256, b"\xff") + b"\1\1\0"
    size = 2 + rows * 16 * 4
    song += pack("<H510x", size)
    # Name, size of the header, version (1.0)
    header = b"FAR\xfe" + NAME.ljust(40, b"\0") + b"\r\n\x1a" + pack("<HB", 50 + len(song), 0x10)
    # Row before the last one, unused, empty rows, then the note (C-2), the sample, the volume
    pattern = pack("<BB", rows - 2, 0) + zeros((rows - 1) * 64) + b"\x19\0\x10".ljust(64, b"\0")
    # Which of the 64 samples are present
    samples = b"\1".ljust(8, b"\0")
    # Name, size, tuning, volume, loop (none), type (8 bits), loop mode
    samples += NAME.ljust(32, b"\0") + pack("<IBBIIBB", SIZE, 0, 15, 0, SIZE, 0, 0)
    return header + song + pattern + samples + SIGNED


@fixture("audio/advanced_module_format.amf", opens=played())
def advanced_module_format() -> bytes:
    """A pattern of one channel, in version 1.4 of the format of DSMI."""
    # Numbers of samples, orders, tracks and channels
    header = b"AMF\x0e" + NAME.ljust(32, b"\0") + pack("<BBHB", 1, 1, 1, 1)
    # Panning of the channels (center), tempo, speed, rows of the only order and its track
    header += zeros(32) + pack("<BBHH", 125, 6, 64, 1)
    # Type (present), name, name of the file, position among the sounds
    sample = b"\1" + NAME.ljust(32, b"\0") + zeros(13) + pack("<I", 1)
    # Size, rate (a multiple of 8), volume, loop (none)
    sample += pack("<IHBII", SIZE, 8368, 64, 0, 0)
    # Row then sample, row then note (C-5) and volume, end
    events = b"\x3f\x80\0" + b"\x3f\x3c\x40" + b"\xff\xff\xff"
    # Packed track that holds the first one, number of events, type
    return header + sample + pack("<HHB", 1, len(events) // 3, 0) + events + UNSIGNED


@fixture("audio/asylum_music_format.amf", opens=played())
def asylum_music_format() -> bytes:
    """A pattern of eight channels. The tables have fixed sizes, 4,710 bytes in all."""
    # Speed, tempo, numbers of samples, patterns and orders, restart, order of the patterns
    header = b"ASYLUM Music Format V1.0".ljust(32, b"\0") + bytes([6, 125, 1, 1, 1, 0]) + zeros(256)
    # Name, tuning, volume, transposition, size, loop (none)
    sample = NAME.ljust(22, b"\0") + pack("<BBbIII", 0, 64, 0, SIZE, 0, 0)
    # Empty rows, then the note (C-4) and the sample
    pattern = zeros(63 * 32) + b"\x30\1".ljust(32, b"\0")
    return header + sample.ljust(64 * len(sample), b"\0") + pattern + SIGNED


@fixture("audio/octamed_module.med", opens=played())
def octamed_module() -> bytes:
    """A block of four tracks, in the MMD0 format of MED and OctaMED."""
    # Loop (none), MIDI channel and preset (none), volume, transposition of each instrument
    song = pack(">HHBBBb", 0, 0, 0, 0, 64, 0).ljust(63 * 8, b"\0")
    # Numbers of blocks and orders, order of the blocks
    song += pack(">HH256x", 1, 1)
    # Tempo, transposition, flags, ticks by line, volumes of the tracks and of the song, instruments
    song += pack(">HbBBB", 33, 0, 0, 0, 6) + b"\x40" * 17 + b"\1"
    # Tracks and last line, empty lines, then the note (C-2) and the instrument
    block = b"\4\x3f" + zeros(63 * 12) + b"\x0d\x10".ljust(12, b"\0")
    # Size, type (sample)
    instrument = pack(">Ih", SIZE, 0) + SIGNED

    first = 52 + len(song)
    second = first + 8 + len(block)
    # Size of the module, positions of the song, of the blocks and of the instruments, no extension
    header = b"MMD0" + pack(">II4xI4xI12x", second + len(instrument), 52, first, first + 4)
    # State of the player, whose line is not known yet, no other song
    header += pack(">8xhxx", -1)
    return header + song + pack(">II", first + 8, second) + block + instrument


@fixture("audio/digibooster_pro_module.dbm", opens=played())
def digibooster_pro_module() -> bytes:
    """A pattern of one channel."""
    # Empty rows, then the channel, what follows, the note (C-4) and the instrument
    rows = zeros(63) + b"\1\3\x40\1\0"
    chunks = {
        b"NAME": NAME.ljust(44, b"\0"),
        # Numbers of instruments, samples, songs, patterns and channels
        b"INFO": pack(">HHHHH", 1, 1, 1, 1, 1),
        # Number of orders, the only pattern
        b"SONG": NAME.ljust(44, b"\0") + pack(">HH", 1, 0),
        # Sample, volume, rate, loop (none), panning (center), flags
        b"INST": NAME.ljust(30, b"\0") + pack(">HHIIIhH", 1, 64, RATE, 0, 0, 0, 0),
        # Number of rows, size
        b"PATT": pack(">HI", 64, len(rows)) + rows,
        # Type (8 bits), size
        b"SMPL": pack(">II", 1, SIZE) + SIGNED,
    }
    # Version of the tracker (2.21)
    header = b"DBM0" + pack(">BBH", 2, 0x21, 0)
    return header + b"".join(riff_chunk(kind, data, ">") for kind, data in chunks.items())


@fixture("audio/general_digital_music.gdm", opens=played())
def general_digital_music() -> bytes:
    """A pattern of one channel."""
    # Empty rows, then the channel, the note (C-4) and the sample
    rows = zeros(63) + b"\x20\x41\1\0"
    pattern = pack("<H", 2 + len(rows)) + rows
    # Name, file, memory, size, loop (none), flags (volume), rate, volume, no panning
    sample = NAME.ljust(32, b"\0") + zeros(12)
    sample += pack("<BIIIBHBB", 0, SIZE, 0, 0, 4, RATE, 64, 255)

    header = b"GDM\xfe" + NAME.ljust(32, b"\0") + CREATOR.encode().ljust(32, b"\0") + b"\r\n\x1a"
    # Version (1.0), tracker (2GDM) and its version, panning of the channels, the first being used
    header += b"GMFS" + pack("<BBHBB", 1, 0, 0, 1, 0) + b"\x08".ljust(32, b"\xff")
    # Volume, speed, tempo, original format (MOD)
    header += pack("<BBBH", 64, 6, 125, 1)
    # Position of the orders, of the patterns and of the samples, then the last one of each
    first = 157 + 1
    second = first + len(pattern)
    third = second + len(sample)
    header += pack("<IBIBIIB", 157, 0, first, 0, second, third, 0)
    # No message, script nor graphic
    header += pack("<IIIHIH", 0, 0, 0, 0, 0, 0)
    return header + b"\0" + pattern + sample + UNSIGNED


@fixture("audio/poly_tracker_module.ptm", opens=played())
def poly_tracker_module() -> bytes:
    """A pattern of one channel."""
    # Empty rows, then the channel, the note (C-4) and the sample
    pattern = align(zeros(63) + b"\x20\x31\1\0", 16)
    start = 608 + 80
    # Name, end of the text, version (2.3), orders, samples, patterns, channels, flags
    header = NAME.ljust(28, b"\0") + b"\x1a" + pack("<HxHHHHHxx", 0x203, 1, 1, 1, 1, 0)
    header += b"PTMF" + zeros(16) + b"\x07" * 32
    # Order of the patterns, then their positions in blocks of 16 bytes
    header += b"\0".ljust(256, b"\xff") + pack("<H254x", start // 16)
    # Type (present, 8 bits), file, volume, rate, memory
    sample = b"\1" + zeros(12) + pack("<BHH", 64, RATE, 0)
    # Position, size, loop (none), memory of the sound card
    sample += pack("<IIII14x", start + len(pattern), SIZE, 0, 0) + NAME.ljust(28, b"\0") + b"PTMS"
    return header + sample + pattern + DELTAS


@fixture("audio/ultra_tracker_module.ult", opens=played())
def ultra_tracker_module() -> bytes:
    """A pattern of one channel, for UltraTracker 1.6."""
    # Name, lines of text, samples
    header = b"MAS_UTrack_V004" + NAME.ljust(32) + b"\0\1"
    # Loop (none), bounds in the memory of the sound card, volume, type (8 bits), rate, tuning
    sample = NAME.ljust(32, b"\0") + zeros(12)
    sample += pack("<IIIIBBHh", 0, 0, 32, 32 + SIZE, 255, 0, RATE, 0)
    # Order of the patterns, last channel and pattern, panning
    song = b"\0".ljust(256, b"\xff") + b"\0\0\7"
    # 63 empty rows, then the note (C-2), the sample and no effect
    rows = b"\xfc\x3f" + zeros(5) + b"\x19\1\0\0\0"
    return header + sample + song + rows + SIGNED


@fixture("audio/digitrakker_module.mdl", opens=played())
def digitrakker_module() -> bytes:
    """A pattern of one channel, for DigiTrakker 3."""
    name = NAME.ljust(32)
    # Name, composer, orders, restart, volume, speed, tempo
    song = name + CREATOR.encode().ljust(20) + pack("<HHBBB", 1, 0, 255, 6, 125)
    # Panning of the channels, all being off but the first one, order of the patterns, channel
    song += b"\x40".ljust(32, b"\xc0") + b"\0" + NAME.ljust(8)
    # Number of patterns, then the channels of the only one, its last row, its name and its track
    pattern = b"\1" + b"\1\x3f" + NAME.ljust(16) + pack("<H", 1)
    # 63 empty rows, then what follows, the note (C-4) and the sample
    rows = b"\xf8" + b"\x0f\x31\1"
    # Numbers of instruments, of the only one and of its samples
    instrument = b"\1\1\1" + name
    # Sample, last note, volume and its flags (used), panning and its flags, fading, vibrato
    instrument += pack("<BBBBBBH6x", 1, 119, 255, 0x40, 64, 0, 0)
    # Numbers of samples and of the only one, its name, its file, rate, size, loop (none), type
    sample = b"\1\1" + name + NAME.ljust(8) + pack("<IIIIBB", RATE, SIZE, 0, 0, 0, 0)
    # Version (1.1)
    module = b"DMDL\x11" + chunk(b"IN", song) + chunk(b"PA", pattern)
    module += chunk(b"TR", pack("<HH", 1, len(rows)) + rows)
    return module + chunk(b"II", instrument) + chunk(b"IS", sample) + chunk(b"SA", SIGNED)


@fixture("audio/imago_orpheus_module.imf", opens=played())
def imago_orpheus_module() -> bytes:
    """A pattern of one channel."""
    name = NAME.ljust(32, b"\0")
    # Orders, patterns, instruments, flags (linear periods), speed, tempo, volume, amplification
    header = name + pack("<HHHH8xBBBB8x", 1, 1, 1, 1, 6, 125, 64, 48) + b"IM10"
    # Name of each channel, chorus, reverberation, panning (center), status (enabled or disabled)
    channel = NAME.ljust(12, b"\0") + b"\0\0\x80"
    header += channel + b"\0" + (channel + b"\2") * 31
    # Order of the patterns
    header += b"\0".ljust(256, b"\xff")
    # Empty rows, then the channel, the note (C-4) and the instrument
    rows = zeros(63) + b"\x20\x40\1\0"
    pattern = pack("<HH", 4 + len(rows), 64) + rows
    # Sample of each note, no envelopes, fading, samples
    instrument = name + zeros(128) + zeros(3 * 16 * 4 + 3 * 8) + pack("<HH", 0, 1) + b"II10"
    # File, size, loop (none), rate, volume, panning (center), flags (8 bits), memory
    sample = NAME.ljust(16, b"\0") + pack("<IIIIBB14xB5xHI", SIZE, 0, 0, RATE, 64, 128, 0, 0, 0)
    return header + pattern + instrument + sample + b"IS10" + SIGNED


@fixture("audio/liquid_tracker_module.liq", opens=libxmp())
def liquid_tracker_module() -> bytes:
    """A pattern of one track, in version 1.2 of the format."""
    creator = CREATOR.encode().ljust(20)
    # 63 empty rows, then what follows, the note (C-2) and the instrument, end of the pattern
    rows = b"\xe0\x3e" + b"\xc3\x18\0" + b"\xc0"
    # Rows, size, reserved
    pattern = b"LP\0\0" + NAME.ljust(30, b"\0") + pack("<HII", 64, len(rows), 0) + rows

    # Version (1.2), then the name, the program, the author and an unknown sound card
    sample = b"LDSS" + pack("<H", 0x102) + NAME.ljust(30) + creator + creator + b"\xff"
    # Size, loop (none), rate, volume, flags (signed), no default panning nor MIDI instrument
    sample += pack("<IIIIBBBB", SIZE, 0, 0, RATE, 64, 4, 255, 255)
    # Volume (100%), no chord, size of this header, no compression, no checksum, MIDI, loop
    sample += pack("<BBHHIbB10x", 32, 255, 144, 0, 0, -1, 0) + NAME.ljust(25)

    # Panning, volume (100%) and order, destination and amount of the echo, no pool, amplification
    song = b"\x20\x20\0" + b"POOL" + pack("<HHIH", 0xFFFF, 64, 0, 150)
    # Version, speed, tempo, bounds of the periods, tracks, flags
    header = pack("<HHHHHHI", 0x102, 6, 125, 6848, 28, 1, 0)
    # Patterns, instruments, orders, size of the header
    header += pack("<HHHH", 1, 1, 1, 109 + len(song))
    header = b"Liquid Module:" + NAME.ljust(30) + creator + b"\x1a" + creator + header
    return header + song + pattern + sample + SIGNED


@fixture("audio/galaxy_music_system_module.j2b", opens=played())
def galaxy_music_system_module() -> bytes:
    """A pattern of one channel, in the format of Jazz Jackrabbit 2."""
    name = NAME.ljust(32, b"\0")
    # Flags (linear periods), channels, speed, tempo, bounds of the periods, volume, panning
    song = NAME.ljust(64, b"\0") + pack("<BBBBHHBB", 0, 1, 6, 125, 453, 0xFF00, 128, 64)
    # Empty rows, then the channel, the sample and the note (C-5)
    rows = b"\x3f" + zeros(63) + b"\x40\1\x3d\0"
    # Size of the header, name, panning (center), volume, flags (present), size, loop (none), rate
    sample = pack("<I", 64) + name + pack("<HHHH", 0x4000, 0x7FFF, 0x80, 0x80)
    sample += pack("<IIIII4x", SIZE, 0, 0, RATE, 0) + SIGNED
    # Size of the header, number, name, sample of each note, no vibrato nor envelopes, samples
    instrument = pack("<IBB", 322, 0, 0) + name + zeros(128 + 7 + 7 + 3 * 48) + pack("<H", 1)
    instrument += riff(b"AS  ", riff_chunk(b"SAMP", sample))
    module = riff(
        b"AM  ",
        riff_chunk(b"INIT", song),
        # Last order, then the only pattern
        riff_chunk(b"ORDR", b"\0\0"),
        # Number, size
        riff_chunk(b"PATT", pack("<BI", 0, len(rows)) + rows),
        riff(b"AI  ", riff_chunk(b"INST", instrument)),
    )
    data = zlib_stream(module)
    # Size of the file, checksum and size of the compressed data, size without compression
    header = pack("<IIII", 24 + len(data), zlib.crc32(data), len(data), len(module))
    return b"MUSE\xde\xad\xbe\xaf" + header + data


@fixture("audio/digital_tracker_module.dtm", opens=played())
def digital_tracker_module() -> bytes:
    """A pattern of one channel, for Digital Tracker 2.04."""
    # Empty rows, then the note (C-4), its volume, the instrument and no effect
    rows = zeros(63 * 4) + (0x41 << 24 | 0 << 18 | 1 << 12).to_bytes(4, "big")
    # Instruments, reserved, size, tuning, volume, loop (none)
    instrument = pack(">HIIbBII", 1, 0, SIZE, 0, 64, 0, 0) + NAME.ljust(22, b"\0")
    # Mono, depth, note that plays the rate, rate
    instrument += pack(">BBHxxI", 0, 8, 48, RATE)
    chunks = {
        # Type (module), stereo (old), depth, speed, tempo, rate for older versions
        b"D.T.": pack(">HBBHHHI", 0, 0, 8, 0, 6, 125, 0) + NAME.ljust(20, b"\0"),
        # Orders, restart, reserved, order of the patterns
        b"S.Q.": pack(">HHI", 1, 0, 0) + zeros(128),
        # Channels, patterns, version
        b"PATT": pack(">HH", 1, 1) + b"2.04",
        b"INST": instrument,
        # Channels that are present, number, rows
        b"DAPT": pack(">IHH", 0xFFFFFFFF, 0, 64) + rows,
        # Number
        b"DAIT": pack(">H", 0) + SIGNED,
    }
    return b"".join(riff_chunk(kind, data, ">") for kind, data in chunks.items())


@fixture("audio/real_tracker_module.rtm", opens=played())
def real_tracker_module() -> bytes:
    """A pattern of one track."""

    def item(kind: bytes, header: bytes) -> bytes:
        # Name, end of the text, version (1.12), size of the header
        return kind + b" " + NAME.ljust(32, b"\0") + pack("<BHH", 26, 0x112, len(header)) + header

    creator = CREATOR.encode()
    # Program, composer, flags (linear periods), tracks, instruments, orders, patterns, speed, tempo
    song = creator.ljust(20, b"\0") + zeros(32) + pack("<HBBHHBB", 1, 1, 1, 1, 1, 6, 125)
    # Panning (center), size of the orders, original name
    song += zeros(32) + pack("<I", 2) + NAME.ljust(32, b"\0")
    # Empty rows, then what follows, the note (C-4) and the instrument
    rows = zeros(63) + b"\6\x30\1\0"
    # Flags (always 1), tracks, rows, size
    pattern = item(b"RTND", pack("<HBHI", 1, 1, 64, len(rows))) + rows
    # Samples, flags, sample of each note, no envelopes, vibrato, fading nor MIDI
    instrument = item(b"RTIN", pack("<BH", 1, 0) + zeros(120 + 2 * 102 + 4 + 2 + 8))
    # Flags (differences), volumes, size, loop (none), rate, its note (C-4), panning (center)
    sample = pack("<HBBIB3xIIIBb", 4, 64, 64, SIZE, 0, 0, 0, RATE, 48, 0)
    orders = zeros(2)
    return item(b"RTMM", song) + orders + pattern + instrument + item(b"RTSM", sample) + DELTAS


@fixture("audio/scream_tracker2_module.stm", opens=played(7.55))
def scream_tracker2_module() -> bytes:
    """A pattern of the four channels, for Scream Tracker 2.21."""
    # Name, program, end of the text, type (module), version, tempo, patterns, volume
    header = NAME.ljust(20, b"\0") + b"!Scream!" + pack("<BBBBBBB13x", 26, 2, 2, 21, 0x60, 1, 64)
    # Empty rows, then the note (C-2), the sample and its volume
    empty = b"\xff\1\x80\0"
    pattern = empty * 63 * 4 + b"\x20\x08\x80\0" + empty * 3
    # File, disk, position of the sound in blocks of 16 bytes, size
    start = 48 + 31 * 32 + 128 + len(pattern)
    sample = NAME.ljust(13, b"\0") + pack("<BHH", 0, start // 16, SIZE)
    # Loop (none), volume, rate, blocks
    sample += pack("<HHBxH4xH", 0, 0xFFFF, 64, RATE, SIZE // 16)
    # Order of the patterns, ended by 99
    return header + sample.ljust(31 * 32, b"\0") + b"\0".ljust(128, b"\x63") + pattern + SIGNED


@fixture("audio/protracker_studio_module_1.psm", opens=played())
def protracker_studio_module() -> bytes:
    """A pattern of one channel, for the games of Epic MegaGames."""
    name = NAME.ljust(8)
    # Sizes of the empty rows, then of the last one, what follows, channel, note (C-4), sample
    rows = pack("<H", 2) * 63 + pack("<HBBBB", 6, 0xC0, 0, 0x40, 0)
    # Size, again, then the name and the number of rows
    pattern = pack("<I4sH", 10 + len(rows), b"P0  ", 64) + rows
    # Number of commands, then the numbers of the samples, the panning, the speed and the tempo
    orders = pack("<H", 7) + b"\x0c\0\xff\0\0\1\0" + b"\x0d\0\0\0" + b"\7\6" + b"\x08\x7d"
    # The only pattern, the restart, the end
    orders += b"\1P0  " + b"\4\4\0" + b"\0"
    # Name, no compression, channels
    song = b"MAINSONG \1\1" + chunk(b"DATE", b"260101") + chunk(b"OPLH", orders)
    # Lists of the patterns and of the samples, after their sizes
    song += chunk(b"PATT", pack("<I", 8) + b"P0  ")
    song += chunk(b"DSAM", pack("<I", 18) + name + b"I0  \0\0")
    # Flags (no loop), song, identifier and name of the sample
    sample = b"\0" + name + b"I0  " + NAME.ljust(33) + b"\0\0\0\0\0\xff"
    # Number, size, loop (none), tuning, volume, rate
    sample += pack("<HIIIBBB4xI19x", 0, SIZE, 0, 0, 0, 0, 127, RATE) + DELTAS
    chunks = chunk(b"TITL", name) + chunk(b"SDFT", b"MAINSONG")
    chunks += chunk(b"PBOD", pattern) + chunk(b"SONG", song) + chunk(b"DSMP", sample)
    return b"PSM " + pack("<I", len(chunks)) + b"FILE" + chunks


@fixture("audio/protracker_studio_module_2.psm", opens=played())
def protracker_studio_module_16() -> bytes:
    """A pattern of one channel, in version 1.0 of the format, which uses no chunks."""
    # Empty rows, then the channel, the note (C-2) and the sample
    rows = zeros(63) + b"\x80\x18\1\0"
    # Size, rows, channels
    pattern = align(pack("<HBB", 4 + len(rows), 64, 1) + rows, 16)
    # Order of the patterns, without commands, and panning (center)
    parts = b"PORD\0\0\0" + b"PPAN\7" + b"PPAT" + pattern + b"PSAH"
    start = 146 + len(parts)
    # File, name, position of the sound, memory, number, type (8 bits, differences)
    sample = NAME.ljust(13, b"\0") + NAME.ljust(24, b"\0") + pack("<IIHB", start + 64, 0, 1, 0)
    # Size, loop (none), tuning, volume, rate
    sample += pack("<IIIBBH", SIZE, 0, 0, 0x70, 64, RATE)
    # Name, type (module), versions of the format and of the patterns, speed, tempo, volume
    header = b"PSM\xfe" + NAME.ljust(59, b"\0") + b"\x1a" + pack("<BBBBBB", 0, 16, 0, 6, 125, 64)
    # Length, orders, patterns, samples, channels to play and to process
    header += pack("<HHHHHH", 1, 1, 1, 1, 1, 1)
    # Positions of the orders, of the panning, of the patterns and of the samples, no comment
    header += pack("<IIIII", 150, 157, 162, start, 0)
    # Size of the patterns
    header += pack("<I40x", len(pattern))
    return header + parts + sample + DELTAS


@fixture("audio/oktalyzer_module.okt", opens=played())
def oktalyzer_module() -> bytes:
    """A pattern of four channels."""
    # Size, loop (none), volume, type (8 bits)
    sample = NAME.ljust(20, b"\0") + pack(">IHHHH", SIZE, 0, 0, 64, 1)
    # Rows, the empty ones, then the note (C-2) and the sample
    pattern = pack(">H", 64) + zeros(63 * 16) + b"\x0d\0".ljust(16, b"\0")
    chunks = {
        # Channels that play two sounds (none)
        b"CMOD": zeros(8),
        # The 36 samples
        b"SAMP": sample.ljust(36 * 32, b"\0"),
        b"SPEE": pack(">H", 6),
        # Numbers of patterns and of orders, order of the patterns
        b"SLEN": pack(">H", 1),
        b"PLEN": pack(">H", 1),
        b"PATT": zeros(128),
        b"PBOD": pattern,
        b"SBOD": SIGNED,
    }
    return b"OKTASONG" + b"".join(riff_chunk(kind, data, ">") for kind, data in chunks.items())
