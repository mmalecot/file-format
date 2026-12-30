//! Index of the signatures, which the compiler builds from the definitions of the formats.
//!
//! Four bytes of the data lead to the few signatures that can match them. The index holds no
//! pointer, so there is nothing to relocate when a program starts, and processes share its memory.

use crate::{
    FileFormat,
    data::{Data, PAGE_SIZE},
    formats::SIGNATURES,
};

/// Index of all the signatures.
static INDEX: Index<{ SIGNATURES.len() }, { parts_size(SIGNATURES) }> = Index::new(SIGNATURES);

/// Offsets of the bytes that lead to a group of signatures, which are the most frequent ones.
const KEY_OFFSETS: [usize; 4] = [0, 2, 4, 1080];

/// Group of the signatures that hold none of these bytes.
const OTHER_GROUP: usize = 256 * KEY_OFFSETS.len();

/// Group of the signatures that the first page of the data does not hold.
const FAR_GROUP: usize = OTHER_GROUP + 1;

/// Number of groups.
const GROUP_COUNT: usize = FAR_GROUP + 1;

/// Size of what precedes the value of a part: its offset, then its own size.
const PART_HEADER_SIZE: usize = 3;

/// Bit of the size of a value that tells that the data must differ from it.
const NEGATION: u8 = 0x80;

/// Size that all the signatures are under.
const SIGNATURE_LIMIT: usize = 128;

impl FileFormat {
    /// Attempts to identify the file format from the signatures that the first page of data can
    /// hold.
    pub(crate) fn from_signature(start: &[u8]) -> Option<Self> {
        INDEX.find(start)
    }

    /// Attempts to identify the file format from the other signatures.
    pub(crate) fn from_far_signature(data: &mut Data<'_>) -> Option<Self> {
        // The size spares the reads after the end of the data.
        data.len()?;
        INDEX.find_far(data)
    }
}

/// Signature of a file format, whose parts must all match.
pub(crate) struct Signature {
    /// File format that the signature tells.
    pub(crate) fmt: FileFormat,
    /// Parts of the signature.
    pub(crate) parts: &'static [Part<'static>],
}

impl Signature {
    /// Returns the group that leads to the signature.
    const fn group(&self) -> usize {
        let mut index = 0;
        while index < self.parts.len() {
            if self.parts[index].end() > PAGE_SIZE {
                return FAR_GROUP;
            }
            index += 1;
        }
        let mut key = 0;
        while key < KEY_OFFSETS.len() {
            let mut index = 0;
            while index < self.parts.len() {
                let part = &self.parts[index];
                if part.offset == KEY_OFFSETS[key] && !part.is_negated {
                    return 256 * key + part.value[0] as usize;
                }
                index += 1;
            }
            key += 1;
        }
        OTHER_GROUP
    }

    /// Returns the number of bytes that the data must hold.
    const fn size(&self) -> usize {
        let mut size = 0;
        let mut index = 0;
        while index < self.parts.len() {
            let part = &self.parts[index];
            if !part.is_negated {
                size += part.value.len();
            }
            index += 1;
        }
        size
    }

    /// Returns the longest part of the signature.
    const fn longest_part(&self) -> &Part<'static> {
        let mut longest = &self.parts[0];
        let mut index = 1;
        while index < self.parts.len() {
            let part = &self.parts[index];
            if !part.is_negated && (longest.is_negated || part.value.len() >= longest.value.len()) {
                longest = part;
            }
            index += 1;
        }
        longest
    }
}

/// Part of a signature.
pub(crate) struct Part<'a> {
    /// Offset of the value in the data.
    pub(crate) offset: usize,
    /// Value that the data must hold.
    pub(crate) value: &'a [u8],
    /// Flag indicating if the data must differ from the value instead.
    pub(crate) is_negated: bool,
}

impl Part<'_> {
    /// Returns the offset of the end of the value in the data.
    const fn end(&self) -> usize {
        self.offset + self.value.len()
    }

    /// Checks the bytes that the data hold at the offset, if there are enough of them.
    fn matches(&self, held: Option<&[u8]>) -> bool {
        held.is_some_and(|held| (held == self.value) != self.is_negated)
    }
}

/// Entry of the index, for a signature.
#[derive(Clone, Copy)]
struct Entry {
    /// File format that the signature tells.
    fmt: FileFormat,
    /// Rank of the signature, from the longest to the shortest.
    rank: u16,
    /// Position of its parts.
    parts: u16,
    /// Offset of the end of its longest part, which few other data hold.
    offset: u16,
    /// Last bytes of this part.
    value: u32,
    /// Mask of these bytes, which are less than 4 when the part is shorter.
    mask: u32,
}

/// Index of `COUNT` signatures, whose parts take `SIZE` bytes.
struct Index<const COUNT: usize, const SIZE: usize> {
    /// Position of the first entry of each group, then number of entries.
    groups: [u16; GROUP_COUNT + 1],
    /// Entries of the signatures, from the longest to the shortest inside each group.
    entries: [Entry; COUNT],
    /// Parts of the signatures. The ones of a signature follow their number, and each value follows
    /// its header.
    parts: [u8; SIZE],
}

impl<const COUNT: usize, const SIZE: usize> Index<COUNT, SIZE> {
    /// Builds the index of signatures.
    const fn new(signatures: &[Signature]) -> Self {
        assert!(COUNT <= u16::MAX as usize && SIZE <= u16::MAX as usize);

        // Counts the signatures of each group, then turns these numbers into positions.
        let mut groups = [0; GROUP_COUNT + 1];
        let mut position = 0;
        while position < COUNT {
            groups[signatures[position].group() + 1] += 1;
            position += 1;
        }
        let mut group = 0;
        while group < GROUP_COUNT {
            groups[group + 1] += groups[group];
            group += 1;
        }

        // Adds the signatures to their groups.
        let positions = longest_first::<COUNT>(signatures);
        let mut next_entries = groups;
        let mut entries = [Entry {
            fmt: FileFormat::ArbitraryBinaryData,
            rank: 0,
            parts: 0,
            offset: 0,
            value: 0,
            mask: 0,
        }; COUNT];
        let mut parts = [0; SIZE];
        let mut size = 0;
        let mut rank = 0;
        while rank < COUNT {
            // Keeps the last bytes of the longest part.
            let signature = &signatures[positions[rank]];
            let longest = signature.longest_part();
            let start = longest.value.len().saturating_sub(4);
            let (mut value, mut mask) = (0, 0);
            let mut index = start;
            while index < longest.value.len() {
                let shift = 8 * (index - start);
                value |= (longest.value[index] as u32) << shift;
                mask |= 0xFF << shift;
                index += 1;
            }

            // Adds the entry.
            let next = &mut next_entries[signature.group()];
            entries[*next as usize] = Entry {
                fmt: signature.fmt,
                rank: rank as u16,
                parts: size as u16,
                offset: (longest.offset + start) as u16,
                value,
                mask,
            };
            *next += 1;

            // Adds the parts.
            parts[size] = signature.parts.len() as u8;
            size += 1;
            index = 0;
            while index < signature.parts.len() {
                let part = &signature.parts[index];
                assert!(part.end() <= u16::MAX as usize);
                assert!(part.value.len() < NEGATION as usize);
                [parts[size], parts[size + 1]] = (part.offset as u16).to_le_bytes();
                parts[size + 2] = part.value.len() as u8;
                if part.is_negated {
                    parts[size + 2] |= NEGATION;
                }
                size += PART_HEADER_SIZE;
                let mut position = 0;
                while position < part.value.len() {
                    parts[size + position] = part.value[position];
                    position += 1;
                }
                size += part.value.len();
                index += 1;
            }
            rank += 1;
        }
        Self {
            groups,
            entries,
            parts,
        }
    }

    /// Finds the file format of the first signature that matches the first page of data.
    fn find(&self, start: &[u8]) -> Option<FileFormat> {
        let keys = KEY_OFFSETS.iter().enumerate();
        let groups = keys
            .filter_map(|(key, &offset)| Some(256 * key + usize::from(*start.get(offset)?)))
            .chain([OTHER_GROUP]);
        let mut found: Option<&Entry> = None;
        for group in groups {
            found = self
                .group(group)
                .iter()
                .take_while(|entry| found.is_none_or(|found| entry.rank < found.rank))
                .find(|entry| {
                    // Compares the end of the longest part first, unless the data end just after
                    // it.
                    let end = start.get(usize::from(entry.offset)..);
                    end.and_then(<[u8]>::first_chunk)
                        .is_none_or(|end| u32::from_le_bytes(*end) & entry.mask == entry.value)
                        && self
                            .parts(entry)
                            .all(|part| part.matches(start.get(part.offset..part.end())))
                })
                .or(found);
        }
        found.map(|entry| entry.fmt)
    }

    /// Finds the file format of the first signature that matches data after their first page.
    fn find_far(&self, data: &mut Data<'_>) -> Option<FileFormat> {
        let mut entries = self.group(FAR_GROUP).iter();
        let found = entries.find(|entry| {
            self.parts(entry)
                .all(|part| part.matches(data.read(part.offset as u64, part.value.len())))
        });
        found.map(|entry| entry.fmt)
    }

    /// Returns the entries of a group.
    fn group(&self, group: usize) -> &[Entry] {
        &self.entries[usize::from(self.groups[group])..usize::from(self.groups[group + 1])]
    }

    /// Returns the parts of a signature.
    fn parts(&self, entry: &Entry) -> impl Iterator<Item = Part<'_>> {
        let start = usize::from(entry.parts);
        let count = self.parts.get(start).copied().unwrap_or_default();
        let mut parts = &self.parts[start + 1..];
        (0..count).map_while(move |_| {
            let ([low, high, size], rest) = parts.split_first_chunk()?;
            let (value, rest) = rest.split_at_checked(usize::from(size & !NEGATION))?;
            parts = rest;
            Some(Part {
                offset: u16::from_le_bytes([*low, *high]).into(),
                value,
                is_negated: size & NEGATION != 0,
            })
        })
    }
}

/// Returns the positions of `COUNT` signatures from the longest to the shortest, because the longer
/// ones are more specific, then in the order of the definitions.
const fn longest_first<const COUNT: usize>(signatures: &[Signature]) -> [usize; COUNT] {
    // Counts the signatures that are longer than each size, to know the first rank of this size.
    let mut next_ranks = [0; SIGNATURE_LIMIT];
    let mut position = 0;
    while position < COUNT {
        let mut size = signatures[position].size();
        while size > 0 {
            size -= 1;
            next_ranks[size] += 1;
        }
        position += 1;
    }

    // Gives each signature the next rank of its size.
    let mut positions = [0; COUNT];
    position = 0;
    while position < COUNT {
        let next = &mut next_ranks[signatures[position].size()];
        positions[*next] = position;
        *next += 1;
        position += 1;
    }
    positions
}

/// Returns the size of the parts of signatures in the index.
const fn parts_size(signatures: &[Signature]) -> usize {
    let mut size = 0;
    let mut position = 0;
    while position < signatures.len() {
        let parts = signatures[position].parts;
        size += 1;
        let mut index = 0;
        while index < parts.len() {
            size += PART_HEADER_SIZE + parts[index].value.len();
            index += 1;
        }
        position += 1;
    }
    size
}
