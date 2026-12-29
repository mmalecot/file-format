use file_format::FileFormat;

#[test]
fn test_bzip() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample.bz").unwrap();
    assert_eq!(fmt, FileFormat::Bzip);
}

#[test]
fn test_bzip2_1() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample1.bz2").unwrap();
    assert_eq!(fmt, FileFormat::Bzip2);
}

#[test]
fn test_bzip2_2() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample2.bz2").unwrap();
    assert_eq!(fmt, FileFormat::Bzip2);
}

#[test]
fn test_bzip2_in_text() {
    assert_ne!(
        FileFormat::from_bytes("BZhang wrote this"),
        FileFormat::Bzip2
    );
}

#[test]
fn test_bzip3() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample.bz3").unwrap();
    assert_eq!(fmt, FileFormat::Bzip3);
}

#[test]
fn test_gzip() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample.gz").unwrap();
    assert_eq!(fmt, FileFormat::Gzip);
}

#[test]
fn test_lempel_ziv_finite_state_entropy_1() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample1.lzfse").unwrap();
    assert_eq!(fmt, FileFormat::LempelZivFiniteStateEntropy);
}

#[test]
fn test_lempel_ziv_finite_state_entropy_2() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample2.lzfse").unwrap();
    assert_eq!(fmt, FileFormat::LempelZivFiniteStateEntropy);
}

#[test]
fn test_lempel_ziv_finite_state_entropy_3() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample3.lzfse").unwrap();
    assert_eq!(fmt, FileFormat::LempelZivFiniteStateEntropy);
}

#[test]
fn test_lempel_ziv_markov_chain_algorithm_1() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample1.lzma").unwrap();
    assert_eq!(fmt, FileFormat::LempelZivMarkovChainAlgorithm);
}

#[test]
fn test_lempel_ziv_markov_chain_algorithm_2() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample2.lzma").unwrap();
    assert_eq!(fmt, FileFormat::LempelZivMarkovChainAlgorithm);
}

#[test]
fn test_long_range_zip() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample.lrz").unwrap();
    assert_eq!(fmt, FileFormat::LongRangeZip);
}

#[test]
fn test_lz4_1() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample1.lz4").unwrap();
    assert_eq!(fmt, FileFormat::Lz4);
}

#[test]
fn test_lz4_2() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample2.lz4").unwrap();
    assert_eq!(fmt, FileFormat::Lz4);
}

#[test]
fn test_lzip() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample.lz").unwrap();
    assert_eq!(fmt, FileFormat::Lzip);
}

#[test]
fn test_lzop() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample.lzo").unwrap();
    assert_eq!(fmt, FileFormat::Lzop);
}

#[test]
fn test_rzip() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample.rz").unwrap();
    assert_eq!(fmt, FileFormat::Rzip);
}

#[test]
fn test_snappy() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample.sz").unwrap();
    assert_eq!(fmt, FileFormat::Snappy);
}

#[test]
fn test_unix_compress_1() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample1.Z").unwrap();
    assert_eq!(fmt, FileFormat::UnixCompress);
}

#[test]
fn test_unix_compress_2() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample2.Z").unwrap();
    assert_eq!(fmt, FileFormat::UnixCompress);
}

#[test]
fn test_xz() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample.xz").unwrap();
    assert_eq!(fmt, FileFormat::Xz);
}

#[test]
fn test_zstandard() {
    let fmt = FileFormat::from_file("fixtures/compressed/sample.zst").unwrap();
    assert_eq!(fmt, FileFormat::Zstandard);
}
