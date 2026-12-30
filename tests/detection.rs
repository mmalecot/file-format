//! Detects data that the fixtures do not cover, or that look like a format without being one.

use file_format::FileFormat;

/// Creates a ZIP archive that holds files without compression.
#[cfg(feature = "reader-zip")]
fn zip_archive(files: &[(&str, &str)]) -> Vec<u8> {
    let mut local_headers = Vec::new();
    let mut central_directory = Vec::new();
    for (name, content) in files {
        // Both headers share the sizes of the content, of the name and of the extra field
        let sizes = [content.len(), content.len(), name.len()];
        let sizes = sizes.map(|size| (size as u32).to_le_bytes()).concat();
        let offset = (local_headers.len() as u32).to_le_bytes();
        local_headers.extend([b"PK\x03\x04".as_slice(), &[0; 14], &sizes].concat());
        local_headers.extend(name.bytes().chain(content.bytes()));
        central_directory.extend([b"PK\x01\x02".as_slice(), &[0; 16], &sizes].concat());
        central_directory.extend([&[0; 10], offset.as_slice(), name.as_bytes()].concat());
    }
    let count = (files.len() as u16).to_le_bytes();
    let end = [
        b"PK\x05\x06\0\0\0\0".as_slice(),
        &count,
        &count,
        &(central_directory.len() as u32).to_le_bytes(),
        &(local_headers.len() as u32).to_le_bytes(),
        b"\0\0",
    ];
    [local_headers, central_directory, end.concat()].concat()
}

#[test]
fn test_advanced_video_coding_units() {
    // A delimiter and a message can precede the parameters
    let parameters = b"\0\0\0\x01\x67\x64\0\x1E\xAC";
    let units = [
        b"\0\0\0\x01\x09\x10\0\0\x01\x06\x05\x01\0\x80",
        parameters.as_slice(),
    ]
    .concat();
    for data in [parameters, units.as_slice()] {
        let fmt = FileFormat::from_bytes(data);
        assert_eq!(fmt, FileFormat::AdvancedVideoCoding);
    }

    // An image without parameters can not be decoded
    let fmt = FileFormat::from_bytes(b"\0\0\0\x01\x41\x9A\x23\x6E\x8A");
    assert_eq!(fmt, FileFormat::ArbitraryBinaryData);
}

#[test]
fn test_apache_orc_in_text() {
    // The end of the file holds the signature too
    let fmt = FileFormat::from_bytes("ORCID: 0000-0002-1825-0097\n");
    assert_ne!(fmt, FileFormat::ApacheOrc);
}

#[cfg(feature = "reader-dmg")]
#[test]
fn test_apple_disk_image_first_encryption() {
    // The first version of encrypted images ends with its signature
    let data = [[0; 1024].as_slice(), b"cdsaencr"].concat();
    assert_eq!(FileFormat::from_bytes(data), FileFormat::AppleDiskImage);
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
fn test_arc_first_method() {
    // The first method has a shorter header
    let header = b"\x1A\x01hello.txt\0\0\0\0\x05\0\0\0\0\0\0\0\0\0";
    let fmt = FileFormat::from_bytes([header, b"Hello\x1A\0".as_slice()].concat());
    assert_eq!(fmt, FileFormat::Arc);

    // Another header or the end must follow the file
    let fmt = FileFormat::from_bytes([header, b"Hello, world".as_slice()].concat());
    assert_eq!(fmt, FileFormat::ArbitraryBinaryData);
}

#[test]
fn test_bzip2_in_text() {
    assert_ne!(
        FileFormat::from_bytes("BZhang wrote this"),
        FileFormat::Bzip2
    );
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_chemical_markup_language_molecule() {
    for xml in [
        "<molecule><atomArray><atom/></atomArray></molecule>",
        r#"<molecule xmlns="http://www.xml-cml.org/schema"/>"#,
    ] {
        let fmt = FileFormat::from_bytes(xml);
        assert_eq!(fmt, FileFormat::ChemicalMarkupLanguage, "{xml}");
    }
}

#[test]
fn test_common_object_file_format_in_other_data() {
    // Nodes of a TIN of ArcInfo, whose first bytes are the ones of an object for Itanium
    let data = b"\0\x02\0\x02\0\x02\0\x02\0\x84\x01\x84\0\x84\0\x84\0\x84\0\x04\x01\x1C";
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::ArbitraryBinaryData
    );
}

#[test]
fn test_cpio_afio() {
    let header = format!("070727{}m{}", "0".repeat(24), "0".repeat(85));
    assert_eq!(FileFormat::from_bytes(header), FileFormat::Cpio);
}

#[test]
fn test_cpio_in_text() {
    for text in ["0707123456", "07071999,Alice"] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::Cpio);
    }
}

#[test]
fn test_dbase_in_other_data() {
    // The date, the size of the header and the first field tell a table
    let mut data = [0; 96];
    data[..12].copy_from_slice(b"\x03\x7E\x0C\x1E\0\0\0\0\x41\0\x0B\0");
    data[32..44].copy_from_slice(b"NAME\0\0\0\0\0\0\0C");
    assert_eq!(FileFormat::from_bytes(data), FileFormat::Dbase);
    for (index, byte) in [(2, 13), (3, 0), (8, 0x20), (10, 1), (32, 0), (43, b'?')] {
        let mut data = data;
        data[index] = byte;
        assert_eq!(
            FileFormat::from_bytes(data),
            FileFormat::ArbitraryBinaryData
        );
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

#[cfg(feature = "reader-txt")]
#[test]
fn test_drawing_interchange_format_ascii_comments() {
    // Comments can precede the first section
    let comments = "999\r\nProgram\r\n".repeat(3);
    for section in ["  0\r\nSECTION\r\n", " 0\nSECTION\n", "0\nSECTION"] {
        for data in [section, &format!("{comments}{section}")] {
            let fmt = FileFormat::from_bytes(data);
            assert_eq!(fmt, FileFormat::DrawingInterchangeFormatAscii, "{data:?}");
        }
    }
    for data in ["0\r\n1000\r\n", &format!("{comments}1000\r\n")] {
        assert_eq!(FileFormat::from_bytes(data), FileFormat::PlainText);
    }
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_extensible_markup_language_document_type() {
    // The root element follows the declarations of the document type, whose texts can hold tags
    let data = "<?xml version=\"1.0\"?>\n\
                <!DOCTYPE note [\n  <!ENTITY tag \"<svg>\">\n  <!ELEMENT note ANY>\n] >\n\
                <note>&tag;</note>\n";
    let fmt = FileFormat::from_bytes(data);
    assert_eq!(fmt, FileFormat::ExtensibleMarkupLanguage);
    let fmt = FileFormat::from_bytes(data.replace("<note>", "<rss version='2.0'>"));
    assert_eq!(fmt, FileFormat::ReallySimpleSyndication);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_extensible_markup_language_long_comment() {
    // The root element can be far from the declaration
    let comment = "Comment ".repeat(2_000);
    let fmt = FileFormat::from_bytes(format!("<?xml version=\"1.0\"?><!--{comment}--><svg/>"));
    assert_eq!(fmt, FileFormat::ScalableVectorGraphics);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_extensible_markup_language_other_roots() {
    // FreeMind map, styles of MuseScore and of a QGIS layer, and description of a SOAP service
    for xml in [
        r#"<map version="1.0.1"><node TEXT="Hello"/></map>"#,
        r#"<?xml version="1.0"?><map version="1.0.1"><node TEXT="Hello"/></map>"#,
        r#"<?xml version="1.0"?><museScore version="4.60"><Style></Style></museScore>"#,
        r#"<?xml version="1.0"?><qgis version="3.40" styleCategories="Fields"><flags/></qgis>"#,
        concat!(
            r#"<?xml version="1.0"?><definitions xmlns="http://schemas.xmlsoap.org/wsdl/" "#,
            r#"xmlns:soap="http://schemas.xmlsoap.org/wsdl/soap/"><binding name="a" type="b">"#,
            r#"<soap:binding/></binding></definitions>"#
        ),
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

#[cfg(all(feature = "reader-txt", feature = "reader-xml"))]
#[test]
fn test_extensible_markup_language_without_declaration() {
    for (data, fmt) in [
        // The vocabulary, or the end tag of the root element, tells the documents
        (
            "\n<!-- Comment --><gpx version=\"1.1\">",
            FileFormat::GpsExchangeFormat,
        ),
        ("\u{FEFF}<svg/>", FileFormat::ScalableVectorGraphics),
        (
            "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"24\"><path d=\"M0 0\"/></svg>\0",
            FileFormat::ScalableVectorGraphics,
        ),
        (
            "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"24",
            FileFormat::ScalableVectorGraphics,
        ),
        (
            "<a:list xmlns:a='urn:a'>\n  <a:item/>\n</a:list>\n",
            FileFormat::ExtensibleMarkupLanguage,
        ),
        // The configuration files of Apache HTTP Server have tags, but not the ones of XML
        (
            "<VirtualHost *:80>\n  ServerName example.com\n</VirtualHost>\n",
            FileFormat::PlainText,
        ),
        ("<list>\nText\n", FileFormat::PlainText),
        // Other texts can be wrapped in a tag, such as the instructions of language models
        ("<list>\n- Item\n</list>\n", FileFormat::PlainText),
    ] {
        assert_eq!(FileFormat::from_bytes(data), fmt, "{data:?}");
    }
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_extensible_metadata_platform_roots() {
    // The element around the RDF had another name at first, and it is optional in a packet
    let rdf = "<rdf:RDF xmlns:rdf=\"http://www.w3.org/1999/02/22-rdf-syntax-ns#\"><a/></rdf:RDF>";
    for (data, fmt) in [
        (
            format!("<x:xapmeta xmlns:x=\"adobe:ns:meta/\">{rdf}</x:xapmeta>"),
            FileFormat::ExtensibleMetadataPlatform,
        ),
        (
            format!("<?xpacket begin=\"\u{FEFF}\" id=\"W5M0MpCehiHzreSzNTczkc9d\"?>{rdf}"),
            FileFormat::ExtensibleMetadataPlatform,
        ),
        (rdf.to_owned(), FileFormat::ExtensibleMarkupLanguage),
    ] {
        assert_eq!(FileFormat::from_bytes(&data), fmt, "{data}");
    }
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

#[cfg(feature = "reader-json")]
#[test]
fn test_geojson_sorted_members() {
    // The members that tell the format can come after the ones that the reader can hold
    let feature = r#"{"geometry": null, "properties": {}, "type": "Feature"}, "#;
    let data = format!(r#"{{"features": [{}"#, feature.repeat(1000));
    assert_eq!(FileFormat::from_bytes(data), FileFormat::Geojson);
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

#[cfg(feature = "reader-json")]
#[test]
fn test_gl_transmission_format_in_other_json() {
    let asset = r#"{"asset": {"version": "2.0"}"#;
    let fmt = FileFormat::from_bytes(format!("{asset}}}"));
    assert_eq!(fmt, FileFormat::GlTransmissionFormat);

    // The tilesets of 3D Tiles have an asset too
    let fmt = FileFormat::from_bytes(format!(r#"{asset}, "geometricError": 1}}"#));
    assert_eq!(fmt, FileFormat::JavascriptObjectNotation);
}

#[cfg(feature = "reader-json")]
#[test]
fn test_gl_transmission_format_sorted_members() {
    // Many accessors can precede the asset
    let accessors = r#"{"bufferView": 0}, "#.repeat(1_000);
    let data = format!(r#"{{"accessors": [{accessors}{{}}], "asset": {{"version": "2.0"}}}}"#);
    let fmt = FileFormat::from_bytes(data);
    assert_eq!(fmt, FileFormat::GlTransmissionFormat);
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

#[cfg(feature = "reader-gzip")]
#[test]
fn test_gzip_header_and_blocks() {
    // The header can hold extra data, a name, a comment and a checksum
    let header = b"\x1F\x8B\x08\x1E\0\0\0\0\0\xFF\x02\0ab name\0comment\0\x12\x34".as_slice();
    for block in [
        // Block that is not compressed
        b"\x01\x06\0\xF9\xFF<svg/>".as_slice(),
        // Codes that the format defines, and a repetition of the white space before the element
        b"\x53\x50\x40\x00\x9B\xE2\xB2\x74\x7D\x3B\x00",
        // Codes that the block defines, for a comment, the element and its content
        b"\x9D\x8B\x3B\x16\x82\x30\x10\x00\x7B\x4E\x11\xAB\x54\x61\x23\x76\xBE\x90\xBB\x08\x84\x6C\x94\
          \x9F\xC9\xC2\xA2\xA7\x17\xE8\x69\xEC\xE6\xBD\x99\x31\x17\xA5\x1E\x55\xDD\xB8\xD6\x63\x78\xBE\
          \xBA\x7E\x18\xA7\x77\x4C\x34\x2F\xBC\x7E\xBE\xFF\x18\xA5\x6C\x66\xD2\xE2\xC5\xDA\x77\x43\x2A\
          \x25\x12\x4D\x77\x00\x66\xCE\xF9\x96\x8F\xD1\x43\xA1\xB5\x86\xAD\x90\x82\x43\x43\x58\xCA\xAB\
          \x96\x02\x5D\xF0\x48\x07\x5B\x13\x5D\x4D\x27\x12\xAC\xD9\x5F\x9B\xFD\x00",
    ] {
        let data = [header, block].concat();
        let fmt = FileFormat::from_bytes(data);
        assert_eq!(fmt, FileFormat::ScalableVectorGraphicsGzip);
    }
}

#[cfg(feature = "reader-html")]
#[test]
fn test_hypertext_markup_language_encodings() {
    // The old pages rarely have a document type, and their encoding is not always Unicode
    let page = "<title>Caf\u{E9}</title>\r\n<p>Text</p>\r\n";
    let latin1: Vec<_> = page.chars().map(|char| char as u8).collect();
    let utf16: Vec<_> = "\u{FEFF}"
        .encode_utf16()
        .chain(page.encode_utf16())
        .flat_map(u16::to_le_bytes)
        .collect();
    for data in [latin1, utf16] {
        let fmt = FileFormat::from_bytes(data);
        assert_eq!(fmt, FileFormat::HypertextMarkupLanguage);
    }
}

#[cfg(all(feature = "reader-html", feature = "reader-txt"))]
#[test]
fn test_hypertext_markup_language_without_document_type() {
    // Browsers accept these elements after white space and comments, in any case
    for data in [
        "\n  <HTML lang=en>\n<TITLE>Title</TITLE>",
        "<!-- Comment -->\r\n<title>Title</title>\r\n<p>Paragraph</p>\r\n",
        "\u{feff}<P ALIGN=center>Paragraph<BR>\n",
        "<!DOCTYPE HTML>\nText",
        "\n<!doctype html>\n<title>Title</title>\nText",
    ] {
        let fmt = FileFormat::from_bytes(data);
        assert_eq!(fmt, FileFormat::HypertextMarkupLanguage, "{data:?}");
    }

    // Texts can start with a tag too, or with a script
    for data in [
        "<p align=\"center\"><img src=\"logo.png\"></p>\n\n# Project\n\nDescription.\n",
        "<address>\n",
        "<?php echo '<p>Text</p>';\n",
        "a < b > c",
    ] {
        let fmt = FileFormat::from_bytes(data);
        assert_eq!(fmt, FileFormat::PlainText, "{data:?}");
    }
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_internet_message_format_in_text() {
    // A memo, a patch, settings, and a text whose first word precedes a colon
    for text in [
        "TO: Everyone\nFROM: Someone\nSUBJECT: Memo\n\nHello\n",
        "From: A <a@example.org>\nDate: Thu, 1 Jan 2026 00:00:00 +0000\nSubject: Fix\n\n---\n",
        "from: a@example.org\nname: value\n",
        "To: a@example.org\nI wrote this mail.\nFrom: b@example.org\n",
    ] {
        assert_eq!(FileFormat::from_bytes(text), FileFormat::PlainText);
    }
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_internet_message_format_long_header() {
    // The address of the author can be far, on another line than the name of its field
    let fields = "Received: from example.org\r\n\tby example.com\r\n".repeat(200);
    let data = format!("{fields}from: A long name\r\n <a@example.org>\r\n\r\nHello\r\n");
    let fmt = FileFormat::from_bytes(data);
    assert_eq!(fmt, FileFormat::InternetMessageFormat);
}

#[cfg(feature = "reader-json")]
#[test]
fn test_javascript_object_notation_beginning() {
    // The first 40 KB of an array are enough
    let data = format!("[{}{{}}]", "{\"id\":1},".repeat(10_000));
    let fmt = FileFormat::from_bytes(&data[..40_960]);
    assert_eq!(fmt, FileFormat::JavascriptObjectNotation);
}

#[cfg(all(feature = "reader-json", feature = "reader-txt"))]
#[test]
fn test_javascript_object_notation_in_text() {
    // The other texts can start with brackets, hold a single value or miss the end of an array
    for data in [
        "[section]\nname = value\n",
        "{\\rtl text}",
        "[1] Reference\n",
        "[1, 2",
        "{name: 'value'}",
        "{\"name\": \"value\"]",
        "{\"name\": \u{E9}}",
        "{\"name\":}",
        "\"value\"",
        "42\n",
        "true",
    ] {
        let fmt = FileFormat::from_bytes(data);
        assert_eq!(fmt, FileFormat::PlainText, "{data}");
    }

    // Only the beginning of a long log can look like a document
    let fmt = FileFormat::from_bytes(format!("[\n{}Error\n", "1,\n".repeat(5_000)));
    assert_eq!(fmt, FileFormat::PlainText);
}

#[cfg(feature = "reader-json")]
#[test]
fn test_javascript_object_notation_variants() {
    for data in [
        "\u{FEFF} [ ] ",
        "{\"a\\\"}\": [-1.5e+3, null, {\"b\": \"\u{E9}\\u00e9\"}]}\r\n",
        // Values that are not finite, as Python writes them, and commas that many programs accept
        "{\"a\": NaN, \"b\": [-Infinity, 1,],}",
        // Beginning of a document
        "{\"a\": 1, \"b\": \"tex",
    ] {
        let fmt = FileFormat::from_bytes(data);
        assert_eq!(fmt, FileFormat::JavascriptObjectNotation, "{data}");
    }

    // The end of the first page, or of the longer beginning that is read next, can cut any value
    for size in (4_040..4_100).chain(40_900..40_960) {
        let text = "a".repeat(size);
        let data = format!(r#"{{"id": "{text}", "name": -12.5e3, "type": {{"a": true}}}}"#);
        let fmt = FileFormat::from_bytes(data);
        assert_eq!(fmt, FileFormat::JavascriptObjectNotation);
    }
}

#[cfg(feature = "reader-json")]
#[test]
fn test_json_lines() {
    let fmt = FileFormat::from_bytes("{\"a\": 1}\r\n{\"a\": 2}\r\n");
    assert_eq!(fmt, FileFormat::JsonLines);

    // The values are on their own lines
    let fmt = FileFormat::from_bytes("{\"a\": 1}{\"a\": 2}");
    assert_ne!(fmt, FileFormat::JsonLines);

    // The first lines, or only the first one, can be long
    let line = |size| format!("{{\"a\": \"{}\"}}\n", "b".repeat(size));
    for data in [line(10_000).repeat(3), line(50_000) + &line(1).repeat(2)] {
        assert_eq!(FileFormat::from_bytes(data), FileFormat::JsonLines);
    }

    // The first page can end just before or after the end of the first line
    for size in 4_083..4_089 {
        let data = line(size) + &line(1);
        assert_eq!(FileFormat::from_bytes(data), FileFormat::JsonLines);
    }
}

#[test]
fn test_lempel_ziv_markov_chain_algorithm_sizes() {
    // Size of the dictionary, then size of the content, which is unknown when all its bits are set
    for data in [
        b"\x5D\x00\x10\x00\x00\x00\x1C\0\0\0\0\0\0\0\x33",
        b"\x5E\x00\x00\x80\x00\xFF\xFF\xFF\xFF\xFF\xFF\xFF\xFF\0\x33",
    ] {
        let fmt = FileFormat::from_bytes(data);
        assert_eq!(fmt, FileFormat::LempelZivMarkovChainAlgorithm);
    }
    let fmt = FileFormat::from_bytes(b"\x5D\x01\x10\x00\x00\x00\x1C\0\0\0\0\0\0\0\x33");
    assert_eq!(fmt, FileFormat::ArbitraryBinaryData);
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_lines_of_mac_os_classic() {
    // A carriage return alone ends the lines, and the last one is cut in a long file
    let entities = "0\r3DFACE\r8\rLayer\r".repeat(4_000);
    for (data, fmt) in [
        (
            format!("999\rProgram\r  0\rSECTION\r  2\rENTITIES\r{entities}"),
            FileFormat::DrawingInterchangeFormatAscii,
        ),
        (
            "1\r00:00:02,000 --> 00:00:04,500\rText\r".into(),
            FileFormat::SubripText,
        ),
        (
            "# Cube\rv 1.0 -1.0 1.0\r".into(),
            FileFormat::WavefrontObject,
        ),
        ("First line\rLast line\r".into(), FileFormat::PlainText),
    ] {
        assert_eq!(FileFormat::from_bytes(data), fmt);
    }
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_lrc_in_logs() {
    // The times of the lyrics have a fraction
    let fmt = FileFormat::from_bytes("[au: Author]\n[00:12.00][00:42.00]Text\n");
    assert_eq!(fmt, FileFormat::Lrc);
    for data in ["[12:34:56] Text\n", "[12:34] Text\n", "[a:b]\nText\n"] {
        assert_eq!(FileFormat::from_bytes(data), FileFormat::PlainText);
    }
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

#[cfg(feature = "reader-mp4")]
#[test]
fn test_mpeg4_part14_large_box() {
    // The size of the media data has 64 bits, and precedes the description of the tracks
    let data = [
        b"\0\0\0\x10ftypisom\0\0\0\0".as_slice(),
        b"\0\0\0\x01mdat\0\0\0\0\0\0\x20\x00",
        &[0; 0x2000 - 16],
        b"\0\0\0\x30moov\0\0\0\x28trak\0\0\0\x20mdia",
        b"\0\0\0\x18hdlr\0\0\0\0\0\0\0\0vide\0\0\0\0",
    ];
    let fmt = FileFormat::from_bytes(data.concat());
    assert_eq!(fmt, FileFormat::Mpeg4Part14Video);
}

#[cfg(all(feature = "reader-exe", feature = "reader-txt"))]
#[test]
fn test_ms_dos_executable_in_text() {
    for text in [
        &format!("MZ,Intensity\n{}", "100.05,1200\n".repeat(5)),
        "\u{FEFF}MZ,Intensity\n1,2\n",
    ] {
        assert_eq!(FileFormat::from_bytes(text), FileFormat::PlainText);
    }
}

#[cfg(feature = "reader-zip")]
#[test]
fn test_musicxml_zip_in_other_containers() {
    // An archive with the same files gives another media type
    let archive = |media_type| {
        zip_archive(&[
            ("mimetype", media_type),
            ("META-INF/container.xml", ""),
            ("version.xml", ""),
        ])
    };
    let fmt = FileFormat::from_bytes(archive("application/x-unknown"));
    assert_eq!(fmt, FileFormat::Zip);
    let fmt = FileFormat::from_bytes(archive("application/hwp+zip"));
    assert_eq!(fmt, FileFormat::OpenWordProcessorMarkupLanguage);
}

#[cfg(feature = "reader-exe")]
#[test]
fn test_new_executable_with_fonts() {
    // A program can hold fonts too, but also has segments of code
    let mut data = std::fs::read("fixtures/font/windows_font.fon").unwrap();
    let header = usize::from(data[60]);
    data[header + 0x1C] = 1;
    assert_eq!(FileFormat::from_bytes(data), FileFormat::NewExecutable);
}

#[cfg(feature = "reader-zip")]
#[test]
fn test_numpy_array_zip_with_other_files() {
    let fmt = FileFormat::from_bytes(zip_archive(&[("x.npy", ""), ("group/y.npy", "")]));
    assert_eq!(fmt, FileFormat::NumpyArrayZip);
    let fmt = FileFormat::from_bytes(zip_archive(&[("x.npy", ""), ("labels.txt", "")]));
    assert_eq!(fmt, FileFormat::Zip);
}

#[test]
fn test_object_file_format_variants() {
    // Letters give the content of the vertices, and some programs forget the first line break
    for data in [
        "STCOFF\n# Comment\n3 1 0\n",
        "OFF3 1 0\n0 0 0\n",
        "NOFF BINARY\n\0\0",
    ] {
        assert_eq!(FileFormat::from_bytes(data), FileFormat::ObjectFileFormat);
    }
    assert_ne!(
        FileFormat::from_bytes("OFF\nText\n"),
        FileFormat::ObjectFileFormat
    );
}

#[cfg(feature = "reader-zip")]
#[test]
fn test_office_open_xml_document_beginning() {
    // The first files are enough when the end of the archive is missing
    let mut data = zip_archive(&[
        ("[Content_Types].xml", "<Types/>"),
        ("word/document.xml", "<document/>"),
    ]);
    data.truncate(data.len() / 2);
    let fmt = FileFormat::from_bytes(&data);
    assert_eq!(fmt, FileFormat::OfficeOpenXmlDocument);

    // A document inside another archive tells nothing about it, even when its header does not give
    // its size
    let document = String::from_utf8(data).unwrap();
    let mut data = zip_archive(&[("report.docx", &document)]);
    assert_eq!(FileFormat::from_bytes(&data), FileFormat::Zip);
    data[6] = 0x08;
    data[18..26].fill(0);
    assert_eq!(FileFormat::from_bytes(&data), FileFormat::Zip);
}

#[cfg(feature = "reader-cfb")]
#[test]
fn test_outlook_item_without_class() {
    // Some programs do not write the class of the root
    let mut data = std::fs::read("fixtures/other/outlook_item.msg").unwrap();
    let class = b"\x0B\x0D\x02\0\0\0\0\0\xC0\0\0\0\0\0\0\x46";
    let start = data.windows(16).position(|bytes| bytes == class).unwrap();
    data[start..start + 16].fill(0);
    assert_eq!(FileFormat::from_bytes(data), FileFormat::OutlookItem);
}

#[test]
fn test_pcap_now_generic_capture_block_type_only() {
    // Text starting with LF CR CR LF is not pcapng without the byte-order magic
    let fmt = FileFormat::from_bytes(b"\n\r\r\n<a/>");
    assert_ne!(fmt, FileFormat::PcapNowGenericCapture);
}

#[test]
fn test_pem_private_key_after_parameters() {
    // Names of the curves P-256 and P-384
    for name in ["BggqhkjOPQMBBw==", "BgUrgQQAIg=="] {
        for line_break in ["\n", "\r\n"] {
            let parameters = [
                "-----BEGIN EC PARAMETERS-----",
                name,
                "-----END EC PARAMETERS-----",
                "",
            ]
            .join(line_break);
            let fmt = FileFormat::from_bytes(&parameters);
            assert_eq!(fmt, FileFormat::PrivacyEnhancedMail);
            let fmt = FileFormat::from_bytes(parameters + "-----BEGIN EC PRIVATE KEY-----");
            assert_eq!(fmt, FileFormat::PemPrivateKey);
        }
    }
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_plain_text_before_other_data() {
    // The end of the file tells that a long text precedes other data
    let text = "Header\n".repeat(10_000);
    let fmt = FileFormat::from_bytes([text.as_bytes(), &[0, 1, 2, 3]].concat());
    assert_eq!(fmt, FileFormat::ArbitraryBinaryData);

    // The documents of GNU Info end with a table that has control characters
    let table = "Node: Introduction\x7F1234\n".repeat(500);
    let fmt = FileFormat::from_bytes(format!("{text}\x1F\nTag Table:\n{table}"));
    assert_eq!(fmt, FileFormat::PlainText);
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_plain_text_control_characters() {
    // Programs color their output with escape sequences, and MS-DOS ended texts with a character, as
    // some programs in C do
    let text = "Text\n".repeat(20) + "\0";
    for data in ["\x1B[31mRed\x1B[0m\n", "Text\r\n\x1A", &text] {
        assert_eq!(FileFormat::from_bytes(data), FileFormat::PlainText);
    }

    // UTF-16 needs a byte order mark, and its last character can be cut
    for data in [
        b"\xFF\xFET\0e\0x\0t\0\xE9\0\n\0\x3D\xD8".as_slice(),
        b"\xFE\xFF\0T\0e\0x\0t\0\xE9\0\n\xD8",
    ] {
        assert_eq!(FileFormat::from_bytes(data), FileFormat::PlainText);
    }

    // Some long texts hold a few other control characters
    let data = format!("{}\x1D\n", "Text\n".repeat(100));
    assert_eq!(FileFormat::from_bytes(data), FileFormat::PlainText);

    // A header in text can precede other data
    let data = [b"Header\n".repeat(20).as_slice(), b"\x00\x01"].concat();
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::ArbitraryBinaryData
    );
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_plain_text_cut_in_character() {
    // The first text is cut by the end of the data, the second one by the end of the first page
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

#[cfg(feature = "reader-txt")]
#[test]
fn test_plain_text_other_encodings() {
    // French in ISO 8859-1, then Russian in Windows-1251
    for data in [
        b"Caf\xE9 cr\xE8me\n".as_slice(),
        &b"\xD2\xE5\xEA\xF1\xF2 ".repeat(16),
    ] {
        assert_eq!(FileFormat::from_bytes(data), FileFormat::PlainText);
    }

    // Binary data have control characters or no white space, but short ones can have both by chance
    for data in [
        b"Caf\xE9 cr\xE8me\x01\n".as_slice(),
        &[0xC8; 100],
        b"\xD2\xE5\xEA\xF1\xF2 ",
    ] {
        assert_eq!(
            FileFormat::from_bytes(data),
            FileFormat::ArbitraryBinaryData
        );
    }
}

#[cfg(feature = "reader-pdf")]
#[test]
fn test_portable_document_format_after_other_data() {
    // Adobe Acrobat accepts the header in the first 1024 bytes
    let document = b"%PDF-1.4\n%%EOF\n".as_slice();
    let data = [b"\x01Printer job\r\n".repeat(20).as_slice(), document].concat();
    let fmt = FileFormat::from_bytes(data);
    assert_eq!(fmt, FileFormat::PortableDocumentFormat);
    let data = [[1; 1024].as_slice(), document].concat();
    let fmt = FileFormat::from_bytes(data);
    assert_eq!(fmt, FileFormat::ArbitraryBinaryData);

    // A text about the format can hold the header
    let fmt = FileFormat::from_bytes("Documents start with %PDF-1.4.\n");
    assert_ne!(fmt, FileFormat::PortableDocumentFormat);
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_protein_data_bank_in_text() {
    // The names of the records are also words
    for text in [
        "ATOM\n",
        "ATOM is a syndication format\n",
        "LINK\nSOURCE\nTITLE\n",
        "TITLE\n\nText\n",
    ] {
        let fmt = FileFormat::from_bytes(text);
        assert_eq!(fmt, FileFormat::PlainText, "{text}");
    }
}

#[test]
fn test_python_pickle_and_bytecode_versions() {
    for (data, fmt) in [
        // Pickles of an integer, with the protocols 2 and 5
        (b"\x80\x02K*.".as_slice(), FileFormat::PythonPickle),
        (b"\x80\x05K*.", FileFormat::PythonPickle),
        (b"\x80\x02K*", FileFormat::ArbitraryBinaryData),
        // Modules of the versions 2.7, 3.6 and 3.14, whose headers have several sizes
        (
            b"\x03\xF3\r\n\0\0\0\0c\0\0\0\0\0\0\0\0",
            FileFormat::PythonBytecode,
        ),
        (
            b"3\r\r\n\0\0\0\0\0\0\0\0\xE3\0\0\0\0\0\0\0\0\0\0\0\0",
            FileFormat::PythonBytecode,
        ),
        (
            b"\x2B\x0E\r\n\0\0\0\0\0\0\0\0\0\0\0\0\xE3\0\0\0\0\0\0\0\0\0\0\0\0",
            FileFormat::PythonBytecode,
        ),
    ] {
        assert_eq!(FileFormat::from_bytes(data), fmt);
    }
}

#[test]
fn test_shapefile_in_other_data() {
    // The index of a grid of ArcInfo starts with the same number, but has no version
    let mut data = [0; 108];
    data[..8].copy_from_slice(b"\0\0\x27\x0A\xFF\xFF\xFC\x14");
    data[27] = 54;
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::ArbitraryBinaryData
    );
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_signatures_after_byte_order_mark() {
    // The signature of a text is the one of its content
    let text = "\u{FEFF}BEGIN:VCALENDAR\r\n";
    let utf16 = |bytes: fn(u16) -> [u8; 2]| text.encode_utf16().flat_map(bytes).collect();
    for data in [
        text.into(),
        utf16(u16::to_be_bytes),
        utf16(u16::to_le_bytes),
    ] {
        let data: Vec<u8> = data;
        assert_eq!(FileFormat::from_bytes(data), FileFormat::Icalendar);
    }

    // Some texts have a header instead of a signature
    let fmt = FileFormat::from_bytes("\u{FEFF}OFF\n3 1 0\n0 0 0\n1 0 0\n0 1 0\n3 0 1 2\n");
    assert_eq!(fmt, FileFormat::ObjectFileFormat);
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
fn test_skippable_frames() {
    // Compressed data can start with frames for other uses, such as the ones that pzstd writes
    let frames = b"\x50\x2A\x4D\x18\0\0\0\0\x5F\x2A\x4D\x18\x04\0\0\0\x12\0\0\0".as_slice();
    for (signature, fmt) in [
        (b"\x04\x22\x4D\x18", FileFormat::Lz4),
        (b"\x28\xB5\x2F\xFD", FileFormat::Zstandard),
        (b"PK\x03\x04", FileFormat::ArbitraryBinaryData),
    ] {
        let data = [frames, signature].concat();
        assert_eq!(FileFormat::from_bytes(data), fmt);
    }
}

#[test]
fn test_stereolithography_binary_named_solid() {
    // The header of the binary form is free, and its size depends on the number of triangles
    let mut data = vec![b' '; 184];
    data[..5].copy_from_slice(b"solid");
    data[80..84].copy_from_slice(&[2, 0, 0, 0]);
    let fmt = FileFormat::from_bytes(&data);
    assert_eq!(fmt, FileFormat::StereolithographyBinary);
    data.push(b' ');
    let fmt = FileFormat::from_bytes(data);
    assert_eq!(fmt, FileFormat::StereolithographyAscii);
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_subrip_text_other_numbers() {
    for data in [
        "\r\n\r\n53\r\n00:00:02,000 --> 00:00:04,500 X1:10 X2:20\r\nText\r\n",
        "7\n0:00:02.0 --> 0:00:04.5\nText\n",
        "1\n00:02,000 --> 00:04,500\nText\n",
        "\u{FEFF}1\n00:00:02,000-->00:00:04,500\nText\n",
    ] {
        assert_eq!(FileFormat::from_bytes(data), FileFormat::SubripText);
    }
    let fmt = FileFormat::from_bytes("1\n2 --> 3\n");
    assert_eq!(fmt, FileFormat::PlainText);
}

#[test]
fn test_super_nintendo_entertainment_system_rom_after_copier_header() {
    let rom = std::fs::read("fixtures/rom/super_nintendo_entertainment_system_rom_1.sfc").unwrap();
    let fmt = FileFormat::from_bytes([vec![0; 512], rom].concat());
    assert_eq!(fmt, FileFormat::SuperNintendoEntertainmentSystemRom);
}

#[test]
fn test_symbolic_link_in_other_text() {
    let fmt = FileFormat::from_bytes("ID;PWXL;N;E\rC;Y1;X1;K42\rE\r");
    assert_eq!(fmt, FileFormat::SymbolicLink);

    // The first line of a table can hold the name of a column
    let fmt = FileFormat::from_bytes("ID;Price\n1;42\n");
    assert_ne!(fmt, FileFormat::SymbolicLink);
}

#[test]
fn test_tag_image_file_format_directory_offset() {
    // The offset of the directory, 0x3D3D, looks like the main chunk of a 3D Studio file
    let fmt = FileFormat::from_bytes(b"MM\0\x2A\0\0==");
    assert_eq!(fmt, FileFormat::TagImageFileFormat);
}

#[test]
fn test_tape_archive_before_posix() {
    // The archives older than the standard only have a checksum, where spaces replace itself
    let mut data = [0; 1024];
    data[..8].copy_from_slice(b"file.txt");
    data[100..148]
        .copy_from_slice(b"0000644\x000000765\x000000024\x0000000000005\x0007234710142\x00");
    let checksum = data.iter().map(|&byte| u32::from(byte)).sum::<u32>() + 8 * 32;
    data[148..156].copy_from_slice(format!("{checksum:06o}\0 ").as_bytes());
    assert_eq!(FileFormat::from_bytes(data), FileFormat::TapeArchive);

    // The name of the file changes the checksum
    data[0] = b'F';
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::ArbitraryBinaryData
    );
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
fn test_truevision_tga_size() {
    // Gray image of 4 by 4 pixels, then its size without its last pixel
    let mut data = vec![0; 34];
    data[2] = 3;
    data[12] = 4;
    data[14] = 4;
    data[16] = 8;
    assert_eq!(FileFormat::from_bytes(&data), FileFormat::TruevisionTga);
    data.pop();
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::ArbitraryBinaryData
    );
}

#[test]
fn test_ultimate_soundtracker_module_15_samples() {
    // Title, samples, length of the song and its patterns, whose numbers can be followed by others
    let mut data = vec![0; 600 + 2 * 1024 + 8];
    data[..4].copy_from_slice(b"Song");
    data[43] = 4;
    data[45] = 64;
    data[470] = 2;
    data[473] = 1;
    data[480] = 60;
    let fmt = FileFormat::from_bytes(&data);
    assert_eq!(fmt, FileFormat::UltimateSoundtrackerModule);

    // The volume of a sample is at most 64
    data[45] = 65;
    let fmt = FileFormat::from_bytes(data);
    assert_eq!(fmt, FileFormat::ArbitraryBinaryData);
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_wavefront_object_in_text() {
    let fmt = FileFormat::from_bytes("# Comment\nmtllib \\\nfile.mtl\no Name\nv -1 0.5 1e-3\n");
    assert_eq!(fmt, FileFormat::WavefrontObject);
    for data in [
        "v\n",
        "v 1 2\n",
        "v for value\n",
        "g\ns\n",
        "# Title\n\nText\n",
    ] {
        let fmt = FileFormat::from_bytes(data);
        assert_eq!(fmt, FileFormat::PlainText, "{data}");
    }
}

#[cfg(feature = "reader-zip")]
#[test]
fn test_web_application_archive_after_many_files() {
    // The file that tells the format is the last one of a directory of several blocks
    let names: Vec<_> = (0..2_000).map(|index| format!("a/{index}.class")).collect();
    let mut files: Vec<_> = names.iter().map(|name| (name.as_str(), "")).collect();
    files.extend([("META-INF/MANIFEST.MF", ""), ("WEB-INF/web.xml", "")]);
    let fmt = FileFormat::from_reader(std::io::Cursor::new(zip_archive(&files))).unwrap();
    assert_eq!(fmt, FileFormat::WebApplicationArchive);
    files.pop();
    let fmt = FileFormat::from_reader(std::io::Cursor::new(zip_archive(&files))).unwrap();
    assert_eq!(fmt, FileFormat::JavaArchive);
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

#[cfg(feature = "reader-xml")]
#[test]
fn test_windows_media_playlist_declaration() {
    // The playlists have the same root as the documents in SMIL
    let data = "<?xml version=\"1.0\"?>\n<?wpl version=\"1.0\"?>\n<smil><head/></smil>\n";
    let fmt = FileFormat::from_bytes(data);
    assert_eq!(fmt, FileFormat::WindowsMediaPlaylist);
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_x_bitmap_in_c() {
    let fmt = FileFormat::from_bytes("/* Icon\n */\n#define a_width 8\n#define a_height 8\n");
    assert_eq!(fmt, FileFormat::XBitmap);

    // The first page can end in the comment, or just after it
    for size in [4_000, 4_060, 4_080, 4_100] {
        let comment = format!("/*{}*/", " ".repeat(size));
        let data = format!("{comment}\n#define a_width 16\n#define a_height 16\n");
        assert_eq!(FileFormat::from_bytes(data), FileFormat::XBitmap);
    }

    let fmt = FileFormat::from_bytes("#define MAX_width 8\n#include <stdio.h>\n");
    assert_eq!(fmt, FileFormat::PlainText);
}

#[test]
fn test_yet_another_flash_file_system_in_other_data() {
    // Numbers that a program can write: 1, 1 and -1
    let data = b"\x01\0\0\0\x01\0\0\0\xFF\xFF\xFF\xFF";
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::ArbitraryBinaryData
    );
}

#[test]
fn test_zlib_git_object() {
    let data =
        b"\x78\x01\x4B\xCA\xC9\x4F\x52\x30\x63\xF0\x48\xCD\xC9\xC9\xE7\x02\x00\x1D\x05\x03\xF4";
    assert_eq!(FileFormat::from_bytes(data), FileFormat::Zlib);

    // The checksum of the content is wrong
    let mut data = *data;
    data[20] = 0;
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::ArbitraryBinaryData
    );
}

#[test]
fn test_zlib_in_other_data() {
    // Data can start with the same two bytes, but not hold a block after them
    for start in [
        b"\x78\x9C\x00\x04\x00\x04\x00",
        b"\x78\x9C\xFC\xFF\xFF\xFF\xFF",
        b"\x78\x9C\x07\x00\x00\x00\x00",
    ] {
        let data = [start.as_slice(), &[0; 2_000]].concat();
        assert_eq!(
            FileFormat::from_bytes(data),
            FileFormat::ArbitraryBinaryData
        );
    }
}

#[test]
fn test_zoo_in_text() {
    for text in ["ZOO", "ZOOM IN", "ZOO 2.10 Archive."] {
        assert_ne!(FileFormat::from_bytes(text), FileFormat::Zoo);
    }
}
