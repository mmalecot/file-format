//! Helpers that read, decode and search bytes.

use std::io::*;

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

/// Reads bytes at an offset, without the reader when `bytes`, the beginning of its data, holds them.
#[allow(dead_code)]
pub(crate) fn read_at<R: Read + Seek>(
    bytes: &[u8],
    mut reader: R,
    offset: u64,
    size: usize,
) -> Result<Vec<u8>> {
    let held = usize::try_from(offset)
        .ok()
        .and_then(|offset| bytes.get(offset..)?.get(..size));
    match held {
        Some(bytes) => Ok(bytes.to_vec()),
        None => {
            reader.seek(SeekFrom::Start(offset))?;
            reader.read_bytes(size)
        }
    }
}

/// Extension trait providing typed binary read helpers on top of [`Read`].
#[allow(dead_code)]
pub(crate) trait ReadData: Read {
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

    /// Reads a `u16` value in big-endian byte order.
    #[inline]
    fn read_u16_be(&mut self) -> Result<u16> {
        let mut buf = [0; 2];
        self.read_exact(&mut buf)?;
        Ok(u16::from_be_bytes(buf))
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
