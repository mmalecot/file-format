//! Detects data from readers, whatever the way they give the bytes.

use file_format::FileFormat;
use std::{
    fs,
    io::{Cursor, Error, ErrorKind, Read, Result, Seek, SeekFrom},
    path::PathBuf,
};

/// Reader that counts the bytes it is asked for, and that can return few of them or fail.
struct TestReader<R> {
    /// Reader of all the bytes.
    inner: R,
    /// Maximum number of bytes that a call returns, after being interrupted a first time.
    limit: Option<usize>,
    /// Flag indicating if the last call was interrupted.
    is_interrupted: bool,
    /// Number of bytes that the reader was asked for.
    requested: usize,
    /// Number of bytes that can be asked for before the calls fail.
    failure: Option<usize>,
}

impl<R> TestReader<R> {
    /// Creates a reader that has no limit.
    fn new(inner: R) -> Self {
        Self {
            inner,
            limit: None,
            is_interrupted: false,
            requested: 0,
            failure: None,
        }
    }
}

impl<R: Read> Read for TestReader<R> {
    fn read(&mut self, buffer: &mut [u8]) -> Result<usize> {
        if self.failure.is_some_and(|size| self.requested >= size) {
            return Err(Error::other("failure"));
        }
        let Some(limit) = self.limit else {
            self.requested += buffer.len();
            return self.inner.read(buffer);
        };
        self.is_interrupted = !self.is_interrupted;
        if self.is_interrupted {
            return Err(ErrorKind::Interrupted.into());
        }
        let size = buffer.len().min(limit);
        self.inner.read(&mut buffer[..size])
    }
}

impl<R: Seek> Seek for TestReader<R> {
    fn seek(&mut self, position: SeekFrom) -> Result<u64> {
        self.inner.seek(position)
    }
}

/// Returns the paths and the content of all the fixtures.
fn fixtures() -> impl Iterator<Item = (PathBuf, Vec<u8>)> {
    fs::read_dir("fixtures")
        .unwrap()
        .map(|directory| directory.unwrap().path())
        .filter(|path| path.is_dir())
        .flat_map(|directory| fs::read_dir(directory).unwrap())
        .map(|file| {
            let path = file.unwrap().path();
            let data = fs::read(&path).unwrap();
            (path, data)
        })
}

#[test]
fn test_reader_failures() {
    let data = [b"\x89PNG\r\n\x1A\n".as_slice(), &[0; 100_000]].concat();
    for (failure, is_detected) in [(0, false), (1, true)] {
        let mut reader = TestReader::new(Cursor::new(&data));
        reader.failure = Some(failure);
        assert_eq!(FileFormat::from_reader(reader).is_ok(), is_detected);
    }

    // The signature is enough when the next pages cannot be read
    let data = [b"PK\x03\x04".as_slice(), &[0; 100_000]].concat();
    let mut reader = TestReader::new(Cursor::new(&data));
    reader.failure = Some(1);
    assert_eq!(FileFormat::from_reader(reader).unwrap(), FileFormat::Zip);
}

#[test]
fn test_reader_failures_after_first_page() {
    // The file format is the one that the first page tells
    for (path, mut data) in fixtures() {
        data.resize(data.len().max(8_192), 0);
        let mut reader = TestReader::new(Cursor::new(&data));
        reader.failure = Some(1);
        assert_eq!(
            FileFormat::from_reader(reader).unwrap(),
            FileFormat::from_bytes(&data[..4_096]),
            "{}",
            path.display()
        );
    }
}

#[test]
fn test_reader_page_count() {
    // The size of the data has no effect on what is read
    for (start, end) in [
        (b"\x89PNG\r\n\x1A\n".as_slice(), b"\0".as_slice()),
        (b"Text\n", b"Text\n"),
        (b"{\n  \"a\": [", b"1\n]}\n"),
        (
            b"PK\x03\x04",
            b"PK\x05\x06\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0",
        ),
    ] {
        let data = [start, &b"1,\n".repeat(1_000_000), end].concat();
        let mut reader = TestReader::new(Cursor::new(&data));
        FileFormat::from_reader(&mut reader).unwrap();
        assert!(reader.requested <= 65_536, "{} bytes", reader.requested);
    }
}

#[test]
fn test_reader_position() {
    // The data are read from their start, and the reader goes back to where it was
    let data = fs::read("fixtures/document/office_open_xml_document.docx").unwrap();
    let fmt = FileFormat::from_bytes(&data);
    let mut reader = Cursor::new(&data);
    for position in [0, 16, data.len() as u64] {
        reader.set_position(position);
        assert_eq!(FileFormat::from_reader(&mut reader).unwrap(), fmt);
        assert_eq!(reader.position(), position);
    }
}

#[test]
fn test_reader_short_reads() {
    for (path, data) in fixtures() {
        let fmt = FileFormat::from_bytes(&data);
        for limit in [None, Some(1), Some(1_000)] {
            let mut reader = TestReader::new(Cursor::new(&data));
            reader.limit = limit;
            let read_fmt = FileFormat::from_reader(reader).unwrap();
            assert_eq!(read_fmt, fmt, "{}", path.display());
        }
    }
}
