"""Audio files."""

import hashlib

from containers import CREATOR, crc, ogg, pack, riff, riff_chunk, zeros
from readers import command, ffmpeg
from registry import fixture


@fixture("audio/sample.flac", opens=command("flac", "--test", "--silent", "{}", quiet=True))
def free_lossless_audio_codec() -> bytes:
    """A constant block of 16 silent samples at 8 kHz."""
    samples = 16
    # Sizes of the blocks and frames, rate (20 bits), channels (3), depth (5), samples (36), MD5
    information = pack(">HH", samples, samples) + zeros(6)
    information += (8000 << 44 | 15 << 36 | samples).to_bytes(8)
    information += hashlib.md5(zeros(2 * samples)).digest()
    # Block size (given below) and rate, mono and 16 bits, number of the frame, block size
    header = b"\xff\xf8\x64\x08\0" + bytes([samples - 1])
    header += bytes([crc(header, 8, 0x07)])
    # Constant subframe, then its value
    frame = header + b"\0" + zeros(2)
    return b"fLaC\x80\0\0\x22" + information + frame + pack(">H", crc(frame, 16, 0x8005))


@fixture("audio/sample.opus", opens=ffmpeg)
def ogg_opus() -> bytes:
    """A silent packet of 20 ms."""
    # Version, channels, samples to skip, original rate, gain, mapping
    head = b"OpusHead" + pack("<BBHIhB", 1, 1, 0, 48000, 0, 0)
    tags = b"OpusTags" + pack("<I", len(CREATOR)) + CREATOR.encode() + zeros(4)
    return ogg([head, tags, b"\xf8\xff\xfe"], position=960)


@fixture("audio/sample.wav", opens=ffmpeg)
def waveform_audio() -> bytes:
    """One silent sample of 8 bits at 8 kHz."""
    # Format (PCM), channels, samples and bytes per second, alignment, bits per sample
    header = riff_chunk(b"fmt ", pack("<HHIIHH", 1, 1, 8000, 8000, 1, 8))
    return riff(b"WAVE", header, riff_chunk(b"data", b"\x80"))
