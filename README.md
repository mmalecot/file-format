# file-format

![Build](https://img.shields.io/github/actions/workflow/status/mmalecot/file-format/ci.yml?branch=main&style=flat-square&logo=github)
[![Crates.io](https://img.shields.io/crates/v/file-format.svg?style=flat-square)](https://crates.io/crates/file-format)
[![Docs](https://img.shields.io/docsrs/file-format?style=flat-square&logo=docs.rs)](https://docs.rs/file-format)
![Rust](https://img.shields.io/badge/rust-1.93+-blueviolet.svg?logo=rust&style=flat-square)
![License](https://img.shields.io/badge/license-MIT%2FApache--2.0-blue.svg?style=flat-square)

Crate for determining the file format of a given file or stream.

It provides a variety of functions for identifying a wide range of file formats, including ZIP,
Compound File Binary (CFB), Extensible Markup Language (XML) and more.

It checks the signature of the file to determine its format and intelligently employs specific
readers when available for accurate identification. If the signature is not recognized, the crate
falls back to the default file format, which is Arbitrary Binary Data (BIN).

## Examples

Determines from a file:

```rust
use file_format::{FileFormat, Kind};

let fmt = FileFormat::from_file("fixtures/document/portable_document_format.pdf")?;
assert_eq!(fmt, FileFormat::PortableDocumentFormat);
assert_eq!(fmt.name(), "Portable Document Format");
assert_eq!(fmt.short_name(), Some("PDF"));
assert_eq!(fmt.media_type(), "application/pdf");
assert_eq!(fmt.extension(), "pdf");
assert_eq!(fmt.kind(), Kind::Document);
```

Determines from bytes:

```rust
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

```rust
use file_format::{FileFormat, Kind};

let formats = FileFormat::from_extension("jpg");
assert!(formats.contains(&FileFormat::JointPhotographicExpertsGroup));

let formats = FileFormat::from_media_type("image/jpeg");
assert!(formats.contains(&FileFormat::JointPhotographicExpertsGroup));

let formats = FileFormat::from_kind(Kind::Image);
assert!(formats.contains(&FileFormat::JointPhotographicExpertsGroup));
```

## Usage

Add this to your `Cargo.toml`:

```toml
[dependencies]
file-format = "0.30"
```

## Crate features

### Ecosystem features

These features are disabled by default.

- `serde` - Enables serialization and deserialization of `FileFormat` and `Kind` by variant name.

### Reader features

These features enable the detection of file formats that require a specific reader for
identification. All of them are enabled by default.

Disable the default features to choose the readers, which makes programs smaller. Without its
reader, an Office Open XML Document (DOCX) is detected as ZIP, a Scalable Vector Graphics (SVG) as
Extensible Markup Language (XML) if it has a declaration, and a Plain Text (TXT) as Arbitrary Binary
Data (BIN).

- `reader` - Enables all reader features.
- `reader-asf` - Enables Advanced Systems Format (ASF) based file formats detection.
- `reader-cfb` - Enables Compound File Binary (CFB) based file formats detection.
- `reader-dmg` - Enables Apple Disk Image (DMG) file format detection.
- `reader-ebml` - Enables Extensible Binary Meta Language (EBML) based file formats detection.
- `reader-exe` - Enables MS-DOS Executable (EXE) based file formats detection.
- `reader-gzip` - Enables gzip (GZ) based file formats detection.
- `reader-hdf5` - Enables Hierarchical Data Format 5 (HDF5) based file formats detection.
- `reader-html` - Enables HyperText Markup Language (HTML) file format detection.
- `reader-id3v2` - Enables ID3v2 (ID3) based file formats detection.
- `reader-jpeg` - Enables Joint Photographic Experts Group (JPEG) based file formats detection.
- `reader-json` - Enables JavaScript Object Notation (JSON) based file formats detection.
- `reader-mp4` - Enables MPEG-4 Part 14 (MP4) based file formats detection.
- `reader-pdf` - Enables Portable Document Format (PDF) based file formats detection.
- `reader-rm` - Enables RealMedia (RM) based file formats detection.
- `reader-sqlite3` - Enables SQLite 3 based file formats detection.
- `reader-tiff` - Enables Tag Image File Format (TIFF) based file formats detection.
- `reader-txt` - Enables Plain Text (TXT) based file formats detection.
- `reader-xml` - Enables Extensible Markup Language (XML) based file formats detection.
- `reader-zip` - Enables ZIP-based file formats detection.

## Supported file formats

### Archive

- 7z
- ACE
- ALZ
- ARC
- Archived by Robert Jung (ARJ)
- BinHex (HQX)
- Cabinet (CAB)
- Electron Archive (ASAR)
- LArc (LZS)
- LHA
- Multi Layer Archive (MLA)
- PMarc (PMA)
- Roshal ARchive (RAR)
- SeqBox (SBX)
- StuffIt (SIT)
- StuffIt X (SITX)
- Tape Archive (tar)
- UNIX dump
- Web ARChive (WARC)
- ZIP
- ZPAQ
- ar
- cpio
- eXtensible ARchive (XAR)
- zoo

### Audio

- 8-Bit Sampled Voice (8SVX)
- ASYLUM Music Format (AMF)
- AU
- Adaptive Multi-Rate (AMR)
- Advanced Audio Coding (AAC)
- Advanced Module Format (AMF)
- Apple iTunes Audio (M4A)
- Apple iTunes Audiobook (M4B)
- Apple iTunes Protected Audio (M4P)
- Audible Audio (AA)
- Audio Codec 3 (AC-3)
- Audio Codec 4 (AC-4)
- Audio Interchange File Format (AIFF)
- Audio Visual Research (AVR)
- Binary CTR Stream (BCSTM)
- Binary Cafe Stream (BFSTM)
- Binary Revolution Stream (BRSTM)
- Core Audio Format (CAF)
- Creative Voice (VOC)
- DTS Coherent Acoustics (DTS)
- DTS-HD
- DigiBooster Pro Module (DBM)
- Digital Speech Standard (DSS)
- Digital Speech Standard Pro (DS2)
- Digital Tracker Module (DTM)
- Digitrakker Module (MDL)
- Direct Stream Digital Interchange File Format (DSDIFF)
- Downloadable Sounds (DLS)
- Farandole Composer Module (FAR)
- FastTracker 2 Extended Module (XM)
- Flash MP4 Audio (F4A)
- Flash MP4 Audiobook (F4B)
- Free Lossless Audio Codec (FLAC)
- Galaxy Music System Module (J2B)
- General Digital Music (GDM)
- IMAGO Orpheus Module (IMF)
- Immersive Audio Model and Formats (IAMF)
- Impulse Tracker Module (IT)
- Liquid Tracker Module (LIQ)
- MPEG-1/2 Audio Layer II (MP2)
- MPEG-1/2 Audio Layer III (MP3)
- MPEG-4 Part 14 Audio (MP4)
- Matroska Audio (MKA)
- Monkey's Audio (APE)
- MultiTracker Module (MTM)
- Musepack (MPC)
- Musical Instrument Digital Interface (MIDI)
- NES Sound Format (NSF)
- OctaMED Module (MED)
- Ogg FLAC (OGA)
- Ogg Opus (Opus)
- Ogg Speex (Speex)
- Ogg Vorbis (Vorbis)
- Oktalyzer Module (OKT)
- OpenMG Audio (OMA)
- PlayStation VAG (VAG)
- Poly Tracker Module (PTM)
- Protracker Studio Module (PSM)
- Qualcomm PureVoice (QCP)
- Quite OK Audio (QOA)
- Real Tracker Module (RTM)
- RealAudio (RA)
- SID Tune (SID)
- SNES-SPC700 Sound File (SPC)
- Scream Tracker 2 Module (STM)
- Scream Tracker 3 Module (S3M)
- Shorten (SHN)
- Sony DSD Stream File (DSF)
- Sony Wave64 (W64)
- SoundFont 2 (SF2)
- SuperCollider Synth Definition (SCSYNDEF)
- Tom's lossless Audio Kompressor (TAK)
- True Audio (TTA)
- TwinVQ (VQF)
- Ultimate Soundtracker Module (MOD)
- Ultra Tracker Module (ULT)
- WavPack (WV)
- Waveform Audio (WAV)
- Windows Media Audio (WMA)
- xWMA

### Compressed

- BZip3 (BZ3)
- LZ4
- Lempel-Ziv Finite State Entropy (LZFSE)
- Lempel-Ziv-Markov chain algorithm (LZMA)
- Long Range ZIP (lrzip)
- Pack200
- Snappy
- UNIX compress
- XZ
- Zstandard (zstd)
- bzip (BZ)
- bzip2 (BZ2)
- gzip (GZ)
- lzip (LZ)
- lzop (LZO)
- rzip (RZ)
- zlib

### Database

- Apache Arrow IPC File (Arrow)
- Apache Avro (Avro)
- Apache ORC (ORC)
- Apache Parquet (Parquet)
- DuckDB
- KeePass Database (KDBX)
- Microsoft Access 2007 Database (ACCDB)
- Microsoft Access Database (MDB)
- Microsoft Works Database (WDB)
- OpenDocument Database (ODB)
- SAS Catalog (SAS7BCAT)
- SAS Data Set (SAS7BDAT)
- SAS Transport File (XPT)
- SPSS Data File (SAV)
- SPSS Portable File (POR)
- SQLite 3
- Stata Data File (DTA)
- Windows Registry Hive (REGF)
- dBASE (DBF)

### Diagram

- ChemDraw Exchange (CDX)
- Circuit Diagram Document (CDDX)
- Microsoft Visio 2013 Drawing (VSDX)
- Microsoft Visio Drawing (VSD)
- StarChart (SDS)
- draw.io

### Disk

- Amiga Disk File (ADF)
- Apple Disk Image (DMG)
- Cramfs
- Expert Witness Compression Format (EWF)
- Fourth Extended File System (ext4)
- ISO 9660 (ISO)
- Journalling Flash File System 2 (JFFS2)
- Microsoft Virtual Hard Disk (VHD)
- Microsoft Virtual Hard Disk 2 (VHDX)
- QEMU Copy On Write (qcow)
- ROM File System (ROMFS)
- Second Extended File System (ext2)
- Squashfs
- Third Extended File System (ext3)
- UBI File System (UBIFS)
- Unsorted Block Images (UBI)
- Virtual Machine Disk (VMDK)
- VirtualBox Virtual Disk Image (VDI)
- Windows Imaging Format (WIM)
- Yet Another Flash File System (YAFFS)

### Document

- AbiWord (ABW)
- AbiWord Template (AWT)
- Adobe InDesign Document (INDD)
- Ami Pro (SAM)
- Apple Pages (Pages)
- AppleWorks (CWK)
- DjVu
- Hangul Word Processor (HWP)
- InDesign Interchange (INX)
- InDesign Markup Language (IDML)
- Jupyter Notebook (ipynb)
- LaTeX
- Lotus Word Pro (LWP)
- Microsoft Compiled HTML Help (CHM)
- Microsoft OneNote (ONE)
- Microsoft Publisher Document (PUB)
- Microsoft Word Document (DOC)
- Microsoft Works Word Processor (WPS)
- Microsoft Write (WRI)
- Office Open XML Document (DOCX)
- Open Word-Processor Markup Language (HWPX)
- Open XML Paper Specification (OpenXPS)
- OpenDocument Global Text (ODM)
- OpenDocument Global Text Template (OTM)
- OpenDocument Text (ODT)
- OpenDocument Text Flat XML (FODT)
- OpenDocument Text Template (OTT)
- OpenOffice.org XML Master Document (SXG)
- OpenOffice.org XML Text Document (SXW)
- OpenOffice.org XML Text Document Template (STW)
- Portable Document Format (PDF)
- PostScript (PS)
- Rich Text Format (RTF)
- StarWriter (SDW)
- Uniform Office Format Text (UOT)
- WordPerfect Document (WPD)

### Ebook

- Apple iBooks (iBooks)
- Broad Band eBook (BBeB)
- Electronic Publication (EPUB)
- FictionBook (FB2)
- FictionBook ZIP (FBZ)
- Microsoft Reader (LIT)
- Mobipocket (MOBI)

### Executable

- Commodore 64 Program (PRG)
- Common Object File Format (COFF)
- Dalvik Executable (DEX)
- Dynamic-Link Library (DLL)
- Executable and Linking Format (ELF)
- Hermes Bytecode (HBC)
- Java Class
- LLVM Bitcode (BC)
- Linear Executable (LE)
- Lua Bytecode
- MS-DOS Executable (EXE)
- Mach-O
- New Executable (NE)
- Nintendo Relocatable Object (NRO)
- Nintendo Shared Object (NSO)
- Optimized Dalvik Executable (ODEX)
- Portable Executable (PE)
- Python Bytecode (PYC)
- WebAssembly Binary (Wasm)
- Xbox 360 Executable (XEX)
- Xbox Executable (XBE)

### Font

- Adobe Font Metrics (AFM)
- BMFont ASCII (FNT)
- BMFont Binary (FNT)
- Data Fork Suitcase (DFONT)
- Embedded OpenType (EOT)
- FIGfont (FLF)
- Glyph Bitmap Distribution Format (BDF)
- Glyphs
- OpenType (OTF)
- Portable Compiled Format (PCF)
- Printer Font ASCII (PFA)
- Printer Font Binary (PFB)
- Printer Font Metrics (PFM)
- Spline Font Database (SFD)
- TrueType (TTF)
- TrueType Collection (TTC)
- Web Open Font Format (WOFF)
- Web Open Font Format 2 (WOFF2)
- Windows Font (FON)

### Formula

- Mathematical Markup Language (MathML)
- OpenDocument Formula (ODF)
- OpenDocument Formula Template (OTF)
- OpenOffice.org XML Formula (SXM)
- StarMath (SMF)

### Geospatial

- ArcInfo Interchange File (E00)
- BSB Nautical Chart (KAP)
- Bathymetric Attributed Grid (BAG)
- FlatGeobuf (FGB)
- Flexible and Interoperable Data Transfer (FIT)
- GDAL Virtual Format (VRT)
- GPS Exchange Format (GPX)
- GRIB
- GeoJSON
- GeoPackage (GPKG)
- Geography Markup Language (GML)
- Keyhole Markup Language (KML)
- Keyhole Markup Language ZIP (KMZ)
- LASer (LAS)
- LASzip (LAZ)
- MBTiles
- MapInfo Interchange Format (MIF)
- MapInfo Table (TAB)
- National Imagery Transmission Format (NITF)
- OpenStreetMap Protocolbuffer Binary Format (PBF)
- OpenStreetMap XML (OSM)
- PMTiles
- QGIS Project (QGS)
- QGIS Project ZIP (QGZ)
- Shapefile (SHP)
- TopoJSON
- Training Center XML (TCX)

### Image

- AV1 Image File Format (AVIF)
- AV1 Image File Format Sequence (AVIFS)
- Adaptive Scalable Texture Compression (ASTC)
- Adobe Illustrator Artwork (AI)
- Adobe Photoshop Document (PSD)
- Adobe Photoshop Large Document (PSB)
- Animated Portable Network Graphics (APNG)
- Apple Icon Image (icns)
- Basis Universal (Basis)
- Better Portable Graphics (BPG)
- Blizzard Picture (BLP)
- Canon RAW (CRW)
- Canon RAW 2 (CR2)
- Canon RAW 3 (CR3)
- Cineon (CIN)
- Computer Graphics Metafile (CGM)
- CorelDRAW Drawing (CDR)
- DCX
- Digital Imaging and Communications in Medicine (DICOM)
- Digital Negative (DNG)
- Digital Picture Exchange (DPX)
- Encapsulated PostScript (EPS)
- Enhanced Compression Wavelet (ECW)
- Enhanced Metafile (EMF)
- Extensible Image Serialization Format (XISF)
- Figma Design (FIG)
- FlashPix (FPX)
- Flexible File Format (3F)
- Flexible Image Transport System (FITS)
- Free Lossless Image Format (FLIF)
- Fujifilm RAW (RAF)
- GIMP Brush (GBR)
- GIMP Image Pipe (GIH)
- GIMP Pattern (PAT)
- Graphics Interchange Format (GIF)
- Haiku Vector Icon Format (HVIF)
- Hasselblad 3F RAW (3FR)
- High Efficiency Image Coding (HEIC)
- High Efficiency Image Coding Sequence (HEICS)
- High Efficiency Image File Format (HEIF)
- High Efficiency Image File Format Sequence (HEIFS)
- Intelligent Image Quality (IIQ)
- Interleaved Bitmap (ILBM)
- JPEG 2000 Codestream (J2C)
- JPEG 2000 Part 1 (JP2)
- JPEG 2000 Part 2 (JPX)
- JPEG 2000 Part 6 (JPM)
- JPEG Network Graphics (JNG)
- JPEG XL (JXL)
- JPEG XR (JXR)
- JPEG XS (JXS)
- JPEG XS Codestream (JXSC)
- JPEG-LS (JLS)
- Joint Photographic Experts Group (JPEG)
- Khronos Texture (KTX)
- Khronos Texture 2 (KTX2)
- Kodak Digital Camera (KDC)
- Kodak Digital Camera Raw (DCR)
- Kodak Photo CD (PCD)
- Krita Document (KRA)
- Leaf Mosaic (MOS)
- Lytro Light Field Picture (LFP)
- Magick Image File Format (MIFF)
- Microsoft DirectDraw Surface (DDS)
- Microsoft Paint (MSP)
- Minolta RAW (MRW)
- Multi-Picture Format (MPO)
- Multi-resolution Seamless Image Database (MrSID)
- Multiple-image Network Graphics (MNG)
- Nearly Raw Raster Data (NRRD)
- Neuroimaging Informatics Technology Initiative (NIfTI)
- Nikon Electronic Format (NEF)
- OS/2 Icon (ICO)
- Olympus RAW Format (ORF)
- OpenDocument Graphics (ODG)
- OpenDocument Graphics Flat XML (FODG)
- OpenDocument Graphics Template (OTG)
- OpenEXR (EXR)
- OpenOffice.org XML Drawing (SXD)
- OpenOffice.org XML Drawing Template (STD)
- OpenRaster (ORA)
- PaintShop Pro Image (PSP)
- Panasonic RAW (RW2)
- Pentax Electronic File (PEF)
- Picture Exchange (PCX)
- Portable Arbitrary Map (PAM)
- Portable Bit Map (PBM)
- Portable FloatMap (PFM)
- Portable Gray Map (PGM)
- Portable Network Graphics (PNG)
- Portable Pixel Map (PPM)
- PowerVR Texture (PVR)
- Progressive Graphics File (PGF)
- QuickDraw Picture (PICT)
- Quite OK Image (QOI)
- Radiance HDR (HDR)
- Samsung RAW (SRW)
- Scalable Vector Graphics (SVG)
- Scalable Vector Graphics GZIP (SVGZ)
- Sigma RAW (X3F)
- Silicon Graphics Image (SGI)
- Sketch
- Sketch 43
- Sony Alpha Raw (ARW)
- StarDraw (SDA)
- StarView Metafile (SVM)
- Sun Raster (RAS)
- Tag Image File Format (TIFF)
- Truevision TGA (TGA)
- WebP
- Windows Animated Cursor (ANI)
- Windows Bitmap (BMP)
- Windows Cursor (CUR)
- Windows Icon (ICO)
- Windows Metafile (WMF)
- WordPerfect Graphics (WPG)
- X BitMap (XBM)
- X PixMap (XPM)
- X Window Dump (XWD)
- XCF
- farbfeld (FF)

### Metadata

- AppleDouble
- BitTorrent (torrent)
- CD Audio (CDA)
- Extensible Metadata Platform (XMP)
- ID3v2 (ID3)
- Meta Information Encapsulation (MIE)
- Navigation Control File (NCX)
- Program Database (PDB)
- TASTy
- Windows Shortcut (LNK)
- macOS Alias

### Model

- 3D Manufacturing Format (3MF)
- 3D Studio (3DS)
- 3D XML (3DXML)
- 3ds Max (MAX)
- AC3D
- ASCII Scene Export (ASE)
- Additive Manufacturing File Format (AMF)
- AutoCAD Drawing (DWG)
- Autodesk 123D (123DX)
- Autodesk Alias (WIRE)
- Autodesk Inventor Assembly (IAM)
- Autodesk Inventor Drawing (IDW)
- Autodesk Inventor Part (IPT)
- Autodesk Inventor Presentation (IPN)
- Biovision Hierarchy (BVH)
- Blender (BLEND)
- Blitz3D (B3D)
- Caligari trueSpace (COB)
- Chemical Markup Language (CML)
- Cinema 4D (C4D)
- Collaborative Design Activity (COLLADA)
- Design Web Format (DWF)
- Design Web Format XPS (DWFx)
- Drawing Interchange Format ASCII (DXF)
- Drawing Interchange Format Binary (DXF)
- E57
- Extensible 3D (X3D)
- Filmbox (FBX)
- Fusion 360 (F3D)
- GL Transmission Format (glTF)
- GL Transmission Format Binary (GLB)
- Google Draco (Draco)
- Half-Life Model (MDL)
- Initial Graphics Exchange Specification (IGES)
- Inter-Quake Export (IQE)
- Inter-Quake Model (IQM)
- Jupiter Tessellation (JT)
- LightWave Object (LWO)
- MD5 Mesh
- MagicaVoxel (VOX)
- Maya ASCII (MA)
- Maya Binary (MB)
- MicroStation Design (DGN)
- MilkShape 3D (MS3D)
- Model 3D ASCII (A3D)
- Model 3D Binary (M3D)
- Modo Scene (LXO)
- Object File Format (OFF)
- Point Cloud Data (PCD)
- Polygon File Format ASCII (PLY)
- Polygon File Format Binary (PLY)
- Polygon Model Data (PMD)
- Polygon Model eXtended (PMX)
- Protein Data Bank (PDB)
- Quake II Model (MD2)
- Quake III Model (MD3)
- Quake Model (MDL)
- SOLIDWORKS Assembly (SLDASM)
- SOLIDWORKS Drawing (SLDDRW)
- SOLIDWORKS Part (SLDPRT)
- SketchUp (SKP)
- SpaceClaim Document (SCDOC)
- Standard for the Exchange of Product model data (STEP)
- StereoLithography ASCII (STL)
- StereoLithography Binary (STL)
- Universal 3D (U3D)
- Universal Scene Description ASCII (USDA)
- Universal Scene Description Binary (USDC)
- Universal Scene Description ZIP (USDZ)
- Virtual Reality Modeling Language (VRML)
- Visualization Toolkit (VTK)
- Wavefront Object (OBJ)
- X File
- openNURBS (3DM)
- quick3D (Q3O)

### Other

- ActiveMime (MSO)
- Advanced Systems Format (ASF)
- Android Binary XML (AXML)
- Android Resource Table (ARSC)
- AppleSingle
- Arbitrary Binary Data (BIN)
- Atom
- Clojure Script
- Common Data Format (CDF)
- Compound File Binary (CFB)
- DER Certificate (DER)
- Empty
- Extensible Binary Meta Language (EBML)
- Extensible Markup Language (XML)
- Flash CS5 Document (FLA)
- Flash Document (FLA)
- GIMP Gradient (GGR)
- GIMP Palette (GPL)
- Guitar Pro (GP5)
- Hierarchical Data Format 4 (HDF4)
- Hierarchical Data Format 5 (HDF5)
- HyperText Markup Language (HTML)
- ICC Profile (ICC)
- IDL Save (SAV)
- Internet Message Format (EML)
- JSON Feed
- JSON Lines (JSONL)
- Java KeyStore (JKS)
- JavaScript Object Notation (JSON)
- LiteRT (TFLite)
- Lua Script
- MATLAB MAT-File (MAT)
- MPEG-4 Part 14 (MP4)
- MS-DOS Batch (BAT)
- Microsoft Project Plan (MPP)
- Microsoft Visual Studio Solution (SLN)
- MuseScore (MSCX)
- MuseScore ZIP (MSCZ)
- Music Encoding Initiative (MEI)
- MusicXML
- MusicXML ZIP (MXL)
- Network Common Data Form (netCDF)
- NoteWorthy Composer (NWC)
- NumPy Array (NPY)
- NumPy Array ZIP (NPZ)
- Ogg Multiplex Profile (OGX)
- Outlook Item (MSG)
- PCAP Capture (pcap)
- PCAP Now Generic Capture (pcapng)
- PEM Certificate (PEM)
- PEM Certificate Revocation List (CRL)
- PEM Certificate Signing Request (CSR)
- PEM Private Key (PEM)
- PEM Public Key (PEM)
- PGP Message (PGP)
- PGP Private Key Block (PGP)
- PGP Public Key Block (PGP)
- PGP Signature (PGP)
- PGP Signed Message (PGP)
- PKCS #12 (P12)
- Perl Script
- Personal Storage Table (PST)
- Plain Text (TXT)
- Power Tab (PTB)
- Privacy-Enhanced Mail (PEM)
- Property List Binary (plist)
- Property List XML (plist)
- Python Pickle (Pickle)
- Python Script
- RealMedia (RM)
- Really Simple Syndication (RSS)
- Ruby Script
- Shell Script
- Simple Object Access Protocol (SOAP)
- Small Web Format (SWF)
- Tile Map XML (TMX)
- Tile Set XML (TSX)
- Tool Command Language Script (Tcl)
- Transport Neutral Encapsulation Format (TNEF)
- WebAssembly Text (WAT)
- Windows Event Log (EVT)
- Windows Prefetch (PF)
- Windows Resource (RES)
- Windows XML Event Log (EVTX)
- WordPerfect Macro (WPM)
- XML Localization Interchange File Format (XLIFF)
- XML Schema Definition (XSD)
- XSL Transformations (XSLT)
- age
- gettext Machine Object (MO)
- iCalendar (ICS)
- vCalendar (VCS)
- vCard (VCF)

### Package

- Adobe Integrated Runtime (AIR)
- Android App Bundle (AAB)
- Android Package (APK)
- AppImage
- Debian Package (deb)
- Enterprise Application Archive (EAR)
- Google Chrome Extension (CRX)
- Java Archive (JAR)
- Microsoft Visual Studio Extension (VSIX)
- Mozilla ARchive (MAR)
- Nintendo Submission Package (NSP)
- NuGet Package (NUPKG)
- RPM Package Manager (RPM)
- Silverlight Application Package (XAP)
- Web Application Archive (WAR)
- Windows App Bundle (APPXBUNDLE)
- Windows App Package (APPX)
- Windows Installer Package (MSI)
- XPInstall (XPI)
- iOS App Store Package (IPA)

### Playlist

- Advanced Stream Redirector (ASX)
- MP3 URL (M3U)
- MPEG-DASH Media Presentation Description (MPD)
- SHOUTcast Playlist (PLS)
- Windows Media Playlist (WPL)
- XML Shareable Playlist Format (XSPF)

### Presentation

- Apple Keynote (Keynote)
- Corel Presentations (SHW)
- Corel Presentations 7 (SHW)
- Microsoft PowerPoint Presentation (PPT)
- Office Open XML Presentation (PPTX)
- OpenDocument Presentation (ODP)
- OpenDocument Presentation Flat XML (FODP)
- OpenDocument Presentation Template (OTP)
- OpenOffice.org XML Presentation (SXI)
- OpenOffice.org XML Presentation Template (STI)
- StarImpress (SDD)
- Synchronized Multimedia Integration Language (SMIL)
- Uniform Office Format Presentation (UOP)
- WordPerfect Presentations (SHW)

### ROM

- Atari 7800 ROM (A78)
- Commodore 64 Cartridge (CRT)
- Game Boy Advance ROM (GBA)
- Game Boy Color ROM (GBC)
- Game Boy ROM (GB)
- Game Gear ROM (GG)
- Mega Drive ROM (MD)
- NEOGEO Pocket Color ROM (NGPC)
- NEOGEO Pocket ROM (NGP)
- Nintendo 64 ROM (N64)
- Nintendo DS ROM (NDS)
- Nintendo Entertainment System ROM (NES)
- Nintendo Switch ROM (XCI)
- Sega Master System ROM (SMS)
- Super Nintendo Entertainment System ROM (SNES)

### Spreadsheet

- Apple Numbers (Numbers)
- Data Interchange Format (DIF)
- Gnumeric
- Lotus 1-2-3 Worksheet (WK1)
- Microsoft Excel Binary Workbook (XLSB)
- Microsoft Excel Spreadsheet (XLS)
- Microsoft Works 6 Spreadsheet (XLR)
- Microsoft Works Spreadsheet (WKS)
- Office Open XML Spreadsheet (XLSX)
- OpenDocument Spreadsheet (ODS)
- OpenDocument Spreadsheet Flat XML (FODS)
- OpenDocument Spreadsheet Template (OTS)
- OpenOffice.org XML Spreadsheet (SXC)
- OpenOffice.org XML Spreadsheet Template (STC)
- Quattro Pro Spreadsheet (QPW)
- StarCalc (SDC)
- Symbolic Link (SYLK)
- Uniform Office Format Spreadsheet (UOS)

### Subtitle

- LRC
- MPEG-4 Part 14 Subtitles (MP4)
- MacCaption Closed Caption (MCC)
- Matroska Subtitles (MKS)
- Scenarist Closed Caption (SCC)
- Sub Station Alpha (SSA)
- SubRip Text (SRT)
- Synchronized Accessible Media Interchange (SAMI)
- Timed Text Markup Language (TTML)
- Universal Subtitle Format (USF)
- Web Video Text Tracks (WebVTT)

### Video

- 3rd Generation Partnership Project (3GP)
- 3rd Generation Partnership Project 2 (3G2)
- 4X Movie (4XM)
- Actions Media Video (AMV)
- Advanced Video Coding (H.264)
- Apple QuickTime (MOV)
- Apple iTunes Video (M4V)
- Audio Video Interleave (AVI)
- Autodesk Animator (FLI)
- Autodesk Animator Pro (FLC)
- BDAV MPEG-2 Transport Stream (M2TS)
- Bink 2 (BK2)
- Bink Video (BIK)
- Digital Video (DV)
- Flash MP4 Protected Video (F4P)
- Flash MP4 Video (F4V)
- Flash Video (FLV)
- IVF
- MPEG-1/2 Video (MPG)
- MPEG-2 Transport Stream (TS)
- MPEG-4 Part 14 Video (MP4)
- MTV
- Material Exchange Format (MXF)
- Matroska 3D Video (MK3D)
- Matroska Video (MKV)
- Microsoft Digital Video Recording (DVR-MS)
- Moflex
- Motion JPEG 2000 (MJ2)
- NUT
- Nullsoft Video (NSV)
- NuppelVideo (NUV)
- Ogg Media (OGM)
- Ogg Theora (Theora)
- Phantom Cine (Cine)
- REDCODE RAW (R3D)
- RealVideo (RV)
- Silicon Graphics Movie
- Smacker Video (SMK)
- Sony Movie (MQV)
- Vector Quantized Animation (VQA)
- WebM
- Windows Media Video (WMV)
- Windows Recorded TV Show (WTV)

## Fixtures

The fixtures are complete and minimal files used for testing purposes, located in the `fixtures`
directory and organized by kind in subdirectories. Each one is named after its format, so that a
single test knows what to expect from all of them.

A [generator](scripts/generator) makes them from the specifications of their formats, and programs
that are independent of this crate can open almost all of them: [this page](fixtures/README.md)
lists the exceptions.

## License

This project is licensed under either of:

* [Apache License, Version 2.0](LICENSE-APACHE)
* [MIT license](LICENSE-MIT)
