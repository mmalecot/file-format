use file_format::FileFormat;

#[test]
fn test_ace() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.ace").unwrap();
    assert_eq!(fmt, FileFormat::Ace);
}

#[test]
fn test_alz() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.alz").unwrap();
    assert_eq!(fmt, FileFormat::Alz);
}

#[test]
fn test_archived_by_robert_jung() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.arj").unwrap();
    assert_eq!(fmt, FileFormat::ArchivedByRobertJung);
}

#[test]
fn test_cabinet() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.cab").unwrap();
    assert_eq!(fmt, FileFormat::Cabinet);
}

#[test]
fn test_cpio_1() {
    let fmt = FileFormat::from_file("fixtures/archive/sample1.cpio").unwrap();
    assert_eq!(fmt, FileFormat::Cpio);
}

#[test]
fn test_cpio_2() {
    let fmt = FileFormat::from_file("fixtures/archive/sample2.cpio").unwrap();
    assert_eq!(fmt, FileFormat::Cpio);
}

#[test]
fn test_cpio_3() {
    let fmt = FileFormat::from_file("fixtures/archive/sample3.cpio").unwrap();
    assert_eq!(fmt, FileFormat::Cpio);
}

#[test]
fn test_cpio_4() {
    let fmt = FileFormat::from_file("fixtures/archive/sample4.cpio").unwrap();
    assert_eq!(fmt, FileFormat::Cpio);
}

#[test]
fn test_cpio_5() {
    let fmt = FileFormat::from_file("fixtures/archive/sample5.cpio").unwrap();
    assert_eq!(fmt, FileFormat::Cpio);
}

#[test]
fn test_cpio_in_text() {
    for text in ["0707123456", "07071999,Alice"] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::Cpio);
    }
}

#[test]
fn test_extensible_archive() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.xar").unwrap();
    assert_eq!(fmt, FileFormat::ExtensibleArchive);
}

#[test]
fn test_larc() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.lzs").unwrap();
    assert_eq!(fmt, FileFormat::Larc);
}

#[test]
fn test_lha() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.lzh").unwrap();
    assert_eq!(fmt, FileFormat::Lha);
}

#[test]
fn test_mozilla_archive() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.mar").unwrap();
    assert_eq!(fmt, FileFormat::MozillaArchive);
}

#[test]
fn test_multi_layer_archive_1() {
    let fmt = FileFormat::from_file("fixtures/archive/sample1.mla").unwrap();
    assert_eq!(fmt, FileFormat::MultiLayerArchive);
}

#[test]
fn test_multi_layer_archive_2() {
    let fmt = FileFormat::from_file("fixtures/archive/sample2.mla").unwrap();
    assert_eq!(fmt, FileFormat::MultiLayerArchive);
}

#[test]
fn test_pmarc() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.pma").unwrap();
    assert_eq!(fmt, FileFormat::Pmarc);
}

#[test]
fn test_roshal_archive_1() {
    let fmt = FileFormat::from_file("fixtures/archive/sample1.rar").unwrap();
    assert_eq!(fmt, FileFormat::RoshalArchive);
}

#[test]
fn test_roshal_archive_2() {
    let fmt = FileFormat::from_file("fixtures/archive/sample2.rar").unwrap();
    assert_eq!(fmt, FileFormat::RoshalArchive);
}

#[test]
fn test_seqbox() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.sbx").unwrap();
    assert_eq!(fmt, FileFormat::Seqbox);
}

#[test]
fn test_seven_zip() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.7z").unwrap();
    assert_eq!(fmt, FileFormat::SevenZip);
}

#[test]
fn test_squashfs_1() {
    let fmt = FileFormat::from_file("fixtures/archive/sample1.sqsh").unwrap();
    assert_eq!(fmt, FileFormat::Squashfs);
}

#[test]
fn test_squashfs_2() {
    let fmt = FileFormat::from_file("fixtures/archive/sample2.sqsh").unwrap();
    assert_eq!(fmt, FileFormat::Squashfs);
}

#[test]
fn test_stuffit_1() {
    let fmt = FileFormat::from_file("fixtures/archive/sample1.sit").unwrap();
    assert_eq!(fmt, FileFormat::Stuffit);
}

#[test]
fn test_stuffit_2() {
    let fmt = FileFormat::from_file("fixtures/archive/sample2.sit").unwrap();
    assert_eq!(fmt, FileFormat::Stuffit);
}

#[test]
fn test_stuffit_3() {
    let fmt = FileFormat::from_file("fixtures/archive/sample3.sit").unwrap();
    assert_eq!(fmt, FileFormat::Stuffit);
}

#[test]
fn test_stuffit_4() {
    let fmt = FileFormat::from_file("fixtures/archive/sample4.sit").unwrap();
    assert_eq!(fmt, FileFormat::Stuffit);
}

#[test]
fn test_stuffit_x() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.sitx").unwrap();
    assert_eq!(fmt, FileFormat::StuffitX);
}

#[test]
fn test_tape_archive_1() {
    let fmt = FileFormat::from_file("fixtures/archive/sample1.tar").unwrap();
    assert_eq!(fmt, FileFormat::TapeArchive);
}

#[test]
fn test_tape_archive_2() {
    let fmt = FileFormat::from_file("fixtures/archive/sample2.tar").unwrap();
    assert_eq!(fmt, FileFormat::TapeArchive);
}

#[test]
fn test_unix_archiver_1() {
    let fmt = FileFormat::from_file("fixtures/archive/sample1.a").unwrap();
    assert_eq!(fmt, FileFormat::UnixArchiver);
}

#[test]
fn test_unix_archiver_2() {
    let fmt = FileFormat::from_file("fixtures/archive/sample2.a").unwrap();
    assert_eq!(fmt, FileFormat::UnixArchiver);
}

#[test]
fn test_windows_imaging_format() {
    let fmt = FileFormat::from_file("fixtures/archive/sample.wim").unwrap();
    assert_eq!(fmt, FileFormat::WindowsImagingFormat);
}

#[test]
fn test_zip_1() {
    let fmt = FileFormat::from_file("fixtures/archive/sample1.zip").unwrap();
    assert_eq!(fmt, FileFormat::Zip);
}

#[test]
fn test_zip_2() {
    let fmt = FileFormat::from_file("fixtures/archive/sample2.zip").unwrap();
    assert_eq!(fmt, FileFormat::Zip);
}

#[test]
fn test_zip_3() {
    let fmt = FileFormat::from_file("fixtures/archive/sample3.zip").unwrap();
    assert_eq!(fmt, FileFormat::Zip);
}

#[test]
fn test_zoo_1() {
    let fmt = FileFormat::from_file("fixtures/archive/sample1.zoo").unwrap();
    assert_eq!(fmt, FileFormat::Zoo);
}

#[test]
fn test_zoo_2() {
    let fmt = FileFormat::from_file("fixtures/archive/sample2.zoo").unwrap();
    assert_eq!(fmt, FileFormat::Zoo);
}

#[test]
fn test_zoo_in_text() {
    for text in ["ZOO", "ZOOM IN", "ZOO 2.10 Archive."] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::Zoo);
    }
}

#[test]
fn test_zpaq_1() {
    let fmt = FileFormat::from_file("fixtures/archive/sample1.zpaq").unwrap();
    assert_eq!(fmt, FileFormat::Zpaq);
}

#[test]
fn test_zpaq_2() {
    let fmt = FileFormat::from_file("fixtures/archive/sample2.zpaq").unwrap();
    assert_eq!(fmt, FileFormat::Zpaq);
}
