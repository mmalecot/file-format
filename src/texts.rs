//! Detection of the file formats based on text, from their content.

use crate::{
    FileFormat,
    data::{Data, PAGE_SIZE, START_LIMIT},
};
use std::borrow::Cow;

/// Elements that tell an HTML document without document type, as defined by the
/// [MIME Sniffing Standard](https://mimesniff.spec.whatwg.org), which browsers follow.
const HTML_ELEMENTS: [&str; 14] = [
    "a", "b", "body", "br", "div", "font", "h1", "head", "iframe", "p", "script", "style", "table",
    "title",
];

/// Names of the members that can precede, in the root of a JSON text, the ones that tell its
/// format.
const JSON_MEMBERS: [&str; 33] = [
    "accessors",
    "animations",
    "arcs",
    "asset",
    "bbox",
    "bufferViews",
    "buffers",
    "cameras",
    "cells",
    "coordinates",
    "crs",
    "extensions",
    "extensionsRequired",
    "extensionsUsed",
    "extras",
    "features",
    "geometries",
    "geometry",
    "id",
    "images",
    "materials",
    "meshes",
    "metadata",
    "name",
    "nodes",
    "objects",
    "properties",
    "samplers",
    "scene",
    "scenes",
    "skins",
    "textures",
    "type",
];

/// Records of the Protein Data Bank that can precede the atoms.
const PROTEIN_DATA_BANK_RECORDS: [&str; 47] = [
    "AUTHOR", "CAVEAT", "CISPEP", "COMPND", "CRYST1", "DBREF", "DBREF1", "DBREF2", "EXPDTA",
    "FORMUL", "HEADER", "HELIX", "HET", "HETNAM", "HETSYN", "HYDBND", "JRNL", "KEYWDS", "LINK",
    "MDLTYP", "MODEL", "MODRES", "MTRIX1", "MTRIX2", "MTRIX3", "NUMMDL", "OBSLTE", "ORIGX1",
    "ORIGX2", "ORIGX3", "REMARK", "REVDAT", "SCALE1", "SCALE2", "SCALE3", "SEQADV", "SEQRES",
    "SHEET", "SITE", "SLTBRG", "SOURCE", "SPLIT", "SPRSDE", "SSBOND", "TITLE", "TURN", "USER",
];

/// Size from which random data always have a control character.
const RANDOM_LIMIT: usize = 64;

/// Statements of Wavefront Object that can precede its vertices.
const WAVEFRONT_OBJECT_STATEMENTS: [&str; 41] = [
    "bevel", "bmat", "bsp", "bzp", "c_interp", "call", "cdc", "cdp", "con", "csh", "cstype",
    "ctech", "curv", "curv2", "d_interp", "deg", "end", "f", "fo", "g", "hole", "l", "lod",
    "maplib", "mg", "mtllib", "o", "p", "parm", "res", "s", "scmp", "scrv", "sp", "stech", "step",
    "surf", "trim", "usemap", "usemtl", "vp",
];

impl FileFormat {
    /// Attempts to identify the file format of a text that has no signature.
    pub(crate) fn from_text(data: &mut Data<'_>) -> Option<Self> {
        if cfg!(not(any(
            feature = "reader-html",
            feature = "reader-json",
            feature = "reader-txt",
            feature = "reader-xml"
        ))) {
            return None;
        }

        // The first page is enough for most texts.
        let start = data.start();
        Self::from_text_start(start, start.len() == PAGE_SIZE, data)
            .or_else(|TooShort| {
                let start = data.read_large(0, START_LIMIT);
                Self::from_text_start(&start, false, data)
            })
            .unwrap_or_default()
    }

    /// Attempts to identify the file format of a text from its beginning.
    ///
    /// `can_extend` tells if a longer beginning can be read when this one does not tell the format.
    fn from_text_start(
        bytes: &[u8],
        can_extend: bool,
        data: &mut Data<'_>,
    ) -> Result<Option<Self>, TooShort> {
        // Number of characters for each control one, which some texts hold.
        const CONTROL_RATIO: usize = 32;

        // Leaves out most of the other data, which the last page could not make a text.
        let Some(text) = Text::decode(bytes) else {
            return Ok(None);
        };
        let max_size = bytes.len() + if can_extend { PAGE_SIZE } else { 0 };
        if text.control_count > max_size / CONTROL_RATIO {
            return Ok(None);
        }

        // Checks the beginning again when a byte order mark precedes the text.
        if matches!(
            bytes,
            [0xEF, 0xBB, 0xBF, ..] | [0xFE, 0xFF, ..] | [0xFF, 0xFE, ..]
        ) {
            let content = text.content.as_bytes();
            let fmt = Self::from_text_header(content).or_else(|| {
                let fmt = Self::from_signature(content)?;
                Self::from_fmt_reader(fmt, &mut Data::from_bytes(content))
            });
            if fmt.is_some() {
                return Ok(fmt);
            }
        }
        if let Some(fmt) = Self::from_markup(&text.content, can_extend, data)? {
            return Ok(Some(fmt));
        }

        // Checks the last page too, since other data can start with a text. The byte order marks of
        // UTF-16 are enough.
        let (mut size, mut control_count) = (bytes.len(), text.control_count);
        let mut is_plain = !matches!(text.encoding, Encoding::Unknown);
        let is_utf16 = matches!(bytes, [0xFE, 0xFF, ..] | [0xFF, 0xFE, ..]);
        // The data can also be the beginning of a file, of the size that `from_bytes` advises.
        let is_cut = data.len() > bytes.len() as u64 || bytes.len() == START_LIMIT;
        if is_cut && !is_utf16 {
            let end = read_last_page(data);
            let Some(count) = count_controls(end) else {
                return Ok(None);
            };
            size += end.len();
            control_count += count;
            is_plain &= matches!(text.encoding, Encoding::Unicode) || is_extended_ascii(end);
        }
        if control_count > size / CONTROL_RATIO {
            return Ok(None);
        }
        if let Some(fmt) = Self::from_json(&text.content, is_cut, can_extend, data)? {
            return Ok(Some(fmt));
        }
        if cfg!(not(feature = "reader-txt")) {
            return Ok(None);
        }
        if let Some(fmt) = Self::from_lines(&text.content, is_cut, can_extend)? {
            return Ok(Some(fmt));
        }
        Ok(is_plain.then_some(Self::PlainText))
    }

    /// Determines the file format of an XML document.
    #[cfg(feature = "reader-xml")]
    pub(crate) fn from_xml_reader(data: &mut Data<'_>) -> Self {
        // The first page holds the root element of most documents.
        let text = decode_xml(data.start());
        match Root::find(&text) {
            Some(root) if root.content.is_some() => Self::from_root(&root),
            _ => Some(Self::from_xml(&data.read_large(0, START_LIMIT))),
        }
        .unwrap_or(Self::ExtensibleMarkupLanguage)
    }

    /// Determines the file format of an XML document from its beginning.
    #[cfg(any(feature = "reader-gzip", feature = "reader-xml"))]
    pub(crate) fn from_xml(bytes: &[u8]) -> Self {
        let text = decode_xml(bytes);
        Root::find(&text)
            .and_then(|root| Self::from_root(&root))
            .unwrap_or(Self::ExtensibleMarkupLanguage)
    }

    /// Attempts to identify the file format of a document that starts with a tag, without the
    /// declaration nor the document type that would be its signature.
    fn from_markup(
        text: &str,
        can_extend: bool,
        data: &mut Data<'_>,
    ) -> Result<Option<Self>, TooShort> {
        // Leaves out the scripts of PHP, which start with an instruction.
        let text = text.trim_start();
        let is_document =
            !text.starts_with("<?") || text.starts_with("<?xml") || text.starts_with("<?xpacket ");
        if !text.starts_with('<') || !is_document {
            return Ok(None);
        }
        let root = Root::find(text);
        if cfg!(feature = "reader-html")
            && root
                .as_ref()
                .is_some_and(|root| root.name.eq_ignore_ascii_case("html"))
        {
            return Ok(Some(Self::HypertextMarkupLanguage));
        }
        let root = match root {
            Some(root) if root.content.is_some() || !can_extend => root,
            None if !can_extend => return Ok(None),
            _ => return Err(TooShort),
        };
        if let Some(fmt) = Self::from_root(&root).filter(|_| cfg!(feature = "reader-xml")) {
            return Ok(Some(fmt));
        }

        // Checks that the document ends with a tag, since other texts can start with one.
        let end = read_last_tag(data);
        let is_html = HTML_ELEMENTS
            .iter()
            .any(|name| root.name.eq_ignore_ascii_case(name));
        Ok(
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
            },
        )
    }

    /// Attempts to identify the file format of a JSON document from its beginning, which `is_cut`
    /// or not.
    fn from_json(
        text: &str,
        is_cut: bool,
        can_extend: bool,
        data: &mut Data<'_>,
    ) -> Result<Option<Self>, TooShort> {
        let text = text.trim_start();
        if cfg!(not(feature = "reader-json")) || !text.starts_with(['{', '[']) {
            return Ok(None);
        }
        let Some(json) = Json::parse(text) else {
            return Ok(None);
        };
        if !json.is_complete && !is_cut && json.members.is_empty() {
            return Ok(None);
        }

        // Other values can follow the first one, on their own lines.
        let next = json.rest.trim_start();
        if !next.is_empty() {
            let is_line = json.rest[..json.rest.len() - next.len()].contains('\n');
            return Ok(
                (is_line && next.starts_with(['{', '[']) && Json::parse(next).is_some())
                    .then_some(Self::JsonLines),
            );
        }

        // The page can end just before another value.
        if json.is_complete && is_cut && can_extend {
            return Err(TooShort);
        }

        // Checks the members that the specifications of the formats require.
        let string = |name| json.member(name)?.strip_prefix('"')?.strip_suffix('"');
        let is_geojson = match string("type") {
            Some("Feature") => json.member("geometry").is_some(),
            Some("FeatureCollection") => json.member("features").is_some(),
            Some("GeometryCollection") => json.member("geometries").is_some(),
            Some(
                "LineString" | "MultiLineString" | "MultiPoint" | "MultiPolygon" | "Point"
                | "Polygon",
            ) => json.member("coordinates").is_some(),
            Some(_) => false,
            // The type can be too far when the names of the members are sorted.
            None => json
                .member("features")
                .is_some_and(|features| features.contains("\"Feature\"")),
        };
        let is_gltf = json
            .member("asset")
            .and_then(Json::parse)
            .is_some_and(|asset| asset.member("version").is_some())
            // The tilesets of 3D Tiles have an asset too.
            && json.member("geometricError").is_none();
        let fmt = if is_geojson {
            Self::Geojson
        } else if string("type") == Some("Topology") {
            Self::Topojson
        } else if is_gltf {
            Self::GlTransmissionFormat
        } else if string("version").is_some_and(|url| url.starts_with("https://jsonfeed.org/")) {
            Self::JsonFeed
        } else if json.member("nbformat").is_some()
            || json
                .member("cells")
                .is_some_and(|cells| cells.contains("\"cell_type\""))
        {
            Self::JupyterNotebook
        } else if json.is_complete || !is_cut {
            Self::JavascriptObjectNotation
        } else {
            // Checks the last page, since the first value can be longer than the beginning.
            let end = read_last_page(data).trim_ascii_end();
            if holds_json_lines(end) {
                return Ok(Some(Self::JsonLines));
            }

            // Other members can follow the ones that a format also has, and a text that only starts
            // like JSON seldom ends like it.
            let mut names = json.members.iter().map(|(name, _)| name);
            let is_known = text.starts_with('{') && names.all(|name| JSON_MEMBERS.contains(name));
            let is_closed = end.ends_with(b"}") || end.ends_with(b"]");
            if can_extend && (is_known || !is_closed) {
                return Err(TooShort);
            }

            // Searches for the end of the first line further when it is in neither page.
            let is_line = can_extend && !text.contains('\n') && !end.contains(&b'\n');
            if is_line && holds_json_lines(&data.read_large(0, START_LIMIT)) {
                Self::JsonLines
            } else {
                Self::JavascriptObjectNotation
            }
        };
        Ok(Some(fmt))
    }

    /// Attempts to identify the file format of a text from its first lines, the last of which
    /// `is_cut` or not.
    fn from_lines(text: &str, is_cut: bool, can_extend: bool) -> Result<Option<Self>, TooShort> {
        // The programs of Mac OS Classic end the lines with a carriage return alone.
        let text = if !text.contains('\n') && text.contains('\r') {
            Cow::Owned(text.replace('\r', "\n"))
        } else {
            Cow::Borrowed(text)
        };

        // Leaves out the line that is cut, unless it is the only one.
        let end = text.rfind('\n').filter(|_| is_cut);
        let text = &text[..end.unwrap_or(text.len())];

        // A check without answer needs more lines.
        let check = |answer: Option<bool>| match answer {
            None if can_extend => Err(TooShort),
            answer => Ok(answer.unwrap_or_default()),
        };
        let mut lines = text.lines().map(str::trim).filter(|line| !line.is_empty());
        let (first, second) = (
            lines.next().unwrap_or_default(),
            lines.next().unwrap_or_default(),
        );
        Ok(
            if matches!(first, "0" | "999") && check(is_drawing_interchange_format(text))? {
                Some(Self::DrawingInterchangeFormatAscii)
            } else if first.bytes().all(|byte| byte.is_ascii_digit()) && is_subrip_timing(second) {
                Some(Self::SubripText)
            } else if first.starts_with('[') && check(is_lrc(text))? {
                Some(Self::Lrc)
            } else if check(is_x_bitmap(text))? {
                Some(Self::XBitmap)
            } else if check(is_wavefront_object(text))? {
                Some(Self::WavefrontObject)
            } else if check(is_protein_data_bank(text))? {
                Some(Self::ProteinDataBank)
            } else if check(is_internet_message(text))? {
                Some(Self::InternetMessageFormat)
            } else {
                None
            },
        )
    }

    /// Attempts to identify the file format of an XML document from its root element.
    fn from_root(root: &Root<'_>) -> Option<Self> {
        let namespace = root.namespace();
        let holds = |value| root.attributes.iter().any(|(_, other)| *other == value);
        let contains = |tag| root.content.is_some_and(|content| content.contains(tag));
        Some(match root.local_name() {
            "abiword" | "awml" if root.attribute("template") == Some("true") => {
                Self::AbiwordTemplate
            }
            "abiword" | "awml" => Self::Abiword,
            "amf" => Self::AdditiveManufacturingFileFormat,
            "ASX" | "Asx" | "asx" => Self::AdvancedStreamRedirector,
            "feed"
                if namespace == "http://www.w3.org/2005/Atom"
                    || namespace == "http://purl.org/atom/ns#" =>
            {
                Self::Atom
            }
            "cml" => Self::ChemicalMarkupLanguage,
            "molecule" if contains("<atomArray") => Self::ChemicalMarkupLanguage,
            _ if namespace.starts_with("http://www.xml-cml.org/") => Self::ChemicalMarkupLanguage,
            "COLLADA" => Self::CollaborativeDesignActivity,
            "mxfile" | "mxGraphModel" => Self::DrawIo,
            "X3D" => Self::Extensible3d,
            "xapmeta" | "xmpmeta" => Self::ExtensibleMetadataPlatform,
            "RDF" if root.prolog.contains("<?xpacket ") => Self::ExtensibleMetadataPlatform,
            "stylesheet" | "transform" if namespace == "http://www.w3.org/1999/XSL/Transform" => {
                Self::XslTransformations
            }
            "FictionBook" => Self::Fictionbook,
            "OGRVRTDataSource" | "VRTDataset" => Self::GdalVirtualFormat,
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
            "MPD" => Self::MpegDashMediaPresentationDescription,
            "museScore" if contains("<Score") || contains("<programVersion") => Self::Musescore,
            _ if namespace == "http://www.music-encoding.org/ns/mei" => {
                Self::MusicEncodingInitiative
            }
            "score-partwise" | "score-timewise" => Self::Musicxml,
            "ncx" => Self::NavigationControlFile,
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
            "qgis" if root.attribute("projectname").is_some() => Self::QgisProject,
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
            "smil" if root.prolog.contains("<?wpl ") => Self::WindowsMediaPlaylist,
            "smil" => Self::SynchronizedMultimediaIntegrationLanguage,
            "Model_3dxml" => Self::ThreeDimensionalXml,
            "map" if root.attribute("orientation").is_some() => Self::TileMapXml,
            "tileset" => Self::TileSetXml,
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

/// Error when the beginning of a text ends before what tells its file format.
struct TooShort;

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
    /// Finds the tag after the comments, the instructions and the document type that can precede
    /// it.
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
                        content: Some(document_type),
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

/// Object or array at the root of a JSON text.
struct Json<'a> {
    /// Names of the members of the object, and texts of their values.
    members: Vec<(&'a str, &'a str)>,
    /// Flag indicating if the text holds the end of the object or of the array.
    is_complete: bool,
    /// Text that follows the object or the array.
    rest: &'a str,
}

/// Token that the syntax of JSON expects.
#[derive(Clone, Copy, PartialEq)]
enum JsonToken {
    /// Colon after the name of a member.
    Colon,
    /// Comma, or closing bracket.
    Comma,
    /// Name of the first member of an object, or closing bracket.
    FirstName,
    /// First value of an array, or closing bracket.
    FirstValue,
    /// Name of a member.
    Name,
    /// Value.
    Value,
}

impl<'a> Json<'a> {
    /// Parses a text, whose end can be missing.
    ///
    /// Returns `None` if the text does not follow the syntax of JSON.
    fn parse(text: &'a str) -> Option<Self> {
        let bytes = text.as_bytes();
        let mut json = Self {
            members: Vec::new(),
            is_complete: false,
            rest: "",
        };

        // Name of the current member of the root object, and position of its value.
        let (mut name, mut value) = ("", None);

        // Brackets to close, and token that is expected.
        let mut brackets = Vec::new();
        let mut expected = JsonToken::Value;

        let mut index = 0;
        while let Some(&byte) = bytes.get(index) {
            if byte.is_ascii_whitespace() {
                index += 1;
                continue;
            }
            let start = index;

            // Finds the end of the token, unless it is cut.
            index = match byte {
                b'"' => find_json_string_end(bytes, start)?,
                b'+' | b'-' | b'.' | b'0'..=b'9' | b'A'..=b'Z' | b'a'..=b'z' => {
                    let is_part = |byte: &&u8| {
                        byte.is_ascii_alphanumeric() || matches!(byte, b'+' | b'-' | b'.')
                    };
                    let size = bytes[start..].iter().take_while(is_part).count();
                    Some(start + size).filter(|&end| end < bytes.len())
                }
                b'{' | b'}' | b'[' | b']' | b',' | b':' => Some(start + 1),
                _ => return None,
            }
            .unwrap_or(bytes.len());
            let token = &text[start..index];

            let is_value = matches!(expected, JsonToken::FirstValue | JsonToken::Value);
            if is_value && value.is_none() && brackets == b"}" {
                value = Some(start);
            }
            if index == bytes.len() && !matches!(byte, b'{' | b'}' | b'[' | b']' | b',' | b':') {
                break;
            }

            // Checks the token, and leaves only the ones that end a value.
            match byte {
                b'{' if is_value => {
                    brackets.push(b'}');
                    expected = JsonToken::FirstName;
                    continue;
                }
                b'[' if is_value => {
                    brackets.push(b']');
                    expected = JsonToken::FirstValue;
                    continue;
                }
                b'"' if matches!(expected, JsonToken::FirstName | JsonToken::Name) => {
                    if brackets.len() == 1 {
                        name = &token[1..token.len() - 1];
                    }
                    expected = JsonToken::Colon;
                    continue;
                }
                b':' if expected == JsonToken::Colon => {
                    expected = JsonToken::Value;
                    continue;
                }
                b',' if expected == JsonToken::Comma => {
                    expected = match brackets.last() {
                        Some(b'}') => JsonToken::Name,
                        _ => JsonToken::Value,
                    };
                    continue;
                }
                // Many programs accept a comma before a closing bracket.
                b'}' if !is_value && expected != JsonToken::Colon => {
                    brackets.pop().filter(|&bracket| bracket == byte)?;
                }
                b']' if is_value || expected == JsonToken::Comma => {
                    brackets.pop().filter(|&bracket| bracket == byte)?;
                }
                b'"' if is_value => {}
                _ if is_value && is_json_literal(token.as_bytes()) => {}
                _ => return None,
            }

            // Keeps the members of the root object, and stops at its end.
            if brackets.is_empty() {
                json.is_complete = true;
                json.rest = &text[index..];
                return Some(json);
            }
            if brackets == b"}" {
                json.members
                    .extend(value.take().map(|start| (name, &text[start..index])));
            }
            expected = JsonToken::Comma;
        }

        // Keeps the member whose value is cut.
        json.members
            .extend(value.map(|start| (name, &text[start..])));
        Some(json)
    }

    /// Returns the text of the value of a member.
    fn member(&self, name: &str) -> Option<&'a str> {
        self.members
            .iter()
            .find_map(|&(other, value)| (other == name).then_some(value))
    }
}

/// Finds the end of a string of JSON, or nothing inside the second option if it is cut.
///
/// Returns `None` if the string holds a character that must be escaped.
fn find_json_string_end(bytes: &[u8], start: usize) -> Option<Option<usize>> {
    let mut index = start + 1;
    loop {
        index += count_json_characters(bytes.get(index..).unwrap_or_default());
        match bytes.get(index) {
            Some(b'"') => return Some(Some(index + 1)),
            Some(b'\\') => index += 2,
            Some(_) => return None,
            None => return Some(None),
        }
    }
}

/// Counts the bytes that precede, in a string of JSON, a quote, a backslash or a control character.
fn count_json_characters(bytes: &[u8]) -> usize {
    // Number whose bytes are all equal to one.
    const ONES: u64 = u64::from_ne_bytes([1; 8]);

    // Compares eight bytes at once. Subtracting a limit from each byte sets the highest bit of the
    // ones below it, and maybe of others, but only after the first of them.
    let (words, rest) = bytes.as_chunks();
    for (index, &word) in words.iter().enumerate() {
        let word = u64::from_le_bytes(word);
        let find_below = |word: u64, limit| word.wrapping_sub(ONES * limit) & !word;
        let find = |byte| find_below(word ^ (ONES * u64::from(byte)), 1);
        let found = find_below(word, 0x20) | find(b'"') | find(b'\\');
        let found = found & (ONES << 7);
        if found != 0 {
            return index * 8 + found.trailing_zeros() as usize / 8;
        }
    }
    let is_plain = |byte: &&u8| !matches!(byte, b'"' | b'\\' | ..b' ');
    words.len() * 8 + rest.iter().take_while(is_plain).count()
}

/// Checks if a part of a text holds values of JSON that start their own lines, since a comma would
/// separate the ones of an array.
fn holds_json_lines(text: &[u8]) -> bool {
    // Checks first whether a line starts with a bracket, without stopping at the first one so that
    // the compiler compares many bytes at once.
    let starts_line = |byte: u8, next: u8| byte == b'\n' && matches!(next, b'{' | b'[');
    let next_bytes = text.get(1..).unwrap_or_default();
    let has_start = |is_found, (&byte, &next)| is_found | starts_line(byte, next);
    text.iter().zip(next_bytes).fold(false, has_start)
        && text.windows(2).enumerate().any(|(index, pair)| {
            starts_line(pair[0], pair[1])
                && matches!(text[..index].trim_ascii_end(), [.., b'}' | b']'])
        })
}

/// Checks if a token of JSON is a number, or one of the names that are values.
///
/// Some programs, such as the ones in Python, write the numbers that are not finite too.
fn is_json_literal(token: &[u8]) -> bool {
    let number = token.strip_prefix(b"-").unwrap_or(token);
    if matches!(token, b"false" | b"null" | b"true") || matches!(number, b"Infinity" | b"NaN") {
        return true;
    }

    // Skips the digits before and after the decimal point, then the exponent.
    let skip_digits = |text: &mut &[u8]| {
        let size = text.iter().take_while(|byte| byte.is_ascii_digit()).count();
        *text = &text[size..];
        size > 0
    };
    let mut rest = number;
    if !skip_digits(&mut rest) {
        return false;
    }
    if let [b'.', decimals @ ..] = rest {
        rest = decimals;
        skip_digits(&mut rest);
    }
    if let [b'E' | b'e', exponent @ ..] = rest {
        rest = match exponent {
            [b'+' | b'-', exponent @ ..] => exponent,
            _ => exponent,
        };
        if !skip_digits(&mut rest) {
            return false;
        }
    }
    rest.is_empty()
}

/// Checks if a text is a drawing in the text form of Drawing Interchange Format, after its
/// comments.
///
/// Returns `None` if there are only comments.
fn is_drawing_interchange_format(text: &str) -> Option<bool> {
    // Each value follows a line with its code, which is 999 for the comments.
    let mut lines = text.lines().map(str::trim);
    loop {
        let (code, value) = (lines.next()?, lines.next()?);
        if code != "999" {
            return Some(code == "0" && value == "SECTION");
        }
    }
}

/// Checks if a text starts with the fields of a mail: one of them holds the address of the author,
/// and another one is missing from the other texts that have the same syntax.
///
/// Returns `None` if only one of the two precedes the end of the text.
fn is_internet_message(text: &str) -> Option<bool> {
    // Fields for the recipients, and the ones that programs add.
    const FIELDS: [&str; 7] = [
        "Cc",
        "Delivered-To",
        "MIME-Version",
        "Message-ID",
        "Received",
        "Return-Path",
        "To",
    ];

    let mut name = "";
    let (mut has_author, mut has_field) = (false, false);
    for line in text.lines() {
        // The other lines of a long field start with a space.
        if name.is_empty() || !line.starts_with([' ', '\t']) {
            (name, _) = line.split_once(':').unwrap_or_default();
            if name.is_empty() || !name.bytes().all(|byte| byte.is_ascii_graphic()) {
                return Some(false);
            }
        }
        has_author |= name.eq_ignore_ascii_case("From") && line.contains('@');
        has_field |= FIELDS.iter().any(|field| name.eq_ignore_ascii_case(field));
        if has_author && has_field {
            return Some(true);
        }
    }
    if has_author || has_field {
        None
    } else {
        Some(false)
    }
}

/// Checks if the lines of a text are records of the Protein Data Bank, up to an atom.
///
/// Returns `None` if there are only other records.
fn is_protein_data_bank(text: &str) -> Option<bool> {
    for line in text.lines() {
        let record = line.get(..6).unwrap_or(line).trim_end();
        if matches!(record, "ATOM" | "HETATM") {
            // Checks the coordinates, whose columns have a fixed size.
            return Some([30..38, 38..46, 46..54].into_iter().all(|columns| {
                line.get(columns)
                    .is_some_and(|value| value.trim().parse::<f64>().is_ok())
            }));
        }
        if !PROTEIN_DATA_BANK_RECORDS.contains(&record) {
            return Some(false);
        }
    }
    None
}

/// Checks if a line gives the beginning and the end of a subtitle, as in SubRip Text.
fn is_subrip_timing(line: &str) -> bool {
    let is_time = |text: &str| {
        matches!(text.matches(':').count(), 1 | 2)
            && text
                .bytes()
                .all(|byte| byte.is_ascii_digit() || b",.:".contains(&byte))
    };
    // The hours and the spaces around the arrow can be missing, and a position can follow the
    // times.
    line.split_once("-->").is_some_and(|(start, end)| {
        is_time(start.trim_end()) && end.split_whitespace().next().is_some_and(is_time)
    })
}

/// Checks if the lines of a text start with the tags of LRC, among which a time.
///
/// Returns `None` if there are only other tags.
fn is_lrc(text: &str) -> Option<bool> {
    let is_number = |text: &str| !text.is_empty() && text.bytes().all(|byte| byte.is_ascii_digit());
    let lines = text
        .lines()
        .map(str::trim)
        .filter(|line| !line.is_empty())
        .take(64);
    let mut has_time = false;
    for line in lines {
        let tag = line
            .strip_prefix('[')
            .and_then(|line| line.split_once(']')?.0.split_once(':'));
        let Some((name, value)) = tag else {
            return Some(false);
        };
        if name
            .bytes()
            .all(|byte| byte.is_ascii_alphabetic() || byte == b'#')
        {
            continue;
        }

        // The times have a fraction, unlike the ones that start the lines of many logs.
        has_time = is_number(name.trim_start_matches('-'))
            && value
                .split_once('.')
                .is_some_and(|(seconds, fraction)| is_number(seconds) && is_number(fraction));
        if !has_time {
            return Some(false);
        }
    }
    has_time.then_some(true)
}

/// Checks if a text is the C source of an X BitMap, which starts with the size of the image.
///
/// Returns `None` if there are only comments.
fn is_x_bitmap(mut text: &str) -> Option<bool> {
    // Skips the comments.
    text = text.trim_start();
    while let Some(comment) = text.strip_prefix("/*") {
        text = comment;
        loop {
            let (comment, rest) = text.split_once('/')?;
            text = rest;
            if comment.ends_with('*') {
                break;
            }
        }
        text = text.trim_start();
    }
    let mut lines = text.lines();
    for suffix in ["_width", "_height"] {
        let mut words = lines.next()?.split_whitespace();
        let is_size = words.next() == Some("#define")
            && words.next().is_some_and(|name| name.ends_with(suffix))
            && words.next().is_some_and(|size| size.parse::<u32>().is_ok());
        if !is_size {
            return Some(false);
        }
    }
    Some(true)
}

/// Checks if the first lines of a text are statements of Wavefront Object, up to a vertex.
///
/// Returns `None` if there are only comments and other statements.
fn is_wavefront_object(text: &str) -> Option<bool> {
    // Maximum number of lines that are read.
    const LINE_LIMIT: usize = 256;

    // Maximum size of a statement.
    const STATEMENT_LIMIT: usize = 8;

    let mut is_continued = false;
    let mut lines = text.lines();
    for _ in 0..LINE_LIMIT {
        // Skips the comments, and the lines that a backslash adds to the previous ones.
        let line = lines.next()?.trim_start();
        let is_continuation = is_continued;
        is_continued = line.trim_end().ends_with('\\');
        if is_continuation || line.is_empty() || line.starts_with('#') {
            continue;
        }

        // Checks the numbers of the first vertex, or of its normal or its texture.
        let mut start = line.bytes().take(STATEMENT_LIMIT + 1);
        let end = start.position(|byte| byte.is_ascii_whitespace() || byte == b'#');
        let statement = &line[..end.unwrap_or(line.len())];
        let counts = match statement {
            "v" => 3..=8,
            "vn" => 3..=3,
            "vt" => 1..=3,
            _ if WAVEFRONT_OBJECT_STATEMENTS.contains(&statement) => continue,
            _ => return Some(false),
        };
        let values = line[statement.len()..].split('#').next();
        let values = values.unwrap_or_default().split_whitespace();
        return Some(
            values.clone().all(|value| value.parse::<f64>().is_ok())
                && counts.contains(&values.count()),
        );
    }
    Some(false)
}

/// Beginning of a text, whose last character can be cut.
struct Text<'a> {
    /// Characters, except the ones outside of ASCII if the encoding is not Unicode.
    content: Cow<'a, str>,
    /// Encoding.
    encoding: Encoding,
    /// Number of control characters.
    control_count: usize,
}

impl<'a> Text<'a> {
    /// Decodes a text, which needs a byte order mark if it is in UTF-16.
    ///
    /// Returns `None` if the bytes are not the ones of a text.
    fn decode(bytes: &'a [u8]) -> Option<Self> {
        let content = match bytes {
            [0xFE, 0xFF, units @ ..] => decode_utf16(units, u16::from_be_bytes)?,
            [0xFF, 0xFE, units @ ..] => decode_utf16(units, u16::from_le_bytes)?,
            _ => {
                let bytes = trim_end(bytes);
                let control_count = count_controls(bytes)?;
                let (content, encoding) = decode_utf8(bytes);
                return Some(Self {
                    content,
                    encoding,
                    control_count,
                });
            }
        };
        Some(Self {
            control_count: count_controls(content.as_bytes())?,
            content: content.into(),
            encoding: Encoding::Unicode,
        })
    }
}

/// Encoding of a text.
enum Encoding {
    /// Encoding that extends ASCII, such as ISO 8859-1.
    ExtendedAscii,
    /// UTF-8 or UTF-16.
    Unicode,
    /// Encoding whose bytes can also be the ones of other data.
    Unknown,
}

/// Decodes the beginning of an XML document, even if it holds control characters.
#[cfg(any(feature = "reader-gzip", feature = "reader-xml"))]
fn decode_xml(bytes: &[u8]) -> Cow<'_, str> {
    match bytes {
        [0xFE, 0xFF, ..] | [0xFF, 0xFE, ..] => {
            Text::decode(bytes).map_or(Cow::Borrowed(""), |text| text.content)
        }
        _ => decode_utf8(bytes).0,
    }
}

/// Decodes the beginning of a text in UTF-8 or in an encoding that extends ASCII.
fn decode_utf8(bytes: &[u8]) -> (Cow<'_, str>, Encoding) {
    // Maximum size of the text that is decoded when it is not in UTF-8.
    const OTHER_LIMIT: usize = 8192;

    let bytes = bytes.strip_prefix(b"\xEF\xBB\xBF").unwrap_or(bytes);
    let end = match std::str::from_utf8(bytes) {
        Ok(text) => return (Cow::Borrowed(text), Encoding::Unicode),
        Err(error) if error.error_len().is_none() => error.valid_up_to(),
        Err(_) => 0,
    };
    match std::str::from_utf8(&bytes[..end]) {
        Ok(text) if !text.is_empty() => (Cow::Borrowed(text), Encoding::Unicode),
        _ => {
            let text = String::from_utf8_lossy(&bytes[..bytes.len().min(OTHER_LIMIT)]);
            let encoding = if is_extended_ascii(bytes) {
                Encoding::ExtendedAscii
            } else {
                Encoding::Unknown
            };
            (text, encoding)
        }
    }
}

/// Decodes the beginning of a text in UTF-16, whose last character can be cut.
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

/// Checks if a byte is a control character, apart from white space and from the escape character,
/// with which programs color their output.
fn is_control(byte: &u8) -> bool {
    matches!(byte, 0x00..=0x08 | 0x0E..=0x1A | 0x1C..=0x1F | 0x7F)
}

/// Counts the bytes that a function accepts.
fn count(bytes: &[u8], is_counted: impl Fn(&u8) -> bool) -> usize {
    // Uses blocks, which are faster when their size is constant and when the count fits in a byte.
    let (blocks, rest) = bytes.as_chunks::<128>();
    let add = |count: u8, byte| count + u8::from(is_counted(byte));
    blocks
        .iter()
        .map(|block| usize::from(block.iter().fold(0, add)))
        .sum::<usize>()
        + usize::from(rest.iter().fold(0, add))
}

/// Counts the control characters of a text.
///
/// Returns `None` if one of them is null, since only other data hold it.
fn count_controls(bytes: &[u8]) -> Option<usize> {
    let count = count(bytes, is_control);
    (count == 0 || !bytes.contains(&0)).then_some(count)
}

/// Checks if the bytes of a text can be the ones of an encoding that extends ASCII, such as
/// ISO 8859-1.
fn is_extended_ascii(bytes: &[u8]) -> bool {
    // Binary data have control characters or, like the pixels of images, almost no white space. The
    // smallest ones can look like a text by chance, but seldom like one that is mostly in ASCII.
    count(bytes, is_control) == 0
        && count(bytes, u8::is_ascii_whitespace) * 100 >= bytes.len()
        && (bytes.len() >= RANDOM_LIMIT || count(bytes, |byte| !byte.is_ascii()) * 5 <= bytes.len())
}

/// Leaves out what can follow the last line of a text: the substitute characters of MS-DOS, or the
/// null one that ends the strings of C.
fn trim_end(bytes: &[u8]) -> &[u8] {
    let bytes = match bytes {
        [text @ .., b'\n' | b'>', 0] if text.len() >= RANDOM_LIMIT => &bytes[..bytes.len() - 1],
        _ => bytes,
    };
    let end = bytes.iter().rposition(|&byte| byte != 0x1A);
    &bytes[..end.map_or(0, |index| index + 1)]
}

/// Reads the last page of a text, without what can follow its last line.
fn read_last_page<'a>(data: &'a mut Data<'_>) -> &'a [u8] {
    trim_end(data.end(PAGE_SIZE).unwrap_or_default())
}

/// Reads the end of a markup document, without the white space that follows its last tag.
fn read_last_tag(data: &mut Data<'_>) -> String {
    // Maximum size of the end.
    const END_LIMIT: u64 = 1024;

    // Turns UTF-16 into ASCII by removing the null bytes, since only tags are looked for.
    let size = data.len().min(END_LIMIT);
    let mut end = data.end(size as usize).unwrap_or_default().to_vec();
    end.retain(|&byte| byte != 0);
    String::from_utf8_lossy(&end).trim_end().to_owned()
}
