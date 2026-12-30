"""Videos."""

import base64
from time import gmtime

from ciphers import aes_encrypt
from containers import (
    CREATOR,
    DATE,
    MATRIX,
    MEDIA_HEADERS,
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
    png,
    riff,
    riff_chunk,
    visual_entry,
    zeros,
    zlib_stream,
)
from readers import command, every, python
from registry import Reader, fixture


def decoded(container: str, *streams: str) -> Reader:
    """Returns a reader that decodes every stream of a file with FFmpeg.

    `container` starts the name of the format of the file, and each of the `streams` gives a codec,
    the size of its pictures and their number. The programs of a broadcast come before them.
    """
    entries = "stream=codec_name,width,height,nb_read_frames:format=format_name"
    entries = f"program=program_num,pmt_pid:{entries}"
    options = ["-v", "error", "-fflags", "discardcorrupt", "-count_frames"]
    options += ["-show_entries", entries, "-of", "compact=p=0:nk=1"]
    return command("ffprobe", *options, "{}", output="\n".join([*streams, container]), quiet=True)


def described(output: str, *fields: str) -> Reader:
    """Returns a reader that looks with MediaInfo for these fields of the last track of a file."""
    values = ", ".join(f"track.{field}" for field in fields)
    code = "from pymediainfo import MediaInfo; track = MediaInfo.parse(path).tracks[-1]"
    return python(f"{code}; print({values})", "pymediainfo", output=output)


def mpeg_video(version: int) -> bytes:
    """Returns an MPEG-1 or MPEG-2 video of one gray picture of 16 by 16 pixels."""
    # Width, height, square pixels, 25 pictures per second, rate, marker, buffer, limits, tables
    sequence = b"\0\0\1\xb3" + bits(
        (16, 12), (16, 12), (1, 4), (3, 4), (2500, 18), (1, 1), (20, 10), (2 - version, 1), (0, 2)
    )
    # Number, type (intra), delay of the buffer (variable)
    picture = b"\0\0\1\0" + bits((0, 10), (1, 3), (0xFFFF, 16), (0, 1))
    if version == 2:
        # Identifier, main profile and level, progressive, 4:2:0, extensions of the rate and so on
        sequence += b"\0\0\1\xb5" + bits((1, 4), (0x48, 8), (1, 1), (1, 2), (1, 17), (0, 16))
        # Identifier, no motion vector, precision, frame, frame prediction, progressive
        picture += b"\0\0\1\xb5" + bits((8, 4), (0xFFFF, 16), (0, 2), (3, 2), (0b0100000110, 10))
    # Time code with its marker, closed group
    group = b"\0\0\1\xb8" + bits((1 << 12, 25), (1, 1), (0, 1))
    # Four blocks of luminance and two of chrominance, without any difference or coefficient
    blocks = [(0b10010, 5)] * 4 + [(0b0010, 4)] * 2
    # Scale, then a macroblock: next address, type (intra)
    slice_ = b"\0\0\1\1" + bits((1, 5), (0, 1), (1, 1), (1, 1), *blocks)
    return sequence + group + picture + slice_ + b"\0\0\1\xb7"


def mpeg4_visual() -> tuple[bytes, bytes]:
    """Returns the headers and the picture of an MPEG-4 Visual stream: 16 by 16 gray pixels."""
    # Simple profile at level 0, visual object (video), video object
    headers = b"\0\0\1\xb0\x08" + b"\0\0\1\xb5\x09" + b"\0\0\1\0"
    # Random access, type (simple), version, square pixels, control, shape (rectangle), marker
    layer = [(0, 1), (1, 8), (0, 1), (1, 4), (0, 1), (0, 2), (1, 1)]
    # Units per second, marker, fixed rate, then width and height between markers
    layer += [(25, 16), (1, 1), (0, 1), (1, 1), (16, 13), (1, 1), (16, 13), (1, 1)]
    # No interlacing, overlap, sprite, complexity, resynchronization, partition or scalability
    layer += [(0b010001100, 9), (0, 1)]
    headers += b"\0\0\1\x20" + bits(*layer, filler=1)
    # Type (intra), seconds, marker, units, marker, coded, threshold, quantizer
    picture = [(0, 2), (0, 1), (1, 1), (0, 5), (1, 1), (1, 1), (0, 3), (1, 5)]
    # Macroblock (intra) without prediction, whose blocks have no coefficient
    picture += [(1, 1), (0, 1), (0b0011, 4)]
    # Four blocks of luminance and two of chrominance, whose averages do not change
    picture += [(0b011, 3)] * 4 + [(0b11, 2)] * 2
    return headers, b"\0\0\1\xb6" + bits(*picture, (0, 1), filler=1)


def raw_video(*settings: bytes) -> bytes:
    """Returns a Matroska file of one raw picture of 2 by 2 pixels."""
    # Width, height, color space
    size = element("B0", b"\2") + element("BA", b"\2") + element("2EB524", b"Y800")
    # Type (video), codec
    track = element("83", b"\1") + element("86", b"V_UNCOMPRESSED")
    return matroska(b"matroska", track + element("E0", *settings, size), zeros(4))


@fixture("video/matroska_video.mkv", opens=decoded("matroska", "rawvideo|2|2|1"))
def matroska_video() -> bytes:
    """One raw picture of 2 by 2 pixels."""
    return raw_video()


@fixture("video/matroska3d_video.mk3d", opens=decoded("matroska", "rawvideo|2|2|1"))
def matroska3d_video() -> bytes:
    """One raw picture of 2 by 2 pixels, whose halves are for the left eye and the right one."""
    # Layout (side by side)
    return raw_video(element("53B8", b"\1"))


@fixture("video/mpeg4_part14_video.mp4", opens=decoded("mov", "png|1|1|1"))
def mpeg4_part14_video() -> bytes:
    """One picture of one pixel, encoded as PNG."""
    entry = visual_entry(b"mp4v", elementary_stream(0x6D, 4))
    return movie([b"isom"], b"vide", entry, png())


def chunks(kind: bytes, *content: bytes) -> bytes:
    """Returns a list of RIFF chunks."""
    return riff_chunk(b"LIST", kind + b"".join(content))


@fixture("video/audio_video_interleave.avi", opens=decoded("avi", "rawvideo|1|1|1"))
def audio_video_interleave() -> bytes:
    """One raw picture of one pixel."""
    picture = zeros(4)
    # Microseconds per picture, bytes per second, padding, flags (index), pictures, first one,
    # streams, largest chunk, width, height
    header = pack("<10I", 1_000_000, 4, 0, 0x10, 1, 0, 1, 4, 1, 1) + zeros(16)
    # Flags, priority, first picture, seconds per unit, units per second, start, length, largest
    # chunk, quality (default), size of the samples (variable), position and size of the pictures
    stream = b"vidsDIB " + pack("<9Ii4h", 0, 0, 0, 1, 1, 0, 1, 4, 0xFFFFFFFF, 0, 0, 0, 1, 1)
    # Size of the header, width, height, planes, depth, compression, size, resolution, colors
    bitmap = pack("<IiiHHIIiiII", 40, 1, 1, 1, 24, 0, 4, 0, 0, 0, 0)
    description = chunks(b"strl", riff_chunk(b"strh", stream), riff_chunk(b"strf", bitmap))
    return riff(
        b"AVI ",
        chunks(b"hdrl", riff_chunk(b"avih", header), description),
        chunks(b"movi", riff_chunk(b"00db", picture)),
        # Flags (key picture), offset in the list, size
        riff_chunk(b"idx1", b"00db" + pack("<III", 0x10, 4, len(picture))),
    )


@fixture("video/actions_media_video.amv", opens=decoded("avi", "amv|16|16|1", "adpcm_ima_amv|1"))
def actions_media_video() -> bytes:
    """One gray picture of 16 by 16 pixels, and 1/30 second of silence.

    The players of this format ask for null sizes and headers where AVI has true ones.
    """
    rate, speed = 22050, 30

    def unsized(kind: bytes, *content: bytes) -> bytes:
        return kind[:4] + zeros(4) + kind[4:] + b"".join(content)

    # Microseconds per picture, width, height, pictures per second, unit, duration
    header = pack("<I", 1_000_000 // speed) + zeros(28) + pack("<6I", 16, 16, speed, 1, 0, 0)
    # Format (PCM), channels, samples and bytes per second, alignment, bits per sample
    sound = pack("<HHIIHHI", 1, 1, rate, 2 * rate, 2, 16, 0)
    video = [riff_chunk(b"strh", zeros(56)), riff_chunk(b"strf", zeros(36))]
    audio = [riff_chunk(b"strh", zeros(48)), riff_chunk(b"strf", sound)]
    # JPEG without its headers: four blocks of luminance and two of chrominance, which keep their
    # average (00) and have no other coefficient (1010 and 00)
    picture = b"\xff\xd8" + bits(*[(0b001010, 6)] * 4, (0, 8)) + b"\xff\xd9"
    # First sample, step, number of samples of 4 bits
    samples = rate // speed
    silence = pack("<HHI", 0, 0, samples) + zeros((samples + 1) // 2)
    return (
        unsized(
            b"RIFFAMV ",
            unsized(
                b"LISThdrl",
                riff_chunk(b"amvh", header),
                unsized(b"LISTstrl", *video),
                unsized(b"LISTstrl", *audio),
            ),
            unsized(b"LISTmovi", riff_chunk(b"00dc", picture), riff_chunk(b"01wb", silence)),
        )
        + b"AMV_END_"
    )


def flic(kind: int, width: int, height: int, speed: int) -> bytes:
    """Returns an animation of one black picture."""

    def frame(*content: bytes) -> bytes:
        data = b"".join(content)
        # Size, type, number of chunks
        return pack("<IHH", 16 + len(data), 0xF1FA, len(content)) + zeros(8) + data

    black = frame(pack("<IH", 6, 13))
    # The empty frame goes from the last picture back to the first one
    frames = black + frame()
    # Size, type, frames, width, height, depth, flags (complete file), delay
    header = pack("<IHHHHHHI", 128 + len(frames), kind, 1, width, height, 8, 3, speed)
    if kind == 0xAF12:
        # Aspect ratio, offsets of the first two frames
        header = header.ljust(38, b"\0") + pack("<HH", 1, 1)
        header = header.ljust(80, b"\0") + pack("<II", 128, 128 + len(black))
    return header.ljust(128, b"\0") + frames


@fixture("video/autodesk_animator.fli", opens=decoded("flic", "flic|320|200|2"))
def autodesk_animator() -> bytes:
    """One black picture of 320 by 200 pixels, the only size that this format allows."""
    return flic(0xAF11, 320, 200, 70)


@fixture("video/autodesk_animator_pro.flc", opens=decoded("flic", "flic|1|1|2"))
def autodesk_animator_pro() -> bytes:
    """One black picture of one pixel."""
    return flic(0xAF12, 1, 1, 1000)


@fixture("video/flash_video.flv", opens=decoded("flv", "flashsv|1|1|1"))
def flash_video() -> bytes:
    """One picture of one pixel, encoded as screen video, after the metadata."""

    def tag(kind: int, data: bytes) -> bytes:
        """Returns a tag, whose time and stream are null, and then its size."""
        content = bytes([kind]) + len(data).to_bytes(3) + zeros(7) + data
        return content + pack(">I", len(content))

    properties = {b"duration": 1, b"width": 1, b"height": 1, b"videocodecid": 3}
    # Name, type (array), number of properties
    metadata = b"\2\0\x0aonMetaData\x08" + pack(">I", len(properties))
    for name, value in properties.items():
        metadata += pack(">H", len(name)) + name + pack(">Bd", 0, value)
    block = zlib_stream(zeros(3))
    # Key picture in screen video, blocks of 16 pixels and width, then height, size of the block
    picture = b"\x13" + pack(">HHH", 1, 1, len(block)) + block
    # Version, flags (video), size of the header, size of the tag before the first one
    header = b"FLV\1\1" + pack(">II", 9, 0)
    return header + tag(18, metadata + b"\0\0\x09") + tag(9, picture)


def table(values: dict[bytes, bytes]) -> bytes:
    """Returns the variables of a Silicon Graphics movie or of one of its tracks."""
    entries = b"".join(
        name.ljust(16, b"\0") + pack(">I", len(value) + 1) + value + b"\0"
        for name, value in values.items()
    )
    return pack(">III", 0, len(values), 0) + entries


@fixture("video/silicon_graphics_movie_1.sgi", opens=decoded("mv", "rawvideo|1|1|1"))
def silicon_graphics_movie() -> bytes:
    """One raw picture of one pixel, in version 3 of the format."""
    header = b"MOVI" + pack(">II", 3, 0) + table({b"__NUM_I_TRACKS": b"1", b"__NUM_A_TRACKS": b"0"})
    # Compression 2 is none
    header += table(
        {
            b"__DIR_COUNT": b"1",
            b"COMPRESSION": b"2",
            b"WIDTH": b"1",
            b"HEIGHT": b"1",
            b"FPS": b"1.0",
        }
    )
    # Offset and size of the picture
    return header + pack(">IIII", len(header) + 16, 4, 0, 0) + zeros(4)


@fixture("video/silicon_graphics_movie_2.sgi", opens=decoded("mv", "rawvideo|1|1|1"))
def silicon_graphics_movie_2() -> bytes:
    """One raw picture of one pixel, in version 2 of the format."""
    # Version, width, height, pictures per second, no sound
    header = b"MOVI" + pack(">HHH", 2, 1, 1) + zeros(6) + pack(">dHH", 1, 2, 1)
    # Pictures, compression (none), width, height
    header += pack(">IIII", 1, 2, 1, 1) + pack(">III", 4, 2, 1) + zeros(24)
    # Title, comment, then offset, size of the sound and size of the picture
    header += b"Fixture".ljust(512, b"\0")
    return header + pack(">IIIII", len(header) + 20, 0, 4, 0, 0) + zeros(4)


@fixture("video/mtv.mtv", opens=decoded("mtv", "rawvideo|1|1|1", "mp3|19"))
def mtv() -> bytes:
    """One raw picture of one pixel, after half a second of silence.

    The header takes 512 bytes, and the sound is in blocks of 512 bytes.
    """
    # Frames of MPEG-2 layer 3 at 8 kbit/s and 22,050 Hz, on one channel, with or without padding
    frames = (b"\xff\xf3\x12\xc0" + zeros(23)) * 6 + (b"\xff\xf3\x10\xc0" + zeros(22)) * 13
    sound = zeros(12) + frames
    picture = zeros(2)
    # Size of the file, number of segments
    header = b"AMV" + pack("<II", 512 + len(sound + picture), 1)
    # Bits per second (in thousands), color format, depth, width, height, size of the picture
    header = header.ljust(43, b"\0") + b"MP3" + pack("<H3xBHHH", 8, 16, 1, 1, len(picture))
    # Blocks of sound per picture
    header += zeros(4) + pack("<H", 1)
    return header.ljust(512, b"\0") + sound + picture


# Time zero, by groups of bits that a marker follows
CLOCK = [(0, 3), (1, 1), (0, 15), (1, 1), (0, 15), (1, 1)]


def stream_packet(kind: int, data: bytes) -> bytes:
    """Returns a packet of an MPEG stream."""
    return b"\0\0\1" + bytes([kind]) + pack(">H", len(data)) + data


def program_stream(version: int) -> bytes:
    """Returns an MPEG-1 or MPEG-2 program stream of one picture."""
    # Rate, in units of 50 bytes per second, and size of the buffer, in kilobytes
    rate, size = (2520, 22), (1 << 13 | 46, 14)
    time = bits((2, 4), *CLOCK)
    if version == 1:
        pack_header = time + bits((1, 1), rate, (1, 1))
        packet_header = bits((1, 2), size) + time
    else:
        # Clock with its extension, rate, markers, no stuffing
        pack_header = bits((1, 2), *CLOCK, (0, 9), (1, 1), rate, (3, 2), (0b11111000, 8))
        # Flags (time, extension), size, time, flags (buffer)
        packet_header = b"\x80\x81\x08" + time + b"\x1e" + bits((1, 2), size)
    # Rate between markers, no sound, flags (locked clocks), one video, reserved bits
    system = bits((1, 1), rate, (1, 1), (0, 6), (0b00111, 5), (1, 5), (0xFF, 8))
    system += b"\xe0" + bits((3, 2), size)
    video = stream_packet(0xE0, packet_header + mpeg_video(version))
    return b"\0\0\1\xba" + pack_header + stream_packet(0xBB, system) + video + b"\0\0\1\xb9"


@fixture("video/mpeg12_video_1.mpg", opens=decoded("mpeg", "mpeg1video|16|16|1"))
def mpeg1_program_stream() -> bytes:
    """One gray picture of 16 by 16 pixels, in an MPEG-1 program stream."""
    return program_stream(1)


@fixture("video/mpeg12_video_2.mpg", opens=decoded("mpeg", "mpeg2video|16|16|1"))
def mpeg2_program_stream() -> bytes:
    """One gray picture of 16 by 16 pixels, in an MPEG-2 program stream."""
    return program_stream(2)


@fixture("video/mpeg12_video_3.mpg", opens=decoded("mpegvideo", "mpeg1video|16|16|1"))
def mpeg1_elementary_stream() -> bytes:
    """One gray picture of 16 by 16 pixels, in an MPEG-1 stream without any container."""
    return mpeg_video(1)


@fixture("video/advanced_video_coding.h264", opens=decoded("h264", "h264|16|16|1"))
def advanced_video_coding() -> bytes:
    """One gray picture of 16 by 16 pixels, in an H.264 stream without any container.

    The codes 1, 010, 011 and 00100 stand for the numbers from 0 to 3.
    """
    # Kind (parameters of the sequence), constrained baseline profile, level 1. Then identifier,
    # bits of the picture numbers minus 4, order (that of the stream), no reference, no gap, width
    # and height minus 1 in macroblocks, whole pictures, no option, end
    sequence = b"\x67\x42\xc0\x0a" + bits(
        (1, 1), (1, 1), (0b011, 3), (1, 1), (0, 1), (1, 1), (1, 1), (1, 1), (0, 3), (1, 1)
    )
    # Kind (parameters of the picture), its identifier and that of the sequence, codes of variable
    # size, one group of slices, one reference in each list, no weight, default quantizers, no
    # option, end
    picture = b"\x68" + bits((0b11, 2), (0, 2), (0b111, 3), (0, 3), (0b111, 3), (0, 3), (1, 1))
    # First macroblock, type (intra), parameters, number, identifier, no option, same quantizer
    slice_ = [(1, 1), (0b011, 3), (1, 1), (0, 4), (1, 1), (0, 2), (1, 1)]
    # Macroblock whose luminance and chrominance are the average of the neighbors, which is gray
    # without any, same quantizer, no coefficient, end
    slice_ += [(0b00100, 5), (1, 1), (1, 1), (1, 1), (1, 1)]
    # One more null byte comes before the parameters
    return b"\0\0\0\1" + sequence + b"\0\0\0\1" + picture + b"\0\0\1\x65" + bits(*slice_)


def transport_packets(count: int) -> list[bytes]:
    """Returns the packets of a transport stream of one MPEG-2 picture, null ones being the last."""
    program, video = 0x100, 0x1011

    def section(kind: int, identifier: int, content: bytes) -> bytes:
        """Returns a table, after the null offset of its start."""
        # Type, size, identifier, version (current), number of the section and of the last one
        data = pack(">BHHBBB", kind, 0xB000 | len(content) + 9, identifier, 0xC1, 0, 0) + content
        return b"\0" + data + pack(">I", crc(data, 32, 0x04C11DB7, 0xFFFFFFFF))

    def packet(identifier: int, data: bytes) -> bytes:
        # Start of a unit and identifier of the stream, content (data only) and counter
        return b"\x47" + pack(">HB", 0x4000 | identifier, 0x10) + data.ljust(184, b"\xff")

    programs = section(0, 1, pack(">HH", 1, 0xE000 | program))
    # Stream of the clock, registration that Blu-ray asks for, type (MPEG-2), stream
    streams = pack(">HHBB4s", 0xE000 | video, 0xF006, 5, 4, b"HDMV")
    streams += pack(">BHH", 2, 0xE000 | video, 0xF000)
    # Flags (time), size, time
    picture = stream_packet(0xE0, b"\x80\x80\5" + bits((2, 4), *CLOCK) + mpeg_video(2))
    # Flags (random access, clock), clock, filler
    adaptation = (b"\x50" + bits((0, 33), (63, 6), (0, 9))).ljust(183 - len(picture), b"\xff")
    # The content is a filler and then data
    start = b"\x47" + pack(">HBB", 0x4000 | video, 0x30, len(adaptation))
    packets = [packet(0, programs), packet(program, section(2, 1, streams))]
    packets.append(start + adaptation + picture)
    return packets + [b"\x47\x1f\xff\x10" + b"\xff" * 184] * (count - len(packets))


# Reads the number of the program and of its table, then its stream, which is listed twice
broadcast = decoded("mpegts", "1|256", *["mpeg2video|16|16|1"] * 2)


@fixture("video/mpeg2_transport_stream.ts", opens=broadcast)
def mpeg2_transport_stream() -> bytes:
    """One gray picture of 16 by 16 pixels.

    Programs recognize this format by the distance between its packets, so they need several ones.
    """
    return b"".join(transport_packets(16))


@fixture("video/bdav_mpeg2_transport_stream.m2ts", opens=broadcast)
def bdav_mpeg2_transport_stream() -> bytes:
    """One gray picture of 16 by 16 pixels.

    Blu-ray makes these streams of units of 32 packets of 192 bytes.
    """
    # The time of arrival of each packet counts the ticks of a clock at 27 MHz
    return b"".join(
        pack(">I", 1200 * index) + packet for index, packet in enumerate(transport_packets(32))
    )


def vp8_picture() -> bytes:
    """Returns a gray picture of one pixel, encoded with VP8."""
    # Null bytes stand for null values and for the first choice of each decision: all the settings,
    # then the averages of the 16 blocks of luminance and of the chrominance, and no coefficient
    settings, coefficients = zeros(10), zeros(8)
    # Size of the settings, picture shown, version, key picture
    picture = (len(settings) << 5 | 1 << 4).to_bytes(3, "little")
    # Start code, width, height
    return picture + b"\x9d\x01\x2a" + pack("<HH", 1, 1) + settings + coefficients


@fixture("video/webm.webm", opens=decoded("matroska", "vp8|1|1|1"))
def webm() -> bytes:
    """One gray picture of one pixel, encoded with VP8."""
    track = element("83", b"\1") + element("86", b"V_VP8")
    track += element("E0", element("B0", b"\1"), element("BA", b"\1"))
    return matroska(b"webm", track, vp8_picture())


@fixture("video/ogg_media.ogm", opens=decoded("ogg", "mpeg4|16|16|1"))
def ogg_media() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with MPEG-4 Visual."""
    # Type of packet (header), type of stream, codec, size of the header, duration of a picture
    # in units of 100 ns, pictures per duration, default length, buffer, depth, width, height
    header = b"\1video\0\0\0XVID" + pack("<IQQIIHHII", 52, 10_000_000, 1, 1, 4096, 24, 0, 16, 16)
    # Type of packet (comments), no vendor, no comment, end
    comments = b"\3vorbis" + zeros(8) + b"\1"
    # Type of packet (key picture)
    return ogg([header, comments, b"\x08" + b"".join(mpeg4_visual())])


def visual_movie(*brands: bytes) -> bytes:
    """Returns a movie of one gray picture of 16 by 16 pixels, encoded with MPEG-4 Visual."""
    headers, picture = mpeg4_visual()
    entry = visual_entry(b"mp4v", elementary_stream(0x20, 4, headers), size=16)
    return movie(list(brands), b"vide", entry, picture)


visual = decoded("mov", "mpeg4|16|16|1")


@fixture("video/apple_itunes_video.m4v", opens=visual)
def apple_itunes_video() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with MPEG-4 Visual."""
    return visual_movie(b"M4V ", b"mp42", b"isom")


@fixture("video/sony_movie.mqv", opens=visual)
def sony_movie() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with MPEG-4 Visual."""
    return visual_movie(b"mqt ", b"qt  ")


@fixture("video/third_generation_partnership_project.3gp", opens=visual)
def third_generation_partnership_project() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with MPEG-4 Visual."""
    return visual_movie(b"3gp5", b"3gp4", b"isom")


@fixture("video/third_generation_partnership_project2.3g2", opens=visual)
def third_generation_partnership_project2() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with MPEG-4 Visual."""
    return visual_movie(b"3g2a", b"isom")


@fixture("video/flash_mp4_video.f4v", opens=decoded("mov", "png|1|1|1"))
def flash_mp4_video() -> bytes:
    """One picture of one pixel, encoded as PNG."""
    return movie([b"f4v ", b"isom", b"mp42"], b"vide", visual_entry(b"png "), png())


@fixture(
    "video/flash_mp4_protected_video.f4p",
    incomplete="the key, which an Adobe Access server must give",
)
def flash_mp4_protected_video() -> bytes:
    """One picture of one pixel, encoded as PNG and encrypted."""

    def versioned(kind: bytes, version: int, *content: bytes) -> bytes:
        return full_box(kind, version << 24, *content)

    # Algorithm and size of the key, then what the server needs to give it
    encryption = versioned(b"aeib", 1, b"AES-CBC\0\x10")
    key = versioned(b"akey", 1, box(b"flxs", base64.b64encode(CREATOR.encode()) + b"\0"))
    header = versioned(b"ahdr", 2, versioned(b"aprm", 1, encryption, key))
    # Only some samples are encrypted, reserved byte, size of the initialization vectors
    units = versioned(b"adaf", 0, b"\x80\0\x10")
    scheme = box(b"schi", versioned(b"adkm", 1, header, units))
    protection = box(b"sinf", box(b"frma", b"png "), versioned(b"schm", 1, b"adkm\0\0\0\1"), scheme)

    vector = CREATOR.encode().ljust(16, b"\0")
    # Encrypted sample
    sample, picture = b"\x80" + vector, png()
    padding = 16 - len(picture) % 16
    picture += bytes([padding]) * padding
    for at in range(0, len(picture), 16):
        mixed = bytes(a ^ b for a, b in zip(vector, picture[at : at + 16], strict=True))
        vector = aes_encrypt(CREATOR.encode().ljust(16, b"\0"), mixed)
        sample += vector
    return movie([b"f4p ", b"isom", b"mp42"], b"vide", visual_entry(b"encv", protection), sample)


def quicktime(start: bytes, data_first: bool = False) -> bytes:
    """Returns a QuickTime movie of one picture of one pixel, encoded as PNG, after other atoms.

    Unlike the formats that come from it, QuickTime names the kinds of its handlers and describes
    how the media are accessed.
    """
    data = box(b"mdat", png())

    def handler(kind: bytes, subtype: bytes) -> bytes:
        return full_box(b"hdlr", 0, kind, subtype, zeros(13))

    def movie_atom(offset: int) -> bytes:
        table = box(
            b"stbl",
            full_box(b"stsd", 0, pack(">I", 1), visual_entry(b"png ")),
            full_box(b"stts", 0, pack(">III", 1, 1, 1)),
            full_box(b"stsc", 0, pack(">IIII", 1, 1, 1, 1)),
            full_box(b"stsz", 0, pack(">II", len(data) - 8, 1)),
            full_box(b"stco", 0, pack(">II", 1, offset)),
        )
        location = box(b"dinf", full_box(b"dref", 0, pack(">I", 1), full_box(b"url ", 1)))
        access = MEDIA_HEADERS[b"vide"] + handler(b"dhlr", b"url ") + location
        # Dates, units per second, duration, language (undetermined), quality
        media = full_box(b"mdhd", 0, pack(">IIIIHH", 0, 0, 1, 1, 0x55C4, 0))
        media += handler(b"mhlr", b"vide") + box(b"minf", access, table)
        # Dates, identifier, duration, layer, group, volume, matrix, width and height
        track = pack(">IIIII", 0, 0, 1, 0, 1) + zeros(16) + MATRIX + pack(">II", 0x10000, 0x10000)
        track = full_box(b"tkhd", 15, track) + box(b"mdia", media)
        # Dates, units per second, duration, speed, volume, matrix, times, next identifier
        header = pack(">IIIIIH", 0, 0, 1, 1, 0x10000, 0x100) + zeros(10) + MATRIX
        header = full_box(b"mvhd", 0, header, zeros(24), pack(">I", 2))
        return box(b"moov", header, box(b"trak", track))

    if data_first:
        return start + data + movie_atom(len(start) + 8)
    return start + movie_atom(len(start) + len(movie_atom(0)) + 8) + data


@fixture("video/apple_quicktime_1.mov", opens=decoded("mov", "png|1|1|1"))
def apple_quicktime() -> bytes:
    """One picture of one pixel, encoded as PNG."""
    # The version of the format is its year and its month
    return quicktime(box(b"ftyp", b"qt  ", pack(">I", 0x20160900), b"qt  "))


@fixture("video/apple_quicktime_2.mov", opens=decoded("mov", "png|1|1|1"))
def apple_quicktime_with_preview() -> bytes:
    """One picture of one pixel, encoded as PNG, after a black pixel that shows the movie."""
    # Date since 1904, version, first atom that holds a picture
    preview = box(b"pnot", pack(">IH4sH", DATE + 2_082_844_800, 0, b"PICT", 1))
    frame = pack(">4h", 0, 0, 1, 1)
    # Version, painted rectangle, end
    commands = b"\x11\1\x31" + frame + b"\xff"
    return quicktime(preview + box(b"PICT", pack(">H", 10 + len(commands)) + frame + commands))


@fixture("video/apple_quicktime_3.mov", opens=decoded("mov", "png|1|1|1"))
def apple_quicktime_without_brand() -> bytes:
    """One picture of one pixel, encoded as PNG, as before the format had a list of brands."""
    return quicktime(b"")


@fixture("video/apple_quicktime_4.mov", opens=decoded("mov", "png|1|1|1"))
def apple_quicktime_with_data_first() -> bytes:
    """One picture of one pixel, encoded as PNG, before its description, as cameras do."""
    return quicktime(b"", data_first=True)


@fixture("video/motion_jpeg2000.mj2", opens=decoded("mov", "jpeg2000|1|1|1"))
def motion_jpeg2000() -> bytes:
    """One gray picture of one pixel, encoded with JPEG 2000."""

    def segment(marker: int, data: bytes) -> bytes:
        return pack(">HH", marker, len(data) + 2) + data

    # Capabilities, size and position of the picture and of its tiles, then three components: depth
    # (8 bits) and distances between their samples
    stream = b"\xff\x4f" + segment(
        0xFF51, pack(">H8IH", 0, 1, 1, 0, 0, 1, 1, 0, 0, 3) + b"\7\1\1" * 3
    )
    # Style, order, layers, color transform, levels, blocks (64 by 64), passes, wavelet (exact)
    stream += segment(0xFF52, pack(">BBHBBBBBB", 0, 0, 1, 0, 0, 4, 4, 0, 1))
    # Guard bits without quantization, dynamic range
    stream += segment(0xFF5C, b"\x40\x40")
    # Tile, size with this header, part of the tile, number of parts, then an empty packet for each
    # component and the end
    stream += segment(0xFF90, pack(">HIBB", 0, 17, 0, 1)) + b"\xff\x93" + zeros(3) + b"\xff\xd9"
    # Height, width, components, depth, compression, known color space, no property right
    header = box(b"ihdr", pack(">IIHBBBB", 1, 1, 3, 7, 7, 0, 0))
    # Method, precedence, approximation, color space (sRGB)
    header += box(b"colr", pack(">BBBI", 1, 0, 0, 16))
    sample = box(b"jp2c", stream)
    entry = visual_entry(b"mjp2", box(b"jp2h", header))
    content = movie([b"mjp2", b"mj2s"], b"vide", entry, sample)
    # The signature moves the sample, whose offset is the last value of its description
    signature = box(b"jP  ", b"\r\n\x87\n")
    at = len(content) - len(sample) - 12
    offset = int.from_bytes(content[at : at + 4]) + len(signature)
    return signature + content[:at] + pack(">I", offset) + content[at + 4 :]


@fixture("video/ogg_theora.ogv", opens=decoded("ogg", "theora|32|16|1"))
def ogg_theora() -> bytes:
    """One gray picture of 32 by 16 pixels, with the smallest tables that can describe it."""
    # Version, size in macroblocks and then in pixels, position, pictures per second, square pixels,
    # color space, rate
    header = b"\x80theora\3\2\1" + pack(">HH", 2, 1) + bits((32, 24), (16, 24), (0, 16))
    header += pack(">II", 1, 1) + bits((1, 24), (1, 24), (0, 8), (0, 24))
    # Quality, bits that count the pictures after a key one, 4:2:0
    header += bits((0, 6), (6, 5), (0, 5))
    comments = b"\x81theora" + pack("<I", len(CREATOR)) + CREATOR.encode() + zeros(4)
    # Limits of the filter (none), scales of the 64 qualities for the other coefficients and for the
    # averages (1), two matrices of 64 equal values
    tables = [(0, 3)] + [(0, 4), (2**64 - 1, 64)] * 2 + [(1, 9)] + [(16, 8)] * 128
    # A single range of qualities, between the two matrices, for all planes and types of pictures
    tables += [(0, 1), (62, 6), (1, 1), (0, 2), (0b010101, 6)]
    # Codes: 0 is the end of 8 to 15 blocks, and 1 is the end of one block
    tables += [(0, 1), (1, 1), (4, 5), (1, 1), (0, 5)] * 80
    # Data, key picture, quality, no other one, reserved bits, codes of the averages
    picture = [(0, 1), (0, 1), (0, 6), (0, 1), (0, 3), (0, 8)]
    # End of the 12 blocks, codes of the other coefficients
    picture += [(0, 1), (4, 3), (0, 8)]
    packets = [header, comments, b"\x82theora" + bits(*tables), bits(*picture)]
    return ogg(packets, position=1 << 6)


def asf_object(kind: str, *content: bytes) -> bytes:
    """Returns an object of the Advanced Systems Format, whose kind is a GUID."""
    data = b"".join(content)
    return guid(kind) + pack("<Q", 24 + len(data)) + data


def asf(objects: list[bytes], video: bytes, picture: bytes) -> bytes:
    """Returns an ASF file with one video stream of one picture of 16 by 16 pixels.

    `video` is the format of the stream and `objects` more objects of the header.
    """
    identifier = CREATOR.encode().ljust(16, b"\0")
    # Flags of the payload (key picture of stream 1), number of the picture, offset in it, size of
    # the next two fields, size of the picture, time
    payload = pack("<BBIBII", 0x81, 0, 0, 8, len(picture), 0) + picture
    # Error correction, one payload, sizes of its fields, time and duration in milliseconds
    packet = b"\x82\0\0" + pack("<BBIH", 0, 0x5D, 0, 1000) + payload
    data = asf_object(
        "75b22636-668e-11cf-a6d9-00aa0062ce6c",
        identifier + pack("<QH", 1, 0x101) + packet,
    )
    stream = pack("<II", 16, 16) + pack("<BH", 2, len(video)) + video
    # Type (video), no error correction, time, sizes, number of the stream
    properties = guid("bc19efc0-5b4d-11cf-a8fd-00805f5c442b")
    properties += guid("20fb5700-5b55-11cf-a8fd-00805f5c442b")
    properties += pack("<QIIHI", 0, len(stream), 0, 1, 0) + stream

    def header(size: int) -> bytes:
        second = 10_000_000
        # Size of the file, date since 1601, packets, durations, delay, flags, packet sizes, rate
        file = pack("<QQQQQQ", size, (DATE + 11_644_473_600) * second, 1, second, second, 0)
        file += pack("<IIII", 0, len(packet), len(packet), 8 * len(packet))
        parts = [
            *objects,
            asf_object("8cabdca1-a947-11cf-8ee4-00c00c205365", identifier, file),
            asf_object("b7dc0791-a9b7-11cf-8ee6-00c00c205365", properties),
            asf_object(
                "5fbf03b5-a92e-11cf-8ee3-00c00c205365",
                guid("abd3d211-a9ba-11cf-8ee6-00c00c205365") + pack("<HI", 6, 0),
            ),
        ]
        return asf_object(
            "75b22630-668e-11cf-a6d9-00aa0062ce6c", pack("<IBB", len(parts), 1, 2), *parts
        )

    return header(len(header(0)) + len(data)) + data


def bitmap_header(codec: bytes, extra: bytes = b"") -> bytes:
    """Returns the header of a picture of 16 by 16 pixels."""
    # Size, width, height, planes, depth, codec, size of the picture, resolution, colors
    return pack("<IiiHH4sIiiII", 40 + len(extra), 16, 16, 1, 24, codec, 768, 0, 0, 0, 0) + extra


@fixture("video/windows_media_video.wmv", opens=decoded("asf", "wmv3|16|16|1"))
def windows_media_video() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with Windows Media Video 9."""
    # Simple profile without any option, reserved bits
    settings = bits((0, 15), (0b11, 2), (0, 14), (1, 1))
    # Number, type (intra), buffer, quantizer, half step, tables
    picture = [(0, 2), (0, 1), (0, 7), (1, 5), (0, 1), (0, 3)]
    # Macroblock without coefficient or prediction, then four blocks of luminance and two of
    # chrominance without any difference
    picture += [(1, 1), (0, 1), (0b1111, 4), (0, 4)]

    def text(value: str) -> bytes:
        return pack("<H", len(value) + 1) + (value + "\0").encode("utf-16-le")

    # Number of codecs, type (video), name, description, identifier
    codecs = guid("86d15241-311d-11d0-a3a4-00a0c90348f6") + pack("<IH", 1, 1)
    codecs += text("Windows Media Video 9") + text("") + pack("<H", 4) + b"WMV3"
    objects = [asf_object("86d15240-311d-11d0-a3a4-00a0c90348f6", codecs)]
    return asf(objects, bitmap_header(b"WMV3", settings), bits(*picture))


def mpeg2_video_info() -> bytes:
    """Returns the format that DirectShow gives to an MPEG-2 video of 16 by 16 pixels."""
    sequence = align(mpeg_video(2)[:22], 4)
    # Source and target, rate, errors, duration of a picture, scan, protection, aspect ratio, flags
    video = pack("<8i2Iq6I", 0, 0, 16, 16, *[0] * 4, 1_000_000, 0, 400_000, 0, 0, 1, 1, 0, 0)
    # Time code, size of the headers, main profile, main level, flags
    return video + bitmap_header(b"MPEG") + pack("<5I", 0, len(sequence), 2, 2, 0) + sequence


@fixture(
    "video/microsoft_digital_video_recording.dvr-ms", opens=decoded("asf", "mpeg2video|16|16|1")
)
def microsoft_digital_video_recording() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with MPEG-2.

    The attributes are those that the Stream Buffer Engine of Windows gives to all its files.
    """
    version = guid("f055e4f0-e308-4e0f-a00e-17d048872d25")
    # Number of attributes, then the type of each one: 3 for a number, 1 for bytes
    attributes = pack("<H", 2)
    for name, kind, value in (
        ("DVR Index Granularity\0", 3, pack("<I", 500)),
        ("DVR File Version\0", 1, version),
    ):
        text = name.encode("utf-16-le")
        attributes += pack("<H", len(text)) + text + pack("<HH", kind, len(value)) + value
    objects = [asf_object("d2d0a440-e307-11d2-97f0-00a0c95ea850", attributes)]
    return asf(objects, bitmap_header(b"DVR ", mpeg2_video_info()), mpeg_video(2))


@fixture("video/windows_recorded_tv_show.wtv", opens=decoded("wtv", "mpeg2video|16|16|1"))
def windows_recorded_tv_show() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with MPEG-2.

    The format is a file system, whose header, directory and only file take a sector of 4,096 bytes.
    """
    sector, stream = 4096, 2

    def chunk(kind: str, serial: int, data: bytes, flags: int = 0) -> bytes:
        return align(guid(kind) + pack("<IIQ", 32 + len(data), flags | stream, serial) + data, 8)

    # Previous chunk (none), version, stream, version
    description = pack("<qIII", -1, 1, stream, 1) + zeros(8)
    # Types of the media (video, then MPEG-2), fixed size, temporal compression, size, format
    description += b"vids" + guid("00000000-0000-0010-8000-00aa00389b71")[4:]
    description += guid("e06d8026-db46-11cf-b4d1-00805f6cbbea") + pack("<III", 1, 1, 0x10000)
    information = mpeg2_video_info()
    description += guid("e06d80e3-db46-11cf-b4d1-00805f6cbbea") + pack("<I", len(information))
    # Previous chunk, times, then the key picture
    time = pack("<7q", 0, 0, 0, 0, 0, 1, 0)
    timeline = chunk(
        "2313a4ed-bf2d-454f-ad8a-d95ba7f91fee", 1, description + information, 0x80000000
    )
    timeline += chunk("1be6055b-a997-4349-8817-1a655a298a97", 2, time, 0x40000000)
    timeline += chunk("c2d2c395-9a7e-11da-8bf7-0007e95ead8d", 3, mpeg_video(2))

    name = "timeline".encode("utf-16-le")
    # Size of the entry, size of the file (in small sectors), length of its name
    entry = guid("9174b792-7059-4470-88df-063b82cc213d") + pack("<Q", 48 + len(name))
    entry += pack("<QII", 9 << 60 | len(timeline), len(name) // 2, 0)
    # Its sector, without any table of sectors
    entry += name + pack("<II", 2, 0)

    header = guid("2000d8b7-4937-11da-a64e-0007e95ead8d")
    header += guid("c2d2c38c-9a7e-11da-8bf7-0007e95ead8d")
    # Version, sizes of the small and of the large sectors, size and sector of the directory
    header += pack("<IIIIIII", 1, 2, sector, 1 << 18, len(entry), 0, 1) + zeros(28)
    # First free sector, number of sectors, complete file
    header += pack("<III", 3, 3, 1)
    return b"".join(align(data, sector) for data in (header, entry, timeline))


@fixture("video/realvideo.rv", opens=decoded("rm", "rv10|16|16|1"))
def realvideo() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with RealVideo 1.0."""

    def chunk(kind: bytes, *content: bytes) -> bytes:
        """Returns a chunk, whose version is 0."""
        data = b"".join(content)
        return kind + pack(">IH", len(data) + 10, 0) + data

    # Marker, type (intra), no other picture, quantizer, averages of the three planes
    picture = [(1, 1), (0, 1), (0, 1), (1, 5), (128, 8), (128, 8), (128, 8)]
    # Position of the first macroblock, number of macroblocks, reserved bits
    picture += [(0, 6), (0, 6), (1, 12), (0, 3)]
    # Macroblock without coefficient, whose last three blocks of luminance keep the average
    picture += [(1, 1), (0b0011, 4), (0, 6)]
    data = bits(*picture)
    # Kind (whole picture), size, time and number of the picture
    data = b"\xc0" + pack(">HHB", 0x4000 | len(data), 0x4000, 0) + data
    # Version, size, stream, time, group, flags (key picture)
    packet = pack(">HHHIBB", 0, 12 + len(data), 0, 0, 0, 2) + data

    # Bits per second, sizes of the packets
    rates = pack(">IIII", 8 * len(packet), 8 * len(packet), len(packet), len(packet))
    # Size, codec, width, height, depth, padding, pictures per second, options, version
    video = pack(">I8sHHHHHIII", 34, b"VIDORV10", 16, 16, 24, 0, 0, 1 << 16, 0, 0x10003000)
    kind = b"video/x-pn-realvideo"
    # Stream, start, delay, duration in milliseconds, no name, type
    stream = pack(">H", 0) + rates + pack(">IIIBB", 0, 0, 1000, 0, len(kind)) + kind
    description = chunk(b"MDPR", stream, pack(">I", len(video)), video)
    # Sizes of the title, author, copyright and comment
    description += chunk(b"CONT", zeros(8))

    def header(offset: int) -> bytes:
        # Version of the file, number of headers
        start = chunk(b".RMF", pack(">II", 0, 4))
        # Packets, duration, delay, offsets of the index (none) and of the data, streams, flags
        properties = pack(">IIIIIHH", 1, 1000, 0, 0, offset, 1, 3)
        return start + chunk(b"PROP", rates, properties) + description

    # Number of packets, no other data
    return header(len(header(0))) + chunk(b"DATA", pack(">II", 1, 0), packet)


@fixture("video/material_exchange_format.mxf", opens=decoded("mxf", "mpeg2video|16|16|1"))
def material_exchange_format() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with MPEG-2, in the operational pattern 1a."""

    def label(end: str) -> bytes:
        """Returns a universal label, without its common start and its final zeros."""
        return bytes.fromhex("060e2b34" + end).ljust(16, b"\0")

    def unit(key: str, value: bytes) -> bytes:
        return label(key) + b"\x83" + len(value).to_bytes(3) + value

    def batch(*items: bytes) -> bytes:
        return pack(">II", len(items), 16) + b"".join(items)

    def identifier(number: int) -> bytes:
        return CREATOR.encode().ljust(15, b"\0") + bytes([number])

    pattern, container = label("040101010d01020101010100"), label("040101020d01030102046001")
    timecode, picture = label("04010101010302010100"), label("04010101010302020100")
    material, source = (
        bytes.fromhex("060a2b340101010501010f2013000000") + identifier(number) for number in (5, 12)
    )
    # Year, month, day, hour, minute, second, quarters of milliseconds
    date = pack(">H6B", *gmtime(DATE)[:6], 0)
    rate, duration = pack(">II", 25, 1), pack(">q", 1)
    name = CREATOR.encode("utf-16-be")
    element_key = "010201010d01030115010500"
    primer = {}

    def group(kind: str, number: int, properties: dict[str, bytes]) -> bytes:
        """Returns a group of metadata. The names give the local tag and the label of each value."""
        data = b""
        for name, value in {"3c0a 0101011502": identifier(number), **properties}.items():
            tag, end = name.split()
            primer[bytes.fromhex(tag)] = label("010101" + end)
            data += bytes.fromhex(tag) + pack(">H", len(value)) + value
        return unit(f"025301010d01{kind}", data)

    def tracks(first: int, essence: int, package: bytes, track: int) -> bytes:
        """Returns the tracks of the time codes and of the picture, which make six groups.

        `package` and `track` are the source of the picture.
        """
        groups = b""
        # Time zero, pictures per second, no dropped number
        component = {
            "1501 02070201030105": zeros(8),
            "1502 02040401010206": pack(">H", 25),
            "1503 010404010105": b"\0",
        }
        # Start, package, track
        clip = {
            "1201 02070201030104": zeros(8),
            "1101 020601010301": package,
            "1102 020601010302": pack(">I", track),
        }
        for number, data, kind, properties, content in (
            (1, timecode, "0101010114", component, 0),
            (2, picture, "0101010111", clip, essence),
        ):
            # Identifier, number of the essence, rate, origin, sequence
            description = {
                "4801 0201070101": pack(">I", number),
                "4804 0201040103": pack(">I", content),
                "4b01 0205300405": rate,
                "4b02 02070201030103": zeros(8),
                "4803 02060101040204": identifier(first + 1),
            }
            groups += group("010101013b", first, description)
            # Kind of data, duration, components
            common = {"0201 0204070100": data, "0202 02070202010103": duration}
            components = {"1001 02060101040609": batch(identifier(first + 2))}
            groups += group("010101010f", first + 1, common | components)
            groups += group(kind, first + 2, common | properties)
            first += 3
        return groups

    def package(number: int, identity: bytes) -> dict[str, bytes]:
        # Identifier, dates, tracks
        return {
            "4401 0101011510": identity,
            "4405 02070201100103": date,
            "4404 02070201100205": date,
            "4403 02060101040605": batch(identifier(number + 1), identifier(number + 4)),
        }

    # Preface: date, version, identifications, content, pattern, containers, no descriptive scheme
    preface = {
        "3b02 02070201100204": date,
        "3b05 020301020105": pack(">H", 0x103),
        "3b06 02060101040604": batch(identifier(2)),
        "3b03 02060101040201": identifier(3),
        "3b09 0501020203": pattern,
        "3b0a 05010202100201": batch(container),
        "3b0b 05010202100202": batch(),
    }
    # Generation, company, product, version, identifier of the product, date
    identification = {
        "3c09 020520070101": identifier(0),
        "3c01 02052007010201": name,
        "3c02 02052007010301": name,
        "3c04 02052007010501": "1".encode("utf-16-be"),
        "3c05 020520070107": identifier(0),
        "3c06 02070201100203": date,
    }
    # Packages, data of the essence
    storage = {
        "1901 02060101040501": batch(identifier(5), identifier(12)),
        "1902 02060101040502": batch(identifier(4)),
    }
    # Streams of the essence and of its index
    streams = {"3f07 0401030404": pack(">I", 1), "3f06 0401030405": pack(">I", 2)}
    # Track, rate, duration, container
    descriptor = {
        "3006 050601010305": pack(">I", 2),
        "3001 0104060101": rate,
        "3002 0104060102": duration,
        "3004 02060101040102": container,
        # Whole pictures, width, height, aspect ratio, first lines, main profile at main level
        "320c 010401030104": b"\0",
        "3203 010401050202": pack(">I", 16),
        "3202 010401050201": pack(">I", 16),
        "320e 010401010101": pack(">II", 1, 1),
        "320d 020401030205": pack(">IIii", 2, 4, 1, 0),
        "3201 0204010601": label("0401010304010202010110"),
        # Depth, subsampling
        "3301 02040105030a": pack(">I", 8),
        "3302 010401050105": pack(">I", 2),
        "3308 020401050110": pack(">I", 2),
    }
    essence = unit(element_key, mpeg_video(2))
    # Rate, start, duration, size of every picture
    index = {
        "3f0b 0505300406": rate,
        "3f0c 0507020103010a": zeros(8),
        "3f0d 05070202010102": duration,
        "3f05 0404060201": pack(">I", len(essence)),
    }
    index = group("0201011001", 20, index | streams)
    groups = b"".join(
        [
            group("010101012f", 1, preface),
            group("0101010130", 2, identification),
            group("0101010118", 3, storage),
            group("0101010123", 4, {"2701 020601010601": source} | streams),
            group("0101010136", 5, package(5, material)),
            tracks(6, 0, source, 2),
            group("0101010137", 12, package(12, source) | {"4701 02060101040203": identifier(19)}),
            tracks(13, int(element_key[-8:], 16), zeros(32), 0),
            group("0101010151", 19, descriptor),
        ]
    )
    tags = b"".join(tag + end for tag, end in primer.items())
    metadata = unit("020501010d010201010501", pack(">II", len(primer), 18) + tags) + groups

    def partition(kind: str, position: int, *content: int) -> bytes:
        # Version, alignment, positions of this partition, of the previous one and of the last one
        data = pack(">HHIQQQ", 1, 3, 1, position, 0, footer)
        # Sizes of the metadata and of the index, its stream, position and stream of the essence
        data += pack(">QQIQI", *content) + pattern + batch(container)
        return unit(f"020501010d01020101{kind}04", data)

    # The size of a partition does not depend on its values
    footer = 0
    footer = len(partition("02", 0, 0, 0, 0, 0, 0) + metadata + essence)
    header = partition("02", 0, len(metadata), 0, 0, 0, 1) + metadata + essence
    # Stream and position of each partition, size of this list
    end = unit("020501010d010201011101", pack(">IQIQI", 1, 0, 0, footer, 48))
    return header + partition("04", footer, 0, len(index), 2, 0, 0) + index + end


@fixture("video/ivf.ivf", opens=decoded("ivf", "vp8|1|1|1"))
def ivf() -> bytes:
    """One gray picture of one pixel, encoded with VP8."""
    picture = vp8_picture()
    # Version, size of the header, codec, width, height, pictures per second, unit, pictures
    header = b"DKIF" + pack("<HH4sHHIII4x", 0, 32, b"VP80", 1, 1, 1, 1, 1)
    # Size and time of the picture
    return header + pack("<IQ", len(picture), 0) + picture


# FFmpeg does not look at the text that starts the file
@fixture("video/nut.nut", opens=every(decoded("nut", "rawvideo|1|1|1"), described("Nut", "format")))
def nut() -> bytes:
    """One raw picture of one pixel."""

    def number(value: int) -> bytes:
        """Returns a number by groups of 7 bits, from the most to the least significant ones."""
        data = bytes([value & 0x7F])
        while value := value >> 7:
            data = bytes([value & 0x7F | 0x80]) + data
        return data

    def packet(start: str, *values: int, end: bytes = b"") -> bytes:
        """Returns a start code, a size, numbers, other data and their checksum."""
        data = b"".join(number(value) for value in values) + end
        data += pack(">I", crc(data, 32, 0x04C11DB7))
        return bytes.fromhex(start) + number(len(data)) + data

    # Version, streams, longest distance between two packets, one unit of time: a second
    main = [3, 1, 1024, 1, 1, 1]
    # Meaning of the 255 codes that start a frame: an invalid one, a key picture of one byte, the
    # end of the stream a second later, and invalid ones
    for flags, time, size, count in (
        (0x2000, 0, 0, 1),
        (1, 0, 1, 1),
        (3, 1, 0, 1),
        (0x2000, 0, 0, 252),
    ):
        # Flags, number of fields, time, factor of the size, stream, size, reserved, count
        main += [flags, 6, time, 1, 0, size, 0, count]
    # Stream, type (video), codec, unit of time, bits of the times, distance between them, delay,
    # flags, no data of the codec, width, height, square pixels, color space (unknown)
    stream = [0, 0, 4, *b"Y800", 0, 7, 1, 0, 0, 0, 1, 1, 1, 1, 0]
    # No beginning shared by the frames, flags
    headers = packet("4e4d7a561f5f04ad", *main, 0, 0) + packet("4e5311405bf2f9db", *stream)
    start = b"nut/multimedia container\0" + headers
    # Time, distance to the previous packet of this kind, then the picture and the end of the stream
    data = packet("4e4be4adeeca4569", 0, 0) + b"\1\x80\2"
    # Last time, number of these packets, position in units of 16 bytes, no key picture before it,
    # size of this index
    index = packet("4e58dd672f23e64e", 1, 1, len(start) // 16, 3, end=pack(">Q", 25))
    # Every file repeats its headers twice
    return start + data + headers * 2 + index


def digital_video(sequences: int) -> bytes:
    """Returns a gray picture of a digital video, made of the given number of sequences."""
    fifty = sequences == 12

    def block(kind: int, sequence: int, number: int, data: bytes = b"") -> bytes:
        # Section with its arbitrary bits, sequence, number in the section
        return (bytes([kind << 5 | 0x1F, sequence << 4 | 7, number]) + data).ljust(80, b"\xff")

    # System, application, then what is valid: no sound, but the picture and the subcode
    header = bytes([0xBF if fifty else 0x3F, 0xF8, 0xF8, 0x78, 0x78])
    # Source: system, type (25 Mbit/s), then its control: free copy, format 4:3, both fields
    source = bytes([0x60, 0xFF, 0xFF, 0xE0 if fifty else 0xC0, 0xFF]) + b"\x61\x3f\xc8\xfc\xff"
    # Quantizer, then four blocks of luminance and two of chrominance: average (gray), end
    picture = b"\x0f" + b"\0\6".ljust(14, b"\0") * 4 + b"\0\6".ljust(10, b"\0") * 2
    data = b""
    for sequence in range(sequences):
        half = 0x80 if sequence < sequences // 2 else 0
        data += block(0, sequence, 0, header)
        for number in range(2):
            # Half of the picture, number, then time code
            codes = [bytes([half | 0x0F, 0xF0 | 6 * number + index, 0xFF]) for index in range(6)]
            data += block(1, sequence, number, b"".join(c + b"\x13\0\x80\x80\xc0" for c in codes))
        # The source goes to the first packs or to the end, to be read from any part of a tape
        first, last = (b"", source) if sequence % 2 == 0 else (source, b"")
        data += block(2, sequence, 0, first) + block(2, sequence, 1)
        data += block(2, sequence, 2, b"\xff" * 45 + last)
        for number in range(135):
            if number % 15 == 0:
                data += block(3, sequence, number // 15)
            data += block(4, sequence, number, picture)
    return data


TAPE = ["standard", "duration", "time_code_of_first_frame"]


@fixture(
    "video/digital_video_1.dv",
    opens=every(decoded("dv", "dvvideo|720|480|1"), described("NTSC 33 00:00:00:00", *TAPE)),
)
def digital_video_60() -> bytes:
    """One gray picture for the systems of 60 fields per second, whose size is always the same."""
    return digital_video(10)


@fixture(
    "video/digital_video_2.dv",
    opens=every(decoded("dv", "dvvideo|720|576|1"), described("PAL 40 00:00:00:00", *TAPE)),
)
def digital_video_50() -> bytes:
    """One gray picture for the systems of 50 fields per second, whose size is always the same."""
    return digital_video(12)


@fixture("video/phantom_cine.cine", opens=decoded("cine", "rawvideo|16|1|1"))
def phantom_cine() -> bytes:
    """One gray line of 16 pixels, the narrowest picture that the cameras make.

    The settings of the camera take 5,740 bytes, and the shorter ones of older versions are refused.
    """
    settings = bytearray(5740)
    for offset, data in {
        0x8C: pack("<2sH", b"ST", len(settings)),
        # Width, height
        0x2E1: pack("<HH", 16, 1),
        # Pictures per second
        0x300: pack("<I", 1),
        # Version of the software, time zone, colors of the sensor (gray)
        0x320: pack("<III", 671, 0, 0),
        # Gains of the four parts of the sensor, rotation, gains of the view, bits per pixel
        0x354: pack("<8fi2fI", *[1] * 8, 0, 1, 1, 8),
        0x63C: b"Fixture",
        # White level
        0x1668: pack("<I", 255),
    }.items():
        settings[offset : offset + len(data)] = data
    offsets = 44 + 40 + len(settings)
    # Size of the header, compression (none), version, first picture and pictures of the recording,
    # then of the file, positions of the next parts, date
    header = b"CI" + pack("<HHHiIiI", 44, 0, 1, 0, 1, 0, 1)
    header += pack("<IIIII", 44, 84, offsets, 0, DATE)
    # Size of the header, width, height, planes, depth, compression, size, resolution, colors
    header += pack("<IiiHHIIiiII", 40, 16, 1, 1, 8, 0, 16, 0, 0, 0, 0)
    # Position of the picture, size of its notes, size of the picture
    return header + settings + pack("<QII", offsets + 8, 8, 16) + b"\x80" * 16


def nullsoft_frame() -> bytes:
    """Returns the only frame of a Nullsoft video: 32 by 16 gray pixels, encoded with VP3."""
    # Key picture, reserved bit, quality, codes of the size, version, type, reserved bits
    picture = [(0, 1), (0, 1), (63, 6), (0, 4), (0, 4), (1, 5), (0, 1), (0, 2)]
    # Codes of the averages, end of 8 to 15 blocks (all the 12 ones), codes of the coefficients
    data = bits(*picture, (0, 8), (0b1011001110, 10), (4, 3), (0, 8))
    # Video, sound, width, height, pictures per second, delay of the sound
    frame = b"NSVsVP31NONE" + pack("<HHBh", 32, 16, 1, 0)
    # Size of the picture, after 4 bits for the number of other data, and size of the sound
    return frame + (len(data) << 4).to_bytes(3, "little") + pack("<H", 0) + data


nullsoft = decoded("nsv", "vp3|32|16|1")


@fixture(
    "video/nullsoft_video_1.nsv",
    opens=every(
        nullsoft,
        command("ffprobe", "-show_entries", "format_tags=Title", "{}", output="TAG:Title=Fixture"),
    ),
)
def nullsoft_video() -> bytes:
    """One gray picture of 32 by 16 pixels, after the header that files have."""
    frame, metadata = nullsoft_frame(), b"Title='Fixture'"
    size = 28 + len(metadata) + 4
    # Sizes of the header and of the file, duration in milliseconds, size of the metadata, entries
    # of the table of contents and used ones, metadata, position of the frame after this header
    header = pack("<IIIIII", size, size + len(frame), 1000, len(metadata), 1, 1)
    return b"NSVf" + header + metadata + zeros(4) + frame


@fixture("video/nullsoft_video_2.nsv", opens=nullsoft)
def nullsoft_video_without_header() -> bytes:
    """One gray picture of 32 by 16 pixels, as in a stream."""
    return nullsoft_frame()


def nuppel(kind: bytes, size: int, **frames: bytes) -> bytes:
    """Returns a NuppelVideo file, whose frames are named after their type and their compression."""
    # The tables of the RTjpeg compression come first, even when nothing uses them
    frames = {"DR": pack("<128I", *[1] * 128), **frames}
    # Width, height, then the wanted ones (the same), progressive scan
    header = kind + zeros(3) + pack("<IIIIc3x", size, size, 0, 0, b"P")
    # Aspect ratio, pictures per second, pictures, sounds, texts, distance between key pictures
    header += pack("<ddiiii", 1, 1, 1, 0, 0, 1)
    # Type, key frame, filters, time, size
    return header + b"".join(
        name.encode() + pack("<HII", 0, 0, len(data)) + data for name, data in frames.items()
    )


@fixture("video/nuppelvideo_1.nuv", opens=decoded("nuv", "nuv|2|2|1"))
def nuppelvideo() -> bytes:
    """One raw picture of 2 by 2 pixels."""
    return nuppel(b"NuppelVideo\0000.05\0", 2, V0=zeros(6))


@fixture("video/nuppelvideo_2.nuv", opens=decoded("nuv", "nuv|16|16|1"))
def mythtv_video() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with RTjpeg, as MythTV writes it."""
    # Version, codecs of the pictures and of the sound (none)
    codecs = pack("<I4sI", 7, b"RJPG", 0).ljust(512, b"\0")
    # Average of the four blocks of luminance and of the two of chrominance, no coefficient
    picture = b"\x80\0" * 6
    # Size, size of this header, version, width, height, quality, key picture
    picture = pack("<IBBHHBB", 12 + len(picture), 12, 0, 16, 16, 255, 0) + picture
    return nuppel(b"MythTVVideo\0000.07\0", 16, X0=codecs, V1=picture)


def bink(signature: bytes, extra: bytes, picture: bytes) -> bytes:
    """Returns a Bink file of one picture of one pixel, `extra` being the end of its header."""
    start = 44 + len(extra) + 8
    end = start + len(picture)
    # Size of what follows, pictures, size of the largest one, pictures, width, height, pictures
    # per second, unit, flags, sounds
    header = pack("<10I", end - 8, 1, len(picture), 1, 1, 1, 1, 1, 0, 0)
    # Position of the picture, with the flag of the key ones, and of the end
    return signature + header + extra + pack("<II", start | 1, end) + picture


@fixture("video/bink_video.bik", opens=decoded("bink", "binkvideo|1|1|1"))
def bink_video() -> bytes:
    """One gray picture of one pixel."""
    # Codes of the values, each one being the value itself
    plane = [(0, 4)] * 23
    # For each kind of value, their number and then the same one for all: a block that a color
    # fills, no block of 16 pixels, a gray color, no pattern, motion, average or run
    plane += [(1, 10), (1, 1), (6, 4), (0, 9), (1, 10), (1, 1), (8, 4), (0, 4)] + [(0, 10)] * 6
    data = align(bits(*plane, order="little"), 4)
    # Position of the chrominance, then the three planes
    return bink(b"BIKi", b"", pack("<I", 4 + len(data)) + data * 3)


# The program comes from https://github.com/ferivoq/bk2-rs
@fixture("video/bink2.bk2", opens=command("bk2", "check", "{}"))
def bink2() -> bytes:
    """One gray picture of one pixel."""
    # Default quantizer, then for each plane neither coefficient nor difference with gray
    blocks = [(1, 1), (1, 1), (0, 1), (0, 1), (1, 1), (0, 1), (1, 1), (0, 1)]
    data = align(bits(*blocks, order="little"), 4)
    # Flags (no filter), end of the first of the two slices, the other one being empty
    return bink(b"KB2j", zeros(4), pack("<II", 0xC000, 8 + len(data)) + data)


def smacker(version: bytes, values: list[int], picture: bytes) -> bytes:
    """Returns a Smacker file of one white picture of 4 by 4 pixels.

    Each table has a single value, which takes no bit in the picture: the maps and the colors of the
    blocks of two colors, the pixels of the others, and the types of the blocks.
    """
    tables = []
    for value in values:
        tables += [(1, 1)]
        # Codes of the low and of the high bytes: a single one, end
        for byte in value.to_bytes(2, "little"):
            tables += [(1, 1), (0, 1), (byte, 8), (0, 1)]
        # Marks of the three last values, which nothing uses, then the only value, end
        tables += [(0xFFFF, 16)] * 3 + [(0, 1), (0, 1)]
    data = align(bits(*tables, order="little"), 4)
    # Size (in units of 4 bytes), white, then the next 128 and 127 colors, which do not change
    frame = b"\2\x3f\x3f\x3f\xff\xfe\0\0" + picture.ljust(4, b"\0")
    # Width, height, pictures, milliseconds per picture, flags, sizes of the seven sounds
    header = version + pack("<5I", 4, 4, 1, 1000, 0) + zeros(28)
    # Sizes of the tables in the file, and of each one in memory, formats of the sounds, padding
    header += pack("<5I", len(data), 16, 16, 16, 16) + zeros(32)
    # Size of the frame, with the flag of the key ones, and what precedes the picture (colors)
    return header + pack("<IB", len(frame) | 1, 1) + data + frame


@fixture("video/smacker_video_1.smk", opens=decoded("smk", "smackvideo|4|4|1"))
def smacker_video() -> bytes:
    """One white picture of 4 by 4 pixels, in version 2: a block that a color fills."""
    return smacker(b"SMK2", [0, 0, 0, 3], b"")


@fixture("video/smacker_video_2.smk", opens=decoded("smk", "smackvideo|4|4|1"))
def smacker_video_4() -> bytes:
    """One white picture of 4 by 4 pixels, in version 4: a block of doubled pixels."""
    return smacker(b"SMK4", [0, 0, 0, 1], b"\1")


@fixture("video/vector_quantized_animation.vqa", opens=decoded("wsvqa", "ws_vqa|4|2|1"))
def vector_quantized_animation() -> bytes:
    """One black picture of 4 by 2 pixels, the size of a block."""
    # Table of blocks, color, then the numbers of the blocks: copy of two bytes, end
    picture = riff_chunk(b"CBF0", zeros(8), ">") + riff_chunk(b"CPL0", zeros(3), ">")
    picture += riff_chunk(b"VPTZ", b"\x82\0\0\x80", ">")
    # Version, flags (no sound), pictures, width, height, size of the blocks, pictures per second
    # and per table of blocks, colors of the plain blocks, blocks, position, size of the picture
    header = pack("<5H4B5H", 2, 0, 1, 4, 2, 4, 2, 1, 8, 256, 1, 0, 0, len(picture)) + zeros(18)
    start = riff_chunk(b"VQHD", header, ">")
    # Position of the picture, in units of 2 bytes, with the flag of the palettes
    start += riff_chunk(b"FINF", pack("<I", 1 << 30 | (12 + len(start) + 12) // 2), ">")
    return iff(b"WVQA", start, riff_chunk(b"VQFR", picture, ">"))


@fixture("video/four_x_movie.4xm", opens=decoded("4xm", "4xm|16|16|1"))
def four_x_movie() -> bytes:
    """One gray picture of 16 by 16 pixels."""
    # Bytes per second, pictures per second
    rate = riff_chunk(b"std_", pack("<If", 1, 1))
    names = riff_chunk(b"name", b"Fixture\0") + riff_chunk(b"info", CREATOR.encode() + b"\0")
    # Version (4.0) and build of the format, pictures, first and last ones, sizes in the file and on
    # the screen
    video = pack("<8xIIIII4I24x", 4 << 16, 2001, 1, 0, 0, 16, 16, 16, 16)
    track = chunks(b"VTRK", riff_chunk(b"name", b"Fixture\0"), riff_chunk(b"vtrk", video))
    # Frequencies of the first and only code, which is the null one and means here both no
    # difference with gray and the end of a block: from 0 to 0, once, no other
    table = b"\0\0\1\0"
    # Null code for each average and each end of the six blocks, then end of the picture
    codes = pack("<I", 1 << 19)
    # Track, size of the values (none), size of the codes in units of 4 bytes, number of codes
    picture = pack("<IIII", 0, 0, 2, 12) + table + codes
    return riff(
        b"4XMV",
        chunks(b"HEAD", chunks(b"HNFO", names, rate), chunks(b"TRK_", track)),
        chunks(b"MOVI", chunks(b"FRAM", riff_chunk(b"ifrm", picture))),
    )


@fixture("video/moflex.moflex", opens=decoded("moflex", "mobiclip|16|16|1"))
def moflex() -> bytes:
    """One gray picture of 16 by 16 pixels, encoded with Mobiclip."""
    # Key picture, variant of this format, first table, quantizer
    picture = [(1, 1), (1, 1), (0, 1), (12, 6)]
    # Same prediction for the whole macroblock, no coefficient, then the average of the neighbors,
    # which is gray without any, for the luminance and for the chrominance
    data = bits(*picture, (0, 1), (1, 1), (3, 3), (3, 3), (0, 15))
    # The bytes of each word are swapped
    data = bytes(data[index ^ 1] for index in range(len(data)))
    # Stream (0, after its length), last part of the picture, its type (0), sign, time after that of
    # the block, size less one
    part = bits(
        (1, 1), (0, 1), (1, 1), (1, 1), (0, 1), (0, 1), (1, 1), (0, 28), (len(data) - 1, 13)
    )
    # Type (video), size, stream, codec, pictures per second, unit, width, height, square pixels
    streams = pack(">BBBBHHHHBB", 1, 12, 0, 0, 1, 1, 16, 16, 1, 1)
    # End of the streams, flags (no padding after the parts), end of the parts
    block = streams + b"\0\0\1" + part + data + b"\0"
    time = 1
    # Checksum of the time, time, size of the block less one
    return b"L2" + pack(">HQH", 0xAAAA ^ time, time, 14 + len(block) - 1) + block
