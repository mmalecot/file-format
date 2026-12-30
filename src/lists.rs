//! Lists of the file formats by kind, extension and media type, which the compiler prepares.

use crate::{
    FileFormat, Kind,
    formats::{self, FORMATS},
};
use std::ffi::OsStr;

/// File formats by extension.
static EXTENSIONS: Lists = Lists::new(formats::EXTENSIONS);

/// File formats by kind.
static KINDS: Lists = Lists::new(formats::KINDS);

/// File formats by media type.
static MEDIA_TYPES: Lists = Lists::new(formats::MEDIA_TYPES);

/// Number of buckets among which the values of a property are spread.
const BUCKET_COUNT: usize = 256;

impl FileFormat {
    /// Returns all file formats of the given [`Kind`].
    ///
    /// # Examples
    ///
    /// Basic usage:
    ///
    /// ```
    /// use file_format::{FileFormat, Kind};
    ///
    /// let formats = FileFormat::from_kind(Kind::Image);
    /// assert!(formats.contains(&FileFormat::PortableNetworkGraphics));
    /// assert!(formats.contains(&FileFormat::JointPhotographicExpertsGroup));
    ///```
    #[must_use]
    pub fn from_kind(kind: Kind) -> &'static [Self] {
        KINDS.find(&[kind as u8], |fmt| fmt.kind() == kind)
    }

    /// Returns all file formats that use the given file extension.
    ///
    /// The lookup is case-insensitive and a leading `.` is stripped automatically.
    ///
    /// Multiple file formats can share the same extension, so this returns a slice.
    ///
    /// # Examples
    ///
    /// Basic usage:
    ///
    /// ```
    /// use file_format::FileFormat;
    ///
    /// let formats = FileFormat::from_extension("jpg");
    /// assert!(formats.contains(&FileFormat::JointPhotographicExpertsGroup));
    ///
    /// // Case-insensitive and leading dot is stripped.
    /// assert_eq!(FileFormat::from_extension(".JPG"), FileFormat::from_extension("jpg"));
    ///```
    ///
    /// Retrieves the file formats from the extension of a path:
    ///
    /// ```
    /// use file_format::FileFormat;
    /// use std::path::Path;
    ///
    /// let extension = Path::new("photo.jpg").extension().unwrap_or_default();
    /// let formats = FileFormat::from_extension(extension);
    /// assert!(formats.contains(&FileFormat::JointPhotographicExpertsGroup));
    ///```
    #[must_use]
    pub fn from_extension<S: AsRef<OsStr>>(extension: S) -> &'static [Self] {
        let extension = extension.as_ref().as_encoded_bytes();
        let extension = extension.strip_prefix(b".").unwrap_or(extension);
        EXTENSIONS.find(extension, |fmt| {
            fmt.extension().as_bytes().eq_ignore_ascii_case(extension)
        })
    }

    /// Returns all file formats that use the given media type.
    ///
    /// The lookup is case-insensitive and ignores the parameters, such as `charset`.
    ///
    /// Multiple file formats can share the same media type, so this returns a slice.
    ///
    /// # Examples
    ///
    /// Basic usage:
    ///
    /// ```
    /// use file_format::FileFormat;
    ///
    /// let formats = FileFormat::from_media_type("image/jpeg");
    /// assert!(formats.contains(&FileFormat::JointPhotographicExpertsGroup));
    ///
    /// // Case-insensitive and parameters are ignored.
    /// assert_eq!(
    ///     FileFormat::from_media_type("Text/HTML; charset=utf-8"),
    ///     FileFormat::from_media_type("text/html")
    /// );
    ///```
    #[doc(alias = "mime")]
    #[must_use]
    pub fn from_media_type(media_type: &str) -> &'static [Self] {
        let media_type = media_type
            .split_once(';')
            .map_or(media_type, |(media_type, _)| media_type)
            .trim_ascii();
        MEDIA_TYPES.find(media_type.as_bytes(), |fmt| {
            fmt.media_type().eq_ignore_ascii_case(media_type)
        })
    }
}

/// File formats by the values of a property, where the ones that share a value are neighbors.
struct Lists {
    /// Position of the first file format of each bucket, then number of file formats.
    buckets: [u16; BUCKET_COUNT + 1],
    /// File formats of the buckets.
    formats: [FileFormat; FORMATS.len()],
}

impl Lists {
    /// Creates the lists from the values of all the file formats.
    const fn new(values: &[&[u8]]) -> Self {
        // Counts the file formats of each bucket, then turns these numbers into positions.
        let mut buckets = [0; BUCKET_COUNT + 1];
        let mut rank = 0;
        while rank < FORMATS.len() {
            buckets[bucket(values[rank]) + 1] += 1;
            rank += 1;
        }
        let mut index = 0;
        while index < BUCKET_COUNT {
            buckets[index + 1] += buckets[index];
            index += 1;
        }

        // Adds each file format after the last one with the same value, or at the end of the
        // bucket.
        let mut ends = buckets;
        let mut ranks = [0; FORMATS.len()];
        rank = 0;
        while rank < FORMATS.len() {
            let value = values[rank];
            let bucket = bucket(value);
            let (start, end) = (buckets[bucket] as usize, ends[bucket] as usize);
            let mut position = end;
            while position > start && !values[ranks[position - 1]].eq_ignore_ascii_case(value) {
                position -= 1;
            }
            if position == start {
                position = end;
            }
            index = end;
            while index > position {
                ranks[index] = ranks[index - 1];
                index -= 1;
            }
            ranks[position] = rank;
            ends[bucket] += 1;
            rank += 1;
        }

        let mut formats = [FORMATS[0]; FORMATS.len()];
        index = 0;
        while index < FORMATS.len() {
            formats[index] = FORMATS[ranks[index]];
            index += 1;
        }
        Self { buckets, formats }
    }

    /// Finds the file formats that have a value, as `has_value` checks.
    fn find(&self, value: &[u8], has_value: impl Fn(&FileFormat) -> bool) -> &[FileFormat] {
        let bucket = bucket(value);
        let (start, end) = (self.buckets[bucket], self.buckets[bucket + 1]);
        let formats = &self.formats[usize::from(start)..usize::from(end)];
        let start = formats.iter().position(&has_value);
        let list = &formats[start.unwrap_or(formats.len())..];
        let count = list.iter().take_while(|fmt| has_value(fmt)).count();
        &list[..count]
    }
}

/// Chooses the bucket of a value from its size and its last bytes, whatever the case of its ASCII
/// letters.
const fn bucket(value: &[u8]) -> usize {
    let mut number = value.len();
    let mut index = value.len();
    while index > value.len().saturating_sub(3) {
        index -= 1;
        number = number * 31 + (value[index] | 0x20) as usize;
    }
    number % BUCKET_COUNT
}
