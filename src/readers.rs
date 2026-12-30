//! Format-specific deep readers for accurate file format identification.
//!
//! When a file's magic-byte signature matches a container format (e.g. ZIP, CFB, EBML), these
//! readers inspect the internal structure of the file to determine the exact format. Each reader
//! is gated behind a corresponding `reader-*` feature flag.

#[allow(unused_imports)]
use crate::{
    bytes::{FindBytes, GetNumber, ReadData, read_at, read_number},
    inflate::inflate,
};
use std::io::*;

impl crate::FileFormat {
    /// Dispatches to the appropriate format-specific reader based on the initial signature match.
    ///
    /// `bytes` is the beginning of the data that `reader` gives access to.
    #[allow(unused_variables)]
    #[inline]
    pub(crate) fn from_fmt_reader<R: Read + Seek>(
        fmt: Self,
        bytes: &[u8],
        reader: R,
    ) -> Result<Self> {
        Ok(match fmt {
            #[cfg(feature = "reader-asf")]
            Self::AdvancedSystemsFormat => Self::from_asf_reader(reader)?,
            #[cfg(feature = "reader-cfb")]
            Self::CompoundFileBinary => Self::from_cfb_reader(reader)?,
            #[cfg(feature = "reader-dmg")]
            Self::Bzip2 | Self::Iso9660 | Self::LempelZivFiniteStateEntropy | Self::Xz => {
                Self::from_dmg_reader(reader).unwrap_or(fmt)
            }
            #[cfg(feature = "reader-ebml")]
            Self::ExtensibleBinaryMetaLanguage => Self::from_ebml_reader(reader)?,
            #[cfg(feature = "reader-exe")]
            Self::MsDosExecutable => Self::from_exe_reader(reader)?,
            #[cfg(feature = "reader-gzip")]
            Self::Gzip => Self::from_gzip(bytes).unwrap_or(fmt),
            #[cfg(feature = "reader-hdf5")]
            Self::HierarchicalDataFormat5 => Self::from_hdf5_reader(bytes, reader)?,
            #[cfg(feature = "reader-id3v2")]
            Self::Id3v2 => Self::from_id3v2_reader(reader)?,
            #[cfg(feature = "reader-jpeg")]
            Self::JointPhotographicExpertsGroup => Self::from_jpeg_reader(bytes, reader)?,
            #[cfg(feature = "reader-mp4")]
            Self::Mpeg4Part14 => Self::from_mp4_reader(reader)?,
            #[cfg(feature = "reader-pdf")]
            Self::PortableDocumentFormat => Self::from_pdf_reader(reader)?,
            #[cfg(feature = "reader-rm")]
            Self::Realmedia => Self::from_rm_reader(reader)?,
            #[cfg(feature = "reader-sqlite3")]
            Self::Sqlite3 => Self::from_sqlite3_reader(bytes, reader)?,
            // The header of the binary form can start with the signature of the text one.
            Self::StereolithographyAscii => Self::from_header(bytes, reader).unwrap_or(fmt),
            #[cfg(feature = "reader-tiff")]
            Self::TagImageFileFormat => Self::from_tiff_reader(bytes, reader)?,
            #[cfg(feature = "reader-xml")]
            Self::Atom
            | Self::ExtensibleMarkupLanguage
            | Self::SimpleObjectAccessProtocol
            | Self::TiledMapXml
            | Self::TimedTextMarkupLanguage
            | Self::XmlShareablePlaylistFormat => Self::from_xml(bytes),
            #[cfg(feature = "reader-zip")]
            Self::Zip => Self::from_zip_reader(reader)?,
            _ => fmt,
        })
    }

    /// Falls back to generic detection (e.g. plain-text heuristics) when no signature matched.
    ///
    /// `bytes` is the beginning of the data that `reader` gives access to.
    #[allow(unused_mut, unused_variables)]
    #[inline]
    pub(crate) fn from_generic_reader<R: Read + Seek>(bytes: &[u8], mut reader: R) -> Self {
        if let Some(fmt) = Self::from_header(bytes, &mut reader) {
            return fmt;
        }

        #[cfg(feature = "reader-dmg")]
        if let Ok(fmt) = Self::from_dmg_reader(&mut reader) {
            return fmt;
        }

        #[cfg(feature = "reader-pdf")]
        if let Ok(fmt) = Self::from_late_pdf_reader(bytes, &mut reader) {
            return fmt;
        }

        #[cfg(feature = "reader-zip")]
        if let Ok(fmt) = Self::from_solidworks_reader(&mut reader) {
            return fmt;
        }

        Self::from_text(bytes, &mut reader).unwrap_or_default()
    }

    /// Determines the file format from an ASF reader.
    #[cfg(feature = "reader-asf")]
    pub(crate) fn from_asf_reader<R: Read + Seek>(reader: R) -> Result<Self> {
        // Maximum number of descriptors that can be processed by the reader.
        const DESCRIPTOR_LIMIT: usize = 32;

        // Maximum size of a descriptor name that can be handled by the reader.
        const DESCRIPTOR_NAME_LIMIT: usize = 64;

        // Maximum number of objects that can be processed by the reader.
        const OBJECT_LIMIT: usize = 256;

        // GUID for extended content description object.
        const EXTENDED_CONTENT_DESCRIPTION_OBJECT_GUID: &str =
            "d2d0a440-e307-11d2-97f0-00a0c95ea850";

        // GUID for stream properties object.
        const STREAM_PROPERTIES_OBJECT_GUID: &str = "b7dc0791-a9b7-11cf-8ee6-00c00c205365";

        // GUID for audio media.
        const AUDIO_MEDIA_GUID: &str = "f8699e40-5b4d-11cf-a8fd-00805f5c442b";

        // GUID for video media.
        const VIDEO_MEDIA_GUID: &str = "bc19efc0-5b4d-11cf-a8fd-00805f5c442b";

        // Creates a buffered reader.
        let mut reader = BufReader::new(reader);

        // Reads the number of header objects.
        reader.seek(SeekFrom::Start(24))?;
        let number_of_header_objects = reader.read_u32_le()?;

        // Skips the reserved fields.
        reader.seek_relative(2)?;

        // Flags indicating the presence of audio and video streams.
        let mut audio_stream = false;
        let mut video_stream = false;

        // Iterates through the header objects.
        for _ in 0..std::cmp::min(OBJECT_LIMIT, number_of_header_objects as usize) {
            // Reads the object GUID.
            let guid = reader.read_guid()?;

            // Reads the object size.
            let size = reader.read_u64_le()?;

            // Checks the object GUID.
            match guid.as_str() {
                STREAM_PROPERTIES_OBJECT_GUID => {
                    // Reads the stream type.
                    let stream_type = reader.read_guid()?;

                    // Checks the stream type.
                    match stream_type.as_str() {
                        AUDIO_MEDIA_GUID => audio_stream = true,
                        VIDEO_MEDIA_GUID => video_stream = true,
                        _ => {}
                    }

                    // Seeks to the next object.
                    reader.seek_relative(
                        i64::try_from(size.checked_sub(40).ok_or_else(|| {
                            Error::new(ErrorKind::InvalidData, "arithmetic underflow")
                        })?)
                        .map_err(|_| {
                            Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                        })?,
                    )?;
                }
                EXTENDED_CONTENT_DESCRIPTION_OBJECT_GUID => {
                    // Reads the content descriptors count.
                    let count = reader.read_u16_le()?;

                    // Calculates the offset of the content descriptors.
                    let offset = reader.stream_position()?;

                    // Iterates through the content descriptors.
                    for _ in 0..std::cmp::min(DESCRIPTOR_LIMIT, count as usize) {
                        // Reads the descriptor name length.
                        let len = reader.read_u16_le()?;

                        // Reads the descriptor name.
                        let name = reader
                            .read_bytes(std::cmp::min(DESCRIPTOR_NAME_LIMIT, len as usize))?;

                        // Checks the descriptor name.
                        if name.starts_with(b"D\0V\0R\0 \0F\0i\0l\0e\0 \0V\0e\0r\0s\0i\0o\0n\0") {
                            return Ok(Self::MicrosoftDigitalVideoRecording);
                        }

                        // Calculates the remaining length.
                        let remaining_len = len.saturating_sub(DESCRIPTOR_NAME_LIMIT as u16);

                        // Reads the descriptor value length.
                        reader.seek_relative(i64::try_from(remaining_len as u64 + 2).map_err(
                            |_| Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX"),
                        )?)?;
                        let len = reader.read_u16_le()?;

                        // Seeks to the next content descriptor.
                        reader.seek_relative(i64::from(len))?;
                    }

                    // Seeks to the next object.
                    reader.seek(SeekFrom::Start(
                        size.checked_sub(26)
                            .ok_or_else(|| {
                                Error::new(ErrorKind::InvalidData, "arithmetic underflow")
                            })?
                            .checked_add(offset)
                            .ok_or_else(|| {
                                Error::new(ErrorKind::InvalidData, "arithmetic overflow")
                            })?,
                    ))?;
                }
                _ => {
                    // Seeks to the next object.
                    reader.seek_relative(
                        i64::try_from(size.checked_sub(24).ok_or_else(|| {
                            Error::new(ErrorKind::InvalidData, "arithmetic underflow")
                        })?)
                        .map_err(|_| {
                            Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                        })?,
                    )?;
                }
            }
        }

        // Determines the file format based on the identified streams.
        Ok(if video_stream {
            Self::WindowsMediaVideo
        } else if audio_stream {
            Self::WindowsMediaAudio
        } else {
            Self::AdvancedSystemsFormat
        })
    }

    /// Determines the file format from a CFB reader.
    #[cfg(feature = "reader-cfb")]
    pub(crate) fn from_cfb_reader<R: Read + Seek>(mut reader: R) -> Result<Self> {
        // Reads the major version.
        reader.seek(SeekFrom::Start(26))?;
        let major_version = reader.read_u16_le()?;

        // Calculates the directory sector size based on the major version.
        let directory_sector_size = if major_version == 0x0003 { 512 } else { 4096 };

        // Reads the first directory sector location.
        reader.seek(SeekFrom::Current(20))?;
        let first_directory_sector_location = reader.read_u32_le()?;

        // Seeks to the root entry CLSID.
        let offset = directory_sector_size * (1 + u64::from(first_directory_sector_location)) + 80;
        reader.seek(SeekFrom::Start(offset))?;

        // Reads the CLSID.
        let clsid = reader.read_guid()?;

        // Determines the file format based on the CLSID.
        Ok(match clsid.as_str() {
            "e60f81e1-49b3-11d0-93c3-7e0706000000" => Self::AutodeskInventorAssembly,
            "bbf9fdf1-52dc-11d0-8c04-0800090be8ec" => Self::AutodeskInventorDrawing,
            "4d29b490-49b2-11d0-93c3-7e0706000000" => Self::AutodeskInventorPart,
            "76283a80-50dd-11d3-a7e3-00c04f79d7bc" => Self::AutodeskInventorPresentation,
            "402efe62-1999-101b-99ae-04021c007002" => Self::CorelPresentations7,
            "56616700-c154-11ce-8553-00aa00a1f95b" => Self::Flashpix,
            "08fcfece-b230-461b-9f84-d72f31db07ae" => Self::FlashProject,
            "597caa70-72aa-11cf-831e-524153480000" => Self::FlashProject,
            "b4f235fe-dca6-4803-b7b2-c25a453c836b" => Self::FlashProject,
            "00020810-0000-0000-c000-000000000046" => Self::MicrosoftExcelSpreadsheet,
            "00020820-0000-0000-c000-000000000046" => Self::MicrosoftExcelSpreadsheet,
            "00044851-0000-0000-c000-000000000046" => Self::MicrosoftPowerpointPresentation,
            "64818d10-4f9b-11cf-86ea-00aa00b929e8" => Self::MicrosoftPowerpointPresentation,
            "ea7bae70-fb3b-11cd-a903-00aa00510ea3" => Self::MicrosoftPowerpointPresentation,
            "72fd3320-9a05-11cf-85a4-00a0c904de5f" => Self::MicrosoftProjectPlan,
            "74b78f3a-c8c8-11d1-be11-00c04fb6faf1" => Self::MicrosoftProjectPlan,
            "00021200-0000-0000-00c0-000000000046" => Self::MicrosoftPublisherDocument,
            "00021201-0000-0000-00c0-000000000046" => Self::MicrosoftPublisherDocument,
            "000c1084-0000-0000-c000-000000000046" => Self::MicrosoftSoftwareInstaller,
            "00021a12-0000-0000-c000-000000000046" => Self::MicrosoftVisioDrawing,
            "00021a13-0000-0000-c000-000000000046" => Self::MicrosoftVisioDrawing,
            "00021a14-0000-0000-c000-000000000046" => Self::MicrosoftVisioDrawing,
            "00020900-0000-0000-c000-000000000046" => Self::MicrosoftWordDocument,
            "00020906-0000-0000-c000-000000000046" => Self::MicrosoftWordDocument,
            "00021303-0000-0000-c000-000000000046" => Self::MicrosoftWorksDatabase,
            "28cddbc3-0ae2-11ce-a29a-00aa004a1a72" => Self::MicrosoftWorksDatabase,
            "00021302-0000-0000-c000-000000000046" => Self::MicrosoftWorksWordProcessor,
            "0ea45ab2-9e0a-11d1-a407-00c04fb932ba" => Self::MicrosoftWorksWordProcessor,
            "28cddbc2-0ae2-11ce-a29a-00aa004a1a72" => Self::MicrosoftWorksWordProcessor,
            "83a33d36-27c5-11ce-bfd4-00400513bb57" => Self::SolidworksAssembly,
            "83a33d34-27c5-11ce-bfd4-00400513bb57" => Self::SolidworksDrawing,
            "83a33d30-27c5-11ce-bfd4-00400513bb57" => Self::SolidworksPart,
            "0002b400-0000-0000-c000-000000000046" => Self::QuattroProSpreadsheet,
            "eb626f5c-12a9-4f24-a0fc-01b5c2534c35" => Self::QuattroProSpreadsheet,
            "3f543fa0-b6a6-101b-9961-04021c007002" => Self::Starcalc,
            "6361d441-4235-11d0-89cb-008029e4b0b1" => Self::Starcalc,
            "c6a5b861-85d6-11d1-89cb-008029e4b0b1" => Self::Starcalc,
            "02b3b7e0-4225-11d0-89ca-008029e4b0b1" => Self::Starchart,
            "bf884321-85dd-11d1-89d0-008029e4b0b1" => Self::Starchart,
            "fb9c99e0-2c6d-101c-8e2c-00001b4cc711" => Self::Starchart,
            "2e8905a0-85bd-11d1-89d0-008029e4b0b1" => Self::Stardraw,
            "af10aae0-b36d-101b-9961-04021c007002" => Self::Stardraw,
            "012d3cc0-4216-11d0-89cb-008029e4b0b1" => Self::Starimpress,
            "565c7221-85bc-11d1-89d0-008029e4b0b1" => Self::Starimpress,
            "02b3b7e1-4225-11d0-89ca-008029e4b0b1" => Self::Starmath,
            "d4590460-35fd-101c-b12a-04021c007002" => Self::Starmath,
            "ffb5e640-85de-11d1-89d0-008029e4b0b1" => Self::Starmath,
            "8b04e9b0-420e-11d0-a45e-00a0249d57b1" => Self::Starwriter,
            "c20cf9d1-85ae-11d1-aab4-006097da561a" => Self::Starwriter,
            "dc5c7e40-b35c-101b-9961-04021c007002" => Self::Starwriter,
            "1cdd8c7b-81c0-45a0-9fed-04143144cc1e" => Self::ThreeDimensionalStudioMax,
            "519873ff-2dad-0220-1937-0000929679cd" => Self::WordperfectDocument,
            "402efe60-1999-101b-99ae-04021c007002" => Self::WordperfectGraphics,
            _ => {
                // Reads the names of the entries that the root holds.
                let names = Self::read_cfb_root_names(
                    reader,
                    directory_sector_size,
                    first_directory_sector_location,
                )?;
                let holds = |name| names.iter().any(|other| other == name);

                // Checks the names, since some programs do not write a CLSID.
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
                } else if holds("Contents")
                    && names
                        .iter()
                        .any(|name| name.starts_with("P ") || name.starts_with("Page "))
                {
                    Self::FlashProject
                } else {
                    Self::CompoundFileBinary
                }
            }
        })
    }

    /// Reads the names of the entries that the root of a CFB reader holds.
    #[cfg(feature = "reader-cfb")]
    fn read_cfb_root_names<R: Read + Seek>(
        mut reader: R,
        sector_size: u64,
        first_directory_sector_location: u32,
    ) -> Result<Vec<String>> {
        // Maximum number of directory entries that can be processed by the reader.
        const ENTRY_LIMIT: usize = 4096;

        // Size of a directory entry.
        const ENTRY_SIZE: usize = 128;

        // Number of locations of the file allocation table (FAT) sectors that the header holds.
        const FAT_LOCATIONS: u32 = 109;

        // Highest location of a sector, the ones above being markers.
        const LOCATION_LIMIT: u32 = 0xFFFFFFFA;

        // Calculates the number of locations that a FAT sector holds.
        let sector_locations = (sector_size / 4) as u32;

        // Browses the chain of directory sectors, which is endless if it is larger than the file.
        let len = reader.seek(SeekFrom::End(0))?;
        let size_limit = len.min((ENTRY_LIMIT * ENTRY_SIZE) as u64) as usize;
        let mut directory = Vec::new();
        let mut location = first_directory_sector_location;
        while directory.len() < size_limit && location <= LOCATION_LIMIT {
            // Reads the directory entries of the sector.
            reader.seek(SeekFrom::Start(sector_size * (1 + u64::from(location))))?;
            directory.extend(reader.read_bytes(sector_size as usize)?);

            // Reads the location of the FAT sector that tells the next one.
            let fat_index = location / sector_locations;
            if fat_index >= FAT_LOCATIONS {
                break;
            }
            reader.seek(SeekFrom::Start(76 + u64::from(fat_index) * 4))?;
            let fat_location = reader.read_u32_le()?;

            // Reads the location of the next directory sector.
            let offset = u64::from(location % sector_locations) * 4;
            reader.seek(SeekFrom::Start(
                sector_size * (1 + u64::from(fat_location)) + offset,
            ))?;
            location = reader.read_u32_le()?;
        }

        // Retrieves the index of an entry from a field of another one.
        let index_at = |entry: &[u8], offset: usize| {
            let bytes = [0, 1, 2, 3].map(|index: usize| entry[offset + index]);
            u32::from_le_bytes(bytes) as usize
        };

        // Browses the binary tree of the entries that the root holds.
        let (entries, _) = directory.as_chunks::<ENTRY_SIZE>();
        let mut names = Vec::new();
        let mut indexes = Vec::new();
        if let Some(root) = entries.first() {
            indexes.push(index_at(root, 76));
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
            indexes.push(index_at(entry, 68));
            indexes.push(index_at(entry, 72));
        }
        Ok(names)
    }

    /// Determines the file format from a DMG reader.
    #[cfg(feature = "reader-dmg")]
    pub(crate) fn from_dmg_reader<R: Read + Seek>(mut reader: R) -> Result<Self> {
        // Signature of the trailer, followed by its version and its size.
        const TRAILER_SIGNATURE: &[u8] = b"koly\0\0\0\x04\0\0\x02\0";

        // Signature of the first version of encrypted images.
        const ENCRYPTED_SIGNATURE: &[u8] = b"cdsaencr";

        // Size of the trailer.
        const TRAILER_SIZE: usize = 512;

        // Reads the trailer, since the beginning of the file is the one of its content, which can
        // be compressed in several ways.
        reader.seek(SeekFrom::End(-(TRAILER_SIZE as i64)))?;
        let trailer = reader.read_bytes(TRAILER_SIZE)?;

        // Checks the signatures.
        if !trailer.starts_with(TRAILER_SIGNATURE) && !trailer.ends_with(ENCRYPTED_SIGNATURE) {
            return Err(Error::new(
                ErrorKind::InvalidData,
                "cannot find the trailer",
            ));
        }
        Ok(Self::AppleDiskImage)
    }

    /// Determines the file format from an EBML reader.
    #[cfg(feature = "reader-ebml")]
    pub(crate) fn from_ebml_reader<R: Read + Seek>(reader: R) -> Result<Self> {
        // Maximum number of EBML elements that can be processed by the reader.
        const ELEMENT_LIMIT: usize = 256;

        // Maximum size of a Codec ID that can be processed by the reader.
        const CODEC_ID_LIMIT: usize = 64;

        // Maximum size of a DocType that can be processed by the reader.
        const DOC_TYPE_LIMIT: usize = 8;

        // DocType element ID.
        const DOC_TYPE_ELEMENT_ID: u32 = 0x4282;

        // EBML element ID.
        const EBML_ELEMENT_ID: u32 = 0x1A45DFA3;

        // Cluster element ID.
        const CLUSTER_ELEMENT_ID: u32 = 0x1F43B675;

        // CodecID element ID.
        const CODEC_ID_ELEMENT_ID: u32 = 0x86;

        // Segment element ID.
        const SEGMENT_ELEMENT_ID: u32 = 0x18538067;

        // StereoMode element ID.
        const STEREO_MODE_ELEMENT_ID: u32 = 0x53B8;

        // Tracks element ID.
        const TRACKS_ELEMENT_ID: u32 = 0x1654AE6B;

        // TrackEntry element ID.
        const TRACK_ENTRY_ELEMENT_ID: u32 = 0xAE;

        // Video element ID.
        const VIDEO_ELEMENT_ID: u32 = 0xE0;

        // Creates a buffered reader.
        let mut reader = BufReader::new(reader);

        // Retrieves the stream length.
        let len = reader.seek(SeekFrom::End(0))?;

        // Rewinds to the beginning of the stream.
        reader.rewind()?;

        // Flags indicating the presence of audio, video and subtitle tracks.
        let mut audio_track = false;
        let mut video_track = false;
        let mut subtitle_track = false;

        // Iterates through the EBML elements.
        let mut element_count = 0;
        while element_count < ELEMENT_LIMIT && reader.stream_position()? < len {
            // Reads the first byte of the element ID.
            let first_byte = reader.read_u8()?;

            // Calculates the number of bytes used to represent the element ID.
            let number_of_bytes = first_byte.leading_zeros() + 1;
            if number_of_bytes > 4 {
                return Err(Error::new(ErrorKind::InvalidData, "invalid EBML ID"));
            }

            // Calculates the element ID value based on the number of bytes.
            let mut id = first_byte as u32;
            for _ in 1..number_of_bytes {
                let byte = reader.read_u8()?;
                id = (id << 8) | (byte as u32);
            }

            // Reads the first byte of the element size.
            let first_byte = reader.read_u8()?;

            // Calculates the number of bytes used to represent the element size.
            let number_of_bytes = first_byte.leading_zeros() + 1;
            if number_of_bytes > 8 {
                return Err(Error::new(ErrorKind::InvalidData, "invalid EBML size"));
            }

            // Calculates the element size value based on the number of bytes.
            let mut size = u64::from(first_byte & ((128 >> first_byte.leading_zeros()) - 1));
            for _ in 1..number_of_bytes {
                let byte = reader.read_u8()?;
                size = (size << 8) | (byte as u64);
            }

            // Checks the element ID.
            match id {
                EBML_ELEMENT_ID
                | SEGMENT_ELEMENT_ID
                | TRACKS_ELEMENT_ID
                | TRACK_ENTRY_ELEMENT_ID
                | VIDEO_ELEMENT_ID => {}
                DOC_TYPE_ELEMENT_ID => {
                    // Reads the DocType.
                    let doc_type =
                        reader.read_bytes(std::cmp::min(DOC_TYPE_LIMIT, size as usize))?;

                    // Checks the DocType.
                    if doc_type.starts_with(b"webm") {
                        return Ok(Self::Webm);
                    } else if !doc_type.starts_with(b"matroska") {
                        return Ok(Self::ExtensibleBinaryMetaLanguage);
                    }

                    // Skips the remaining size.
                    let remaining_size = size.saturating_sub(DOC_TYPE_LIMIT as u64);
                    reader.seek_relative(i64::try_from(remaining_size).map_err(|_| {
                        Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                    })?)?;
                }
                CODEC_ID_ELEMENT_ID => {
                    // Reads the Codec ID.
                    let codec_id =
                        reader.read_bytes(std::cmp::min(CODEC_ID_LIMIT, size as usize))?;

                    // Checks the Codec ID.
                    if codec_id.starts_with(b"A_") {
                        audio_track = true;
                    } else if codec_id.starts_with(b"V_") {
                        video_track = true;
                    } else if codec_id.starts_with(b"S_") {
                        subtitle_track = true;
                    }

                    // Skips the remaining size.
                    let remaining_size = size.saturating_sub(CODEC_ID_LIMIT as u64);
                    reader.seek_relative(i64::try_from(remaining_size).map_err(|_| {
                        Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                    })?)?;
                }
                STEREO_MODE_ELEMENT_ID => {
                    // Reads the StereoMode.
                    let stereo_mode = reader.read_u8()?;

                    // Checks the StereoMode.
                    if stereo_mode > 0 {
                        return Ok(Self::Matroska3dVideo);
                    }
                }
                CLUSTER_ELEMENT_ID => break,
                _ => {
                    // Seeks to the next element.
                    reader.seek_relative(i64::try_from(size).map_err(|_| {
                        Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                    })?)?;
                }
            }

            // Increments the element count.
            element_count += 1;
        }

        // Determines the file format based on the identified tracks.
        Ok(if video_track {
            Self::MatroskaVideo
        } else if audio_track {
            Self::MatroskaAudio
        } else if subtitle_track {
            Self::MatroskaSubtitles
        } else {
            Self::ExtensibleBinaryMetaLanguage
        })
    }

    /// Determines the file format from an EXE reader.
    #[cfg(feature = "reader-exe")]
    pub(crate) fn from_exe_reader<R: Read + Seek>(mut reader: R) -> Result<Self> {
        // Retrieves the stream length.
        let len = reader.seek(SeekFrom::End(0))?;

        // Reads the extended header address.
        reader.seek(SeekFrom::Start(60))?;
        let offset = reader.read_u32_le()?;

        // Checks that the offset value is not outside the stream's boundaries.
        if offset as u64 + 4 < len {
            // Seeks to the offset.
            reader.seek(SeekFrom::Start(offset as u64))?;

            // Reads the signature.
            let signature = reader.read_bytes(4)?;

            // Checks the signature.
            if &signature == b"PE\0\0" {
                // Reads the characteristics.
                reader.seek(SeekFrom::Current(18))?;
                let characteristics = reader.read_u16_le()?;

                // Checks the characteristics
                return Ok(if characteristics & 0x2000 == 0x2000 {
                    Self::DynamicLinkLibrary
                } else {
                    Self::PortableExecutable
                });
            } else if &signature[..2] == b"LE" || &signature[..2] == b"LX" {
                return Ok(Self::LinearExecutable);
            } else if &signature[..2] == b"NE" {
                return Ok(Self::NewExecutable);
            }
        }

        // Returns the default value.
        Ok(Self::MsDosExecutable)
    }

    /// Determines the file format of data compressed by gzip from their content.
    ///
    /// `bytes` is the beginning of the data.
    #[cfg(feature = "reader-gzip")]
    pub(crate) fn from_gzip(bytes: &[u8]) -> Option<Self> {
        // Maximum size of the content that is decompressed.
        const CONTENT_LIMIT: usize = 8192;

        // Skips the header, whose fields depend on its flags: extra data, whose size comes first,
        // then a name and a comment that a null byte ends, then a checksum.
        let flags = *bytes.get(3)?;
        let mut data = bytes.get(10..)?;
        if flags & 0x04 != 0 {
            data = data.get(2 + usize::from(data.u16_le_at(0)?)..)?;
        }
        for flag in [0x08, 0x10] {
            if flags & flag != 0 {
                data = data
                    .split_at(data.iter().position(|&byte| byte == 0)? + 1)
                    .1;
            }
        }
        if flags & 0x02 != 0 {
            data = data.get(2..)?;
        }

        // Determines the file format of the content, among the ones that are often compressed. The
        // first bytes are enough to leave out most of the others.
        let content = inflate(data, 16);
        if content.starts_with(b"BLENDER") {
            return Some(Self::Blender);
        } else if !content.contains(&b'<') {
            return None;
        }
        match Self::from_xml(&inflate(data, CONTENT_LIMIT)) {
            Self::Gnumeric => Some(Self::Gnumeric),
            Self::ScalableVectorGraphics => Some(Self::ScalableVectorGraphicsGzip),
            _ => None,
        }
    }

    /// Determines the file format from an HDF5 reader.
    ///
    /// `bytes` is the beginning of the data.
    #[cfg(feature = "reader-hdf5")]
    pub(crate) fn from_hdf5_reader<R: Read + Seek>(bytes: &[u8], mut reader: R) -> Result<Self> {
        // Signature of the superblock, which other data can precede.
        const SIGNATURE: &[u8] = b"\x89HDF\r\n\x1A\n";

        // Name of the group that a Bathymetric Attributed Grid holds.
        const BAG_GROUP: &[u8] = b"BAG_root";

        // Signature of an object header, followed by its version.
        const OBJECT_SIGNATURE: &[u8] = b"OHDR\x02";

        // Flags of an object that tracks and indexes the order in which its attributes are created.
        const CREATION_ORDER_FLAGS: u8 = 0x0C;

        // Searches for the name of the group, which comes first.
        if bytes[..bytes.len().min(1024)].holds(BAG_GROUP) {
            return Ok(Self::BathymetricAttributedGrid);
        }

        // Finds the address of the header of the root group, which depends on the version.
        let start = bytes.find(SIGNATURE).unwrap_or_default();
        let address = match bytes.get(start + 8) {
            Some(0) => bytes.u64_le_at(start + 64),
            Some(1) => bytes.u64_le_at(start + 68),
            _ => bytes.u64_le_at(start + 36),
        };

        // Checks the flags of the root group, which only the library of NetCDF sets.
        let offset = address.unwrap_or_default().saturating_add(start as u64);
        let header = read_at(bytes, &mut reader, offset, OBJECT_SIGNATURE.len() + 1)?;
        Ok(match header.strip_prefix(OBJECT_SIGNATURE) {
            Some([flags]) if flags & CREATION_ORDER_FLAGS == CREATION_ORDER_FLAGS => {
                Self::NetworkCommonDataForm
            }
            _ => Self::HierarchicalDataFormat5,
        })
    }

    /// Determines the file format from an ID3v2 reader.
    #[cfg(feature = "reader-id3v2")]
    pub(crate) fn from_id3v2_reader<R: Read + Seek>(mut reader: R) -> Result<Self> {
        // Maximum number of bytes after the tags that can be processed by the reader.
        const DATA_LIMIT: u64 = 64;

        // Maximum number of tags that can be processed by the reader.
        const TAG_LIMIT: usize = 64;

        // Iterates through the ID3v2 tags.
        let mut offset = 0;
        for _ in 0..TAG_LIMIT {
            // Reads first 10 bytes.
            reader.seek(SeekFrom::Start(offset))?;
            let buf = reader.read_bytes(10)?;

            // Checks for ID3 magic bytes.
            if &buf[..3] != b"ID3" {
                break;
            }

            // Decodes tag size.
            let tag_size = ((buf[6] as u64 & 0x7F) << 21)
                | ((buf[7] as u64 & 0x7F) << 14)
                | ((buf[8] as u64 & 0x7F) << 7)
                | (buf[9] as u64 & 0x7F);

            // Skips the tag, whose size includes the extended header but not the footer.
            offset += 10 + tag_size;

            // Skips the footer if present.
            let footer_present = (buf[5] & 0x10) != 0;
            if footer_present {
                offset += 10;
            }
        }

        // Reads the beginning of the data that follow the tags.
        reader.seek(SeekFrom::Start(offset))?;
        let mut buf = Vec::new();
        reader.take(DATA_LIMIT).read_to_end(&mut buf)?;

        // Determines the file format of these data, as long as they are audio ones.
        Ok(Self::from_signature(&buf)
            .filter(|fmt| fmt.kind() == crate::Kind::Audio)
            .unwrap_or(Self::Id3v2))
    }

    /// Determines the file format from a JPEG reader.
    ///
    /// `bytes` is the beginning of the data.
    #[cfg(feature = "reader-jpeg")]
    pub(crate) fn from_jpeg_reader<R: Read + Seek>(bytes: &[u8], mut reader: R) -> Result<Self> {
        // Maximum number of segments that can be processed by the reader.
        const SEGMENT_LIMIT: usize = 64;

        // Browses the segments that precede the compressed image.
        let mut offset = 2;
        for _ in 0..SEGMENT_LIMIT {
            let header = read_at(bytes, &mut reader, offset, 4)?;
            let size = header.u16_be_at(2).unwrap_or_default();
            match header[1] {
                // The first byte can be repeated before the marker.
                0xFF => {
                    offset += 1;
                    continue;
                }
                0xF7 => return Ok(Self::JpegLs),
                0xC0..=0xC3 | 0xC5..=0xC7 | 0xC9..=0xCB | 0xCD..=0xCF | 0xD9 | 0xDA => break,
                0xE2 => {
                    let segment =
                        read_at(bytes, &mut reader, offset + 4, size.max(2) as usize - 2)?;
                    if is_multi_picture_segment(&segment) == Some(true) {
                        return Ok(Self::MultiPictureFormat);
                    }
                }
                _ => {}
            }
            offset += 2 + u64::from(size);
        }
        Ok(Self::JointPhotographicExpertsGroup)
    }

    /// Determines the file format from an MP4 reader.
    #[cfg(feature = "reader-mp4")]
    pub(crate) fn from_mp4_reader<R: Read + Seek>(reader: R) -> Result<Self> {
        // Maximum number of boxes that can be processed by the reader.
        const BOX_LIMIT: usize = 256;

        // Creates a buffered reader.
        let mut reader = BufReader::new(reader);

        // Retrieves the stream length.
        let len = reader.seek(SeekFrom::End(0))?;

        // Rewinds to the beginning of the stream.
        reader.rewind()?;

        // Flags indicating the presence of audio, video and subtitle tracks.
        let mut audio_track = false;
        let mut video_track = false;
        let mut subtitle_track = false;

        // Iterates through boxes.
        let mut box_count = 0;
        while box_count < BOX_LIMIT && reader.stream_position()? < len {
            // Reads the box size.
            let size = reader.read_u32_be()?;

            // Reads the box type.
            let box_type = reader.read_bytes(4)?;

            // Handles the extended box size, which makes the header larger.
            let (size, header_size) = if size == 1 {
                (reader.read_u64_be()?, 16)
            } else if size == 0 {
                (len.saturating_sub(reader.stream_position()?) + 8, 8)
            } else {
                (size as u64, 8)
            };

            // Checks the box type.
            match box_type.as_slice() {
                b"moov" | b"trak" | b"mdia" => {}
                b"hdlr" if size >= header_size + 12 => {
                    // Reads the handler type.
                    reader.seek_relative(8)?;
                    let handler_type = reader.read_bytes(4)?;

                    // Checks the handler type.
                    match handler_type.as_slice() {
                        b"vide" => video_track = true,
                        b"soun" => audio_track = true,
                        b"sbtl" | b"subt" | b"text" => subtitle_track = true,
                        _ => {}
                    }

                    // Seeks to the next box.
                    let size = i64::try_from(size - header_size - 12).map_err(|_| {
                        Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                    })?;
                    reader.seek_relative(size)?;
                }
                _ if size >= header_size => {
                    // Seeks to the next box.
                    let size = i64::try_from(size - header_size).map_err(|_| {
                        Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                    })?;
                    reader.seek_relative(size)?;
                }
                _ => break,
            }

            // Increments the box count.
            box_count += 1;
        }

        // Determines the file format based on the identified tracks.
        Ok(if video_track {
            Self::Mpeg4Part14Video
        } else if audio_track {
            Self::Mpeg4Part14Audio
        } else if subtitle_track {
            Self::Mpeg4Part14Subtitles
        } else {
            Self::Mpeg4Part14
        })
    }

    /// Determines the file format from a PDF reader whose header does not start the data.
    ///
    /// `bytes` is the beginning of the data.
    #[cfg(feature = "reader-pdf")]
    pub(crate) fn from_late_pdf_reader<R: Read + Seek>(
        bytes: &[u8],
        mut reader: R,
    ) -> Result<Self> {
        // Marker of the end of the file.
        const EOF_MARKER: &[u8] = b"%%EOF";

        // Size of the parts of the file where Adobe Acrobat accepts the header and the marker.
        const SEARCH_LIMIT: u64 = 1024;

        // Searches for the header, which is followed by the version.
        let start = &bytes[..bytes.len().min(SEARCH_LIMIT as usize)];
        let version = start
            .find("%PDF-")
            .and_then(|index| start.get(index + 5..index + 8));
        if !matches!(version, Some([b'0'..=b'9', b'.', b'0'..=b'9'])) {
            return Err(Error::new(ErrorKind::InvalidData, "cannot find the header"));
        }

        // Searches for the marker, since a text can hold the header.
        let len = reader.seek(SeekFrom::End(0))?;
        reader.seek(SeekFrom::Start(len.saturating_sub(SEARCH_LIMIT)))?;
        let mut end = Vec::new();
        reader.by_ref().take(SEARCH_LIMIT).read_to_end(&mut end)?;
        if !end.holds(EOF_MARKER) {
            return Err(Error::new(ErrorKind::InvalidData, "cannot find the marker"));
        }
        Self::from_pdf_reader(reader)
    }

    /// Determines the file format from a PDF reader.
    #[cfg(feature = "reader-pdf")]
    pub(crate) fn from_pdf_reader<R: Read + Seek>(mut reader: R) -> Result<Self> {
        // Maximum number of bytes that can be processed by the reader (32 MB).
        const READ_LIMIT: usize = 33_554_432;

        // Size of each chunk to read (32 KB).
        const CHUNK_SIZE: usize = 32_768;

        // Size of overlap to keep between chunks.
        const OVERLAP_SIZE: usize = AI_MARKER.len() - 1;

        // Marker for the AI file format.
        const AI_MARKER: &[u8] = b"AIPrivateData";

        // Rewinds to the beginning of the stream plus the size of the PDF file format signature.
        reader.seek(SeekFrom::Start(5))?;

        // Creates a buffer to hold the chunk of data being read.
        let mut buf = [0; OVERLAP_SIZE + CHUNK_SIZE];

        // Reads the data from the stream in chunks.
        let mut total_nread = 0;
        while total_nread < READ_LIMIT {
            // Reads a chunk of the stream into the buffer.
            let nread = reader.read(&mut buf[OVERLAP_SIZE..])?;
            if nread == 0 {
                break;
            }

            // Determines the start index for searching the buffer.
            let start = if total_nread == 0 { OVERLAP_SIZE } else { 0 };

            // Checks if the buffer holds the AI file format marker.
            if buf[start..OVERLAP_SIZE + nread].holds(AI_MARKER) {
                return Ok(Self::AdobeIllustratorArtwork);
            }

            // Rotates the buffer to the right by the overlap size.
            buf[..OVERLAP_SIZE + nread].rotate_right(OVERLAP_SIZE);

            // Updates the total bytes read.
            total_nread += nread;
        }

        // Returns the default value.
        Ok(Self::PortableDocumentFormat)
    }

    /// Determines the file format from an RM reader.
    #[cfg(feature = "reader-rm")]
    pub(crate) fn from_rm_reader<R: Read + Seek>(reader: R) -> Result<Self> {
        // Maximum number of chunks that can be processed by the reader.
        const CHUNK_LIMIT: usize = 64;

        // Creates a buffered reader.
        let mut reader = BufReader::new(reader);

        // Reads the number of headers.
        reader.seek(SeekFrom::Start(14))?;
        let number_of_headers = reader.read_u32_be()?;

        // Flags indicating the presence of audio and video streams.
        let mut audio_stream = false;
        let mut video_stream = false;

        // Iterates through the chunks.
        for _ in 0..std::cmp::min(CHUNK_LIMIT, number_of_headers.saturating_sub(1) as usize) {
            // Reads the chunk type.
            let chunk_type = reader.read_bytes(4)?;

            // Reads the chunk size.
            let chunk_size = reader.read_u32_be()?;

            // Checks the chunk type.
            if &chunk_type == b"MDPR" {
                // Calculates the offset of the media properties.
                let offset = reader.stream_position()?;

                // Reads the size of the stream name.
                reader.seek_relative(32)?;
                let stream_name_size = reader.read_u8()?;

                // Skips the stream name.
                reader.seek_relative(i64::from(stream_name_size))?;

                // Reads the size of stream mime type.
                let mime_type_size = reader.read_u8()?;

                // Reads the mime type.
                let mime_type = reader.read_bytes(mime_type_size as usize)?;

                // Checks the mime type.
                if mime_type.starts_with(b"audio/") {
                    audio_stream = true;
                } else if mime_type.starts_with(b"video/") {
                    video_stream = true;
                }

                // Rewinds to the offset of the media properties.
                reader.seek(SeekFrom::Start(offset))?;
            }

            // Seeks to the next chunk.
            reader.seek_relative(
                i64::try_from(
                    (chunk_size as u64).checked_sub(8).ok_or_else(|| {
                        Error::new(ErrorKind::InvalidData, "arithmetic underflow")
                    })?,
                )
                .map_err(|_| Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX"))?,
            )?;
        }

        // Determines the file format based on the identified streams.
        Ok(if video_stream {
            Self::Realvideo
        } else if audio_stream {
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
    pub(crate) fn from_solidworks_reader<R: Read + Seek>(mut reader: R) -> Result<Self> {
        // Maximum size of the central directory that can be processed by the reader (1 MB).
        const DIRECTORY_LIMIT: u32 = 1 << 20;

        // Maximum size of the end of the file where the EOCD record is searched, since random data
        // follow it.
        const EOCD_SEARCH_LIMIT: u64 = 2048;

        // Size of the end of central directory (EOCD) record.
        const EOCD_SIZE: usize = 22;

        // Size of a central directory header, without its filename.
        const HEADER_SIZE: usize = 46;

        // Marker that follows the key.
        const MARKER: &[u8] = b"\0\0\0\x04";

        // Offset of the ZIP archive.
        const ZIP_OFFSET: u64 = 8;

        // Checks the marker.
        reader.seek(SeekFrom::Start(4))?;
        if reader.read_bytes(MARKER.len())? != MARKER {
            return Err(Error::new(ErrorKind::InvalidData, "invalid marker"));
        }

        // Reads the end of the file.
        let len = reader.seek(SeekFrom::End(0))?;
        let buf_offset = len.saturating_sub(EOCD_SEARCH_LIMIT);
        reader.seek(SeekFrom::Start(buf_offset))?;
        let buf = reader.read_bytes((len - buf_offset) as usize)?;

        // Searches for the EOCD record, the only one whose fields lead to its own offset.
        let (number_of_entries, directory_size, directory_offset) = buf
            .windows(EOCD_SIZE)
            .enumerate()
            .rev()
            .find_map(|(index, mut record)| {
                let _signature = record.read_u32_le().ok()?;
                let disk_numbers = record.read_u32_le().ok()?;
                let number_of_disk_entries = record.read_u16_le().ok()?;
                let number_of_entries = record.read_u16_le().ok()?;
                let size = record.read_u32_le().ok()?;
                let offset = ZIP_OFFSET + u64::from(record.read_u32_le().ok()?);
                (disk_numbers == 0
                    && number_of_entries != 0
                    && number_of_entries == number_of_disk_entries
                    && offset + u64::from(size) == buf_offset + index as u64)
                    .then_some((number_of_entries, size, offset))
            })
            .ok_or_else(|| Error::new(ErrorKind::InvalidData, "cannot find the EOCD"))?;

        // Reads the central directory.
        reader.seek(SeekFrom::Start(directory_offset))?;
        let directory = reader.read_bytes(directory_size.min(DIRECTORY_LIMIT) as usize)?;

        // Browses central directory headers.
        let mut directory = directory.as_slice();
        let mut definition = false;
        for _ in 0..number_of_entries {
            // Reads the lengths of the filename, of the extra field and of the file comment.
            let Some(mut lengths) = directory.get(28..HEADER_SIZE) else {
                break;
            };
            let filename_len = lengths.read_u16_le()? as usize;
            let extra_field_len = lengths.read_u16_le()? as usize;
            let file_comment_len = lengths.read_u16_le()? as usize;

            // Reads the filename, whose bytes have their halves swapped.
            let Some(filename) = directory.get(HEADER_SIZE..HEADER_SIZE + filename_len) else {
                break;
            };
            let filename: Vec<_> = filename.iter().map(|byte| byte.rotate_left(4)).collect();

            // Checks the filename.
            match filename.as_slice() {
                b"Contents/Definition" => definition = true,
                b"DWG/DWG_HEADER" | b"SheetPreviews/SheetNames" => {
                    return Ok(Self::SolidworksDrawing);
                }
                b"swXmlContents/COMPINSTANCETREE" => return Ok(Self::SolidworksAssembly),
                filename
                    if filename.starts_with(b"Contents/Config-")
                        && filename.ends_with(b"-MatesList") =>
                {
                    return Ok(Self::SolidworksAssembly);
                }
                _ => {}
            }

            // Goes to the next central directory header.
            let next = HEADER_SIZE + filename_len + extra_field_len + file_comment_len;
            directory = directory.get(next..).unwrap_or_default();
        }

        // Checks for the definition that every document has, since a part has nothing of its own.
        if !definition {
            return Err(Error::new(
                ErrorKind::InvalidData,
                "cannot find the definition",
            ));
        }
        Ok(Self::SolidworksPart)
    }

    /// Determines the file format from an SQLite 3 reader.
    ///
    /// `bytes` is the beginning of the data.
    #[cfg(feature = "reader-sqlite3")]
    pub(crate) fn from_sqlite3_reader<R: Read + Seek>(bytes: &[u8], mut reader: R) -> Result<Self> {
        // Marker for the Sketch file format.
        const SKETCH_MARKER: &[u8] = b"com.bohemiancoding.sketch3";

        // Size of the header of the database, at the beginning of its first page.
        const HEADER_SIZE: usize = 100;

        // Maximum number of pages of the schema that can be processed by the reader.
        const PAGE_LIMIT: usize = 8;

        // Checks if the first pages hold the Sketch file format marker.
        if bytes.holds(SKETCH_MARKER) {
            return Ok(Self::Sketch);
        }

        // Reads the size of the pages, where 1 stands for the only size that needs more bits.
        reader.seek(SeekFrom::Start(16))?;
        let page_size = match reader.read_u16_be()? {
            1 => 65_536,
            size => usize::from(size),
        };

        // Goes through the tree of the schema, whose root is the first page, looking for the tables
        // or the views that MBTiles requires.
        let mut page = vec![0; page_size];
        let mut page_numbers = vec![1];
        let (mut has_metadata, mut has_tiles) = (false, false);
        for _ in 0..PAGE_LIMIT {
            let Some(page_number) = page_numbers.pop() else {
                break;
            };
            let page_offset = u64::from(page_number).saturating_sub(1) * page_size as u64;
            reader.seek(SeekFrom::Start(page_offset))?;
            reader.read_exact(&mut page)?;

            // Reads the header of the page, which its last child ends in an interior page.
            let start = if page_number == 1 { HEADER_SIZE } else { 0 };
            let is_interior = page.get(start) == Some(&0x05);
            let cell_count = page.u16_be_at(start + 3).unwrap_or_default();
            let offsets = start + if is_interior { 12 } else { 8 };
            if is_interior {
                page_numbers.extend(page.u32_be_at(start + 8));
            }

            // Reads the cells, which give the other children or the objects of the schema.
            for index in 0..usize::from(cell_count) {
                let cell = page
                    .u16_be_at(offsets + index * 2)
                    .and_then(|offset| page.get(usize::from(offset)..))
                    .unwrap_or_default();
                if is_interior {
                    page_numbers.extend(cell.u32_be_at(0));
                } else {
                    let name = read_sqlite3_object_name(cell).unwrap_or_default();
                    has_metadata |= name == b"metadata";
                    has_tiles |= name == b"tiles";
                }
            }
            if has_metadata && has_tiles {
                return Ok(Self::Mbtiles);
            }
        }

        // Returns the default value.
        Ok(Self::Sqlite3)
    }

    /// Determines the file format from a TIFF reader.
    ///
    /// `bytes` is the beginning of the data.
    #[cfg(feature = "reader-tiff")]
    pub(crate) fn from_tiff_reader<R: Read + Seek>(bytes: &[u8], mut reader: R) -> Result<Self> {
        // Maximum number of directories that can be processed by the reader.
        const DIRECTORY_LIMIT: usize = 16;

        // Maximum number of entries of a directory that can be processed by the reader.
        const ENTRY_LIMIT: usize = 1024;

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
        let is_big_endian = bytes.starts_with(b"MM");
        let number = |bytes: &[u8]| read_number(bytes, is_big_endian);

        // Determines the sizes of the numbers, which are larger in BigTIFF.
        let is_big = bytes.get(2..4).map(number) == Some(43);
        let (count_size, offset_size) = if is_big { (8, 8) } else { (2, 4) };
        let entry_size = 4 + 2 * offset_size;

        // Browses the first directory, then the ones that it holds.
        let first_offset = read_at(bytes, &mut reader, offset_size as u64, offset_size)?;
        let mut offsets = vec![number(&first_offset)];
        let mut make = Vec::new();
        let mut fmt = Self::TagImageFileFormat;
        let (mut is_reduced, mut is_old_jpeg) = (false, false);
        let (mut has_sensor, mut has_first_sensor) = (false, false);
        for index in 0..DIRECTORY_LIMIT {
            let Some(&offset) = offsets.get(index) else {
                break;
            };

            // Reads the entries. Some offsets are the ones of sensor data instead of a directory.
            let entries = read_at(bytes, &mut reader, offset, count_size).and_then(|count| {
                let size = (number(&count) as usize).min(ENTRY_LIMIT) * entry_size;
                read_at(bytes, &mut reader, offset + count_size as u64, size)
            });
            let entries = match entries {
                Err(error) if index == 0 => return Err(error),
                entries => entries.unwrap_or_default(),
            };
            for entry in entries.chunks_exact(entry_size) {
                // Reads the value, which is at an offset when the entry is too small for it.
                let value_size = match number(&entry[2..4]) {
                    3 => 2,
                    4 | 13 => 4,
                    16 | 18 => 8,
                    _ => 1,
                };
                let count = number(&entry[4..4 + offset_size]) as usize;
                let size = count.min(VALUE_LIMIT) * value_size;
                let value = &entry[4 + offset_size..];
                let mut read_value = || match value.get(..size) {
                    Some(value) => value.to_vec(),
                    None => read_at(bytes, &mut reader, number(value), size).unwrap_or_default(),
                };

                // Checks the tag.
                match number(&entry[..2]) {
                    DNG_VERSION_TAG if index == 0 => return Ok(Self::DigitalNegative),
                    NEW_SUBFILE_TYPE_TAG if index == 0 => {
                        is_reduced = number(&read_value()) == REDUCED_IMAGE;
                    }
                    COMPRESSION_TAG if index == 0 => {
                        is_old_jpeg = number(&read_value()) == OLD_JPEG_COMPRESSION;
                    }
                    MAKE_TAG if index == 0 => make = read_value(),
                    KODAK_TAG if index == 0 => fmt = Self::KodakDigitalCamera,
                    LEAF_TAG if index == 0 => fmt = Self::LeafMosaic,
                    tag if index == 0 && HASSELBLAD_TAGS.contains(&tag) => {
                        fmt = Self::FlexibleFileFormat;
                    }
                    PHOTOMETRIC_INTERPRETATION_TAG => {
                        has_sensor |= SENSOR_INTERPRETATIONS.contains(&number(&read_value()));
                    }
                    CFA_PATTERN_TAG => has_sensor = true,
                    SUB_DIRECTORIES_TAG if value_size > 1 => {
                        offsets.extend(read_value().chunks_exact(value_size).map(number));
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
        Ok(if has_sensor && is_made_by("NIKON") {
            Self::NikonElectronicFile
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
            Self::HasselbladRaw
        } else if has_sensor && is_made_by("Kodak") {
            Self::KodakDigitalCameraRaw
        } else if has_sensor
            && make
                .get(..13)
                .is_some_and(|make| make.eq_ignore_ascii_case(b"EASTMAN KODAK"))
        {
            Self::KodakDigitalCamera
        } else {
            Self::TagImageFileFormat
        })
    }

    /// Determines the file format from a ZIP reader.
    #[cfg(feature = "reader-zip")]
    pub(crate) fn from_zip_reader<R: Read + Seek>(mut reader: R) -> Result<Self> {
        // Maximum number of entries that can be processed by the reader.
        const ENTRY_LIMIT: u64 = 16384;

        // Size of the header of an entry of the central directory, without its variable fields.
        const ENTRY_HEADER_SIZE: usize = 46;

        // Signature of the ZIP64 end of central directory locator.
        const EOCD64_LOCATOR_SIGNATURE: &[u8] = b"PK\x06\x07";

        // Signature of the end of central directory record.
        const EOCD_SIGNATURE: &[u8] = b"PK\x05\x06";

        // Size of the ZIP64 end of central directory locator.
        const EOCD64_LOCATOR_SIZE: usize = 20;

        // Maximum size of the end of central directory record.
        const EOCD_MAX_SIZE: usize = EOCD_MIN_SIZE + u16::MAX as usize;

        // Minimum size of the end of central directory record.
        const EOCD_MIN_SIZE: usize = 22;

        // Retrieves the stream length.
        let len = reader.seek(SeekFrom::End(0))?;

        // Searches for the end of central directory record, which few archives follow by a comment,
        // and for the ZIP64 locator that can precede it.
        let mut end = Vec::new();
        let mut eocd_index = None;
        for size in [EOCD_MIN_SIZE, EOCD_MAX_SIZE] {
            let size = len.min((EOCD64_LOCATOR_SIZE + size) as u64);
            reader.seek(SeekFrom::Start(len - size))?;
            end = reader.read_bytes(size as usize)?;
            eocd_index = end
                .rfind(EOCD_SIGNATURE)
                .filter(|index| end.len() - index >= EOCD_MIN_SIZE);
            if eocd_index.is_some() {
                break;
            }
        }
        let eocd_index =
            eocd_index.ok_or_else(|| Error::new(ErrorKind::InvalidData, "cannot find the EOCD"))?;
        let locator = end[..eocd_index]
            .last_chunk::<EOCD64_LOCATOR_SIZE>()
            .filter(|locator| locator.starts_with(EOCD64_LOCATOR_SIGNATURE));

        // Reads the number of entries and the start of central directory offset.
        let (number_of_entries, socd_offset) = if let Some(locator) = locator {
            let eocd64_offset = locator.u64_le_at(8).unwrap_or_default();
            reader.seek(SeekFrom::Start(eocd64_offset.checked_add(32).ok_or_else(
                || Error::new(ErrorKind::InvalidData, "arithmetic overflow"),
            )?))?;
            let number_of_entries = reader.read_u64_le()?;
            reader.seek(SeekFrom::Current(8))?;
            (number_of_entries, reader.read_u64_le()?)
        } else {
            let eocd = &end[eocd_index..];
            (
                eocd.u16_le_at(10).unwrap_or_default().into(),
                eocd.u32_le_at(16).unwrap_or_default().into(),
            )
        };

        // Seeks to the start of central directory.
        let mut reader = BufReader::new(reader);
        reader.seek(SeekFrom::Start(socd_offset))?;

        // Sets the default value.
        let mut fmt = Self::Zip;

        // Flags indicating the presence of files that tell the format of an Open Container Format
        // package, unless its media type is known.
        let mut has_media_type = false;
        let mut container = false;
        let mut package = false;
        let mut score = false;

        // Browses central directory headers.
        let mut filename = Vec::new();
        for _ in 0..number_of_entries.min(ENTRY_LIMIT) {
            // Reads the header, whose variable fields are the filename, an extra field and a comment.
            let mut header = [0; ENTRY_HEADER_SIZE];
            reader.read_exact(&mut header)?;
            let u16_at = |offset| header.u16_le_at(offset).unwrap_or_default();
            let u32_at = |offset| header.u32_le_at(offset).unwrap_or_default();
            let compression_method = u16_at(10);
            let compressed_size = u32_at(20);
            let filename_len = u16_at(28);
            let extra_field_len = u16_at(30);
            let file_comment_len = u16_at(32);
            let offset = u32_at(42);

            // Reads the filename.
            filename.resize(filename_len.into(), 0);
            reader.read_exact(&mut filename)?;
            let filename = String::from_utf8_lossy(&filename);

            // Checks the filename.
            match filename.as_ref() {
                "AndroidManifest.xml" => return Ok(Self::AndroidPackage),
                "AppManifest.xaml" => return Ok(Self::Xap),
                "AppxManifest.xml" => return Ok(Self::WindowsAppPackage),
                "AppxMetadata/AppxBundleManifest.xml" => return Ok(Self::WindowsAppBundle),
                "BundleConfig.pb" => return Ok(Self::AndroidAppBundle),
                "DOMDocument.xml" => return Ok(Self::FlashCs5Project),
                "META-INF/AIR/application.xml" => return Ok(Self::AdobeIntegratedRuntime),
                "META-INF/MANIFEST.MF" => fmt = Self::JavaArchive,
                "META-INF/application.xml" => return Ok(Self::EnterpriseApplicationArchive),
                "META-INF/container.xml" => container = true,
                "META-INF/mozilla.rsa" => return Ok(Self::Xpinstall),
                "canvas.fig" => return Ok(Self::FigmaDesign),
                "content/riffData.cdr" => return Ok(Self::CoreldrawDrawing),
                "document.json" => return Ok(Self::Sketch43),
                "extension.vsixmanifest" => return Ok(Self::MicrosoftVisualStudioExtension),
                "index.apxl" | "index.apxl.gz" | "presentation.apxl" | "presentation.apxl.gz" => {
                    return Ok(Self::AppleKeynote);
                }
                "install.rdf" => return Ok(Self::Xpinstall),
                "xl/workbook.bin" => return Ok(Self::MicrosoftExcelBinaryWorkbook),
                "xl/workbook.xml" => return Ok(Self::OfficeOpenXmlSpreadsheet),
                "Index.zip"
                | "Index/Document.iwa"
                | "META-INF/manifest.xml"
                | "index.xml"
                | "mimetype" => {
                    // Reads the beginning of the file, then goes back to the central directory.
                    let position = reader.stream_position()?;
                    let data = Self::read_zip_file(
                        &mut reader,
                        offset.into(),
                        compressed_size as usize,
                        compression_method,
                    )?;
                    reader.seek(SeekFrom::Start(position))?;

                    // Checks its content.
                    let text = String::from_utf8_lossy(&data);
                    let content_fmt = match filename.as_ref() {
                        "Index.zip" => from_nested_iwork_document(&data),
                        "Index/Document.iwa" => from_iwork_document(&data),
                        "mimetype" => {
                            has_media_type = true;
                            Self::from_zip_media_type(text.trim())
                        }
                        "index.xml" if text.contains("<ls:document") => Some(Self::AppleNumbers),
                        "index.xml" if text.contains("<sl:document") => Some(Self::ApplePages),
                        _ => text
                            .split_once("manifest:media-type=\"")
                            .and_then(|(_, text)| text.split_once('"'))
                            .and_then(|(media_type, _)| Self::from_zip_media_type(media_type)),
                    };
                    if let Some(fmt) = content_fmt {
                        return Ok(fmt);
                    }
                }
                _ => {
                    if filename.ends_with(".amf") && !filename.contains('/') {
                        return Ok(Self::AdditiveManufacturingFormat);
                    } else if filename.starts_with("Fusion[Active]/") {
                        return Ok(Self::Autodesk123d);
                    } else if filename.starts_with("circuitdiagram/") {
                        return Ok(Self::CircuitDiagramDocument);
                    } else if filename.starts_with("dwf/") {
                        return Ok(Self::DesignWebFormatXps);
                    } else if filename.ends_with(".fb2") && !filename.contains('/') {
                        return Ok(Self::FictionbookZip);
                    } else if filename.starts_with("FusionAssetName") {
                        return Ok(Self::Fusion360);
                    } else if filename.starts_with("Payload/") && filename.contains(".app/") {
                        return Ok(Self::IosAppStorePackage);
                    } else if filename.ends_with(".kml") && !filename.contains('/') {
                        return Ok(Self::KeyholeMarkupLanguageZip);
                    } else if filename.starts_with("word/") {
                        return Ok(Self::OfficeOpenXmlDocument);
                    } else if filename.starts_with("visio/") {
                        return Ok(Self::OfficeOpenXmlDrawing);
                    } else if filename.starts_with("ppt/") {
                        return Ok(Self::OfficeOpenXmlPresentation);
                    } else if filename.starts_with("xl/") {
                        fmt = Self::OfficeOpenXmlSpreadsheet;
                    } else if filename.starts_with("Documents/") && filename.ends_with(".fpage") {
                        return Ok(Self::Openxps);
                    } else if filename.starts_with("SpaceClaim/") {
                        return Ok(Self::SpaceclaimDocument);
                    } else if filename.starts_with("3D/") && filename.ends_with(".model") {
                        return Ok(Self::ThreeDimensionalManufacturingFormat);
                    } else if (filename.ends_with(".usd")
                        || filename.ends_with(".usda")
                        || filename.ends_with(".usdc"))
                        && !filename.contains('/')
                    {
                        return Ok(Self::UniversalSceneDescriptionZip);
                    } else if filename.starts_with("WEB-INF/") {
                        return Ok(Self::WebApplicationArchive);
                    } else if filename.ends_with(".opf") {
                        package = true;
                    } else if (filename.ends_with(".musicxml") || filename.ends_with(".xml"))
                        && !filename.contains('/')
                    {
                        score = true;
                    }
                }
            }

            // Skips the other variable fields.
            reader.seek_relative(i64::from(extra_field_len) + i64::from(file_comment_len))?;
        }

        // Checks the files of an Open Container Format package without media type.
        Ok(if container && package && !has_media_type {
            Self::ElectronicPublication
        } else if container && score && !has_media_type {
            Self::MusicxmlZip
        } else {
            fmt
        })
    }

    /// Reads the beginning of a file from a ZIP reader, from the offset of its local file header.
    #[cfg(feature = "reader-zip")]
    fn read_zip_file<R: Read + Seek>(
        mut reader: R,
        offset: u64,
        compressed_size: usize,
        compression_method: u16,
    ) -> Result<Vec<u8>> {
        // Maximum size of the data that are read.
        const DATA_LIMIT: usize = 2048;

        // Reads the filename length and the extra field length.
        reader.seek(SeekFrom::Start(offset + 26))?;
        let filename_len = reader.read_u16_le()?;
        let extra_field_len = reader.read_u16_le()?;

        // Reads the data, and decompresses them if needed.
        reader.seek(SeekFrom::Current(
            i64::from(filename_len) + i64::from(extra_field_len),
        ))?;
        let data = reader.read_bytes(compressed_size.min(DATA_LIMIT))?;
        Ok(match compression_method {
            0 => data,
            8 => inflate(&data, DATA_LIMIT),
            _ => Vec::new(),
        })
    }

    /// Determines the file format from the media type that a ZIP archive holds.
    #[cfg(feature = "reader-zip")]
    fn from_zip_media_type(media_type: &str) -> Option<Self> {
        Some(match media_type {
            "application/epub+zip" => Self::ElectronicPublication,
            "application/hwp+zip" => Self::HangulWordProcessorXml,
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
            "application/vnd.oasis.opendocument.text-master" => Self::OpendocumentTextMaster,
            "application/vnd.oasis.opendocument.text-master-template" => {
                Self::OpendocumentTextMasterTemplate
            }
            "application/vnd.oasis.opendocument.text-template" => Self::OpendocumentTextTemplate,
            "application/vnd.recordare.musicxml" => Self::MusicxmlZip,
            "application/vnd.sun.xml.calc" => Self::SunXmlCalc,
            "application/vnd.sun.xml.calc.template" => Self::SunXmlCalcTemplate,
            "application/vnd.sun.xml.draw" => Self::SunXmlDraw,
            "application/vnd.sun.xml.draw.template" => Self::SunXmlDrawTemplate,
            "application/vnd.sun.xml.impress" => Self::SunXmlImpress,
            "application/vnd.sun.xml.impress.template" => Self::SunXmlImpressTemplate,
            "application/vnd.sun.xml.math" => Self::SunXmlMath,
            "application/vnd.sun.xml.writer" => Self::SunXmlWriter,
            "application/vnd.sun.xml.writer.global" => Self::SunXmlWriterGlobal,
            "application/vnd.sun.xml.writer.template" => Self::SunXmlWriterTemplate,
            "application/x-ibooks+zip" => Self::AppleIbooks,
            "application/x-vnd.corel.draw.document+zip"
            | "application/x-vnd.corel.zcf.draw.document+zip" => Self::CoreldrawDrawing,
            "image/openraster" => Self::Openraster,
            _ => return None,
        })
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
fn from_iwork_document(data: &[u8]) -> Option<crate::FileFormat> {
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
        ([0x08, 0x90, 0x4E, ..], _) => Some(crate::FileFormat::ApplePages),
        ([0x08, 0x01, ..], 0x0A) => Some(crate::FileFormat::AppleNumbers),
        ([0x08, 0x01, ..], 0x12) => Some(crate::FileFormat::AppleKeynote),
        _ => None,
    }
}

/// Determines which application made an iWork document whose files are in another archive.
///
/// `data` is the beginning of this archive, which starts with the main file.
#[cfg(feature = "reader-zip")]
fn from_nested_iwork_document(data: &[u8]) -> Option<crate::FileFormat> {
    let filename_len = usize::from(data.u16_le_at(26)?);
    let extra_field_len = usize::from(data.u16_le_at(28)?);
    let (filename, data) = data.get(30..)?.split_at_checked(filename_len)?;
    from_iwork_document(data.get(extra_field_len..)?).filter(|_| filename == b"Index/Document.iwa")
}

/// Reads the name of a table, or of another object, from a cell of the schema of an SQLite database.
///
/// Its characters are the ones of ASCII, whatever the encoding of the database.
#[cfg(feature = "reader-sqlite3")]
fn read_sqlite3_object_name(cell: &[u8]) -> Option<Vec<u8>> {
    // Skips the size of the record and its identifier.
    let (_, cell) = read_sqlite3_integer(cell)?;
    let (_, record) = read_sqlite3_integer(cell)?;

    // Reads the sizes of the header, of the type of the object and of its name.
    let (header_size, header) = read_sqlite3_integer(record)?;
    let (type_size, header) = read_sqlite3_integer(header)?;
    let (name_size, _) = read_sqlite3_integer(header)?;
    let text_size = |size: u64| usize::try_from(size.checked_sub(13)? / 2).ok();

    // Reads the name, which follows the type.
    let start = usize::try_from(header_size)
        .ok()?
        .checked_add(text_size(type_size)?)?;
    let name = record.get(start..)?.get(..text_size(name_size)?)?;
    Some(name.iter().copied().filter(|&byte| byte != 0).collect())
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
