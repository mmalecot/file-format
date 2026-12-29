use file_format::FileFormat;

#[test]
fn test_adaptive_multi_rate_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.amr").unwrap();
    assert_eq!(fmt, FileFormat::AdaptiveMultiRate);
}

#[test]
fn test_adaptive_multi_rate_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.amr").unwrap();
    assert_eq!(fmt, FileFormat::AdaptiveMultiRate);
}

#[test]
fn test_advanced_audio_coding_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.aac").unwrap();
    assert_eq!(fmt, FileFormat::AdvancedAudioCoding);
}

#[test]
fn test_advanced_audio_coding_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.aac").unwrap();
    assert_eq!(fmt, FileFormat::AdvancedAudioCoding);
}

#[test]
fn test_advanced_audio_coding_3() {
    let fmt = FileFormat::from_file("fixtures/audio/sample3.aac").unwrap();
    assert_eq!(fmt, FileFormat::AdvancedAudioCoding);
}

#[test]
fn test_advanced_audio_coding_4() {
    let fmt = FileFormat::from_file("fixtures/audio/sample4.aac").unwrap();
    assert_eq!(fmt, FileFormat::AdvancedAudioCoding);
}

#[cfg(feature = "reader-id3v2")]
#[test]
fn test_advanced_audio_coding_5() {
    let fmt = FileFormat::from_file("fixtures/audio/sample5.aac").unwrap();
    assert_eq!(fmt, FileFormat::AdvancedAudioCoding);
}

#[test]
fn test_apple_itunes_audio() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.m4a").unwrap();
    assert_eq!(fmt, FileFormat::AppleItunesAudio);
}

#[test]
fn test_apple_itunes_audiobook() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.m4b").unwrap();
    assert_eq!(fmt, FileFormat::AppleItunesAudiobook);
}

#[test]
fn test_apple_itunes_protected_audio() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.m4p").unwrap();
    assert_eq!(fmt, FileFormat::AppleItunesProtectedAudio);
}

#[test]
fn test_au() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.au").unwrap();
    assert_eq!(fmt, FileFormat::Au);
}

#[test]
fn test_audio_codec3() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.ac3").unwrap();
    assert_eq!(fmt, FileFormat::AudioCodec3);
}

#[test]
fn test_audio_interchange_file_format_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.aiff").unwrap();
    assert_eq!(fmt, FileFormat::AudioInterchangeFileFormat);
}

#[test]
fn test_audio_interchange_file_format_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.aiff").unwrap();
    assert_eq!(fmt, FileFormat::AudioInterchangeFileFormat);
}

#[test]
fn test_audio_visual_research() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.avr").unwrap();
    assert_eq!(fmt, FileFormat::AudioVisualResearch);
}

#[test]
fn test_creative_voice() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.voc").unwrap();
    assert_eq!(fmt, FileFormat::CreativeVoice);
}

#[test]
fn test_eight_bit_sampled_voice() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.8svx").unwrap();
    assert_eq!(fmt, FileFormat::EightBitSampledVoice);
}

#[test]
fn test_fasttracker2_extended_module() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.xm").unwrap();
    assert_eq!(fmt, FileFormat::Fasttracker2ExtendedModule);
}

#[test]
fn test_flash_mp4_audio() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.f4a").unwrap();
    assert_eq!(fmt, FileFormat::FlashMp4Audio);
}

#[test]
fn test_flash_mp4_audiobook() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.f4b").unwrap();
    assert_eq!(fmt, FileFormat::FlashMp4Audiobook);
}

#[test]
fn test_free_lossless_audio_codec_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.flac").unwrap();
    assert_eq!(fmt, FileFormat::FreeLosslessAudioCodec);
}

#[cfg(feature = "reader-id3v2")]
#[test]
fn test_free_lossless_audio_codec_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.flac").unwrap();
    assert_eq!(fmt, FileFormat::FreeLosslessAudioCodec);
}

#[test]
fn test_impulse_tracker_module() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.it").unwrap();
    assert_eq!(fmt, FileFormat::ImpulseTrackerModule);
}

#[cfg(feature = "reader-ebml")]
#[test]
fn test_matroska_audio() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.mka").unwrap();
    assert_eq!(fmt, FileFormat::MatroskaAudio);
}

#[test]
fn test_monkeys_audio_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.ape").unwrap();
    assert_eq!(fmt, FileFormat::MonkeysAudio);
}

#[test]
fn test_monkeys_audio_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.ape").unwrap();
    assert_eq!(fmt, FileFormat::MonkeysAudio);
}

#[test]
fn test_monkeys_audio_3() {
    let fmt = FileFormat::from_file("fixtures/audio/sample3.ape").unwrap();
    assert_eq!(fmt, FileFormat::MonkeysAudio);
}

#[test]
fn test_monkeys_audio_in_text() {
    for text in ["MAC ", "MAC 1\r\nMAC 2\r\n", "MAC address: 00:1A:2B"] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::MonkeysAudio);
    }
}

#[test]
fn test_mpeg12_audio_layer2_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.mp2").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg12AudioLayer2);
}

#[test]
fn test_mpeg12_audio_layer2_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.mp2").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg12AudioLayer2);
}

#[test]
fn test_mpeg12_audio_layer3_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.mp3").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg12AudioLayer3);
}

#[cfg(feature = "reader-id3v2")]
#[test]
fn test_mpeg12_audio_layer3_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.mp3").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg12AudioLayer3);
}

#[test]
fn test_mpeg12_audio_layer3_3() {
    let fmt = FileFormat::from_file("fixtures/audio/sample3.mp3").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg12AudioLayer3);
}

#[cfg(feature = "reader-id3v2")]
#[test]
fn test_mpeg12_audio_layer3_extended_header_and_footer() {
    // The tag size includes the extended header, but not the footer
    for tag in [
        b"ID3\x04\0\x40\0\0\0\x06\0\0\0\x06\x01\0".as_slice(),
        b"ID3\x04\0\x10\0\0\0\x003DI\x04\0\x10\0\0\0\0",
    ] {
        let data = [tag, b"\xFF\xFB\x90\0\0\0\0\0\0\0"].concat();
        assert_eq!(FileFormat::from_bytes(data), FileFormat::Mpeg12AudioLayer3);
    }
}

#[cfg(feature = "reader-mp4")]
#[test]
fn test_mpeg4_part14_audio() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.mp4").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg4Part14Audio);
}

#[test]
fn test_musepack_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.mpc").unwrap();
    assert_eq!(fmt, FileFormat::Musepack);
}

#[test]
fn test_musepack_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.mpc").unwrap();
    assert_eq!(fmt, FileFormat::Musepack);
}

#[test]
fn test_musical_instrument_digital_interface() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.mid").unwrap();
    assert_eq!(fmt, FileFormat::MusicalInstrumentDigitalInterface);
}

#[test]
fn test_ogg_flac() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.oga").unwrap();
    assert_eq!(fmt, FileFormat::OggFlac);
}

#[test]
fn test_ogg_opus() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.opus").unwrap();
    assert_eq!(fmt, FileFormat::OggOpus);
}

#[test]
fn test_ogg_speex() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.spx").unwrap();
    assert_eq!(fmt, FileFormat::OggSpeex);
}

#[test]
fn test_ogg_vorbis() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.ogg").unwrap();
    assert_eq!(fmt, FileFormat::OggVorbis);
}

#[test]
fn test_qualcomm_purevoice() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.qcp").unwrap();
    assert_eq!(fmt, FileFormat::QualcommPurevoice);
}

#[test]
fn test_quite_ok_audio() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.qoa").unwrap();
    assert_eq!(fmt, FileFormat::QuiteOkAudio);
}

#[test]
fn test_realaudio_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.ra").unwrap();
    assert_eq!(fmt, FileFormat::Realaudio);
}

#[cfg(feature = "reader-rm")]
#[test]
fn test_realaudio_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.ra").unwrap();
    assert_eq!(fmt, FileFormat::Realaudio);
}

#[test]
fn test_scream_tracker3_module() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.s3m").unwrap();
    assert_eq!(fmt, FileFormat::ScreamTracker3Module);
}

#[test]
fn test_sony_dsd_stream_file() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.dsf").unwrap();
    assert_eq!(fmt, FileFormat::SonyDsdStreamFile);
}

#[test]
fn test_soundfont2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.sf2").unwrap();
    assert_eq!(fmt, FileFormat::Soundfont2);
}

#[test]
fn test_ultimate_soundtracker_module_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.mod").unwrap();
    assert_eq!(fmt, FileFormat::UltimateSoundtrackerModule);
}

#[test]
fn test_ultimate_soundtracker_module_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.mod").unwrap();
    assert_eq!(fmt, FileFormat::UltimateSoundtrackerModule);
}

#[test]
fn test_waveform_audio_1() {
    let fmt = FileFormat::from_file("fixtures/audio/sample1.wav").unwrap();
    assert_eq!(fmt, FileFormat::WaveformAudio);
}

#[test]
fn test_waveform_audio_2() {
    let fmt = FileFormat::from_file("fixtures/audio/sample2.wav").unwrap();
    assert_eq!(fmt, FileFormat::WaveformAudio);
}

#[test]
fn test_waveform_audio_3() {
    let fmt = FileFormat::from_file("fixtures/audio/sample3.wav").unwrap();
    assert_eq!(fmt, FileFormat::WaveformAudio);
}

#[test]
fn test_waveform_audio_4() {
    let fmt = FileFormat::from_file("fixtures/audio/sample4.wav").unwrap();
    assert_eq!(fmt, FileFormat::WaveformAudio);
}

#[test]
fn test_wavpack() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.wv").unwrap();
    assert_eq!(fmt, FileFormat::Wavpack);
}

#[cfg(feature = "reader-asf")]
#[test]
fn test_windows_media_audio() {
    let fmt = FileFormat::from_file("fixtures/audio/sample.wma").unwrap();
    assert_eq!(fmt, FileFormat::WindowsMediaAudio);
}
