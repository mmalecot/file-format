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

#[test]
fn test_asf_overflowing_object_size() {
    let data = [
        b"\x30\x26\xB2\x75\x8E\x66\xCF\x11\xA6\xD9\x00\xAA\x00\x62\xCE\x6C".as_slice(),
        // Header size, number of header objects and reserved fields
        b"\0\0\0\0\0\0\0\0\x01\0\0\0\x01\x02",
        // Extended content description object with its size and its number of descriptors
        b"\x40\xA4\xD0\xD2\x07\xE3\xD2\x11\x97\xF0\x00\xA0\xC9\x5E\xA8\x50",
        &[0xFF; 8],
        &[0; 2],
    ]
    .concat();
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::AdvancedSystemsFormat
    );
}

#[cfg(feature = "reader-asf")]
#[test]
fn test_asf_overlapping_objects() {
    // The descriptors of each object go far after the next ones
    let object = [
        b"\x40\xA4\xD0\xD2\x07\xE3\xD2\x11\x97\xF0\x00\xA0\xC9\x5E\xA8\x50".as_slice(),
        // Size and number of descriptors
        b"\x1A\0\0\0\0\0\0\0\xFF\xFF",
    ]
    .concat();
    let data = [
        b"\x30\x26\xB2\x75\x8E\x66\xCF\x11\xA6\xD9\x00\xAA\x00\x62\xCE\x6C".as_slice(),
        // Header size, number of header objects and reserved fields
        b"\0\0\0\0\0\0\0\0\xFF\0\0\0\x01\x02",
        &object.repeat(255),
        &[0xFF; 4_400_000],
    ]
    .concat();
    assert_eq!(
        from_bytes_within_limit(&data),
        FileFormat::AdvancedSystemsFormat
    );
}

#[cfg(feature = "reader-cfb")]
#[test]
fn test_cfb_endless_directory() {
    let mut data = vec![0; 1536];
    data[..8].copy_from_slice(b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1");
    // Major version and location of the file allocation table, which says that the first directory
    // sector follows itself
    data[26] = 3;
    data[76] = 1;
    // The root holds an entry that is on both sides of itself
    data[512 + 76] = 1;
    data[640 + 68] = 1;
    data[640 + 72] = 1;
    assert_eq!(
        from_bytes_within_limit(&data),
        FileFormat::CompoundFileBinary
    );
}

#[cfg(feature = "reader-id3v2")]
#[test]
fn test_id3v2_many_tags() {
    let tag = b"ID3\x04\0\0\0\0\0\0";

    // A few tags are skipped to reach the audio data
    let data = [tag.repeat(2).as_slice(), b"\xFF\xFB\x90\0\0\0\0\0\0\0"].concat();
    assert_eq!(
        from_bytes_within_limit(&data),
        FileFormat::Mpeg12AudioLayer3
    );

    // An endless chain of tags is not followed to its end
    let data = tag.repeat(200_000);
    assert_eq!(from_bytes_within_limit(&data), FileFormat::Id3v2);
}

#[cfg(all(feature = "reader-exe", feature = "reader-txt"))]
#[test]
fn test_short_text_matching_signature() {
    let fmt = FileFormat::from_bytes("MZ");
    assert_eq!(fmt, FileFormat::PlainText);
}

#[test]
fn test_skippable_frame_oversized() {
    // The largest size overflows on 32-bit targets once the one of the header is added
    let data = [b"\x50\x2A\x4D\x18".as_slice(), &[0xFF; 4], &[0; 16]].concat();
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::ArbitraryBinaryData
    );
}

#[cfg(feature = "reader-sqlite3")]
#[test]
fn test_sqlite3_endless_schema() {
    let mut data = vec![0; 512];
    data[..18].copy_from_slice(b"SQLite format 3\0\x02\0");
    // The interior page of the schema is its own child
    data[100] = 0x05;
    data[111] = 1;
    assert_eq!(from_bytes_within_limit(&data), FileFormat::Sqlite3);
}

#[cfg(feature = "reader-tiff")]
#[test]
fn test_tiff_many_entries() {
    // All the directories are the same one, whose values are far from each other
    let mut data = vec![0; 131_072];
    data[..8].copy_from_slice(b"II*\0\x08\0\0\0");
    data[8..10].copy_from_slice(&[0xFF; 2]);
    let mut set_entry = |index: usize, start: &[u8; 8], offset: u32| {
        let position = 10 + 12 * index;
        data[position..position + 8].copy_from_slice(start);
        data[position + 8..position + 12].copy_from_slice(&offset.to_le_bytes());
    };
    // Offsets of 16 directories, then photometric interpretations of 16 numbers
    set_entry(0, b"\x4A\x01\x04\0\x10\0\0\0", 100_000);
    for index in 1..2_000 {
        let offset = if index % 2 == 0 { 80_000 } else { 120_000 };
        set_entry(index, b"\x06\x01\x03\0\x10\0\0\0", offset);
    }
    let (offsets, _) = data[100_000..100_064].as_chunks_mut::<4>();
    for offset in offsets {
        offset[0] = 8;
    }
    assert_eq!(
        from_bytes_within_limit(&data),
        FileFormat::TagImageFileFormat
    );
}

#[test]
fn test_tiff_numeric_make() {
    // The maker of the camera is 9 numbers of 2 bytes instead of a text
    let data = [
        b"II*\0\x08\0\0\0".as_slice(),
        b"\x01\0\x0F\x01\x03\0\x09\0\0\0\0\0\0\0",
    ]
    .concat();
    assert_eq!(FileFormat::from_bytes(data), FileFormat::TagImageFileFormat);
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
fn test_zip64_overflowing_offset() {
    let data = [
        b"PK\x03\x04".as_slice(),
        // Locator with the offset of the ZIP64 end of central directory record
        b"PK\x06\x07\0\0\0\0",
        &[0xFF; 8],
        &[0; 4],
        // End of central directory record
        b"PK\x05\x06",
        &[0; 18],
    ]
    .concat();
    assert_eq!(FileFormat::from_bytes(data), FileFormat::Zip);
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
