//! Detection of the file formats without signature, or with one too short to be trusted, from the
//! consistency of their header.

use crate::{
    FileFormat,
    bytes::{FindBytes, GetNumber, read_at},
};
use std::io::*;

impl FileFormat {
    /// Attempts to identify the file format by checking the header of the data.
    ///
    /// `bytes` is the beginning of the data that `reader` gives access to.
    pub(crate) fn from_header<R: Read + Seek>(bytes: &[u8], mut reader: R) -> Option<Self> {
        let len = reader.seek(SeekFrom::End(0)).ok()?;
        Some(match bytes {
            _ if is_tape_archive(bytes) => Self::TapeArchive,
            _ if is_stereolithography(bytes, len) => Self::StereolithographyBinary,
            _ if is_dbase(bytes, len) => Self::Dbase,
            _ if is_printer_font_metrics(bytes, len) => Self::PrinterFontMetrics,
            _ if is_computer_graphics_metafile(bytes) => Self::ComputerGraphicsMetafile,
            _ if is_audio_codec4(bytes, len) => Self::AudioCodec4,
            _ if is_apache_orc(bytes, len, &mut reader) => Self::ApacheOrc,
            _ if is_python_pickle(bytes, len, &mut reader) => Self::PythonPickle,
            _ if is_symbolic_link(bytes) => Self::SymbolicLink,
            _ if is_python_bytecode(bytes) => Self::PythonBytecode,
            _ if is_md5_mesh(bytes) => Self::Md5Mesh,
            _ if is_object_file_format(bytes) => Self::ObjectFileFormat,
            _ if is_moflex(bytes) => Self::Moflex,
            _ if is_bsb_nautical_chart(bytes) => Self::BsbNauticalChart,
            _ if is_soundtracker_module(bytes, len) => Self::UltimateSoundtrackerModule,
            _ if is_lzma(bytes) => Self::LempelZivMarkovChainAlgorithm,
            _ if is_data_fork_suitcase(bytes, len, &mut reader) => Self::DataForkSuitcase,
            _ if is_truevision_tga(bytes, len, &mut reader) => Self::TruevisionTga,
            _ => return from_skippable_frames(bytes),
        })
    }
}

/// Identifies the compressed data that follow skippable frames, which LZ4 and Zstandard share.
fn from_skippable_frames(mut bytes: &[u8]) -> Option<FileFormat> {
    while let [0x50..=0x5F, 0x2A, 0x4D, 0x18, frame @ ..] = bytes {
        let size = frame.u32_le_at(0)? as usize;
        bytes = frame.get(4..)?.get(size..)?;
    }
    FileFormat::from_signature(bytes)
        .filter(|fmt| matches!(fmt, FileFormat::Lz4 | FileFormat::Zstandard))
}

/// Checks the marks that start and end an ORC file, before the size of its last part.
fn is_apache_orc<R: Read + Seek>(bytes: &[u8], len: u64, reader: R) -> bool {
    bytes.starts_with(b"ORC")
        && len > 7
        && read_at(bytes, reader, len - 4, 3).is_ok_and(|mark| mark == b"ORC")
}

/// Checks the first frames of an AC-4 stream, which start with the same word.
fn is_audio_codec4(bytes: &[u8], len: u64) -> bool {
    // Finds the end of a frame, whose size can need more bytes, and whose checksum is optional.
    let frame_end = |start: usize| {
        let checksum_size = match bytes.u16_be_at(start)? {
            0xAC40 => 0,
            0xAC41 => 2,
            _ => return None,
        };
        let end = match usize::from(bytes.u16_be_at(start + 2)?) {
            0xFFFF => start + 7 + (bytes.u32_be_at(start + 3)? & 0xFF_FFFF) as usize,
            size => start + 4 + size,
        };
        Some(end + checksum_size)
    };
    frame_end(0).is_some_and(|end| end as u64 == len || frame_end(end).is_some())
}

/// Checks the header of a BSB nautical chart, whose text ends before the image.
fn is_bsb_nautical_chart(bytes: &[u8]) -> bool {
    // The first line is a comment or one of the fields.
    if !bytes.starts_with(b"!") && bytes.get(3) != Some(&b'/') {
        return false;
    }
    bytes.find(b"\x1A\0").is_some_and(|end| {
        ["BSB/", "KNP/", "NOS/"]
            .iter()
            .any(|field| bytes[..end].holds(field))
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
fn is_data_fork_suitcase<R: Read + Seek>(bytes: &[u8], len: u64, reader: R) -> bool {
    // The header gives the positions of the data and of the map, then their sizes.
    let [Some(data), Some(map), Some(data_size), Some(map_size)] =
        [0, 4, 8, 12].map(|offset| bytes.u32_be_at(offset).map(u64::from))
    else {
        return false;
    };
    if data < 16 || data + data_size > map || map + map_size > len || map_size < 30 {
        return false;
    }

    // The map starts with a copy of the header, or with null bytes instead, and gives the types of
    // the resources.
    let map = read_at(bytes, reader, map, map_size.min(4096) as usize).unwrap_or_default();
    let has_header = map.starts_with(&bytes[..16]) || map.starts_with(&[0; 16]);
    let types = map.u16_be_at(24).unwrap_or_default().into();
    has_header && map.get(types..).unwrap_or_default().holds(b"sfnt")
}

/// Checks the header of a dBASE table, and the ones of its fields.
fn is_dbase(bytes: &[u8], len: u64) -> bool {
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
        || header_size as u64 > len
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
fn is_printer_font_metrics(bytes: &[u8], len: u64) -> bool {
    bytes.u16_le_at(0) == Some(0x0100)
        && bytes.u32_le_at(2).map(u64::from) == Some(len)
        && matches!(bytes.u16_le_at(66), Some(0x0080 | 0x0081))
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
fn is_python_pickle<R: Read + Seek>(bytes: &[u8], len: u64, reader: R) -> bool {
    // The version of the protocol comes before a frame or the first object: a dictionary, a list, a
    // tuple, a set, a class, a text, bytes, a number, or one of the constants.
    matches!(bytes, [0x80, 2..=5, instruction, ..] if b"\x95\x96\x8A\x8C\x8F\x88\x89})](BCGJKMNTUXc".contains(instruction))
        && read_at(bytes, reader, len - 1, 1).is_ok_and(|end| end == b".")
}

/// Checks the header of a module of the first trackers, which had 15 samples and no signature.
fn is_soundtracker_module(bytes: &[u8], len: u64) -> bool {
    let Some(header) = bytes.get(..600) else {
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
                pattern_count <= 64 && (size..=size + 4).contains(&len)
            })
}

/// Checks the size of a stereolithography file, which depends on the number of its triangles.
fn is_stereolithography(bytes: &[u8], len: u64) -> bool {
    bytes
        .u32_le_at(80)
        .is_some_and(|count| count > 0 && len == 84 + 50 * u64::from(count))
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
fn is_truevision_tga<R: Read + Seek>(bytes: &[u8], len: u64, reader: R) -> bool {
    // Signature of the second version of the format.
    const FOOTER_SIGNATURE: &[u8] = b"TRUEVISION-XFILE.\0";

    // Checks the kind of image, and the numbers of bits of the colors of its map and of its pixels.
    let Some(header) = bytes.chunk_at::<18>(0) else {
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
    let footer_offset = len.saturating_sub(FOOTER_SIGNATURE.len() as u64);
    let footer = read_at(bytes, reader, footer_offset, FOOTER_SIGNATURE.len());
    if footer.is_ok_and(|footer| footer == FOOTER_SIGNATURE) {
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
        && start + min_size <= len
}
