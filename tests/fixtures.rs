//! Detects all the fixtures, whose paths tell the expected formats.
//!
//! The directory is the kind of the format, and the name is the one of the format in snake case,
//! with a number when there are several fixtures: `disk/apple_disk_image_2.dmg` is the second one of
//! `AppleDiskImage`.

use file_format::{FileFormat, Kind};
use std::{collections::BTreeMap, fs};

/// Formats that can be detected instead of the expected one when its reader is not enabled.
const FALLBACKS: &[FileFormat] = if cfg!(feature = "reader") {
    &[]
} else {
    &[
        FileFormat::AdvancedSystemsFormat,
        FileFormat::ArbitraryBinaryData,
        FileFormat::CompoundFileBinary,
        FileFormat::ExtensibleBinaryMetaLanguage,
        FileFormat::ExtensibleMarkupLanguage,
        FileFormat::Gzip,
        FileFormat::HierarchicalDataFormat5,
        FileFormat::Id3v2,
        FileFormat::JointPhotographicExpertsGroup,
        FileFormat::Mpeg4Part14,
        FileFormat::MsDosExecutable,
        FileFormat::PlainText,
        FileFormat::PortableDocumentFormat,
        FileFormat::Realmedia,
        FileFormat::Sqlite3,
        FileFormat::TagImageFileFormat,
        FileFormat::Xz,
        FileFormat::Zip,
        FileFormat::Zlib,
    ]
};

/// All the kinds of formats.
const KINDS: [Kind; 23] = [
    Kind::Archive,
    Kind::Audio,
    Kind::Compressed,
    Kind::Database,
    Kind::Diagram,
    Kind::Disk,
    Kind::Document,
    Kind::Ebook,
    Kind::Executable,
    Kind::Font,
    Kind::Formula,
    Kind::Geospatial,
    Kind::Image,
    Kind::Metadata,
    Kind::Model,
    Kind::Other,
    Kind::Package,
    Kind::Playlist,
    Kind::Presentation,
    Kind::Rom,
    Kind::Spreadsheet,
    Kind::Subtitle,
    Kind::Video,
];

/// Returns what the paths of the fixtures of a format share, such as `disk/apple_disk_image`.
fn fixture_path(fmt: FileFormat) -> String {
    let mut path = format!("{:?}/", fmt.kind()).to_lowercase();
    for (index, char) in format!("{fmt:?}").chars().enumerate() {
        if index != 0 && char.is_uppercase() {
            path.push('_');
        }
        path.push(char.to_ascii_lowercase());
    }
    path
}

#[test]
fn test_fixtures() {
    let formats: BTreeMap<_, _> = KINDS
        .into_iter()
        .flat_map(FileFormat::from_kind)
        .map(|&fmt| (fixture_path(fmt), fmt))
        .collect();
    let mut untested = formats.clone();
    let mut errors = Vec::new();
    for directory in fs::read_dir("fixtures").unwrap() {
        let directory = directory.unwrap();
        if !directory.file_type().unwrap().is_dir() {
            continue;
        }
        for file in fs::read_dir(directory.path()).unwrap() {
            let path = file.unwrap().path();
            let stem = path.file_stem().unwrap().to_str().unwrap();
            let name = stem
                .trim_end_matches(|char: char| char.is_ascii_digit())
                .strip_suffix('_')
                .unwrap_or(stem);
            let key = format!("{}/{name}", directory.file_name().to_str().unwrap());
            let Some(&expected) = formats.get(&key) else {
                errors.push(format!("{}: no format has this name", path.display()));
                continue;
            };
            untested.remove(&key);
            let fmt = FileFormat::from_file(&path).unwrap();
            if fmt != expected && !FALLBACKS.contains(&fmt) {
                errors.push(format!("{}: {fmt:?}, not {expected:?}", path.display()));
            }
        }
    }
    errors.extend(untested.values().map(|fmt| format!("{fmt:?}: no fixture")));
    assert!(errors.is_empty(), "{errors:#?}");
}
