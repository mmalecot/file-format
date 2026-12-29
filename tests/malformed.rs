use file_format::FileFormat;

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
