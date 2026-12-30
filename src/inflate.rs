//! Decompression of the beginning of the data that the DEFLATE algorithm compressed, as specified
//! by [RFC 1951](https://www.rfc-editor.org/rfc/rfc1951).

use crate::bytes::GetNumber;

/// Order of the lengths of the codes that compress the other lengths.
const CODE_LENGTH_ORDER: [usize; 19] = [
    16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15,
];

/// Smallest distances of the distance symbols, and numbers of bits to add to them.
const DISTANCES: [(usize, usize); 30] = [
    (1, 0),
    (2, 0),
    (3, 0),
    (4, 0),
    (5, 1),
    (7, 1),
    (9, 2),
    (13, 2),
    (17, 3),
    (25, 3),
    (33, 4),
    (49, 4),
    (65, 5),
    (97, 5),
    (129, 6),
    (193, 6),
    (257, 7),
    (385, 7),
    (513, 8),
    (769, 8),
    (1025, 9),
    (1537, 9),
    (2049, 10),
    (3073, 10),
    (4097, 11),
    (6145, 11),
    (8193, 12),
    (12289, 12),
    (16385, 13),
    (24577, 13),
];

/// Smallest lengths of the length symbols, and numbers of bits to add to them.
const LENGTHS: [(usize, usize); 29] = [
    (3, 0),
    (4, 0),
    (5, 0),
    (6, 0),
    (7, 0),
    (8, 0),
    (9, 0),
    (10, 0),
    (11, 1),
    (13, 1),
    (15, 1),
    (17, 1),
    (19, 2),
    (23, 2),
    (27, 2),
    (31, 2),
    (35, 3),
    (43, 3),
    (51, 3),
    (59, 3),
    (67, 4),
    (83, 4),
    (99, 4),
    (115, 4),
    (131, 5),
    (163, 5),
    (195, 5),
    (227, 5),
    (258, 0),
];

/// Decompresses data, up to `limit` bytes.
///
/// Returns what precedes the end or the first error, since the data can be cut.
#[cfg_attr(
    not(any(feature = "reader-gzip", feature = "reader-zip")),
    allow(dead_code)
)]
pub(crate) fn inflate(data: &[u8], limit: usize) -> Vec<u8> {
    let mut inflater = Inflater {
        data,
        position: 0,
        output: Vec::new(),
        limit,
    };
    while inflater.output.len() < limit && inflater.inflate_block() == Some(false) {}
    inflater.output.truncate(limit);
    inflater.output
}

/// Checks if data are the beginning of a zlib stream, as specified by
/// [RFC 1950](https://www.rfc-editor.org/rfc/rfc1950).
pub(crate) fn is_zlib(data: &[u8]) -> bool {
    // Size of the decompressed data that other data do not reach without an error.
    const SIZE_LIMIT: usize = 1024;

    // The header tells the method and the size of the window, which is at most 32 KB, and that no
    // dictionary is needed. It is a multiple of 31.
    let header = data.u16_be_at(0).unwrap_or_default();
    if header & 0x8F20 != 0x0800 || header % 31 != 0 {
        return false;
    }

    let mut inflater = Inflater {
        data,
        position: 16,
        output: Vec::new(),
        limit: SIZE_LIMIT,
    };
    while let Some(is_last) = inflater.inflate_block() {
        if inflater.output.len() >= SIZE_LIMIT {
            return true;
        }
        if is_last {
            let checksum = data.u32_be_at(inflater.position.div_ceil(8));
            return checksum == Some(adler32(&inflater.output));
        }
    }
    false
}

/// Calculates the Adler-32 checksum of data.
fn adler32(data: &[u8]) -> u32 {
    let (low, high) = data.iter().fold((1, 0), |(low, high), &byte| {
        let low = (low + u32::from(byte)) % 65521;
        (low, (high + low) % 65521)
    });
    high << 16 | low
}

/// State of a decompression.
struct Inflater<'a> {
    /// Compressed data.
    data: &'a [u8],
    /// Number of bits already read.
    position: usize,
    /// Decompressed data.
    output: Vec<u8>,
    /// Size of the decompressed data after which the decompression stops.
    limit: usize,
}

impl Inflater<'_> {
    /// Returns the next bits, at least 16 of them, with zeros after the end of the data.
    fn next_bits(&self) -> usize {
        let data = self.data.get(self.position / 8..).unwrap_or_default();
        let bits = match data {
            [first, second, third, ..] => u32::from_le_bytes([*first, *second, *third, 0]),
            [first, second] => u32::from_le_bytes([*first, *second, 0, 0]),
            [first] => u32::from(*first),
            [] => 0,
        };
        bits as usize >> (self.position % 8)
    }

    /// Skips bits, unless the data end before.
    fn skip_bits(&mut self, count: usize) -> Option<()> {
        self.position += count;
        (self.position <= self.data.len() * 8).then_some(())
    }

    /// Reads a number of at most 16 bits, whose least significant one comes first.
    fn read_bits(&mut self, count: usize) -> Option<usize> {
        let bits = self.next_bits() & ((1 << count) - 1);
        self.skip_bits(count)?;
        Some(bits)
    }

    /// Reads a symbol, whose code starts with its most significant bit.
    fn read_symbol(&mut self, codes: &Codes) -> Option<usize> {
        let mut bits = self.next_bits();
        let (mut code, mut first_code, mut first_index) = (0, 0, 0);
        for (length, &count) in codes.counts.iter().enumerate().skip(1) {
            code |= bits & 1;
            bits >>= 1;
            if let Some(index) = code.checked_sub(first_code).filter(|&index| index < count) {
                self.skip_bits(length)?;
                return codes
                    .symbols
                    .get(first_index + index)
                    .copied()
                    .map(usize::from);
            }
            first_index += count;
            first_code = (first_code + count) << 1;
            code <<= 1;
        }
        None
    }

    /// Decompresses a block, and returns whether it is the last one.
    fn inflate_block(&mut self) -> Option<bool> {
        let is_last = self.read_bits(1)? == 1;
        match self.read_bits(2)? {
            0 => self.copy_block()?,
            1 => {
                // The codes of the literals and of the lengths, then the ones of the distances.
                let mut lengths = [8; 288];
                lengths[144..256].fill(9);
                lengths[256..280].fill(7);
                self.inflate_symbols(&Codes::new(&lengths)?, &Codes::new(&[5; 32])?)?;
            }
            2 => {
                let (literals, distances) = self.read_codes()?;
                self.inflate_symbols(&literals, &distances)?;
            }
            _ => return None,
        }
        Some(is_last)
    }

    /// Copies a block that is not compressed.
    fn copy_block(&mut self) -> Option<()> {
        // The block starts at the next byte, with its size and the complement of it.
        self.position = self.position.next_multiple_of(8);
        let size = self.read_bits(16)?;
        if self.read_bits(16)? != size ^ 0xFFFF {
            return None;
        }
        let data = self.data.get(self.position / 8..)?;
        let block = &data[..size.min(data.len())];
        self.output.extend_from_slice(block);
        self.position += size * 8;
        Some(())
    }

    /// Reads the codes of the literals and of the lengths, then the ones of the distances.
    fn read_codes(&mut self) -> Option<(Codes, Codes)> {
        // Reads the numbers of codes.
        let literal_count = 257 + self.read_bits(5)?;
        let distance_count = 1 + self.read_bits(5)?;
        let code_length_count = 4 + self.read_bits(4)?;

        // Reads the lengths of the codes that compress the other lengths.
        let mut lengths = [0; 19];
        for &index in &CODE_LENGTH_ORDER[..code_length_count] {
            lengths[index] = self.read_bits(3)? as u8;
        }
        let codes = Codes::new(&lengths)?;

        // Reads the other lengths, where some symbols repeat the last one or zero.
        let mut lengths = Vec::new();
        while lengths.len() < literal_count + distance_count {
            let (length, count) = match self.read_symbol(&codes)? {
                16 => (*lengths.last()?, 3 + self.read_bits(2)?),
                17 => (0, 3 + self.read_bits(3)?),
                18 => (0, 11 + self.read_bits(7)?),
                length => (length as u8, 1),
            };
            lengths.resize(lengths.len() + count, length);
        }
        let (literals, distances) = lengths.split_at(literal_count);
        Some((Codes::new(literals)?, Codes::new(distances)?))
    }

    /// Decompresses the symbols of a block.
    fn inflate_symbols(&mut self, literals: &Codes, distances: &Codes) -> Option<()> {
        while self.output.len() < self.limit {
            let symbol = self.read_symbol(literals)?;
            if let Ok(literal) = u8::try_from(symbol) {
                self.output.push(literal);
                continue;
            }

            // The first of the other symbols ends the block.
            let Some(symbol) = symbol.checked_sub(257) else {
                break;
            };

            // Repeats decompressed data, which can overlap the ones they produce.
            let (length, bits) = *LENGTHS.get(symbol)?;
            let length = length + self.read_bits(bits)?;
            let (distance, bits) = *DISTANCES.get(self.read_symbol(distances)?)?;
            let distance = distance + self.read_bits(bits)?;
            let start = self.output.len().checked_sub(distance)?;
            for index in start..start + length {
                self.output.push(self.output[index]);
            }
        }
        Some(())
    }
}

/// Codes of symbols, which depend only on the lengths of the codes.
struct Codes {
    /// Number of codes of each length, in bits.
    counts: [usize; 16],
    /// Symbols, in the order of their codes.
    symbols: [u16; 288],
}

impl Codes {
    /// Creates the codes from their lengths, where the symbols with zero have none.
    ///
    /// Returns `None` if there are too many codes, or too few unless a single symbol has one.
    fn new(lengths: &[u8]) -> Option<Self> {
        let mut counts = [0; 16];
        for &length in lengths {
            counts[usize::from(length)] += 1;
        }
        counts[0] = 0;

        // Each bit doubles the number of codes that are left.
        let mut left_count = 1_usize;
        for &count in &counts[1..] {
            left_count = (2 * left_count).checked_sub(count)?;
        }
        if left_count != 0 && counts.iter().sum::<usize>() > 1 {
            return None;
        }

        // Finds where the symbols of each length start, then sorts them.
        let mut indexes = [0; 16];
        for length in 1..16 {
            indexes[length] = indexes[length - 1] + counts[length - 1];
        }
        let mut symbols = [0; 288];
        for (symbol, &length) in (0..).zip(lengths).filter(|&(_, &length)| length != 0) {
            let index = &mut indexes[usize::from(length)];
            symbols[*index] = symbol;
            *index += 1;
        }
        Some(Self { counts, symbols })
    }
}
