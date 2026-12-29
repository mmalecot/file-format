use file_format::FileFormat;

#[test]
fn test_activemime() {
    let fmt = FileFormat::from_file("fixtures/other/sample.mso").unwrap();
    assert_eq!(fmt, FileFormat::Activemime);
}

#[test]
fn test_advanced_systems_format() {
    let fmt = FileFormat::from_file("fixtures/other/sample.asf").unwrap();
    assert_eq!(fmt, FileFormat::AdvancedSystemsFormat);
}

#[test]
fn test_age_encryption_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.age").unwrap();
    assert_eq!(fmt, FileFormat::AgeEncryption);
}

#[test]
fn test_age_encryption_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.age").unwrap();
    assert_eq!(fmt, FileFormat::AgeEncryption);
}

#[test]
fn test_android_resource_storage_container() {
    let fmt = FileFormat::from_file("fixtures/other/sample.arsc").unwrap();
    assert_eq!(fmt, FileFormat::AndroidResourceStorageContainer);
}

#[test]
fn test_apache_arrow_columnar() {
    let fmt = FileFormat::from_file("fixtures/other/sample.arrow").unwrap();
    assert_eq!(fmt, FileFormat::ApacheArrowColumnar);
}

#[test]
fn test_apache_avro() {
    let fmt = FileFormat::from_file("fixtures/other/sample.avro").unwrap();
    assert_eq!(fmt, FileFormat::ApacheAvro);
}

#[test]
fn test_apache_parquet() {
    let fmt = FileFormat::from_file("fixtures/other/sample.parquet").unwrap();
    assert_eq!(fmt, FileFormat::ApacheParquet);
}

#[test]
fn test_arbitrary_binary_data() {
    let fmt = FileFormat::from_file("fixtures/other/sample.bin").unwrap();
    assert_eq!(fmt, FileFormat::ArbitraryBinaryData);
}

#[test]
fn test_atom_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.atom").unwrap();
    assert_eq!(fmt, FileFormat::Atom);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_atom_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.atom").unwrap();
    assert_eq!(fmt, FileFormat::Atom);
}

#[test]
fn test_clojure_script() {
    let fmt = FileFormat::from_file("fixtures/other/sample.clj").unwrap();
    assert_eq!(fmt, FileFormat::ClojureScript);
}

#[test]
fn test_compound_file_binary() {
    let fmt = FileFormat::from_file("fixtures/other/sample.cfb").unwrap();
    assert_eq!(fmt, FileFormat::CompoundFileBinary);
}

#[test]
fn test_der_certificate() {
    let fmt = FileFormat::from_file("fixtures/other/sample.der").unwrap();
    assert_eq!(fmt, FileFormat::DerCertificate);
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

#[test]
fn test_digital_imaging_and_communications_in_medicine() {
    let fmt = FileFormat::from_file("fixtures/other/sample.dcm").unwrap();
    assert_eq!(fmt, FileFormat::DigitalImagingAndCommunicationsInMedicine);
}

#[test]
fn test_empty() {
    let fmt = FileFormat::from_file("fixtures/other/sample.empty").unwrap();
    assert_eq!(fmt, FileFormat::Empty);
}

#[test]
fn test_extensible_binary_meta_language() {
    let fmt = FileFormat::from_file("fixtures/other/sample.ebml").unwrap();
    assert_eq!(fmt, FileFormat::ExtensibleBinaryMetaLanguage);
}

#[test]
fn test_extensible_markup_language() {
    let fmt = FileFormat::from_file("fixtures/other/sample.xml").unwrap();
    assert_eq!(fmt, FileFormat::ExtensibleMarkupLanguage);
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

#[test]
fn test_extensible_stylesheet_language_transformations_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.xsl").unwrap();
    assert_eq!(fmt, FileFormat::ExtensibleStylesheetLanguageTransformations);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_extensible_stylesheet_language_transformations_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.xsl").unwrap();
    assert_eq!(fmt, FileFormat::ExtensibleStylesheetLanguageTransformations);
}

#[cfg(feature = "reader-zip")]
#[test]
fn test_flash_cs5_project() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.fla").unwrap();
    assert_eq!(fmt, FileFormat::FlashCs5Project);
}

#[cfg(feature = "reader-cfb")]
#[test]
fn test_flash_project_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.fla").unwrap();
    assert_eq!(fmt, FileFormat::FlashProject);
}

#[cfg(feature = "reader-cfb")]
#[test]
fn test_flash_project_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample3.fla").unwrap();
    assert_eq!(fmt, FileFormat::FlashProject);
}

#[cfg(feature = "reader-cfb")]
#[test]
fn test_flash_project_3() {
    let fmt = FileFormat::from_file("fixtures/other/sample4.fla").unwrap();
    assert_eq!(fmt, FileFormat::FlashProject);
}

#[cfg(feature = "reader-cfb")]
#[test]
fn test_flash_project_4() {
    let fmt = FileFormat::from_file("fixtures/other/sample5.fla").unwrap();
    assert_eq!(fmt, FileFormat::FlashProject);
}

#[test]
fn test_flexible_image_transport_system() {
    let fmt = FileFormat::from_file("fixtures/other/sample.fits").unwrap();
    assert_eq!(fmt, FileFormat::FlexibleImageTransportSystem);
}

#[test]
fn test_gettext_machine_object_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.mo").unwrap();
    assert_eq!(fmt, FileFormat::GettextMachineObject);
}

#[test]
fn test_gettext_machine_object_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.mo").unwrap();
    assert_eq!(fmt, FileFormat::GettextMachineObject);
}

#[test]
fn test_hypertext_markup_language_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.html").unwrap();
    assert_eq!(fmt, FileFormat::HypertextMarkupLanguage);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_hypertext_markup_language_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.html").unwrap();
    assert_eq!(fmt, FileFormat::HypertextMarkupLanguage);
}

#[test]
fn test_icalendar() {
    let fmt = FileFormat::from_file("fixtures/other/sample.ics").unwrap();
    assert_eq!(fmt, FileFormat::Icalendar);
}

#[test]
fn test_icc_profile() {
    let fmt = FileFormat::from_file("fixtures/other/sample.icc").unwrap();
    assert_eq!(fmt, FileFormat::IccProfile);
}

#[test]
fn test_java_keystore_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.jks").unwrap();
    assert_eq!(fmt, FileFormat::JavaKeystore);
}

#[test]
fn test_java_keystore_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.jks").unwrap();
    assert_eq!(fmt, FileFormat::JavaKeystore);
}

#[test]
fn test_json_feed_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.json").unwrap();
    assert_eq!(fmt, FileFormat::JsonFeed);
}

#[test]
fn test_json_feed_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.json").unwrap();
    assert_eq!(fmt, FileFormat::JsonFeed);
}

#[test]
fn test_lua_script() {
    let fmt = FileFormat::from_file("fixtures/other/sample.lua").unwrap();
    assert_eq!(fmt, FileFormat::LuaScript);
}

#[test]
fn test_microsoft_compiled_html_help() {
    let fmt = FileFormat::from_file("fixtures/other/sample.chm").unwrap();
    assert_eq!(fmt, FileFormat::MicrosoftCompiledHtmlHelp);
}

#[cfg(feature = "reader-cfb")]
#[test]
fn test_microsoft_project_plan_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.mpp").unwrap();
    assert_eq!(fmt, FileFormat::MicrosoftProjectPlan);
}

#[cfg(feature = "reader-cfb")]
#[test]
fn test_microsoft_project_plan_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.mpp").unwrap();
    assert_eq!(fmt, FileFormat::MicrosoftProjectPlan);
}

#[test]
fn test_microsoft_visual_studio_solution_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.sln").unwrap();
    assert_eq!(fmt, FileFormat::MicrosoftVisualStudioSolution);
}

#[test]
fn test_microsoft_visual_studio_solution_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.sln").unwrap();
    assert_eq!(fmt, FileFormat::MicrosoftVisualStudioSolution);
}

#[test]
fn test_mpeg4_part14_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.mp4").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg4Part14);
}

#[test]
fn test_mpeg4_part14_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.mp4").unwrap();
    assert_eq!(fmt, FileFormat::Mpeg4Part14);
}

#[test]
fn test_ms_dos_batch_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.bat").unwrap();
    assert_eq!(fmt, FileFormat::MsDosBatch);
}

#[test]
fn test_ms_dos_batch_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.bat").unwrap();
    assert_eq!(fmt, FileFormat::MsDosBatch);
}

#[test]
fn test_musicxml_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.musicxml").unwrap();
    assert_eq!(fmt, FileFormat::Musicxml);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_musicxml_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.musicxml").unwrap();
    assert_eq!(fmt, FileFormat::Musicxml);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_musicxml_3() {
    let fmt = FileFormat::from_file("fixtures/other/sample3.musicxml").unwrap();
    assert_eq!(fmt, FileFormat::Musicxml);
}

#[cfg(feature = "reader-zip")]
#[test]
fn test_musicxml_zip_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.mxl").unwrap();
    assert_eq!(fmt, FileFormat::MusicxmlZip);
}

#[cfg(feature = "reader-zip")]
#[test]
fn test_musicxml_zip_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.mxl").unwrap();
    assert_eq!(fmt, FileFormat::MusicxmlZip);
}

#[test]
fn test_ogg_multiplexed_media() {
    let fmt = FileFormat::from_file("fixtures/other/sample.ogx").unwrap();
    assert_eq!(fmt, FileFormat::OggMultiplexedMedia);
}

#[test]
fn test_pcap_dump_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.pcap").unwrap();
    assert_eq!(fmt, FileFormat::PcapDump);
}

#[test]
fn test_pcap_dump_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.pcap").unwrap();
    assert_eq!(fmt, FileFormat::PcapDump);
}

#[test]
fn test_pcap_dump_3() {
    let fmt = FileFormat::from_file("fixtures/other/sample3.pcap").unwrap();
    assert_eq!(fmt, FileFormat::PcapDump);
}

#[test]
fn test_pcap_dump_4() {
    let fmt = FileFormat::from_file("fixtures/other/sample4.pcap").unwrap();
    assert_eq!(fmt, FileFormat::PcapDump);
}

#[test]
fn test_pcap_next_generation_dump_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.pcapng").unwrap();
    assert_eq!(fmt, FileFormat::PcapNextGenerationDump);
}

#[test]
fn test_pcap_next_generation_dump_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.pcapng").unwrap();
    assert_eq!(fmt, FileFormat::PcapNextGenerationDump);
}

#[test]
fn test_pcap_next_generation_dump_block_type_only() {
    // Text starting with LF CR CR LF is not pcapng without the byte-order magic
    let fmt = FileFormat::from_bytes(b"\n\r\r\n<a/>");
    assert_ne!(fmt, FileFormat::PcapNextGenerationDump);
}

#[test]
fn test_pem_certificate() {
    let fmt = FileFormat::from_file("fixtures/other/sample.crt").unwrap();
    assert_eq!(fmt, FileFormat::PemCertificate);
}

#[test]
fn test_pem_certificate_signing_request_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.csr").unwrap();
    assert_eq!(fmt, FileFormat::PemCertificateSigningRequest);
}

#[test]
fn test_pem_certificate_signing_request_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.csr").unwrap();
    assert_eq!(fmt, FileFormat::PemCertificateSigningRequest);
}

#[test]
fn test_pem_private_key_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.key").unwrap();
    assert_eq!(fmt, FileFormat::PemPrivateKey);
}

#[test]
fn test_pem_private_key_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.key").unwrap();
    assert_eq!(fmt, FileFormat::PemPrivateKey);
}

#[test]
fn test_pem_public_key() {
    let fmt = FileFormat::from_file("fixtures/other/sample.pub").unwrap();
    assert_eq!(fmt, FileFormat::PemPublicKey);
}

#[test]
fn test_perl_script() {
    let fmt = FileFormat::from_file("fixtures/other/sample.pl").unwrap();
    assert_eq!(fmt, FileFormat::PerlScript);
}

#[test]
fn test_personal_storage_table() {
    let fmt = FileFormat::from_file("fixtures/other/sample.pst").unwrap();
    assert_eq!(fmt, FileFormat::PersonalStorageTable);
}

#[test]
fn test_pgp_message() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.asc").unwrap();
    assert_eq!(fmt, FileFormat::PgpMessage);
}

#[test]
fn test_pgp_private_key_block() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.asc").unwrap();
    assert_eq!(fmt, FileFormat::PgpPrivateKeyBlock);
}

#[test]
fn test_pgp_public_key_block() {
    let fmt = FileFormat::from_file("fixtures/other/sample3.asc").unwrap();
    assert_eq!(fmt, FileFormat::PgpPublicKeyBlock);
}

#[test]
fn test_pgp_signature() {
    let fmt = FileFormat::from_file("fixtures/other/sample4.asc").unwrap();
    assert_eq!(fmt, FileFormat::PgpSignature);
}

#[test]
fn test_pgp_signed_message() {
    let fmt = FileFormat::from_file("fixtures/other/sample5.asc").unwrap();
    assert_eq!(fmt, FileFormat::PgpSignedMessage);
}

#[cfg(feature = "reader-txt")]
#[test]
fn test_plain_text() {
    let fmt = FileFormat::from_file("fixtures/other/sample.txt").unwrap();
    assert_eq!(fmt, FileFormat::PlainText);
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
fn test_python_script() {
    let fmt = FileFormat::from_file("fixtures/other/sample.py").unwrap();
    assert_eq!(fmt, FileFormat::PythonScript);
}

#[test]
fn test_really_simple_syndication_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.rss").unwrap();
    assert_eq!(fmt, FileFormat::ReallySimpleSyndication);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_really_simple_syndication_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.rss").unwrap();
    assert_eq!(fmt, FileFormat::ReallySimpleSyndication);
}

#[test]
fn test_realmedia() {
    let fmt = FileFormat::from_file("fixtures/other/sample.rm").unwrap();
    assert_eq!(fmt, FileFormat::Realmedia);
}

#[test]
fn test_ruby_script() {
    let fmt = FileFormat::from_file("fixtures/other/sample.rb").unwrap();
    assert_eq!(fmt, FileFormat::RubyScript);
}

#[test]
fn test_shell_script_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.sh").unwrap();
    assert_eq!(fmt, FileFormat::ShellScript);
}

#[test]
fn test_shell_script_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.sh").unwrap();
    assert_eq!(fmt, FileFormat::ShellScript);
}

#[test]
fn test_simple_object_access_protocol_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.soap").unwrap();
    assert_eq!(fmt, FileFormat::SimpleObjectAccessProtocol);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_simple_object_access_protocol_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.soap").unwrap();
    assert_eq!(fmt, FileFormat::SimpleObjectAccessProtocol);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_simple_object_access_protocol_3() {
    let fmt = FileFormat::from_file("fixtures/other/sample3.soap").unwrap();
    assert_eq!(fmt, FileFormat::SimpleObjectAccessProtocol);
}

#[test]
fn test_small_web_format_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.swf").unwrap();
    assert_eq!(fmt, FileFormat::SmallWebFormat);
}

#[test]
fn test_small_web_format_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.swf").unwrap();
    assert_eq!(fmt, FileFormat::SmallWebFormat);
}

#[test]
fn test_small_web_format_3() {
    let fmt = FileFormat::from_file("fixtures/other/sample3.swf").unwrap();
    assert_eq!(fmt, FileFormat::SmallWebFormat);
}

#[test]
fn test_tiled_map_xml_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.tmx").unwrap();
    assert_eq!(fmt, FileFormat::TiledMapXml);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_tiled_map_xml_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.tmx").unwrap();
    assert_eq!(fmt, FileFormat::TiledMapXml);
}

#[test]
fn test_tiled_tileset_xml_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.tsx").unwrap();
    assert_eq!(fmt, FileFormat::TiledTilesetXml);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_tiled_tileset_xml_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.tsx").unwrap();
    assert_eq!(fmt, FileFormat::TiledTilesetXml);
}

#[test]
fn test_tool_command_language_script() {
    let fmt = FileFormat::from_file("fixtures/other/sample.tcl").unwrap();
    assert_eq!(fmt, FileFormat::ToolCommandLanguageScript);
}

#[test]
fn test_vcalendar() {
    let fmt = FileFormat::from_file("fixtures/other/sample.vcs").unwrap();
    assert_eq!(fmt, FileFormat::Vcalendar);
}

#[test]
fn test_vcard() {
    let fmt = FileFormat::from_file("fixtures/other/sample.vcf").unwrap();
    assert_eq!(fmt, FileFormat::Vcard);
}

#[test]
fn test_webassembly_text() {
    let fmt = FileFormat::from_file("fixtures/other/sample.wat").unwrap();
    assert_eq!(fmt, FileFormat::WebassemblyText);
}

#[test]
fn test_wordperfect_macro() {
    let fmt = FileFormat::from_file("fixtures/other/sample.wpm").unwrap();
    assert_eq!(fmt, FileFormat::WordperfectMacro);
}

#[test]
fn test_xml_localization_interchange_file_format_1() {
    let fmt = FileFormat::from_file("fixtures/other/sample1.xlf").unwrap();
    assert_eq!(fmt, FileFormat::XmlLocalizationInterchangeFileFormat);
}

#[cfg(feature = "reader-xml")]
#[test]
fn test_xml_localization_interchange_file_format_2() {
    let fmt = FileFormat::from_file("fixtures/other/sample2.xlf").unwrap();
    assert_eq!(fmt, FileFormat::XmlLocalizationInterchangeFileFormat);
}
