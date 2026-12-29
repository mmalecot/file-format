//! Detects data that the fixtures do not cover, or that look like a format without being one.

use file_format::FileFormat;

#[test]
fn test_apple_disk_image_other_zlib_data() {
    // A Git object, which starts like many disk images
    let data =
        b"\x78\x01\x4B\xCA\xC9\x4F\x52\x30\x63\xF0\x48\xCD\xC9\xC9\xE7\x02\x00\x1D\x05\x03\xF4";
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::ArbitraryBinaryData
    );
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
fn test_bzip2_in_text() {
    assert_ne!(
        FileFormat::from_bytes("BZhang wrote this"),
        FileFormat::Bzip2
    );
}

#[test]
fn test_cpio_in_text() {
    for text in ["0707123456", "07071999,Alice"] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::Cpio);
    }
}

#[test]
fn test_der_certificate_other_structures() {
    // Beginnings of a private key (PKCS #8), a request (PKCS #10) and a store of keys (PKCS #12)
    for start in [
        b"\x30\x82\x01\x54\x02\x01\0\x30\x0D\x06\x09\x2A\x86\x48".as_slice(),
        b"\x30\x82\x01\x54\x30\x82\x01\x05\x02\x01\0\x30\x12\x31",
        b"\x30\x82\x01\x54\x02\x01\x03\x30\x82\x01\x1A\x06\x09\x2A",
    ] {
        let mut data = start.to_vec();
        data.resize(344, 0);
        assert_ne!(FileFormat::from_bytes(data), FileFormat::DerCertificate);
    }
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_extensible_markup_language_other_roots() {
    // FreeMind map, description of a SOAP service and root that starts like the one of Atom
    for xml in [
        r#"<map version="1.0.1"><node TEXT="Hello"/></map>"#,
        r#"<?xml version="1.0"?><map version="1.0.1"><node TEXT="Hello"/></map>"#,
        concat!(
            r#"<?xml version="1.0"?><definitions xmlns="http://schemas.xmlsoap.org/wsdl/" "#,
            r#"xmlns:soap="http://schemas.xmlsoap.org/wsdl/soap/"><binding name="a" type="b">"#,
            r#"<soap:binding/></binding></definitions>"#
        ),
        "<feedback>Hello</feedback>",
    ] {
        let fmt = FileFormat::from_bytes(xml);
        assert_eq!(fmt, FileFormat::ExtensibleMarkupLanguage, "{xml}");
    }
}

#[test]
fn test_extensible_markup_language_utf16() {
    let xml = r#"<?xml version="1.0" encoding="UTF-16"?><a/>"#;
    let (mut le, mut be) = (vec![0xFF, 0xFE], vec![0xFE, 0xFF]);
    for unit in xml.encode_utf16() {
        le.extend(unit.to_le_bytes());
        be.extend(unit.to_be_bytes());
    }
    let fmt = FileFormat::from_bytes(le);
    assert_eq!(fmt, FileFormat::ExtensibleMarkupLanguage);
    let fmt = FileFormat::from_bytes(be);
    assert_eq!(fmt, FileFormat::ExtensibleMarkupLanguage);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_geography_markup_language_other_namespaces() {
    // These elements are in another namespace, although they declare the one of GML too
    for tag in [
        "xs:schema xmlns:xs=\"http://www.w3.org/2001/XMLSchema\"",
        "wcs:Capabilities xmlns:wcs=\"http://www.opengis.net/wcs/2.0\"",
        "gmd:MD_Metadata xmlns:gmd=\"http://www.isotc211.org/2005/gmd\"",
    ] {
        let data =
            format!("<?xml version=\"1.0\"?><{tag} xmlns:gml=\"http://www.opengis.net/gml\"/>");
        assert_ne!(
            FileFormat::from_bytes(data),
            FileFormat::GeographyMarkupLanguage
        );
    }
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_geography_markup_language_roots() {
    for tag in [
        "ogr:FeatureCollection xmlns:ogr='http://ogr.maptools.org/' xmlns:gml='http://www.opengis.net/gml'",
        "wfs:FeatureCollection xmlns:wfs=\"http://www.opengis.net/wfs/2.0\" xmlns:gml=\"http://www.opengis.net/gml/3.2\"",
        "g:Polygon xmlns:g = \"http://www.opengis.net/gml/3.2\"",
        "Dictionary xmlns=\"http://www.opengis.net/gml\"",
        "CityModel xmlns=\"http://www.opengis.net/citygml/2.0\" xmlns:gml=\"http://www.opengis.net/gml\"",
    ] {
        let data = format!("<?xml version=\"1.0\"?><{tag}/>");
        assert_eq!(
            FileFormat::from_bytes(data),
            FileFormat::GeographyMarkupLanguage
        );
    }
}

#[test]
fn test_gl_transmission_format_binary_in_text() {
    for text in ["glTF", "glTF 2.0", "glTF is a 3D format"] {
        assert_ne!(
            FileFormat::from_bytes(text),
            FileFormat::GlTransmissionFormatBinary
        );
    }
}

#[test]
fn test_gl_transmission_format_binary_version1() {
    let fmt = FileFormat::from_bytes(b"glTF\x01\x00\x00\x00");
    assert_eq!(fmt, FileFormat::GlTransmissionFormatBinary);
}

#[test]
fn test_google_draco_in_text() {
    for text in ["DRACO", "DRACO\n", "DRACONIAN LAWS"] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::GoogleDraco);
    }
}

#[test]
fn test_google_draco_version1() {
    let fmt = FileFormat::from_bytes(b"DRACO\x01\x02\x01\x01");
    assert_eq!(fmt, FileFormat::GoogleDraco);
}

#[test]
fn test_monkeys_audio_in_text() {
    for text in ["MAC ", "MAC 1\r\nMAC 2\r\n", "MAC address: 00:1A:2B"] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::MonkeysAudio);
    }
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

#[test]
fn test_pcap_next_generation_dump_block_type_only() {
    // Text starting with LF CR CR LF is not pcapng without the byte-order magic
    let fmt = FileFormat::from_bytes(b"\n\r\r\n<a/>");
    assert_ne!(fmt, FileFormat::PcapNextGenerationDump);
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_plain_text_cut_in_character() {
    // The first text is cut by the end of the data, the second one by the limit of the reader
    let long_text = format!("a{}", "é".repeat(40_000));
    for data in [b"a\xC3".as_slice(), long_text.as_bytes()] {
        assert_eq!(FileFormat::from_bytes(data), FileFormat::PlainText);
    }
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_plain_text_invalid_characters() {
    for data in [b"a\xC3b".as_slice(), b"a\xC3\nb", b"a\xFF", b"a\x01"] {
        assert_eq!(
            FileFormat::from_bytes(data),
            FileFormat::ArbitraryBinaryData
        );
    }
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
fn test_tag_image_file_format_directory_offset() {
    // The offset of the directory, 0x3D3D, looks like the main chunk of a 3D Studio file
    let fmt = FileFormat::from_bytes(b"MM\0\x2A\0\0==");
    assert_eq!(fmt, FileFormat::TagImageFileFormat);
}

#[test]
fn test_truetype_apple_tag() {
    let fmt = FileFormat::from_bytes(b"true\0\x0C");
    assert_eq!(fmt, FileFormat::Truetype);
}

#[test]
fn test_truetype_apple_tag_in_text() {
    // The tag is also an English word and a JSON value
    for text in ["true", "true\n", "true story"] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::Truetype);
    }
}

#[test]
fn test_windows_cursor_and_icon_without_image() {
    // Beginnings of a Targa image, of worksheets of Lotus 1-2-3 and Quattro Pro, and of a resource
    // fork, none of which has a number of images there
    for data in [
        b"\0\0\x02\0\0\0\0\0\0\0\0\0\0\x01\0\x01\x18\0".as_slice(),
        b"\0\0\x02\0\x06\x04\x06\0\x08\0\0\0\0\0",
        b"\0\0\x02\0\x20\x51\x06\0\x08\0\0\0\0\0",
        b"\0\0\x01\0\0\0\x06\x8A\0\0\x05\x8A\0\0\0\x46",
    ] {
        let fmt = FileFormat::from_bytes(data);
        assert_ne!(fmt, FileFormat::WindowsCursor);
        assert_ne!(fmt, FileFormat::WindowsIcon);
    }
}

#[test]
fn test_zoo_in_text() {
    for text in ["ZOO", "ZOOM IN", "ZOO 2.10 Archive."] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::Zoo);
    }
}
