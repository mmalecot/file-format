"""Audio files."""

import hashlib
import zlib
from pathlib import Path

from containers import (
    CREATOR,
    DATE,
    align,
    bits,
    box,
    crc,
    element,
    elementary_stream,
    full_box,
    guid,
    iff,
    matroska,
    movie,
    ogg,
    pack,
    riff,
    riff_chunk,
    zeros,
)
from readers import command, python
from registry import Reader, fixture

NAME = b"Fixture"


def decoded(count: int, silent: bool = True) -> Reader:
    """Returns a reader that decodes a file, checksums included, into `count` samples.

    They must be null, unless `silent` is false because the decoder always makes some noise.
    """
    mute = [] if silent else ["-af", "volume=0"]
    return command(
        *("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-err_detect", "crccheck+explode"),
        *("-i", "{}", *mute, "-f", "md5", "-"),
        output=hashlib.md5(zeros(2 * count)).hexdigest(),
        quiet=True,
    )


def several(*readers: Reader) -> Reader:
    """Returns a reader that opens a file with several others, which check different things."""

    def read(path: Path) -> None:
        for reader in readers:
            reader(path)

    return read


# Reads the title of an ID3v2 tag, which decoding alone would skip.
titled = command(
    *("ffprobe", "-v", "error", "-show_entries", "format_tags=title", "{}"),
    output="title=Fixture",
    quiet=True,
)

# Plays a module, whose only note must start with the last of its 64 rows of 0.12 seconds.
played = command(
    *("ffmpeg", "-nostdin", "-i", "{}", "-af", "silencedetect", "-f", "null", "-"),
    output="silence_end: 7.56",
)


def words(data: bytes) -> bytes:
    """Returns data as little-endian words, whose bits go from the most significant one."""
    data = align(data, 4)
    return b"".join(data[at : at + 4][::-1] for at in range(0, len(data), 4))


# Samples without compression


@fixture("audio/au.au", opens=decoded(1))
def au() -> bytes:
    """One silent sample at 8 kHz, in the mu-law of the first Sun workstations."""
    # Offset and size of the data, encoding, samples per second, channels, empty annotation
    return b".snd" + pack(">5I8x", 32, 1, 1, 8000, 1) + b"\xff"


def aiff(form: bytes, version: bytes = b"", compression: bytes = b"") -> bytes:
    """Returns one silent sample of 8 bits at 8 kHz, in the form AIFF or AIFC."""
    # Channels, samples, bits per sample, samples per second in extended precision
    common = pack(">HIHHQ", 1, 1, 8, 0x400B, 8000 << 51) + compression
    # Offset of the data, size of the blocks
    data = pack(">II", 0, 0) + b"\0"
    return iff(form, version, riff_chunk(b"COMM", common, ">"), riff_chunk(b"SSND", data, ">"))


@fixture("audio/audio_interchange_file_format_1.aiff", opens=decoded(1))
def audio_interchange_file_format() -> bytes:
    """One silent sample."""
    return aiff(b"AIFF")


@fixture("audio/audio_interchange_file_format_2.aiff", opens=decoded(1))
def audio_interchange_file_format_compressed() -> bytes:
    """One silent sample in AIFF-C, which allows compression but does not use it here."""
    # Version of the format, which is the date of its specification
    version = riff_chunk(b"FVER", pack(">I", 0xA2805140), ">")
    return aiff(b"AIFC", version, b"NONE\x0enot compressed\0")


@fixture("audio/audio_visual_research.avr", opens=decoded(1))
def audio_visual_research() -> bytes:
    """One silent sample of 8 bits at 8 kHz."""
    # Mono, bits per sample, signed, no loop, no key, samples per second, size, loop, reserved
    header = pack(">HHHHHIIIIHHH", 0, 8, 0xFFFF, 0, 0xFFFF, 8000, 1, 0, 1, 0, 0, 0)
    # End of the name, comment
    return b"2BIT" + NAME.ljust(8, b"\0") + header + zeros(20 + 64) + b"\0"


@fixture("audio/creative_voice.voc", opens=decoded(1))
def creative_voice() -> bytes:
    """One silent sample of 8 bits at 8 kHz."""
    version = 0x10A
    # Offset of the data, version (1.10) and its checksum
    header = b"Creative Voice File\x1a" + pack("<HHH", 26, version, 0x1234 + ~version & 0xFFFF)
    # Type (sound) and size, period in microseconds, codec (none), sample, then the end
    return header + pack("<IBBBB", 1 | 3 << 8, 256 - 1_000_000 // 8000, 0, 0x80, 0)


@fixture("audio/eight_bit_sampled_voice.8svx", opens=decoded(2))
def eight_bit_sampled_voice() -> bytes:
    """Two silent samples of 8 bits at 8 kHz, as the Amiga plays an even number of them."""
    # Samples played once, repeated and by cycle, samples per second, octaves, codec, volume
    header = riff_chunk(b"VHDR", pack(">IIIHBBI", 2, 0, 0, 8000, 1, 0, 0x10000), ">")
    return iff(b"8SVX", header, riff_chunk(b"BODY", zeros(2), ">"))


def wave_format(order: str = "<", codec: int = 1, size: int = 1) -> bytes:
    """Returns the chunk that announces samples of `size` bytes at 8 kHz."""
    # Codec (PCM), channels, samples and bytes per second, alignment, bits per sample
    data = pack(f"{order}HHIIHH", codec, 1, 8000, 8000 * size, size, 8 * size)
    return riff_chunk(b"fmt ", data, order)


@fixture("audio/waveform_audio_1.wav", opens=decoded(1))
def waveform_audio() -> bytes:
    """One silent sample."""
    return riff(b"WAVE", wave_format(), riff_chunk(b"data", b"\x80"))


def wave_64(identifier: bytes) -> bytes:
    """Returns one silent sample in a format that allows more than 4 GB."""
    unknown = b"\xff" * 4
    chunks = wave_format() + b"data" + unknown + b"\x80\0"
    # Sizes that replace the unknown ones: file and data, then samples and no other size
    sizes = riff_chunk(b"ds64", pack("<QQQI", 4 + 36 + len(chunks), 1, 1, 0))
    return identifier + unknown + b"WAVE" + sizes + chunks


@fixture("audio/waveform_audio_2.wav", opens=decoded(1))
def waveform_audio_rf64() -> bytes:
    """One silent sample in RF64."""
    return wave_64(b"RF64")


@fixture("audio/waveform_audio_3.wav", opens=decoded(1))
def waveform_audio_bw64() -> bytes:
    """One silent sample in BW64, which replaced RF64."""
    return wave_64(b"BW64")


@fixture("audio/waveform_audio_4.wav", opens=decoded(1))
def waveform_audio_big_endian() -> bytes:
    """One silent sample in RIFX, whose numbers are in big-endian order."""
    data = riff_chunk(b"data", b"\x80", ">")
    return riff_chunk(b"RIFX", b"WAVE" + wave_format(">") + data, ">")


@fixture("audio/sony_dsd_stream_file.dsf", opens=decoded(1, silent=False))
def sony_dsd_stream_file() -> bytes:
    """Eight silent samples of one bit. The format stores them by blocks of 4 KB."""
    block = 4096
    # Version, format (raw), type and number of channels, samples per second, bits per sample
    header = pack("<IIIIII", 1, 0, 1, 1, 2_822_400, 1)
    # Number of samples, size of the blocks, reserved
    header += pack("<QII", 8, block, 0)
    chunks = b"fmt " + pack("<Q", 12 + len(header)) + header
    chunks += b"data" + pack("<Q", 12 + block) + b"\x69".ljust(block, b"\0")
    # Sizes of the chunk and of the file, no metadata
    return b"DSD " + pack("<QQQ", 28, 28 + len(chunks), 0) + chunks


# Compressed frames


def tagged(data: bytes) -> bytes:
    """Returns data after an ID3v2.3 tag that gives a title."""
    # Size of the frame, flags, encoding (Latin-1)
    title = b"TIT2" + pack(">IHB", 1 + len(NAME), 0, 0) + NAME
    # Version, revision, flags, size
    return b"ID3" + pack(">BBBI", 3, 0, 0, len(title)) + title + data


def speech(size: int) -> bytes:
    """Returns a frame at the lowest bit rate, whose parameters are null and take `size` bits."""
    # Padding, type of the frame, good quality, padding, parameters
    return bits((0, 1), (0, 4), (1, 1), (0, 2), (0, size))


@fixture("audio/adaptive_multi_rate_1.amr", opens=decoded(160))
def adaptive_multi_rate_narrowband() -> bytes:
    """A silent frame of 20 ms at 8 kHz and 4.75 kbit/s."""
    return b"#!AMR\n" + speech(95)


@fixture("audio/adaptive_multi_rate_2.amr", opens=decoded(320, silent=False))
def adaptive_multi_rate_wideband() -> bytes:
    """A frame of 20 ms at 16 kHz and 6.6 kbit/s."""
    return b"#!AMR-WB\n" + speech(132)


# Mono channel without any band, then end of the block: 1024 silent samples in AAC
SILENT_AAC = bits((0, 29), (7, 3))


def adts(version: int, protected: bool = False) -> bytes:
    """Returns three silent frames of AAC at 8 kHz, as decoders look for more than one.

    `version` is that of MPEG, 2 or 4, and `protected` adds a checksum to each frame.
    """
    # Synchronization, version, layer, no checksum, profile (LC), 8 kHz, mono
    fields = [(0xFFF, 12), (version == 2, 1), (0, 2), (not protected, 1), (1, 2), (11, 4), (1, 4)]
    # Original, home, copyright, size of the frame, fullness (variable rate), blocks less one
    size = 7 + 2 * protected + len(SILENT_AAC)
    header = bits(*fields, (0, 4), (size, 13), (0x7FF, 11), (0, 2))
    if protected:
        # The checksum covers the header, then 192 bits of the channel, which are null here
        header += pack(">H", crc(header + zeros(24), 16, 0x8005, 0xFFFF))
    return (header + SILENT_AAC) * 3


@fixture("audio/advanced_audio_coding_1.aac", opens=decoded(3 * 1024))
def advanced_audio_coding_mpeg4() -> bytes:
    """Three silent frames for MPEG-4."""
    return adts(4)


@fixture("audio/advanced_audio_coding_2.aac", opens=decoded(3 * 1024))
def advanced_audio_coding_mpeg2() -> bytes:
    """Three silent frames for MPEG-2."""
    return adts(2)


# Decodes a file with FDK AAC, which unlike FFmpeg refuses wrong checksums.
fdk_aac = command(
    *("gst-launch-1.0", "--quiet", "filesrc", "location={}", "!", "aacparse"),
    *("!", "audio/mpeg,stream-format=adts", "!", "fdkaacdec", "max-errors=0", "!", "fakesink"),
)


@fixture("audio/advanced_audio_coding_3.aac", opens=several(decoded(3 * 1024), fdk_aac))
def advanced_audio_coding_mpeg4_with_checksum() -> bytes:
    """Three silent frames for MPEG-4, with checksums."""
    return adts(4, protected=True)


@fixture("audio/advanced_audio_coding_4.aac", opens=several(decoded(3 * 1024), fdk_aac))
def advanced_audio_coding_mpeg2_with_checksum() -> bytes:
    """Three silent frames for MPEG-2, with the checksums that Japanese television requires."""
    return adts(2, protected=True)


@fixture("audio/advanced_audio_coding_5.aac", opens=several(decoded(3 * 1024), titled))
def advanced_audio_coding_with_tag() -> bytes:
    """Three silent frames for MPEG-4, after an ID3v2 tag."""
    return tagged(adts(4))


@fixture("audio/audio_codec3.ac3", opens=decoded(2 * 1536))
def audio_codec3() -> bytes:
    """Two silent frames at 48 kHz and 32 kbit/s, which allocate no bit to the samples."""
    # Rates, version, service, mono, no low frequencies, loudness, then only absent fields
    header = [(0, 8), (8, 5), (0, 3), (1, 3), (0, 1), (31, 5), (0, 8)]
    # Long blocks, no dither, no dynamic range, no coupling
    first = [(0, 3), (2, 2)]
    # Exponents: one for four coefficients, narrowest band, first one, null differences, gain
    first += [(3, 2), (0, 6), (15, 4), *[(62, 7)] * 6, (0, 2)]
    # Parameters of the allocation, lowest signal-to-noise ratio, no delta, nothing to skip
    first += [(1, 1), (0, 11), (1, 1), (0, 13), (0, 2)]
    # The five other blocks reuse everything
    data = bits(*header, *first, (0, 5 * 10)).ljust(74, b"\0")
    # The first checksum is null, as unused bits at the end of its part of the frame balance it
    data = zeros(2) + data + pack(">H", crc(data, 16, 0x8005))
    # The rest is unused, which makes the second checksum null too
    return (b"\x0b\x77" + data + zeros(48)) * 2


def mpeg_audio(version: int, layer: int, size: int) -> bytes:
    """Returns two silent frames of a given size, as decoders look for more than one.

    They are mono, at 48 kHz and 32 kbit/s for MPEG-1 or 24 kHz and 8 kbit/s for MPEG-2.
    """
    # Synchronization, version, layer, no checksum, rates, no padding, private, mono, flags
    header = [(0xFFF, 12), (version == 1, 1), (4 - layer, 2), (1, 1), (1, 4), (1, 2), (0, 2)]
    return bits(*header, (3, 2), (0, 6)).ljust(size, b"\0") * 2


@fixture("audio/mpeg12_audio_layer2_1.mp2", opens=decoded(2 * 1152))
def mpeg1_audio_layer2() -> bytes:
    """Two silent frames for MPEG-1."""
    return mpeg_audio(1, 2, 96)


@fixture("audio/mpeg12_audio_layer2_2.mp2", opens=decoded(2 * 1152))
def mpeg2_audio_layer2() -> bytes:
    """Two silent frames for MPEG-2."""
    return mpeg_audio(2, 2, 48)


@fixture("audio/mpeg12_audio_layer3_1.mp3", opens=decoded(2 * 1152))
def mpeg1_audio_layer3() -> bytes:
    """Two silent frames for MPEG-1."""
    return mpeg_audio(1, 3, 96)


@fixture("audio/mpeg12_audio_layer3_2.mp3", opens=several(decoded(2 * 1152), titled))
def mpeg1_audio_layer3_with_tag() -> bytes:
    """Two silent frames for MPEG-1, after an ID3v2 tag."""
    return tagged(mpeg_audio(1, 3, 96))


@fixture("audio/mpeg12_audio_layer3_3.mp3", opens=decoded(2 * 576))
def mpeg2_audio_layer3() -> bytes:
    """Two silent frames for MPEG-2."""
    return mpeg_audio(2, 3, 24)


# Constant block of 16 silent samples of 16 bits, mono at 8 kHz
FLAC_SAMPLES = 16
# Sizes of the blocks and frames, rate (20 bits), channels (3), depth (5), samples (36), MD5
FLAC_INFORMATION = (
    pack(">HH6x", FLAC_SAMPLES, FLAC_SAMPLES)
    + (8000 << 44 | 15 << 36 | FLAC_SAMPLES).to_bytes(8)
    + hashlib.md5(zeros(2 * FLAC_SAMPLES)).digest()
)


def flac_frame() -> bytes:
    """Returns the only frame of the FLAC files."""
    # Block size (given below) and rate, mono and 16 bits, number of the frame, block size
    header = b"\xff\xf8\x64\x08\0" + bytes([FLAC_SAMPLES - 1])
    header += bytes([crc(header, 8, 0x07)])
    # Constant subframe, then its value
    frame = header + b"\0" + zeros(2)
    return frame + pack(">H", crc(frame, 16, 0x8005))


@fixture(
    "audio/free_lossless_audio_codec_1.flac",
    opens=command("flac", "--test", "--silent", "{}", quiet=True),
)
def free_lossless_audio_codec() -> bytes:
    """Sixteen silent samples."""
    return b"fLaC\x80\0\0\x22" + FLAC_INFORMATION + flac_frame()


@fixture("audio/free_lossless_audio_codec_2.flac", opens=several(decoded(FLAC_SAMPLES), titled))
def free_lossless_audio_codec_with_tag() -> bytes:
    """Sixteen silent samples after an ID3v2 tag."""
    return tagged(free_lossless_audio_codec())


def monkeys_audio(identifier: bytes, flags: int, depth: int, start: bytes, frame: bytes) -> bytes:
    """Returns a sample at 8 kHz for version 3.99, `start` being that of the original WAV file."""
    # Level, flags, samples by frame and in the last one, frames, bits, mono, rate
    header = pack("<HHIIIHHI", 1000, flags, 73728, 1, 1, depth, 1, 8000)
    # Offset of the frame
    seek_table = pack("<I", 52 + len(header) + 4 + len(start))
    checksum = hashlib.md5(start + frame + header + seek_table).digest()
    # Version, sizes of the descriptor, header, seek table, start, frames and end of the WAV file
    sizes = pack("<IIIIIQI", 3990, 52, len(header), 4, len(start), len(frame), 0)
    return identifier + sizes + checksum + header + seek_table + start + frame


# Frame of one silent sample of 16 bits in Monkey's Audio: checksum of the sample and presence of
# flags, flags (silence), end of the range coder
APE_FRAME = pack("<IIII", 1 << 31 | zlib.crc32(zeros(2)) >> 1, 1, 1 << 16, 0)


@fixture("audio/monkeys_audio_1.ape", opens=decoded(1))
def monkeys_audio_16_bits() -> bytes:
    """One silent sample of 16 bits, without the start of its WAV file."""
    return monkeys_audio(b"MAC ", 32, 16, b"", APE_FRAME)


@fixture("audio/monkeys_audio_2.ape", opens=decoded(1))
def monkeys_audio_with_old_header() -> bytes:
    """One silent sample at 8 kHz, for version 3.97, the last one without a descriptor."""
    # Version, level, flags (no WAV header), mono, rate, sizes of the WAV header and footer
    header = b"MAC " + pack("<HHHHIII", 3970, 1000, 32, 1, 8000, 0, 0)
    # Frames, samples in the last one, offset of the frame
    return header + pack("<III", 1, 1, len(header) + 12) + APE_FRAME


@fixture(
    "audio/monkeys_audio_3.ape",
    opens=several(*(command("mac", "{}", mode, output="Success") for mode in ("-v", "-V"))),
)
def monkeys_audio_float() -> bytes:
    """One silent sample of 32 bits in floating point."""
    start = riff(b"WAVE", wave_format(codec=3, size=4), riff_chunk(b"data", zeros(4)))[:-4]
    # Zero, whose exponent is changed so that floats can be predicted like integers
    sample = 0x3C000000
    # The first sample cannot be predicted, so it is coded whole, with its sign in the last bit
    quotient, remainder = divmod(2 * sample - 1, 512)
    # Start of the range coder, code for a large quotient, quotient, remainder, end
    code = bits((0, 8), (0xFFFF, 16), (quotient, 32), (remainder, 9), (1, 7))
    # Checksum of the sample and absence of flags, then a last empty word
    frame = pack("<I", zlib.crc32(pack("<I", sample)) >> 1) + words(code) + zeros(4)
    return monkeys_audio(b"MACF", 1 << 12, 32, start, frame)


# Samples left in a Musepack frame once the delay of the filters is removed
MUSEPACK_SAMPLES = 1152 - 481


@fixture("audio/musepack_1.mpc", opens=decoded(2 * 1152))
def musepack_7() -> bytes:
    """A silent stereo frame at 44.1 kHz, in version 7 of the stream."""
    # Number of frames, last band, unknown gains and peaks
    header = pack("<IIII", 1, 1 << 24, 0, 0)
    # Gapless, samples in the last frame, unused, size of the frame
    fields = [(1, 1), (MUSEPACK_SAMPLES, 11), (0, 28), (10, 20)]
    # Null resolutions of the first band, same ones for the second, samples in the last frame
    return b"MP+\7" + header + words(bits(*fields, (0, 8), (3, 2), (MUSEPACK_SAMPLES, 11)))


@fixture("audio/musepack_2.mpc", opens=decoded(2 * 1152))
def musepack_8() -> bytes:
    """A silent stereo frame at 44.1 kHz, in version 8 of the stream."""

    def packet(key: bytes, data: bytes = b"") -> bytes:
        return key + bytes([3 + len(data)]) + data

    # Version, samples, silence to skip, rate and bands, stereo and one frame by packet
    header = bytes([8, 0x80 | MUSEPACK_SAMPLES >> 7, MUSEPACK_SAMPLES & 0x7F, 0, 0, 0x10])
    header = packet(b"SH", pack(">I", zlib.crc32(header)) + header)
    # Version, gains and peaks
    gain = packet(b"RG", b"\1" + zeros(8))
    return b"MPCK" + header + gain + packet(b"AP", b"\0") + packet(b"SE")


@fixture("audio/quite_ok_audio.qoa", opens=decoded(1))
def quite_ok_audio() -> bytes:
    """One silent sample at 8 kHz."""
    # History and weights, which predict -1 to balance the smallest difference, then a slice
    data = pack(">8h", 0, 0, 0, -1, 0, 0, 0, 1) + zeros(8)
    # Samples of the file, channels and samples per second, samples and size of the frame
    return b"qoaf" + pack(">IIHH", 1, 1 << 24 | 8000, 1, 8 + len(data)) + data


@fixture("audio/wavpack.wv", opens=command("wvunpack", "-v", "-q", "{}", quiet=True))
def wavpack() -> bytes:
    """One silent sample of 16 bits at 8 kHz."""
    # Kinds and sizes in words: decorrelation terms, weights and samples, entropy variables
    blocks = b"\2\0\3\0\4\0" + b"\5\3" + zeros(6)
    # Samples: a run of one null value, then padding
    blocks += b"\x0a\1\xfd\xff"
    # Two bytes per sample, mono, first and last block of the sequence, 8 kHz
    flags = 1 | 1 << 2 | 1 << 11 | 1 << 12 | 1 << 23
    # Version, samples in the file, index and number of those in the block, flags, checksum
    header = pack("<HHIIIII", 0x410, 0, 1, 0, 1, flags, 0xFFFFFFFF * 3 & 0xFFFFFFFF)
    return riff_chunk(b"wvpk", header + blocks)


# Containers


def audio_entry(kind: bytes, *boxes: bytes) -> bytes:
    """Returns the sample entry of a track of AAC, mono at 8 kHz."""
    # Number of the data reference, channels, bits per sample, samples per second
    entry = zeros(6) + pack(">H8xHHII", 1, 1, 16, 0, 8000 << 16)
    # Object type (LC), 8 kHz, mono, no option
    setup = bits((2, 5), (11, 4), (1, 4), (0, 3))
    return box(kind, entry, elementary_stream(0x40, 5, setup), *boxes)


# Brands of the MPEG-4 files
BRANDS = {
    "apple_itunes_audio.m4a": b"M4A ",
    "apple_itunes_audiobook.m4b": b"M4B ",
    "flash_mp4_audio.f4a": b"F4A ",
    "flash_mp4_audiobook.f4b": b"F4B ",
    "mpeg4_part14_audio.mp4": b"mp42",
}

for name, brand in BRANDS.items():

    @fixture(f"audio/{name}", opens=decoded(1000))
    def mpeg4_audio(brand: bytes = brand) -> bytes:
        """A silent frame of AAC at 8 kHz, whose first 1000 samples last 1/8 second."""
        return movie([brand, b"isom"], b"soun", audio_entry(b"mp4a"), SILENT_AAC, rate=8)


@fixture(
    "audio/apple_itunes_protected_audio.m4p",
    incomplete="the keys of FairPlay, which only Apple can make",
)
def apple_itunes_protected_audio() -> bytes:
    """A silent frame of AAC at 8 kHz, which is too short to be encrypted."""
    # User, key, initialization vector
    keys = box(b"user", zeros(4)) + box(b"key ", zeros(4)) + box(b"iviv", zeros(16))
    # Original format, scheme and its version
    scheme = box(b"frma", b"mp4a") + full_box(b"schm", 0, b"itun", zeros(4)) + box(b"schi", keys)
    entry = audio_entry(b"drms", box(b"sinf", scheme))
    return movie([b"M4P ", b"isom"], b"soun", entry, SILENT_AAC, rate=8)


@fixture("audio/matroska_audio.mka", opens=decoded(1))
def matroska_audio() -> bytes:
    """One silent sample of 8 bits at 8 kHz."""
    # Samples per second, bits per sample
    audio = element("E1", element("B5", pack(">f", 8000)), element("6264", b"\x08"))
    track = element("83", b"\2") + element("86", b"A_PCM/INT/LIT") + audio
    return matroska(b"matroska", track, b"\x80")


# Vorbis comments that only name the creator, which the codecs of Xiph share
COMMENTS = pack("<I", len(CREATOR)) + CREATOR.encode() + zeros(4)


@fixture("audio/ogg_flac.oga", opens=command("flac", "--test", "--silent", "--ogg", "{}"))
def ogg_flac() -> bytes:
    """Sixteen silent samples."""
    # Version of the mapping, number of metadata packets that follow
    head = b"\x7fFLAC\1\0" + pack(">H", 1) + b"fLaC\0\0\0\x22" + FLAC_INFORMATION
    # Kind (comments) and size of the last block of metadata
    comments = b"\x84" + len(COMMENTS).to_bytes(3) + COMMENTS
    return ogg([head, comments, flac_frame()], position=FLAC_SAMPLES)


@fixture("audio/ogg_opus.opus", opens=decoded(960))
def ogg_opus() -> bytes:
    """A silent packet of 20 ms."""
    # Version, channels, samples to skip, original rate, gain, mapping
    head = b"OpusHead" + pack("<BBHIhB", 1, 1, 0, 48000, 0, 0)
    return ogg([head, b"OpusTags" + COMMENTS, b"\xf8\xff\xfe"], position=960)


@fixture("audio/ogg_speex.spx", opens=decoded(160))
def ogg_speex() -> bytes:
    """A frame of 20 ms at 8 kHz without any transmission."""
    # Version, size of the header, rate, mode (narrow band) and its version, channels, bit rate
    head = pack("<IIIIIIi", 1, 80, 8000, 0, 4, 1, -1)
    # Samples by frame, variable bit rate, frames by packet, extra headers, reserved
    head += pack("<IIIIII", 160, 0, 1, 0, 0, 0)
    head = b"Speex   " + CREATOR.encode().ljust(20, b"\0") + head
    # Narrow band, submode without data, padding
    return ogg([head, COMMENTS, bits((0, 1), (0, 4), (3, 3))], position=160)


@fixture("audio/ogg_vorbis.ogg", opens=decoded(32))
def ogg_vorbis() -> bytes:
    """Two silent blocks at 8 kHz, which overlap to give 32 samples."""
    # Version, channels, samples per second, bit rates, sizes of the blocks (64), end
    head = pack("<IBIIIIBB", 0, 1, 8000, 0, 0, 0, 6 << 4 | 6, 1)
    # One codebook: signature, dimensions, entries, no order or gap, two codes of one bit, no table
    setup = [(0, 8), (0x564342, 24), (1, 16), (2, 24), (0, 2), (0, 5 + 5), (0, 4)]
    # One time domain transform, which is unused
    setup += [(0, 6), (0, 16)]
    # One floor: type, partitions, multiplier, bits of the range
    setup += [(0, 6), (1, 16), (0, 5), (0, 2), (5, 4)]
    # One residue: type, bounds, size of a partition, classifications, codebook, cascade
    setup += [(0, 6), (0, 16), (0, 24 + 24), (0, 24), (0, 6), (0, 8), (0, 4)]
    # One mapping: type, no submap or coupling, reserved, placeholder, floor, residue
    setup += [(0, 6), (0, 16), (0, 2), (0, 2), (0, 8), (0, 8), (0, 8)]
    # One mode: short block, window, transform, mapping, then the end
    setup += [(0, 6), (0, 1), (0, 16), (0, 16), (0, 8), (1, 1)]
    headers = [head, COMMENTS + b"\1", bits(*setup, order="little")]
    packets = [bytes([2 * index + 1]) + b"vorbis" + data for index, data in enumerate(headers)]
    # Audio packets, whose only channel has no floor
    return ogg([*packets, b"\0", b"\0"], position=32)


@fixture("audio/qualcomm_purevoice.qcp", opens=decoded(160, silent=False))
def qualcomm_purevoice() -> bytes:
    """A frame of 20 ms in QCELP, at the lowest bit rate, which is a faint noise."""
    codec = guid("5e7f6d41-b115-11d0-ba91-00805fb4b97e")
    # Version of the format, codec, its version and name
    header = b"\1\0" + codec + pack("<H", 1) + b"QCELP 13K".ljust(80, b"\0")
    # Average bit rate, size of the largest packet, samples by packet and per second, bits
    header += pack("<HHHHH", 1600, 4, 160, 8000, 16)
    # Number of rates, size of the packets at each rate (1/8), reserved
    header += pack("<IBB", 1, 3, 1) + zeros(14 + 20)
    # Variable rate, number of packets
    rate = riff_chunk(b"vrat", pack("<II", 1, 1))
    # Rate, then the parameters
    packet = riff_chunk(b"data", b"\1" + zeros(3))
    return riff(b"QLCM", riff_chunk(b"fmt ", header), rate, packet)


def realaudio_header(size: int) -> bytes:
    """Returns the header of RealAudio 1.0, for speech at 8 kHz and 8 kbit/s."""
    # Flavor, sizes of a frame, of a minute and of the data, no text, codec
    header = pack(">HIII4x", 1, 20, 60_000, size) + b"\0\4lpcJ"
    return b".ra\xfd" + pack(">HH", 3, len(header)) + header


@fixture("audio/realaudio_1.ra", opens=decoded(8000))
def realaudio() -> bytes:
    """A silent second in the format of RealAudio 1.0, as FFmpeg reads whole seconds."""
    data = zeros(1000)
    return realaudio_header(len(data)) + data


@fixture("audio/realaudio_2.ra", opens=decoded(160))
def realaudio_in_realmedia() -> bytes:
    """A silent frame of 20 ms, in the RealMedia format that replaced the previous one."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        """Returns a chunk, whose version is 0."""
        return kind + pack(">IH", 10 + len(data), 0) + data

    size, media = 20, b"audio/x-pn-realaudio"
    codec = realaudio_header(size)
    # Bit rates and sizes of the packets: maximum and average
    rates = pack(">IIII", 8000, 8000, size, size)
    # Number of the stream, start, time to buffer and duration in milliseconds, no name
    stream = pack(">H", 0) + rates + pack(">IIIx", 0, 0, 20) + bytes([len(media)]) + media
    stream = chunk(b"MDPR", stream + pack(">I", len(codec)) + codec)
    # No title, author, copyright or comment
    stream += chunk(b"CONT", zeros(8))
    # Packets, duration, time to buffer, offsets of the index (none) and data, streams, flags
    properties = rates + pack(">IIIIIHH", 1, 20, 0, 0, 18 + 50 + len(stream), 1, 0)
    # Version, size, stream, time, group, flags (key frame)
    packet = pack(">HHHIBB", 0, 12 + size, 0, 0, 0, 2) + zeros(size)
    # Version of the file and number of chunks; number of packets and no more data
    file = chunk(b".RMF", pack(">II", 0, 4)) + chunk(b"PROP", properties) + stream
    return file + chunk(b"DATA", pack(">II", 1, 0) + packet)


@fixture("audio/windows_media_audio.wma", opens=decoded(512))
def windows_media_audio() -> bytes:
    """Two blocks at 8 kHz in version 2 of the codec, which overlap to give 512 silent samples."""

    def item(identifier: str, data: bytes) -> bytes:
        """Returns an object of the Advanced Systems Format."""
        return guid(identifier) + pack("<Q", 24 + len(data)) + data

    samples, block = 512, 64
    duration = 2 * samples * 1000 // 8000
    # Codec, channels, samples and bytes per second, size of a block, bits per sample
    audio = pack("<HHIIHH", 0x161, 1, 8000, 1000, block, 16)
    # Size of the rest, samples by block, options (coded exponents), size of a superblock
    audio += pack("<HIHI", 10, samples, 1, block)
    # Packets to spread audio over, sizes of the packets and of the chunks, silence
    spread = pack("<BHHHx", 1, 2 * block, 2 * block, 1)
    # Uncorrected data, sizes of the fields, send time, duration
    packet = b"\x82\0\0" + pack("<BBIH", 0, 0x5D, 0, duration)
    # Stream and key frame, object, offset in it, then its size and time, silence
    packet += pack("<BBIBII", 0x81, 0, 0, 8, 2 * block, 0) + zeros(2 * block)

    identifier = hashlib.md5(CREATOR.encode()).digest()
    # Number of packets, reserved
    data = identifier + pack("<QH", 1, 0x101) + packet
    data = item("75b22636-668e-11cf-a6d9-00aa0062ce6c", data)
    # Kinds of the stream (audio) and of its error correction (spread)
    stream = guid("f8699e40-5b4d-11cf-a8fd-00805f5c442b")
    stream += guid("bfc3cd50-618f-11cf-8bb2-00aa00b4e220")
    # Time offset, sizes of the two next parts, number of the stream, reserved
    stream += pack("<QIIHI", 0, len(audio), len(spread), 1, 0) + audio + spread
    stream = item("b7dc0791-a9b7-11cf-8ee6-00c00c205365", stream)
    # Empty extension, with its reserved fields
    extension = guid("abd3d211-a9ba-11cf-8ee6-00c00c205365") + pack("<HI", 6, 0)
    stream += item("5fbf03b5-a92e-11cf-8ee3-00c00c205365", extension)
    # Size of the file, date since 1601, packets, durations of play and sending, time to buffer
    size = 30 + 104 + len(stream) + len(data)
    ticks = duration * 10_000
    properties = pack("<QQQQQQ", size, (DATE + 11_644_473_600) * 10**7, 1, ticks, ticks, 0)
    # Flags (seekable), minimum and maximum sizes of the packets, bit rate
    rate = len(packet) * 8 * 1000 // duration
    properties = identifier + properties + pack("<IIII", 2, len(packet), len(packet), rate)
    properties = item("8cabdca1-a947-11cf-8ee4-00c00c205365", properties)
    # Number of objects, reserved
    header = pack("<IBB", 3, 1, 2) + properties + stream
    return item("75b22630-668e-11cf-a6d9-00aa0062ce6c", header) + data


# Music


@fixture(
    "audio/musical_instrument_digital_interface.mid",
    opens=python(
        "import mido; print(mido.MidiFile(path).tracks)",
        "mido",
        output="Message('note_off', channel=0, note=60, velocity=64, time=96)",
    ),
)
def musical_instrument_digital_interface() -> bytes:
    """A note that lasts one beat."""
    # Format, number of tracks, units of time by beat
    header = riff_chunk(b"MThd", pack(">HHH", 0, 1, 96), ">")
    # Time, event and its parameters: start and end of the note, end of the track
    track = b"\0\x90\x3c\x40" + b"\x60\x80\x3c\x40" + b"\0\xff\x2f\0"
    return header + riff_chunk(b"MTrk", track, ">")


def module(channels: int, identifier: bytes) -> bytes:
    """Returns a module whose pattern ends with a note."""
    sound = zeros(2) + b"\x40" * 14

    def sample(size: int, volume: int) -> bytes:
        # Name, size, tuning, volume, start and size of the loop (none)
        return zeros(22) + pack(">HBBHH", size // 2, 0, volume, 0, 1)

    # Number of patterns to play, constant, their order
    song = sample(len(sound), 64) + sample(0, 0) * 30 + b"\1\x7f" + zeros(128) + identifier
    row = 4 * channels
    # Empty rows, then the period (C-2) and the sample of the first channel
    pattern = zeros(63 * row) + pack(">HH", 428, 1 << 12).ljust(row, b"\0")
    return NAME.ljust(20, b"\0") + song + pattern + sound


@fixture("audio/ultimate_soundtracker_module_1.mod", opens=played)
def ultimate_soundtracker_module() -> bytes:
    """A pattern of four channels, for ProTracker."""
    return module(4, b"M.K.")


@fixture("audio/ultimate_soundtracker_module_2.mod", opens=played)
def ultimate_soundtracker_module_8_channels() -> bytes:
    """A pattern of eight channels, for FastTracker."""
    return module(8, b"8CHN")


@fixture("audio/scream_tracker3_module.s3m", opens=played)
def scream_tracker3_module() -> bytes:
    """A pattern of one channel that ends with a note."""
    sound = b"\xc0" * 16
    # Numbers of orders, samples and patterns, flags, version (3.20), unsigned samples
    header = NAME.ljust(28, b"\0") + b"\x1a\x10\0\0" + pack("<HHHHHH", 2, 1, 1, 0, 0x1320, 2)
    # Volume, speed, tempo, volume of the mix (stereo), clicks to remove, no default panning
    header += b"SCRM" + pack("<BBBBBB10x", 64, 6, 125, 0xB0, 16, 0)
    # Channels, the last ones being unused, then the order of the patterns
    header += b"\0".ljust(32, b"\xff") + b"\0\xff"
    # Positions of the sample and of the pattern, in blocks of 16 bytes
    header += pack("<HH", 7, 12)
    # Type, no name, position, size, loop (none), volume, packing, flags, rate of the middle C
    sample = b"\1" + zeros(12) + pack("<BHIIIBxBBI", 0, 17, len(sound), 0, 0, 64, 0, 0, 8363)
    sample += zeros(12) + NAME.ljust(28, b"\0") + b"SCRS"
    # Empty rows, then the channel, the note (C-4) and the sample
    rows = zeros(63) + b"\x20\x40\1\0"
    pattern = pack("<H", 2 + len(rows)) + rows
    return b"".join(align(part, 16) for part in (header, sample, pattern)) + sound


@fixture("audio/fasttracker2_extended_module.xm", opens=played)
def fasttracker2_extended_module() -> bytes:
    """A pattern of two channels that ends with a note."""
    name = NAME.ljust(22, b"\0")
    header = b"Extended Module: " + name[:20] + b"\x1a"
    header += CREATOR.encode().ljust(20) + pack("<H", 0x104)
    # Size, patterns to play, restart, channels, patterns, instruments, linear frequencies
    header += pack("<IHHHHHH", 276, 1, 0, 2, 1, 1, 1)
    # Speed, tempo, order of the patterns
    header += pack("<HH", 6, 125) + zeros(256)
    # Empty notes, then the note (C-4) and the instrument
    notes = b"\x80" * 126 + b"\x83\x31\1" + b"\x80"
    # Size of the header, packing, rows, size of the notes
    pattern = pack("<IBHH", 9, 0, 64, len(notes)) + notes
    # Size, name, type, number of samples, size of their headers, then no envelope or vibrato
    instrument = (pack("<I", 263) + name + pack("<BHI", 0, 1, 40)).ljust(263, b"\0")
    # Size, loop (none), volume, tuning, type, panning, relative note, then the differences
    sound = pack("<IIIBbBBbB", 16, 0, 0, 64, 0, 0, 128, 0, 0) + name + b"\x40".ljust(16, b"\0")
    return header + pattern + instrument + sound


@fixture("audio/impulse_tracker_module.it", opens=played)
def impulse_tracker_module() -> bytes:
    """A pattern that ends with a note."""
    name = NAME.ljust(26, b"\0")
    sound = b"\x40" * 16
    # Highlighted rows, numbers of orders, instruments, samples and patterns
    header = b"IMPM" + name + pack("<BBHHHH", 4, 16, 2, 0, 1, 1)
    # Versions of the tracker and of the format, flags (stereo, linear slides), no message
    header += pack("<HHHH", 0x214, 0x200, 1 | 8, 0)
    # Volumes, speed, tempo, separation, depth of the pitch wheel, message, reserved
    header += pack("<BBBBBBHII", 128, 48, 6, 125, 128, 0, 0, 0, 0)
    # Panning and volumes of the channels, order of the patterns
    header += b"\x20" * 64 + b"\x40" * 64 + b"\0\xff"
    # Positions of the sample, of the pattern and of the sound
    start = len(header) + 8
    header += pack("<II", start, start + 80)
    # Empty rows, then the channel, what follows, the note (C-5) and the sample
    rows = zeros(63) + b"\x81\3\x3c\1\0"
    pattern = pack("<HH4x", len(rows), 64) + rows
    # Volume, flags (present), default volume, name, signed samples, no default panning
    sample = b"IMPS" + zeros(13) + pack("<BBB", 64, 1, 64) + name + b"\1\0"
    # Size, loop, rate of the middle C, second loop, position, no vibrato
    size = len(sound)
    sample += pack("<7I4x", size, 0, 0, 8363, 0, 0, start + 80 + len(pattern))
    return header + sample + pattern + sound


@fixture(
    "audio/soundfont2.sf2",
    opens=python(
        "from sf2utils.sf2parse import Sf2File; bank = Sf2File(open(path, 'rb'));"
        "print(bank.presets[0].bags[0].instrument.bags[0].sample)",
        *("sf2utils", "audioop-lts"),
        output="Sample Fixture at 0 + 48 (loop at 8 + 32) sampled at 8000Hz MONO",
    ),
)
def soundfont2() -> bytes:
    """A preset and an instrument that play the shortest possible sample, a silent one."""
    # The format asks for 48 points at least, then 46 null points
    points, rest = 48, 46
    name = NAME.ljust(20, b"\0")
    # Each list of records ends with one that only bounds the last real one
    records = {
        # Preset, bank, first zone, then library, genre and morphology
        b"phdr": name + zeros(18) + b"EOP".ljust(20, b"\0") + pack("<HHH12x", 0, 0, 1),
        # First generator and modulator of each zone
        b"pbag": pack("<HHHH", 0, 0, 1, 0),
        b"pmod": zeros(10),
        # Generator (instrument) and its value
        b"pgen": pack("<HH4x", 41, 0),
        b"inst": name + zeros(2) + b"EOI".ljust(20, b"\0") + pack("<H", 1),
        b"ibag": pack("<HHHH", 0, 0, 1, 0),
        b"imod": zeros(10),
        # Generator (sample) and its value
        b"igen": pack("<HH4x", 53, 0),
        # Bounds, loop, rate, key, correction, linked sample, type (mono)
        b"shdr": name
        + pack("<IIIIIBbHH", 0, points, 8, points - 8, 8000, 60, 0, 0, 1)
        + b"EOS".ljust(46, b"\0"),
    }
    # Version, sound engine, name
    information = riff_chunk(b"ifil", pack("<HH", 2, 1)) + riff_chunk(b"isng", b"EMU8000\0")
    information += riff_chunk(b"INAM", NAME + b"\0")
    lists = {
        b"INFO": information,
        b"sdta": riff_chunk(b"smpl", zeros(2 * (points + rest))),
        b"pdta": b"".join(riff_chunk(kind, data) for kind, data in records.items()),
    }
    return riff(b"sfbk", *(riff_chunk(b"LIST", kind + data) for kind, data in lists.items()))
