"""Audio files."""

import hashlib
import zlib
from itertools import pairwise

from ciphers import BOX, aes_encrypt, multiply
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
    varint,
    zeros,
)
from readers import bun, command, every, python
from registry import Reader, fixture

NAME = b"Fixture"


def decoded(
    sound: int | bytes, silent: bool = True, strict: bool = True, demuxer: str = ""
) -> Reader:
    """Returns a reader that decodes a file, checksums included, into samples of 16 bits.

    `sound` holds these samples, or is their number when they are null. `silent` is false when the
    decoder always makes some noise, which hides their values. `strict` refuses the slightest error,
    and `demuxer` is for the files that are too short to be recognized.
    """
    if isinstance(sound, int):
        sound = zeros(2 * sound)
    checks = ["-xerror", "-err_detect", "crccheck+explode"] if strict else []
    mute = [] if silent else ["-af", "volume=0"]
    if demuxer:
        checks += ["-f", demuxer]
    return command(
        *("ffmpeg", "-nostdin", "-v", "error", *checks),
        # The bar hides the extension, which FFmpeg would trust in spite of a wrong signature
        *("-i", "concat:{}|", *mute, "-f", "md5", "-"),
        output=hashlib.md5(sound).hexdigest(),
        quiet=strict,
    )


def dictated(kind: str, count: int, peak: int, password: str | None = None) -> Reader:
    """Returns a reader that decodes a recording of speech and checks its loudest sample."""
    return python(
        f"import pydsscodec; sound = pydsscodec.decode_file(path, {password!r});"
        "print(sound.format, sound.sample_count, round(max(map(abs, sound.samples))))",
        "pydsscodec",
        output=f"{kind} {count} {peak}\n",
    )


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


@fixture("audio/sony_wave64.w64", opens=decoded(8))
def sony_wave64() -> bytes:
    """Eight silent samples, which need no alignment."""
    suffix = guid("00000000-acf3-11d3-8cd1-00c04f8edb8a")[4:]

    def chunk(kind: bytes, data: bytes) -> bytes:
        """Returns a chunk, whose size includes its identifier and itself."""
        return kind + suffix + pack("<Q", 24 + len(data)) + data

    chunks = chunk(b"fmt ", wave_format()[8:]) + chunk(b"data", b"\x80" * 8)
    # Size of the file
    header = guid("66666972-912e-11cf-a5d6-28db04c10000") + pack("<Q", 40 + len(chunks))
    return header + b"wave" + suffix + chunks


@fixture("audio/core_audio_format.caf", opens=decoded(1))
def core_audio_format() -> bytes:
    """One silent sample of 8 bits at 8 kHz."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return kind + pack(">Q", len(data)) + data

    # Samples per second, codec, flags, bytes and samples by packet, channels, bits per sample
    description = pack(">d4sIIIII", 8000, b"lpcm", 0, 1, 1, 1, 8)
    # Version, flags, then the number of edits before the sample
    return b"caff\0\1\0\0" + chunk(b"desc", description) + chunk(b"data", zeros(4) + b"\0")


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


@fixture("audio/direct_stream_digital_interchange_file_format.dff", opens=decoded(1, silent=False))
def direct_stream_digital_interchange_file_format() -> bytes:
    """Eight silent samples of one bit."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return kind + pack(">Q", len(data)) + align(data, 2)

    # Samples per second, then the number of channels and the identifier of the only one (center)
    properties = chunk(b"FS  ", pack(">I", 2_822_400)) + chunk(b"CHNL", pack(">H4s", 1, b"C   "))
    # Codec (none), size of its name
    properties += chunk(b"CMPR", b"DSD \x0enot compressed")
    # Version of the format (1.5)
    chunks = chunk(b"FVER", pack(">I", 0x1050000)) + chunk(b"PROP", b"SND " + properties)
    return chunk(b"FRM8", b"DSD " + chunks + chunk(b"DSD ", b"\x69"))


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


@fixture("audio/advanced_audio_coding_3.aac", opens=every(decoded(3 * 1024), fdk_aac))
def advanced_audio_coding_mpeg4_with_checksum() -> bytes:
    """Three silent frames for MPEG-4, with checksums."""
    return adts(4, protected=True)


@fixture("audio/advanced_audio_coding_4.aac", opens=every(decoded(3 * 1024), fdk_aac))
def advanced_audio_coding_mpeg2_with_checksum() -> bytes:
    """Three silent frames for MPEG-2, with the checksums that Japanese television requires."""
    return adts(2, protected=True)


@fixture("audio/advanced_audio_coding_5.aac", opens=every(decoded(3 * 1024), titled))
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


def ac4_frame(number: int) -> bytes:
    """Returns a silent frame of 2048 samples at 48 kHz, in version 2 of the format."""
    # No more data, loudness (-31 dB) without details, one bit for the absence of compression, main
    presentation = bits((0, 1), (124, 7), (0, 1), (1, 5), (0, 1), (0, 1), (0, 1))
    # Simple codec, spectrum of a long block, no band, scale, no noise
    audio = bits((0, 1), (0, 1), (1, 1), (0, 6), (0, 8), (0, 1))
    # Size of the audio, no metadata, one bit for the absence of dialog enhancement, no payload
    sound = bits((len(audio), 15), (0, 1)) + audio + bits((0, 4), (1, 7), (0, 1), (0, 1), (0, 1))
    # Version, number, no delay, 48 kHz, 2048 samples, independent, one presentation, no gap or name
    table = [(2, 2), (number, 10), (0, 1), (1, 1), (13, 4), (1, 1), (1, 1), (0, 1), (0, 1)]
    # One group, version, compatibility, no identifier, no protection, no filter, first group
    table += [(1, 1), (2, 2), (0, 3), (0, 1), (0, 10), (0, 1), (0, 3)]
    # No option, no alternative, independent, first substream
    table += [(0, 2), (0, 1), (1, 1), (0, 2)]
    # Group with its substream, which is a mono channel: rate, unknown bit rate, independent, second
    table += [(1, 1), (0, 1), (1, 1), (1, 1), (0, 1), (0, 1), (0, 1), (1, 1), (1, 2), (0, 1)]
    # Number of substreams and their sizes
    table += [(2, 2), (len(presentation), 11), (len(sound), 11)]
    frame = bits(*table) + presentation + sound
    frame = pack(">H", len(frame)) + frame
    # Synchronization of the frames that end with a checksum
    return b"\xac\x41" + frame + pack(">H", crc(frame, 16, 0x8005))


@fixture(
    "audio/audio_codec4.ac4",
    opens=every(
        command(
            *("ffprobe", "-v", "error", "-f", "ac4", "-show_entries", "packet=pos"),
            *("-of", "csv=p=0", "{}"),
            output="0\n27\n54\n81\n",
            quiet=True,
        ),
        python(
            "from pymediainfo import MediaInfo; sound = MediaInfo.parse(path).audio_tracks[0];"
            "print(sound.frame_count, sound.channel_layout, sound.dialogue_normalization)",
            "pymediainfo",
            output="4 M -31.00\n",
        ),
    ),
)
def audio_codec4() -> bytes:
    """Four silent frames, as MediaInfo looks for this number."""
    return b"".join(ac4_frame(number) for number in range(1, 5))


def dts_frame() -> bytes:
    """Returns a silent frame of 256 samples at 48 kHz."""
    # A multiple of 7 bytes, which words of 14 bits can hold
    size = 112
    # Synchronization, normal frame, no missing sample, no checksum, blocks of 32 samples, size
    fields = [(0x7FFE8001, 32), (1, 1), (31, 5), (0, 1), (256 // 32 - 1, 7), (size - 1, 14)]
    # Mono, 48 kHz, 192 kbit/s, no option, no extension, no bass, no history, filter
    fields += [(0, 6), (13, 4), (6, 5), (0, 5), (0, 4), (0, 1), (0, 2), (0, 1), (0, 1)]
    # Version, copies, source of 16 bits, no difference between channels, loudness
    fields += [(7, 4), (0, 2), (0, 3), (0, 2), (0, 4)]
    # One subframe, one channel, two bands, none of them in high frequency, no joint coding
    fields += [(0, 4), (0, 3), (0, 5), (1, 5), (0, 3)]
    # Tables of the transients, scales, allocations and quantizers
    fields += [(0, 2), (6, 3), (5, 3), (1, 1), *[(3, 2)] * 4, *[(7, 3)] * 5]
    # One block of 8 samples by band, no prediction and no bit for both bands, end
    fields += [(0, 2), (0, 3), (0, 2), (0, 2 * 4), (0xFFFF, 16)]
    return bits(*fields).ljust(size, b"\0")


# Order of the bytes in the words of 16 bits, and number of bits that they use
for index, (order, width) in enumerate(((">", 16), ("<", 16), (">", 14), ("<", 14)), 1):

    @fixture(f"audio/dts_coherent_acoustics_{index}.dts", opens=decoded(2 * 256, demuxer="dts"))
    def dts_coherent_acoustics(order: str = order, width: int = width) -> bytes:
        """Two silent frames, as decoders look for more than one."""
        data = dts_frame() * 2
        stream, starts = int.from_bytes(data), range(0, 8 * len(data), width)
        words = [stream >> start & (1 << width) - 1 for start in reversed(starts)]
        # The sign fills the unused bits
        return b"".join(pack(f"{order}h", word - (word >> width - 1 << width)) for word in words)


@fixture("audio/dts_hd.dtshd", opens=decoded(2 * 256))
def dts_hd() -> bytes:
    """Two silent frames of the core, without the extensions that high definition adds."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        data = align(data, 4)
        return kind + pack(">Q", len(data)) + data

    frame, count, rate = dts_frame(), 2, (48_000).to_bytes(3)
    # Version, clock (48 kHz), time, unknown rate, presence of a core, presentations, extensions
    header = chunk(b"DTSHDHDR", pack(">IBIBHBB", 0, 2 << 6, 0, 0, 8, 1, 0))
    # Samples per second, kbit/s, channels (center), size of a frame
    core = chunk(b"CORESSMD", rate + pack(">HHI", 192, 1, len(frame)))
    # Presentation, presence of a core, samples per second
    presentation = pack(">BH", 0, 1) + rate
    # Frames, samples by frame, original samples, channels, delay
    presentation += pack(">IHBIHH", count, 256, 0, 256 * count, 1, 0)
    return header + core + chunk(b"AUPR-HDR", presentation) + chunk(b"STRMDATA", frame * count)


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


@fixture("audio/mpeg12_audio_layer3_2.mp3", opens=every(decoded(2 * 1152), titled))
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


@fixture("audio/free_lossless_audio_codec_2.flac", opens=every(decoded(FLAC_SAMPLES), titled))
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
    opens=every(*(command("mac", "{}", mode, output="Success") for mode in ("-v", "-V"))),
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


@fixture("audio/true_audio_1.tta", opens=decoded(1))
def true_audio() -> bytes:
    """One silent sample of 16 bits at 8 kHz."""

    def checked(data: bytes) -> bytes:
        return data + pack("<I", zlib.crc32(data))

    # Codec (PCM), channels, bits per sample, samples per second, samples
    header = b"TTA1" + pack("<HHHII", 1, 1, 16, 8000, 1)
    # Difference with the prediction, whose first code takes 11 bits
    frame = checked(bits((0, 11)))
    # Sizes of the frames
    return checked(header) + checked(pack("<I", len(frame))) + frame


@fixture("audio/true_audio_2.tta", opens=every(decoded(1), titled))
def true_audio_with_tag() -> bytes:
    """One silent sample after an ID3v2 tag."""
    return tagged(true_audio())


# Period of a triangle wave at 1 kHz, which has 8 samples at 8 kHz
TRIANGLE = 0, 1, 2, 1, 0, -1, -2, -1


@fixture("audio/shorten.shn", opens=decoded(pack("<8h", *TRIANGLE), demuxer="shn"))
def shorten() -> bytes:
    """A period of a triangle wave, in the version 2 of the format."""

    def code(value: int, size: int) -> tuple[int, int]:
        """Returns a Rice code: the high bits as a number of zeros, a one, the `size` low bits."""
        return 1 << size | value & (1 << size) - 1, (value >> size) + 1 + size

    def number(value: int) -> list[tuple[int, int]]:
        """Returns a number after its size in bits."""
        return [code(value.bit_length(), 2), code(value, value.bit_length())]

    # Type (signed, little-endian), channels, samples by block, no prediction, mean or byte to skip
    fields = [field for value in (5, 1, len(TRIANGLE), 0, 0, 0) for field in number(value)]
    # Start of the WAV file, up to the samples, kept as it is (9): size, bytes
    data = riff_chunk(b"data", pack("<8h", *TRIANGLE))
    start = riff(b"WAVE", wave_format(size=2), data)[:44]
    fields += [code(9, 2), code(len(start), 5), *(code(byte, 8) for byte in start)]
    # Block of differences with the previous sample (1), size of their low bits, then each one with
    # its sign in the lowest bit
    fields += [code(1, 2), code(0, 3)]
    changes = [value - previous for previous, value in pairwise((0, *TRIANGLE))]
    fields += [code(2 * change if change >= 0 else -2 * change - 1, 1) for change in changes]
    # End (4), then the padding of the last word of 4 bytes
    return b"ajkg\2" + align(bits(*fields, code(4, 2)), 4)


@fixture("audio/toms_lossless_audio_kompressor.tak", opens=decoded(1))
def toms_lossless_audio_kompressor() -> bytes:
    """One silent sample of 16 bits at 8 kHz, as a frame compresses nothing under 16 samples.

    The module `takStream.pas` of the official SDK describes the container.
    """

    def checked(data: bytes) -> bytes:
        return data + crc(data, 24, 0x864CFB, 0xB704CE).to_bytes(3, "little")

    # Codec (mono or stereo), profile, longest frames (94 ms), samples of the file
    fields = [(2, 6), (0, 4), (0, 4), (1, 35)]
    # Kind (PCM), samples per second from 6 kHz, bits per sample from 8, mono, no extension
    fields += [(0, 3), (8000 - 6000, 18), (16 - 8, 5), (0, 4), (0, 1)]
    stream = checked(bits(*fields, order="little"))
    # Kind and size of the metadata: description of the stream, end
    metadata = pack("<BHx", 1, len(stream)) + stream + zeros(4)
    # Synchronization, last frame, description of the stream, no metadata, number, samples less one
    header = [(0xA0FF, 16), (1, 1), (1, 1), (0, 1), (0, 21), (0, 14), (0, 2), *fields, (0, 6)]
    # Sample
    return b"tBaK" + metadata + checked(bits(*header, order="little")) + checked(zeros(2))


@fixture("audio/quite_ok_audio.qoa", opens=decoded(1))
def quite_ok_audio() -> bytes:
    """One silent sample at 8 kHz."""
    # History and weights, which predict -1 to balance the smallest difference, then a slice
    data = pack(">8h", 0, 0, 0, -1, 0, 0, 0, 1) + zeros(8)
    # Samples of the file, channels and samples per second, samples and size of the frame
    return b"qoaf" + pack(">IIHH", 1, 1 << 24 | 8000, 1, 8 + len(data)) + data


@fixture("audio/playstation_vag.vag", opens=decoded(2 * 28))
def playstation_vag() -> bytes:
    """A silent block of 28 samples at 8 kHz, then the one that stops the sound."""
    # Version, reserved, size of the blocks, samples per second
    header = b"VAGp" + pack(">IIII12x", 0x20, 0, 32, 8000) + NAME.ljust(16, b"\0")
    return header + zeros(16) + b"\0\7" + b"\x77" * 14


@fixture("audio/twinvq.vqf", opens=decoded(512, silent=False, strict=False))
def twinvq() -> bytes:
    """Three frames of 512 samples at 8 kHz, as decoders skip the first two."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return kind + pack(">I", len(data)) + data

    data = zeros(3 * 64)
    # Mono, kbit/s, kHz, security level
    header = chunk(b"COMM", pack(">IIII", 0, 8, 8, 0)) + chunk(b"NAME", NAME)
    header += chunk(b"DSIZ", pack(">I", len(data)))
    return chunk(b"TWIN97012000", header) + b"DATA" + data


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


@fixture("audio/xwma.xwma", opens=decoded(7 * 1024))
def xwma() -> bytes:
    """Eight silent blocks of 1024 samples, in the smallest packet that XAudio2 accepts."""
    size, count = 929, 8
    # Codec (version 2), mono, samples and bytes per second, size of a packet, bits, no extension
    header = pack("<HHIIHHH", 0x161, 1, 22_050, 2500, size, 16, 0)
    # Bytes of samples up to the end of each packet
    index = riff_chunk(b"dpds", pack("<I", 2 * 1024 * count))
    # Number of the packet, then number of the blocks that it ends or starts
    packet = bits((0, 4), (count + 1, 4)).ljust(size, b"\0")
    return riff(b"XWMA", riff_chunk(b"fmt ", header), index, riff_chunk(b"data", packet))


# First byte of the file, whose header can be marked as a redundant copy
for index, first in enumerate((0xF8, 0xFC), 1):

    @fixture(f"audio/immersive_audio_model_and_formats_{index}.iamf", opens=decoded(16))
    def immersive_audio_model_and_formats(first: int = first) -> bytes:
        """Sixteen silent samples of 16 bits at 48 kHz, in mono."""
        samples, rate = 16, 48_000

        def unit(kind: int, data: bytes) -> bytes:
            return bytes([kind]) + varint(len(data)) + data

        def gain(identifier: int) -> bytes:
            """Returns a null gain, defined by each block of samples."""
            return varint(identifier) + varint(rate) + pack(">Bh", 1 << 7, 0)

        # Identifier, codec, samples by frame, none to skip, big-endian, bits, samples per second
        codec = b"\0ipcm" + varint(samples) + pack(">hBBI", 0, 0, 16, rate)
        # Identifier, channels, codec, one stream and its identifier, no parameter
        sound = bytes([0, 0, 0, 1, 0, 0])
        # One layer: mono, one stream, which is not coupled
        sound += bytes([1 << 5, 0, 1, 0])
        # Identifier, no label, one mix of one element: its identifier, no label, stereo rendering
        mix = bytes([0, 0, 1, 1, 0, 0, 0]) + gain(0) + gain(1)
        # One layout (stereo), no other measure, loudness and peak (silence)
        mix += b"\1" + pack(">BBhh", 2 << 6, 0, -(1 << 15), -(1 << 15))
        # Signature, profiles
        file = unit(first, b"iamf\0\0") + unit(0 << 3, codec) + unit(1 << 3, sound)
        return file + unit(2 << 3, mix) + unit(6 << 3, zeros(2 * samples))


@fixture("audio/audible_audio.aa", opens=decoded(6 * 144, silent=False))
def audible_audio() -> bytes:
    """Six null frames of speech at 8.5 kbit/s.

    Players decrypt them with a key of Audible, which gives a faint noise.
    """
    signature, sound = b"\x57\x90\x75\x36", zeros(6 * 19)

    def pair(name: bytes, value: bytes) -> bytes:
        return pack(">xII", len(name), len(value)) + name + value

    pairs = [pair(b"title", NAME), pair(b"codec", b"acelp85")]
    pairs += [pair(b"HeaderSeed", b"0"), pair(b"HeaderKey", b"0 0 0 0")]
    blocks = {
        1: pack(">I", 1 << 16) + signature + zeros(16),
        2: pack(">I", len(pairs)) + b"".join(pairs),
    }
    start = 16 + 12 * (2 + len(blocks))
    # Size and position of the only chapter
    position = start + sum(map(len, blocks.values())) + 8
    blocks[10] = pack(">II", len(sound), position) + sound
    table = body = b""
    for kind, data in blocks.items():
        table += pack(">III", kind, start + len(body), len(data))
        body += data
    size = start + len(body)
    # Number of blocks, reserved, then the first block, which is the whole file
    header = pack(">I", size) + signature + pack(">IIIII", 1 + len(blocks), 0, 0, 0, size)
    return header + table + body


def dictation(identifier: bytes, first: int, codec: int, count: int, size: int) -> bytes:
    """Returns a recording made of one block of `count` null frames of `size` bytes."""
    # Version of the format, quality, reserved
    header = pack("<HHI", *((1, 1) if identifier == b"dss" else (2, 3)), 0)
    # Author, reserved, start and end
    header += NAME.ljust(16 + 10, b"\0") + b"260101000000" * 2
    # Duration in milliseconds, reserved, codec
    header = (bytes([first]) + identifier + header).ljust(512, b"\0")
    header += pack("<IIH", count * (16 if codec else 24), 0, codec)
    # The first byte is the number of blocks of the header, except in the files of Philips
    header = header.ljust(512 * (3 if first == 1 else first), b"\0")
    # Order of the bytes, start of the first frame in words of 2 bytes, frames, codec
    block = bytes([15, 3, count, 255, codec, 255]) + zeros(count * size)
    return header + block.ljust(512, b"\0")


# First bytes of the recordings of Olympus (2 and 3) and Grundig (6)
for index, (first, *sound) in enumerate(
    ((2, "dss_sp", 12 * 264, 14), (3, "dss_sp", 12 * 264, 14), (6, "grundig_sp", 12 * 384, 0)), 1
):

    @fixture(f"audio/digital_speech_standard_{index}.dss", opens=dictated(*sound))
    def digital_speech_standard(first: int = first) -> bytes:
        """Twelve null frames of 24 ms."""
        return dictation(b"dss", first, codec=0, count=12, size=41)


# First bytes of the recordings of Philips (1), Olympus (3) and Grundig (7)
for index, first in enumerate((1, 3, 7), 1):

    @fixture(
        f"audio/digital_speech_standard_pro_{index}.ds2",
        opens=dictated("ds2_qp", 9 * 256, 16),
    )
    def digital_speech_standard_pro(first: int = first) -> bytes:
        """Nine null frames of 16 ms."""
        return dictation(b"ds2", first, codec=6, count=9, size=56)


def last_round_key(key: bytes) -> bytes:
    """Returns the last of the keys that AES derives from a key of 16 bytes."""
    value, constant = int.from_bytes(key), 1
    for _ in range(10):
        # The first word depends on the last one, then each word on the previous one
        word = bytes(BOX[value >> shift & 0xFF] for shift in (16, 8, 0, 24))
        value ^= (int.from_bytes(word) ^ constant << 24) << 96
        value ^= value >> 32
        value ^= value >> 64
        constant = multiply(constant, 2)
    return value.to_bytes(16)


@fixture(
    "audio/digital_speech_standard_pro_4.ds2",
    opens=dictated("ds2_qp", 9 * 256, 16, password=NAME.decode()),
)
def digital_speech_standard_pro_encrypted() -> bytes:
    """Nine null frames of 16 ms, encrypted with the password `Fixture`."""
    data = dictation(b"enc", 3, codec=6, count=9, size=56)
    digest = hashlib.sha1(NAME.ljust(16, b"\0")).digest()
    key, sound = digest[:16], b""
    for _ in range(31):
        # The bytes of each word are swapped, and each block gives the key of the next one
        block = aes_encrypt(key, zeros(16))
        sound += bytes(block[at ^ 1] for at in range(16))
        key = last_round_key(key)
    # Kind (AES with 128 bits), null salt, checksum of the password
    keys = pack("<H16x", 1) + digest[16:]
    # The end of the block is not encrypted
    return data[:0x146] + keys + data[0x146 + len(keys) : -506] + sound + data[-10:]


def openmg(version: int) -> bytes:
    """Returns a silent frame of ATRAC3, in stereo at 44.1 kHz."""
    size = 304
    # Version, size of the header, no encryption
    header = b"EA3" + pack(">BHH24x", version, 96, 0xFFFF)
    # Codec (ATRAC3), 44.1 kHz, size of a frame in words of 8 bytes
    header += pack(">I", 1 << 13 | size // 8)
    # Identifier, one band without gain, no tone, one subband, kind of its values, no value
    channel = bits((0x28, 6), (0, 2), (0, 3), (0, 5), (0, 5), (0, 1), (0, 3))
    return header.ljust(96, b"\0") + channel.ljust(size // 2, b"\0") * 2


@fixture("audio/openmg_audio_1.oma", opens=decoded(2 * 1024))
def openmg_audio() -> bytes:
    """A silent frame."""
    return openmg(1)


@fixture("audio/openmg_audio_2.oma", opens=every(decoded(2 * 1024), titled))
def openmg_audio_with_tag() -> bytes:
    """A silent frame after a tag, which is an ID3v2 one under another name."""
    return b"ea3" + tagged(openmg(3))[3:]


# Samples of a frame of the ADPCM of Nintendo, then bytes and samples of a complete block
NINTENDO_FRAME, NINTENDO_BLOCK, NINTENDO_SAMPLES = 14, 8192, 8192 * 14 // 8


def nintendo_block(kind: bytes, data: bytes, order: str) -> bytes:
    """Returns a block, whose size includes its identifier and itself."""
    data = align(zeros(8) + data, 32)
    return kind + pack(f"{order}I", len(data)) + data[8:]


def nintendo_stream(identifier: bytes, order: str, version: int) -> bytes:
    """Returns a silent frame at 8 kHz, for the 3DS and the consoles that followed it."""

    def reference(kind: int, offset: int) -> bytes:
        return pack(f"{order}HHi", kind, 0, offset)

    none = reference(0, -1)
    # Codec (ADPCM), no loop, mono, no region, samples per second
    stream = pack(f"{order}BBBBI", 2, 0, 1, 0, 8000)
    # Loop, samples, blocks, bytes and samples by block, then in the last one, with its padding
    stream += pack(f"{order}IIIII", 0, NINTENDO_FRAME, 1, NINTENDO_BLOCK, NINTENDO_SAMPLES)
    stream += pack(f"{order}III", 8, NINTENDO_FRAME, 32)
    # Bytes and samples between two states of the decoder, samples
    stream += pack(f"{order}II", 4, NINTENDO_SAMPLES) + reference(0x1F00, 24)
    # Size of a region, regions
    stream += pack(f"{order}HH", 256, 0) + none
    # Channels, then the coefficients and the state of the decoder
    channels = pack(f"{order}I", 1) + reference(0x4102, 12) + reference(0x300, 8) + zeros(46)
    # Stream, tracks, channels
    information = reference(0x4100, 24) + none + reference(0x101, 24 + len(stream))
    blocks = {
        0x4000: nintendo_block(b"INFO", information + stream + channels, order),
        0x4001: nintendo_block(b"SEEK", zeros(4), order),
        0x4002: nintendo_block(b"DATA", zeros(24 + 8), order),
    }
    table = body = b""
    for kind, block in blocks.items():
        table += reference(kind, 64 + len(body)) + pack(f"{order}I", len(block))
        body += block
    # Order of the bytes, size of the header, version, size of the file, number of blocks
    header = pack(f"{order}HHIIHH", 0xFEFF, 64, version, 64 + len(body), len(blocks), 0)
    return (identifier + header + table).ljust(64, b"\0") + body


@fixture("audio/binary_ctr_stream.bcstm", opens=decoded(NINTENDO_FRAME))
def binary_ctr_stream() -> bytes:
    """A silent frame, for the 3DS."""
    return nintendo_stream(b"CSTM", "<", 0x2020000)


@fixture("audio/binary_cafe_stream_1.bfstm", opens=decoded(NINTENDO_FRAME))
def binary_cafe_stream() -> bytes:
    """A silent frame, for the Wii U."""
    return nintendo_stream(b"FSTM", ">", 0x30000)


@fixture("audio/binary_cafe_stream_2.bfstm", opens=decoded(NINTENDO_FRAME))
def binary_cafe_stream_little_endian() -> bytes:
    """A silent frame, for the Switch."""
    return nintendo_stream(b"FSTM", "<", 0x30000)


@fixture("audio/binary_revolution_stream.brstm", opens=decoded(NINTENDO_FRAME))
def binary_revolution_stream() -> bytes:
    """A silent frame at 8 kHz, for the Wii."""

    def reference(offset: int, kind: int = 0) -> bytes:
        return pack(">BBHI", 1, kind, 0, offset)

    # Position of the samples, after the header, the two first blocks and the start of the last one
    start = 64 + 192 + 32 + 32
    # Codec (ADPCM), no loop, mono, samples per second
    stream = pack(">BBBBHH", 2, 0, 1, 0, 8000, 0)
    # Loop, samples, their position, blocks, bytes and samples by block
    stream += pack(">IIIIII", 0, NINTENDO_FRAME, start, 1, NINTENDO_BLOCK, NINTENDO_SAMPLES)
    # Bytes, samples and bytes with padding of the last block, samples and bytes between two states
    stream += pack(">IIIII", 8, NINTENDO_FRAME, 32, NINTENDO_SAMPLES, 4)
    offset = 24 + len(stream)
    references = reference(24) + reference(offset)
    # One track, whose description has a volume: this one, balance, channels and their numbers
    tracks = pack(">BBH", 1, 1, 0) + reference(offset + 12, 1)
    tracks += pack(">BBHIBBBB", 127, 64, 0, 0, 1, 0, 0, 0)
    offset += len(tracks)
    # One channel, then its description, its coefficients and the state of the decoder
    channels = pack(">Bxxx", 1) + reference(offset + 12) + reference(offset + 20) + zeros(48)
    head = references + reference(offset) + stream + tracks + channels
    # Offset of the samples from this field
    samples = pack(">I20x", 24) + zeros(8)
    blocks = [
        nintendo_block(kind, data, ">")
        for kind, data in ((b"HEAD", head), (b"ADPC", zeros(4)), (b"DATA", samples))
    ]
    table, position = b"", 64
    for block in blocks:
        table += pack(">II", position, len(block))
        position += len(block)
    # Order of the bytes, version, size of the file and of the header, number of blocks
    header = b"RSTM" + pack(">HHIHH", 0xFEFF, 0x100, position, 64, 2) + table
    return header.ljust(64, b"\0") + b"".join(blocks)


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


# Plays the program of a console, which must not be silent.
emulated = command(
    *("gst-launch-1.0", "-m", "filesrc", "location={}", "!", "typefind", "!", "gmedec"),
    *("!", "cutter", "!", "fakesink"),
    output="above=(boolean)true",
)


@fixture("audio/snes_spc700_sound_file.spc", opens=emulated)
def snes_spc700_sound_file() -> bytes:
    """A program that plays a square wave, with the whole memory of the processor (64 KiB)."""
    code, table, sound = 0x200, 0x300, 0x304
    contents = {
        # Test and control registers, as after a reset
        0xF0: b"\x0a\x80",
        # Register that starts the voices, first voice, then an endless loop
        code: b"\x8f\x4c\xf2" + b"\x8f\1\xf3" + b"\x2f\xfe",
        # Start of the sound and of its loop
        table: pack("<HH", sound, sound),
        # Range, end and loop, then 16 samples
        sound: b"\xc3" + b"\x77" * 4 + b"\x88" * 4,
    }
    memory = bytearray(1 << 16)
    for start, data in contents.items():
        memory[start : start + len(data)] = data
    # Volumes, pitch, gain, main volumes, page of the table, no echo
    values = {0: 64, 1: 64, 3: 4, 7: 127, 0x0C: 64, 0x1C: 64, 0x5D: table >> 8, 0x6C: 32}
    registers = bytes(values.get(number, 0) for number in range(128))
    # Presence of a tag, version, then the program, A, X, Y, the status and the stack
    header = b"SNES-SPC700 Sound File Data v0.30" + b"\x1a" * 3
    header += pack("<BHBBBBB2x", 30, code, 0, 0, 0, 0, 0xEF)
    # Title, game, dumper, comment and date, then the seconds to play and no fade
    header += NAME.ljust(32 + 32 + 16 + 32 + 11, b"\0") + b"1\0\0" + b"0"
    return header.ljust(256, b"\0") + memory + registers + zeros(64 + 64)


def store(value: int, register: int) -> bytes:
    """Returns the instructions of a 6502 that write a value in a register."""
    return pack("<BBBH", 0xA9, value, 0x8D, register)


@fixture("audio/nes_sound_format.nsf", opens=emulated)
def nes_sound_format() -> bytes:
    """A program that plays a square wave."""
    # First voice, shape and full volume, pitch (440 Hz) and start of the note, then the return
    code = store(1, 0x4015) + store(0xBF, 0x4000) + store(253, 0x4002) + store(0, 0x4003) + b"\x60"
    start = 0x8000
    # Version, songs, first one, addresses of the code, of what starts the song and of what each
    # frame calls, which is only the return
    header = b"NESM\x1a" + pack("<BBBHHH", 1, 1, 1, start, start, start + len(code) - 1)
    # Title, unknown author and copyright
    header += b"".join(text.ljust(32, b"\0") for text in (NAME, b"<?>", b"<?>"))
    # Microseconds by frame for NTSC, no bank, the same for PAL, NTSC only, no other sound chip
    header += pack("<H8xHBB4x", 16_666, 20_000, 0, 0)
    return header + code


def sid_player(kind: str) -> Reader:
    """Returns a reader that plays a second of a tune of a kind and counts its periods."""
    return bun(
        'import { SidAudioEngine } from "libsidplayfp-wasm@1.3.0";'
        "const player = new SidAudioEngine({ stereo: false });"
        "await player.loadSidBuffer(new Uint8Array(await Bun.file(path).arrayBuffer()));"
        "const sound = await player.renderSeconds(1);"
        "const periods = sound.filter((value, index) => sound[index - 1] < 0 && value >= 0);"
        "const { format, infoStrings } = player.getTuneInfo();"
        "console.log(format, infoStrings[0], periods.length);",
        f"({kind}) Fixture 436\n",
    )


def sid_tune(identifier: bytes, played: bool) -> bytes:
    """Returns a program for the Commodore 64 that plays a triangle wave at 436 Hz.

    `played` tells whether the player calls a part of the program for each frame.
    """
    start = 0x1000
    # Full volume, constant envelope, high byte of the pitch, start of the wave, then the return
    code = store(0x0F, 0xD418) + store(0xF0, 0xD406) + store(0x1D, 0xD401) + store(0x11, 0xD404)
    code += b"\x60"
    # Version, offset of the program, which starts with its own address, address of what starts the
    # song and of what each frame calls, which is only the return
    header = identifier + pack(">HHHHH", 2, 124, 0, start, (start + len(code) - 1) * played)
    # Songs, first one, frames of the screen as the clock
    header += pack(">HHI", 1, 1, 0)
    # Title, unknown author and copyright
    header += b"".join(text.ljust(32, b"\0") for text in (NAME, b"<?>", b"<?>"))
    # Flags (PAL, first version of the chip), no free memory to announce, no other chip
    header += pack(">HBBBB", 1 << 2 | 1 << 4, 0, 0, 0, 0)
    return header + pack("<H", start) + code


@fixture("audio/sid_tune_1.sid", opens=sid_player("PSID"))
def sid_tune_for_players() -> bytes:
    """A note, for the players that only emulate what a tune needs."""
    return sid_tune(b"PSID", True)


@fixture("audio/sid_tune_2.sid", opens=sid_player("RSID"))
def sid_tune_for_the_computer() -> bytes:
    """A note, for the computer itself or its complete emulators."""
    return sid_tune(b"RSID", False)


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


@fixture(
    "audio/supercollider_synth_definition.scsyndef",
    opens=python(
        "from supriya.ugens import decompile_synthdefs;"
        "(definition,) = decompile_synthdefs(open(path, 'rb').read());"
        "print(*str(definition).split())",
        "supriya",
        output="name: Fixture ugens: - SinOsc.ar: frequency: 440.0 phase: 0.0"
        " - Out.ar: bus: 0.0 source[0]: SinOsc.ar[0]\n",
    ),
)
def supercollider_synth_definition() -> bytes:
    """A sine wave at 440 Hz, which goes to the first output, in the version 2 of the format."""

    def text(value: bytes) -> bytes:
        return bytes([len(value)]) + value

    def unit(name: bytes, inputs: list[tuple[int, int]], outputs: int) -> bytes:
        """Returns a unit whose inputs are outputs of other ones, or constants of the unit -1."""
        # Rate (audio), numbers of inputs and outputs, no option, then the rate of each output
        header = text(name) + pack(">BIIH", 2, len(inputs), outputs, 0)
        return header + b"".join(pack(">ii", *item) for item in inputs) + b"\2" * outputs

    # Number of constants and their values, no parameter and none of their names, number of units
    definition = text(NAME) + pack(">IffIII", 2, 440, 0, 0, 0, 2)
    # Pitch and phase of the wave, then first output and signal
    definition += unit(b"SinOsc", [(-1, 0), (-1, 1)], 1) + unit(b"Out", [(-1, 1), (0, 0)], 0)
    # Version, number of definitions, then no variant
    return b"SCgf" + pack(">IH", 2, 1) + definition + zeros(2)


@fixture(
    "audio/downloadable_sounds.dls",
    opens=python(
        "import fluidsynth; synth = fluidsynth.Synth(samplerate=8000.0); bank = synth.sfload(path);"
        "synth.program_select(0, bank, 0, 0); synth.noteon(0, 83, 127);"
        "print(synth.sfpreset_name(bank, 0, 0), synth.get_samples(800).max() > 1000)",
        "pyfluidsynth",
        output="Fixture True\n",
    ),
)
def downloadable_sounds() -> bytes:
    """An instrument that repeats a period of a triangle wave."""

    def list_(kind: bytes, *chunks: bytes) -> bytes:
        return riff_chunk(b"LIST", kind + b"".join(chunks))

    # Lowest and highest keys, velocities, no option, no exclusive group
    region = riff_chunk(b"rgnh", pack("<6H", 0, 127, 0, 127, 0, 0))
    # No option, no phase group, first channel, number of the wave
    region += riff_chunk(b"wlnk", pack("<HHII", 0, 0, 1, 0))
    # Number of regions, bank, program
    instrument = riff_chunk(b"insh", pack("<III", 1, 0, 0))
    instrument += list_(b"lrgn", list_(b"rgn ", region))
    instrument += list_(b"INFO", riff_chunk(b"INAM", NAME + b"\0"))
    # Size, key of the original pitch (B5), no correction, no gain, no option, one loop
    pitch = pack("<IHhiII", 20, 83, 0, 0, 0, 1)
    # Its size, type (forward), start and length
    pitch += pack("<IIII", 16, 0, 0, len(TRIANGLE))
    samples = bytes(128 + 32 * sample for sample in TRIANGLE)
    wave = wave_format() + riff_chunk(b"data", samples) + riff_chunk(b"wsmp", pitch)
    # Number of instruments, then the size of the header and the number of waves, their positions
    return riff(
        b"DLS ",
        riff_chunk(b"colh", pack("<I", 1)),
        list_(b"lins", list_(b"ins ", instrument)),
        riff_chunk(b"ptbl", pack("<III", 8, 1, 0)),
        list_(b"wvpl", list_(b"wave", wave)),
    )
