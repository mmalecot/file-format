//! Detection of the file formats based on text, from their content.

use crate::FileFormat;
use std::{borrow::Cow, io::*};

/// Elements that tell an HTML document without document type, as defined by the
/// [MIME Sniffing Standard](https://mimesniff.spec.whatwg.org), which browsers follow.
const HTML_ELEMENTS: [&str; 14] = [
    "a", "b", "body", "br", "div", "font", "h1", "head", "iframe", "p", "script", "style", "table",
    "title",
];

impl FileFormat {
    /// Attempts to identify the file format of a text that has no signature.
    ///
    /// `bytes` is the beginning of the data, and `reader` gives access to their end.
    pub(crate) fn from_text<R: Read + Seek>(bytes: &[u8], reader: R) -> Option<Self> {
        if cfg!(not(any(
            feature = "reader-html",
            feature = "reader-txt",
            feature = "reader-xml"
        ))) {
            return None;
        }
        let (text, is_plain) = decode(bytes)?;

        // Checks the signatures again when a byte order mark precedes the text.
        if matches!(
            bytes,
            [0xEF, 0xBB, 0xBF, ..] | [0xFE, 0xFF, ..] | [0xFF, 0xFE, ..]
        ) && let Some(fmt) = Self::from_signature(text.as_bytes())
        {
            return Some(fmt);
        }
        Self::from_markup(&text, reader)
            .or_else(|| (cfg!(feature = "reader-txt") && is_plain).then_some(Self::PlainText))
    }

    /// Determines the file format of an XML document.
    ///
    /// `bytes` is the beginning of the document.
    #[cfg(any(feature = "reader-gzip", feature = "reader-xml"))]
    pub(crate) fn from_xml(bytes: &[u8]) -> Self {
        let (text, _) = match bytes {
            [0xFE, 0xFF, ..] | [0xFF, 0xFE, ..] => decode(bytes).unwrap_or_default(),
            _ => decode_utf8(bytes),
        };
        Root::find(&text)
            .and_then(|root| Self::from_root(&root))
            .unwrap_or(Self::ExtensibleMarkupLanguage)
    }

    /// Attempts to identify the file format of a document that starts with a tag, without the
    /// declaration nor the document type that would be its signature.
    fn from_markup<R: Read + Seek>(text: &str, reader: R) -> Option<Self> {
        // Leaves out the scripts of PHP, which start with an instruction.
        let text = text.trim_start();
        if text.starts_with("<?") && !text.starts_with("<?xml") {
            return None;
        }
        let root = Root::find(text)?;
        if cfg!(feature = "reader-html") && root.name.eq_ignore_ascii_case("html") {
            return Some(Self::HypertextMarkupLanguage);
        }
        if let Some(fmt) = Self::from_root(&root).filter(|_| cfg!(feature = "reader-xml")) {
            return Some(fmt);
        }

        // Checks that the document ends with a tag, since other texts can start with one.
        let end = read_end(reader).ok()?;
        let is_html = HTML_ELEMENTS
            .iter()
            .any(|name| root.name.eq_ignore_ascii_case(name));
        if cfg!(feature = "reader-html")
            && is_html
            && root.namespace().is_empty()
            && end.ends_with('>')
        {
            Some(Self::HypertextMarkupLanguage)
        } else if cfg!(feature = "reader-xml")
            && root.has_child()
            && end.ends_with(&format!("</{}>", root.name))
        {
            Some(Self::ExtensibleMarkupLanguage)
        } else {
            None
        }
    }

    /// Attempts to identify the file format of an XML document from its root element.
    fn from_root(root: &Root<'_>) -> Option<Self> {
        let namespace = root.namespace();
        let holds = |value| root.attributes.iter().any(|(_, other)| *other == value);
        Some(match root.local_name() {
            "abiword" | "awml" if root.attribute("template") == Some("true") => {
                Self::AbiwordTemplate
            }
            "abiword" | "awml" => Self::Abiword,
            "amf" => Self::AdditiveManufacturingFormat,
            "ASX" | "Asx" | "asx" => Self::AdvancedStreamRedirector,
            "feed"
                if namespace == "http://www.w3.org/2005/Atom"
                    || namespace == "http://purl.org/atom/ns#" =>
            {
                Self::Atom
            }
            "COLLADA" => Self::CollaborativeDesignActivity,
            "mxfile" | "mxGraphModel" => Self::DrawIo,
            "X3D" => Self::Extensible3d,
            "stylesheet" | "transform" if namespace == "http://www.w3.org/1999/XSL/Transform" => {
                Self::ExtensibleStylesheetLanguageTransformations
            }
            "FictionBook" => Self::Fictionbook,
            "CityModel" | "FeatureCollection"
                if root
                    .attributes
                    .iter()
                    .any(|(_, value)| value.starts_with("http://www.opengis.net/gml")) =>
            {
                Self::GeographyMarkupLanguage
            }
            _ if namespace.starts_with("http://www.opengis.net/gml") => {
                Self::GeographyMarkupLanguage
            }
            "Workbook"
                if namespace.starts_with("http://www.gnumeric.org/")
                    || namespace.starts_with("http://www.gnome.org/gnumeric/") =>
            {
                Self::Gnumeric
            }
            "gpx" => Self::GpsExchangeFormat,
            "html" => Self::HypertextMarkupLanguage,
            "docu" if root.prolog.contains("<?aid ") => Self::IndesignInterchange,
            "kml" => Self::KeyholeMarkupLanguage,
            "math" => Self::MathematicalMarkupLanguage,
            "MPD" => Self::MpegDashMpd,
            "score-partwise" | "score-timewise" => Self::Musicxml,
            "document" if namespace == "urn:oasis:names:tc:opendocument:xmlns:office:1.0" => {
                match root.attribute("office:mimetype")? {
                    "application/vnd.oasis.opendocument.graphics" => {
                        Self::OpendocumentGraphicsFlatXml
                    }
                    "application/vnd.oasis.opendocument.presentation" => {
                        Self::OpendocumentPresentationFlatXml
                    }
                    "application/vnd.oasis.opendocument.spreadsheet" => {
                        Self::OpendocumentSpreadsheetFlatXml
                    }
                    "application/vnd.oasis.opendocument.text" => Self::OpendocumentTextFlatXml,
                    _ => return None,
                }
            }
            "osm" => Self::OpenstreetmapXml,
            "plist" => Self::PropertyListXml,
            "rss" => Self::ReallySimpleSyndication,
            "SVG" | "svg" => Self::ScalableVectorGraphics,
            "Envelope"
                if namespace == "http://schemas.xmlsoap.org/soap/envelope/"
                    || namespace == "http://www.w3.org/2003/05/soap-envelope" =>
            {
                Self::SimpleObjectAccessProtocol
            }
            _ if root.name.eq_ignore_ascii_case("sami") => {
                Self::SynchronizedAccessibleMediaInterchange
            }
            "map" if root.attribute("orientation").is_some() => Self::TiledMapXml,
            "tileset" => Self::TiledTilesetXml,
            "tt" if namespace.starts_with("http://www.w3.org/ns/ttml") => {
                Self::TimedTextMarkupLanguage
            }
            "TrainingCenterDatabase" => Self::TrainingCenterXml,
            "UOF" if holds("vnd.uof.presentation") => Self::UniformOfficeFormatPresentation,
            "UOF" if holds("vnd.uof.spreadsheet") => Self::UniformOfficeFormatSpreadsheet,
            "UOF" if holds("vnd.uof.text") => Self::UniformOfficeFormatText,
            "USFSubtitles" => Self::UniversalSubtitleFormat,
            "xliff" => Self::XmlLocalizationInterchangeFileFormat,
            "schema" if namespace == "http://www.w3.org/2001/XMLSchema" => {
                Self::XmlSchemaDefinition
            }
            "playlist" if namespace == "http://xspf.org/ns/0/" => Self::XmlShareablePlaylistFormat,
            _ => return None,
        })
    }
}

/// Start tag of the root element of a markup document.
struct Root<'a> {
    /// Comments, instructions and document type that precede the tag.
    prolog: &'a str,
    /// Name of the element, with its namespace prefix.
    name: &'a str,
    /// Names and values of the attributes, the declarations of namespaces included.
    attributes: Vec<(&'a str, &'a str)>,
    /// Text that follows the tag, unless the tag breaks the syntax of XML.
    content: Option<&'a str>,
}

impl<'a> Root<'a> {
    /// Finds the tag after the comments, the instructions and the document type that can precede it.
    fn find(document: &'a str) -> Option<Self> {
        let mut text = document;
        loop {
            let markup = text.trim_start().strip_prefix('<')?;
            text = if let Some(instruction) = markup.strip_prefix('?') {
                instruction.split_once("?>")?.1
            } else if let Some(comment) = markup.strip_prefix("!--") {
                comment.split_once("-->")?.1
            } else if let Some(document_type) = markup.strip_prefix('!') {
                // The document type of HTML is enough, since the tags of its elements are optional.
                let mut words = document_type.split(['>', ' ', '\t', '\r', '\n']);
                let mut next_is = |word| words.next().is_some_and(|w| w.eq_ignore_ascii_case(word));
                if next_is("doctype") && next_is("html") {
                    return Some(Self {
                        prolog: "",
                        name: "html",
                        attributes: Vec::new(),
                        content: None,
                    });
                }

                // Declarations between square brackets can precede the end of the document type.
                let end = document_type.find(['[', '>'])?;
                let (_, declarations) = document_type.split_at(end);
                let (_, end) = declarations
                    .strip_prefix('[')
                    .map_or(Some(("", declarations)), |text| text.split_once(']'))?;
                end.split_once('>')?.1
            } else {
                let prolog = &document[..document.len() - markup.len()];
                return Some(Self::parse(prolog, markup));
            };
        }
    }

    /// Parses the tag from the name of the element.
    fn parse(prolog: &'a str, tag: &'a str) -> Self {
        let end = tag.find([' ', '\t', '\r', '\n', '/', '>']);
        let (name, mut tag) = tag.split_at(end.unwrap_or(tag.len()));
        let mut attributes = Vec::new();
        let content = loop {
            tag = tag.trim_start();
            if let Some(content) = tag.strip_prefix("/>").or(tag.strip_prefix('>')) {
                break Some(content);
            }
            let attribute = tag.split_once('=').and_then(|(name, value)| {
                let name = name.trim_end();
                let value = value.trim_start();
                let quote = value
                    .chars()
                    .next()
                    .filter(|&char| char == '"' || char == '\'')?;
                let (value, tag) = value[1..].split_once(quote)?;
                let is_name =
                    !name.contains(|char: char| char.is_whitespace() || "<>\"'".contains(char));
                is_name.then_some(((name, value), tag))
            });
            let Some((attribute, next)) = attribute else {
                break None;
            };
            attributes.push(attribute);
            tag = next;
        };
        Self {
            prolog,
            name,
            attributes,
            content,
        }
    }

    /// Returns `true` if another tag follows this one, unlike in the texts that a tag only wraps.
    fn has_child(&self) -> bool {
        self.content
            .is_some_and(|content| content.trim_start().starts_with('<'))
    }

    /// Returns the value of an attribute.
    fn attribute(&self, name: &str) -> Option<&'a str> {
        self.attributes
            .iter()
            .find_map(|&(other, value)| (other == name).then_some(value))
    }

    /// Returns the name of the element without its namespace prefix.
    fn local_name(&self) -> &'a str {
        self.name.rsplit(':').next().unwrap_or_default()
    }

    /// Returns the namespace of the element.
    fn namespace(&self) -> &'a str {
        match self.name.split_once(':') {
            Some((prefix, _)) => self.attribute(&format!("xmlns:{prefix}")),
            None => self.attribute("xmlns"),
        }
        .unwrap_or_default()
    }
}

/// Decodes a text in UTF-8 or, after a byte order mark, in UTF-16.
///
/// If the text is in another encoding, only its beginning is decoded, without the characters outside
/// of ASCII. The flag that comes with it indicates if the bytes can be the ones of a plain text.
/// Returns `None` if they are not the ones of a text.
fn decode(bytes: &[u8]) -> Option<(Cow<'_, str>, bool)> {
    let text = match bytes {
        [0xFE, 0xFF, units @ ..] => decode_utf16(units, u16::from_be_bytes)?,
        [0xFF, 0xFE, units @ ..] => decode_utf16(units, u16::from_le_bytes)?,
        _ => {
            // MS-DOS could end a text with a substitute character.
            let end = bytes.iter().rposition(|&byte| byte != 0x1A);
            let bytes = &bytes[..end.map_or(0, |index| index + 1)];
            return is_text(bytes).then(|| decode_utf8(bytes));
        }
    };
    is_text(text.as_bytes()).then_some((text.into(), true))
}

/// Checks if a byte is a control character, apart from white space and from the escape character,
/// with which programs color their output.
fn is_control(byte: &u8) -> bool {
    matches!(byte, 0x00..=0x08 | 0x0E..=0x1A | 0x1C..=0x1F | 0x7F)
}

/// Checks if bytes are the ones of a text, where no character is null and few are control ones.
fn is_text(bytes: &[u8]) -> bool {
    // Counts the control characters by blocks, whose size fits in a byte to be faster.
    let count_controls = |block: &[u8]| {
        let add = |count: u8, byte| count + u8::from(is_control(byte));
        usize::from(block.iter().fold(0, add))
    };
    !bytes.contains(&0) && bytes.chunks(255).map(count_controls).sum::<usize>() <= bytes.len() / 32
}

/// Checks if the bytes of a text can be the ones of an encoding that extends ASCII, such as
/// ISO 8859-1.
fn is_extended_ascii(bytes: &[u8]) -> bool {
    // Size from which random data always have a control character.
    const RANDOM_LIMIT: usize = 64;

    // Binary data have control characters or, like the pixels of images, almost no white space. The
    // smallest ones can look like a text by chance, but seldom like one that is mostly in ASCII.
    let count = |is_counted: fn(&u8) -> bool| bytes.iter().filter(|byte| is_counted(byte)).count();
    count(is_control) == 0
        && count(u8::is_ascii_whitespace) * 100 >= bytes.len()
        && (bytes.len() >= RANDOM_LIMIT || count(|byte| !byte.is_ascii()) * 5 <= bytes.len())
}

/// Decodes a text in UTF-8, whose last character can be cut by the end of the bytes.
///
/// If the text is in another encoding, only its beginning is decoded, without the characters outside
/// of ASCII. The flag that comes with it indicates if the bytes can be the ones of a plain text.
fn decode_utf8(bytes: &[u8]) -> (Cow<'_, str>, bool) {
    // Maximum size of the text that is decoded when it is in another encoding.
    const OTHER_LIMIT: usize = 8192;

    let bytes = bytes.strip_prefix(b"\xEF\xBB\xBF").unwrap_or(bytes);
    let end = match std::str::from_utf8(bytes) {
        Ok(text) => return (Cow::Borrowed(text), true),
        Err(error) if error.error_len().is_none() => error.valid_up_to(),
        Err(_) => 0,
    };
    match std::str::from_utf8(&bytes[..end]) {
        Ok(text) if !text.is_empty() => (Cow::Borrowed(text), true),
        _ => (
            String::from_utf8_lossy(&bytes[..bytes.len().min(OTHER_LIMIT)]),
            is_extended_ascii(bytes),
        ),
    }
}

/// Decodes a text in UTF-16, whose last character can be cut by the end of the bytes.
fn decode_utf16(bytes: &[u8], unit: fn([u8; 2]) -> u16) -> Option<String> {
    let (units, _) = bytes.as_chunks();
    let mut units: Vec<_> = units.iter().copied().map(unit).collect();
    if units
        .last()
        .is_some_and(|unit| (0xD800..0xDC00).contains(unit))
    {
        units.pop();
    }
    String::from_utf16(&units).ok()
}

/// Reads the end of a markup document, without the white space that follows it.
fn read_end<R: Read + Seek>(mut reader: R) -> Result<String> {
    // Maximum size of the end.
    const END_LIMIT: u64 = 1024;

    // Reads the end.
    let len = reader.seek(SeekFrom::End(0))?;
    reader.seek(SeekFrom::Start(len.saturating_sub(END_LIMIT)))?;
    let mut end = Vec::new();
    reader.take(END_LIMIT).read_to_end(&mut end)?;

    // Turns UTF-16 into ASCII by removing the null bytes, since only tags are looked for.
    end.retain(|&byte| byte != 0);
    Ok(String::from_utf8_lossy(&end).trim_end().to_owned())
}
