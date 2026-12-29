use file_format::FileFormat;

#[test]
fn test_actions_media_video() {
    let fmt = FileFormat::from_file("fixtures/video/sample.amv").unwrap();
    assert_eq!(fmt, FileFormat::ActionsMediaVideo);
}

#[test]
fn test_apple_itunes_video() {
    let fmt = FileFormat::from_file("fixtures/video/sample.m4v").unwrap();
    assert_eq!(fmt, FileFormat::AppleItunesVideo);
}

#[test]
fn test_apple_quicktime_1() {
    let fmt = FileFormat::from_file("fixtures/video/sample1.mov").unwrap();
    assert_eq!(fmt, FileFormat::AppleQuicktime);
}

#[test]
fn test_apple_quicktime_2() {
    let fmt = FileFormat::from_file("fixtures/video/sample2.mov").unwrap();
    assert_eq!(fmt, FileFormat::AppleQuicktime);
}

#[test]
fn test_apple_quicktime_3() {
    let fmt = FileFormat::from_file("fixtures/video/sample3.mov").unwrap();
    assert_eq!(fmt, FileFormat::AppleQuicktime);
}

#[test]
fn test_apple_quicktime_4() {
    let fmt = FileFormat::from_file("fixtures/video/sample4.mov").unwrap();
    assert_eq!(fmt, FileFormat::AppleQuicktime);
}

#[test]
fn test_apple_quicktime_padding_atoms() {
    for atom in [b"\0\0\0\x08free", b"\0\0\0\x08skip", b"\0\0\0\x08wide"] {
        assert_eq!(FileFormat::from_bytes(atom), FileFormat::AppleQuicktime);
    }
}

#[test]
fn test_apple_quicktime_padding_atoms_in_text() {
    // These atom types are also English words
    for text in ["The free encyclopedia", "Not skippable", "The wide world"] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::AppleQuicktime);
    }
}

#[test]
fn test_apple_quicktime_preview_atom_in_text() {
    let fmt = FileFormat::from_bytes("A hypnotic tale");
    assert_ne!(fmt, FileFormat::AppleQuicktime);
}

#[test]
fn test_audio_video_interleave() {
    let fmt = FileFormat::from_file("fixtures/video/sample.avi").unwrap();
    assert_eq!(fmt, FileFormat::AudioVideoInterleave);
}

#[test]
fn test_autodesk_animator() {
    let fmt = FileFormat::from_file("fixtures/video/sample.fli").unwrap();
    assert_eq!(fmt, FileFormat::AutodeskAnimator);
}

#[test]
fn test_autodesk_animator_pro() {
    let fmt = FileFormat::from_file("fixtures/video/sample.flc").unwrap();
    assert_eq!(fmt, FileFormat::AutodeskAnimatorPro);
}

#[test]
fn test_bdav_mpeg2_transport_stream() {
    let fmt = FileFormat::from_file("fixtures/video/sample.m2ts").unwrap();
    assert_eq!(fmt, FileFormat::BdavMpeg2TransportStream);
}

#[test]
fn test_flash_mp4_protected_video() {
    let fmt = FileFormat::from_file("fixtures/video/sample.f4p").unwrap();
    assert_eq!(fmt, FileFormat::FlashMp4ProtectedVideo);
}

#[test]
fn test_flash_mp4_video() {
    let fmt = FileFormat::from_file("fixtures/video/sample.f4v").unwrap();
    assert_eq!(fmt, FileFormat::FlashMp4Video);
}

#[test]
fn test_flash_video() {
    let fmt = FileFormat::from_file("fixtures/video/sample.flv").unwrap();
    assert_eq!(fmt, FileFormat::FlashVideo);
}

#[test]
fn test_jpeg2000_part3() {
    let fmt = FileFormat::from_file("fixtures/video/sample.mj2").unwrap();
    assert_eq!(fmt, FileFormat::Jpeg2000Part3);
}

#[test]
fn test_material_exchange_format() {
    let fmt = FileFormat::from_file("fixtures/video/sample.mxf").unwrap();
    assert_eq!(fmt, FileFormat::MaterialExchangeFormat);
}

#[cfg(feature = "reader-ebml")]
#[test]
fn test_matroska3d_video() {
    let fmt = FileFormat::from_file("fixtures/video/sample.mk3d").unwrap();
    assert_eq!(fmt, FileFormat::Matroska3dVideo);
}

#[cfg(feature = "reader-ebml")]
#[test]
fn test_matroska_video() {
    let fmt = FileFormat::from_file("fixtures/video/sample.mkv").unwrap();
    assert_eq!(fmt, FileFormat::MatroskaVideo);
}

#[cfg(feature = "reader-asf")]
#[test]
fn test_microsoft_digital_video_recording() {
    let fmt = FileFormat::from_file("fixtures/video/sample.dvr-ms").unwrap();
    assert_eq!(fmt, FileFormat::MicrosoftDigitalVideoRecording);
}

#[test]
fn test_mpeg12_video_1() {
    let fmt = FileFormat::from_file("fixtures/video/sample1.mpg").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg12Video);
}

#[test]
fn test_mpeg12_video_2() {
    let fmt = FileFormat::from_file("fixtures/video/sample2.mpg").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg12Video);
}

#[test]
fn test_mpeg12_video_3() {
    let fmt = FileFormat::from_file("fixtures/video/sample3.mpg").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg12Video);
}

#[test]
fn test_mpeg2_transport_stream() {
    let fmt = FileFormat::from_file("fixtures/video/sample.ts").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg2TransportStream);
}

#[cfg(feature = "reader-mp4")]
#[test]
fn test_mpeg4_part14_video() {
    let fmt = FileFormat::from_file("fixtures/video/sample.mp4").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg4Part14Video);
}

#[test]
fn test_mtv() {
    let fmt = FileFormat::from_file("fixtures/video/sample.mtv").unwrap();
    assert_eq!(fmt, FileFormat::Mtv);
}

#[test]
fn test_ogg_media() {
    let fmt = FileFormat::from_file("fixtures/video/sample.ogm").unwrap();
    assert_eq!(fmt, FileFormat::OggMedia);
}

#[test]
fn test_ogg_theora() {
    let fmt = FileFormat::from_file("fixtures/video/sample.ogv").unwrap();
    assert_eq!(fmt, FileFormat::OggTheora);
}

#[cfg(feature = "reader-rm")]
#[test]
fn test_realvideo() {
    let fmt = FileFormat::from_file("fixtures/video/sample.rv").unwrap();
    assert_eq!(fmt, FileFormat::Realvideo);
}

#[test]
fn test_silicon_graphics_movie_1() {
    let fmt = FileFormat::from_file("fixtures/video/sample1.sgi").unwrap();
    assert_eq!(fmt, FileFormat::SiliconGraphicsMovie);
}

#[test]
fn test_silicon_graphics_movie_2() {
    let fmt = FileFormat::from_file("fixtures/video/sample2.sgi").unwrap();
    assert_eq!(fmt, FileFormat::SiliconGraphicsMovie);
}

#[test]
fn test_silicon_graphics_movie_in_text() {
    for text in ["MOVI", "MOVIE\n", "MOVIE REVIEWS"] {
        assert_ne!(
            FileFormat::from_bytes(text),
            FileFormat::SiliconGraphicsMovie
        );
    }
}

#[test]
fn test_sony_movie() {
    let fmt = FileFormat::from_file("fixtures/video/sample.mqv").unwrap();
    assert_eq!(fmt, FileFormat::SonyMovie);
}

#[test]
fn test_third_generation_partnership_project() {
    let fmt = FileFormat::from_file("fixtures/video/sample.3gp").unwrap();
    assert_eq!(fmt, FileFormat::ThirdGenerationPartnershipProject);
}

#[test]
fn test_third_generation_partnership_project2() {
    let fmt = FileFormat::from_file("fixtures/video/sample.3g2").unwrap();
    assert_eq!(fmt, FileFormat::ThirdGenerationPartnershipProject2);
}

#[cfg(feature = "reader-ebml")]
#[test]
fn test_webm() {
    let fmt = FileFormat::from_file("fixtures/video/sample.webm").unwrap();
    assert_eq!(fmt, FileFormat::Webm);
}

#[cfg(feature = "reader-asf")]
#[test]
fn test_windows_media_video() {
    let fmt = FileFormat::from_file("fixtures/video/sample.wmv").unwrap();
    assert_eq!(fmt, FileFormat::WindowsMediaVideo);
}

#[test]
fn test_windows_recorded_tv_show() {
    let fmt = FileFormat::from_file("fixtures/video/sample.wtv").unwrap();
    assert_eq!(fmt, FileFormat::WindowsRecordedTvShow);
}
