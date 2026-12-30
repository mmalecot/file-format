# Version 0.30.0 (2026-12-30)

## API

- Add `#[must_use]` to the methods of `FileFormat` that only return a value
- Add `impl Display for Kind`
- Add `reader-dmg` feature to detect Apple Disk Image (DMG) files, whose signature is at their end
  unless they are encrypted
- Add `reader-gzip` feature to detect gzip-based file formats
- Add `reader-hdf5` feature to detect file formats based on Hierarchical Data Format 5 (HDF5)
- Add `reader-html` feature to detect HyperText Markup Language (HTML) files without document type
- Add `reader-jpeg` feature to detect file formats based on Joint Photographic Experts Group (JPEG)
- Add `reader-json` feature to detect file formats based on JavaScript Object Notation (JSON)
- Add `reader-tiff` feature to detect file formats based on Tag Image File Format (TIFF)
- Add `serde` feature to serialize and deserialize `FileFormat` and `Kind` by variant name
- Change `FileFormat::from_extension` argument type to also accept the extension of a `Path`
- Change `FileFormat::from_media_type` to ignore parameters, as in `text/html; charset=utf-8`
- Change the names of the formats whose variants are renamed below, such as "7-Zip" to "7z"
- Change the return types of `FileFormat::extension`, `FileFormat::media_type`, `FileFormat::name`
  and `FileFormat::short_name` from `&str` to `&'static str`, which outlives the format
- Drop `impl From<&[u8]> for FileFormat`, which `FileFormat::from_bytes` replaces
- Drop the signatures of Drawing Interchange Format ASCII (DXF), JSON Feed, SubRip Text (SRT) and
  the formats based on XML, such as Scalable Vector Graphics (SVG), which now need the `reader-txt`,
  `reader-json` and `reader-xml` features
- Enable `reader` feature by default (use `default-features = false` to only check the signatures)
- Raise the minimum supported Rust version from 1.85 to 1.93
- Rename `AdaptableScalableTextureCompression` to `AdaptiveScalableTextureCompression`
- Rename `AdditiveManufacturingFormat` to `AdditiveManufacturingFileFormat`
- Rename `AgeEncryption` to `Age`
- Rename `AndroidResourceStorageContainer` to `AndroidResourceTable`
- Rename `ApacheArrowColumnar` to `ApacheArrowIpcFile`
- Rename `DrawingExchangeFormatAscii` to `DrawingInterchangeFormatAscii`
- Rename `DrawingExchangeFormatBinary` to `DrawingInterchangeFormatBinary`
- Rename `ExecutableAndLinkableFormat` to `ExecutableAndLinkingFormat`
- Rename `ExperimentalComputingFacility` to `Xcf`
- Rename `ExtensibleStylesheetLanguageTransformations` to `XslTransformations`
- Rename `FigletFont` to `Figfont`
- Rename `FlashCs5Project` to `FlashCs5Document`
- Rename `FlashProject` to `FlashDocument`
- Rename `Jpeg2000Part3` to `MotionJpeg2000`
- Rename `JpegExtendedRange` to `JpegXr`
- Rename `MicrosoftSoftwareInstaller` to `WindowsInstallerPackage`
- Rename `MpegDashMpd` to `MpegDashMediaPresentationDescription`
- Rename `NeoGeoPocketColorRom` to `NeogeoPocketColorRom`
- Rename `NeoGeoPocketRom` to `NeogeoPocketRom`
- Rename `NikonElectronicFile` to `NikonElectronicFormat`
- Rename `NintendoSwitchExecutable` to `NintendoSharedObject`
- Rename `NintendoSwitchPackage` to `NintendoSubmissionPackage`
- Rename `OfficeOpenXmlDrawing` to `MicrosoftVisio2013Drawing`
- Rename `OggMultiplexedMedia` to `OggMultiplexProfile`
- Rename `OpendocumentTextMaster` to `OpendocumentGlobalText`
- Rename `OpendocumentTextMasterTemplate` to `OpendocumentGlobalTextTemplate`
- Rename `Openxps` to `OpenXmlPaperSpecification`
- Rename `PcapDump` to `PcapCapture`
- Rename `PcapNextGenerationDump` to `PcapNowGenericCapture`
- Rename `PolygonAscii` to `PolygonFileFormatAscii`
- Rename `PolygonBinary` to `PolygonFileFormatBinary`
- Rename `PortableBitmap` to `PortableBitMap`
- Rename `PortableGraymap` to `PortableGrayMap`
- Rename `PortablePixmap` to `PortablePixelMap`
- Rename `RedHatPackageManager` to `RpmPackageManager`
- Rename `SevenZip` to `SevenZ`
- Rename `SunXmlCalc` to `OpenofficeOrgXmlSpreadsheet`
- Rename `SunXmlCalcTemplate` to `OpenofficeOrgXmlSpreadsheetTemplate`
- Rename `SunXmlDraw` to `OpenofficeOrgXmlDrawing`
- Rename `SunXmlDrawTemplate` to `OpenofficeOrgXmlDrawingTemplate`
- Rename `SunXmlImpress` to `OpenofficeOrgXmlPresentation`
- Rename `SunXmlImpressTemplate` to `OpenofficeOrgXmlPresentationTemplate`
- Rename `SunXmlMath` to `OpenofficeOrgXmlFormula`
- Rename `SunXmlWriter` to `OpenofficeOrgXmlTextDocument`
- Rename `SunXmlWriterGlobal` to `OpenofficeOrgXmlMasterDocument`
- Rename `SunXmlWriterTemplate` to `OpenofficeOrgXmlTextDocumentTemplate`
- Rename `ThreeDimensionalStudioMax` to `ThreeDsMax`
- Rename `TiledMapXml` to `TileMapXml`
- Rename `TiledTilesetXml` to `TileSetXml`
- Rename `UnixArchiver` to `Ar`
- Rename `Xap` to `SilverlightApplicationPackage`

## Docs

- Add the short names and the extensions of the file formats to the search of the documentation

## Improvements

- Improve 3D Studio (3DS) detection for files without version
- Improve 3rd Generation Partnership Project 2 (3G2) detection for KDDI phones
- Improve Additive Manufacturing File Format (AMF) detection for compressed files when using
  `reader-zip` feature
- Improve Advanced Audio Coding (AAC) detection when it has checksums
- Improve age detection for armored files
- Improve Amiga Disk File (ADF) detection for disks with long file names
- Improve Animated Portable Network Graphics (APNG) detection when it gives its resolution
- Improve AppImage detection for type 1 files
- Improve Apple Disk Image (DMG) detection for encrypted images
- Improve Apple QuickTime (MOV) detection when it starts with a preview atom
- Improve Autodesk Alias (WIRE) detection for version 9 and older
- Improve AV1 Image File Format (AVIF) detection for the files with a minimal header or a general
  brand
- Improve BitTorrent (torrent) detection for files without tracker
- Improve Blender (BLEND) detection for compressed files when using `reader-gzip` feature
- Improve Cineon (CIN) detection for files in little-endian order
- Improve Common Object File Format (COFF) detection for ARM64
- Improve detection of audio files that start with an ID3v2 tag when using `reader-id3v2` feature
- Improve detection of Excel, PowerPoint, Publisher, Visio and Word documents without class
  identifier when using `reader-cfb` feature
- Improve detection of Extensible Markup Language (XML) and of the formats based on it without XML
  declaration when using `reader-xml` feature
- Improve detection of Flash, Project, Publisher and Visio documents made by other versions when
  using `reader-cfb` feature
- Improve detection of text-based formats in UTF-16 or after a byte order mark when using
  `reader-txt` feature
- Improve detection of text-based formats whose lines end with a carriage return, as on Mac OS
  Classic, when using `reader-txt` feature
- Improve detection of ZIP-based formats for archives of many files when using `reader-zip` feature
- Improve detection of ZIP-based formats for truncated archives when using `reader-zip` feature
- Improve Drawing Interchange Format ASCII (DXF) detection for drawings that start with comments, or
  made by other programs than AutoCAD, when using `reader-txt` feature
- Improve Electronic Publication (EPUB) and MusicXML ZIP (MXL) detection without readable media type
  when using `reader-zip` feature
- Improve Extensible Markup Language (XML) detection when it is encoded in UTF-16
- Improve Figma Design (FIG) detection for older files
- Improve Filmbox (FBX) detection for the text form
- Improve Fusion 360 (F3D) detection for files saved from other workspaces when using `reader-zip`
  feature
- Improve Java KeyStore (JKS) detection for the JCEKS type
- Improve JPEG-LS (JLS) detection for images that start with other segments when using `reader-jpeg`
  feature
- Improve JSON Feed detection for other layouts when using `reader-json` feature
- Improve Keyhole Markup Language ZIP (KMZ) detection for other names of document when using
  `reader-zip` feature
- Improve LLVM Bitcode (BC) detection for files made for Apple systems
- Improve LZ4 and Zstandard (zstd) detection when the data start with skippable frames
- Improve LZ4 detection for the legacy format
- Improve Mach-O detection for universal files with 64-bit offsets
- Improve Mega Drive ROM (MD) detection for headers that start with a space
- Improve Microsoft Excel Spreadsheet (XLS) detection for its first versions
- Improve Microsoft PowerPoint Presentation (PPT) detection for PowerPoint 4 when using `reader-cfb`
  feature
- Improve Microsoft Word Document (DOC) and Microsoft Visio Drawing (VSD) detection for their first
  versions
- Improve Microsoft Works Database (WDB) detection for Windows
- Improve Monkey's Audio (APE) detection for floating-point samples
- Improve MP3 URL (M3U) and SHOUTcast Playlist (PLS) detection for other beginnings
- Improve MPEG-2 Transport Stream (TS) detection for packets of 204 bytes
- Improve MPEG-4 Part 14 (MP4) detection for streaming files and other brands
- Improve MS-DOS Batch (BAT) detection for other letter cases
- Improve Nikon Electronic Format (NEF) and Sony Alpha Raw (ARW) detection for other cameras when
  using `reader-tiff` feature
- Improve Ogg Theora (Theora) detection when the file starts with a skeleton
- Improve OpenDocument Database (ODB) detection for its first media type when using `reader-zip`
  feature
- Improve OpenDocument detection for packages without media type when using `reader-zip` feature
- Improve Panasonic RAW (RW2) detection for older cameras
- Improve PCAP Capture (pcap) detection for captures in nanoseconds
- Improve PEM Certificate (PEM) detection for the trusted certificates of OpenSSL
- Improve PEM Certificate Signing Request (CSR) detection for `keytool` and Windows
- Improve PEM Private Key (PEM) detection for OpenSSH keys, and for elliptic curve keys that follow
  their parameters
- Improve Plain Text (TXT) detection for the output of programs and for texts in UTF-16 or in old
  encodings when using `reader-txt` feature
- Improve Portable Document Format (PDF) detection after other data when using `reader-pdf` feature
- Improve PostScript (PS) detection for files that start with a control character
- Improve Radiance HDR (HDR) detection for files made by ImageMagick and FFmpeg
- Improve Shell Script detection for other interpreters
- Improve SOLIDWORKS Assembly (SLDASM), SOLIDWORKS Drawing (SLDDRW) and SOLIDWORKS Part (SLDPRT)
  detection for files made since 2015 when using `reader-zip` feature
- Improve Squashfs detection for images in big-endian order
- Improve StereoLithography ASCII (STL) detection for solids without a name
- Improve StuffIt (SIT) detection for StuffIt 5 archives inside MacBinary
- Improve SubRip Text (SRT) detection when the first subtitle has any number, follows blank lines or
  has no space around its arrow, when using `reader-txt` feature
- Improve Tape Archive (tar) detection for archives older than the POSIX standard
- Improve Ultimate Soundtracker Module (MOD) detection for modules made by other trackers
- Improve Ultimate Soundtracker Module (MOD) detection for modules with 15 samples
- Improve Universal Scene Description ASCII (USDA) detection for later versions
- Improve Virtual Machine Disk (VMDK) detection for text descriptors
- Improve Waveform Audio (WAV) detection for its RF64, BW64 and RIFX variants
- Improve Web Application Archive (WAR) detection for archives without `web.xml` when using
  `reader-zip` feature
- Improve Windows Bitmap (BMP) detection for files made for OS/2
- Improve Windows Media Playlist (WPL) detection for documents with an XML declaration when using
  `reader-xml` feature
- Improve X PixMap (XPM) detection for version 2 of the format
- Improve XPInstall (XPI) detection for unsigned extensions when using `reader-zip` feature
- Improve ZIP detection for the first part of split archives
- Improve zoo detection for archives that start with another text

## Fixes

- Fix `AdvancedStreamRedirector` media type from "video/x-ms-asx" to "application/x-ms-asx"
- Fix `AppleItunesAudio` media type from "audio/x-m4a" to "audio/mp4"
- Fix `AppleItunesVideo` media type from "video/x-m4v" to "video/mp4"
- Fix `AutocadDrawing` media type from "application/x-dwg" to "image/vnd.dwg"
- Fix `Av1ImageFileFormatSequence` media type from "image/avif-sequence" to "image/avif"
- Fix `Bzip3` media type from "application/x-bzip3" to "application/vnd.bzip3"
- Fix `DerCertificate` media type from "application/x-x509-ca-cert" to "application/pkix-cert"
- Fix `DigitalPictureExchange` media type from "image/x-dpx" to "image/dpx"
- Fix `DrawingInterchangeFormatAscii` media type from "application/x-dxf" to "image/vnd.dxf"
- Fix `DrawingInterchangeFormatBinary` media type from "application/x-dxf" to "image/vnd.dxf"
- Fix `FileFormat::from_reader` when the reader is not at its start, and keep its position
- Fix `GoogleChromeExtension` media type from "application/x-google-chrome-extension" to
  "application/x-chrome-extension"
- Fix `Iso9660` media type from "application/x-iso9660-image" to "application/vnd.efi.iso"
- Fix `Jpeg2000Codestream` media type from "image/x-jp2-codestream" to "image/j2c"
- Fix `Matroska3dVideo` media type from "video/matroska" to "video/matroska-3d"
- Fix `MicrosoftDigitalVideoRecording` media type from "video/x-ms-asf" to "video/x-ms-dvr"
- Fix `MicrosoftVirtualHardDisk2` media type from "application/x-vhdx" to
  "application/x-virtualbox-vhdx"
- Fix `MicrosoftVirtualHardDisk` media type from "application/x-vhd" to
  "application/x-virtualbox-vhd"
- Fix `NeogeoPocketColorRom` media type from "application/x-neo-geo-pocket-rom" to
  "application/x-neo-geo-pocket-color-rom"
- Fix `NintendoDsRom` media type from "application/x-nintendo-ds-rom" to
  "application/vnd.nintendo.nitro.rom"
- Fix `NintendoEntertainmentSystemRom` media type from "application/x-nintendo-nes-rom" to
  "application/x-nes-rom"
- Fix `OggOpus` media type from "audio/opus" to "audio/ogg"
- Fix `OpendocumentDatabase` media type from "application/vnd.oasis.opendocument.database" to
  "application/vnd.oasis.opendocument.base"
- Fix `PemCertificate` media type from "application/x-pem-file" to
  "application/pem-certificate-chain"
- Fix `PgpMessage` media type from "application/pgp" to "application/pgp-encrypted"
- Fix `PictureExchange` media type from "image/x-pcx" to "image/vnd.zbrush.pcx"
- Fix `Realvideo` media type from "video/x-pn-realvideo" to "video/vnd.rn-realvideo"
- Fix `Shapefile` media type from "application/x-esri-shape" to "application/vnd.shp"
- Fix `Sketch43` media type from "image/x-sketch" to "application/x-sketch"
- Fix `Sketch` media type from "image/x-sketch" to "application/x-sketch"
- Fix `SmallWebFormat` media type from "application/x-shockwave-flash" to
  "application/vnd.adobe.flash.movie"
- Fix `ThreeDimensionalManufacturingFormat` media type from
  "application/vnd.ms-package.3dmanufacturing-3dmodel+xml" to "model/3mf"
- Fix `Vcalendar` media type from "text/calendar" to "text/x-vcalendar"
- Fix `VirtualMachineDisk` media type from "application/x-vmdk" to "application/x-virtualbox-vmdk"
- Fix `Wavpack` media type from "audio/wavpack" to "audio/x-wavpack"
- Fix `WindowsAppPackage` media type from "application/vnd.ms-appx" to "application/appx"
- Fix `WordperfectGraphics` media type from "application/vnd.wordperfect" to "application/x-wpg"
- Fix Adobe Integrated Runtime (AIR) and Flash CS5 Document (FLA) detected as ZIP when using
  `reader-zip` feature
- Fix Atari 7800 ROM (A78) signature for the later versions of its header
- Fix binary files that start with lines of text detected as Plain Text (TXT) when using
  `reader-txt` feature
- Fix brands of High Efficiency Image Coding (HEIC) and High Efficiency Image File Format (HEIF)
- Fix data compressed by zlib, such as Git objects, detected as Apple Disk Image (DMG)
- Fix detection of audio files with an ID3v2 extended header when using `reader-id3v2` feature
- Fix detection of plain text cut in the middle of a character when using `reader-txt` feature
- Fix detection of XML-based formats to rely on the root element when using `reader-xml` feature
- Fix excessive memory allocation on malformed ZIP files when using `reader-zip` feature
- Fix extension ("sgw" to "sxg") and short name ("SGW" to "SXG") of OpenOffice.org XML Master
  Document
- Fix extensions to use the most common ones: AVIFS ("avifs" to "avif"), COFF ("coff" to "obj"),
  ID3v2 ("id3" to "mp3"), IGES ("iges" to "igs"), J2C ("j2c" to "j2k"), JPX ("jpx" to "jpf"), Mach-O
  ("mach" to "dylib"), MathML ("mathml" to "mml"), ODEX ("dey" to "odex"), qcow ("qcow" to "qcow2"),
  Squashfs ("sqsh" to "squashfs"), TIFF ("tiff" to "tif")
- Fix files of ArcInfo coverages, grids and TINs detected as Common Object File Format (COFF) and
  Shapefile (SHP)
- Fix font suitcases (DFONT) detected as Windows Icon (ICO)
- Fix InDesign books and libraries detected as Adobe InDesign Document (INDD)
- Fix keys and other DER structures detected as DER Certificate (DER)
- Fix kinds to follow the function of the formats: Arrow, Avro and Parquet (`Other` to `Database`),
  AXML (`Metadata` to `Other`), CHM (`Other` to `Document`), DICOM and FITS (`Other` to `Image`),
  MAR (`Archive` to `Package`), Squashfs and WIM (`Archive` to `Disk`)
- Fix Lempel-Ziv-Markov chain algorithm (LZMA) signature, which missed most sizes of dictionary
- Fix Lotus 1-2-3 and Quattro Pro spreadsheets and TGA images detected as Windows Cursor (CUR)
- Fix media types of 3DS, AAB, ALZ, AppImage, APPXBUNDLE, ASTC, BBeB, CRT, DEX, FB2, FBZ, FF, FIT,
  IAM, IDW, IPN, IPT, MNG, NSO, NSP, PRG, SLDASM, SLDDRW, SLDPRT, Squashfs, TMX, TSX, WTV and XCI to
  use the ones of their vendors and of other tools
- Fix media types of age, SF2, STL, USDA and WDB to use the ones that the IANA registers
- Fix media types of ARSC, CIN, ODEX, PLY, SLN and WAT to follow the conventions of the types that
  no one declares
- Fix Microsoft Virtual Hard Disk (VHD) signature, which missed all images
- Fix MPEG-4 Part 14 Video (MP4) files larger than 4 GB detected as MPEG-4 Part 14 (MP4) when using
  `reader-mp4` feature
- Fix Multi Layer Archive (MLA) signature for version 2 of the format
- Fix Nikon Electronic Format (NEF) signature, which missed most cameras
- Fix Nintendo 64 ROM (N64) signature, which missed games with another clock rate
- Fix Olympus RAW Format (ORF) signature, which missed most cameras
- Fix overflow on malformed ASF and ZIP files when using `reader-asf` and `reader-zip` features
- Fix PCAP Now Generic Capture (pcapng) signature, which matched other data
- Fix performance issue on malformed ID3v2 files when using `reader-id3v2` feature
- Fix plain text detected as Apple QuickTime (MOV)
- Fix plain text detected as bzip2
- Fix plain text detected as cpio
- Fix plain text detected as GL Transmission Format Binary (GLB)
- Fix plain text detected as Google Draco (Draco)
- Fix plain text detected as Monkey's Audio (APE)
- Fix plain text detected as MPEG-2 Transport Stream (TS) and BDAV MPEG-2 Transport Stream (M2TS)
- Fix plain text detected as MS-DOS Executable (EXE) when using `reader-exe` and `reader-txt`
  features
- Fix plain text detected as MTV
- Fix plain text detected as Silicon Graphics Movie
- Fix plain text detected as TrueType (TTF)
- Fix plain text detected as zoo
- Fix printer files of WordPerfect detected as Corel Presentations (SHW)
- Fix raw photos of other cameras detected as Sony Alpha Raw (ARW)
- Fix short names to use the most recognized abbreviations: 3rd Generation Partnership Project
  ("3GPP" to "3GP"), 3rd Generation Partnership Project 2 ("3GPP2" to "3G2"), Apple Icon Image
  ("ICNS" to "icns"), BitTorrent ("Torrent" to "torrent"), Debian Package ("DEB" to "deb"), Design
  Web Format XPS ("DWFX" to "DWFx"), Long Range ZIP ("LRZIP" to "lrzip"), MS-DOS Batch ("Batch" to
  "BAT"), NEOGEO Pocket Color ROM ("NGC" to "NGPC"), Nintendo 64 ROM ("Z64" to "N64"), Open XML
  Paper Specification ("OXPS" to "OpenXPS"), Optimized Dalvik Executable ("DEY" to "ODEX"), PCAP
  Capture ("PCAP" to "pcap"), PCAP Now Generic Capture ("PCAPNG" to "pcapng"), PEM Certificate
  Signing Request ("PEM" to "CSR"), QEMU Copy On Write ("QCOW" to "qcow"), Tape Archive ("TAR" to
  "tar")
- Fix the spelling of the names of AU, Canon RAW (CRW), Canon RAW 2 (CR2), Canon RAW 3 (CR3),
  Dynamic-Link Library (DLL), eXtensible ARchive (XAR), Fujifilm RAW (RAF), Mozilla ARchive (MAR),
  MPEG-1/2 Audio Layer II (MP2), MPEG-1/2 Audio Layer III (MP3), Olympus RAW Format (ORF), Panasonic
  RAW (RW2), Roshal ARchive (RAR), SOLIDWORKS Assembly (SLDASM), SOLIDWORKS Drawing (SLDDRW),
  SOLIDWORKS Part (SLDPRT), Squashfs and StereoLithography ASCII (STL)
- Fix thin archives of `ar` detected as plain text
- Fix thumbnails of XV detected as Portable Arbitrary Map (PAM)
- Fix truncated files detected as Arbitrary Binary Data (BIN) when using reader features
- Fix VirtualBox Virtual Disk Image (VDI) signature, which missed the images of QEMU and of recent
  versions of VirtualBox
- Fix width and alignment ignored when displaying a `FileFormat`
- Fix WordPerfect Document (WPD) detected as WordPerfect Presentations (SHW)
- Fix WordPerfect Graphics (WPG) detected as WordPerfect Document (WPD)
- Remove the short names of `Ar` ("ar"), `DrawIo` ("DRAWIO"), `Latex` ("TeX"), `SevenZ` ("7Z"),
  `SiliconGraphicsMovie` ("SGI") and `Xcf` ("XCF"), which are not distinct abbreviations

## Internal changes

- Improve compile time, several times shorter for release builds
- Improve performance with the readers, which read only the pages that matter: on average, about 1.5
  times faster for most files, 4 times for XML files and 40 times for ZIP files

## New formats support

- 3D XML (3DXML)
- 4X Movie (4XM)
- AC3D
- Adobe Font Metrics (AFM)
- Adobe Photoshop Large Document (PSB)
- Advanced Module Format (AMF)
- Advanced Video Coding (H.264)
- Ami Pro (SAM)
- Apache ORC (ORC)
- Apple iBooks (iBooks)
- Apple Keynote (Keynote)
- Apple Numbers (Numbers)
- Apple Pages (Pages)
- AppleDouble
- AppleSingle
- AppleWorks (CWK)
- ARC
- ArcInfo Interchange File (E00)
- ASCII Scene Export (ASE)
- ASYLUM Music Format (AMF)
- Audible Audio (AA)
- Audio Codec 4 (AC-4)
- Basis Universal (Basis)
- Bathymetric Attributed Grid (BAG)
- Binary Cafe Stream (BFSTM)
- Binary CTR Stream (BCSTM)
- Binary Revolution Stream (BRSTM)
- BinHex (HQX)
- Bink 2 (BK2)
- Bink Video (BIK)
- Biovision Hierarchy (BVH)
- Blitz3D (B3D)
- Blizzard Picture (BLP)
- BSB Nautical Chart (KAP)
- Caligari trueSpace (COB)
- ChemDraw Exchange (CDX)
- Chemical Markup Language (CML)
- Common Data Format (CDF)
- Computer Graphics Metafile (CGM)
- Core Audio Format (CAF)
- CorelDRAW Drawing (CDR)
- Cramfs
- Data Fork Suitcase (DFONT)
- Data Interchange Format (DIF)
- dBASE (DBF)
- DCX
- DigiBooster Pro Module (DBM)
- Digital Negative (DNG)
- Digital Speech Standard (DSS)
- Digital Speech Standard Pro (DS2)
- Digital Tracker Module (DTM)
- Digital Video (DV)
- Digitrakker Module (MDL)
- Direct Stream Digital Interchange File Format (DSDIFF)
- Downloadable Sounds (DLS)
- DTS Coherent Acoustics (DTS)
- DTS-HD
- DuckDB
- E57
- Electron Archive (ASAR)
- Enhanced Compression Wavelet (ECW)
- Expert Witness Compression Format (EWF)
- Extensible Image Serialization Format (XISF)
- Extensible Metadata Platform (XMP)
- Farandole Composer Module (FAR)
- FlashPix (FPX)
- FlatGeobuf (FGB)
- Flexible File Format (3F)
- Fourth Extended File System (ext4)
- Galaxy Music System Module (J2B)
- GDAL Virtual Format (VRT)
- General Digital Music (GDM)
- GeoJSON
- GeoPackage (GPKG)
- GIMP Brush (GBR)
- GIMP Gradient (GGR)
- GIMP Image Pipe (GIH)
- GIMP Palette (GPL)
- GIMP Pattern (PAT)
- GL Transmission Format (glTF)
- Glyph Bitmap Distribution Format (BDF)
- Gnumeric
- GRIB
- Guitar Pro (GP5)
- Haiku Vector Icon Format (HVIF)
- Half-Life Model (MDL)
- Hangul Word Processor (HWP)
- Hasselblad 3F RAW (3FR)
- Hermes Bytecode (HBC)
- Hierarchical Data Format 4 (HDF4)
- Hierarchical Data Format 5 (HDF5)
- IDL Save (SAV)
- IMAGO Orpheus Module (IMF)
- Immersive Audio Model and Formats (IAMF)
- InDesign Interchange (INX)
- Intelligent Image Quality (IIQ)
- Interleaved Bitmap (ILBM)
- Internet Message Format (EML)
- IVF
- JavaScript Object Notation (JSON)
- Journalling Flash File System 2 (JFFS2)
- JPEG XS (JXS)
- JPEG XS Codestream (JXSC)
- JSON Lines (JSONL)
- Jupiter Tessellation (JT)
- Jupyter Notebook (ipynb)
- KeePass Database (KDBX)
- Kodak Digital Camera (KDC)
- Kodak Digital Camera Raw (DCR)
- Kodak Photo CD (PCD)
- Krita Document (KRA)
- LASer (LAS)
- LASzip (LAZ)
- Leaf Mosaic (MOS)
- LightWave Object (LWO)
- Liquid Tracker Module (LIQ)
- LiteRT (TFLite)
- Lotus 1-2-3 Worksheet (WK1)
- Lotus Word Pro (LWP)
- LRC
- Lytro Light Field Picture (LFP)
- MacCaption Closed Caption (MCC)
- MapInfo Interchange Format (MIF)
- MapInfo Table (TAB)
- MATLAB MAT-File (MAT)
- MBTiles
- MD5 Mesh
- Microsoft Excel Binary Workbook (XLSB)
- Microsoft OneNote (ONE)
- Microsoft Paint (MSP)
- MicroStation Design (DGN)
- MilkShape 3D (MS3D)
- Minolta RAW (MRW)
- Modo Scene (LXO)
- Moflex
- Multi-Picture Format (MPO)
- Multi-resolution Seamless Image Database (MrSID)
- MultiTracker Module (MTM)
- MuseScore (MSCX)
- MuseScore ZIP (MSCZ)
- Music Encoding Initiative (MEI)
- National Imagery Transmission Format (NITF)
- Navigation Control File (NCX)
- Nearly Raw Raster Data (NRRD)
- NES Sound Format (NSF)
- Network Common Data Form (netCDF)
- Neuroimaging Informatics Technology Initiative (NIfTI)
- Nintendo Relocatable Object (NRO)
- NoteWorthy Composer (NWC)
- NuGet Package (NUPKG)
- Nullsoft Video (NSV)
- NumPy Array (NPY)
- NumPy Array ZIP (NPZ)
- NuppelVideo (NUV)
- NUT
- Object File Format (OFF)
- OctaMED Module (MED)
- Oktalyzer Module (OKT)
- Open Word-Processor Markup Language (HWPX)
- OpenDocument Graphics Flat XML (FODG)
- OpenDocument Presentation Flat XML (FODP)
- OpenDocument Spreadsheet Flat XML (FODS)
- OpenDocument Text Flat XML (FODT)
- OpenMG Audio (OMA)
- OpenStreetMap Protocolbuffer Binary Format (PBF)
- OpenStreetMap XML (OSM)
- OS/2 Icon (ICO)
- Outlook Item (MSG)
- Pack200
- PaintShop Pro Image (PSP)
- PEM Certificate Revocation List (CRL)
- Pentax Electronic File (PEF)
- Phantom Cine (Cine)
- PKCS #12 (P12)
- PlayStation VAG (VAG)
- PMTiles
- Point Cloud Data (PCD)
- Poly Tracker Module (PTM)
- Polygon Model Data (PMD)
- Polygon Model eXtended (PMX)
- Portable Compiled Format (PCF)
- Power Tab (PTB)
- PowerVR Texture (PVR)
- Printer Font ASCII (PFA)
- Printer Font Binary (PFB)
- Printer Font Metrics (PFM)
- Privacy-Enhanced Mail (PEM)
- Program Database (PDB)
- Progressive Graphics File (PGF)
- Property List Binary (plist)
- Property List XML (plist)
- Protein Data Bank (PDB)
- Protracker Studio Module (PSM)
- Python Bytecode (PYC)
- Python Pickle (Pickle)
- QGIS Project (QGS)
- QGIS Project ZIP (QGZ)
- Quake II Model (MD2)
- Quake III Model (MD3)
- Quake Model (MDL)
- Quattro Pro Spreadsheet (QPW)
- quick3D (Q3O)
- QuickDraw Picture (PICT)
- Real Tracker Module (RTM)
- REDCODE RAW (R3D)
- ROM File System (ROMFS)
- Samsung RAW (SRW)
- SAS Catalog (SAS7BCAT)
- SAS Data Set (SAS7BDAT)
- SAS Transport File (XPT)
- Scalable Vector Graphics GZIP (SVGZ)
- Scenarist Closed Caption (SCC)
- Scream Tracker 2 Module (STM)
- Second Extended File System (ext2)
- Shorten (SHN)
- SID Tune (SID)
- Sigma RAW (X3F)
- Smacker Video (SMK)
- SNES-SPC700 Sound File (SPC)
- Sony Wave64 (W64)
- Spline Font Database (SFD)
- SPSS Data File (SAV)
- SPSS Portable File (POR)
- StarView Metafile (SVM)
- Stata Data File (DTA)
- StereoLithography Binary (STL)
- Sub Station Alpha (SSA)
- Sun Raster (RAS)
- Super Nintendo Entertainment System ROM (SNES)
- SuperCollider Synth Definition (SCSYNDEF)
- Symbolic Link (SYLK)
- Synchronized Accessible Media Interchange (SAMI)
- Synchronized Multimedia Integration Language (SMIL)
- Third Extended File System (ext3)
- Tom's lossless Audio Kompressor (TAK)
- TopoJSON
- Transport Neutral Encapsulation Format (TNEF)
- True Audio (TTA)
- Truevision TGA (TGA)
- TwinVQ (VQF)
- UBI File System (UBIFS)
- Ultra Tracker Module (ULT)
- UNIX dump
- Unsorted Block Images (UBI)
- Vector Quantized Animation (VQA)
- Visualization Toolkit (VTK)
- Wavefront Object (OBJ)
- Web ARChive (WARC)
- Windows Event Log (EVT)
- Windows Font (FON)
- Windows Prefetch (PF)
- Windows Registry Hive (REGF)
- Windows Resource (RES)
- Windows XML Event Log (EVTX)
- X BitMap (XBM)
- X File
- X Window Dump (XWD)
- XML Schema Definition (XSD)
- xWMA
- Yet Another Flash File System (YAFFS)
- zlib

# Version 0.29.0 (2026-03-27)

## API

- Add `FileFormat::from_kind` method to retrieve all file formats of a given `Kind`
- Add `FileFormat::from_extension` method to retrieve all file formats for a given extension (
  case-insensitive, leading `.` stripped automatically)
- Add `FileFormat::from_media_type` method to retrieve all file formats for a given media type (
  case-insensitive)
- Add `Hash`, `Ord`, and `PartialOrd` derives to `FileFormat` and `Kind`

## Improvements

- Signature buffer size is now computed at compile time from the signatures (`SIGNATURE_MAX_LEN`)
  instead of being hardcoded
- Arithmetic in readers is now safe: `u64` to `i64` conversions use `try_from`, subtractions use
  `checked_sub`, and MP4 `size == 0` boxes are handled per spec

## Fixes

- Fix `ToolCommandLanguageScript` short name from "Tcl Script" to "Tcl"
- Fix `SiliconGraphicsMovie` extension from "sgi" to "movie"
- Fix `Squashfs` name from "Squashfs" to "squashfs"
- Fix `PythonScript` media type from "text/x-script.python" to "text/x-python"
- Fix `WindowsCursor` media type from "image/x-icon" to "image/x-win-bitmap"
- Fix `UnixArchiver` short name from "archiver" to "ar"
- Remove `UnixCompress` short name (not a distinct abbreviation)
- Fix `Openxps` extension from "xps" to "oxps"

## New formats support

- Sony Alpha Raw (ARW)

# Version 0.28.0 (2025-08-07)

## New formats support

- Enhanced Metafile (EMF)
- Figma Design (FIG)

## Fixes

- Free Lossless Audio Codec (FLAC) media type
- Matroska 3D Video (MK3D) media type
- Matroska Audio (MKA) media type
- Matroska Video (MKV) media type

# Version 0.27.0 (2025-05-09)

## New formats support

- FIGlet Font (FLF)
- TrueType Collection (TTC)

# Version 0.26.0 (2024-11-07)

## API

- Add `reader-id3v2` feature

## Improvements

- Improve Free Lossless Audio Codec (FLAC) detection when it contains ID3v2 metadata
- Improve MPEG-1/2 Audio Layer 3 (MP3) detection

## New formats support

- ID3v2 (ID3)

# Version 0.25.0 (2024-05-08)

## Fixes

- Fix AutoCAD Drawing (DWG) signature

## New formats support

- Glyphs
- Sketch
- Sketch 43
- age encryption

# Version 0.24.0 (2024-02-03)

## API

- Add `Compressed` kind
- Add `Diagram` kind
- Add `Ebook` kind
- Add `Formula` kind
- Add `Metadata` kind
- Add `Other` kind
- Add `Presentation` kind
- Add `Spreadsheet` kind
- Change `FileFormat::from_bytes` argument type
- Drop `Application` kind
- Drop `Book` kind
- Drop `Certificate` kind
- Drop `Compression` kind
- Drop `Syndication` kind
- Drop `Text` kind
- Drop `serde` feature
- Rename `AdobeFlashPlayerAudio` to `FlashMp4Audio`
- Rename `AdobeFlashPlayerAudiobook` to `FlashMp4Audiobook`
- Rename `AdobeFlashPlayerProtectedVideo` to `FlashMp4ProtectedVideo`
- Rename `AdobeFlashPlayerVideo` to `FlashMp4Video`
- Rename `AdvancedCompressionEngine` to `Ace`
- Rename `AndroidCompiledResources` to `AndroidResourceStorageContainer`
- Rename `ApacheAvroObjectContainer` to `ApacheAvro`
- Rename `BitmapFontAscii` to `BmfontAscii`
- Rename `BitmapFontBinary` to `BmfontBinary`
- Rename `BittorrentFile` to `Bittorrent`
- Rename `DebianBinaryPackage` to `DebianPackage`
- Rename `DigitalAssetExchange` to `CollaborativeDesignActivity`
- Rename `FictionbookZipped` to `FictionbookZip`
- Rename `Iff8BitSampledVoice` to `EightBitSampledVoice`
- Rename `KeyholeMarkupLanguageZipped` to `KeyholeMarkupLanguageZip`
- Rename `MpegDashManifest` to `MpegDashMpd`
- Rename `MusicxmlZipped` to `MusicxmlZip`
- Rename `UniversalSceneDescriptionZipped` to `UniversalSceneDescriptionZip`

## Fixes

- Fix Apache Arrow Columnar (Arrow) media type
- Fix Apache Parquet (Parquet) media type
- Fix Audio Codec 3 (AC-3) media type
- Fix Audio Codec 3 (AC-3) short name
- Fix BMFont ASCII (FNT) media type
- Fix BMFont Binary (FNT) media type
- Fix Dalvik Executable (DEX) signature
- Fix DjVu kind
- Fix EOCD research when using `reader-zip` feature
- Fix Encapsulated PostScript (EPS) kind
- Fix LaTeX (TeX) kind
- Fix MTV media type
- Fix Microsoft Project Plan (MPP) kind
- Fix OpenDocument Graphics (ODG) kind
- Fix OpenDocument Graphics Template (OTG) kind
- Fix PostScript (PS) kind
- Fix Small Web Format (SWF) signature
- Fix Squashfs extension
- Fix StarDraw (SDA) kind
- Fix Sun XML Draw (SXD) kind
- Fix Sun XML Draw Template (STD) kind
- Fix WordPerfect Graphics (WPG) kind
- Fix WordPerfect Macro (WPM) kind

## Internal changes

- Refactor and improve readers

## New formats support

- Android App Bundle (AAB)
- AppImage
- Commodore 64 Cartridge (CRT)
- Commodore 64 Program (PRG)
- Corel Presentations (SHW)
- Corel Presentations 7 (SHW)
- Flash CS5 Project (FLA)
- Flash Project (FLA)
- Mozilla Archive (MAR)
- Multi Layer Archive (MLA)
- OpenXPS (OXPS)
- Uniform Office Format Presentation (UOP)
- Uniform Office Format Spreadsheet (UOS)
- Uniform Office Format Text (UOT)
- Windows App Bundle (APPXBUNDLE)
- WordPerfect Presentations (SHW)

# Version 0.23.0 (2023-12-11)

## Fixes

- Fix Neo Geo Pocket ROM (NGP) extension

## Improvements

- Add precision to the JSON Feed signature

## Internal changes

- Improve performance and precision of all readers

## New formats support

- Empty
- Microsoft Write (WRI)
- Neo Geo Pocket Color ROM (NGC)
- Picture Exchange (PCX)

# Version 0.22.0 (2023-11-04)

## Internal changes

- Remove `cfb` dependency when using `reader-cfb` feature
- Remove `zip` dependency when using `reader-zip` feature

# Version 0.21.0 (2023-09-29)

## API

- Add `reader-mp4` feature
- Drop MPEG-1/2 Audio Layer 1 (MP1) support

## Fixes

- Fix MPEG-DASH MPD (MPD) name

## Improvements

- Add precision to the 3rd Generation Partnership Project (3GPP) signature
- Add precision to the 3rd Generation Partnership Project 2 (3GPP2) signature
- Add precision to the High Efficiency Image File Format (HEIF) signature
- Add precision to the High Efficiency Image File Format Sequence (HEIFS) signature
- Add precision to the JPEG 2000 Part 1 (JP2) signature
- Add precision to the MPEG-4 Part 14 (MP4) signature

## New formats support

- ActiveMime (MSO)
- Amiga Disk File (ADF)
- MPEG-4 Part 14 (MP4)
- MPEG-4 Part 14 Audio (MP4)
- MPEG-4 Part 14 Subtitles (MP4)
- Matroska Subtitles (MKS)
- Silicon Graphics Movie (SGI)

# Version 0.20.0 (2023-09-07)

## New formats support

- MPEG-DASH MPD (MPD)
- Microsoft Works 6 Spreadsheet (XLR)
- Microsoft Works Database (WDB)
- Microsoft Works Spreadsheet (WKS)
- Microsoft Works Word Processor (WPS)

## Improvements

- Improve Timed Text Markup Language (TTML) detection

# Version 0.19.0 (2023-08-19)

## API

- Add `Database` kind
- Drop Stereolithography Binary (STL) support

## Improvements

- Detect FictionBook ZIP (FBZ) only with files in the root of the archive

## New formats support

- Autodesk 123D (123DX)
- Autodesk Alias (WIRE)
- Autodesk Inventor Assembly (IAM)
- Autodesk Inventor Drawing (IDW)
- Autodesk Inventor Part (IPT)
- Autodesk Inventor Presentation (IPN)
- CD Audio (CDA)
- Cinema 4D (C4D)
- Fusion 360 (F3D)
- Initial Graphics Exchange Specification (IGES)
- Microsoft Reader (LIT)
- SolidWorks Assembly (SLDASM)
- SolidWorks Drawing (SLDDRW)
- SolidWorks Part (SLDPRT)
- Standard for the Exchange of Product model data (STEP)
- Universal Scene Description ASCII (USDA)
- Universal Scene Description Binary (USDC)
- Universal Scene Description ZIP (USDZ)
- Virtual Reality Modeling Language (VRML)
- Windows Media Playlist (WPL)

# Version 0.18.0 (2023-07-14)

## API

- Add `Syndication` kind
- Rename `Mpeg1AudioLayer1` to `Mpeg12AudioLayer1`
- Rename `Mpeg1AudioLayer2` to `Mpeg12AudioLayer2`

## Docs

- Improve internal documentation

## Fixes

- Fix MPEG-1/2 Audio Layer 1 (MP1) name
- Fix MPEG-1/2 Audio Layer 2 (MP2) name

## Improvements

- Add MPEG-1/2 Audio Layer 1 (MP1) signature
- Add MPEG-1/2 Audio Layer 3 (MP3) signature
- Detect Scalable Vector Graphics (SVG) with an uppercase tag

## New formats support

- Atom
- JSON Feed
- Lempel-Ziv-Markov chain algorithm (LZMA)
- Mathematical Markup Language (MathML)
- Squashfs
- StarCalc (SDC)
- StarChart (SDS)
- StarDraw (SDA)
- StarImpress (SDD)
- StarMath (SMF)
- StarWriter (SDW)
- Sun XML Calc (SXC)
- Sun XML Calc Template (STC)
- Sun XML Draw (SXD)
- Sun XML Draw Template (STD)
- Sun XML Impress (SXI)
- Sun XML Impress Template (STI)
- Sun XML Math (SXM)
- Sun XML Writer (SXW)
- Sun XML Writer Global (SGW)
- Sun XML Writer Template (STW)
- Tiled Map XML (TMX)
- Tiled Tileset XML (TSX)
- Windows Imaging Format (WIM)
- WordPerfect Document (WPD)
- WordPerfect Graphics (WPG)
- WordPerfect Macro (WPM)
- openNURBS (3DM)
- rzip (RZ)

# Version 0.17.3 (2023-06-09)

## Fixes

- Fix performance issue on malformed EBML files when using `reader-ebml` feature

# Version 0.17.2 (2023-06-08)

## Fixes

- Fix performance issue on large Matroska files when using `reader-ebml` feature

# Version 0.17.1 (2023-06-07)

## Fixes

- Fix Lempel-Ziv Finite State Entropy (LZFSE) name
- Fix panic when reading an infinite stream via a reader (e.g. /dev/urandom on Linux)

# Version 0.17.0 (2023-06-05)

## API

- Add `Archive` kind
- Add `Book` kind
- Add `Certificate` kind
- Add `Compression` kind
- Add `Disk` kind
- Add `Document` kind
- Add `Executable` kind
- Add `Geospatial` kind
- Add `Package` kind
- Add `Playlist` kind
- Add `Rom` kind
- Add `Subtitle` kind
- Add `reader-asf` feature
- Add `reader-ebml` feature
- Add `reader-rm` feature
- Add `serde` feature
- Change the return type of `FileFormat::short_name` from `&str` to `Option<&str>`
- Drop `accuracy` features
- Drop `reader-mkv` feature
- Rename `AdvancedMediaVideo` to `ActionsMediaVideo`
- Rename `Extensible3dGraphics` to `Extensible3d`
- Rename `Mpeg1Video` to `Mpeg12Video`

## Fixes

- Fix Audio Interchange File Format (AIFF) media type
- Fix AutoCAD Drawing (DWG) media type
- Fix Drawing Exchange Format ASCII (DXF) media type
- Fix Drawing Exchange Format Binary (DXF) media type
- Fix Flexible Image Transport System (FITS) kind and media type
- Fix JPEG 2000 Part 3 (MJ2) kind and media type
- Fix JPEG Extended Range (JXR) name
- Fix MPEG-2 Transport Stream (TS) short name and extension
- Fix Multiple-image Network Graphics (MNG) media type
- Fix PEM Private Key (PEM) signatures
- Fix PEM-based formats short name
- Remove Java Class short name
- Remove macOS Alias short name

## Improvements

- Add precision to the AbiWord (ABW) signature
- Add precision to the AbiWord Template (AWT) signature
- Add precision to the Archived by Robert Jung (ARJ) signature
- Add precision to the Flash MP4 Audio (F4A) signature
- Add precision to the Flash MP4 Audiobook (F4B) signature
- Add precision to the Flash MP4 Protected Video (F4P) signature
- Add precision to the Flash MP4 Video (F4V) signature
- Add precision to the LLVM Bitcode (BC) signature
- Add precision to the MS-DOS Executable (EXE) signature
- Add precision to the Stereolithography Binary (STL) signature
- Add precision to the Windows Bitmap (BMP) signature
- Add precision to the cpio signature
- Detect Additive Manufacturing Format (AMF) without XML declaration
- Detect Advanced Stream Redirector (ASX) with XML declaration
- Detect Collaborative Design Activity (COLLADA) without XML declaration
- Detect Extensible 3D (X3D) without XML declaration
- Detect Extensible Stylesheet Language Transformations (XSLT) without XML declaration
- Detect GPS Exchange Format (GPX) without XML declaration
- Detect Geography Markup Language (GML) without XML declaration
- Detect Keyhole Markup Language (KML) without XML declaration
- Detect MusicXML without XML declaration
- Detect Really Simple Syndication (RSS) without XML declaration
- Detect Scalable Vector Graphics (SVG) without XML declaration
- Detect Simple Object Access Protocol (SOAP) without XML declaration
- Detect XML Localization Interchange File Format (XLIFF) without XML declaration
- Detect XML Shareable Playlist Format (XSPF) without XML declaration
- Detect draw.io (DRAWIO) without XML declaration
- Distinguish between BDAV MPEG-2 Transport Stream (MT2S) and MPEG-2 Transport Stream (TS)
- Optimize detection of EXE-based file formats when using `reader-exe` feature
- Optimize detection of XML-based file formats when using `reader-xml` feature

## Internal changes

- Update `cfb` dependency from 0.7 to 0.8

## New formats support

- 8-Bit Sampled Voice (8SVX)
- ACE
- AbiWord (ABW)
- AbiWord Template (AWT)
- Adobe Integrated Runtime (AIR)
- Advanced Systems Format (ASF)
- Atari 7800 ROM (A78)
- Audio Visual Research (AVR)
- BZip3 (BZ3)
- Broad Band eBook (BBeB)
- Canon Raw (CRW)
- Design Web Format (DWF)
- FictionBook (FB2)
- FictionBook ZIP (FBZ)
- Flexible and Interoperable Data Transfer (FIT)
- Game Gear ROM (GG)
- JPEG 2000 Codestream (J2C)
- Linear Executable (LE)
- MTV
- Mega Drive ROM (MD)
- Microsoft Digital Video Recording (DVR-MS)
- Neo Geo Pocket ROM (NGP)
- New Executable (NE)
- Nintendo Switch Executable (NSO)
- Nintendo Switch Package (NSP)
- Nintendo Switch ROM (XCI)
- OpenDocument Database (ODB)
- OpenDocument Formula (ODF)
- OpenDocument Formula Template (OTF)
- OpenDocument Graphics Template (OTG)
- OpenDocument Presentation Template (OTP)
- OpenDocument Spreadsheet Template (OTS)
- OpenDocument Text Master (ODM)
- OpenDocument Text Master Template (OTM)
- OpenDocument Text Template (OTT)
- PEM Public Key (PEM)
- QEMU Copy On Write (QCOW)
- RealAudio (RA)
- RealMedia (RM)
- RealVideo (RV)
- Sega Master System ROM (SMS)
- SpaceClaim Document (SCDOC)
- StuffIt (SIT)
- StuffIt X (SITX)
- Timed Text Markup Language (TTML)
- Training Center XML (TCX)
- Universal Subtitle Format (USF)
- Virtual Machine Disk (VMDK)
- Web Video Text Tracks (WebVTT)
- Windows Media Audio (WMA)
- Windows Recorded TV Show (WTV)
- Xbox 360 Executable (XEX)
- Xbox Executable (XBE)
- ZPAQ
- bzip (BZ)

# Version 0.16.0 (2023-03-28)

## API

- Differentiate Polygon ASCII (PLY) and Polygon Binary (PLY)
- Differentiate Stereolithography ASCII (STL) and Stereolithography Binary (STL)
- Rename `Extensible3DGraphics` to `Extensible3dGraphics`
- Rename `FastTracker2ExtendedModule` to `Fasttracker2ExtendedModule`
- Rename `MicrosoftDirectDrawSurface` to `MicrosoftDirectdrawSurface`
- Rename `OpenDocumentGraphics` to `OpendocumentGraphics`
- Rename `OpenDocumentPresentation` to `OpendocumentPresentation`
- Rename `OpenDocumentSpreadsheet` to `OpendocumentSpreadsheet`
- Rename `OpenDocumentText` to `OpendocumentText`
- Rename `QualcommPureVoice` to `QualcommPurevoice`
- Rename `Screamtracker3Module` to `ScreamTracker3Module`

## Fixes

- Fix Flexible Image Transport System (FITS) signature
- Fix Microsoft DirectDraw Surface (DDS) media type
- Fix PGP-based formats short name
- Fix Portable GrayMap (PGM) variant name
- Fix Scream Tracker 3 Module (S3M) name

## Improvements

- Add additional CLSIDs for some Compound File Binary (CFB) based file formats
- Add detection of HyperText Markup Language (HTML) files with a BOM
- Add detection of SubRip Text (SRT) files with a BOM
- Add precision to the Polygon ASCII (PLY) and Polygon Binary (PLY) signatures
- Add unit test for LLVM Bitcode (BC)

## New formats support

- 3D Studio (3DS)
- 3D Studio Max (MAX)
- Actions Media Video (AMV)
- Adaptable Scalable Texture Compression (ASTC)
- Additive Manufacturing Format (AMF)
- Advanced Stream Redirector (ASX)
- Autodesk Animator (FLI)
- Autodesk Animator Pro (FLC)
- BMFont ASCII (FNT)
- BMFont Binary (FNT)
- Drawing Exchange Format ASCII (DXF)
- Drawing Exchange Format Binary (DXF)
- Inter-Quake Export (IQE)
- Inter-Quake Model (IQM)
- JPEG Network Graphics (JNG)
- MagicaVoxel (VOX)
- Magick Image File Format (MIFF)
- Maya ASCII (MA)
- Maya Binary (MB)
- Model 3D ASCII (A3D)
- Model 3D Binary (M3D)
- Multiple-image Network Graphics (MNG)
- Portable FloatMap (PFM)
- Quite OK Audio (QOA)
- Quite OK Image (QOI)
- SHOUTcast Playlist (PLS)
- Silicon Graphics Image (SGI)
- SoundFont 2 (SF2)
- Ultimate Soundtracker Module (MOD)
- Universal 3D (U3D)
- WebAssembly Text (WAT)
- X PixMap (XPM)
- XML Shareable Playlist Format (XSPF)
- gettext Machine Object (MO)

# Version 0.15.0 (2023-03-06)

## Improvements

- Add detection of Extensible Markup Language (XML) files with a BOM

## Internal changes

- Make the file format kind optional in the declaration

## New formats support

- Collaborative Design Activity (COLLADA)
- Filmbox (FBX)
- InDesign Markup Language (IDML)
- MS-DOS Batch (Batch)
- Microsoft Visual Studio Solution (SLN)
- Polygon File Format (PLY)
- Portable Arbitrary Map (PAM)
- Portable BitMap (PBM)
- Portable GrayMap (PGM)
- Portable PixMap (PPM)
- Stereolithography (STL)
- SubRip Text (SRT)
- draw.io (DRAWIO)
- farbfeld (FF)

# Version 0.14.0 (2023-01-30)

## API

- Add a short name for Tool Command Language Script (Tcl Script)
- Add a short name for UNIX archiver (archiver)
- Add a short name for UNIX compress (compress)

## New formats support

- Apache Avro (Avro)
- Apache Parquet (Parquet)
- AutoCAD Drawing (DWG)
- BitTorrent (Torrent)
- JPEG-LS (JLS)
- MP3 URL (M3U)
- Personal Storage Table (PST)

# Version 0.13.0 (2023-01-22)

## API

- Add `FileFormat::short_name`
- Improve crate features
- Change the media type of Adobe Illustrator Artwork (AI) to `application/vnd.adobe.illustrator`

## Docs

- Improve global documentation

## Fixes

- Fix LHA signatures
- Fix vCalendar (VCS) extension

## Internal changes

- Improve the detection of Extensible Markup Language (XML) based file formats
- Move the declaration of the file formats to a dedicated module

## New formats support

- Extensible 3D (X3D)
- GPS Exchange Format (GPX)
- LArc (LZS)
- PMarc (PMA)
- XML Localization Interchange File Format (XLIFF)
- iCalendar (ICS)

# Version 0.12.0 (2022-12-30)

## API

- Add `accuracy` feature

## Docs

- Improve global documentation
- Simplify `lefi` example

## New formats support

- LaTeX (TeX)

# Version 0.11.0 (2022-12-21)

## Docs

- Remove dependencies of `lefi` example

## New formats support

- Clojure Script
- Extensible Markup Language (XML)
- Extensible Stylesheet Language Transformations (XSLT)
- Geography Markup Language (GML)
- HyperText Markup Language (HTML)
- Keyhole Markup Language (KML)
- Lua Script
- MusicXML
- MusicXML ZIP (MXL)
- Perl Script
- Plain Text (TXT)
- Python Script
- Really Simple Syndication (RSS)
- Ruby Script
- Scalable Vector Graphics (SVG)
- Shell Script
- Simple Object Access Protocol (SOAP)
- Tool Command Language Script (Tcl Script)
- vCalendar (VCS)
- vCard (VCF)

# Version 0.10.0 (2022-12-04)

## Fixes

- Fix inverted names between `MatroskaVideo` and `MetaInformationEncapsulation`

## New formats support

- Common Object File Format (COFF)
- Google Draco (Draco)
- ICC Profile (ICC)
- Mach-O
- OpenRaster (ORA)

# Version 0.9.1 (2022-11-30)

## Docs

- Fix `README.md`

# Version 0.9.0 (2022-11-30)

## API

- Add `FileFormat::kind`
- Rename `AdobeInDesignDocument` to `AdobeIndesignDocument`
- Rename `Ani` to `WindowsAnimatedCursor`
- Rename `AppleQuickTime` to `AppleQuicktime`
- Rename `Cur` to `WindowsCursor`
- Rename `EmbeddedOpenType` to `EmbeddedOpentype`
- Rename `Ico` to `WindowsIcon`
- Rename `JavaKeyStore` to `JavaKeystore`
- Rename `MacOsAlias` to `MacosAlias`
- Rename `MicrosoftVisioDrawing` to `OfficeOpenXmlDrawing`
- Rename `MpegAudioLayer3` to `Mpeg12AudioLayer3`
- Rename `OfficeOpenXmlWorkbook` to `OfficeOpenXmlSpreadsheet`
- Rename `OpenExr` to `Openexr`
- Rename `OpenType` to `Opentype`
- Rename `ScreamTracker3Module` to `Screamtracker3Module`
- Rename `SeqBox` to `Seqbox`
- Rename `SketchUp` to `Sketchup`
- Rename `TrueType` to `Truetype`
- Rename `VirtualBoxVirtualDiskImage` to `VirtualboxVirtualDiskImage`
- Rename `WavPack` to `Wavpack`
- Rename `WebAssemblyBinary` to `WebassemblyBinary`
- Rename `WebP` to `Webp`
- Rename `WindowsExecutable` to `MsDosExecutable`
- Rename `XpInstall` to `Xpinstall`

## Fixes

- Add MPEG-1/2 Audio Layer 3 (MP3) signature
- Add Matroska Video (MKV) signature
- Change UNIX archiver (archiver) extension from `ar` to `a` (preferred)
- Fix Apple QuickTime (MOV) signature
- Fix Joint Photographic Experts Group (JPEG) signature

## Internal changes

- Add `formats` macro
- Split items into modules

## New formats support

- Adobe Illustrator Artwork (AI)
- Circuit Diagram Document (CDDX)
- Creative Voice (VOC)
- DER Certificate (DER)
- DjVu
- Dynamic Link Library (DLL)
- Encapsulated PostScript (EPS)
- Enterprise Application Archive (EAR)
- Keyhole Markup Language ZIP (KMZ)
- LLVM Bitcode (BC)
- Lua Bytecode
- MPEG-1/2 Audio Layer 1 (MP1)
- MPEG-1/2 Audio Layer 2 (MP2)
- MPEG-2 Transport Stream (TS)
- Meta Information Encapsulation (MIE)
- Microsoft Access 2007 Database (ACCDB)
- Microsoft Access Database (MDB)
- Microsoft Excel Spreadsheet (XLS)
- Microsoft PowerPoint Presentation (PPTX)
- Microsoft Project Plan (MPP)
- Microsoft Publisher Document (PUB)
- Microsoft Software Installer (MSI)
- Microsoft Visio Drawing (VSD)
- Microsoft Word Document (DOC)
- PEM Certificate (PEM)
- PEM Certificate Signing Request (PEM)
- PEM Private Key (PEM)
- PGP Message (PGP)
- PGP Private Key Block (PGP)
- PGP Public Key Block (PGP)
- PGP Signature (PGP)
- PGP Signed Message (PGP)
- Portable Executable (PE)
- PostScript (PS)
- Rich Text Format (RTF)
- Sony Movie (MQV)
- TASTy
- Web Application Archive (WAR)
- WebM
- Windows App Package (APPX)
- iOS App Store Package (IPA)

# Version 0.8.0 (2022-11-06)

## API

- Add `FileFormat::from_reader`
- Add `impl From<&[u8]> for FileFormat`

## Docs

- Add `lefi` example
- Add `CHANGELOG.md`

## Internal changes

- Make signature offset optional
- Remove `FileFormat` enum generation with macro
- Simplify `signatures` macro

## New formats support

- 3D Manufacturing Format (3MF)
- Android Package (APK)
- Design Web Format XPS (DWFX)
- Electronic Publication (EPUB)
- Java Archive (JAR)
- Microsoft Visio Drawing (VSD)
- Microsoft Visual Studio Extension (VSIX)
- Office Open XML Document (DOCX)
- Office Open XML Presentation (PPTX)
- Office Open XML Spreadsheet (XLSX)
- OpenDocument Graphics (ODG)
- OpenDocument Presentation (ODP)
- OpenDocument Spreadsheet (ODS)
- OpenDocument Text (ODT)
- XAP
- XPInstall (XPI)

# Version 0.7.0 (2022-08-22)

## New formats support

- Android Binary XML (AXML)
- Android Resource Storage Container (ARSC)
- Optimized Dalvik Executable (DEY)

# Version 0.6.0 (2021-12-18)

## API

- Add `FileFormat::from_bytes`

# Version 0.5.0 (2021-12-12)

## API

- Switch back `FileFormat` type from a structure to an enum

## Discontinued formats

- 3D Manufacturing Format (3MF)
- Java Archive (JAR)
- MPEG-2 Transport Stream (TS)
- Microsoft Visio Drawing (VSD)
- Office Open XML Document (DOCX)
- Office Open XML Presentation (PPTX)
- Office Open XML Spreadsheet (XLSX)
- OpenDocument Graphics (ODG)
- OpenDocument Presentation (ODP)
- OpenDocument Spreadsheet (ODS)
- OpenDocument Text (ODT)
- Web Application Resource (WAR)
- XAP
- XPInstall (XPI)

## Improvements

- Add precision to the Dalvik Executable (DEX) signature
- Switch to Rust 2021

## New formats support

- Java KeyStore (JKS)

# Version 0.4.0 (2021-10-22)

## Docs

- Reorganize supported file formats table

## Improvements

- Add tests for all High Efficiency Image Coding Sequence (HEICS) format
- Add tests for all High Efficiency Image Coding (HEIC) format

## New formats support

- 3D Manufacturing Format (3MF)
- Java Archive (JAR)
- Microsoft DirectDraw Surface (DDS)
- Microsoft Visio Drawing (VSD)
- Office Open XML Document (DOCX)
- Office Open XML Presentation (PPTX)
- Office Open XML Spreadsheet (XLSX)
- Radiance HDR (HDR)
- Web Application Resource (WAR)
- XAP
- XPInstall (XPI)

# Version 0.3.0 (2021-10-18)

## API

- Switch `FileFormat` type from an enum to a structure

## Discontinued formats

- HyperText Markup Language (HTML)

## Fixes

- Use of the correct Tag Image File Format (TIFF) extension

## Improvements

- Add new Apple QuickTime (MOV) signatures
- Add new Audio Interchange File Format (AIFF) signature
- Add precision to the Debian Package (DEB) signature
- Add precision to the Flexible Image Transport System (FITS) signature
- Add precision to the Windows Media Video (WMV) signature
- Add precision to the Windows Shortcut (LNK) signature
- Improve support of some file formats
- Replace Microsoft Software Installer (MSI) by Compound File Binary (CFB)

## New formats support

- ALZ
- Apache Arrow Columnar (Arrow)
- Apple iTunes Audiobook (M4B)
- Canon Raw 2 (CR2)
- Canon Raw 3 (CR3)
- FastTracker 2 Extended Module (XM)
- Flash MP4 Audio (F4A)
- Flash MP4 Audiobook (F4B)
- Fujifilm Raw (RAF)
- Impulse Tracker Module (IT)
- LHA
- Lempel-Ziv Finite State Entropy (LZFSE)
- Microsoft Compiled HTML Help (CHM)
- Microsoft Virtual Hard Disk (VHD)
- Microsoft Virtual Hard Disk 2 (VHDX)
- Nikon Electronic File (NEF)
- Panasonic Raw (RW2)
- Qualcomm PureVoice (QCP)
- ScreamTracker 3 Module (S3M)
- SeqBox (SBX)
- Snappy
- Sony DSD Stream File (DSF)
- Windows Animated Cursor (ANI)
- Windows Cursor (CUR)
- cpio
- macOS Alias
- zoo

# Version 0.2.1 (2021-10-14)

## Fixes

- Fix Tag Image File Format (TIFF) signature

# Version 0.2.0 (2021-10-07)

## New formats support

- Animated Portable Network Graphics (APNG)
- Electronic Publication (EPUB)
- Game Boy Color ROM (GBC)
- HyperText Markup Language (HTML)
- Khronos Texture (KTX)
- Khronos Texture 2 (KTX2)
- MPEG-2 Transport Stream (TS)
- Material Exchange Format (MXF)
- Mobipocket (MOBI)
- Olympus Raw Format (ORF)
- OpenDocument Graphics (ODG)
- OpenDocument Presentation (ODP)
- OpenDocument Spreadsheet (ODS)
- OpenDocument Text (ODT)
- Rich Text Format (RTF)
- Shapefile (SHP)
- SketchUp (SKP)
- UNIX archiver (archiver)

# Version 0.1.0 (2021-10-03)

First version.
