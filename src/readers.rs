//! Format-specific deep readers for accurate file format identification.
//!
//! When a file's magic-byte signature matches a container format (e.g. ZIP, CFB, EBML), these
//! readers inspect the internal structure of the file to determine the exact format. Each reader is
//! gated behind a corresponding `reader-*` feature flag, and returns nothing when the structure is
//! malformed.

#[allow(unused_imports)]
use crate::{
    FileFormat,
    bytes::{FindBytes, GetNumber, read_number},
    data::{Data, PAGE_SIZE},
    inflate::inflate,
};
#[allow(unused_imports)]
use std::borrow::Cow;

impl FileFormat {
    /// Dispatches to the appropriate format-specific reader based on the initial signature match.
    pub(crate) fn from_fmt_reader(fmt: Self, data: &mut Data<'_>) -> Option<Self> {
        match fmt {
            #[cfg(feature = "reader-asf")]
            Self::AdvancedSystemsFormat => Self::from_asf_reader(data),
            #[cfg(feature = "reader-cfb")]
            Self::CompoundFileBinary => Self::from_cfb_reader(data),
            #[cfg(feature = "reader-dmg")]
            Self::Bzip2
            | Self::Iso9660
            | Self::LempelZivFiniteStateEntropy
            | Self::Xz
            | Self::Zlib => Self::from_dmg_reader(data).or(Some(fmt)),
            #[cfg(feature = "reader-ebml")]
            Self::ExtensibleBinaryMetaLanguage => Self::from_ebml_reader(data),
            #[cfg(feature = "reader-exe")]
            Self::MsDosExecutable => Self::from_exe_reader(data),
            #[cfg(feature = "reader-gzip")]
            Self::Gzip => Self::from_gzip_reader(data),
            #[cfg(feature = "reader-hdf5")]
            Self::HierarchicalDataFormat5 => Self::from_hdf5_reader(data),
            #[cfg(feature = "reader-id3v2")]
            Self::Id3v2 => Self::from_id3v2_reader(data),
            #[cfg(feature = "reader-jpeg")]
            Self::JointPhotographicExpertsGroup => Self::from_jpeg_reader(data),
            #[cfg(feature = "reader-mp4")]
            Self::Mpeg4Part14 => Self::from_mp4_reader(data),
            #[cfg(feature = "reader-pdf")]
            Self::PortableDocumentFormat => Self::from_pdf_reader(data),
            #[cfg(feature = "reader-rm")]
            Self::Realmedia => Self::from_rm_reader(data),
            #[cfg(feature = "reader-sqlite3")]
            Self::Sqlite3 => Self::from_sqlite3_reader(data),
            // The header of the binary form can start with the signature of the text one.
            Self::StereolithographyAscii => Self::from_header(data).or(Some(fmt)),
            #[cfg(feature = "reader-tiff")]
            Self::TagImageFileFormat => Self::from_tiff_reader(data),
            #[cfg(feature = "reader-xml")]
            Self::ExtensibleMarkupLanguage => Some(Self::from_xml_reader(data)),
            #[cfg(feature = "reader-zip")]
            Self::Zip => Self::from_zip_reader(data),
            _ => Some(fmt),
        }
    }

    /// Falls back to generic detection (e.g. plain-text heuristics) when no signature matched.
    pub(crate) fn from_generic_reader(data: &mut Data<'_>) -> Self {
        if let Some(fmt) = Self::from_text_header(data.start()) {
            return fmt;
        }

        #[cfg(feature = "reader-pdf")]
        if let Some(fmt) = Self::from_late_pdf_reader(data) {
            return fmt;
        }

        // Looks for a text before the checks that need other pages than the first one.
        if let Some(fmt) = Self::from_text(data) {
            return fmt;
        }

        if let Some(fmt) = Self::from_header(data) {
            return Self::from_fmt_reader(fmt, data).unwrap_or(fmt);
        }

        if let Some(fmt) = Self::from_far_signature(data) {
            return Self::from_fmt_reader(fmt, data).unwrap_or(fmt);
        }

        #[cfg(feature = "reader-dmg")]
        if let Some(fmt) = Self::from_dmg_reader(data) {
            return fmt;
        }

        #[cfg(feature = "reader-zip")]
        if let Some(fmt) = Self::from_solidworks_reader(data) {
            return fmt;
        }

        Self::default()
    }

    /// Determines the file format from an ASF reader.
    #[cfg(feature = "reader-asf")]
    fn from_asf_reader(data: &mut Data<'_>) -> Option<Self> {
        // Maximum number of descriptors of all the objects that can be processed by the reader.
        const DESCRIPTOR_LIMIT: u16 = 32;

        // Maximum number of objects that can be processed by the reader.
        const OBJECT_LIMIT: u32 = 256;

        // Size of the header of an object: its GUID and its size.
        const OBJECT_HEADER_SIZE: u64 = 24;

        // GUID for extended content description object.
        const EXTENDED_CONTENT_DESCRIPTION_OBJECT: u128 = 0xd2d0a440_e307_11d2_97f0_00a0c95ea850;

        // GUID for stream properties object.
        const STREAM_PROPERTIES_OBJECT: u128 = 0xb7dc0791_a9b7_11cf_8ee6_00c00c205365;

        // GUID for audio media.
        const AUDIO_MEDIA: u128 = 0xf8699e40_5b4d_11cf_a8fd_00805f5c442b;

        // GUID for video media.
        const VIDEO_MEDIA: u128 = 0xbc19efc0_5b4d_11cf_a8fd_00805f5c442b;

        // Name of the descriptor that Windows Media Center adds, in UTF-16.
        const DVR_FILE_VERSION: &[u8] = b"D\0V\0R\0 \0F\0i\0l\0e\0 \0V\0e\0r\0s\0i\0o\0n\0";

        // Goes through the objects of the header, which its number of objects and reserved fields
        // precede.
        let object_count = u32::from_le_bytes(data.chunk_at(24)?);
        let mut offset = 30;
        let mut descriptor_limit = DESCRIPTOR_LIMIT;
        let (mut has_audio, mut has_video) = (false, false);
        for _ in 0..object_count.min(OBJECT_LIMIT) {
            let object = read_guid(data, offset)?;
            let size = u64::from_le_bytes(data.chunk_at(offset + 16)?);
            let content = offset + OBJECT_HEADER_SIZE;
            match object {
                STREAM_PROPERTIES_OBJECT => match read_guid(data, content)? {
                    AUDIO_MEDIA => has_audio = true,
                    VIDEO_MEDIA => has_video = true,
                    _ => {}
                },
                EXTENDED_CONTENT_DESCRIPTION_OBJECT => {
                    // Goes through the descriptors, each of which has a name, then the type, the
                    // size and the bytes of a value.
                    let descriptor_count = u16::from_le_bytes(data.chunk_at(content)?);
                    let descriptor_count = descriptor_count.min(descriptor_limit);
                    descriptor_limit -= descriptor_count;
                    let mut offset = content + 2;
                    for _ in 0..descriptor_count {
                        let name_size = u16::from_le_bytes(data.chunk_at(offset)?);
                        let compared_size = DVR_FILE_VERSION.len().min(name_size.into());
                        if data.read(offset + 2, compared_size)? == DVR_FILE_VERSION {
                            return Some(Self::MicrosoftDigitalVideoRecording);
                        }
                        offset += 4 + u64::from(name_size);
                        let value_size = u16::from_le_bytes(data.chunk_at(offset)?);
                        offset += 2 + u64::from(value_size);
                    }
                }
                _ => {}
            }
            if size < OBJECT_HEADER_SIZE {
                return None;
            }
            offset = offset.checked_add(size)?;
        }

        // Determines the file format based on the identified streams.
        Some(if has_video {
            Self::WindowsMediaVideo
        } else if has_audio {
            Self::WindowsMediaAudio
        } else {
            Self::AdvancedSystemsFormat
        })
    }

    /// Determines the file format from a CFB reader.
    #[cfg(feature = "reader-cfb")]
    fn from_cfb_reader(data: &mut Data<'_>) -> Option<Self> {
        // Determines the size of the sectors from the major version.
        let major_version = u16::from_le_bytes(data.chunk_at(26)?);
        let sector_size = if major_version == 0x0003 { 512 } else { 4096 };

        // Reads the class identifier (CLSID) of the root entry, which starts the directory.
        let directory_location = u32::from_le_bytes(data.chunk_at(48)?);
        let root = u64::from(sector_size) * (1 + u64::from(directory_location));
        Some(match read_guid(data, root + 80)? {
            0xe60f81e1_49b3_11d0_93c3_7e0706000000 => Self::AutodeskInventorAssembly,
            0xbbf9fdf1_52dc_11d0_8c04_0800090be8ec => Self::AutodeskInventorDrawing,
            0x4d29b490_49b2_11d0_93c3_7e0706000000 => Self::AutodeskInventorPart,
            0x76283a80_50dd_11d3_a7e3_00c04f79d7bc => Self::AutodeskInventorPresentation,
            0x402efe62_1999_101b_99ae_04021c007002 => Self::CorelPresentations7,
            0x56616700_c154_11ce_8553_00aa00a1f95b => Self::Flashpix,
            0x08fcfece_b230_461b_9f84_d72f31db07ae => Self::FlashDocument,
            0x597caa70_72aa_11cf_831e_524153480000 => Self::FlashDocument,
            0xb4f235fe_dca6_4803_b7b2_c25a453c836b => Self::FlashDocument,
            0x00020810_0000_0000_c000_000000000046 => Self::MicrosoftExcelSpreadsheet,
            0x00020820_0000_0000_c000_000000000046 => Self::MicrosoftExcelSpreadsheet,
            0x00044851_0000_0000_c000_000000000046 => Self::MicrosoftPowerpointPresentation,
            0x64818d10_4f9b_11cf_86ea_00aa00b929e8 => Self::MicrosoftPowerpointPresentation,
            0xea7bae70_fb3b_11cd_a903_00aa00510ea3 => Self::MicrosoftPowerpointPresentation,
            0x72fd3320_9a05_11cf_85a4_00a0c904de5f => Self::MicrosoftProjectPlan,
            0x74b78f3a_c8c8_11d1_be11_00c04fb6faf1 => Self::MicrosoftProjectPlan,
            0x00021200_0000_0000_00c0_000000000046 => Self::MicrosoftPublisherDocument,
            0x00021201_0000_0000_00c0_000000000046 => Self::MicrosoftPublisherDocument,
            0x000c1084_0000_0000_c000_000000000046 => Self::WindowsInstallerPackage,
            0x00021a12_0000_0000_c000_000000000046 => Self::MicrosoftVisioDrawing,
            0x00021a13_0000_0000_c000_000000000046 => Self::MicrosoftVisioDrawing,
            0x00021a14_0000_0000_c000_000000000046 => Self::MicrosoftVisioDrawing,
            0x00020900_0000_0000_c000_000000000046 => Self::MicrosoftWordDocument,
            0x00020906_0000_0000_c000_000000000046 => Self::MicrosoftWordDocument,
            0x00021303_0000_0000_c000_000000000046 => Self::MicrosoftWorksDatabase,
            0x28cddbc3_0ae2_11ce_a29a_00aa004a1a72 => Self::MicrosoftWorksDatabase,
            0x00021302_0000_0000_c000_000000000046 => Self::MicrosoftWorksWordProcessor,
            0x0ea45ab2_9e0a_11d1_a407_00c04fb932ba => Self::MicrosoftWorksWordProcessor,
            0x28cddbc2_0ae2_11ce_a29a_00aa004a1a72 => Self::MicrosoftWorksWordProcessor,
            0x00020d0b_0000_0000_c000_000000000046 => Self::OutlookItem,
            0x83a33d36_27c5_11ce_bfd4_00400513bb57 => Self::SolidworksAssembly,
            0x83a33d34_27c5_11ce_bfd4_00400513bb57 => Self::SolidworksDrawing,
            0x83a33d30_27c5_11ce_bfd4_00400513bb57 => Self::SolidworksPart,
            0x0002b400_0000_0000_c000_000000000046 => Self::QuattroProSpreadsheet,
            0xeb626f5c_12a9_4f24_a0fc_01b5c2534c35 => Self::QuattroProSpreadsheet,
            0x3f543fa0_b6a6_101b_9961_04021c007002 => Self::Starcalc,
            0x6361d441_4235_11d0_89cb_008029e4b0b1 => Self::Starcalc,
            0xc6a5b861_85d6_11d1_89cb_008029e4b0b1 => Self::Starcalc,
            0x02b3b7e0_4225_11d0_89ca_008029e4b0b1 => Self::Starchart,
            0xbf884321_85dd_11d1_89d0_008029e4b0b1 => Self::Starchart,
            0xfb9c99e0_2c6d_101c_8e2c_00001b4cc711 => Self::Starchart,
            0x2e8905a0_85bd_11d1_89d0_008029e4b0b1 => Self::Stardraw,
            0xaf10aae0_b36d_101b_9961_04021c007002 => Self::Stardraw,
            0x012d3cc0_4216_11d0_89cb_008029e4b0b1 => Self::Starimpress,
            0x565c7221_85bc_11d1_89d0_008029e4b0b1 => Self::Starimpress,
            0x02b3b7e1_4225_11d0_89ca_008029e4b0b1 => Self::Starmath,
            0xd4590460_35fd_101c_b12a_04021c007002 => Self::Starmath,
            0xffb5e640_85de_11d1_89d0_008029e4b0b1 => Self::Starmath,
            0x8b04e9b0_420e_11d0_a45e_00a0249d57b1 => Self::Starwriter,
            0xc20cf9d1_85ae_11d1_aab4_006097da561a => Self::Starwriter,
            0xdc5c7e40_b35c_101b_9961_04021c007002 => Self::Starwriter,
            0x1cdd8c7b_81c0_45a0_9fed_04143144cc1e => Self::ThreeDsMax,
            0x519873ff_2dad_0220_1937_0000929679cd => Self::WordperfectDocument,
            0x402efe60_1999_101b_99ae_04021c007002 => Self::WordperfectGraphics,
            _ => {
                // Checks the names of the entries that the root holds, since some programs do not
                // write a CLSID.
                let names = read_cfb_root_names(data, sector_size, directory_location)?;
                let holds = |name| names.iter().any(|other| other == name);
                if holds("FileHeader") && holds("DocInfo") {
                    Self::HangulWordProcessor
                } else if holds("Dgn~H") {
                    Self::MicrostationDesign
                } else if holds("MatOST") {
                    Self::MicrosoftWorksWordProcessor
                } else if holds("WksSSWorkBook") {
                    Self::MicrosoftWorks6Spreadsheet
                } else if holds("WordDocument") {
                    Self::MicrosoftWordDocument
                } else if holds("PowerPoint Document") || holds("PP40") {
                    Self::MicrosoftPowerpointPresentation
                } else if holds("Quill") {
                    Self::MicrosoftPublisherDocument
                } else if holds("VisioDocument") {
                    Self::MicrosoftVisioDrawing
                } else if holds("Workbook") || holds("Book") {
                    Self::MicrosoftExcelSpreadsheet
                } else if holds("__properties_version1.0") {
                    Self::OutlookItem
                } else if holds("Contents")
                    && names
                        .iter()
                        .any(|name| name.starts_with("P ") || name.starts_with("Page "))
                {
                    Self::FlashDocument
                } else {
                    Self::CompoundFileBinary
                }
            }
        })
    }

    /// Determines the file format from a DMG reader.
    #[cfg(feature = "reader-dmg")]
    fn from_dmg_reader(data: &mut Data<'_>) -> Option<Self> {
        // Signature of the trailer, followed by its version and its size.
        const TRAILER_SIGNATURE: &[u8] = b"koly\0\0\0\x04\0\0\x02\0";

        // Signature of the first version of encrypted images.
        const ENCRYPTED_SIGNATURE: &[u8] = b"cdsaencr";

        // Size of the trailer.
        const TRAILER_SIZE: usize = 512;

        // Checks the signatures in the trailer, since the beginning of the file is the one of its
        // content, which can be compressed in several ways.
        let trailer = data.end(TRAILER_SIZE)?;
        (trailer.starts_with(TRAILER_SIGNATURE) || trailer.ends_with(ENCRYPTED_SIGNATURE))
            .then_some(Self::AppleDiskImage)
    }

    /// Determines the file format from an EBML reader.
    #[cfg(feature = "reader-ebml")]
    fn from_ebml_reader(data: &mut Data<'_>) -> Option<Self> {
        // Maximum number of EBML elements that can be processed by the reader.
        const ELEMENT_LIMIT: usize = 256;

        // Maximum size of a DocType that can be processed by the reader.
        const DOC_TYPE_LIMIT: u64 = 8;

        // Identifiers of the elements.
        const CLUSTER_ELEMENT: u64 = 0x1F43B675;
        const CODEC_ID_ELEMENT: u64 = 0x86;
        const DOC_TYPE_ELEMENT: u64 = 0x4282;
        const EBML_ELEMENT: u64 = 0x1A45DFA3;
        const SEGMENT_ELEMENT: u64 = 0x18538067;
        const STEREO_MODE_ELEMENT: u64 = 0x53B8;
        const TRACKS_ELEMENT: u64 = 0x1654AE6B;
        const TRACK_ENTRY_ELEMENT: u64 = 0xAE;
        const VIDEO_ELEMENT: u64 = 0xE0;

        // Goes through the elements, and through the ones that they hold.
        let mut offset = 0;
        let mut track_end = 0;
        let (mut has_audio, mut has_video, mut has_subtitle) = (false, false, false);
        for _ in 0..ELEMENT_LIMIT {
            // Stops at the end of the data, or of the first video track, which can be stereoscopic.
            if data.read_up_to(offset, 1).is_empty() || has_video && offset >= track_end {
                break;
            }

            // Reads the identifier of the element and the size of its content.
            let (id, id_size) = read_ebml_number(data, offset, 4)?;
            let (size, size_size) = read_ebml_number(data, offset + id_size, 8)?;
            let size = size & !(1 << (7 * size_size));
            offset += id_size + size_size;

            // Checks the element.
            match id {
                EBML_ELEMENT | SEGMENT_ELEMENT | TRACKS_ELEMENT | VIDEO_ELEMENT => continue,
                TRACK_ENTRY_ELEMENT => {
                    track_end = offset.saturating_add(size);
                    continue;
                }
                CLUSTER_ELEMENT => break,
                DOC_TYPE_ELEMENT => {
                    let doc_type = data.read(offset, size.min(DOC_TYPE_LIMIT) as usize)?;
                    if doc_type.starts_with(b"webm") {
                        return Some(Self::Webm);
                    } else if !doc_type.starts_with(b"matroska") {
                        return Some(Self::ExtensibleBinaryMetaLanguage);
                    }
                }
                CODEC_ID_ELEMENT => match data.read_up_to(offset, size.min(2) as usize) {
                    b"A_" => has_audio = true,
                    b"S_" => has_subtitle = true,
                    b"V_" => has_video = true,
                    _ => {}
                },
                STEREO_MODE_ELEMENT if data.chunk_at(offset)? != [0] => {
                    return Some(Self::Matroska3dVideo);
                }
                _ => {}
            }
            offset = offset.checked_add(size)?;
        }

        // Determines the file format based on the identified tracks.
        Some(if has_video {
            Self::MatroskaVideo
        } else if has_audio {
            Self::MatroskaAudio
        } else if has_subtitle {
            Self::MatroskaSubtitles
        } else {
            Self::ExtensibleBinaryMetaLanguage
        })
    }

    /// Determines the file format from an EXE reader.
    #[cfg(feature = "reader-exe")]
    fn from_exe_reader(data: &mut Data<'_>) -> Option<Self> {
        // Flag of the characteristics of a dynamic-link library.
        const DLL_CHARACTERISTIC: u16 = 0x2000;

        // Checks the signature of the extended header, after its address.
        let offset = u32::from_le_bytes(data.chunk_at(60)?).into();
        Some(match data.chunk_at(offset) {
            Some([b'P', b'E', 0, 0]) => {
                let characteristics = u16::from_le_bytes(data.chunk_at(offset + 22)?);
                if characteristics & DLL_CHARACTERISTIC != 0 {
                    Self::DynamicLinkLibrary
                } else {
                    Self::PortableExecutable
                }
            }
            Some([b'L', b'E' | b'X', ..]) => Self::LinearExecutable,
            Some([b'N', b'E', ..]) if holds_only_fonts(data, offset) => Self::WindowsFont,
            Some([b'N', b'E', ..]) => Self::NewExecutable,
            // A text can start with the two letters of the signature.
            _ => return None,
        })
    }

    /// Determines the file format from a gzip reader.
    #[cfg(feature = "reader-gzip")]
    fn from_gzip_reader(data: &mut Data<'_>) -> Option<Self> {
        // Size of the content that leaves out most of the files.
        const START_SIZE: usize = 16;

        // Maximum size of the content that is decompressed.
        const CONTENT_LIMIT: usize = 8192;

        // Skips the header, whose fields depend on its flags: extra data, whose size comes first,
        // then a name and a comment that a null byte ends, then a checksum.
        let start = data.start();
        let flags = *start.get(3)?;
        let mut data = start.get(10..)?;
        if flags & 0x04 != 0 {
            data = data.get(2 + usize::from(data.u16_le_at(0)?)..)?;
        }
        for flag in [0x08, 0x10] {
            if flags & flag != 0 {
                data = &data[data.iter().position(|&byte| byte == 0)? + 1..];
            }
        }
        if flags & 0x02 != 0 {
            data = data.get(2..)?;
        }

        // Determines the file format of the content, among the ones that are often compressed.
        let start = inflate(data, START_SIZE);
        Some(if start.starts_with(b"BLENDER") {
            Self::Blender
        } else if !start.contains(&b'<') {
            Self::Gzip
        } else {
            match Self::from_xml(&inflate(data, CONTENT_LIMIT)) {
                Self::Gnumeric => Self::Gnumeric,
                Self::ScalableVectorGraphics => Self::ScalableVectorGraphicsGzip,
                _ => Self::Gzip,
            }
        })
    }

    /// Determines the file format from an HDF5 reader.
    #[cfg(feature = "reader-hdf5")]
    fn from_hdf5_reader(data: &mut Data<'_>) -> Option<Self> {
        // Signature of the superblock, which other data can precede.
        const SIGNATURE: &[u8] = b"\x89HDF\r\n\x1A\n";

        // Name of the group that a Bathymetric Attributed Grid holds.
        const BAG_GROUP: &[u8] = b"BAG_root";

        // Signature of an object header, followed by its version.
        const OBJECT_SIGNATURE: &[u8] = b"OHDR\x02";

        // Flags of an object that tracks and indexes the order in which its attributes are created.
        const CREATION_ORDER_FLAGS: u8 = 0x0C;

        // Searches for the name of the group, which comes first.
        let start = data.start();
        if start[..start.len().min(1024)].holds(BAG_GROUP) {
            return Some(Self::BathymetricAttributedGrid);
        }

        // Finds the address of the header of the root group, which depends on the version.
        let superblock = start.find(SIGNATURE)?;
        let address = match start.get(superblock + 8)? {
            0 => start.u64_le_at(superblock + 64),
            1 => start.u64_le_at(superblock + 68),
            _ => start.u64_le_at(superblock + 36),
        };

        // Checks the flags of the root group, which only the library of NetCDF sets.
        let offset = address?.checked_add(superblock as u64)?;
        let header = data.read(offset, OBJECT_SIGNATURE.len() + 1)?;
        Some(match header.strip_prefix(OBJECT_SIGNATURE) {
            Some([flags]) if flags & CREATION_ORDER_FLAGS == CREATION_ORDER_FLAGS => {
                Self::NetworkCommonDataForm
            }
            _ => Self::HierarchicalDataFormat5,
        })
    }

    /// Determines the file format from an ID3v2 reader.
    #[cfg(feature = "reader-id3v2")]
    fn from_id3v2_reader(data: &mut Data<'_>) -> Option<Self> {
        // Maximum number of bytes after the tags that can be processed by the reader.
        const DATA_LIMIT: usize = 64;

        // Maximum number of tags that can be processed by the reader.
        const TAG_LIMIT: usize = 64;

        // Size of the header of a tag, and of the footer that can end it.
        const HEADER_SIZE: u64 = 10;

        // Goes through the tags.
        let mut offset = 0;
        for _ in 0..TAG_LIMIT {
            let [b'I', b'D', b'3', _, _, flags, size @ ..] = data.chunk_at::<10>(offset)? else {
                break;
            };

            // Skips the tag, whose size includes the extended header but not the footer. Each byte
            // of the size gives 7 bits.
            let add = |size, byte| size << 7 | u64::from(byte & 0x7F);
            offset += HEADER_SIZE + size.into_iter().fold(0, add);
            if flags & 0x10 != 0 {
                offset += HEADER_SIZE;
            }
        }

        // Determines the file format of the data that follow the tags, as long as they are audio
        // ones.
        Self::from_signature(data.read_up_to(offset, DATA_LIMIT))
            .filter(|fmt| fmt.kind() == crate::Kind::Audio)
    }

    /// Determines the file format from a JPEG reader.
    #[cfg(feature = "reader-jpeg")]
    fn from_jpeg_reader(data: &mut Data<'_>) -> Option<Self> {
        // Maximum number of segments that can be processed by the reader.
        const SEGMENT_LIMIT: usize = 64;

        // Browses the segments that precede the compressed image.
        let mut offset = 2;
        for _ in 0..SEGMENT_LIMIT {
            let [_, marker, size @ ..] = data.chunk_at::<4>(offset)?;
            let size = u16::from_be_bytes(size);
            match marker {
                // The first byte can be repeated before the marker.
                0xFF => {
                    offset += 1;
                    continue;
                }
                0xF7 => return Some(Self::JpegLs),
                0xC0..=0xC3 | 0xC5..=0xC7 | 0xC9..=0xCB | 0xCD..=0xCF | 0xD9 | 0xDA => break,
                0xE2 => {
                    // The list of the images is at the beginning of the segment.
                    let size = usize::from(size).saturating_sub(2).min(PAGE_SIZE);
                    if is_multi_picture_segment(data.read_up_to(offset + 4, size)) == Some(true) {
                        return Some(Self::MultiPictureFormat);
                    }
                }
                _ => {}
            }
            offset += 2 + u64::from(size);
        }
        Some(Self::JointPhotographicExpertsGroup)
    }

    /// Determines the file format from an MP4 reader.
    #[cfg(feature = "reader-mp4")]
    fn from_mp4_reader(data: &mut Data<'_>) -> Option<Self> {
        // Maximum number of boxes that can be processed by the reader.
        const BOX_LIMIT: usize = 256;

        // Goes through the boxes, and through the ones that hold the tracks. A video track is
        // enough to tell the format.
        let mut offset = 0;
        let (mut has_audio, mut has_subtitle) = (false, false);
        for _ in 0..BOX_LIMIT {
            let Some([size_1, size_2, size_3, size_4, kind @ ..]) = data.chunk_at::<8>(offset)
            else {
                break;
            };

            // The size follows the type when it is too large, and is null when the box is the last
            // one.
            let size = u32::from_be_bytes([size_1, size_2, size_3, size_4]);
            let (size, header_size) = match size {
                0 => (u64::MAX, 8),
                1 => (u64::from_be_bytes(data.chunk_at(offset + 8)?), 16),
                size => (size.into(), 8),
            };
            match &kind {
                b"mdia" | b"moov" | b"trak" => {
                    offset += header_size;
                    continue;
                }
                // The type of the track follows the version, the flags and a reserved field.
                b"hdlr" if size >= 20 => match &data.chunk_at(offset + header_size + 8)? {
                    b"vide" => return Some(Self::Mpeg4Part14Video),
                    b"soun" => has_audio = true,
                    b"sbtl" | b"subt" | b"text" => has_subtitle = true,
                    _ => {}
                },
                _ => {}
            }
            match offset.checked_add(size) {
                Some(next) if size >= header_size => offset = next,
                _ => break,
            }
        }

        // Determines the file format based on the identified tracks.
        Some(if has_audio {
            Self::Mpeg4Part14Audio
        } else if has_subtitle {
            Self::Mpeg4Part14Subtitles
        } else {
            Self::Mpeg4Part14
        })
    }

    /// Determines the file format from a PDF reader whose header does not start the data.
    #[cfg(feature = "reader-pdf")]
    fn from_late_pdf_reader(data: &mut Data<'_>) -> Option<Self> {
        // Signature of the header, which the version follows.
        const HEADER_SIGNATURE: &[u8] = b"%PDF-";

        // Marker of the end of the file.
        const EOF_MARKER: &[u8] = b"%%EOF";

        // Size of the parts of the file where Adobe Acrobat accepts the header and the marker.
        const SEARCH_LIMIT: usize = 1024;

        // Searches for the header, whose first byte is enough to leave out most data.
        let start = data.start();
        let start = &start[..start.len().min(SEARCH_LIMIT)];
        if !start.contains(&HEADER_SIGNATURE[0]) {
            return None;
        }
        let version = start.find(HEADER_SIGNATURE)? + HEADER_SIGNATURE.len();
        let [b'0'..=b'9', b'.', b'0'..=b'9', ..] = &start[version..] else {
            return None;
        };

        // Searches for the marker, since a text can hold the header.
        let size = data.len().min(SEARCH_LIMIT as u64) as usize;
        if !data.end(size)?.holds(EOF_MARKER) {
            return None;
        }
        Self::from_pdf_reader(data)
    }

    /// Determines the file format from a PDF reader.
    #[cfg(feature = "reader-pdf")]
    fn from_pdf_reader(data: &mut Data<'_>) -> Option<Self> {
        // Maximum number of bytes that can be processed by the reader (32 MB).
        const READ_LIMIT: u64 = 33_554_432;

        // Name of the program, which its files give at the beginning, in their metadata.
        const ILLUSTRATOR_NAME: &[u8] = b"Illustrator";

        // Marker of the private data that the program needs to edit a document.
        const PRIVATE_DATA_MARKER: &[u8] = b"AIPrivateData";

        // Searches for the marker, by pages that overlap.
        if data.start().holds(ILLUSTRATOR_NAME) {
            let mut offset = 0;
            while offset < READ_LIMIT {
                let page = data.read_up_to(offset, PAGE_SIZE);
                if page.holds(PRIVATE_DATA_MARKER) {
                    return Some(Self::AdobeIllustratorArtwork);
                } else if page.len() < PAGE_SIZE {
                    break;
                }
                offset += (PAGE_SIZE - PRIVATE_DATA_MARKER.len() + 1) as u64;
            }
        }
        Some(Self::PortableDocumentFormat)
    }

    /// Determines the file format from an RM reader.
    #[cfg(feature = "reader-rm")]
    fn from_rm_reader(data: &mut Data<'_>) -> Option<Self> {
        // Maximum number of chunks that can be processed by the reader.
        const CHUNK_LIMIT: u32 = 64;

        // Size of the header of a chunk.
        const CHUNK_HEADER_SIZE: u32 = 8;

        // Goes through the chunks, whose number includes the first one.
        let chunk_count = u32::from_be_bytes(data.chunk_at(14)?).saturating_sub(1);
        let mut offset = 18;
        let (mut has_audio, mut has_video) = (false, false);
        for _ in 0..chunk_count.min(CHUNK_LIMIT) {
            let size = u32::from_be_bytes(data.chunk_at(offset + 4)?);
            if data.chunk_at(offset)? == *b"MDPR" {
                // Skips the properties of the stream, then its name, whose size comes first, to
                // read the beginning of its media type.
                let name = offset + 40;
                let [name_size] = data.chunk_at(name)?;
                let media_type = name + 1 + u64::from(name_size);
                let [media_type_size] = data.chunk_at(media_type)?;
                match data.read(media_type + 1, media_type_size.min(6).into())? {
                    b"audio/" => has_audio = true,
                    b"video/" => has_video = true,
                    _ => {}
                }
            }
            if size < CHUNK_HEADER_SIZE {
                return None;
            }
            offset += u64::from(size);
        }

        // Determines the file format based on the identified streams.
        Some(if has_video {
            Self::Realvideo
        } else if has_audio {
            Self::Realaudio
        } else {
            Self::Realmedia
        })
    }

    /// Determines the file format from a SolidWorks reader.
    ///
    /// Since the 2015 version, the files are ZIP archives in disguise: they start with a header,
    /// their signatures depend on a key, and their filenames are encoded.
    #[cfg(feature = "reader-zip")]
    fn from_solidworks_reader(data: &mut Data<'_>) -> Option<Self> {
        // Maximum size of the central directory that can be processed by the reader (1 MB).
        const DIRECTORY_LIMIT: u64 = 1 << 20;

        // Maximum size of the end of the file where the EOCD record is searched, since random data
        // follow it.
        const EOCD_SEARCH_LIMIT: u64 = 2048;

        // Size of the end of central directory (EOCD) record.
        const EOCD_SIZE: usize = 22;

        // Maximum size of a filename that can be processed by the reader.
        const FILENAME_LIMIT: usize = 64;

        // Marker that follows the key.
        const MARKER: &[u8] = b"\0\0\0\x04";

        // Offset of the ZIP archive.
        const ZIP_OFFSET: u64 = 8;

        // Checks the marker.
        if data.start().get(4..8)? != MARKER {
            return None;
        }

        // Searches for the EOCD record at the end of the file, the only one whose fields lead to
        // its own offset.
        let len = data.len();
        let size = len.min(EOCD_SEARCH_LIMIT);
        let (entry_count, directory_size, directory_offset) = data
            .end(size as usize)?
            .windows(EOCD_SIZE)
            .enumerate()
            .rev()
            .find_map(|(index, record)| {
                let disk_numbers = record.u32_le_at(4)?;
                let disk_entry_count = record.u16_le_at(8)?;
                let entry_count = record.u16_le_at(10)?;
                let directory_size = u64::from(record.u32_le_at(12)?);
                let directory_offset = ZIP_OFFSET + u64::from(record.u32_le_at(16)?);
                (disk_numbers == 0
                    && entry_count != 0
                    && entry_count == disk_entry_count
                    && directory_offset + directory_size == len - size + index as u64)
                    .then_some((entry_count, directory_size, directory_offset))
            })?;

        // Browses the headers of the central directory.
        let directory_end = directory_offset + directory_size.min(DIRECTORY_LIMIT);
        let mut offset = directory_offset;
        let mut has_definition = false;
        for _ in 0..entry_count {
            if offset >= directory_end {
                break;
            }
            let Some((entry, encoded)) = ZipEntry::read(data, offset) else {
                break;
            };
            offset += entry.size();

            // Checks the filename, whose bytes have their halves swapped.
            let mut filename = [0; FILENAME_LIMIT];
            for (byte, encoded) in filename.iter_mut().zip(encoded) {
                *byte = encoded.rotate_left(4);
            }
            match &filename[..encoded.len().min(FILENAME_LIMIT)] {
                b"Contents/Definition" => has_definition = true,
                b"DWG/DWG_HEADER" | b"SheetPreviews/SheetNames" => {
                    return Some(Self::SolidworksDrawing);
                }
                b"swXmlContents/COMPINSTANCETREE" => return Some(Self::SolidworksAssembly),
                filename
                    if filename.starts_with(b"Contents/Config-")
                        && filename.ends_with(b"-MatesList") =>
                {
                    return Some(Self::SolidworksAssembly);
                }
                _ => {}
            }
        }

        // Checks for the definition that every document has, since a part has nothing of its own.
        has_definition.then_some(Self::SolidworksPart)
    }

    /// Determines the file format from an SQLite 3 reader.
    #[cfg(feature = "reader-sqlite3")]
    fn from_sqlite3_reader(data: &mut Data<'_>) -> Option<Self> {
        // Marker for the Sketch file format, and size of the beginning of the file that holds it.
        const SKETCH_MARKER: &[u8] = b"com.bohemiancoding.sketch3";
        const SKETCH_MARKER_LIMIT: usize = 10 * PAGE_SIZE;

        // Size of the header of the database, at the beginning of its first page.
        const HEADER_SIZE: usize = 100;

        // Maximum number of pages of the schema that can be processed by the reader.
        const PAGE_LIMIT: usize = 8;

        // Maximum number of cells of a page that can be processed by the reader.
        const CELL_LIMIT: usize = 2048;

        // Reads the size of the pages, where 1 stands for the only size that needs more bits.
        let page_size = match u16::from_be_bytes(data.chunk_at(16)?) {
            1 => 65_536,
            size => usize::from(size),
        };

        // Goes through the tree of the schema, whose root is the first page, looking for the tables
        // or the views that some file formats require.
        let mut page_numbers = vec![1];
        let (mut has_metadata, mut has_payload, mut has_tiles) = (false, false, false);
        for _ in 0..PAGE_LIMIT {
            let Some(page_number) = page_numbers.pop() else {
                break;
            };
            let page_offset = u64::from(page_number).saturating_sub(1) * page_size as u64;
            let page = if page_size <= PAGE_SIZE {
                Cow::Borrowed(data.read_up_to(page_offset, page_size))
            } else {
                data.read_large(page_offset, page_size)
            };

            // Reads the header of the page, which its last child ends in an interior page.
            let start = if page_number == 1 { HEADER_SIZE } else { 0 };
            let is_interior = page.get(start) == Some(&0x05);
            let cell_count = page.u16_be_at(start + 3).unwrap_or_default();
            let offsets = start + if is_interior { 12 } else { 8 };
            if is_interior {
                page_numbers.extend(page.u32_be_at(start + 8));
            }

            // Reads the cells, which give the other children or the objects of the schema.
            for index in 0..usize::from(cell_count).min(CELL_LIMIT) {
                let cell = page
                    .u16_be_at(offsets + index * 2)
                    .and_then(|offset| page.get(usize::from(offset)..))
                    .unwrap_or_default();
                if is_interior {
                    page_numbers.extend(cell.u32_be_at(0));
                } else {
                    let name = read_sqlite3_object_name(cell).unwrap_or_default();
                    has_metadata |= *name == *b"metadata";
                    has_payload |= *name == *b"payload";
                    has_tiles |= *name == *b"tiles";
                }
            }
            if has_metadata && has_tiles {
                return Some(Self::Mbtiles);
            }
        }

        // Searches for the marker of Sketch in the first pages, if its tables are there.
        Some(
            if has_metadata
                && has_payload
                && data.read_large(0, SKETCH_MARKER_LIMIT).holds(SKETCH_MARKER)
            {
                Self::Sketch
            } else {
                Self::Sqlite3
            },
        )
    }

    /// Determines the file format from a TIFF reader.
    #[cfg(feature = "reader-tiff")]
    fn from_tiff_reader(data: &mut Data<'_>) -> Option<Self> {
        // Maximum number of directories that can be processed by the reader.
        const DIRECTORY_LIMIT: usize = 16;

        // Maximum number of entries of all the directories that can be processed by the reader.
        const ENTRY_LIMIT: u64 = 200;

        // Maximum size of an entry.
        const ENTRY_SIZE_LIMIT: usize = 20;

        // Maximum number of characters or numbers of a value that can be processed by the reader.
        const VALUE_LIMIT: usize = 16;

        // Tag for the kind of image, and value for a reduced one.
        const NEW_SUBFILE_TYPE_TAG: u64 = 0x00FE;
        const REDUCED_IMAGE: u64 = 1;

        // Tag for the compression, and value for the first version of JPEG in TIFF.
        const COMPRESSION_TAG: u64 = 0x0103;
        const OLD_JPEG_COMPRESSION: u64 = 6;

        // Tag for the photometric interpretation, and values for the data of a sensor.
        const PHOTOMETRIC_INTERPRETATION_TAG: u64 = 0x0106;
        const SENSOR_INTERPRETATIONS: [u64; 2] = [32803, 34892];

        // Tag for the maker of the camera.
        const MAKE_TAG: u64 = 0x010F;

        // Tag for the offsets of other directories.
        const SUB_DIRECTORIES_TAG: u64 = 0x014A;

        // Tags of the files of Hasselblad, of Kodak and of Leaf.
        const HASSELBLAD_TAGS: [u64; 3] = [0xB4C2, 0xB4C3, 0xB4C7];
        const KODAK_TAG: u64 = 0xFE00;
        const LEAF_TAG: u64 = 0x8606;

        // Tag for the pattern of the colors on a sensor.
        const CFA_PATTERN_TAG: u64 = 0x828E;

        // Tag for the version of Digital Negative.
        const DNG_VERSION_TAG: u64 = 0xC612;

        // Reads numbers in the byte order of the file.
        let is_big_endian = data.start().starts_with(b"MM");
        let number = |bytes: &[u8]| read_number(bytes, is_big_endian);

        // Determines the sizes of the numbers, which are larger in BigTIFF.
        let is_big = number(data.read(2, 2)?) == 43;
        let (count_size, offset_size) = if is_big { (8, 8) } else { (2, 4) };
        let entry_size = 4 + 2 * offset_size;

        // Browses the first directory, then the ones that it holds. Some offsets are the ones of
        // the data of the sensor instead.
        let mut offsets = vec![number(data.read(offset_size as u64, offset_size)?)];
        let mut entry_limit = ENTRY_LIMIT;
        let mut make = [0; VALUE_LIMIT];
        let mut fmt = Self::TagImageFileFormat;
        let (mut is_reduced, mut is_old_jpeg) = (false, false);
        let (mut has_sensor, mut has_first_sensor) = (false, false);
        for index in 0..DIRECTORY_LIMIT {
            let Some(&offset) = offsets.get(index) else {
                break;
            };
            let entry_count = data.read(offset, count_size).map_or(0, number);
            let entry_count = entry_count.min(entry_limit);
            entry_limit -= entry_count;
            for entry_index in 0..entry_count {
                let mut entry = [0; ENTRY_SIZE_LIMIT];
                let entry = &mut entry[..entry_size];
                let position = count_size as u64 + entry_index * entry_size as u64;
                let Some(bytes) = data.read(offset.checked_add(position)?, entry_size) else {
                    break;
                };
                entry.copy_from_slice(bytes);

                // Finds the value, which is at an offset when the entry is too small for it.
                let value_size = match number(&entry[2..4]) {
                    3 => 2,
                    4 | 13 => 4,
                    16 | 18 => 8,
                    _ => 1,
                };
                let count = number(&entry[4..4 + offset_size]).min(VALUE_LIMIT as u64) as usize;
                let tag = number(&entry[..2]);
                let value = &entry[4 + offset_size..];
                let value = match (value.get(..count * value_size), tag) {
                    (Some(value), _) => value,
                    (
                        None,
                        COMPRESSION_TAG
                        | MAKE_TAG
                        | NEW_SUBFILE_TYPE_TAG
                        | PHOTOMETRIC_INTERPRETATION_TAG
                        | SUB_DIRECTORIES_TAG,
                    ) => data.read_up_to(number(value), count * value_size),
                    _ => &[],
                };

                // Checks the tag.
                match tag {
                    DNG_VERSION_TAG if index == 0 => return Some(Self::DigitalNegative),
                    NEW_SUBFILE_TYPE_TAG if index == 0 => {
                        is_reduced = number(value) == REDUCED_IMAGE;
                    }
                    COMPRESSION_TAG if index == 0 => {
                        is_old_jpeg = number(value) == OLD_JPEG_COMPRESSION;
                    }
                    MAKE_TAG if index == 0 && value_size == 1 => {
                        make[..value.len()].copy_from_slice(value);
                    }
                    KODAK_TAG if index == 0 => fmt = Self::KodakDigitalCamera,
                    LEAF_TAG if index == 0 => fmt = Self::LeafMosaic,
                    tag if index == 0 && HASSELBLAD_TAGS.contains(&tag) => {
                        fmt = Self::FlexibleFileFormat;
                    }
                    PHOTOMETRIC_INTERPRETATION_TAG => {
                        has_sensor |= SENSOR_INTERPRETATIONS.contains(&number(value));
                    }
                    CFA_PATTERN_TAG => has_sensor = true,
                    SUB_DIRECTORIES_TAG if value_size > 1 => {
                        offsets.extend(value.chunks_exact(value_size).map(number));
                    }
                    _ => {}
                }
            }
            if index == 0 {
                has_first_sensor = has_sensor;
            }
        }

        // Determines the file format from the maker of the camera. The smallest raw photos of Sony
        // do not hold the data of the sensor, but all of them start with a preview.
        let has_preview = is_reduced && is_old_jpeg && offsets.len() > 1;
        let is_made_by = |name: &str| make.starts_with(name.as_bytes());
        Some(if has_sensor && is_made_by("NIKON") {
            Self::NikonElectronicFormat
        } else if has_preview && (is_made_by("SONY") || is_made_by("HASSELBLAD")) {
            Self::SonyAlphaRaw
        } else if has_first_sensor
            && (is_made_by("PENTAX")
                || is_made_by("RICOH IMAGING")
                || is_made_by("SAMSUNG TECHWIN"))
        {
            Self::PentaxElectronicFile
        } else if has_sensor && is_made_by("SAMSUNG") {
            Self::SamsungRaw
        } else if fmt != Self::TagImageFileFormat {
            fmt
        } else if has_sensor && is_made_by("Hasselblad") {
            Self::Hasselblad3fRaw
        } else if has_sensor && is_made_by("Kodak") {
            Self::KodakDigitalCameraRaw
        } else if has_sensor && make[..13].eq_ignore_ascii_case(b"EASTMAN KODAK") {
            Self::KodakDigitalCamera
        } else {
            Self::TagImageFileFormat
        })
    }

    /// Determines the file format from a ZIP reader.
    #[cfg(feature = "reader-zip")]
    fn from_zip_reader(data: &mut Data<'_>) -> Option<Self> {
        // Maximum number of entries that can be processed by the reader.
        const ENTRY_LIMIT: u64 = 16384;

        // Maximum number of files whose content can be processed by the reader.
        const CONTENT_LIMIT: usize = 8;

        // Looks for a file that tells the format alone among the ones that start the archive.
        if let Some(fmt) = Self::from_zip_start(data.start()) {
            return Some(fmt);
        }

        // Browses the central directory. Some files only tell the format if no other one does.
        let (entry_count, mut offset) = find_zip_directory(data)?;
        data.browse();
        let mut fmt = Self::Zip;
        let (mut has_container, mut has_media_type) = (false, false);
        let (mut has_package, mut has_score) = (false, false);
        let mut has_only_arrays = true;
        let mut content_count = 0;
        for _ in 0..entry_count.min(ENTRY_LIMIT) {
            let (entry, filename) = ZipEntry::read(data, offset)?;
            has_only_arrays &= filename.ends_with(b".npy");
            match ZipClue::from_filename(filename) {
                Some(ZipClue::Format(fmt)) => return Some(fmt),
                Some(ZipClue::DefaultFormat(default)) => fmt = default,
                Some(ZipClue::Container) => has_container = true,
                Some(ZipClue::Package) => has_package = true,
                Some(ZipClue::Score) => has_score = true,
                Some(ZipClue::Content(kind)) => {
                    has_media_type |= kind == ZipContent::MediaType;
                    content_count += 1;
                    if content_count <= CONTENT_LIMIT
                        && let Some(content) = entry.read_content(data)
                        && let Some(fmt) = kind.format(&content)
                    {
                        return Some(fmt);
                    }
                }
                None => {}
            }
            offset += entry.size();
        }

        // Checks the files of an Open Container Format package without media type.
        Some(if has_container && has_package && !has_media_type {
            Self::ElectronicPublication
        } else if has_container && has_score && !has_media_type {
            Self::MusicxmlZip
        } else if has_only_arrays && entry_count > 0 {
            Self::NumpyArrayZip
        } else {
            fmt
        })
    }

    /// Attempts to identify the file format of a ZIP archive from the files whose header is in its
    /// first page.
    #[cfg(feature = "reader-zip")]
    fn from_zip_start(mut bytes: &[u8]) -> Option<Self> {
        // Size of the header of a file, without its variable fields.
        const HEADER_SIZE: usize = 30;

        // Flag of the files whose size only follows their content.
        const DATA_DESCRIPTOR_FLAG: u16 = 0x08;

        while bytes.starts_with(b"PK\x03\x04") {
            let flags = bytes.u16_le_at(6)?;
            let compression_method = bytes.u16_le_at(8)?;
            let compressed_size = bytes.u32_le_at(18)? as usize;
            let filename_len = usize::from(bytes.u16_le_at(26)?);
            let extra_field_len = usize::from(bytes.u16_le_at(28)?);
            let (filename, rest) = bytes.get(HEADER_SIZE..)?.split_at_checked(filename_len)?;
            let content = rest.get(extra_field_len..)?;
            match ZipClue::from_filename(filename) {
                Some(ZipClue::Format(fmt)) => return Some(fmt),
                Some(ZipClue::Content(kind)) => {
                    let content = content.get(..compressed_size.min(ZipContent::LIMIT))?;
                    if let Some(fmt) = kind.format(&decompress_zip(content, compression_method)?) {
                        return Some(fmt);
                    }
                }
                _ => {}
            }

            // Goes to the next file, unless the size of this one is unknown.
            if flags & DATA_DESCRIPTOR_FLAG != 0 && compressed_size == 0 {
                break;
            }
            bytes = content.get(compressed_size..)?;
        }
        None
    }

    /// Determines the file format from the media type that a ZIP archive holds.
    #[cfg(feature = "reader-zip")]
    fn from_zip_media_type(media_type: &str) -> Option<Self> {
        Some(match media_type {
            "application/epub+zip" => Self::ElectronicPublication,
            "application/hwp+zip" => Self::OpenWordProcessorMarkupLanguage,
            "application/vnd.adobe.indesign-idml-package" => Self::IndesignMarkupLanguage,
            "application/vnd.oasis.opendocument.base"
            | "application/vnd.oasis.opendocument.database"
            | "application/vnd.sun.xml.base" => Self::OpendocumentDatabase,
            "application/vnd.oasis.opendocument.formula" => Self::OpendocumentFormula,
            "application/vnd.oasis.opendocument.formula-template" => {
                Self::OpendocumentFormulaTemplate
            }
            "application/vnd.oasis.opendocument.graphics" => Self::OpendocumentGraphics,
            "application/vnd.oasis.opendocument.graphics-template" => {
                Self::OpendocumentGraphicsTemplate
            }
            "application/vnd.oasis.opendocument.presentation" => Self::OpendocumentPresentation,
            "application/vnd.oasis.opendocument.presentation-template" => {
                Self::OpendocumentPresentationTemplate
            }
            "application/vnd.oasis.opendocument.spreadsheet" => Self::OpendocumentSpreadsheet,
            "application/vnd.oasis.opendocument.spreadsheet-template" => {
                Self::OpendocumentSpreadsheetTemplate
            }
            "application/vnd.oasis.opendocument.text" => Self::OpendocumentText,
            "application/vnd.oasis.opendocument.text-master" => Self::OpendocumentGlobalText,
            "application/vnd.oasis.opendocument.text-master-template" => {
                Self::OpendocumentGlobalTextTemplate
            }
            "application/vnd.oasis.opendocument.text-template" => Self::OpendocumentTextTemplate,
            "application/vnd.recordare.musicxml" => Self::MusicxmlZip,
            "application/vnd.sun.xml.calc" => Self::OpenofficeOrgXmlSpreadsheet,
            "application/vnd.sun.xml.calc.template" => Self::OpenofficeOrgXmlSpreadsheetTemplate,
            "application/vnd.sun.xml.draw" => Self::OpenofficeOrgXmlDrawing,
            "application/vnd.sun.xml.draw.template" => Self::OpenofficeOrgXmlDrawingTemplate,
            "application/vnd.sun.xml.impress" => Self::OpenofficeOrgXmlPresentation,
            "application/vnd.sun.xml.impress.template" => {
                Self::OpenofficeOrgXmlPresentationTemplate
            }
            "application/vnd.sun.xml.math" => Self::OpenofficeOrgXmlFormula,
            "application/vnd.sun.xml.writer" => Self::OpenofficeOrgXmlTextDocument,
            "application/vnd.sun.xml.writer.global" => Self::OpenofficeOrgXmlMasterDocument,
            "application/vnd.sun.xml.writer.template" => Self::OpenofficeOrgXmlTextDocumentTemplate,
            "application/x-ibooks+zip" => Self::AppleIbooks,
            "application/x-krita" => Self::KritaDocument,
            "application/x-vnd.corel.draw.document+zip"
            | "application/x-vnd.corel.zcf.draw.document+zip" => Self::CoreldrawDrawing,
            "image/openraster" => Self::Openraster,
            _ => return None,
        })
    }
}

/// Checks if a New Executable has no code, and if its resources start with a directory of fonts.
#[cfg(feature = "reader-exe")]
fn holds_only_fonts(data: &mut Data<'_>, offset: u64) -> bool {
    // Type of the directory of fonts, among the resources.
    const FONT_DIRECTORY: u16 = 0x8007;

    // The position of the resources is relative to the header, and an alignment precedes them.
    let mut field = |offset: u64| data.chunk_at(offset).map(u16::from_le_bytes);
    field(offset + 0x1C) == Some(0)
        && field(offset + 0x24)
            .is_some_and(|table| field(offset + u64::from(table) + 2) == Some(FONT_DIRECTORY))
}

/// Reads a GUID as the number that its text form spells, without the hyphens.
#[cfg(any(feature = "reader-asf", feature = "reader-cfb"))]
fn read_guid(data: &mut Data<'_>, offset: u64) -> Option<u128> {
    // The first three groups are in little-endian byte order.
    let mut bytes: [u8; 16] = data.chunk_at(offset)?;
    bytes[..4].reverse();
    bytes[4..6].reverse();
    bytes[6..8].reverse();
    Some(u128::from_be_bytes(bytes))
}

/// Reads the names of the entries that the root of a compound file holds.
#[cfg(feature = "reader-cfb")]
fn read_cfb_root_names(
    data: &mut Data<'_>,
    sector_size: u32,
    directory_location: u32,
) -> Option<Vec<String>> {
    // Maximum number of directory entries that can be processed by the reader.
    const ENTRY_LIMIT: usize = 4096;

    // Size of a directory entry.
    const ENTRY_SIZE: usize = 128;

    // Number of locations of the file allocation table (FAT) sectors that the header holds.
    const FAT_LOCATIONS: u32 = 109;

    // Highest location of a sector, the ones above being markers.
    const LOCATION_LIMIT: u32 = 0xFFFFFFFA;

    // Calculates the offset of a sector, and the number of locations that a FAT sector holds.
    let sector_offset = |location| u64::from(sector_size) * (1 + u64::from(location));
    let sector_locations = sector_size / 4;

    // Browses the chain of directory sectors, which is endless if it is larger than the file.
    let size_limit = data.len().min((ENTRY_LIMIT * ENTRY_SIZE) as u64) as usize;
    let mut directory = Vec::new();
    let mut location = directory_location;
    while directory.len() < size_limit && location <= LOCATION_LIMIT {
        // Reads the directory entries of the sector.
        directory.extend_from_slice(data.read(sector_offset(location), sector_size as usize)?);

        // Reads the location of the FAT sector that tells the next one.
        let fat_index = location / sector_locations;
        if fat_index >= FAT_LOCATIONS {
            break;
        }
        let fat_location = data.chunk_at(76 + u64::from(fat_index) * 4)?;

        // Reads the location of the next directory sector.
        let fat = sector_offset(u32::from_le_bytes(fat_location));
        let offset = u64::from(location % sector_locations) * 4;
        location = u32::from_le_bytes(data.chunk_at(fat + offset)?);
    }

    // Browses the binary tree of the entries that the root holds.
    let (entries, _) = directory.as_chunks::<ENTRY_SIZE>();
    let index_at =
        |entry: &[u8; ENTRY_SIZE], offset| entry.u32_le_at(offset).map(|index| index as usize);
    let mut names = Vec::new();
    let mut indexes = Vec::new();
    if let Some(root) = entries.first() {
        indexes.extend(index_at(root, 76));
    }
    while let Some(index) = indexes.pop() {
        // Retrieves the entry, which is absent at the end of a branch.
        let Some(entry) = entries.get(index) else {
            continue;
        };

        // Stops after as many entries as there are, since the tree of a malformed file can be
        // endless.
        if names.len() == entries.len() {
            break;
        }

        // Reads the name, which is encoded in UTF-16 and ends with a null character.
        let (units, _) = entry[..64].as_chunks();
        let units: Vec<_> = units
            .iter()
            .map(|&unit| u16::from_le_bytes(unit))
            .take_while(|&unit| unit != 0)
            .collect();
        names.push(String::from_utf16_lossy(&units));

        // Adds the entries on both sides.
        indexes.extend(index_at(entry, 68));
        indexes.extend(index_at(entry, 72));
    }
    Some(names)
}

/// Reads a number of EBML, whose first byte tells its size, and returns it with this size.
///
/// Returns `None` if the size is larger than `max_size`.
#[cfg(feature = "reader-ebml")]
fn read_ebml_number(data: &mut Data<'_>, offset: u64, max_size: u32) -> Option<(u64, u64)> {
    let [first] = data.chunk_at(offset)?;
    let size = first.leading_zeros() + 1;
    if size > max_size {
        return None;
    }
    let number = read_number(data.read(offset, size as usize)?, true);
    Some((number, size.into()))
}

/// What the name of a file tells about the format of the ZIP archive that holds it.
#[cfg(feature = "reader-zip")]
enum ZipClue {
    /// File format of the archive.
    Format(FileFormat),
    /// File format of the archive, unless another file tells a more precise one.
    DefaultFormat(FileFormat),
    /// File whose content tells the format.
    Content(ZipContent),
    /// Description of the container of an Open Container Format package.
    Container,
    /// Description of the package of a book.
    Package,
    /// File that can be a score.
    Score,
}

#[cfg(feature = "reader-zip")]
impl ZipClue {
    /// Finds what a filename tells, if anything.
    fn from_filename(filename: &[u8]) -> Option<Self> {
        // Most files are in a directory that tells nothing.
        let separator = filename.iter().position(|&byte| byte == b'/');
        let (directory, name) = match separator {
            Some(index) => (Some(&filename[..index]), &filename[index + 1..]),
            None => (None, filename),
        };
        Some(match (directory, name) {
            (None, b"AndroidManifest.xml") => Self::Format(FileFormat::AndroidPackage),
            (None, b"AppManifest.xaml") => Self::Format(FileFormat::SilverlightApplicationPackage),
            (None, b"AppxManifest.xml") => Self::Format(FileFormat::WindowsAppPackage),
            (None, b"BundleConfig.pb") => Self::Format(FileFormat::AndroidAppBundle),
            (None, b"DOMDocument.xml") => Self::Format(FileFormat::FlashCs5Document),
            (None, b"Index.zip") => Self::Content(ZipContent::IworkArchive),
            (None, b"canvas.fig") => Self::Format(FileFormat::FigmaDesign),
            (None, b"document.json") => Self::Format(FileFormat::Sketch43),
            (None, b"extension.vsixmanifest") => {
                Self::Format(FileFormat::MicrosoftVisualStudioExtension)
            }
            (
                None,
                b"index.apxl" | b"index.apxl.gz" | b"presentation.apxl" | b"presentation.apxl.gz",
            ) => Self::Format(FileFormat::AppleKeynote),
            (None, b"index.xml") => Self::Content(ZipContent::IworkXml),
            (None, b"install.rdf") => Self::Format(FileFormat::Xpinstall),
            (None, b"maindoc.xml") => Self::Content(ZipContent::KofficeXml),
            (None, b"mimetype") => Self::Content(ZipContent::MediaType),
            (None, _) if name.ends_with(b".3dxml") => Self::Format(FileFormat::ThreeDimensionalXml),
            (None, _) if name.ends_with(b".amf") => {
                Self::Format(FileFormat::AdditiveManufacturingFileFormat)
            }
            (None, _) if name.ends_with(b".fb2") => Self::Format(FileFormat::FictionbookZip),
            (None, _) if name.ends_with(b".kml") => {
                Self::Format(FileFormat::KeyholeMarkupLanguageZip)
            }
            (None, _) if name.ends_with(b".mscx") => Self::Format(FileFormat::MusescoreZip),
            (None, _) if name.ends_with(b".nuspec") => Self::Format(FileFormat::NugetPackage),
            (None, _) if name.ends_with(b".qgs") => Self::Format(FileFormat::QgisProjectZip),
            (None, _)
                if name.ends_with(b".usd")
                    || name.ends_with(b".usda")
                    || name.ends_with(b".usdc") =>
            {
                Self::Format(FileFormat::UniversalSceneDescriptionZip)
            }
            (None, _) if name.ends_with(b".musicxml") || name.ends_with(b".xml") => Self::Score,
            (Some(b"3D"), _) if name.ends_with(b".model") => {
                Self::Format(FileFormat::ThreeDimensionalManufacturingFormat)
            }
            (Some(b"AppxMetadata"), b"AppxBundleManifest.xml") => {
                Self::Format(FileFormat::WindowsAppBundle)
            }
            (Some(b"Documents"), _) if name.ends_with(b".fpage") => {
                Self::Format(FileFormat::OpenXmlPaperSpecification)
            }
            (Some(b"Fusion[Active]"), _) => Self::Format(FileFormat::Autodesk123d),
            (Some(b"Index"), b"Document.iwa") => Self::Content(ZipContent::IworkDocument),
            (Some(b"META-INF"), b"AIR/application.xml") => {
                Self::Format(FileFormat::AdobeIntegratedRuntime)
            }
            (Some(b"META-INF"), b"MANIFEST.MF") => Self::DefaultFormat(FileFormat::JavaArchive),
            (Some(b"META-INF"), b"application.xml") => {
                Self::Format(FileFormat::EnterpriseApplicationArchive)
            }
            (Some(b"META-INF"), b"container.xml") => Self::Container,
            (Some(b"META-INF"), b"manifest.xml") => Self::Content(ZipContent::Manifest),
            (Some(b"META-INF"), b"mozilla.rsa") => Self::Format(FileFormat::Xpinstall),
            (Some(b"Payload"), _) if name.holds(".app/") => {
                Self::Format(FileFormat::IosAppStorePackage)
            }
            (Some(b"SpaceClaim"), _) => Self::Format(FileFormat::SpaceclaimDocument),
            (Some(b"WEB-INF"), _) => Self::Format(FileFormat::WebApplicationArchive),
            (Some(b"circuitdiagram"), _) => Self::Format(FileFormat::CircuitDiagramDocument),
            (Some(b"content"), b"riffData.cdr") => Self::Format(FileFormat::CoreldrawDrawing),
            (Some(b"dwf"), _) => Self::Format(FileFormat::DesignWebFormatXps),
            (Some(b"ppt"), _) => Self::Format(FileFormat::OfficeOpenXmlPresentation),
            (Some(b"visio"), _) => Self::Format(FileFormat::MicrosoftVisio2013Drawing),
            (Some(b"word"), _) => Self::Format(FileFormat::OfficeOpenXmlDocument),
            (Some(b"xl"), b"workbook.bin") => {
                Self::Format(FileFormat::MicrosoftExcelBinaryWorkbook)
            }
            (Some(b"xl"), b"workbook.xml") => Self::Format(FileFormat::OfficeOpenXmlSpreadsheet),
            (Some(b"xl"), _) => Self::DefaultFormat(FileFormat::OfficeOpenXmlSpreadsheet),
            _ if filename.starts_with(b"FusionAssetName") => Self::Format(FileFormat::Fusion360),
            _ if name.ends_with(b".opf") => Self::Package,
            _ => return None,
        })
    }
}

/// File of a ZIP archive whose content tells the format of the archive.
#[cfg(feature = "reader-zip")]
#[derive(Clone, Copy, PartialEq)]
enum ZipContent {
    /// Archive that holds the files of an iWork document.
    IworkArchive,
    /// Main file of an iWork document.
    IworkDocument,
    /// Main file of an older iWork document.
    IworkXml,
    /// Main file of a document of KOffice, on which Krita is based.
    KofficeXml,
    /// Manifest of an OpenDocument package.
    Manifest,
    /// Media type of the archive.
    MediaType,
}

#[cfg(feature = "reader-zip")]
impl ZipContent {
    /// Maximum size of the content that is read.
    const LIMIT: usize = 2048;

    /// Determines the file format of the archive from the beginning of the content.
    fn format(self, content: &[u8]) -> Option<FileFormat> {
        match self {
            Self::IworkArchive => from_nested_iwork_document(content),
            Self::IworkDocument => from_iwork_document(content),
            Self::IworkXml if content.holds("<ls:document") => Some(FileFormat::AppleNumbers),
            Self::IworkXml if content.holds("<sl:document") => Some(FileFormat::ApplePages),
            Self::IworkXml => None,
            Self::KofficeXml => content
                .holds("DTD krita")
                .then_some(FileFormat::KritaDocument),
            Self::Manifest => {
                let content = String::from_utf8_lossy(content);
                let (_, media_type) = content.split_once("manifest:media-type=\"")?;
                FileFormat::from_zip_media_type(media_type.split_once('"')?.0)
            }
            Self::MediaType => {
                FileFormat::from_zip_media_type(String::from_utf8_lossy(content).trim())
            }
        }
    }
}

/// Header of a file in the central directory of a ZIP archive.
#[cfg(feature = "reader-zip")]
struct ZipEntry {
    /// Method that compresses the content.
    compression_method: u16,
    /// Size of the compressed content.
    compressed_size: u32,
    /// Size of the filename.
    filename_len: u16,
    /// Size of the extra field.
    extra_field_len: u16,
    /// Size of the comment.
    comment_len: u16,
    /// Offset of the local header, which the content follows.
    offset: u32,
}

#[cfg(feature = "reader-zip")]
impl ZipEntry {
    /// Size of the header, without its variable fields: the filename, an extra field and a comment.
    const HEADER_SIZE: u64 = 46;

    /// Maximum size of a filename that is read.
    const FILENAME_LIMIT: usize = 256;

    /// Reads the header at an offset, and the filename that follows it.
    fn read<'a>(data: &'a mut Data<'_>, offset: u64) -> Option<(Self, &'a [u8])> {
        let size = Self::HEADER_SIZE as usize + Self::FILENAME_LIMIT;
        let (header, filename) = data
            .read_up_to(offset, size)
            .split_first_chunk::<{ Self::HEADER_SIZE as usize }>()?;
        let entry = Self {
            compression_method: header.u16_le_at(10)?,
            compressed_size: header.u32_le_at(20)?,
            filename_len: header.u16_le_at(28)?,
            extra_field_len: header.u16_le_at(30)?,
            comment_len: header.u16_le_at(32)?,
            offset: header.u32_le_at(42)?,
        };
        let filename_len = usize::from(entry.filename_len).min(Self::FILENAME_LIMIT);
        Some((entry, filename.get(..filename_len)?))
    }

    /// Returns the size of the header with its variable fields.
    fn size(&self) -> u64 {
        let sizes = [self.filename_len, self.extra_field_len, self.comment_len];
        Self::HEADER_SIZE + sizes.into_iter().map(u64::from).sum::<u64>()
    }

    /// Reads the beginning of the content.
    fn read_content<'a>(&self, data: &'a mut Data<'_>) -> Option<Cow<'a, [u8]>> {
        // Skips the local header, whose filename and extra field can have other sizes.
        let header = u64::from(self.offset);
        let filename_len = u16::from_le_bytes(data.chunk_at(header + 26)?);
        let extra_field_len = u16::from_le_bytes(data.chunk_at(header + 28)?);
        let content = header + 30 + u64::from(filename_len) + u64::from(extra_field_len);
        let size = (self.compressed_size as usize).min(ZipContent::LIMIT);
        decompress_zip(data.read_up_to(content, size), self.compression_method)
    }
}

/// Decompresses the beginning of a file of a ZIP archive, if its compression method is known.
#[cfg(feature = "reader-zip")]
fn decompress_zip(content: &[u8], compression_method: u16) -> Option<Cow<'_, [u8]>> {
    match compression_method {
        0 => Some(Cow::Borrowed(content)),
        8 => Some(Cow::Owned(inflate(content, ZipContent::LIMIT))),
        _ => None,
    }
}

/// Finds the central directory of a ZIP archive, and returns the number of its entries and its
/// offset.
#[cfg(feature = "reader-zip")]
fn find_zip_directory(data: &mut Data<'_>) -> Option<(u64, u64)> {
    // Signature of the end of central directory (EOCD) record.
    const EOCD_SIGNATURE: &[u8] = b"PK\x05\x06";

    // Size of the record, which a comment can follow, and maximum size of both.
    const EOCD_SIZE: u64 = 22;
    const EOCD_LIMIT: u64 = EOCD_SIZE + u16::MAX as u64;

    // Signature and size of the ZIP64 locator that can precede the record.
    const LOCATOR_SIGNATURE: &[u8] = b"PK\x06\x07";
    const LOCATOR_SIZE: u64 = 20;

    // Searches for the record from the end, by pages that overlap.
    let len = data.len();
    let limit = len.saturating_sub(EOCD_LIMIT);
    let mut end = len;
    let record = loop {
        let size = (end - limit).min(PAGE_SIZE as u64);
        let start = end - size;
        let page = data.read(start, size as usize)?;
        if let Some(index) = page.rfind(EOCD_SIGNATURE)
            && start + index as u64 + EOCD_SIZE <= len
        {
            break start + index as u64;
        } else if start == limit {
            return None;
        }
        end = start + EOCD_SIGNATURE.len() as u64 - 1;
    };

    // Reads the number of entries and the offset of the central directory, which are larger in
    // ZIP64.
    let locator = record
        .checked_sub(LOCATOR_SIZE)
        .and_then(|offset| data.chunk_at::<{ LOCATOR_SIZE as usize }>(offset))
        .filter(|locator| locator.starts_with(LOCATOR_SIGNATURE));
    if let Some(locator) = locator {
        let record = locator.u64_le_at(8)?;
        let entry_count = u64::from_le_bytes(data.chunk_at(record.checked_add(32)?)?);
        let offset = u64::from_le_bytes(data.chunk_at(record.checked_add(48)?)?);
        Some((entry_count, offset))
    } else {
        let entry_count = u16::from_le_bytes(data.chunk_at(record + 10)?);
        let offset = u32::from_le_bytes(data.chunk_at(record + 16)?);
        Some((entry_count.into(), offset.into()))
    }
}

/// Checks if a segment of a JPEG image lists the views of a Multi-Picture Format file.
///
/// Returns `None` if the segment has another use or is malformed.
#[cfg(feature = "reader-jpeg")]
fn is_multi_picture_segment(segment: &[u8]) -> Option<bool> {
    // Tag of the list of images.
    const IMAGES_TAG: u64 = 0xB002;

    // The segment has the structure of a TIFF file, with a directory of 12 bytes by entry.
    let data = segment.strip_prefix(b"MPF\0")?;
    let is_big_endian = data.starts_with(b"MM");
    let number = |bytes| read_number(bytes, is_big_endian);
    let directory = data.get(number(data.get(4..8)?) as usize..)?;
    let (entries, _) = directory.get(2..)?.as_chunks::<12>();
    let entry = entries
        .iter()
        .take(number(directory.get(..2)?) as usize)
        .find(|entry| number(&entry[..2]) == IMAGES_TAG)?;

    // The type of the first image is in its lowest bytes. Other files list thumbnails or data that
    // only some programs use.
    let image = data.get(number(&entry[8..]) as usize..)?;
    Some(number(image.get(..4)?) & 0xFF_0000 == 0x02_0000)
}

/// Determines which application made an iWork document from its main file.
///
/// `data` is the beginning of this file.
#[cfg(feature = "reader-zip")]
fn from_iwork_document(data: &[u8]) -> Option<FileFormat> {
    // Reads an integer whose first byte holds the least significant bits.
    let read_integer = |data: &[u8]| {
        let size = data.iter().take(4).position(|&byte| byte < 0x80)? + 1;
        let add = |integer, &byte: &u8| integer << 7 | usize::from(byte & 0x7F);
        Some((data[..size].iter().rev().fold(0, add), size))
    };

    // Skips the kind and the size of the first block compressed by Snappy, the size of its content
    // and the tag of its first bytes, whose size can follow it.
    let data = data.get(4..)?;
    let data = data.get(read_integer(data)?.1..)?;
    let tag = usize::from(data.first()? >> 2);
    let data = data.get(1 + tag.saturating_sub(59)..)?;

    // Checks the type of the first object, and its first field when two applications share it.
    let (size, start) = read_integer(data)?;
    let (information, object) = data.get(start..)?.split_at_checked(size)?;
    match (information.get(4..)?, object.first()?) {
        ([0x08, 0x90, 0x4E, ..], _) => Some(FileFormat::ApplePages),
        ([0x08, 0x01, ..], 0x0A) => Some(FileFormat::AppleNumbers),
        ([0x08, 0x01, ..], 0x12) => Some(FileFormat::AppleKeynote),
        _ => None,
    }
}

/// Determines which application made an iWork document whose files are in another archive.
///
/// `data` is the beginning of this archive, which starts with the main file.
#[cfg(feature = "reader-zip")]
fn from_nested_iwork_document(data: &[u8]) -> Option<FileFormat> {
    let filename_len = usize::from(data.u16_le_at(26)?);
    let extra_field_len = usize::from(data.u16_le_at(28)?);
    let (filename, data) = data.get(30..)?.split_at_checked(filename_len)?;
    from_iwork_document(data.get(extra_field_len..)?).filter(|_| filename == b"Index/Document.iwa")
}

/// Reads the name of a table, or of another object, from a cell of the schema of an SQLite
/// database.
#[cfg(feature = "reader-sqlite3")]
fn read_sqlite3_object_name(cell: &[u8]) -> Option<Cow<'_, [u8]>> {
    // Maximum size of the names that are looked for, the longest of which is `metadata` in UTF-16.
    const NAME_LIMIT: usize = 16;

    // Skips the size of the record and its identifier.
    let (_, cell) = read_sqlite3_integer(cell)?;
    let (_, record) = read_sqlite3_integer(cell)?;

    // Reads the sizes of the header, of the type of the object and of its name.
    let (header_size, header) = read_sqlite3_integer(record)?;
    let (type_size, header) = read_sqlite3_integer(header)?;
    let (name_size, _) = read_sqlite3_integer(header)?;
    let text_size = |size: u64| usize::try_from(size.checked_sub(13)? / 2).ok();

    // Reads the name, which follows the type. In UTF-16, only its characters in ASCII matter.
    let start = usize::try_from(header_size)
        .ok()?
        .checked_add(text_size(type_size)?)?;
    let name_size = text_size(name_size).filter(|&size| size <= NAME_LIMIT)?;
    let name = record.get(start..)?.get(..name_size)?;
    Some(if name.contains(&0) {
        name.iter().copied().filter(|&byte| byte != 0).collect()
    } else {
        Cow::Borrowed(name)
    })
}

/// Reads a variable-length integer of SQLite, and returns it with the bytes that follow.
#[cfg(feature = "reader-sqlite3")]
fn read_sqlite3_integer(bytes: &[u8]) -> Option<(u64, &[u8])> {
    let mut integer = 0;
    for (index, &byte) in bytes.iter().enumerate().take(9) {
        // The ninth byte has no continuation bit.
        if index == 8 {
            return Some((integer << 8 | u64::from(byte), &bytes[9..]));
        }
        integer = integer << 7 | u64::from(byte & 0x7F);
        if byte < 0x80 {
            return Some((integer, &bytes[index + 1..]));
        }
    }
    None
}
