//! Helpers that decode and search bytes.

/// Extension trait for numbers held by a slice of bytes.
#[allow(dead_code)]
pub(crate) trait GetNumber: AsRef<[u8]> {
    /// Returns the bytes at an offset.
    #[inline]
    fn chunk_at<const N: usize>(&self, offset: usize) -> Option<[u8; N]> {
        self.as_ref().get(offset..)?.first_chunk().copied()
    }

    /// Returns the `u16` value at an offset, in big-endian byte order.
    #[inline]
    fn u16_be_at(&self, offset: usize) -> Option<u16> {
        self.chunk_at(offset).map(u16::from_be_bytes)
    }

    /// Returns the `u16` value at an offset, in little-endian byte order.
    #[inline]
    fn u16_le_at(&self, offset: usize) -> Option<u16> {
        self.chunk_at(offset).map(u16::from_le_bytes)
    }

    /// Returns the `u32` value at an offset, in big-endian byte order.
    #[inline]
    fn u32_be_at(&self, offset: usize) -> Option<u32> {
        self.chunk_at(offset).map(u32::from_be_bytes)
    }

    /// Returns the `u32` value at an offset, in little-endian byte order.
    #[inline]
    fn u32_le_at(&self, offset: usize) -> Option<u32> {
        self.chunk_at(offset).map(u32::from_le_bytes)
    }

    /// Returns the `u64` value at an offset, in little-endian byte order.
    #[inline]
    fn u64_le_at(&self, offset: usize) -> Option<u64> {
        self.chunk_at(offset).map(u64::from_le_bytes)
    }
}

impl<T: AsRef<[u8]> + ?Sized> GetNumber for T {}

/// Reads a number of any size, in big-endian or little-endian byte order.
#[allow(dead_code)]
pub(crate) fn read_number(bytes: &[u8], is_big_endian: bool) -> u64 {
    let add = |number, &byte: &u8| number << 8 | u64::from(byte);
    if is_big_endian {
        bytes.iter().fold(0, add)
    } else {
        bytes.iter().rev().fold(0, add)
    }
}

/// Extension trait for byte-pattern searching using a Boyer-Moore-Horspool algorithm.
#[allow(dead_code)]
pub(crate) trait FindBytes: AsRef<[u8]> {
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
        let shift = |size: usize| size.min(u8::MAX.into()) as u8;
        let mut shift_table = [shift(pat.len()); 256];
        for (index, &byte) in pat.iter().enumerate().take(pat.len() - 1) {
            shift_table[usize::from(byte)] = shift(pat.len() - 1 - index);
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
            data_index += usize::from(shift_table[usize::from(data[data_index])]);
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
        let shift = |size: usize| size.min(u8::MAX.into()) as u8;
        let mut shift_table = [shift(pat.len()); 256];
        for (index, &byte) in pat.iter().rev().enumerate().take(pat.len() - 1) {
            shift_table[usize::from(byte)] = shift(pat.len() - 1 - index);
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
            let shift = shift_table[usize::from(data[data_index])];
            data_index = match data_index.checked_sub(shift.into()) {
                Some(data_index) => data_index,
                _ => break,
            }
        }
        None
    }
}

/// Blanket implementation for all `AsRef<[u8]>` types.
impl<B: AsRef<[u8]> + ?Sized> FindBytes for B {}
