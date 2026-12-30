//! Detection of the file formats without signature, or with one too short to be trusted, from the
//! consistency of their header.

use crate::{
    FileFormat,
    bytes::{FindBytes, GetNumber},
    data::{Data, PAGE_SIZE, START_LIMIT},
    inflate::is_zlib,
};

impl FileFormat {
    /// Attempts to identify the file format of data that are not a text by checking their header.
    pub(crate) fn from_header(data: &mut Data<'_>) -> Option<Self> {
        let start = data.start();
        Some(match start {
            _ if is_tape_archive(start) => Self::TapeArchive,
            _ if is_stereolithography(data) => Self::StereolithographyBinary,
            _ if is_dbase(data) => Self::Dbase,
            _ if is_printer_font_metrics(data) => Self::PrinterFontMetrics,
            _ if is_computer_graphics_metafile(start) => Self::ComputerGraphicsMetafile,
            _ if is_audio_codec4(data) => Self::AudioCodec4,
            _ if is_advanced_video_coding(start) => Self::AdvancedVideoCoding,
            _ if is_arc(data) => Self::Arc,
            _ if is_apache_orc(data) => Self::ApacheOrc,
            _ if is_python_pickle(data) => Self::PythonPickle,
            _ if is_python_bytecode(start) => Self::PythonBytecode,
            _ if is_moflex(start) => Self::Moflex,
            _ if is_bsb_nautical_chart(data) => Self::BsbNauticalChart,
            _ if is_soundtracker_module(data) => Self::UltimateSoundtrackerModule,
            _ if is_super_nintendo_rom(data) => Self::SuperNintendoEntertainmentSystemRom,
            _ if is_gimp_image_pipe(start) => Self::GimpImagePipe,
            _ if is_lzma(start) => Self::LempelZivMarkovChainAlgorithm,
            _ if is_unix_dump(start) => Self::UnixDump,
            _ if is_x_window_dump(start) => Self::XWindowDump,
            _ if is_zlib(start) => Self::Zlib,
            _ if is_data_fork_suitcase(data) => Self::DataForkSuitcase,
            _ if is_truevision_tga(data) => Self::TruevisionTga,
            _ => return from_extended_file_system(start).or_else(|| from_skippable_frames(start)),
        })
    }

    /// Attempts to identify the file format of data that can be a text by checking their header.
    pub(crate) fn from_text_header(start: &[u8]) -> Option<Self> {
        Some(match start {
            _ if is_symbolic_link(start) => Self::SymbolicLink,
            _ if is_md5_mesh(start) => Self::Md5Mesh,
            _ if is_object_file_format(start) => Self::ObjectFileFormat,
            _ => return None,
        })
    }
}

/// Identifies the version of an extended file system from its superblock, which lists the features
/// that it uses.
fn from_extended_file_system(bytes: &[u8]) -> Option<FileFormat> {
    // Magic number of the superblock.
    const MAGIC_NUMBER: u16 = 0xEF53;

    // Optional feature that the third version adds.
    const JOURNAL_FEATURE: u32 = 0x0004;

    // Other features of the first three versions, which a program must support to read the file
    // system, then to write it.
    const READ_FEATURES: u32 = 0x0016;
    const WRITE_FEATURES: u32 = 0x0007;

    let superblock = bytes.get(1024..)?;
    let is_valid = superblock.u16_le_at(56)? == MAGIC_NUMBER
        && superblock.u32_le_at(24)? <= 6 // Logarithm of the size of the blocks
        && superblock.u16_le_at(58)? <= 7 // State
        && matches!(superblock.u16_le_at(60)?, 1..=3) // Behavior on errors
        && superblock.u32_le_at(76)? <= 1; // Revision
    if !is_valid {
        return None;
    }
    let features = |offset| superblock.u32_le_at(offset);
    Some(
        if features(96)? & !READ_FEATURES != 0 || features(100)? & !WRITE_FEATURES != 0 {
            FileFormat::FourthExtendedFileSystem
        } else if features(92)? & JOURNAL_FEATURE != 0 {
            FileFormat::ThirdExtendedFileSystem
        } else {
            FileFormat::SecondExtendedFileSystem
        },
    )
}

/// Identifies the compressed data that follow skippable frames, which LZ4 and Zstandard share.
fn from_skippable_frames(mut bytes: &[u8]) -> Option<FileFormat> {
    let size = bytes.len();
    while let [0x50..=0x5F, 0x2A, 0x4D, 0x18, frame @ ..] = bytes {
        let frame_size = frame.u32_le_at(0)? as usize;
        bytes = frame.get(4..)?.get(frame_size..)?;
    }
    if bytes.len() == size {
        return None;
    }
    FileFormat::from_signature(bytes)
        .filter(|fmt| matches!(fmt, FileFormat::Lz4 | FileFormat::Zstandard))
}

/// Checks the first units of an H.264 stream, up to the parameters of the sequence of images.
fn is_advanced_video_coding(mut bytes: &[u8]) -> bool {
    // Each unit follows a mark, which can start with one more null byte.
    while let [0, 0, 0, 1, unit @ ..] | [0, 0, 1, unit @ ..] = bytes {
        match unit {
            // A delimiter and messages can precede the parameters.
            [0x06 | 0x09, ..] => {
                bytes = unit
                    .find(b"\0\0\x01")
                    .map_or(&[], |position| &unit[position..]);
            }
            // The parameters start with the profile, some constraints and the level.
            [0x27 | 0x47 | 0x67, profile, constraints, level, ..] => {
                let profiles = [44, 66, 77, 83, 86, 88, 100, 110, 118, 122, 244];
                return profiles.contains(profile)
                    && constraints & 0x03 == 0
                    && (9..=62).contains(level);
            }
            _ => break,
        }
    }
    false
}

/// Checks the marks that start and end an ORC file, before the size of its last part.
fn is_apache_orc(data: &mut Data<'_>) -> bool {
    data.start().starts_with(b"ORC")
        && data.len() > 7
        && data.end(4).is_some_and(|end| end.starts_with(b"ORC"))
}

/// Checks the first header of an ARC archive, and the mark that starts the next one.
fn is_arc(data: &mut Data<'_>) -> bool {
    // Mark that starts a header.
    const MARK: u8 = 0x1A;

    // Size of the name, which ends with a null byte.
    const NAME_SIZE: usize = 13;

    // The first compression method has a shorter header, without the original size.
    let start = data.start();
    let header_size = match start {
        [MARK, 1, ..] => 25,
        [MARK, 2..=11, ..] => 29,
        _ => return false,
    };
    let Some((name, fields)) = start[2..].split_at_checked(NAME_SIZE) else {
        return false;
    };
    let name = name.split(|&byte| byte == 0).next().unwrap_or_default();
    (1..NAME_SIZE).contains(&name.len())
        && name.iter().all(|&byte| byte > b' ')
        && fields
            .u32_le_at(0)
            .is_some_and(|size| data.chunk_at(header_size + u64::from(size)) == Some([MARK]))
}

/// Checks the first frames of an AC-4 stream, which start with the same word.
fn is_audio_codec4(data: &mut Data<'_>) -> bool {
    // Finds the end of a frame, whose size can need more bytes, and whose checksum is optional.
    let mut frame_end = |start: u64| {
        let checksum_size = match u16::from_be_bytes(data.chunk_at(start)?) {
            0xAC40 => 0,
            0xAC41 => 2,
            _ => return None,
        };
        let end = match u16::from_be_bytes(data.chunk_at(start + 2)?) {
            0xFFFF => {
                let size = u32::from_be_bytes(data.chunk_at(start + 3)?);
                start + 7 + u64::from(size & 0xFF_FFFF)
            }
            size => start + 4 + u64::from(size),
        };
        Some(end + checksum_size)
    };
    let Some(end) = frame_end(0) else {
        return false;
    };
    let is_second_frame = frame_end(end).is_some();
    is_second_frame || data.len() == end
}

/// Checks the header of a BSB nautical chart, whose text ends before the image.
fn is_bsb_nautical_chart(data: &mut Data<'_>) -> bool {
    // The first line is a comment or one of the fields.
    if !matches!(
        data.start(),
        [b'!', ..] | [b'A'..=b'Z', b'A'..=b'Z', b'A'..=b'Z', b'/', ..]
    ) {
        return false;
    }
    let text = data.read_large(0, START_LIMIT);
    text.find(b"\x1A\0").is_some_and(|end| {
        ["BSB/", "KNP/", "NOS/"]
            .iter()
            .any(|field| text[..end].holds(field))
    })
}

/// Checks the first elements of a Computer Graphics Metafile in the binary encoding.
fn is_computer_graphics_metafile(bytes: &[u8]) -> bool {
    // The first element starts the metafile. Its parameters are its name, whose size can need the
    // next word, and end on an even byte.
    let Some(element) = bytes
        .u16_be_at(0)
        .filter(|element| element & 0xFFE0 == 0x0020)
    else {
        return false;
    };
    let (start, size) = match element & 0x1F {
        0x1F => (4, bytes.u16_be_at(2).unwrap_or_default() & 0x7FFF),
        size => (2, size),
    };

    // The second element gives the version.
    let version = bytes.chunk_at(start + usize::from(size).next_multiple_of(2));
    matches!(version, Some([0x10, 0x22, 0x00, 1..=4]))
}

/// Checks the header of a resource fork that holds outline fonts.
fn is_data_fork_suitcase(data: &mut Data<'_>) -> bool {
    // The header gives the positions of the data and of the map, then their sizes.
    let start = data.start();
    let [Some(content), Some(map), Some(content_size), Some(map_size)] =
        [0, 4, 8, 12].map(|offset| start.u32_be_at(offset).map(u64::from))
    else {
        return false;
    };
    if content < 16 || content + content_size > map || map_size < 30 || data.len() < map + map_size
    {
        return false;
    }

    // The map starts with a copy of the header, or with null bytes instead, and gives the types of
    // the resources.
    let map = data.read_up_to(map, map_size.min(PAGE_SIZE as u64) as usize);
    let has_header = map.starts_with(&start[..16]) || map.starts_with(&[0; 16]);
    let types = map.u16_be_at(24).unwrap_or_default().into();
    has_header && map.get(types..).unwrap_or_default().holds(b"sfnt")
}

/// Checks the header of a dBASE table, and the ones of its fields.
fn is_dbase(data: &mut Data<'_>) -> bool {
    let bytes = data.start();

    // Checks the version, the date of the last update and the size of the header, which holds at
    // least a field.
    let (Some([version, _, month, day]), Some(header_size), Some(record_size)) = (
        bytes.chunk_at(0),
        bytes.u16_le_at(8).map(usize::from),
        bytes.u16_le_at(10),
    ) else {
        return false;
    };
    let is_version = matches!(
        version,
        0x02..=0x05
            | 0x30..=0x32
            | 0x43
            | 0x63
            | 0x83
            | 0x87
            | 0x8B
            | 0x8C
            | 0x8E
            | 0xB3
            | 0xCB
            | 0xE5
            | 0xF5
            | 0xFB
    );
    if !is_version
        || !(1..=12).contains(&month)
        || !(1..=31).contains(&day)
        || record_size < 2
        || header_size < 65
        || data.len() < header_size as u64
    {
        return false;
    }

    // Checks the name and the type of the first field, which are larger from version 7.
    [(32, 11), (68, 32)].iter().any(|&(start, size)| {
        let name = bytes.get(start..start + size).unwrap_or_default();
        let name = name.split(|&byte| byte == 0).next().unwrap_or_default();
        !name.is_empty()
            && name.iter().all(|&byte| byte > b' ')
            && bytes
                .get(start + size)
                .is_some_and(|kind| b"+0@BCDFGILMNOPQTVWXY".contains(kind))
    })
}

/// Checks the lines of text that start an image pipe of GIMP, before its brushes.
fn is_gimp_image_pipe(bytes: &[u8]) -> bool {
    // The second line gives the number of brushes, then parameters that start with the same number.
    let parameters = bytes.split(|&byte| byte == b'\n').nth(1);
    let digits = parameters.map(<[u8]>::trim_ascii_start).unwrap_or_default();
    let size = digits
        .iter()
        .take_while(|byte| byte.is_ascii_digit())
        .count();
    size > 0 && digits[size..].starts_with(b" ncells:")
}

/// Checks the header of LZMA data, which gives the parameters of the compression.
fn is_lzma(bytes: &[u8]) -> bool {
    let (Some([properties]), Some(dictionary_size), Some(size)) =
        (bytes.chunk_at(0), bytes.u32_le_at(1), bytes.u64_le_at(5))
    else {
        return false;
    };

    // The size of the dictionary is 2ⁿ or 2ⁿ + 2ⁿ⁻¹, and the first byte of the data is null. The
    // default properties are the only ones to trust when the size of the content is known.
    let is_dictionary_size = dictionary_size >= 4096
        && (dictionary_size.is_power_of_two()
            || dictionary_size % 3 == 0 && (dictionary_size / 3).is_power_of_two());
    let is_size = size == u64::MAX && properties < 225 || size < 1 << 40 && properties == 0x5D;
    is_dictionary_size && is_size && bytes.get(13) == Some(&0)
}

/// Checks the header of an MD5 mesh, which starts like the animations but has a number of meshes.
fn is_md5_mesh(bytes: &[u8]) -> bool {
    bytes.starts_with(b"MD5Version ") && bytes.holds(b"numMeshes ")
}

/// Checks the header of a Moflex video, whose checksum combines the words of its first time.
fn is_moflex(bytes: &[u8]) -> bool {
    let words = [2, 4, 6, 8, 10].map(|offset| bytes.u16_be_at(offset).unwrap_or_default());
    bytes.starts_with(b"L2") && words.iter().fold(0, |sum, word| sum ^ word) == 0xAAAA
}

/// Checks the header of a model in Object File Format, which its numbers of vertices, of faces and
/// of edges follow.
fn is_object_file_format(bytes: &[u8]) -> bool {
    // Letters before the name of the format tell what the vertices have, such as colors.
    let start = bytes
        .iter()
        .take_while(|byte| b"4CNSTn".contains(byte))
        .count();
    let Some(counts) = bytes[start..].strip_prefix(b"OFF") else {
        return false;
    };
    if counts.starts_with(b" BINARY") {
        return true;
    }

    // Some programs write the numbers just after the name, and comments can precede them.
    let text = String::from_utf8_lossy(&counts[..counts.len().min(1024)]);
    let mut words = text.lines().flat_map(|line| {
        line.split('#')
            .next()
            .unwrap_or_default()
            .split_whitespace()
    });
    (0..3).all(|_| words.next().is_some_and(|word| word.parse::<u32>().is_ok()))
}

/// Checks the header of a file of font metrics, which gives its own size.
fn is_printer_font_metrics(data: &mut Data<'_>) -> bool {
    let start = data.start();
    start.u16_le_at(0) == Some(0x0100)
        && matches!(start.u16_le_at(66), Some(0x0080 | 0x0081))
        && start.u32_le_at(2).map(u64::from) == Some(data.len())
}

/// Checks the header of a module that Python compiled, whose size and first bytes depend on its
/// version.
fn is_python_bytecode(bytes: &[u8]) -> bool {
    // The header precedes the code of the module, which has neither argument nor local variable.
    let is_code = |start: usize, zero_count: usize| {
        matches!(bytes.get(start), Some(0x63 | 0xE3))
            && bytes
                .get(start + 1..start + 1 + zero_count)
                .is_some_and(|zeros| zeros.iter().all(|&byte| byte == 0))
    };
    bytes.get(2..4) == Some(b"\r\n") && (is_code(16, 12) || is_code(12, 12) || is_code(8, 8))
}

/// Checks the instructions that start and end a pickle of Python, from the second protocol.
fn is_python_pickle(data: &mut Data<'_>) -> bool {
    // The version of the protocol comes before a frame or the first object: a dictionary, a list, a
    // tuple, a set, a class, a text, bytes, a number, or one of the constants.
    const FIRST_INSTRUCTIONS: &[u8] = b"\x95\x96\x8A\x8C\x8F\x88\x89})](BCGJKMNTUXc";
    matches!(data.start(), [0x80, 2..=5, first, ..] if FIRST_INSTRUCTIONS.contains(first))
        && data.end(1) == Some(b".")
}

/// Checks the header of a module of the first trackers, which had 15 samples and no signature.
fn is_soundtracker_module(data: &mut Data<'_>) -> bool {
    let Some(header) = data.start().get(..600) else {
        return false;
    };

    // Adds the sizes of the samples, which are in words, after checking their other fields.
    let (samples, _) = header[20..470].as_chunks::<30>();
    let are_samples = samples
        .iter()
        .all(|sample| sample[24] <= 15 && sample[25] <= 64);
    let samples_size: u64 = samples
        .iter()
        .filter_map(|sample| sample.u16_be_at(22))
        .map(|size| 2 * u64::from(size))
        .sum();

    // The patterns come between the header and the samples. Their number depends on the order in
    // which they are played, where some programs left other bytes after the end of the song.
    let song_length = usize::from(header[470]);
    let orders = &header[472..];
    are_samples
        && samples_size > 0
        && (1..=128).contains(&song_length)
        && [orders, &orders[..song_length.min(128)]]
            .iter()
            .any(|orders| {
                let pattern_count = orders.iter().max().map_or(0, |&index| u64::from(index) + 1);
                let size = 600 + pattern_count * 1024 + samples_size;
                // Some files have a few more bytes.
                pattern_count <= 64 && (size..=size + 4).contains(&data.len())
            })
}

/// Checks the size of a stereolithography file, which depends on the number of its triangles.
fn is_stereolithography(data: &mut Data<'_>) -> bool {
    data.start()
        .u32_le_at(80)
        .is_some_and(|count| count > 0 && data.len() == 84 + 50 * u64::from(count))
}

/// Checks the header of a Super Nintendo ROM, whose position depends on the layout of the memory.
fn is_super_nintendo_rom(data: &mut Data<'_>) -> bool {
    // Size of the banks of the memory.
    const BANK_SIZE: u64 = 0x8000;

    // Size of the header that the copiers of cartridges add.
    const COPIER_HEADER_SIZE: u64 = 512;

    let start = data.len() % BANK_SIZE;
    if start != 0 && start != COPIER_HEADER_SIZE {
        return false;
    }
    [0x7FC0, 0xFFC0, 0x40_FFC0].into_iter().any(|offset| {
        // The title is followed by the layout of the memory, the kind of cartridge, the logarithms
        // of the sizes of the ROM and of the RAM, and the country.
        data.chunk_at::<32>(start + offset).is_some_and(|header| {
            header[..21]
                .iter()
                .all(|byte| matches!(byte, b' '..=b'~' | 0xA1..=0xDF))
                && matches!(header[21], 0x20..=0x3F)
                && header[23] <= 13
                && header[24] <= 8
                && header[25] <= 20
        })
    })
}

/// Checks the first two records of a spreadsheet in Symbolic Link, since other texts can start with
/// the name of a column.
fn is_symbolic_link(bytes: &[u8]) -> bool {
    if !bytes.starts_with(b"ID;P") {
        return false;
    }
    let mut lines = bytes
        .split(|byte| b"\r\n".contains(byte))
        .filter(|line| !line.is_empty());
    let kind = lines
        .nth(1)
        .and_then(|line| line.split(|&byte| byte == b';').next());
    let kinds = ["B", "C", "E", "F", "NE", "NL", "NN", "NU", "O", "P", "W"];
    kind.is_some_and(|kind| kinds.iter().any(|other| other.as_bytes() == kind))
}

/// Checks the first header of a tape archive, whose checksum is the only landmark of the archives
/// older than the POSIX standard.
fn is_tape_archive(bytes: &[u8]) -> bool {
    let Some(header) = bytes.get(..512) else {
        return false;
    };

    // Reads the checksum, which is written in octal.
    let Some(checksum) = std::str::from_utf8(&header[148..156])
        .ok()
        .and_then(|text| i64::from_str_radix(text.trim_matches([' ', '\0']), 8).ok())
    else {
        return false;
    };

    // Adds the bytes, with spaces instead of the checksum. Some programs added signed bytes.
    let bytes = || header[..148].iter().chain(&header[156..]);
    let unsigned: i64 = bytes().map(|&byte| i64::from(byte)).sum();
    let signed: i64 = bytes().map(|&byte| i64::from(byte as i8)).sum();
    header[0] != 0 && (checksum == unsigned + 256 || checksum == signed + 256)
}

/// Checks the header of a TGA image, and the signature that can end it or the size of its data.
fn is_truevision_tga(data: &mut Data<'_>) -> bool {
    // Signature of the second version of the format.
    const FOOTER_SIGNATURE: &[u8] = b"TRUEVISION-XFILE.\0";

    // Checks the kind of image, and the numbers of bits of the colors of its map and of its pixels.
    let Some(header) = data.start().chunk_at::<18>(0) else {
        return false;
    };
    let (map_kind, kind) = (header[1], header[2]);
    let (map_depth, depth, descriptor) = (header[7], header[16], header[17]);
    let is_map = match map_kind {
        0 => true,
        1 => matches!(map_depth, 15 | 16 | 24 | 32),
        _ => false,
    };
    let is_depth = match kind {
        1 | 9 => map_kind == 1 && matches!(depth, 8 | 16),
        2 | 10 => matches!(depth, 15 | 16 | 24 | 32),
        3 | 11 => matches!(depth, 8 | 16),
        _ => false,
    };
    if !is_map || !is_depth {
        return false;
    }

    // Checks the signature at the end of the file.
    if data.end(FOOTER_SIGNATURE.len()) == Some(FOOTER_SIGNATURE) {
        return true;
    }

    // Checks the other fields, then the size of the file. A packet of compressed data holds up to
    // 128 pixels.
    let [width, height] = [12, 14].map(|offset| header.u16_le_at(offset).unwrap_or_default());
    let pixel_count = u64::from(width) * u64::from(height);
    let pixel_size = u64::from(depth).div_ceil(8);
    let map_size = u64::from(header.u16_le_at(5).unwrap_or_default());
    let start = 18 + u64::from(header[0]) + map_size * u64::from(map_depth).div_ceil(8);
    let min_size = match kind {
        1..=3 => pixel_count * pixel_size,
        _ => pixel_count.div_ceil(128) * (1 + pixel_size),
    };
    (map_kind == 1 || header[3..8] == [0; 5])
        && descriptor & 0xC0 == 0
        && descriptor & 0x0F <= 8
        && pixel_count > 0
        && data.len() >= start + min_size
}

/// Checks the first header of a dump of a file system, whose words have a sum that is always the
/// same.
fn is_unix_dump(bytes: &[u8]) -> bool {
    // Magic numbers of the headers, for each version of the file system.
    const MAGIC_NUMBERS: [u32; 3] = [60011, 60012, 0x19540119];

    // Sum of the words of a header.
    const CHECKSUM: u32 = 84446;

    let Some(header) = bytes.get(..1024) else {
        return false;
    };
    let (words, _) = header.as_chunks();
    [u32::from_le_bytes, u32::from_be_bytes].iter().any(|read| {
        let add = |sum: u32, &word| sum.wrapping_add(read(word));
        MAGIC_NUMBERS.contains(&read(words[6])) && words.iter().fold(0, add) == CHECKSUM
    })
}

/// Checks the header of the image of a window, which only holds numbers of 4 bytes.
fn is_x_window_dump(bytes: &[u8]) -> bool {
    let fields: [_; 12] =
        std::array::from_fn(|index| bytes.u32_be_at(4 * index).unwrap_or_default());

    // The fields are the size of the header, the version, the format of the pixels, their depth,
    // the width and the height of the image, its offset, the order of the bytes, the unit of the
    // bitmaps, the order of their bits, their padding, and the number of bits of a pixel.
    matches!(
        fields,
        [
            100..=4096,
            7,
            0..=2,
            1..=32,
            1..=0xFFFF,
            1..=0xFFFF,
            _,
            0..=1,
            8 | 16 | 32,
            0..=1,
            8 | 16 | 32,
            1..=32,
        ]
    )
}
