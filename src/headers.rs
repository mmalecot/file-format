//! Detection of the file formats that have no magic-byte signature, or one that does not start the
//! file, from the consistency of their header.

use crate::FileFormat;

impl FileFormat {
    /// Attempts to identify the file format by checking the header of the data.
    ///
    /// `bytes` is the beginning of the data.
    pub(crate) fn from_header(bytes: &[u8]) -> Option<Self> {
        if is_tape_archive(bytes) {
            Some(Self::TapeArchive)
        } else {
            from_skippable_frames(bytes)
        }
    }
}

/// Identifies the compressed data that follow skippable frames, which LZ4 and Zstandard share.
fn from_skippable_frames(mut bytes: &[u8]) -> Option<FileFormat> {
    while let [0x50..=0x5F, 0x2A, 0x4D, 0x18, a, b, c, d, frames @ ..] = bytes {
        let size = u32::from_le_bytes([*a, *b, *c, *d]);
        bytes = frames.get(size as usize..)?;
    }
    FileFormat::from_signature(bytes)
        .filter(|fmt| matches!(fmt, FileFormat::Lz4 | FileFormat::Zstandard))
}

/// Checks the first header of a tape archive, whose checksum is the only landmark of the archives
/// older than the POSIX standard.
fn is_tape_archive(bytes: &[u8]) -> bool {
    let Some(header) = bytes.get(..512) else {
        return false;
    };

    // Reads the checksum, which is written in octal.
    let Some(checksum) = std::str::from_utf8(&header[148..156])
        .ok()
        .and_then(|text| i64::from_str_radix(text.trim_matches([' ', '\0']), 8).ok())
    else {
        return false;
    };

    // Adds the bytes, with spaces instead of the checksum. Some programs added signed bytes.
    let bytes = || header[..148].iter().chain(&header[156..]);
    let unsigned: i64 = bytes().map(|&byte| i64::from(byte)).sum();
    let signed: i64 = bytes().map(|&byte| i64::from(byte as i8)).sum();
    header[0] != 0 && (checksum == unsigned + 256 || checksum == signed + 256)
}
