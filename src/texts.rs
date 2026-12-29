//! Detection of the file formats based on text, from their content.

use crate::FileFormat;
use std::{borrow::Cow, io::*};

/// Elements that tell an HTML document without document type, as defined by the
/// [MIME Sniffing Standard](https://mimesniff.spec.whatwg.org), which browsers follow.
#[cfg(feature = "reader-html")]
const HTML_ELEMENTS: [&str; 14] = [
    "a", "b", "body", "br", "div", "font", "h1", "head", "iframe", "p", "script", "style", "table",
    "title",
];

impl FileFormat {
    /// Attempts to identify the file format of a text that has no signature.
    ///
    /// `bytes` is the beginning of the data, and `reader` gives access to their end.
    #[allow(unused_variables)]
    pub(crate) fn from_text<R: Read + Seek>(bytes: &[u8], reader: R) -> Option<Self> {
        if cfg!(not(any(
            feature = "reader-html",
            feature = "reader-txt",
            feature = "reader-xml"
        ))) {
            return None;
        }
        let text = decode(bytes)?;

        #[cfg(any(feature = "reader-html", feature = "reader-xml"))]
        if let Some(fmt) = Self::from_markup(&text, reader) {
            return Some(fmt);
        }

        cfg!(feature = "reader-txt").then_some(Self::PlainText)
    }

    /// Determines the file format of an XML document.
    ///
    /// `bytes` is the beginning of the document.
    #[cfg(feature = "reader-xml")]
    pub(crate) fn from_xml(bytes: &[u8]) -> Self {
        let text = match bytes {
            [0xFE, 0xFF, ..] | [0xFF, 0xFE, ..] => decode(bytes).unwrap_or_default(),
            _ => String::from_utf8_lossy(bytes.strip_prefix(b"\xEF\xBB\xBF").unwrap_or(bytes)),
        };
        Root::find(&text)
            .and_then(|root| Self::from_root(&root))
            .unwrap_or(Self::ExtensibleMarkupLanguage)
    }

    /// Attempts to identify the file format of a document that starts with a tag, without the
    /// declaration nor the document type that would be its signature.
    #[cfg(any(feature = "reader-html", feature = "reader-xml"))]
    fn from_markup<R: Read + Seek>(text: &str, reader: R) -> Option<Self> {
        // Leaves out the scripts of PHP, which start with an instruction.
        let text = text.trim_start();
        if text.starts_with("<?") && !text.starts_with("<?xml") {
            return None;
        }
        let root = Root::find(text)?;

        #[cfg(feature = "reader-html")]
        if root.name.eq_ignore_ascii_case("html") {
            return Some(Self::HypertextMarkupLanguage);
        }

        #[cfg(feature = "reader-xml")]
        if let Some(fmt) = Self::from_root(&root) {
            return Some(fmt);
        }

        // Checks that the document ends with a tag, since other texts can start with one.
        let end = read_end(reader).ok()?;

        #[cfg(feature = "reader-html")]
        if end.ends_with('>')
            && root.namespace().is_empty()
            && HTML_ELEMENTS
                .iter()
                .any(|name| root.name.eq_ignore_ascii_case(name))
        {
            return Some(Self::HypertextMarkupLanguage);
        }

        #[cfg(feature = "reader-xml")]
        if root.has_child() && end.ends_with(&format!("</{}>", root.name)) {
            return Some(Self::ExtensibleMarkupLanguage);
        }

        None
    }

    /// Attempts to identify the file format of an XML document from its root element.
    #[cfg(feature = "reader-xml")]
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
            "gpx" => Self::GpsExchangeFormat,
            "html" => Self::HypertextMarkupLanguage,
            "kml" => Self::KeyholeMarkupLanguage,
            "math" => Self::MathematicalMarkupLanguage,
            "MPD" => Self::MpegDashMpd,
            "score-partwise" | "score-timewise" => Self::Musicxml,
            "rss" => Self::ReallySimpleSyndication,
            "SVG" | "svg" => Self::ScalableVectorGraphics,
            "Envelope"
                if namespace == "http://schemas.xmlsoap.org/soap/envelope/"
                    || namespace == "http://www.w3.org/2003/05/soap-envelope" =>
            {
                Self::SimpleObjectAccessProtocol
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
            "playlist" if namespace == "http://xspf.org/ns/0/" => Self::XmlShareablePlaylistFormat,
            _ => return None,
        })
    }
}

/// Start tag of the root element of a markup document.
#[cfg(any(feature = "reader-html", feature = "reader-xml"))]
struct Root<'a> {
    /// Name of the element, with its namespace prefix.
    name: &'a str,
    /// Names and values of the attributes, the declarations of namespaces included.
    attributes: Vec<(&'a str, &'a str)>,
    /// Text that follows the tag, unless the tag breaks the syntax of XML.
    #[cfg_attr(not(feature = "reader-xml"), allow(dead_code))]
    content: Option<&'a str>,
}

#[cfg(any(feature = "reader-html", feature = "reader-xml"))]
impl<'a> Root<'a> {
    /// Finds the tag after the comments, the instructions and the document type that can precede it.
    fn find(mut text: &'a str) -> Option<Self> {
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
                return Some(Self::parse(markup));
            };
        }
    }

    /// Parses the tag from the name of the element.
    fn parse(tag: &'a str) -> Self {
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
            name,
            attributes,
            content,
        }
    }

    /// Returns `true` if another tag follows this one, unlike in the texts that a tag only wraps.
    #[cfg(feature = "reader-xml")]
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
    #[cfg(feature = "reader-xml")]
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
/// Returns `None` if the bytes are not those of a text.
fn decode(bytes: &[u8]) -> Option<Cow<'_, str>> {
    let text = match bytes {
        [0xFE, 0xFF, units @ ..] => Cow::Owned(decode_utf16(units, u16::from_be_bytes)?),
        [0xFF, 0xFE, units @ ..] => Cow::Owned(decode_utf16(units, u16::from_le_bytes)?),
        _ => {
            let bytes = bytes.strip_prefix(b"\xEF\xBB\xBF").unwrap_or(bytes);
            Cow::Borrowed(
                std::str::from_utf8(bytes)
                    .or_else(|error| {
                        // The end of the bytes can cut the last character.
                        match error.error_len() {
                            None if error.valid_up_to() > 0 => {
                                std::str::from_utf8(&bytes[..error.valid_up_to()])
                            }
                            _ => Err(error),
                        }
                    })
                    .ok()?,
            )
        }
    };

    // Checks for control characters other than white space and the escape character, which colors
    // the output of programs. MS-DOS could end a text with a substitute character.
    let content = text.trim_end_matches('\x1A');
    let is_control = |byte: &&u8| matches!(byte, 0x00..=0x08 | 0x0E..=0x1A | 0x1C..=0x1F | 0x7F);
    let is_binary = content.as_bytes().iter().filter(is_control).count() > 0
        || !content.is_ascii()
            && content
                .contains(|char: char| char > '\x7F' && char.is_control() && char != '\u{85}');
    (!is_binary).then_some(text)
}

/// Decodes a text in UTF-16, whose last character can be cut by the end of the bytes.
fn decode_utf16(bytes: &[u8], unit: fn([u8; 2]) -> u16) -> Option<String> {
    let mut units: Vec<_> = bytes
        .chunks_exact(2)
        .map(|bytes| unit([bytes[0], bytes[1]]))
        .collect();
    if units
        .last()
        .is_some_and(|unit| (0xD800..0xDC00).contains(unit))
    {
        units.pop();
    }
    String::from_utf16(&units).ok()
}

/// Reads the end of a markup document, without the white space that follows it.
#[cfg(any(feature = "reader-html", feature = "reader-xml"))]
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
