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

#[test]
fn test_media_type_parameters() {
    for media_type in [
        "text/html;charset=utf-8",
        "text/html ; charset=\"utf-8\"; version=1",
        "text/html;",
        " text/html ",
    ] {
        assert_eq!(
            FileFormat::from_media_type(media_type),
            [FileFormat::HypertextMarkupLanguage]
        );
    }
    for media_type in ["", ";", "; charset=utf-8", "text/html charset=utf-8"] {
        assert!(FileFormat::from_media_type(media_type).is_empty());
    }
}
