use file_format::{FileFormat, Kind};

#[test]
fn test_width_and_alignment() {
    assert_eq!(format!("{:>5}", FileFormat::Zip), "  ZIP");
    assert_eq!(format!("{:<5}|", Kind::Rom), "ROM  |");
}
