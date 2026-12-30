use file_format::FileFormat;

#[test]
fn test_width_and_alignment() {
    assert_eq!(format!("{:>5}", FileFormat::Zip), "  ZIP");
}
