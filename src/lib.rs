/*!
Crate for determining the file format of a [given file](`FileFormat::from_file`) or stream.

It provides a variety of functions for identifying a wide range of file formats, including
[ZIP](`FileFormat::Zip`), [Compound File Binary (CFB)](`FileFormat::CompoundFileBinary`),
[Extensible Markup Language (XML)](`FileFormat::ExtensibleMarkupLanguage`) and [more](`FileFormat`).

It checks the signature of the file to determine its format and intelligently employs specific
readers when available for accurate identification. If the signature is not recognized, the crate
falls back to the [default](`FileFormat::default`) file format, which is
[Arbitrary Binary Data (BIN)](`FileFormat::ArbitraryBinaryData`).

# Examples

Determines from a file:

```no_run
use file_format::{FileFormat, Kind};

let fmt = FileFormat::from_file("fixtures/document/portable_document_format.pdf")?;
assert_eq!(fmt, FileFormat::PortableDocumentFormat);
assert_eq!(fmt.name(), "Portable Document Format");
assert_eq!(fmt.short_name(), Some("PDF"));
assert_eq!(fmt.media_type(), "application/pdf");
assert_eq!(fmt.extension(), "pdf");
assert_eq!(fmt.kind(), Kind::Document);
# Ok::<(), std::io::Error>(())
```

Determines from bytes:

```
use file_format::{FileFormat, Kind};

let fmt = FileFormat::from_bytes(&[0xFF, 0xD8, 0xFF]);
assert_eq!(fmt, FileFormat::JointPhotographicExpertsGroup);
assert_eq!(fmt.name(), "Joint Photographic Experts Group");
assert_eq!(fmt.short_name(), Some("JPEG"));
assert_eq!(fmt.media_type(), "image/jpeg");
assert_eq!(fmt.extension(), "jpg");
assert_eq!(fmt.kind(), Kind::Image);
```

Retrieves file formats by extension, media type, or kind:

```
use file_format::{FileFormat, Kind};

let formats = FileFormat::from_extension("jpg");
assert!(formats.contains(&FileFormat::JointPhotographicExpertsGroup));

let formats = FileFormat::from_media_type("image/jpeg");
assert!(formats.contains(&FileFormat::JointPhotographicExpertsGroup));

let formats = FileFormat::from_kind(Kind::Image);
assert!(formats.contains(&FileFormat::JointPhotographicExpertsGroup));
```

# Crate features

## Ecosystem features

These features are disabled by default.

- `serde` - Enables [Serde](https://serde.rs) serialization and deserialization of [`FileFormat`]
  and [`Kind`]. Values are represented by the name of their variant, such as `"Zip"`, whatever the
  data format: new variants do not affect existing data, but a renamed one can no longer be read.

## Reader features

These features enable the detection of file formats that require a specific reader for
identification. All of them are enabled by default.

Disable the default features to choose the readers, which makes programs smaller. Without its
reader, an [Office Open XML Document (DOCX)](`FileFormat::OfficeOpenXmlDocument`) is detected as
[ZIP](`FileFormat::Zip`), a [Scalable Vector Graphics (SVG)](`FileFormat::ScalableVectorGraphics`)
as [Extensible Markup Language (XML)](`FileFormat::ExtensibleMarkupLanguage`) if it has a
declaration, and a [Plain Text (TXT)](`FileFormat::PlainText`) as
[Arbitrary Binary Data (BIN)](`FileFormat::ArbitraryBinaryData`).

- `reader` - Enables all reader features.
- `reader-asf` - Enables [Advanced Systems Format (ASF)](`FileFormat::AdvancedSystemsFormat`) based
  file formats detection.
  * [Microsoft Digital Video Recording (DVR-MS)](`FileFormat::MicrosoftDigitalVideoRecording`)
  * [Windows Media Audio (WMA)](`FileFormat::WindowsMediaAudio`)
  * [Windows Media Video (WMV)](`FileFormat::WindowsMediaVideo`)
- `reader-cfb` - Enables [Compound File Binary (CFB)](`FileFormat::CompoundFileBinary`) based file
  formats detection.
  * [3ds Max (MAX)](`FileFormat::ThreeDsMax`)
  * [Autodesk Inventor Assembly (IAM)](`FileFormat::AutodeskInventorAssembly`)
  * [Autodesk Inventor Drawing (IDW)](`FileFormat::AutodeskInventorDrawing`)
  * [Autodesk Inventor Part (IPT)](`FileFormat::AutodeskInventorPart`)
  * [Autodesk Inventor Presentation (IPN)](`FileFormat::AutodeskInventorPresentation`)
  * [Corel Presentations 7 (SHW)](`FileFormat::CorelPresentations7`)
  * [Flash Document (FLA)](`FileFormat::FlashDocument`)
  * [FlashPix (FPX)](`FileFormat::Flashpix`)
  * [Hangul Word Processor (HWP)](`FileFormat::HangulWordProcessor`)
  * [MicroStation Design (DGN)](`FileFormat::MicrostationDesign`)
  * [Microsoft Excel Spreadsheet (XLS)](`FileFormat::MicrosoftExcelSpreadsheet`)
  * [Microsoft PowerPoint Presentation (PPT)](`FileFormat::MicrosoftPowerpointPresentation`)
  * [Microsoft Project Plan (MPP)](`FileFormat::MicrosoftProjectPlan`)
  * [Microsoft Publisher Document (PUB)](`FileFormat::MicrosoftPublisherDocument`)
  * [Microsoft Visio Drawing (VSD)](`FileFormat::MicrosoftVisioDrawing`)
  * [Microsoft Word Document (DOC)](`FileFormat::MicrosoftWordDocument`)
  * [Microsoft Works 6 Spreadsheet (XLR)](`FileFormat::MicrosoftWorks6Spreadsheet`)
  * [Microsoft Works Database (WDB)](`FileFormat::MicrosoftWorksDatabase`)
  * [Microsoft Works Word Processor (WPS)](`FileFormat::MicrosoftWorksWordProcessor`)
  * [Outlook Item (MSG)](`FileFormat::OutlookItem`)
  * [Quattro Pro Spreadsheet (QPW)](`FileFormat::QuattroProSpreadsheet`)
  * [SOLIDWORKS Assembly (SLDASM)](`FileFormat::SolidworksAssembly`)
  * [SOLIDWORKS Drawing (SLDDRW)](`FileFormat::SolidworksDrawing`)
  * [SOLIDWORKS Part (SLDPRT)](`FileFormat::SolidworksPart`)
  * [StarCalc (SDC)](`FileFormat::Starcalc`)
  * [StarChart (SDS)](`FileFormat::Starchart`)
  * [StarDraw (SDA)](`FileFormat::Stardraw`)
  * [StarImpress (SDD)](`FileFormat::Starimpress`)
  * [StarMath (SMF)](`FileFormat::Starmath`)
  * [StarWriter (SDW)](`FileFormat::Starwriter`)
  * [Windows Installer Package (MSI)](`FileFormat::WindowsInstallerPackage`)
  * [WordPerfect Document (WPD)](`FileFormat::WordperfectDocument`)
  * [WordPerfect Graphics (WPG)](`FileFormat::WordperfectGraphics`)
- `reader-dmg` - Enables [Apple Disk Image (DMG)](`FileFormat::AppleDiskImage`) detection. Please
  note that this feature needs the end of the file, which holds the signature of the images that are
  not encrypted.
- `reader-ebml` - Enables [Extensible Binary Meta Language (EBML)](`FileFormat::ExtensibleBinaryMetaLanguage`)
  based file formats detection.
  * [Matroska 3D Video (MK3D)](`FileFormat::Matroska3dVideo`)
  * [Matroska Audio (MKA)](`FileFormat::MatroskaAudio`)
  * [Matroska Subtitles (MKS)](`FileFormat::MatroskaSubtitles`)
  * [Matroska Video (MKV)](`FileFormat::MatroskaVideo`)
  * [WebM](`FileFormat::Webm`)
- `reader-exe` - Enables [MS-DOS Executable (EXE)](`FileFormat::MsDosExecutable`) based file formats
  detection.
  * [Dynamic-Link Library (DLL)](`FileFormat::DynamicLinkLibrary`)
  * [Linear Executable (LE)](`FileFormat::LinearExecutable`)
  * [New Executable (NE)](`FileFormat::NewExecutable`)
  * [Portable Executable (PE)](`FileFormat::PortableExecutable`)
  * [Windows Font (FON)](`FileFormat::WindowsFont`)
- `reader-gzip` - Enables [gzip (GZ)](`FileFormat::Gzip`) based file formats detection.
  * [Blender (BLEND)](`FileFormat::Blender`)
  * [Gnumeric](`FileFormat::Gnumeric`)
  * [Scalable Vector Graphics GZIP (SVGZ)](`FileFormat::ScalableVectorGraphicsGzip`)
- `reader-hdf5` - Enables [Hierarchical Data Format 5 (HDF5)](`FileFormat::HierarchicalDataFormat5`)
  based file formats detection.
  * [Bathymetric Attributed Grid (BAG)](`FileFormat::BathymetricAttributedGrid`)
  * [Network Common Data Form (netCDF)](`FileFormat::NetworkCommonDataForm`)
- `reader-html` - Enables [HyperText Markup Language (HTML)](`FileFormat::HypertextMarkupLanguage`)
  detection for the documents that start with neither a document type nor their root element.
- `reader-id3v2` - Enables [ID3v2 (ID3)](`FileFormat::Id3v2`) based file formats detection.
  * [Advanced Audio Coding (AAC)](`FileFormat::AdvancedAudioCoding`)
  * [Audio Codec 3 (AC-3)](`FileFormat::AudioCodec3`)
  * [Free Lossless Audio Codec (FLAC)](`FileFormat::FreeLosslessAudioCodec`)
  * [MPEG-1/2 Audio Layer II (MP2)](`FileFormat::Mpeg12AudioLayer2`)
  * [MPEG-1/2 Audio Layer III (MP3)](`FileFormat::Mpeg12AudioLayer3`)
  * [Monkey's Audio (APE)](`FileFormat::MonkeysAudio`)
  * [Musepack (MPC)](`FileFormat::Musepack`)
  * [WavPack (WV)](`FileFormat::Wavpack`)
- `reader-jpeg` - Enables [Joint Photographic Experts Group (JPEG)](`FileFormat::JointPhotographicExpertsGroup`)
  based file formats detection.
  * [JPEG-LS (JLS)](`FileFormat::JpegLs`)
  * [Multi-Picture Format (MPO)](`FileFormat::MultiPictureFormat`)
- `reader-json` - Enables [JavaScript Object Notation (JSON)](`FileFormat::JavascriptObjectNotation`)
  based file formats detection.
  * [GL Transmission Format (glTF)](`FileFormat::GlTransmissionFormat`)
  * [GeoJSON](`FileFormat::Geojson`)
  * [JSON Feed](`FileFormat::JsonFeed`)
  * [JSON Lines (JSONL)](`FileFormat::JsonLines`)
  * [Jupyter Notebook (ipynb)](`FileFormat::JupyterNotebook`)
  * [TopoJSON](`FileFormat::Topojson`)
- `reader-mp4` - Enables [MPEG-4 Part 14 (MP4)](`FileFormat::Mpeg4Part14`) based file formats
  detection.
  * [MPEG-4 Part 14 Audio (MP4)](`FileFormat::Mpeg4Part14Audio`)
  * [MPEG-4 Part 14 Subtitles (MP4)](`FileFormat::Mpeg4Part14Subtitles`)
  * [MPEG-4 Part 14 Video (MP4)](`FileFormat::Mpeg4Part14Video`)
- `reader-pdf` - Enables [Portable Document Format (PDF)](`FileFormat::PortableDocumentFormat`)
  based file formats detection.
  * [Adobe Illustrator Artwork (AI)](`FileFormat::AdobeIllustratorArtwork`)
- `reader-rm` - Enables [RealMedia (RM)](`FileFormat::Realmedia`) based file formats detection.
  * [RealAudio (RA)](`FileFormat::Realaudio`)
  * [RealVideo (RV)](`FileFormat::Realvideo`)
- `reader-sqlite3` - Enables [SQLite 3](`FileFormat::Sqlite3`) based file formats detection.
  * [MBTiles](`FileFormat::Mbtiles`)
  * [Sketch](`FileFormat::Sketch`)
- `reader-tiff` - Enables [Tag Image File Format (TIFF)](`FileFormat::TagImageFileFormat`)
  based file formats detection.
  * [Digital Negative (DNG)](`FileFormat::DigitalNegative`)
  * [Flexible File Format (3F)](`FileFormat::FlexibleFileFormat`)
  * [Hasselblad 3F RAW (3FR)](`FileFormat::Hasselblad3fRaw`)
  * [Kodak Digital Camera (KDC)](`FileFormat::KodakDigitalCamera`)
  * [Kodak Digital Camera Raw (DCR)](`FileFormat::KodakDigitalCameraRaw`)
  * [Leaf Mosaic (MOS)](`FileFormat::LeafMosaic`)
  * [Nikon Electronic Format (NEF)](`FileFormat::NikonElectronicFormat`)
  * [Pentax Electronic File (PEF)](`FileFormat::PentaxElectronicFile`)
  * [Samsung RAW (SRW)](`FileFormat::SamsungRaw`)
  * [Sony Alpha Raw (ARW)](`FileFormat::SonyAlphaRaw`)
- `reader-txt` - Enables [Plain Text (TXT)](`FileFormat::PlainText`) based file formats detection when
  the file format is not recognized by its signature. Please note that plain text may be undetected
  when it is encoded neither in ASCII, nor in UTF-8, nor in UTF-16 after a byte order mark.
  * [Drawing Interchange Format ASCII (DXF)](`FileFormat::DrawingInterchangeFormatAscii`)
  * [Internet Message Format (EML)](`FileFormat::InternetMessageFormat`)
  * [LRC](`FileFormat::Lrc`)
  * [Protein Data Bank (PDB)](`FileFormat::ProteinDataBank`)
  * [SubRip Text (SRT)](`FileFormat::SubripText`)
  * [Wavefront Object (OBJ)](`FileFormat::WavefrontObject`)
  * [X BitMap (XBM)](`FileFormat::XBitmap`)
- `reader-xml` - Enables [Extensible Markup Language (XML)](`FileFormat::ExtensibleMarkupLanguage`)
  based file formats detection.
  * [3D XML (3DXML)](`FileFormat::ThreeDimensionalXml`)
  * [AbiWord (ABW)](`FileFormat::Abiword`)
  * [AbiWord Template (AWT)](`FileFormat::AbiwordTemplate`)
  * [Additive Manufacturing File Format (AMF)](`FileFormat::AdditiveManufacturingFileFormat`)
  * [Advanced Stream Redirector (ASX)](`FileFormat::AdvancedStreamRedirector`)
  * [Atom](`FileFormat::Atom`)
  * [Chemical Markup Language (CML)](`FileFormat::ChemicalMarkupLanguage`)
  * [Collaborative Design Activity (COLLADA)](`FileFormat::CollaborativeDesignActivity`)
  * [Extensible 3D (X3D)](`FileFormat::Extensible3d`)
  * [Extensible Metadata Platform (XMP)](`FileFormat::ExtensibleMetadataPlatform`)
  * [FictionBook (FB2)](`FileFormat::Fictionbook`)
  * [GDAL Virtual Format (VRT)](`FileFormat::GdalVirtualFormat`)
  * [GPS Exchange Format (GPX)](`FileFormat::GpsExchangeFormat`)
  * [Geography Markup Language (GML)](`FileFormat::GeographyMarkupLanguage`)
  * [Gnumeric](`FileFormat::Gnumeric`)
  * [HyperText Markup Language (HTML)](`FileFormat::HypertextMarkupLanguage`)
  * [InDesign Interchange (INX)](`FileFormat::IndesignInterchange`)
  * [Keyhole Markup Language (KML)](`FileFormat::KeyholeMarkupLanguage`)
  * [MPEG-DASH Media Presentation Description (MPD)](`FileFormat::MpegDashMediaPresentationDescription`)
  * [Mathematical Markup Language (MathML)](`FileFormat::MathematicalMarkupLanguage`)
  * [MuseScore (MSCX)](`FileFormat::Musescore`)
  * [Music Encoding Initiative (MEI)](`FileFormat::MusicEncodingInitiative`)
  * [MusicXML](`FileFormat::Musicxml`)
  * [Navigation Control File (NCX)](`FileFormat::NavigationControlFile`)
  * [OpenDocument Graphics Flat XML (FODG)](`FileFormat::OpendocumentGraphicsFlatXml`)
  * [OpenDocument Presentation Flat XML (FODP)](`FileFormat::OpendocumentPresentationFlatXml`)
  * [OpenDocument Spreadsheet Flat XML (FODS)](`FileFormat::OpendocumentSpreadsheetFlatXml`)
  * [OpenDocument Text Flat XML (FODT)](`FileFormat::OpendocumentTextFlatXml`)
  * [OpenStreetMap XML (OSM)](`FileFormat::OpenstreetmapXml`)
  * [Property List XML (plist)](`FileFormat::PropertyListXml`)
  * [QGIS Project (QGS)](`FileFormat::QgisProject`)
  * [Really Simple Syndication (RSS)](`FileFormat::ReallySimpleSyndication`)
  * [Scalable Vector Graphics (SVG)](`FileFormat::ScalableVectorGraphics`)
  * [Simple Object Access Protocol (SOAP)](`FileFormat::SimpleObjectAccessProtocol`)
  * [Synchronized Accessible Media Interchange (SAMI)](`FileFormat::SynchronizedAccessibleMediaInterchange`)
  * [Synchronized Multimedia Integration Language (SMIL)](`FileFormat::SynchronizedMultimediaIntegrationLanguage`)
  * [Tile Map XML (TMX)](`FileFormat::TileMapXml`)
  * [Tile Set XML (TSX)](`FileFormat::TileSetXml`)
  * [Timed Text Markup Language (TTML)](`FileFormat::TimedTextMarkupLanguage`)
  * [Training Center XML (TCX)](`FileFormat::TrainingCenterXml`)
  * [Uniform Office Format Presentation (UOP)](`FileFormat::UniformOfficeFormatPresentation`)
  * [Uniform Office Format Spreadsheet (UOS)](`FileFormat::UniformOfficeFormatSpreadsheet`)
  * [Uniform Office Format Text (UOT)](`FileFormat::UniformOfficeFormatText`)
  * [Universal Subtitle Format (USF)](`FileFormat::UniversalSubtitleFormat`)
  * [XML Localization Interchange File Format (XLIFF)](`FileFormat::XmlLocalizationInterchangeFileFormat`)
  * [XML Schema Definition (XSD)](`FileFormat::XmlSchemaDefinition`)
  * [XML Shareable Playlist Format (XSPF)](`FileFormat::XmlShareablePlaylistFormat`)
  * [XSL Transformations (XSLT)](`FileFormat::XslTransformations`)
  * [draw.io](`FileFormat::DrawIo`)
- `reader-zip` - Enables [ZIP](`FileFormat::Zip`)-based file formats detection.
  * [3D Manufacturing Format (3MF)](`FileFormat::ThreeDimensionalManufacturingFormat`)
  * [3D XML (3DXML)](`FileFormat::ThreeDimensionalXml`)
  * [Additive Manufacturing File Format (AMF)](`FileFormat::AdditiveManufacturingFileFormat`)
  * [Adobe Integrated Runtime (AIR)](`FileFormat::AdobeIntegratedRuntime`)
  * [Android App Bundle (AAB)](`FileFormat::AndroidAppBundle`)
  * [Android Package (APK)](`FileFormat::AndroidPackage`)
  * [Apple Keynote (Keynote)](`FileFormat::AppleKeynote`)
  * [Apple Numbers (Numbers)](`FileFormat::AppleNumbers`)
  * [Apple Pages (Pages)](`FileFormat::ApplePages`)
  * [Apple iBooks (iBooks)](`FileFormat::AppleIbooks`)
  * [Autodesk 123D (123DX)](`FileFormat::Autodesk123d`)
  * [Circuit Diagram Document (CDDX)](`FileFormat::CircuitDiagramDocument`)
  * [CorelDRAW Drawing (CDR)](`FileFormat::CoreldrawDrawing`)
  * [Design Web Format XPS (DWFx)](`FileFormat::DesignWebFormatXps`)
  * [Electronic Publication (EPUB)](`FileFormat::ElectronicPublication`)
  * [Enterprise Application Archive (EAR)](`FileFormat::EnterpriseApplicationArchive`)
  * [FictionBook ZIP (FBZ)](`FileFormat::FictionbookZip`)
  * [Figma Design (FIG)](`FileFormat::FigmaDesign`)
  * [Flash CS5 Document (FLA)](`FileFormat::FlashCs5Document`)
  * [Fusion 360 (F3D)](`FileFormat::Fusion360`)
  * [InDesign Markup Language (IDML)](`FileFormat::IndesignMarkupLanguage`)
  * [Java Archive (JAR)](`FileFormat::JavaArchive`)
  * [Keyhole Markup Language ZIP (KMZ)](`FileFormat::KeyholeMarkupLanguageZip`)
  * [Krita Document (KRA)](`FileFormat::KritaDocument`)
  * [Microsoft Excel Binary Workbook (XLSB)](`FileFormat::MicrosoftExcelBinaryWorkbook`)
  * [Microsoft Visio 2013 Drawing (VSDX)](`FileFormat::MicrosoftVisio2013Drawing`)
  * [Microsoft Visual Studio Extension (VSIX)](`FileFormat::MicrosoftVisualStudioExtension`)
  * [MuseScore ZIP (MSCZ)](`FileFormat::MusescoreZip`)
  * [MusicXML ZIP (MXL)](`FileFormat::MusicxmlZip`)
  * [NuGet Package (NUPKG)](`FileFormat::NugetPackage`)
  * [NumPy Array ZIP (NPZ)](`FileFormat::NumpyArrayZip`)
  * [Office Open XML Document (DOCX)](`FileFormat::OfficeOpenXmlDocument`)
  * [Office Open XML Presentation (PPTX)](`FileFormat::OfficeOpenXmlPresentation`)
  * [Office Open XML Spreadsheet (XLSX)](`FileFormat::OfficeOpenXmlSpreadsheet`)
  * [Open Word-Processor Markup Language (HWPX)](`FileFormat::OpenWordProcessorMarkupLanguage`)
  * [Open XML Paper Specification (OpenXPS)](`FileFormat::OpenXmlPaperSpecification`)
  * [OpenDocument Database (ODB)](`FileFormat::OpendocumentDatabase`)
  * [OpenDocument Formula (ODF)](`FileFormat::OpendocumentFormula`)
  * [OpenDocument Formula Template (OTF)](`FileFormat::OpendocumentFormulaTemplate`)
  * [OpenDocument Global Text (ODM)](`FileFormat::OpendocumentGlobalText`)
  * [OpenDocument Global Text Template (OTM)](`FileFormat::OpendocumentGlobalTextTemplate`)
  * [OpenDocument Graphics (ODG)](`FileFormat::OpendocumentGraphics`)
  * [OpenDocument Graphics Template (OTG)](`FileFormat::OpendocumentGraphicsTemplate`)
  * [OpenDocument Presentation (ODP)](`FileFormat::OpendocumentPresentation`)
  * [OpenDocument Presentation Template (OTP)](`FileFormat::OpendocumentPresentationTemplate`)
  * [OpenDocument Spreadsheet (ODS)](`FileFormat::OpendocumentSpreadsheet`)
  * [OpenDocument Spreadsheet Template (OTS)](`FileFormat::OpendocumentSpreadsheetTemplate`)
  * [OpenDocument Text (ODT)](`FileFormat::OpendocumentText`)
  * [OpenDocument Text Template (OTT)](`FileFormat::OpendocumentTextTemplate`)
  * [OpenOffice.org XML Drawing (SXD)](`FileFormat::OpenofficeOrgXmlDrawing`)
  * [OpenOffice.org XML Drawing Template (STD)](`FileFormat::OpenofficeOrgXmlDrawingTemplate`)
  * [OpenOffice.org XML Formula (SXM)](`FileFormat::OpenofficeOrgXmlFormula`)
  * [OpenOffice.org XML Master Document (SXG)](`FileFormat::OpenofficeOrgXmlMasterDocument`)
  * [OpenOffice.org XML Presentation (SXI)](`FileFormat::OpenofficeOrgXmlPresentation`)
  * [OpenOffice.org XML Presentation Template (STI)](`FileFormat::OpenofficeOrgXmlPresentationTemplate`)
  * [OpenOffice.org XML Spreadsheet (SXC)](`FileFormat::OpenofficeOrgXmlSpreadsheet`)
  * [OpenOffice.org XML Spreadsheet Template (STC)](`FileFormat::OpenofficeOrgXmlSpreadsheetTemplate`)
  * [OpenOffice.org XML Text Document (SXW)](`FileFormat::OpenofficeOrgXmlTextDocument`)
  * [OpenOffice.org XML Text Document Template (STW)](`FileFormat::OpenofficeOrgXmlTextDocumentTemplate`)
  * [OpenRaster (ORA)](`FileFormat::Openraster`)
  * [QGIS Project ZIP (QGZ)](`FileFormat::QgisProjectZip`)
  * [SOLIDWORKS Assembly (SLDASM)](`FileFormat::SolidworksAssembly`)
  * [SOLIDWORKS Drawing (SLDDRW)](`FileFormat::SolidworksDrawing`)
  * [SOLIDWORKS Part (SLDPRT)](`FileFormat::SolidworksPart`)
  * [Silverlight Application Package (XAP)](`FileFormat::SilverlightApplicationPackage`)
  * [Sketch 43](`FileFormat::Sketch43`)
  * [SpaceClaim Document (SCDOC)](`FileFormat::SpaceclaimDocument`)
  * [Universal Scene Description ZIP (USDZ)](`FileFormat::UniversalSceneDescriptionZip`)
  * [Web Application Archive (WAR)](`FileFormat::WebApplicationArchive`)
  * [Windows App Bundle (APPXBUNDLE)](`FileFormat::WindowsAppBundle`)
  * [Windows App Package (APPX)](`FileFormat::WindowsAppPackage`)
  * [XPInstall (XPI)](`FileFormat::Xpinstall`)
  * [iOS App Store Package (IPA)](`FileFormat::IosAppStorePackage`)
*/

#![deny(missing_docs)]
#![forbid(unsafe_code)]

#[macro_use]
mod macros;

mod bytes;
mod data;
mod formats;
mod headers;
mod index;
mod inflate;
mod lists;
mod readers;
mod texts;

use std::{
    fmt::{self, Display, Formatter},
    fs::File,
    io::{Read, Result, Seek, SeekFrom},
    path::Path,
};

use data::{Data, PAGE_SIZE, ReadSeek};

pub use formats::FileFormat;

impl FileFormat {
    /// Determines the file format from bytes.
    ///
    /// The bytes may be only the beginning of a file, whose first 40 KB hold all the signatures.
    /// When a [reader](crate#reader-features) needs more of it, the format of the signature is
    /// returned, such as [ZIP](`FileFormat::Zip`) for a
    /// [Java Archive (JAR)](`FileFormat::JavaArchive`). The few formats that the size or the end of
    /// a file tells need all its bytes, such as
    /// [Truevision TGA (TGA)](`FileFormat::TruevisionTga`).
    ///
    /// # Examples
    ///
    /// Detects from the first bytes of a
    /// [Portable Network Graphics (PNG)](`FileFormat::PortableNetworkGraphics`) file:
    ///
    /// ```
    /// use file_format::FileFormat;
    ///
    /// let fmt = FileFormat::from_bytes(b"\x89\x50\x4E\x47\x0D\x0A\x1A\x0A");
    /// assert_eq!(fmt, FileFormat::PortableNetworkGraphics);
    ///```
    ///
    /// Detects from a zeroed buffer:
    ///
    /// ```
    /// use file_format::FileFormat;
    ///
    /// let fmt = FileFormat::from_bytes(&[0; 1000]);
    /// assert_eq!(fmt, FileFormat::ArbitraryBinaryData);
    ///```
    ///
    /// Detects from the first bytes of the standard input:
    ///
    /// ```no_run
    /// use file_format::FileFormat;
    /// use std::io::{self, Read};
    ///
    /// let mut bytes = Vec::new();
    /// io::stdin().take(40_960).read_to_end(&mut bytes)?;
    /// let fmt = FileFormat::from_bytes(bytes);
    /// # Ok::<(), io::Error>(())
    ///```
    #[inline]
    #[must_use]
    pub fn from_bytes<B: AsRef<[u8]>>(bytes: B) -> Self {
        Self::from_data(Data::from_bytes(bytes.as_ref()))
    }

    /// Determines the file format from a file.
    ///
    /// This method opens the file at the given path, and reads its first 4 KB, then only the other
    /// parts that the [readers](crate#reader-features) need.
    ///
    /// # Errors
    ///
    /// This function will return an error if `path` does not exist, is a directory or cannot be
    /// read. Errors after the first 4 KB are ignored: the file format is then the one that these
    /// bytes tell.
    ///
    /// # Examples
    ///
    /// Basic usage:
    ///
    /// ```no_run
    /// use file_format::FileFormat;
    ///
    /// let fmt = FileFormat::from_file("fixtures/video/audio_video_interleave.avi")?;
    /// assert_eq!(fmt, FileFormat::AudioVideoInterleave);
    /// # Ok::<(), std::io::Error>(())
    ///```
    #[inline]
    pub fn from_file<P: AsRef<Path>>(path: P) -> Result<Self> {
        Self::from_start(&mut File::open(path)?)
    }

    /// Determines the file format from a reader.
    ///
    /// The reader must implement both [`Read`] and [`Seek`] so the detection logic can read the
    /// first 4 KB, then only the other parts that the [readers](crate#reader-features) need. It
    /// does not need a buffer, such as the one of a [`BufReader`](std::io::BufReader).
    ///
    /// The data are read from their start, whatever the position of the reader, which is the same
    /// before and after calling this method.
    ///
    /// For a stream that is not seekable, such as the [standard input](std::io::stdin), use
    /// [`from_bytes`](Self::from_bytes) with its first bytes.
    ///
    /// # Errors
    ///
    /// This function will return an error if the first 4 KB cannot be read, or if the reader fails
    /// to go to its start and back, in which case its position is unspecified. Errors after the
    /// first 4 KB are ignored: the file format is then the one that these bytes tell.
    ///
    /// # Examples
    ///
    /// Basic usage:
    ///
    /// ```
    /// use file_format::FileFormat;
    ///
    /// let fmt = FileFormat::from_reader(std::io::empty())?;
    /// assert_eq!(fmt, FileFormat::Empty);
    /// # Ok::<(), std::io::Error>(())
    ///```
    pub fn from_reader<R: Read + Seek>(mut reader: R) -> Result<Self> {
        let position = reader.stream_position()?;
        if position != 0 {
            reader.rewind()?;
        }
        let fmt = Self::from_start(&mut reader)?;
        reader.seek(SeekFrom::Start(position))?;
        Ok(fmt)
    }

    /// Determines the file format from a reader that is at its start.
    fn from_start(reader: &mut dyn ReadSeek) -> Result<Self> {
        let mut start = [0; PAGE_SIZE];
        Data::from_reader(reader, &mut start).map(Self::from_data)
    }

    /// Determines the file format of data.
    fn from_data(mut data: Data<'_>) -> Self {
        let start = data.start();
        if start.is_empty() {
            Self::Empty
        } else if let Some(fmt) = Self::from_signature(start) {
            // Keeps the format of the signature if its reader fails, unless the data are a text.
            Self::from_fmt_reader(fmt, &mut data)
                .or_else(|| Self::from_text(&mut data))
                .unwrap_or(fmt)
        } else {
            Self::from_generic_reader(&mut data)
        }
    }
}

impl Default for FileFormat {
    /// Returns the default file format which is
    /// [Arbitrary Binary Data (BIN)](`FileFormat::ArbitraryBinaryData`).
    #[inline]
    fn default() -> Self {
        Self::ArbitraryBinaryData
    }
}

impl Display for FileFormat {
    #[inline]
    fn fmt(&self, formatter: &mut Formatter<'_>) -> fmt::Result {
        formatter.pad(self.name())
    }
}

/// The broad category a [`FileFormat`] belongs to.
///
/// Every file format is classified into exactly one kind, such as [`Image`](Kind::Image),
/// [`Audio`](Kind::Audio), [`Document`](Kind::Document), and so on. Use
/// [`FileFormat::kind`] to retrieve it, or [`FileFormat::from_kind`] to list all formats
/// in a given category.
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[non_exhaustive]
pub enum Kind {
    /// Files and directories stored in a single, possibly compressed, archive.
    Archive,
    /// Musics, sound effects, and spoken audio recordings.
    Audio,
    /// Compressed single files or streams.
    Compressed,
    /// Organized collections of data.
    Database,
    /// Visual information using graphics and spatial relationships.
    Diagram,
    /// Images of floppy disks, optical discs, virtual machine disks and file systems.
    Disk,
    /// Word processing documents, desktop publishing documents and documentation.
    Document,
    /// Electronic books.
    Ebook,
    /// Machine-executable code, virtual machine code and shared libraries.
    Executable,
    /// Typefaces used for displaying text on screen or in print.
    Font,
    /// Mathematical formulas.
    Formula,
    /// Collections of geospatial features, GPS tracks and other location-related files.
    Geospatial,
    /// Animated images, icons, cursors, raster graphics and vector graphics.
    Image,
    /// Data that provides information about other data.
    Metadata,
    /// 3D models, CAD drawings, and other types of files used for creating or displaying 3D images.
    Model,
    /// Data which do not fit in any of the other kinds.
    Other,
    /// Collections of files bundled together for software distribution.
    Package,
    /// Lists of audio or video files, organized in a specific order for sequential playback.
    Playlist,
    /// Slide shows.
    Presentation,
    /// Copies of a read-only memory chip of computers, cartridges, or other electronic devices.
    Rom,
    /// Sheets of cells, which hold values or formulas.
    Spreadsheet,
    /// Subtitles and captions.
    Subtitle,
    /// Moving images, possibly with color and coordinated sound.
    Video,
}

impl Display for Kind {
    fn fmt(&self, formatter: &mut Formatter<'_>) -> fmt::Result {
        formatter.pad(match self {
            Self::Archive => "Archive",
            Self::Audio => "Audio",
            Self::Compressed => "Compressed",
            Self::Database => "Database",
            Self::Diagram => "Diagram",
            Self::Disk => "Disk",
            Self::Document => "Document",
            Self::Ebook => "Ebook",
            Self::Executable => "Executable",
            Self::Font => "Font",
            Self::Formula => "Formula",
            Self::Geospatial => "Geospatial",
            Self::Image => "Image",
            Self::Metadata => "Metadata",
            Self::Model => "Model",
            Self::Other => "Other",
            Self::Package => "Package",
            Self::Playlist => "Playlist",
            Self::Presentation => "Presentation",
            Self::Rom => "ROM",
            Self::Spreadsheet => "Spreadsheet",
            Self::Subtitle => "Subtitle",
            Self::Video => "Video",
        })
    }
}

#[cfg(feature = "serde")]
impl_serde! {
    Kind {
        Archive Audio Compressed Database Diagram Disk Document Ebook Executable Font Formula
        Geospatial Image Metadata Model Other Package Playlist Presentation Rom Spreadsheet
        Subtitle Video
    }
}
