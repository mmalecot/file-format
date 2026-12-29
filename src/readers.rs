//! Format-specific deep readers for accurate file format identification.
//!
//! When a file's magic-byte signature matches a container format (e.g. ZIP, CFB, EBML), these
//! readers inspect the internal structure of the file to determine the exact format. Each reader
//! is gated behind a corresponding `reader-*` feature flag.

use std::io::*;

impl crate::FileFormat {
    /// Dispatches to the appropriate format-specific reader based on the initial signature match.
    #[inline]
    pub(crate) fn from_fmt_reader<R: Read + Seek>(
        fmt: Self,
        #[allow(unused_variables)] reader: R,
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
            #[cfg(feature = "reader-id3v2")]
            Self::Id3v2 => Self::from_id3v2_reader(reader)?,
            #[cfg(feature = "reader-mp4")]
            Self::Mpeg4Part14 => Self::from_mp4_reader(reader)?,
            #[cfg(feature = "reader-pdf")]
            Self::PortableDocumentFormat => Self::from_pdf_reader(reader)?,
            #[cfg(feature = "reader-rm")]
            Self::Realmedia => Self::from_rm_reader(reader)?,
            #[cfg(feature = "reader-sqlite3")]
            Self::Sqlite3 => Self::from_sqlite3_reader(reader)?,
            #[cfg(feature = "reader-xml")]
            Self::Atom
            | Self::ExtensibleMarkupLanguage
            | Self::SimpleObjectAccessProtocol
            | Self::TiledMapXml
            | Self::TimedTextMarkupLanguage
            | Self::XmlShareablePlaylistFormat => Self::from_xml_reader(reader)?,
            #[cfg(feature = "reader-zip")]
            Self::Zip => Self::from_zip_reader(reader)?,
            _ => fmt,
        })
    }

    /// Falls back to generic detection (e.g. plain-text heuristics) when no signature matched or
    /// the format-specific reader failed.
    #[inline]
    pub(crate) fn from_generic_reader<R: Read + Seek>(
        #[allow(unused_mut, unused_variables)] mut reader: R,
    ) -> Self {
        #[cfg(feature = "reader-dmg")]
        if let Ok(fmt) = Self::from_dmg_reader(&mut reader) {
            return fmt;
        }

        #[cfg(feature = "reader-zip")]
        if let Ok(fmt) = Self::from_solidworks_reader(&mut reader) {
            return fmt;
        }

        #[cfg(feature = "reader-txt")]
        {
            Self::from_txt_reader(reader).unwrap_or_default()
        }
        #[cfg(not(feature = "reader-txt"))]
        {
            Self::default()
        }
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
        reader.seek(SeekFrom::Current(2))?;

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
                    reader.seek(SeekFrom::Current(
                        i64::try_from(size.checked_sub(40).ok_or_else(|| {
                            Error::new(ErrorKind::InvalidData, "arithmetic underflow")
                        })?)
                        .map_err(|_| {
                            Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                        })?,
                    ))?;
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
                        reader.seek(SeekFrom::Current(
                            i64::try_from(remaining_len as u64 + 2).map_err(|_| {
                                Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                            })?,
                        ))?;
                        let len = reader.read_u16_le()?;

                        // Seeks to the next content descriptor.
                        reader.seek(SeekFrom::Current(i64::from(len)))?;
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
                    reader.seek(SeekFrom::Current(
                        i64::try_from(size.checked_sub(24).ok_or_else(|| {
                            Error::new(ErrorKind::InvalidData, "arithmetic underflow")
                        })?)
                        .map_err(|_| {
                            Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                        })?,
                    ))?;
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
                if holds("MatOST") {
                    Self::MicrosoftWorksWordProcessor
                } else if holds("WksSSWorkBook") {
                    Self::MicrosoftWorks6Spreadsheet
                } else if holds("WordDocument") {
                    Self::MicrosoftWordDocument
                } else if holds("PowerPoint Document") {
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

        // Browses the chain of directory sectors.
        let mut directory = Vec::new();
        let mut location = first_directory_sector_location;
        while directory.len() < ENTRY_LIMIT * ENTRY_SIZE && location <= LOCATION_LIMIT {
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
        let mut names = Vec::new();
        let mut indexes = Vec::new();
        if let Some(root) = directory.chunks_exact(ENTRY_SIZE).next() {
            indexes.push(index_at(root, 76));
        }
        while let Some(index) = indexes.pop() {
            // Retrieves the entry, which is absent at the end of a branch.
            let Some(entry) = directory.chunks_exact(ENTRY_SIZE).nth(index) else {
                continue;
            };

            // Stops at the limit, since the tree of a malformed file can be endless.
            if names.len() == ENTRY_LIMIT {
                break;
            }

            // Reads the name, which is encoded in UTF-16 and ends with a null character.
            let units: Vec<_> = entry[..64]
                .chunks_exact(2)
                .map(|unit| u16::from_le_bytes([unit[0], unit[1]]))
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

        // Size of the trailer.
        const TRAILER_SIZE: i64 = 512;

        // Seeks to the trailer, since the beginning of the file is the one of its content, which
        // can be compressed in several ways.
        reader.seek(SeekFrom::End(-TRAILER_SIZE))?;

        // Checks the signature.
        if reader.read_bytes(TRAILER_SIGNATURE.len())? != TRAILER_SIGNATURE {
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
                    reader.seek(SeekFrom::Current(i64::try_from(remaining_size).map_err(
                        |_| Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX"),
                    )?))?;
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
                    reader.seek(SeekFrom::Current(i64::try_from(remaining_size).map_err(
                        |_| Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX"),
                    )?))?;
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
                    reader.seek(SeekFrom::Current(i64::try_from(size).map_err(|_| {
                        Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX")
                    })?))?;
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

            // Handles the extended box size.
            let size = if size == 1 {
                reader.read_u64_be()?
            } else if size == 0 {
                len.saturating_sub(reader.stream_position()?) + 8
            } else {
                size as u64
            };

            // Checks the box type.
            match box_type.as_slice() {
                b"moov" | b"trak" | b"mdia" => {}
                b"hdlr" if size >= 20 => {
                    // Reads the handler type.
                    reader.seek(SeekFrom::Current(8))?;
                    let handler_type = reader.read_bytes(4)?;

                    // Checks the handler type.
                    match handler_type.as_slice() {
                        b"vide" => video_track = true,
                        b"soun" => audio_track = true,
                        b"sbtl" | b"subt" | b"text" => subtitle_track = true,
                        _ => {}
                    }

                    // Seeks to the next box.
                    reader.seek(SeekFrom::Current(i64::try_from(size - 20).map_err(
                        |_| Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX"),
                    )?))?;
                }
                _ if size >= 8 => {
                    // Seeks to the next box.
                    reader.seek(SeekFrom::Current(i64::try_from(size - 8).map_err(
                        |_| Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX"),
                    )?))?;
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
                reader.seek(SeekFrom::Current(32))?;
                let stream_name_size = reader.read_u8()?;

                // Skips the stream name.
                reader.seek(SeekFrom::Current(i64::from(stream_name_size)))?;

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
            reader.seek(SeekFrom::Current(
                i64::try_from(
                    (chunk_size as u64).checked_sub(8).ok_or_else(|| {
                        Error::new(ErrorKind::InvalidData, "arithmetic underflow")
                    })?,
                )
                .map_err(|_| Error::new(ErrorKind::InvalidData, "value exceeds i64::MAX"))?,
            ))?;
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

    /// Determines the file format from a SQLite 3 reader.
    #[cfg(feature = "reader-sqlite3")]
    pub(crate) fn from_sqlite3_reader<R: Read + Seek>(mut reader: R) -> Result<Self> {
        // Marker for the Sketch file format.
        const SKETCH_MARKER: &[u8] = b"com.bohemiancoding.sketch3";

        // Rewinds to the beginning of the stream plus the size of the SQLite 3 file format header.
        reader.seek(SeekFrom::Start(100))?;

        // Creates and fills a buffer.
        let mut buf = [0; 32_768];
        let nread = reader.read(&mut buf)?;

        // Checks if the buffer holds the Sketch file format marker.
        if buf[..nread].holds(SKETCH_MARKER) {
            return Ok(Self::Sketch);
        }

        // Returns the default value.
        Ok(Self::Sqlite3)
    }

    /// Determines the file format from a TXT reader.
    #[cfg(feature = "reader-txt")]
    pub(crate) fn from_txt_reader<R: Read + Seek>(reader: R) -> Result<Self> {
        // Maximum number of lines that can be processed by the reader.
        const LINE_LIMIT: usize = 16;

        // Maximum number of bytes that can be processed by the reader (64 KB).
        const READ_LIMIT: u64 = 65_536;

        // Creates a buffered reader.
        let mut reader = BufReader::new(reader);

        // Rewinds to the beginning of the stream.
        reader.rewind()?;

        // Determines if the reader contains only ASCII/UTF-8-encoded text by checking the first
        // lines for control characters other than whitespaces.
        let mut reader = reader.take(READ_LIMIT);
        let mut line = Vec::new();
        for _ in 0..LINE_LIMIT {
            // Reads the line.
            line.clear();
            if reader.read_until(b'\n', &mut line)? == 0 {
                break;
            }

            // Decodes the line, without its last character when the end of the data cuts it.
            let text = std::str::from_utf8(&line)
                .or_else(|error| match error.error_len() {
                    None => std::str::from_utf8(&line[..error.valid_up_to()]),
                    Some(_) => Err(error),
                })
                .map_err(|error| Error::new(ErrorKind::InvalidData, error))?;

            // Checks the characters.
            if text
                .chars()
                .any(|char| char.is_control() && !char.is_whitespace())
            {
                return Err(Error::new(ErrorKind::InvalidData, "invalid characters"));
            }
        }

        // Returns the default value.
        Ok(Self::PlainText)
    }

    /// Determines the file format from an XML reader.
    #[cfg(feature = "reader-xml")]
    pub(crate) fn from_xml_reader<R: Read + Seek>(mut reader: R) -> Result<Self> {
        // Rewinds to the beginning of the stream.
        reader.rewind()?;

        // Creates and fills a buffer.
        let mut buf = [0; 8192];
        let nread = reader.read(&mut buf)?;
        let mut buf = &buf[..nread];

        // Searches for the tag of the root element.
        let tag = loop {
            // Skips everything before the next markup.
            let Some(start) = buf.find("<") else {
                return Ok(Self::ExtensibleMarkupLanguage);
            };
            buf = &buf[start..];

            // Skips instructions, comments and declarations, but not what a document type contains.
            let end = if buf.starts_with(b"<?") {
                "?>"
            } else if buf.starts_with(b"<!--") {
                "-->"
            } else if buf.starts_with(b"<!") {
                "!"
            } else {
                break &buf[1..buf.find(">").unwrap_or(buf.len())];
            };
            let Some(end) = buf.find(end) else {
                return Ok(Self::ExtensibleMarkupLanguage);
            };
            buf = &buf[end + 1..];
        };

        // Retrieves the name of the root element and its namespace.
        let name = tag
            .split(|byte| byte.is_ascii_whitespace() || *byte == b'/')
            .next()
            .unwrap_or_default();
        let (prefix, name) = match name.iter().position(|&byte| byte == b':') {
            Some(index) => (&name[..index], &name[index + 1..]),
            None => (Default::default(), name),
        };
        let namespace = Self::find_xml_namespace(tag, prefix);

        // Determines the file format based on the root element.
        Ok(match name {
            b"abiword" | b"awml" if tag.holds("template=\"true\"") => Self::AbiwordTemplate,
            b"abiword" | b"awml" => Self::Abiword,
            b"amf" => Self::AdditiveManufacturingFormat,
            b"ASX" | b"Asx" | b"asx" => Self::AdvancedStreamRedirector,
            b"feed"
                if namespace == b"http://www.w3.org/2005/Atom"
                    || namespace == b"http://purl.org/atom/ns#" =>
            {
                Self::Atom
            }
            b"COLLADA" => Self::CollaborativeDesignActivity,
            b"mxfile" | b"mxGraphModel" => Self::DrawIo,
            b"X3D" => Self::Extensible3d,
            b"stylesheet" | b"transform"
                if namespace == b"http://www.w3.org/1999/XSL/Transform" =>
            {
                Self::ExtensibleStylesheetLanguageTransformations
            }
            b"FictionBook" => Self::Fictionbook,
            b"gpx" => Self::GpsExchangeFormat,
            b"html" => Self::HypertextMarkupLanguage,
            b"kml" => Self::KeyholeMarkupLanguage,
            b"math" => Self::MathematicalMarkupLanguage,
            b"MPD" => Self::MpegDashMpd,
            b"score-partwise" | b"score-timewise" => Self::Musicxml,
            b"rss" => Self::ReallySimpleSyndication,
            b"SVG" | b"svg" => Self::ScalableVectorGraphics,
            b"Envelope"
                if namespace == b"http://schemas.xmlsoap.org/soap/envelope/"
                    || namespace == b"http://www.w3.org/2003/05/soap-envelope" =>
            {
                Self::SimpleObjectAccessProtocol
            }
            b"map" if tag.holds("orientation=") => Self::TiledMapXml,
            b"tileset" => Self::TiledTilesetXml,
            b"tt" if namespace.starts_with(b"http://www.w3.org/ns/ttml") => {
                Self::TimedTextMarkupLanguage
            }
            b"TrainingCenterDatabase" => Self::TrainingCenterXml,
            b"UOF" if tag.holds("vnd.uof.presentation") => Self::UniformOfficeFormatPresentation,
            b"UOF" if tag.holds("vnd.uof.spreadsheet") => Self::UniformOfficeFormatSpreadsheet,
            b"UOF" if tag.holds("vnd.uof.text") => Self::UniformOfficeFormatText,
            b"USFSubtitles" => Self::UniversalSubtitleFormat,
            b"xliff" => Self::XmlLocalizationInterchangeFileFormat,
            b"playlist" if namespace == b"http://xspf.org/ns/0/" => {
                Self::XmlShareablePlaylistFormat
            }
            b"CityModel" | b"FeatureCollection" if tag.holds("http://www.opengis.net/gml") => {
                Self::GeographyMarkupLanguage
            }
            _ if namespace.starts_with(b"http://www.opengis.net/gml") => {
                Self::GeographyMarkupLanguage
            }
            _ => Self::ExtensibleMarkupLanguage,
        })
    }

    /// Finds the namespace that a tag declares for a prefix, which is empty for the default one.
    #[cfg(feature = "reader-xml")]
    fn find_xml_namespace<'a>(mut tag: &'a [u8], prefix: &[u8]) -> &'a [u8] {
        let attribute = match prefix {
            b"" => b"xmlns".to_vec(),
            _ => [b"xmlns:", prefix].concat(),
        };
        while let Some(index) = tag.find(&attribute) {
            // Checks that the attribute ends there, then reads its value between quotes.
            tag = &tag[index + attribute.len()..];
            if let Some(value) = tag.trim_ascii_start().strip_prefix(b"=") {
                if let [quote @ (b'"' | b'\''), value @ ..] = value.trim_ascii_start() {
                    return value.split(|byte| byte == quote).next().unwrap_or_default();
                }
            }
        }
        Default::default()
    }

    /// Determines the file format from a ZIP reader.
    #[cfg(feature = "reader-zip")]
    pub(crate) fn from_zip_reader<R: Read + Seek>(reader: R) -> Result<Self> {
        // Maximum number of entries that can be processed by the reader.
        const ENTRY_LIMIT: usize = 16384;

        // Maximum size of a mimetype that can be processed by the reader.
        const MIMETYPE_LIMIT: usize = 128;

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

        // Creates a buffered reader.
        let mut reader = BufReader::new(reader);

        // Retrieves the stream length.
        let len = reader.seek(SeekFrom::End(0))?;

        // Searches for the end of central directory record.
        let offset = len.saturating_sub(EOCD_MAX_SIZE as u64);
        reader.seek(SeekFrom::Start(offset))?;
        let buf_index = reader
            .read_bytes((len as usize).clamp(EOCD_MIN_SIZE, EOCD_MAX_SIZE))?
            .rfind(EOCD_SIGNATURE)
            .ok_or_else(|| Error::new(ErrorKind::InvalidData, "cannot find the EOCD"))?;
        let eocd_offset = offset + buf_index as u64;

        // Checks for ZIP64 end of central directory locator.
        let mut zip64 = false;
        if eocd_offset as usize >= EOCD64_LOCATOR_SIZE {
            // Seeks to the ZIP64 end of central directory locator.
            reader.seek(SeekFrom::Start(eocd_offset - EOCD64_LOCATOR_SIZE as u64))?;

            // Reads the signature.
            let signature = reader.read_bytes(4)?;

            // Checks the signature.
            if signature == EOCD64_LOCATOR_SIGNATURE {
                zip64 = true;
            }
        }

        // Reads the number of entries and the start of central directory offset.
        let (number_of_entries, socd_offset) = if zip64 {
            // Reads the offset of the ZIP64 end of central directory record.
            reader.seek(SeekFrom::Current(4))?;
            let eocd64_offset = reader.read_u64_le()?;

            // Reads the number of entries.
            reader.seek(SeekFrom::Start(eocd64_offset.checked_add(32).ok_or_else(
                || Error::new(ErrorKind::InvalidData, "arithmetic overflow"),
            )?))?;
            let number_of_entries = reader.read_u64_le()?;

            // Reads the start of central directory offset.
            reader.seek(SeekFrom::Current(8))?;
            let socd_offset = reader.read_u64_le()?;

            // Returns the result.
            (number_of_entries as usize, socd_offset)
        } else {
            // Reads the number of entries.
            reader.seek(SeekFrom::Start(eocd_offset + 10))?;
            let number_of_entries = reader.read_u16_le()?;

            // Reads the start of central directory offset.
            reader.seek(SeekFrom::Current(4))?;
            let socd_offset = reader.read_u32_le()?;

            // Returns the result.
            (number_of_entries as usize, socd_offset as u64)
        };

        // Seeks to the start of central directory.
        reader.seek(SeekFrom::Start(socd_offset))?;

        // Sets the default value.
        let mut fmt = Self::Zip;

        // Flags indicating the presence of files that tell the format of an Open Container Format
        // package.
        let mut container = false;
        let mut package = false;
        let mut score = false;

        // Browses central directory headers.
        for _ in 0..std::cmp::min(ENTRY_LIMIT, number_of_entries) {
            // Reads the compressed size.
            reader.seek(SeekFrom::Current(20))?;
            let compressed_size = reader.read_u32_le()?;

            // Reads the uncompressed size.
            let uncompressed_size = reader.read_u32_le()?;

            // Reads the filename length.
            let filename_len = reader.read_u16_le()?;

            // Reads the extra field length.
            let extra_field_len = reader.read_u16_le()?;

            // Reads the file comment length.
            let file_comment_len = reader.read_u16_le()?;

            // Reads the relative offset of local file header.
            reader.seek(SeekFrom::Current(8))?;
            let offset = reader.read_u32_le()?;

            // Reads the filename.
            let filename = reader.read_string(filename_len as usize)?;

            // Checks the filename.
            match filename.as_str() {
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
                "document.json" => return Ok(Self::Sketch43),
                "extension.vsixmanifest" => return Ok(Self::MicrosoftVisualStudioExtension),
                "install.rdf" => return Ok(Self::Xpinstall),
                "mimetype" if compressed_size == uncompressed_size => {
                    // Saves the position in the central directory.
                    let position = reader.stream_position()?;

                    // Seeks to the filename of the local file header.
                    reader.seek(SeekFrom::Start(offset as u64 + 26))?;

                    // Reads the filename length.
                    let filename_len = reader.read_u16_le()?;

                    // Reads the extra field length.
                    let extra_field_len = reader.read_u16_le()?;

                    // Seeks to the data.
                    reader.seek(SeekFrom::Current(
                        i64::from(filename_len) + i64::from(extra_field_len),
                    ))?;

                    // Reads the data.
                    let data = reader
                        .read_string(std::cmp::min(MIMETYPE_LIMIT, compressed_size as usize))?;

                    // Checks the trimmed data.
                    let mimetype_fmt = match data.trim() {
                        "application/epub+zip" => Self::ElectronicPublication,
                        "application/vnd.adobe.indesign-idml-package" => {
                            Self::IndesignMarkupLanguage
                        }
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
                        "application/vnd.oasis.opendocument.presentation" => {
                            Self::OpendocumentPresentation
                        }
                        "application/vnd.oasis.opendocument.presentation-template" => {
                            Self::OpendocumentPresentationTemplate
                        }
                        "application/vnd.oasis.opendocument.spreadsheet" => {
                            Self::OpendocumentSpreadsheet
                        }
                        "application/vnd.oasis.opendocument.spreadsheet-template" => {
                            Self::OpendocumentSpreadsheetTemplate
                        }
                        "application/vnd.oasis.opendocument.text" => Self::OpendocumentText,
                        "application/vnd.oasis.opendocument.text-master" => {
                            Self::OpendocumentTextMaster
                        }
                        "application/vnd.oasis.opendocument.text-master-template" => {
                            Self::OpendocumentTextMasterTemplate
                        }
                        "application/vnd.oasis.opendocument.text-template" => {
                            Self::OpendocumentTextTemplate
                        }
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
                        "image/openraster" => Self::Openraster,
                        _ => Self::Zip,
                    };
                    if mimetype_fmt != Self::Zip {
                        return Ok(mimetype_fmt);
                    }

                    // Goes back to the central directory, since other entries can tell the format.
                    reader.seek(SeekFrom::Start(position))?;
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
                        return Ok(Self::OfficeOpenXmlSpreadsheet);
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

            // Seeks to the next central directory entry.
            reader.seek(SeekFrom::Current(
                i64::from(extra_field_len) + i64::from(file_comment_len),
            ))?;
        }

        // Checks the files of an Open Container Format package without a readable mimetype.
        Ok(if container && package {
            Self::ElectronicPublication
        } else if container && score {
            Self::MusicxmlZip
        } else {
            fmt
        })
    }
}

/// Extension trait providing typed binary read helpers on top of [`Read`].
#[allow(dead_code)]
trait ReadData: Read {
    /// Reads a specified number of bytes into a `Vec<u8>`.
    #[inline]
    fn read_bytes(&mut self, size: usize) -> Result<Vec<u8>> {
        let mut buf = vec![0; size];
        self.read_exact(&mut buf)?;
        Ok(buf)
    }

    /// Reads a GUID and converts it into a hyphenated `String`.
    #[inline]
    fn read_guid(&mut self) -> Result<String> {
        let buf = self.read_bytes(16)?;
        Ok([3, 2, 1, 0, 5, 4, 7, 6, 8, 9, 10, 11, 12, 13, 14, 15]
            .iter()
            .map(|&index| {
                if index == 5 || index == 7 || index == 8 || index == 10 {
                    format!("-{:02x}", buf[index])
                } else {
                    format!("{:02x}", buf[index])
                }
            })
            .collect())
    }

    /// Reads a specified number of bytes and converts them into a `String`.
    #[inline]
    fn read_string(&mut self, size: usize) -> Result<String> {
        Ok(String::from_utf8_lossy(&self.read_bytes(size)?).to_string())
    }

    /// Reads a single `u8` value.
    #[inline]
    fn read_u8(&mut self) -> Result<u8> {
        let mut buf = [0; 1];
        self.read_exact(&mut buf)?;
        Ok(buf[0])
    }

    /// Reads a `u16` value in little-endian byte order.
    #[inline]
    fn read_u16_le(&mut self) -> Result<u16> {
        let mut buf = [0; 2];
        self.read_exact(&mut buf)?;
        Ok(u16::from_le_bytes(buf))
    }

    /// Reads a `u32` value in big-endian byte order.
    #[inline]
    fn read_u32_be(&mut self) -> Result<u32> {
        let mut buf = [0; 4];
        self.read_exact(&mut buf)?;
        Ok(u32::from_be_bytes(buf))
    }

    /// Reads a `u32` value in little-endian byte order.
    #[inline]
    fn read_u32_le(&mut self) -> Result<u32> {
        let mut buf = [0; 4];
        self.read_exact(&mut buf)?;
        Ok(u32::from_le_bytes(buf))
    }

    /// Reads a `u64` value in big-endian byte order.
    #[inline]
    fn read_u64_be(&mut self) -> Result<u64> {
        let mut buf = [0; 8];
        self.read_exact(&mut buf)?;
        Ok(u64::from_be_bytes(buf))
    }

    /// Reads a `u64` value in little-endian byte order.
    #[inline]
    fn read_u64_le(&mut self) -> Result<u64> {
        let mut buf = [0; 8];
        self.read_exact(&mut buf)?;
        Ok(u64::from_le_bytes(buf))
    }
}

/// Blanket implementation for all [`Read`] types.
impl<R: Read> ReadData for R {}

/// Extension trait for byte-pattern searching using a Boyer-Moore-Horspool algorithm.
#[allow(dead_code)]
trait FindBytes: AsRef<[u8]> {
    /// Searches for the specified byte pattern and returns the index of the first occurrence.
    fn find<P: AsRef<[u8]>>(&self, pat: P) -> Option<usize> {
        // Retrieves references to data and pattern.
        let data = self.as_ref();
        let pat = pat.as_ref();

        // An empty pattern is always considered to be contained in the data.
        if pat.is_empty() {
            return Some(0);
        }

        // The data is shorter than the pattern, so it cannot contain it.
        if data.len() < pat.len() {
            return None;
        }

        // Searches for the byte pattern using a modified Boyer-Moore-Horspool algorithm for forward
        // search.
        let mut shift_table = [pat.len(); 256];
        for (index, &byte) in pat.iter().enumerate().take(pat.len() - 1) {
            shift_table[byte as usize] = pat.len() - 1 - index;
        }
        let mut data_index = pat.len() - 1;
        while data_index < data.len() {
            let mut pat_index = pat.len() - 1;
            while pat[pat_index] == data[data_index - (pat.len() - 1 - pat_index)] {
                if pat_index == 0 {
                    return Some(data_index - (pat.len() - 1));
                }
                pat_index -= 1;
            }
            data_index += shift_table[data[data_index] as usize];
        }
        None
    }

    /// Returns `true` if the data holds the specified byte pattern.
    #[inline]
    fn holds<P: AsRef<[u8]>>(&self, pat: P) -> bool {
        self.find(pat).is_some()
    }

    /// Searches for the specified byte pattern and returns the index of the last occurrence.
    fn rfind<P: AsRef<[u8]>>(&self, pat: P) -> Option<usize> {
        // Retrieves references to data and pattern.
        let data = self.as_ref();
        let pat = pat.as_ref();

        // An empty pattern is always considered to be contained in the data.
        if pat.is_empty() {
            return Some(data.len());
        }

        // The data is shorter than the pattern, so it cannot contain it.
        if data.len() < pat.len() {
            return None;
        }

        // Searches for the byte pattern using a modified Boyer-Moore-Horspool algorithm for reverse
        // search.
        let mut shift_table = [pat.len(); 256];
        for (index, &byte) in pat.iter().rev().enumerate().take(pat.len() - 1) {
            shift_table[byte as usize] = pat.len() - 1 - index;
        }
        let mut data_index = data.len() - pat.len();
        loop {
            let mut pat_index = 0;
            while pat[pat_index] == data[data_index + pat_index] {
                if pat_index == pat.len() - 1 {
                    return Some(data_index);
                }
                pat_index += 1;
            }
            data_index = match data_index.checked_sub(shift_table[data[data_index] as usize]) {
                Some(data_index) => data_index,
                _ => break,
            }
        }
        None
    }
}

/// Blanket implementation for all `AsRef<[u8]>` types.
impl<B: AsRef<[u8]> + ?Sized> FindBytes for B {}
