//! Data whose file format is looked for, of which only the useful pages are read.

use std::{
    borrow::Cow,
    io::{ErrorKind, Read, Result, Seek, SeekFrom},
};

/// Size of a page. The first one is enough for most file formats, and a smaller one is not read
/// faster.
pub(crate) const PAGE_SIZE: usize = 4096;

/// Maximum size of the beginning of a text that is read, when its first page does not tell its
/// format.
pub(crate) const START_LIMIT: usize = 10 * PAGE_SIZE;

/// Reader of data. What uses it is compiled only once, whatever its type.
pub(crate) trait ReadSeek: Read + Seek {}

impl<R: Read + Seek> ReadSeek for R {}

/// Data whose file format is looked for.
pub(crate) struct Data<'a> {
    /// First page, or all the data when they are in memory.
    start: &'a [u8],
    /// Reader of the other pages, if any.
    reader: Option<&'a mut dyn ReadSeek>,
    /// Last block that was read, since it often holds what is needed next too.
    block: Vec<u8>,
    /// Offset of the last block.
    block_offset: u64,
    /// Size of the next blocks, which is a page unless `browse` is called.
    block_size: usize,
    /// Size of the data, once it is known.
    len: Option<u64>,
}

impl<'a> Data<'a> {
    /// Creates data that are in memory.
    pub(crate) fn from_bytes(bytes: &'a [u8]) -> Self {
        Self {
            start: bytes,
            reader: None,
            block: Vec::new(),
            block_offset: 0,
            block_size: PAGE_SIZE,
            len: Some(bytes.len() as u64),
        }
    }

    /// Creates data from a reader, whose first page is read into `start`.
    pub(crate) fn from_reader(
        reader: &'a mut dyn ReadSeek,
        start: &'a mut [u8; PAGE_SIZE],
    ) -> Result<Self> {
        let len = fill(reader, start, PAGE_SIZE)?;
        Ok(Self {
            start: &start[..len],
            reader: Some(reader),
            block: Vec::new(),
            block_offset: 0,
            block_size: PAGE_SIZE,
            len: (len < PAGE_SIZE).then_some(len as u64),
        })
    }

    /// Returns the first page.
    pub(crate) fn start(&self) -> &'a [u8] {
        &self.start[..self.start.len().min(PAGE_SIZE)]
    }

    /// Returns the size of the data, which is the one of the first page if the last one cannot be
    /// read.
    pub(crate) fn len(&mut self) -> u64 {
        if let Some(len) = self.len {
            return len;
        }

        // Reads the last page at the same time, since it is often needed too.
        let is_read = self
            .read_block(SeekFrom::End(-(PAGE_SIZE as i64)), PAGE_SIZE)
            .is_some();
        let len = if is_read {
            self.block_offset + PAGE_SIZE as u64
        } else {
            self.start.len() as u64
        };
        self.len = Some(len);
        len
    }

    /// Reads more than a page at once from now on, for what is browsed from its start to its end.
    #[cfg_attr(not(feature = "reader-zip"), allow(dead_code))]
    pub(crate) fn browse(&mut self) {
        self.block_size = 8 * PAGE_SIZE;
    }

    /// Returns the bytes at an offset, less than asked for if the data end before. The size can be
    /// larger than the one of a page, for which this allocates memory.
    pub(crate) fn read_large(&mut self, offset: u64, size: usize) -> Cow<'a, [u8]> {
        let rest = self.len.map_or(u64::MAX, |len| len.saturating_sub(offset));
        let size = rest.min(size as u64) as usize;
        let held = self.held(offset);
        if held.len() >= size {
            return Cow::Borrowed(&held[..size]);
        }

        // Completes the bytes that are in memory.
        let mut bytes = vec![0; size];
        let (start, rest) = bytes.split_at_mut(held.len());
        start.copy_from_slice(held);
        let len = self.reader.as_mut().and_then(|reader| {
            let offset = offset.checked_add(held.len() as u64)?;
            reader.seek(SeekFrom::Start(offset)).ok()?;
            fill(*reader, rest, rest.len()).ok()
        });
        bytes.truncate(held.len() + len.unwrap_or_default());
        Cow::Owned(bytes)
    }

    /// Returns the last bytes of the data, if they are as many. The size is at most the one of a
    /// page.
    pub(crate) fn end(&mut self, size: usize) -> Option<&[u8]> {
        let offset = self.len().checked_sub(size as u64)?;
        self.read(offset, size)
    }

    /// Returns the bytes at an offset, if there are enough of them. The size is at most the one of
    /// a page.
    pub(crate) fn read(&mut self, offset: u64, size: usize) -> Option<&[u8]> {
        Some(self.read_up_to(offset, size)).filter(|bytes| bytes.len() == size)
    }

    /// Returns the bytes at an offset, less than asked for if the data end before. The size is at
    /// most the one of a page.
    pub(crate) fn read_up_to(&mut self, offset: u64, size: usize) -> &[u8] {
        let held = self.held(offset);
        let bytes = if held.len() >= size || self.is_in_memory() {
            held
        } else {
            self.read_from_block(offset, size).unwrap_or_default()
        };
        &bytes[..bytes.len().min(size)]
    }

    /// Returns the bytes at an offset as an array, if there are enough of them.
    pub(crate) fn chunk_at<const N: usize>(&mut self, offset: u64) -> Option<[u8; N]> {
        self.read(offset, N)?.first_chunk().copied()
    }

    /// Returns the bytes in memory from an offset, without the ones of the last block.
    fn held(&self, offset: u64) -> &'a [u8] {
        usize::try_from(offset)
            .ok()
            .and_then(|offset| self.start.get(offset..))
            .unwrap_or_default()
    }

    /// Returns `true` if all the data are in memory.
    fn is_in_memory(&self) -> bool {
        self.len == Some(self.start.len() as u64)
    }

    /// Returns the end of a block that holds the bytes at an offset, from it.
    fn read_from_block(&mut self, offset: u64, size: usize) -> Option<&[u8]> {
        // Leaves out what is after the end of the data.
        let end = offset
            .checked_add(size as u64)?
            .min(self.len.unwrap_or(u64::MAX));
        if offset >= end {
            return None;
        }

        // Keeps the last block if it holds the bytes.
        let block_end = self.block_offset.saturating_add(self.block.len() as u64);
        if offset < self.block_offset || end > block_end {
            // Starts at a multiple of the size of a page, since what comes before is often needed
            // next, unless the block would not hold all the bytes. The last page ends with the
            // data.
            let mut start = offset - offset % PAGE_SIZE as u64;
            if end - start > self.block_size as u64 {
                start = offset;
            }
            if let Some(len) = self.len {
                start = start.min(len.saturating_sub(PAGE_SIZE as u64));
            }
            self.read_block(SeekFrom::Start(start), (end - start) as usize)?;
        }
        self.block.get((offset - self.block_offset) as usize..)
    }

    /// Reads the block at a position, of which at least `min_len` bytes unless the data end before.
    fn read_block(&mut self, position: SeekFrom, min_len: usize) -> Option<()> {
        let reader = self.reader.as_mut()?;
        self.block.resize(self.block_size, 0);
        let len = reader.seek(position).and_then(|offset| {
            self.block_offset = offset;
            fill(*reader, &mut self.block, min_len)
        });
        let len = len.ok();
        self.block.truncate(len.unwrap_or_default());
        len.map(|_| ())
    }
}

/// Fills a buffer with the next bytes of a reader, at least `min_len` of them unless the data end
/// before, and returns their number.
fn fill(reader: &mut dyn ReadSeek, buffer: &mut [u8], min_len: usize) -> Result<usize> {
    let mut len = 0;
    while len < min_len {
        match reader.read(&mut buffer[len..]) {
            Ok(0) => break,
            Ok(count) => len += count,
            Err(error) if error.kind() == ErrorKind::Interrupted => {}
            Err(error) => return Err(error),
        }
    }
    Ok(len)
}
