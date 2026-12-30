use file_format::FileFormat;

#[test]
fn test_media_type_letter_case() {
    let fmt = FileFormat::MicrosoftExcelBinaryWorkbook;
    for media_type in [
        "application/vnd.ms-excel.sheet.binary.macroEnabled.12",
        "application/vnd.ms-excel.sheet.binary.macroenabled.12",
    ] {
        assert_eq!(FileFormat::from_media_type(media_type), [fmt]);
    }
}
