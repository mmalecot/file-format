use file_format::FileFormat;
use std::io::{Cursor, Read, Result, Seek, SeekFrom};

/// Reader that counts the bytes it is asked for.
struct CountingReader<'a> {
    inner: Cursor<&'a [u8]>,
    requested: usize,
}

impl Read for CountingReader<'_> {
    fn read(&mut self, buf: &mut [u8]) -> Result<usize> {
        self.requested += buf.len();
        self.inner.read(buf)
    }
}

impl Seek for CountingReader<'_> {
    fn seek(&mut self, pos: SeekFrom) -> Result<u64> {
        self.inner.seek(pos)
    }
}

/// Determines the file format from bytes, checking that at most 1 MB is requested to do so.
fn from_bytes_within_limit(data: &[u8]) -> FileFormat {
    let mut reader = CountingReader {
        inner: Cursor::new(data),
        requested: 0,
    };
    let fmt = FileFormat::from_reader(&mut reader).unwrap();
    assert!(
        reader.requested <= 1_000_000,
        "{} bytes requested",
        reader.requested
    );
    fmt
}

#[cfg(all(feature = "reader-exe", feature = "reader-txt"))]
#[test]
fn test_short_text_matching_signature() {
    let fmt = FileFormat::from_bytes("MZ");
    assert_eq!(fmt, FileFormat::PlainText);
}

#[test]
fn test_truncated_files() {
    // The data end before what the readers look for
    for (data, fmt) in [
        (
            b"\x30\x26\xB2\x75\x8E\x66\xCF\x11\xA6\xD9\x00\xAA\x00\x62\xCE\x6C".as_slice(),
            FileFormat::AdvancedSystemsFormat,
        ),
        (
            b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1",
            FileFormat::CompoundFileBinary,
        ),
        (
            b"\x1A\x45\xDF\xA3",
            FileFormat::ExtensibleBinaryMetaLanguage,
        ),
        (b"ID3\x04", FileFormat::Id3v2),
        (b"\0\0\0\x0Cftypisom\0", FileFormat::Mpeg4Part14),
        (b"MZ\x90\0", FileFormat::MsDosExecutable),
        (b".RMF\0\0\0\x12", FileFormat::Realmedia),
        (b"PK\x03\x04", FileFormat::Zip),
    ] {
        assert_eq!(FileFormat::from_bytes(data), fmt);
    }
}

#[test]
fn test_zip_oversized_mimetype() {
    let data = [
        // Local file header
        b"PK\x03\x04".as_slice(),
        &[0; 22],
        b"\x08\0\0\0mimetype",
        // Central directory header, with 4 GB as compressed and uncompressed sizes
        b"PK\x01\x02",
        &[0; 16],
        &[0xFF; 8],
        b"\x08\0",
        &[0; 16],
        b"mimetype",
        // End of central directory record
        b"PK\x05\x06\0\0\0\0\x01\0\x01\0\x36\0\0\0\x26\0\0\0\0\0",
    ]
    .concat();
    assert_eq!(from_bytes_within_limit(&data), FileFormat::Zip);
}
