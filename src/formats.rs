//! Declarative definitions of all supported file formats, listed in alphabetical order.
//!
//! Each entry specifies the format's full name, optional short name, media type, common file
//! extension, and [`Kind`](`crate::Kind`). These definitions are consumed by the [`formats!`] macro
//! to generate the [`FileFormat`] enum and its methods.
//!
//! # Rules
//!
//! The following rules govern every entry in this file. They ensure consistency, traceability, and
//! correctness as the database grows. Uniqueness is only guaranteed on the enum variant itself —
//! all other fields reflect the real world as-is, collisions included.
//!
//! ## Variant (`format`)
//!
//! PascalCase flattening of the full canonical English name. Acronyms are not uppercased
//! ([`AutocadDrawing`](`FileFormat::AutocadDrawing`), not `AutoCADDrawing`). Digits are glued to
//! the preceding word, and Roman numerals become digits
//! ([`Quake2Model`](`FileFormat::Quake2Model`), not `QuakeIiModel`). Brand names that start with a
//! digit use an English word instead
//! ([`ThirdGenerationPartnershipProject`](`FileFormat::ThirdGenerationPartnershipProject`), not
//! `3rdGeneration…`; [`EightBitSampledVoice`](`FileFormat::EightBitSampledVoice`), not
//! `8BitSampledVoice`). Brand-specific internal capitalization is flattened to standard
//! PascalCase ([`MicrosoftPowerpointPresentation`](`FileFormat::MicrosoftPowerpointPresentation`),
//! not `MicrosoftPowerPointPresentation`).
//!
//! ## Canonical name (`name`)
//!
//! The official name **exactly as the editor or specification writes it**, original casing
//! preserved. Sources, by priority:
//!
//! 1. The format's own specification (RFC, ISO document, etc.).
//! 2. The official website of the editor or project.
//! 3. The PRONOM or Library of Congress FDD entry.
//! 4. Dominant usage in the technical literature.
//!
//! A format that is known by the name of the organization behind it takes this name
//! ([`JointPhotographicExpertsGroup`](`FileFormat::JointPhotographicExpertsGroup`)).
//!
//! Only the end of the name may differ from the source:
//!
//! - Words such as "File Format" are left out
//!   ([`CompoundFileBinary`](`FileFormat::CompoundFileBinary`)), unless they are part of the name
//!   ([`RichTextFormat`](`FileFormat::RichTextFormat`)).
//! - A word is added to tell apart the forms of a format
//!   ([`DrawingInterchangeFormatAscii`](`FileFormat::DrawingInterchangeFormatAscii`),
//!   [`MusicxmlZip`](`FileFormat::MusicxmlZip`)), or to say what a file holds
//!   ([`GameBoyRom`](`FileFormat::GameBoyRom`), [`LuaScript`](`FileFormat::LuaScript`)).
//!
//! ## Abbreviation (`short_name`)
//!
//! The most widely recognized abbreviation for the format, with the casing that is dominant in
//! common usage. Generally uppercase when it is an acronym (`"JPEG"`, `"PNG"`, `"MKV"`), unless the
//! prevailing convention differs (`"zstd"`, `"Avro"`). Without an acronym, it is the extension in
//! uppercase (`"BLEND"`, `"VOX"`), or in lowercase when hardly anyone writes it otherwise (`"tar"`,
//! `"deb"`).
//!
//! **Uniqueness is not guaranteed.** Multiple formats may share the same short name. If a format
//! has no abbreviation distinct from its name, the field is omitted.
//!
//! ## Media type (`media_type`)
//!
//! Determined by the following priority:
//!
//! 1. **IANA-registered** — If a type exists in the
//!    [IANA registry](https://www.iana.org/assignments/media-types/), it must be used.
//! 2. **Declared** — Type given by the format's editor or specification, and widely adopted (e.g.
//!    `application/vnd.android.package-archive`, `application/feed+json`).
//! 3. **De facto** — Unregistered type used convergently by at least two of: libmagic/file, Apache
//!    Tika, freedesktop shared-mime-info, or major browsers (e.g. `image/x-xcf`, `video/webm`).
//! 4. **Isolated** — Type that only one of them uses, when it suits the format (e.g.
//!    `application/x-alz`).
//! 5. **Constructed** — If no type exists, one is constructed following the pattern
//!    `{type}/x-{name}`, consistent with existing conventions.
//!
//! The type of the format itself is preferred to the one of its family (`image/x-nikon-nef`, not
//! `image/tiff`), unless it is an alias of a registered type (`audio/mp4`, not `audio/x-m4a`).
//! Never construct a type without the `x-` prefix.
//!
//! **Uniqueness is not guaranteed.** Multiple formats may share the same media type.
//!
//! ## Extension (`extension`)
//!
//! The most common extension in practice, in lowercase. Exceptions: when casing is part of the
//! format's identity at the OS level (e.g. `.Z` for UNIX compress, `.AppImage`).
//!
//! When several are as common, the one of the specification is preferred (e.g. `.jpf` for JPEG 2000
//! Part 2). When the files usually have none, the most common among the others is used (e.g.
//! `.dylib` for Mach-O).
//!
//! **Uniqueness is not guaranteed.** Multiple formats may share the same extension.
//!
//! ## Category (`kind`)
//!
//! The [`Kind`](`crate::Kind`) represents the **primary function** of the format, not its technical
//! implementation.
//!
//! One [`Kind`](`crate::Kind`) per variant. When ambiguous, the dominant usage decides. An SVG is
//! [`Image`](crate::Kind::Image) (not [`Document`](crate::Kind::Document)), a PDF is
//! [`Document`](crate::Kind::Document) (not [`Image`](crate::Kind::Image)), an EPUB is
//! [`Ebook`](crate::Kind::Ebook) (not [`Archive`](crate::Kind::Archive) even though it is a
//! [`Zip`](`FileFormat::Zip`)).

formats! {
    format = Abiword
    name = "AbiWord"
    short_name = "ABW"
    media_type = "application/x-abiword"
    extension = "abw"
    kind = Document

    format = AbiwordTemplate
    name = "AbiWord Template"
    short_name = "AWT"
    media_type = "application/x-abiword-template"
    extension = "awt"
    kind = Document

    format = Ac3d
    name = "AC3D"
    media_type = "model/x-ac3d"
    extension = "ac"
    kind = Model

    format = Ace
    name = "ACE"
    media_type = "application/x-ace-compressed"
    extension = "ace"
    kind = Archive

    format = ActionsMediaVideo
    name = "Actions Media Video"
    short_name = "AMV"
    media_type = "video/x-amv"
    extension = "amv"
    kind = Video

    format = Activemime
    name = "ActiveMime"
    short_name = "MSO"
    media_type = "application/x-mso"
    extension = "mso"
    kind = Other

    format = AdaptiveMultiRate
    name = "Adaptive Multi-Rate"
    short_name = "AMR"
    media_type = "audio/amr"
    extension = "amr"
    kind = Audio

    format = AdaptiveScalableTextureCompression
    name = "Adaptive Scalable Texture Compression"
    short_name = "ASTC"
    media_type = "image/astc"
    extension = "astc"
    kind = Image

    format = AdditiveManufacturingFileFormat
    name = "Additive Manufacturing File Format"
    short_name = "AMF"
    media_type = "application/x-amf"
    extension = "amf"
    kind = Model

    format = AdobeFontMetrics
    name = "Adobe Font Metrics"
    short_name = "AFM"
    media_type = "application/x-font-afm"
    extension = "afm"
    kind = Font

    format = AdobeIllustratorArtwork
    name = "Adobe Illustrator Artwork"
    short_name = "AI"
    media_type = "application/vnd.adobe.illustrator"
    extension = "ai"
    kind = Image

    format = AdobeIndesignDocument
    name = "Adobe InDesign Document"
    short_name = "INDD"
    media_type = "application/x-indesign"
    extension = "indd"
    kind = Document

    format = AdobeIntegratedRuntime
    name = "Adobe Integrated Runtime"
    short_name = "AIR"
    media_type = "application/vnd.adobe.air-application-installer-package+zip"
    extension = "air"
    kind = Package

    format = AdobePhotoshopDocument
    name = "Adobe Photoshop Document"
    short_name = "PSD"
    media_type = "image/vnd.adobe.photoshop"
    extension = "psd"
    kind = Image

    format = AdvancedAudioCoding
    name = "Advanced Audio Coding"
    short_name = "AAC"
    media_type = "audio/aac"
    extension = "aac"
    kind = Audio

    format = AdvancedModuleFormat
    name = "Advanced Module Format"
    short_name = "AMF"
    media_type = "audio/x-amf"
    extension = "amf"
    kind = Audio

    format = AdvancedStreamRedirector
    name = "Advanced Stream Redirector"
    short_name = "ASX"
    media_type = "application/x-ms-asx"
    extension = "asx"
    kind = Playlist

    format = AdvancedSystemsFormat
    name = "Advanced Systems Format"
    short_name = "ASF"
    media_type = "application/vnd.ms-asf"
    extension = "asf"
    kind = Other

    format = Age
    name = "age"
    media_type = "application/vnd.age"
    extension = "age"
    kind = Other

    format = Alz
    name = "ALZ"
    media_type = "application/x-alz"
    extension = "alz"
    kind = Archive

    format = AmiPro
    name = "Ami Pro"
    short_name = "SAM"
    media_type = "application/x-amipro"
    extension = "sam"
    kind = Document

    format = AmigaDiskFile
    name = "Amiga Disk File"
    short_name = "ADF"
    media_type = "application/x-amiga-disk-format"
    extension = "adf"
    kind = Disk

    format = AndroidAppBundle
    name = "Android App Bundle"
    short_name = "AAB"
    media_type = "application/vnd.android.app-bundle"
    extension = "aab"
    kind = Package

    format = AndroidBinaryXml
    name = "Android Binary XML"
    short_name = "AXML"
    media_type = "application/vnd.android.axml"
    extension = "xml"
    kind = Other

    format = AndroidPackage
    name = "Android Package"
    short_name = "APK"
    media_type = "application/vnd.android.package-archive"
    extension = "apk"
    kind = Package

    format = AndroidResourceTable
    name = "Android Resource Table"
    short_name = "ARSC"
    media_type = "application/x-arsc"
    extension = "arsc"
    kind = Other

    format = AnimatedPortableNetworkGraphics
    name = "Animated Portable Network Graphics"
    short_name = "APNG"
    media_type = "image/apng"
    extension = "apng"
    kind = Image

    format = ApacheArrowIpcFile
    name = "Apache Arrow IPC File"
    short_name = "Arrow"
    media_type = "application/vnd.apache.arrow.file"
    extension = "arrow"
    kind = Database

    format = ApacheAvro
    name = "Apache Avro"
    short_name = "Avro"
    media_type = "application/vnd.apache.avro"
    extension = "avro"
    kind = Database

    format = ApacheOrc
    name = "Apache ORC"
    short_name = "ORC"
    media_type = "application/x-orc"
    extension = "orc"
    kind = Database

    format = ApacheParquet
    name = "Apache Parquet"
    short_name = "Parquet"
    media_type = "application/vnd.apache.parquet"
    extension = "parquet"
    kind = Database

    format = Appimage
    name = "AppImage"
    media_type = "application/vnd.appimage"
    extension = "AppImage"
    kind = Package

    format = AppleDiskImage
    name = "Apple Disk Image"
    short_name = "DMG"
    media_type = "application/x-apple-diskimage"
    extension = "dmg"
    kind = Disk

    format = AppleIbooks
    name = "Apple iBooks"
    short_name = "iBooks"
    media_type = "application/x-ibooks+zip"
    extension = "ibooks"
    kind = Ebook

    format = AppleIconImage
    name = "Apple Icon Image"
    short_name = "icns"
    media_type = "image/x-icns"
    extension = "icns"
    kind = Image

    format = AppleItunesAudio
    name = "Apple iTunes Audio"
    short_name = "M4A"
    media_type = "audio/mp4"
    extension = "m4a"
    kind = Audio

    format = AppleItunesAudiobook
    name = "Apple iTunes Audiobook"
    short_name = "M4B"
    media_type = "audio/mp4"
    extension = "m4b"
    kind = Audio

    format = AppleItunesProtectedAudio
    name = "Apple iTunes Protected Audio"
    short_name = "M4P"
    media_type = "audio/mp4"
    extension = "m4p"
    kind = Audio

    format = AppleItunesVideo
    name = "Apple iTunes Video"
    short_name = "M4V"
    media_type = "video/mp4"
    extension = "m4v"
    kind = Video

    format = AppleKeynote
    name = "Apple Keynote"
    short_name = "Keynote"
    media_type = "application/vnd.apple.keynote"
    extension = "key"
    kind = Presentation

    format = AppleNumbers
    name = "Apple Numbers"
    short_name = "Numbers"
    media_type = "application/vnd.apple.numbers"
    extension = "numbers"
    kind = Spreadsheet

    format = ApplePages
    name = "Apple Pages"
    short_name = "Pages"
    media_type = "application/vnd.apple.pages"
    extension = "pages"
    kind = Document

    format = AppleQuicktime
    name = "Apple QuickTime"
    short_name = "MOV"
    media_type = "video/quicktime"
    extension = "mov"
    kind = Video

    format = Appledouble
    name = "AppleDouble"
    media_type = "application/applefile"
    extension = "adf"
    kind = Metadata

    format = Applesingle
    name = "AppleSingle"
    media_type = "application/applefile"
    extension = "as"
    kind = Other

    format = Appleworks
    name = "AppleWorks"
    short_name = "CWK"
    media_type = "application/x-appleworks"
    extension = "cwk"
    kind = Document

    format = Ar
    name = "ar"
    media_type = "application/x-archive"
    extension = "a"
    kind = Archive

    format = ArbitraryBinaryData
    name = "Arbitrary Binary Data"
    short_name = "BIN"
    media_type = "application/octet-stream"
    extension = "bin"
    kind = Other

    format = ArchivedByRobertJung
    name = "Archived by Robert Jung"
    short_name = "ARJ"
    media_type = "application/x-arj"
    extension = "arj"
    kind = Archive

    format = ArcinfoInterchangeFile
    name = "ArcInfo Interchange File"
    short_name = "E00"
    media_type = "application/x-e00"
    extension = "e00"
    kind = Geospatial

    format = AsciiSceneExport
    name = "ASCII Scene Export"
    short_name = "ASE"
    media_type = "model/x-ase"
    extension = "ase"
    kind = Model

    format = AsylumMusicFormat
    name = "ASYLUM Music Format"
    short_name = "AMF"
    media_type = "audio/x-amf"
    extension = "amf"
    kind = Audio

    format = Atari7800Rom
    name = "Atari 7800 ROM"
    short_name = "A78"
    media_type = "application/x-atari-7800-rom"
    extension = "a78"
    kind = Rom

    format = Atom
    name = "Atom"
    media_type = "application/atom+xml"
    extension = "atom"
    kind = Other

    format = Au
    name = "AU"
    media_type = "audio/basic"
    extension = "au"
    kind = Audio

    format = AudibleAudio
    name = "Audible Audio"
    short_name = "AA"
    media_type = "audio/x-pn-audibleaudio"
    extension = "aa"
    kind = Audio

    format = AudioCodec3
    name = "Audio Codec 3"
    short_name = "AC-3"
    media_type = "audio/ac3"
    extension = "ac3"
    kind = Audio

    format = AudioCodec4
    name = "Audio Codec 4"
    short_name = "AC-4"
    media_type = "audio/ac4"
    extension = "ac4"
    kind = Audio

    format = AudioInterchangeFileFormat
    name = "Audio Interchange File Format"
    short_name = "AIFF"
    media_type = "audio/x-aiff"
    extension = "aiff"
    kind = Audio

    format = AudioVideoInterleave
    name = "Audio Video Interleave"
    short_name = "AVI"
    media_type = "video/x-msvideo"
    extension = "avi"
    kind = Video

    format = AudioVisualResearch
    name = "Audio Visual Research"
    short_name = "AVR"
    media_type = "audio/x-avr"
    extension = "avr"
    kind = Audio

    format = AutocadDrawing
    name = "AutoCAD Drawing"
    short_name = "DWG"
    media_type = "image/vnd.dwg"
    extension = "dwg"
    kind = Model

    format = Autodesk123d
    name = "Autodesk 123D"
    short_name = "123DX"
    media_type = "model/x-123dx"
    extension = "123dx"
    kind = Model

    format = AutodeskAlias
    name = "Autodesk Alias"
    short_name = "WIRE"
    media_type = "model/x-wire"
    extension = "wire"
    kind = Model

    format = AutodeskAnimator
    name = "Autodesk Animator"
    short_name = "FLI"
    media_type = "video/x-fli"
    extension = "fli"
    kind = Video

    format = AutodeskAnimatorPro
    name = "Autodesk Animator Pro"
    short_name = "FLC"
    media_type = "video/x-flc"
    extension = "flc"
    kind = Video

    format = AutodeskInventorAssembly
    name = "Autodesk Inventor Assembly"
    short_name = "IAM"
    media_type = "model/x-autodesk-iam"
    extension = "iam"
    kind = Model

    format = AutodeskInventorDrawing
    name = "Autodesk Inventor Drawing"
    short_name = "IDW"
    media_type = "model/x-autodesk-idw"
    extension = "idw"
    kind = Model

    format = AutodeskInventorPart
    name = "Autodesk Inventor Part"
    short_name = "IPT"
    media_type = "model/x-autodesk-ipt"
    extension = "ipt"
    kind = Model

    format = AutodeskInventorPresentation
    name = "Autodesk Inventor Presentation"
    short_name = "IPN"
    media_type = "model/x-autodesk-ipn"
    extension = "ipn"
    kind = Model

    format = Av1ImageFileFormat
    name = "AV1 Image File Format"
    short_name = "AVIF"
    media_type = "image/avif"
    extension = "avif"
    kind = Image

    format = Av1ImageFileFormatSequence
    name = "AV1 Image File Format Sequence"
    short_name = "AVIFS"
    media_type = "image/avif"
    extension = "avif"
    kind = Image

    format = BasisUniversal
    name = "Basis Universal"
    short_name = "Basis"
    media_type = "image/x-basis"
    extension = "basis"
    kind = Image

    format = BathymetricAttributedGrid
    name = "Bathymetric Attributed Grid"
    short_name = "BAG"
    media_type = "application/x-bag"
    extension = "bag"
    kind = Geospatial

    format = BdavMpeg2TransportStream
    name = "BDAV MPEG-2 Transport Stream"
    short_name = "M2TS"
    media_type = "video/mp2t"
    extension = "m2ts"
    kind = Video

    format = BetterPortableGraphics
    name = "Better Portable Graphics"
    short_name = "BPG"
    media_type = "image/bpg"
    extension = "bpg"
    kind = Image

    format = BinaryCafeStream
    name = "Binary Cafe Stream"
    short_name = "BFSTM"
    media_type = "audio/x-bfstm"
    extension = "bfstm"
    kind = Audio

    format = BinaryCtrStream
    name = "Binary CTR Stream"
    short_name = "BCSTM"
    media_type = "audio/x-bcstm"
    extension = "bcstm"
    kind = Audio

    format = BinaryRevolutionStream
    name = "Binary Revolution Stream"
    short_name = "BRSTM"
    media_type = "audio/x-brstm"
    extension = "brstm"
    kind = Audio

    format = Binhex
    name = "BinHex"
    short_name = "HQX"
    media_type = "application/mac-binhex40"
    extension = "hqx"
    kind = Archive

    format = Bink2
    name = "Bink 2"
    short_name = "BK2"
    media_type = "video/vnd.radgamettools.bink"
    extension = "bk2"
    kind = Video

    format = BinkVideo
    name = "Bink Video"
    short_name = "BIK"
    media_type = "video/vnd.radgamettools.bink"
    extension = "bik"
    kind = Video

    format = BiovisionHierarchy
    name = "Biovision Hierarchy"
    short_name = "BVH"
    media_type = "model/x-bvh"
    extension = "bvh"
    kind = Model

    format = Bittorrent
    name = "BitTorrent"
    short_name = "torrent"
    media_type = "application/x-bittorrent"
    extension = "torrent"
    kind = Metadata

    format = Blender
    name = "Blender"
    short_name = "BLEND"
    media_type = "application/x-blender"
    extension = "blend"
    kind = Model

    format = Blitz3d
    name = "Blitz3D"
    short_name = "B3D"
    media_type = "model/x-b3d"
    extension = "b3d"
    kind = Model

    format = BlizzardPicture
    name = "Blizzard Picture"
    short_name = "BLP"
    media_type = "image/x-blp"
    extension = "blp"
    kind = Image

    format = BmfontAscii
    name = "BMFont ASCII"
    short_name = "FNT"
    media_type = "application/x-angelcode-bmfont"
    extension = "fnt"
    kind = Font

    format = BmfontBinary
    name = "BMFont Binary"
    short_name = "FNT"
    media_type = "application/x-angelcode-bmfont"
    extension = "fnt"
    kind = Font

    format = BroadBandEbook
    name = "Broad Band eBook"
    short_name = "BBeB"
    media_type = "application/x-sony-bbeb"
    extension = "lrf"
    kind = Ebook

    format = BsbNauticalChart
    name = "BSB Nautical Chart"
    short_name = "KAP"
    media_type = "application/x-bsb"
    extension = "kap"
    kind = Geospatial

    format = Bzip
    name = "bzip"
    short_name = "BZ"
    media_type = "application/x-bzip"
    extension = "bz"
    kind = Compressed

    format = Bzip2
    name = "bzip2"
    short_name = "BZ2"
    media_type = "application/x-bzip2"
    extension = "bz2"
    kind = Compressed

    format = Bzip3
    name = "BZip3"
    short_name = "BZ3"
    media_type = "application/vnd.bzip3"
    extension = "bz3"
    kind = Compressed

    format = Cabinet
    name = "Cabinet"
    short_name = "CAB"
    media_type = "application/vnd.ms-cab-compressed"
    extension = "cab"
    kind = Archive

    format = CaligariTruespace
    name = "Caligari trueSpace"
    short_name = "COB"
    media_type = "model/x-cob"
    extension = "cob"
    kind = Model

    format = CanonRaw
    name = "Canon RAW"
    short_name = "CRW"
    media_type = "image/x-canon-crw"
    extension = "crw"
    kind = Image

    format = CanonRaw2
    name = "Canon RAW 2"
    short_name = "CR2"
    media_type = "image/x-canon-cr2"
    extension = "cr2"
    kind = Image

    format = CanonRaw3
    name = "Canon RAW 3"
    short_name = "CR3"
    media_type = "image/x-canon-cr3"
    extension = "cr3"
    kind = Image

    format = CdAudio
    name = "CD Audio"
    short_name = "CDA"
    media_type = "application/x-cdf"
    extension = "cda"
    kind = Metadata

    format = Cinema4d
    name = "Cinema 4D"
    short_name = "C4D"
    media_type = "model/x-c4d"
    extension = "c4d"
    kind = Model

    format = Cineon
    name = "Cineon"
    short_name = "CIN"
    media_type = "image/x-cineon"
    extension = "cin"
    kind = Image

    format = CircuitDiagramDocument
    name = "Circuit Diagram Document"
    short_name = "CDDX"
    media_type = "application/vnd.circuitdiagram.document.main+xml"
    extension = "cddx"
    kind = Diagram

    format = ClojureScript
    name = "Clojure Script"
    media_type = "text/x-clojure"
    extension = "clj"
    kind = Other

    format = CollaborativeDesignActivity
    name = "Collaborative Design Activity"
    short_name = "COLLADA"
    media_type = "model/vnd.collada+xml"
    extension = "dae"
    kind = Model

    format = Commodore64Cartridge
    name = "Commodore 64 Cartridge"
    short_name = "CRT"
    media_type = "application/x-commodore-crt"
    extension = "crt"
    kind = Rom

    format = Commodore64Program
    name = "Commodore 64 Program"
    short_name = "PRG"
    media_type = "application/x-commodore-exec"
    extension = "prg"
    kind = Executable

    format = CommonDataFormat
    name = "Common Data Format"
    short_name = "CDF"
    media_type = "application/x-cdf"
    extension = "cdf"
    kind = Other

    format = CommonObjectFileFormat
    name = "Common Object File Format"
    short_name = "COFF"
    media_type = "application/x-coff"
    extension = "obj"
    kind = Executable

    format = CompoundFileBinary
    name = "Compound File Binary"
    short_name = "CFB"
    media_type = "application/x-cfb"
    extension = "cfb"
    kind = Other

    format = ComputerGraphicsMetafile
    name = "Computer Graphics Metafile"
    short_name = "CGM"
    media_type = "image/cgm"
    extension = "cgm"
    kind = Image

    format = CoreAudioFormat
    name = "Core Audio Format"
    short_name = "CAF"
    media_type = "audio/x-caf"
    extension = "caf"
    kind = Audio

    format = CorelPresentations
    name = "Corel Presentations"
    short_name = "SHW"
    media_type = "application/x-corelpresentations"
    extension = "shw"
    kind = Presentation

    format = CorelPresentations7
    name = "Corel Presentations 7"
    short_name = "SHW"
    media_type = "application/x-corelpresentations"
    extension = "shw"
    kind = Presentation

    format = CoreldrawDrawing
    name = "CorelDRAW Drawing"
    short_name = "CDR"
    media_type = "application/vnd.corel-draw"
    extension = "cdr"
    kind = Image

    format = Cpio
    name = "cpio"
    media_type = "application/x-cpio"
    extension = "cpio"
    kind = Archive

    format = CreativeVoice
    name = "Creative Voice"
    short_name = "VOC"
    media_type = "audio/x-voc"
    extension = "voc"
    kind = Audio

    format = DalvikExecutable
    name = "Dalvik Executable"
    short_name = "DEX"
    media_type = "application/x-dex"
    extension = "dex"
    kind = Executable

    format = DataForkSuitcase
    name = "Data Fork Suitcase"
    short_name = "DFONT"
    media_type = "application/x-dfont"
    extension = "dfont"
    kind = Font

    format = DataInterchangeFormat
    name = "Data Interchange Format"
    short_name = "DIF"
    media_type = "application/x-dif"
    extension = "dif"
    kind = Spreadsheet

    format = Dbase
    name = "dBASE"
    short_name = "DBF"
    media_type = "application/vnd.dbf"
    extension = "dbf"
    kind = Database

    format = Dcx
    name = "DCX"
    media_type = "image/x-dcx"
    extension = "dcx"
    kind = Image

    format = DebianPackage
    name = "Debian Package"
    short_name = "deb"
    media_type = "application/vnd.debian.binary-package"
    extension = "deb"
    kind = Package

    format = DerCertificate
    name = "DER Certificate"
    short_name = "DER"
    media_type = "application/pkix-cert"
    extension = "der"
    kind = Other

    format = DesignWebFormat
    name = "Design Web Format"
    short_name = "DWF"
    media_type = "model/vnd.dwf"
    extension = "dwf"
    kind = Model

    format = DesignWebFormatXps
    name = "Design Web Format XPS"
    short_name = "DWFx"
    media_type = "model/vnd.dwfx+xps"
    extension = "dwfx"
    kind = Model

    format = DigiboosterProModule
    name = "DigiBooster Pro Module"
    short_name = "DBM"
    media_type = "audio/x-dbm"
    extension = "dbm"
    kind = Audio

    format = DigitalImagingAndCommunicationsInMedicine
    name = "Digital Imaging and Communications in Medicine"
    short_name = "DICOM"
    media_type = "application/dicom"
    extension = "dcm"
    kind = Image

    format = DigitalNegative
    name = "Digital Negative"
    short_name = "DNG"
    media_type = "image/x-adobe-dng"
    extension = "dng"
    kind = Image

    format = DigitalPictureExchange
    name = "Digital Picture Exchange"
    short_name = "DPX"
    media_type = "image/dpx"
    extension = "dpx"
    kind = Image

    format = DigitalSpeechStandard
    name = "Digital Speech Standard"
    short_name = "DSS"
    media_type = "audio/x-dss"
    extension = "dss"
    kind = Audio

    format = DigitalSpeechStandardPro
    name = "Digital Speech Standard Pro"
    short_name = "DS2"
    media_type = "audio/x-ds2"
    extension = "ds2"
    kind = Audio

    format = DigitalTrackerModule
    name = "Digital Tracker Module"
    short_name = "DTM"
    media_type = "audio/x-dtm"
    extension = "dtm"
    kind = Audio

    format = DigitalVideo
    name = "Digital Video"
    short_name = "DV"
    media_type = "video/dv"
    extension = "dv"
    kind = Video

    format = DigitrakkerModule
    name = "Digitrakker Module"
    short_name = "MDL"
    media_type = "audio/x-mdl"
    extension = "mdl"
    kind = Audio

    format = Djvu
    name = "DjVu"
    media_type = "image/vnd.djvu"
    extension = "djvu"
    kind = Document

    format = DrawIo
    name = "draw.io"
    media_type = "application/vnd.jgraph.mxfile"
    extension = "drawio"
    kind = Diagram

    format = DrawingInterchangeFormatAscii
    name = "Drawing Interchange Format ASCII"
    short_name = "DXF"
    media_type = "image/vnd.dxf"
    extension = "dxf"
    kind = Model

    format = DrawingInterchangeFormatBinary
    name = "Drawing Interchange Format Binary"
    short_name = "DXF"
    media_type = "image/vnd.dxf"
    extension = "dxf"
    kind = Model

    format = DtsCoherentAcoustics
    name = "DTS Coherent Acoustics"
    short_name = "DTS"
    media_type = "audio/vnd.dts"
    extension = "dts"
    kind = Audio

    format = DtsHd
    name = "DTS-HD"
    media_type = "audio/vnd.dts.hd"
    extension = "dtshd"
    kind = Audio

    format = Duckdb
    name = "DuckDB"
    media_type = "application/x-duckdb"
    extension = "duckdb"
    kind = Database

    format = DynamicLinkLibrary
    name = "Dynamic-Link Library"
    short_name = "DLL"
    media_type = "application/vnd.microsoft.portable-executable"
    extension = "dll"
    kind = Executable

    format = E57
    name = "E57"
    media_type = "model/e57"
    extension = "e57"
    kind = Model

    format = EightBitSampledVoice
    name = "8-Bit Sampled Voice"
    short_name = "8SVX"
    media_type = "audio/x-8svx"
    extension = "8svx"
    kind = Audio

    format = ElectronicPublication
    name = "Electronic Publication"
    short_name = "EPUB"
    media_type = "application/epub+zip"
    extension = "epub"
    kind = Ebook

    format = EmbeddedOpentype
    name = "Embedded OpenType"
    short_name = "EOT"
    media_type = "application/vnd.ms-fontobject"
    extension = "eot"
    kind = Font

    format = Empty
    name = "Empty"
    media_type = "application/x-empty"
    extension = "empty"
    kind = Other

    format = EncapsulatedPostscript
    name = "Encapsulated PostScript"
    short_name = "EPS"
    media_type = "image/x-eps"
    extension = "eps"
    kind = Image

    format = EnhancedMetafile
    name = "Enhanced Metafile"
    short_name = "EMF"
    media_type = "image/emf"
    extension = "emf"
    kind = Image

    format = EnterpriseApplicationArchive
    name = "Enterprise Application Archive"
    short_name = "EAR"
    media_type = "application/java-archive"
    extension = "ear"
    kind = Package

    format = ExecutableAndLinkingFormat
    name = "Executable and Linking Format"
    short_name = "ELF"
    media_type = "application/x-executable"
    extension = "elf"
    kind = Executable

    format = Extensible3d
    name = "Extensible 3D"
    short_name = "X3D"
    media_type = "model/x3d+xml"
    extension = "x3d"
    kind = Model

    format = ExtensibleArchive
    name = "eXtensible ARchive"
    short_name = "XAR"
    media_type = "application/x-xar"
    extension = "xar"
    kind = Archive

    format = ExtensibleBinaryMetaLanguage
    name = "Extensible Binary Meta Language"
    short_name = "EBML"
    media_type = "application/x-ebml"
    extension = "ebml"
    kind = Other

    format = ExtensibleImageSerializationFormat
    name = "Extensible Image Serialization Format"
    short_name = "XISF"
    media_type = "image/x-xisf"
    extension = "xisf"
    kind = Image

    format = ExtensibleMarkupLanguage
    name = "Extensible Markup Language"
    short_name = "XML"
    media_type = "text/xml"
    extension = "xml"
    kind = Other

    format = FarandoleComposerModule
    name = "Farandole Composer Module"
    short_name = "FAR"
    media_type = "audio/x-far"
    extension = "far"
    kind = Audio

    format = Farbfeld
    name = "farbfeld"
    short_name = "FF"
    media_type = "image/x-farbfeld"
    extension = "ff"
    kind = Image

    format = Fasttracker2ExtendedModule
    name = "FastTracker 2 Extended Module"
    short_name = "XM"
    media_type = "audio/x-xm"
    extension = "xm"
    kind = Audio

    format = Fictionbook
    name = "FictionBook"
    short_name = "FB2"
    media_type = "application/x-fictionbook+xml"
    extension = "fb2"
    kind = Ebook

    format = FictionbookZip
    name = "FictionBook ZIP"
    short_name = "FBZ"
    media_type = "application/x-zip-compressed-fb2"
    extension = "fbz"
    kind = Ebook

    format = Figfont
    name = "FIGfont"
    short_name = "FLF"
    media_type = "application/x-figlet"
    extension = "flf"
    kind = Font

    format = FigmaDesign
    name = "Figma Design"
    short_name = "FIG"
    media_type = "image/x-figma"
    extension = "fig"
    kind = Image

    format = Filmbox
    name = "Filmbox"
    short_name = "FBX"
    media_type = "application/vnd.autodesk.fbx"
    extension = "fbx"
    kind = Model

    format = FlashCs5Document
    name = "Flash CS5 Document"
    short_name = "FLA"
    media_type = "application/vnd.adobe.fla"
    extension = "fla"
    kind = Other

    format = FlashDocument
    name = "Flash Document"
    short_name = "FLA"
    media_type = "application/vnd.adobe.fla"
    extension = "fla"
    kind = Other

    format = FlashMp4Audio
    name = "Flash MP4 Audio"
    short_name = "F4A"
    media_type = "audio/mp4"
    extension = "f4a"
    kind = Audio

    format = FlashMp4Audiobook
    name = "Flash MP4 Audiobook"
    short_name = "F4B"
    media_type = "audio/mp4"
    extension = "f4b"
    kind = Audio

    format = FlashMp4ProtectedVideo
    name = "Flash MP4 Protected Video"
    short_name = "F4P"
    media_type = "video/mp4"
    extension = "f4p"
    kind = Video

    format = FlashMp4Video
    name = "Flash MP4 Video"
    short_name = "F4V"
    media_type = "video/mp4"
    extension = "f4v"
    kind = Video

    format = FlashVideo
    name = "Flash Video"
    short_name = "FLV"
    media_type = "video/x-flv"
    extension = "flv"
    kind = Video

    format = Flashpix
    name = "FlashPix"
    short_name = "FPX"
    media_type = "image/vnd.fpx"
    extension = "fpx"
    kind = Image

    format = Flatgeobuf
    name = "FlatGeobuf"
    short_name = "FGB"
    media_type = "application/vnd.fgb"
    extension = "fgb"
    kind = Geospatial

    format = FlexibleAndInteroperableDataTransfer
    name = "Flexible and Interoperable Data Transfer"
    short_name = "FIT"
    media_type = "application/vnd.ant.fit"
    extension = "fit"
    kind = Geospatial

    format = FlexibleFileFormat
    name = "Flexible File Format"
    short_name = "3F"
    media_type = "image/x-hasselblad-fff"
    extension = "fff"
    kind = Image

    format = FlexibleImageTransportSystem
    name = "Flexible Image Transport System"
    short_name = "FITS"
    media_type = "application/fits"
    extension = "fits"
    kind = Image

    format = FourXMovie
    name = "4X Movie"
    short_name = "4XM"
    media_type = "video/x-4xmv"
    extension = "4xm"
    kind = Video

    format = FreeLosslessAudioCodec
    name = "Free Lossless Audio Codec"
    short_name = "FLAC"
    media_type = "audio/flac"
    extension = "flac"
    kind = Audio

    format = FreeLosslessImageFormat
    name = "Free Lossless Image Format"
    short_name = "FLIF"
    media_type = "image/flif"
    extension = "flif"
    kind = Image

    format = FujifilmRaw
    name = "Fujifilm RAW"
    short_name = "RAF"
    media_type = "image/x-fuji-raf"
    extension = "raf"
    kind = Image

    format = Fusion360
    name = "Fusion 360"
    short_name = "F3D"
    media_type = "model/x-f3d"
    extension = "f3d"
    kind = Model

    format = GalaxyMusicSystemModule
    name = "Galaxy Music System Module"
    short_name = "J2B"
    media_type = "audio/x-j2b"
    extension = "j2b"
    kind = Audio

    format = GameBoyAdvanceRom
    name = "Game Boy Advance ROM"
    short_name = "GBA"
    media_type = "application/x-gba-rom"
    extension = "gba"
    kind = Rom

    format = GameBoyColorRom
    name = "Game Boy Color ROM"
    short_name = "GBC"
    media_type = "application/x-gameboy-color-rom"
    extension = "gbc"
    kind = Rom

    format = GameBoyRom
    name = "Game Boy ROM"
    short_name = "GB"
    media_type = "application/x-gameboy-rom"
    extension = "gb"
    kind = Rom

    format = GameGearRom
    name = "Game Gear ROM"
    short_name = "GG"
    media_type = "application/x-gamegear-rom"
    extension = "gg"
    kind = Rom

    format = GeneralDigitalMusic
    name = "General Digital Music"
    short_name = "GDM"
    media_type = "audio/x-gdm"
    extension = "gdm"
    kind = Audio

    format = GeographyMarkupLanguage
    name = "Geography Markup Language"
    short_name = "GML"
    media_type = "application/gml+xml"
    extension = "gml"
    kind = Geospatial

    format = Geojson
    name = "GeoJSON"
    media_type = "application/geo+json"
    extension = "geojson"
    kind = Geospatial

    format = Geopackage
    name = "GeoPackage"
    short_name = "GPKG"
    media_type = "application/geopackage+sqlite3"
    extension = "gpkg"
    kind = Geospatial

    format = GettextMachineObject
    name = "gettext Machine Object"
    short_name = "MO"
    media_type = "application/x-gettext-translation"
    extension = "mo"
    kind = Other

    format = GimpBrush
    name = "GIMP Brush"
    short_name = "GBR"
    media_type = "image/x-gimp-gbr"
    extension = "gbr"
    kind = Image

    format = GlTransmissionFormat
    name = "GL Transmission Format"
    short_name = "glTF"
    media_type = "model/gltf+json"
    extension = "gltf"
    kind = Model

    format = GlTransmissionFormatBinary
    name = "GL Transmission Format Binary"
    short_name = "GLB"
    media_type = "model/gltf-binary"
    extension = "glb"
    kind = Model

    format = GlyphBitmapDistributionFormat
    name = "Glyph Bitmap Distribution Format"
    short_name = "BDF"
    media_type = "application/x-font-bdf"
    extension = "bdf"
    kind = Font

    format = Glyphs
    name = "Glyphs"
    media_type = "font/x-glyphs"
    extension = "glyphs"
    kind = Font

    format = Gnumeric
    name = "Gnumeric"
    media_type = "application/x-gnumeric"
    extension = "gnumeric"
    kind = Spreadsheet

    format = GoogleChromeExtension
    name = "Google Chrome Extension"
    short_name = "CRX"
    media_type = "application/x-chrome-extension"
    extension = "crx"
    kind = Package

    format = GoogleDraco
    name = "Google Draco"
    short_name = "Draco"
    media_type = "model/x-draco"
    extension = "drc"
    kind = Model

    format = GpsExchangeFormat
    name = "GPS Exchange Format"
    short_name = "GPX"
    media_type = "application/gpx+xml"
    extension = "gpx"
    kind = Geospatial

    format = GraphicsInterchangeFormat
    name = "Graphics Interchange Format"
    short_name = "GIF"
    media_type = "image/gif"
    extension = "gif"
    kind = Image

    format = Grib
    name = "GRIB"
    media_type = "application/grib"
    extension = "grib"
    kind = Geospatial

    format = Gzip
    name = "gzip"
    short_name = "GZ"
    media_type = "application/gzip"
    extension = "gz"
    kind = Compressed

    format = HalfLifeModel
    name = "Half-Life Model"
    short_name = "MDL"
    media_type = "model/x-half-life-mdl"
    extension = "mdl"
    kind = Model

    format = HangulWordProcessor
    name = "Hangul Word Processor"
    short_name = "HWP"
    media_type = "application/x-hwp"
    extension = "hwp"
    kind = Document

    format = Hasselblad3fRaw
    name = "Hasselblad 3F RAW"
    short_name = "3FR"
    media_type = "image/x-hasselblad-3fr"
    extension = "3fr"
    kind = Image

    format = HermesBytecode
    name = "Hermes Bytecode"
    short_name = "HBC"
    media_type = "application/x-hermes-bytecode"
    extension = "hbc"
    kind = Executable

    format = HierarchicalDataFormat4
    name = "Hierarchical Data Format 4"
    short_name = "HDF4"
    media_type = "application/vnd.hdfgroup.hdf4"
    extension = "hdf"
    kind = Other

    format = HierarchicalDataFormat5
    name = "Hierarchical Data Format 5"
    short_name = "HDF5"
    media_type = "application/vnd.hdfgroup.hdf5"
    extension = "h5"
    kind = Other

    format = HighEfficiencyImageCoding
    name = "High Efficiency Image Coding"
    short_name = "HEIC"
    media_type = "image/heic"
    extension = "heic"
    kind = Image

    format = HighEfficiencyImageCodingSequence
    name = "High Efficiency Image Coding Sequence"
    short_name = "HEICS"
    media_type = "image/heic-sequence"
    extension = "heics"
    kind = Image

    format = HighEfficiencyImageFileFormat
    name = "High Efficiency Image File Format"
    short_name = "HEIF"
    media_type = "image/heif"
    extension = "heif"
    kind = Image

    format = HighEfficiencyImageFileFormatSequence
    name = "High Efficiency Image File Format Sequence"
    short_name = "HEIFS"
    media_type = "image/heif-sequence"
    extension = "heifs"
    kind = Image

    format = HypertextMarkupLanguage
    name = "HyperText Markup Language"
    short_name = "HTML"
    media_type = "text/html"
    extension = "html"
    kind = Other

    format = Icalendar
    name = "iCalendar"
    short_name = "ICS"
    media_type = "text/calendar"
    extension = "ics"
    kind = Other

    format = IccProfile
    name = "ICC Profile"
    short_name = "ICC"
    media_type = "application/vnd.iccprofile"
    extension = "icc"
    kind = Other

    format = Id3v2
    name = "ID3v2"
    short_name = "ID3"
    media_type = "application/x-id3v2"
    extension = "mp3"
    kind = Metadata

    format = ImagoOrpheusModule
    name = "IMAGO Orpheus Module"
    short_name = "IMF"
    media_type = "audio/x-imf"
    extension = "imf"
    kind = Audio

    format = ImmersiveAudioModelAndFormats
    name = "Immersive Audio Model and Formats"
    short_name = "IAMF"
    media_type = "audio/x-iamf"
    extension = "iamf"
    kind = Audio

    format = ImpulseTrackerModule
    name = "Impulse Tracker Module"
    short_name = "IT"
    media_type = "audio/x-it"
    extension = "it"
    kind = Audio

    format = IndesignInterchange
    name = "InDesign Interchange"
    short_name = "INX"
    media_type = "application/x-adobe-indesign-interchange"
    extension = "inx"
    kind = Document

    format = IndesignMarkupLanguage
    name = "InDesign Markup Language"
    short_name = "IDML"
    media_type = "application/vnd.adobe.indesign-idml-package"
    extension = "idml"
    kind = Document

    format = InitialGraphicsExchangeSpecification
    name = "Initial Graphics Exchange Specification"
    short_name = "IGES"
    media_type = "model/iges"
    extension = "igs"
    kind = Model

    format = IntelligentImageQuality
    name = "Intelligent Image Quality"
    short_name = "IIQ"
    media_type = "image/x-phaseone-iiq"
    extension = "iiq"
    kind = Image

    format = InterQuakeExport
    name = "Inter-Quake Export"
    short_name = "IQE"
    media_type = "model/x-iqe"
    extension = "iqe"
    kind = Model

    format = InterQuakeModel
    name = "Inter-Quake Model"
    short_name = "IQM"
    media_type = "model/x-iqm"
    extension = "iqm"
    kind = Model

    format = InterleavedBitmap
    name = "Interleaved Bitmap"
    short_name = "ILBM"
    media_type = "image/x-ilbm"
    extension = "iff"
    kind = Image

    format = IosAppStorePackage
    name = "iOS App Store Package"
    short_name = "IPA"
    media_type = "application/x-ios-app"
    extension = "ipa"
    kind = Package

    format = Iso9660
    name = "ISO 9660"
    short_name = "ISO"
    media_type = "application/vnd.efi.iso"
    extension = "iso"
    kind = Disk

    format = Ivf
    name = "IVF"
    media_type = "video/x-ivf"
    extension = "ivf"
    kind = Video

    format = JavaArchive
    name = "Java Archive"
    short_name = "JAR"
    media_type = "application/java-archive"
    extension = "jar"
    kind = Package

    format = JavaClass
    name = "Java Class"
    media_type = "application/java-vm"
    extension = "class"
    kind = Executable

    format = JavaKeystore
    name = "Java KeyStore"
    short_name = "JKS"
    media_type = "application/x-java-keystore"
    extension = "jks"
    kind = Other

    format = JavascriptObjectNotation
    name = "JavaScript Object Notation"
    short_name = "JSON"
    media_type = "application/json"
    extension = "json"
    kind = Other

    format = JointPhotographicExpertsGroup
    name = "Joint Photographic Experts Group"
    short_name = "JPEG"
    media_type = "image/jpeg"
    extension = "jpg"
    kind = Image

    format = Jpeg2000Codestream
    name = "JPEG 2000 Codestream"
    short_name = "J2C"
    media_type = "image/j2c"
    extension = "j2k"
    kind = Image

    format = Jpeg2000Part1
    name = "JPEG 2000 Part 1"
    short_name = "JP2"
    media_type = "image/jp2"
    extension = "jp2"
    kind = Image

    format = Jpeg2000Part2
    name = "JPEG 2000 Part 2"
    short_name = "JPX"
    media_type = "image/jpx"
    extension = "jpf"
    kind = Image

    format = Jpeg2000Part6
    name = "JPEG 2000 Part 6"
    short_name = "JPM"
    media_type = "image/jpm"
    extension = "jpm"
    kind = Image

    format = JpegLs
    name = "JPEG-LS"
    short_name = "JLS"
    media_type = "image/jls"
    extension = "jls"
    kind = Image

    format = JpegNetworkGraphics
    name = "JPEG Network Graphics"
    short_name = "JNG"
    media_type = "image/x-jng"
    extension = "jng"
    kind = Image

    format = JpegXl
    name = "JPEG XL"
    short_name = "JXL"
    media_type = "image/jxl"
    extension = "jxl"
    kind = Image

    format = JpegXr
    name = "JPEG XR"
    short_name = "JXR"
    media_type = "image/jxr"
    extension = "jxr"
    kind = Image

    format = JpegXs
    name = "JPEG XS"
    short_name = "JXS"
    media_type = "image/jxs"
    extension = "jxs"
    kind = Image

    format = JpegXsCodestream
    name = "JPEG XS Codestream"
    short_name = "JXSC"
    media_type = "image/jxsc"
    extension = "jxsc"
    kind = Image

    format = JsonFeed
    name = "JSON Feed"
    media_type = "application/feed+json"
    extension = "json"
    kind = Other

    format = JsonLines
    name = "JSON Lines"
    short_name = "JSONL"
    media_type = "application/x-ndjson"
    extension = "jsonl"
    kind = Other

    format = JupiterTessellation
    name = "Jupiter Tessellation"
    short_name = "JT"
    media_type = "model/jt"
    extension = "jt"
    kind = Model

    format = JupyterNotebook
    name = "Jupyter Notebook"
    short_name = "ipynb"
    media_type = "application/vnd.jupyter"
    extension = "ipynb"
    kind = Document

    format = KeepassDatabase
    name = "KeePass Database"
    short_name = "KDBX"
    media_type = "application/x-keepass2"
    extension = "kdbx"
    kind = Database

    format = KeyholeMarkupLanguage
    name = "Keyhole Markup Language"
    short_name = "KML"
    media_type = "application/vnd.google-earth.kml+xml"
    extension = "kml"
    kind = Geospatial

    format = KeyholeMarkupLanguageZip
    name = "Keyhole Markup Language ZIP"
    short_name = "KMZ"
    media_type = "application/vnd.google-earth.kmz"
    extension = "kmz"
    kind = Geospatial

    format = KhronosTexture
    name = "Khronos Texture"
    short_name = "KTX"
    media_type = "image/ktx"
    extension = "ktx"
    kind = Image

    format = KhronosTexture2
    name = "Khronos Texture 2"
    short_name = "KTX2"
    media_type = "image/ktx2"
    extension = "ktx2"
    kind = Image

    format = KodakDigitalCamera
    name = "Kodak Digital Camera"
    short_name = "KDC"
    media_type = "image/x-kodak-kdc"
    extension = "kdc"
    kind = Image

    format = KodakDigitalCameraRaw
    name = "Kodak Digital Camera Raw"
    short_name = "DCR"
    media_type = "image/x-kodak-dcr"
    extension = "dcr"
    kind = Image

    format = KodakPhotoCd
    name = "Kodak Photo CD"
    short_name = "PCD"
    media_type = "image/x-photo-cd"
    extension = "pcd"
    kind = Image

    format = Larc
    name = "LArc"
    short_name = "LZS"
    media_type = "application/x-lzh-compressed"
    extension = "lzs"
    kind = Archive

    format = Latex
    name = "LaTeX"
    media_type = "text/x-tex"
    extension = "tex"
    kind = Document

    format = LeafMosaic
    name = "Leaf Mosaic"
    short_name = "MOS"
    media_type = "image/x-leaf-mos"
    extension = "mos"
    kind = Image

    format = LempelZivFiniteStateEntropy
    name = "Lempel-Ziv Finite State Entropy"
    short_name = "LZFSE"
    media_type = "application/x-lzfse"
    extension = "lzfse"
    kind = Compressed

    format = LempelZivMarkovChainAlgorithm
    name = "Lempel-Ziv-Markov chain algorithm"
    short_name = "LZMA"
    media_type = "application/x-lzma"
    extension = "lzma"
    kind = Compressed

    format = Lha
    name = "LHA"
    media_type = "application/x-lzh-compressed"
    extension = "lzh"
    kind = Archive

    format = LightwaveObject
    name = "LightWave Object"
    short_name = "LWO"
    media_type = "image/x-lwo"
    extension = "lwo"
    kind = Model

    format = LinearExecutable
    name = "Linear Executable"
    short_name = "LE"
    media_type = "application/x-dosexec"
    extension = "exe"
    kind = Executable

    format = LiquidTrackerModule
    name = "Liquid Tracker Module"
    short_name = "LIQ"
    media_type = "audio/x-liq"
    extension = "liq"
    kind = Audio

    format = LlvmBitcode
    name = "LLVM Bitcode"
    short_name = "BC"
    media_type = "application/x-llvm"
    extension = "bc"
    kind = Executable

    format = LongRangeZip
    name = "Long Range ZIP"
    short_name = "lrzip"
    media_type = "application/x-lrzip"
    extension = "lrz"
    kind = Compressed

    format = Lotus123Worksheet
    name = "Lotus 1-2-3 Worksheet"
    short_name = "WK1"
    media_type = "application/vnd.lotus-1-2-3"
    extension = "wk1"
    kind = Spreadsheet

    format = LotusWordPro
    name = "Lotus Word Pro"
    short_name = "LWP"
    media_type = "application/vnd.lotus-wordpro"
    extension = "lwp"
    kind = Document

    format = Lrc
    name = "LRC"
    media_type = "text/x-lrc"
    extension = "lrc"
    kind = Subtitle

    format = LuaBytecode
    name = "Lua Bytecode"
    media_type = "application/x-lua-bytecode"
    extension = "luac"
    kind = Executable

    format = LuaScript
    name = "Lua Script"
    media_type = "text/x-lua"
    extension = "lua"
    kind = Other

    format = LytroLightFieldPicture
    name = "Lytro Light Field Picture"
    short_name = "LFP"
    media_type = "image/x-lytro-lfp"
    extension = "lfp"
    kind = Image

    format = Lz4
    name = "LZ4"
    media_type = "application/x-lz4"
    extension = "lz4"
    kind = Compressed

    format = Lzip
    name = "lzip"
    short_name = "LZ"
    media_type = "application/x-lzip"
    extension = "lz"
    kind = Compressed

    format = Lzop
    name = "lzop"
    short_name = "LZO"
    media_type = "application/x-lzop"
    extension = "lzo"
    kind = Compressed

    format = MaccaptionClosedCaption
    name = "MacCaption Closed Caption"
    short_name = "MCC"
    media_type = "application/x-mcc"
    extension = "mcc"
    kind = Subtitle

    format = MachO
    name = "Mach-O"
    media_type = "application/x-mach-binary"
    extension = "dylib"
    kind = Executable

    format = MacosAlias
    name = "macOS Alias"
    media_type = "application/x-apple-alias"
    extension = "alias"
    kind = Metadata

    format = Magicavoxel
    name = "MagicaVoxel"
    short_name = "VOX"
    media_type = "model/x-vox"
    extension = "vox"
    kind = Model

    format = MagickImageFileFormat
    name = "Magick Image File Format"
    short_name = "MIFF"
    media_type = "image/x-miff"
    extension = "miff"
    kind = Image

    format = MapinfoInterchangeFormat
    name = "MapInfo Interchange Format"
    short_name = "MIF"
    media_type = "application/x-mapinfo-mif"
    extension = "mif"
    kind = Geospatial

    format = MapinfoTable
    name = "MapInfo Table"
    short_name = "TAB"
    media_type = "application/x-mapinfo-tab"
    extension = "tab"
    kind = Geospatial

    format = MaterialExchangeFormat
    name = "Material Exchange Format"
    short_name = "MXF"
    media_type = "application/mxf"
    extension = "mxf"
    kind = Video

    format = MathematicalMarkupLanguage
    name = "Mathematical Markup Language"
    short_name = "MathML"
    media_type = "application/mathml+xml"
    extension = "mml"
    kind = Formula

    format = MatlabMatFile
    name = "MATLAB MAT-File"
    short_name = "MAT"
    media_type = "application/x-matlab-data"
    extension = "mat"
    kind = Other

    format = Matroska3dVideo
    name = "Matroska 3D Video"
    short_name = "MK3D"
    media_type = "video/matroska-3d"
    extension = "mk3d"
    kind = Video

    format = MatroskaAudio
    name = "Matroska Audio"
    short_name = "MKA"
    media_type = "audio/matroska"
    extension = "mka"
    kind = Audio

    format = MatroskaSubtitles
    name = "Matroska Subtitles"
    short_name = "MKS"
    media_type = "application/x-matroska"
    extension = "mks"
    kind = Subtitle

    format = MatroskaVideo
    name = "Matroska Video"
    short_name = "MKV"
    media_type = "video/matroska"
    extension = "mkv"
    kind = Video

    format = MayaAscii
    name = "Maya ASCII"
    short_name = "MA"
    media_type = "application/x-maya-ascii"
    extension = "ma"
    kind = Model

    format = MayaBinary
    name = "Maya Binary"
    short_name = "MB"
    media_type = "application/x-maya-binary"
    extension = "mb"
    kind = Model

    format = Mbtiles
    name = "MBTiles"
    media_type = "application/x-mbtiles"
    extension = "mbtiles"
    kind = Geospatial

    format = Md5Mesh
    name = "MD5 Mesh"
    media_type = "model/x-md5mesh"
    extension = "md5mesh"
    kind = Model

    format = MegaDriveRom
    name = "Mega Drive ROM"
    short_name = "MD"
    media_type = "application/x-genesis-rom"
    extension = "md"
    kind = Rom

    format = MetaInformationEncapsulation
    name = "Meta Information Encapsulation"
    short_name = "MIE"
    media_type = "application/x-mie"
    extension = "mie"
    kind = Metadata

    format = MicrosoftAccess2007Database
    name = "Microsoft Access 2007 Database"
    short_name = "ACCDB"
    media_type = "application/x-msaccess"
    extension = "accdb"
    kind = Database

    format = MicrosoftAccessDatabase
    name = "Microsoft Access Database"
    short_name = "MDB"
    media_type = "application/x-msaccess"
    extension = "mdb"
    kind = Database

    format = MicrosoftCompiledHtmlHelp
    name = "Microsoft Compiled HTML Help"
    short_name = "CHM"
    media_type = "application/vnd.ms-htmlhelp"
    extension = "chm"
    kind = Document

    format = MicrosoftDigitalVideoRecording
    name = "Microsoft Digital Video Recording"
    short_name = "DVR-MS"
    media_type = "video/x-ms-dvr"
    extension = "dvr-ms"
    kind = Video

    format = MicrosoftDirectdrawSurface
    name = "Microsoft DirectDraw Surface"
    short_name = "DDS"
    media_type = "image/vnd.ms-dds"
    extension = "dds"
    kind = Image

    format = MicrosoftExcelBinaryWorkbook
    name = "Microsoft Excel Binary Workbook"
    short_name = "XLSB"
    media_type = "application/vnd.ms-excel.sheet.binary.macroEnabled.12"
    extension = "xlsb"
    kind = Spreadsheet

    format = MicrosoftExcelSpreadsheet
    name = "Microsoft Excel Spreadsheet"
    short_name = "XLS"
    media_type = "application/vnd.ms-excel"
    extension = "xls"
    kind = Spreadsheet

    format = MicrosoftPaint
    name = "Microsoft Paint"
    short_name = "MSP"
    media_type = "image/x-msp"
    extension = "msp"
    kind = Image

    format = MicrosoftPowerpointPresentation
    name = "Microsoft PowerPoint Presentation"
    short_name = "PPT"
    media_type = "application/vnd.ms-powerpoint"
    extension = "ppt"
    kind = Presentation

    format = MicrosoftProjectPlan
    name = "Microsoft Project Plan"
    short_name = "MPP"
    media_type = "application/vnd.ms-project"
    extension = "mpp"
    kind = Other

    format = MicrosoftPublisherDocument
    name = "Microsoft Publisher Document"
    short_name = "PUB"
    media_type = "application/vnd.ms-publisher"
    extension = "pub"
    kind = Document

    format = MicrosoftReader
    name = "Microsoft Reader"
    short_name = "LIT"
    media_type = "application/x-ms-reader"
    extension = "lit"
    kind = Ebook

    format = MicrosoftVirtualHardDisk
    name = "Microsoft Virtual Hard Disk"
    short_name = "VHD"
    media_type = "application/x-virtualbox-vhd"
    extension = "vhd"
    kind = Disk

    format = MicrosoftVirtualHardDisk2
    name = "Microsoft Virtual Hard Disk 2"
    short_name = "VHDX"
    media_type = "application/x-virtualbox-vhdx"
    extension = "vhdx"
    kind = Disk

    format = MicrosoftVisio2013Drawing
    name = "Microsoft Visio 2013 Drawing"
    short_name = "VSDX"
    media_type = "application/vnd.ms-visio.drawing.main+xml"
    extension = "vsdx"
    kind = Diagram

    format = MicrosoftVisioDrawing
    name = "Microsoft Visio Drawing"
    short_name = "VSD"
    media_type = "application/vnd.visio"
    extension = "vsd"
    kind = Diagram

    format = MicrosoftVisualStudioExtension
    name = "Microsoft Visual Studio Extension"
    short_name = "VSIX"
    media_type = "application/vsix"
    extension = "vsix"
    kind = Package

    format = MicrosoftVisualStudioSolution
    name = "Microsoft Visual Studio Solution"
    short_name = "SLN"
    media_type = "text/x-sln"
    extension = "sln"
    kind = Other

    format = MicrosoftWordDocument
    name = "Microsoft Word Document"
    short_name = "DOC"
    media_type = "application/msword"
    extension = "doc"
    kind = Document

    format = MicrosoftWorks6Spreadsheet
    name = "Microsoft Works 6 Spreadsheet"
    short_name = "XLR"
    media_type = "application/vnd.ms-works"
    extension = "xlr"
    kind = Spreadsheet

    format = MicrosoftWorksDatabase
    name = "Microsoft Works Database"
    short_name = "WDB"
    media_type = "application/vnd.ms-works"
    extension = "wdb"
    kind = Database

    format = MicrosoftWorksSpreadsheet
    name = "Microsoft Works Spreadsheet"
    short_name = "WKS"
    media_type = "application/vnd.ms-works"
    extension = "wks"
    kind = Spreadsheet

    format = MicrosoftWorksWordProcessor
    name = "Microsoft Works Word Processor"
    short_name = "WPS"
    media_type = "application/vnd.ms-works"
    extension = "wps"
    kind = Document

    format = MicrosoftWrite
    name = "Microsoft Write"
    short_name = "WRI"
    media_type = "application/x-mswrite"
    extension = "wri"
    kind = Document

    format = MicrostationDesign
    name = "MicroStation Design"
    short_name = "DGN"
    media_type = "image/vnd.dgn"
    extension = "dgn"
    kind = Model

    format = Milkshape3d
    name = "MilkShape 3D"
    short_name = "MS3D"
    media_type = "model/x-ms3d"
    extension = "ms3d"
    kind = Model

    format = MinoltaRaw
    name = "Minolta RAW"
    short_name = "MRW"
    media_type = "image/x-minolta-mrw"
    extension = "mrw"
    kind = Image

    format = Mobipocket
    name = "Mobipocket"
    short_name = "MOBI"
    media_type = "application/x-mobipocket-ebook"
    extension = "mobi"
    kind = Ebook

    format = Model3dAscii
    name = "Model 3D ASCII"
    short_name = "A3D"
    media_type = "text/x-3d-model"
    extension = "a3d"
    kind = Model

    format = Model3dBinary
    name = "Model 3D Binary"
    short_name = "M3D"
    media_type = "model/x-3d-model"
    extension = "m3d"
    kind = Model

    format = ModoScene
    name = "Modo Scene"
    short_name = "LXO"
    media_type = "model/x-lxo"
    extension = "lxo"
    kind = Model

    format = Moflex
    name = "Moflex"
    media_type = "video/x-moflex"
    extension = "moflex"
    kind = Video

    format = MonkeysAudio
    name = "Monkey's Audio"
    short_name = "APE"
    media_type = "audio/x-ape"
    extension = "ape"
    kind = Audio

    format = MotionJpeg2000
    name = "Motion JPEG 2000"
    short_name = "MJ2"
    media_type = "video/mj2"
    extension = "mj2"
    kind = Video

    format = MozillaArchive
    name = "Mozilla ARchive"
    short_name = "MAR"
    media_type = "application/x-mozilla-archive"
    extension = "mar"
    kind = Package

    format = Mp3Url
    name = "MP3 URL"
    short_name = "M3U"
    media_type = "audio/x-mpegurl"
    extension = "m3u"
    kind = Playlist

    format = Mpeg12AudioLayer2
    name = "MPEG-1/2 Audio Layer II"
    short_name = "MP2"
    media_type = "audio/mpeg"
    extension = "mp2"
    kind = Audio

    format = Mpeg12AudioLayer3
    name = "MPEG-1/2 Audio Layer III"
    short_name = "MP3"
    media_type = "audio/mpeg"
    extension = "mp3"
    kind = Audio

    format = Mpeg12Video
    name = "MPEG-1/2 Video"
    short_name = "MPG"
    media_type = "video/mpeg"
    extension = "mpg"
    kind = Video

    format = Mpeg2TransportStream
    name = "MPEG-2 Transport Stream"
    short_name = "TS"
    media_type = "video/mp2t"
    extension = "ts"
    kind = Video

    format = Mpeg4Part14
    name = "MPEG-4 Part 14"
    short_name = "MP4"
    media_type = "application/mp4"
    extension = "mp4"
    kind = Other

    format = Mpeg4Part14Audio
    name = "MPEG-4 Part 14 Audio"
    short_name = "MP4"
    media_type = "audio/mp4"
    extension = "mp4"
    kind = Audio

    format = Mpeg4Part14Subtitles
    name = "MPEG-4 Part 14 Subtitles"
    short_name = "MP4"
    media_type = "application/mp4"
    extension = "mp4"
    kind = Subtitle

    format = Mpeg4Part14Video
    name = "MPEG-4 Part 14 Video"
    short_name = "MP4"
    media_type = "video/mp4"
    extension = "mp4"
    kind = Video

    format = MpegDashMediaPresentationDescription
    name = "MPEG-DASH Media Presentation Description"
    short_name = "MPD"
    media_type = "application/dash+xml"
    extension = "mpd"
    kind = Playlist

    format = MsDosBatch
    name = "MS-DOS Batch"
    short_name = "BAT"
    media_type = "text/x-msdos-batch"
    extension = "bat"
    kind = Other

    format = MsDosExecutable
    name = "MS-DOS Executable"
    short_name = "EXE"
    media_type = "application/x-dosexec"
    extension = "exe"
    kind = Executable

    format = Mtv
    name = "MTV"
    media_type = "video/x-mtv"
    extension = "mtv"
    kind = Video

    format = MultiLayerArchive
    name = "Multi Layer Archive"
    short_name = "MLA"
    media_type = "application/x-mla"
    extension = "mla"
    kind = Archive

    format = MultiPictureFormat
    name = "Multi-Picture Format"
    short_name = "MPO"
    media_type = "image/x-mpo"
    extension = "mpo"
    kind = Image

    format = MultipleImageNetworkGraphics
    name = "Multiple-image Network Graphics"
    short_name = "MNG"
    media_type = "video/x-mng"
    extension = "mng"
    kind = Image

    format = MultitrackerModule
    name = "MultiTracker Module"
    short_name = "MTM"
    media_type = "audio/x-mtm"
    extension = "mtm"
    kind = Audio

    format = Musepack
    name = "Musepack"
    short_name = "MPC"
    media_type = "audio/x-musepack"
    extension = "mpc"
    kind = Audio

    format = MusicalInstrumentDigitalInterface
    name = "Musical Instrument Digital Interface"
    short_name = "MIDI"
    media_type = "audio/midi"
    extension = "mid"
    kind = Audio

    format = Musicxml
    name = "MusicXML"
    media_type = "application/vnd.recordare.musicxml+xml"
    extension = "musicxml"
    kind = Other

    format = MusicxmlZip
    name = "MusicXML ZIP"
    short_name = "MXL"
    media_type = "application/vnd.recordare.musicxml"
    extension = "mxl"
    kind = Other

    format = NationalImageryTransmissionFormat
    name = "National Imagery Transmission Format"
    short_name = "NITF"
    media_type = "application/vnd.nitf"
    extension = "ntf"
    kind = Geospatial

    format = NeogeoPocketColorRom
    name = "NEOGEO Pocket Color ROM"
    short_name = "NGPC"
    media_type = "application/x-neo-geo-pocket-color-rom"
    extension = "ngc"
    kind = Rom

    format = NeogeoPocketRom
    name = "NEOGEO Pocket ROM"
    short_name = "NGP"
    media_type = "application/x-neo-geo-pocket-rom"
    extension = "ngp"
    kind = Rom

    format = NetworkCommonDataForm
    name = "Network Common Data Form"
    short_name = "netCDF"
    media_type = "application/x-netcdf"
    extension = "nc"
    kind = Other

    format = NewExecutable
    name = "New Executable"
    short_name = "NE"
    media_type = "application/x-ms-ne-executable"
    extension = "exe"
    kind = Executable

    format = NikonElectronicFormat
    name = "Nikon Electronic Format"
    short_name = "NEF"
    media_type = "image/x-nikon-nef"
    extension = "nef"
    kind = Image

    format = Nintendo64Rom
    name = "Nintendo 64 ROM"
    short_name = "N64"
    media_type = "application/x-n64-rom"
    extension = "z64"
    kind = Rom

    format = NintendoDsRom
    name = "Nintendo DS ROM"
    short_name = "NDS"
    media_type = "application/vnd.nintendo.nitro.rom"
    extension = "nds"
    kind = Rom

    format = NintendoEntertainmentSystemRom
    name = "Nintendo Entertainment System ROM"
    short_name = "NES"
    media_type = "application/x-nes-rom"
    extension = "nes"
    kind = Rom

    format = NintendoRelocatableObject
    name = "Nintendo Relocatable Object"
    short_name = "NRO"
    media_type = "application/x-nintendo-switch-nro"
    extension = "nro"
    kind = Executable

    format = NintendoSharedObject
    name = "Nintendo Shared Object"
    short_name = "NSO"
    media_type = "application/x-nintendo-switch-nso"
    extension = "nso"
    kind = Executable

    format = NintendoSubmissionPackage
    name = "Nintendo Submission Package"
    short_name = "NSP"
    media_type = "application/x-nintendo-switch-nsp"
    extension = "nsp"
    kind = Package

    format = NintendoSwitchRom
    name = "Nintendo Switch ROM"
    short_name = "XCI"
    media_type = "application/x-nintendo-switch-xci"
    extension = "xci"
    kind = Rom

    format = NullsoftVideo
    name = "Nullsoft Video"
    short_name = "NSV"
    media_type = "video/x-nsv"
    extension = "nsv"
    kind = Video

    format = Nuppelvideo
    name = "NuppelVideo"
    short_name = "NUV"
    media_type = "video/x-nuv"
    extension = "nuv"
    kind = Video

    format = Nut
    name = "NUT"
    media_type = "video/x-nut"
    extension = "nut"
    kind = Video

    format = ObjectFileFormat
    name = "Object File Format"
    short_name = "OFF"
    media_type = "model/x-off"
    extension = "off"
    kind = Model

    format = OctamedModule
    name = "OctaMED Module"
    short_name = "MED"
    media_type = "audio/x-med"
    extension = "med"
    kind = Audio

    format = OfficeOpenXmlDocument
    name = "Office Open XML Document"
    short_name = "DOCX"
    media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    extension = "docx"
    kind = Document

    format = OfficeOpenXmlPresentation
    name = "Office Open XML Presentation"
    short_name = "PPTX"
    media_type = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    extension = "pptx"
    kind = Presentation

    format = OfficeOpenXmlSpreadsheet
    name = "Office Open XML Spreadsheet"
    short_name = "XLSX"
    media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    extension = "xlsx"
    kind = Spreadsheet

    format = OggFlac
    name = "Ogg FLAC"
    short_name = "OGA"
    media_type = "audio/ogg"
    extension = "oga"
    kind = Audio

    format = OggMedia
    name = "Ogg Media"
    short_name = "OGM"
    media_type = "video/ogg"
    extension = "ogm"
    kind = Video

    format = OggMultiplexProfile
    name = "Ogg Multiplex Profile"
    short_name = "OGX"
    media_type = "application/ogg"
    extension = "ogx"
    kind = Other

    format = OggOpus
    name = "Ogg Opus"
    short_name = "Opus"
    media_type = "audio/ogg"
    extension = "opus"
    kind = Audio

    format = OggSpeex
    name = "Ogg Speex"
    short_name = "Speex"
    media_type = "audio/ogg"
    extension = "spx"
    kind = Audio

    format = OggTheora
    name = "Ogg Theora"
    short_name = "Theora"
    media_type = "video/ogg"
    extension = "ogv"
    kind = Video

    format = OggVorbis
    name = "Ogg Vorbis"
    short_name = "Vorbis"
    media_type = "audio/ogg"
    extension = "ogg"
    kind = Audio

    format = OktalyzerModule
    name = "Oktalyzer Module"
    short_name = "OKT"
    media_type = "audio/x-okt"
    extension = "okt"
    kind = Audio

    format = OlympusRawFormat
    name = "Olympus RAW Format"
    short_name = "ORF"
    media_type = "image/x-olympus-orf"
    extension = "orf"
    kind = Image

    format = OpenWordProcessorMarkupLanguage
    name = "Open Word-Processor Markup Language"
    short_name = "HWPX"
    media_type = "application/hwp+zip"
    extension = "hwpx"
    kind = Document

    format = OpenXmlPaperSpecification
    name = "Open XML Paper Specification"
    short_name = "OpenXPS"
    media_type = "application/oxps"
    extension = "oxps"
    kind = Document

    format = OpendocumentDatabase
    name = "OpenDocument Database"
    short_name = "ODB"
    media_type = "application/vnd.oasis.opendocument.base"
    extension = "odb"
    kind = Database

    format = OpendocumentFormula
    name = "OpenDocument Formula"
    short_name = "ODF"
    media_type = "application/vnd.oasis.opendocument.formula"
    extension = "odf"
    kind = Formula

    format = OpendocumentFormulaTemplate
    name = "OpenDocument Formula Template"
    short_name = "OTF"
    media_type = "application/vnd.oasis.opendocument.formula-template"
    extension = "otf"
    kind = Formula

    format = OpendocumentGlobalText
    name = "OpenDocument Global Text"
    short_name = "ODM"
    media_type = "application/vnd.oasis.opendocument.text-master"
    extension = "odm"
    kind = Document

    format = OpendocumentGlobalTextTemplate
    name = "OpenDocument Global Text Template"
    short_name = "OTM"
    media_type = "application/vnd.oasis.opendocument.text-master-template"
    extension = "otm"
    kind = Document

    format = OpendocumentGraphics
    name = "OpenDocument Graphics"
    short_name = "ODG"
    media_type = "application/vnd.oasis.opendocument.graphics"
    extension = "odg"
    kind = Image

    format = OpendocumentGraphicsFlatXml
    name = "OpenDocument Graphics Flat XML"
    short_name = "FODG"
    media_type = "application/vnd.oasis.opendocument.graphics-flat-xml"
    extension = "fodg"
    kind = Image

    format = OpendocumentGraphicsTemplate
    name = "OpenDocument Graphics Template"
    short_name = "OTG"
    media_type = "application/vnd.oasis.opendocument.graphics-template"
    extension = "otg"
    kind = Image

    format = OpendocumentPresentation
    name = "OpenDocument Presentation"
    short_name = "ODP"
    media_type = "application/vnd.oasis.opendocument.presentation"
    extension = "odp"
    kind = Presentation

    format = OpendocumentPresentationFlatXml
    name = "OpenDocument Presentation Flat XML"
    short_name = "FODP"
    media_type = "application/vnd.oasis.opendocument.presentation-flat-xml"
    extension = "fodp"
    kind = Presentation

    format = OpendocumentPresentationTemplate
    name = "OpenDocument Presentation Template"
    short_name = "OTP"
    media_type = "application/vnd.oasis.opendocument.presentation-template"
    extension = "otp"
    kind = Presentation

    format = OpendocumentSpreadsheet
    name = "OpenDocument Spreadsheet"
    short_name = "ODS"
    media_type = "application/vnd.oasis.opendocument.spreadsheet"
    extension = "ods"
    kind = Spreadsheet

    format = OpendocumentSpreadsheetFlatXml
    name = "OpenDocument Spreadsheet Flat XML"
    short_name = "FODS"
    media_type = "application/vnd.oasis.opendocument.spreadsheet-flat-xml"
    extension = "fods"
    kind = Spreadsheet

    format = OpendocumentSpreadsheetTemplate
    name = "OpenDocument Spreadsheet Template"
    short_name = "OTS"
    media_type = "application/vnd.oasis.opendocument.spreadsheet-template"
    extension = "ots"
    kind = Spreadsheet

    format = OpendocumentText
    name = "OpenDocument Text"
    short_name = "ODT"
    media_type = "application/vnd.oasis.opendocument.text"
    extension = "odt"
    kind = Document

    format = OpendocumentTextFlatXml
    name = "OpenDocument Text Flat XML"
    short_name = "FODT"
    media_type = "application/vnd.oasis.opendocument.text-flat-xml"
    extension = "fodt"
    kind = Document

    format = OpendocumentTextTemplate
    name = "OpenDocument Text Template"
    short_name = "OTT"
    media_type = "application/vnd.oasis.opendocument.text-template"
    extension = "ott"
    kind = Document

    format = Openexr
    name = "OpenEXR"
    short_name = "EXR"
    media_type = "image/x-exr"
    extension = "exr"
    kind = Image

    format = OpenmgAudio
    name = "OpenMG Audio"
    short_name = "OMA"
    media_type = "audio/x-oma"
    extension = "oma"
    kind = Audio

    format = Opennurbs
    name = "openNURBS"
    short_name = "3DM"
    media_type = "model/x-3dm"
    extension = "3dm"
    kind = Model

    format = OpenofficeOrgXmlDrawing
    name = "OpenOffice.org XML Drawing"
    short_name = "SXD"
    media_type = "application/vnd.sun.xml.draw"
    extension = "sxd"
    kind = Image

    format = OpenofficeOrgXmlDrawingTemplate
    name = "OpenOffice.org XML Drawing Template"
    short_name = "STD"
    media_type = "application/vnd.sun.xml.draw.template"
    extension = "std"
    kind = Image

    format = OpenofficeOrgXmlFormula
    name = "OpenOffice.org XML Formula"
    short_name = "SXM"
    media_type = "application/vnd.sun.xml.math"
    extension = "sxm"
    kind = Formula

    format = OpenofficeOrgXmlMasterDocument
    name = "OpenOffice.org XML Master Document"
    short_name = "SXG"
    media_type = "application/vnd.sun.xml.writer.global"
    extension = "sxg"
    kind = Document

    format = OpenofficeOrgXmlPresentation
    name = "OpenOffice.org XML Presentation"
    short_name = "SXI"
    media_type = "application/vnd.sun.xml.impress"
    extension = "sxi"
    kind = Presentation

    format = OpenofficeOrgXmlPresentationTemplate
    name = "OpenOffice.org XML Presentation Template"
    short_name = "STI"
    media_type = "application/vnd.sun.xml.impress.template"
    extension = "sti"
    kind = Presentation

    format = OpenofficeOrgXmlSpreadsheet
    name = "OpenOffice.org XML Spreadsheet"
    short_name = "SXC"
    media_type = "application/vnd.sun.xml.calc"
    extension = "sxc"
    kind = Spreadsheet

    format = OpenofficeOrgXmlSpreadsheetTemplate
    name = "OpenOffice.org XML Spreadsheet Template"
    short_name = "STC"
    media_type = "application/vnd.sun.xml.calc.template"
    extension = "stc"
    kind = Spreadsheet

    format = OpenofficeOrgXmlTextDocument
    name = "OpenOffice.org XML Text Document"
    short_name = "SXW"
    media_type = "application/vnd.sun.xml.writer"
    extension = "sxw"
    kind = Document

    format = OpenofficeOrgXmlTextDocumentTemplate
    name = "OpenOffice.org XML Text Document Template"
    short_name = "STW"
    media_type = "application/vnd.sun.xml.writer.template"
    extension = "stw"
    kind = Document

    format = Openraster
    name = "OpenRaster"
    short_name = "ORA"
    media_type = "image/openraster"
    extension = "ora"
    kind = Image

    format = OpenstreetmapProtocolbufferBinaryFormat
    name = "OpenStreetMap Protocolbuffer Binary Format"
    short_name = "PBF"
    media_type = "application/x-osm-pbf"
    extension = "pbf"
    kind = Geospatial

    format = OpenstreetmapXml
    name = "OpenStreetMap XML"
    short_name = "OSM"
    media_type = "application/vnd.openstreetmap.data+xml"
    extension = "osm"
    kind = Geospatial

    format = Opentype
    name = "OpenType"
    short_name = "OTF"
    media_type = "font/otf"
    extension = "otf"
    kind = Font

    format = OptimizedDalvikExecutable
    name = "Optimized Dalvik Executable"
    short_name = "ODEX"
    media_type = "application/x-odex"
    extension = "odex"
    kind = Executable

    format = PaintshopProImage
    name = "PaintShop Pro Image"
    short_name = "PSP"
    media_type = "image/x-paintshoppro"
    extension = "pspimage"
    kind = Image

    format = PanasonicRaw
    name = "Panasonic RAW"
    short_name = "RW2"
    media_type = "image/x-panasonic-rw2"
    extension = "rw2"
    kind = Image

    format = PcapCapture
    name = "PCAP Capture"
    short_name = "pcap"
    media_type = "application/vnd.tcpdump.pcap"
    extension = "pcap"
    kind = Other

    format = PcapNowGenericCapture
    name = "PCAP Now Generic Capture"
    short_name = "pcapng"
    media_type = "application/x-pcapng"
    extension = "pcapng"
    kind = Other

    format = PemCertificate
    name = "PEM Certificate"
    short_name = "PEM"
    media_type = "application/pem-certificate-chain"
    extension = "crt"
    kind = Other

    format = PemCertificateSigningRequest
    name = "PEM Certificate Signing Request"
    short_name = "CSR"
    media_type = "application/x-pem-file"
    extension = "csr"
    kind = Other

    format = PemPrivateKey
    name = "PEM Private Key"
    short_name = "PEM"
    media_type = "application/x-pem-file"
    extension = "key"
    kind = Other

    format = PemPublicKey
    name = "PEM Public Key"
    short_name = "PEM"
    media_type = "application/x-pem-file"
    extension = "pub"
    kind = Other

    format = PentaxElectronicFile
    name = "Pentax Electronic File"
    short_name = "PEF"
    media_type = "image/x-pentax-pef"
    extension = "pef"
    kind = Image

    format = PerlScript
    name = "Perl Script"
    media_type = "text/x-perl"
    extension = "pl"
    kind = Other

    format = PersonalStorageTable
    name = "Personal Storage Table"
    short_name = "PST"
    media_type = "application/vnd.ms-outlook"
    extension = "pst"
    kind = Other

    format = PgpMessage
    name = "PGP Message"
    short_name = "PGP"
    media_type = "application/pgp-encrypted"
    extension = "asc"
    kind = Other

    format = PgpPrivateKeyBlock
    name = "PGP Private Key Block"
    short_name = "PGP"
    media_type = "application/pgp-keys"
    extension = "asc"
    kind = Other

    format = PgpPublicKeyBlock
    name = "PGP Public Key Block"
    short_name = "PGP"
    media_type = "application/pgp-keys"
    extension = "asc"
    kind = Other

    format = PgpSignature
    name = "PGP Signature"
    short_name = "PGP"
    media_type = "application/pgp-signature"
    extension = "asc"
    kind = Other

    format = PgpSignedMessage
    name = "PGP Signed Message"
    short_name = "PGP"
    media_type = "application/pgp"
    extension = "asc"
    kind = Other

    format = PhantomCine
    name = "Phantom Cine"
    short_name = "Cine"
    media_type = "video/x-cine"
    extension = "cine"
    kind = Video

    format = PictureExchange
    name = "Picture Exchange"
    short_name = "PCX"
    media_type = "image/vnd.zbrush.pcx"
    extension = "pcx"
    kind = Image

    format = PlainText
    name = "Plain Text"
    short_name = "TXT"
    media_type = "text/plain"
    extension = "txt"
    kind = Other

    format = PlaystationVag
    name = "PlayStation VAG"
    short_name = "VAG"
    media_type = "audio/x-vag"
    extension = "vag"
    kind = Audio

    format = Pmarc
    name = "PMarc"
    short_name = "PMA"
    media_type = "application/x-lzh-compressed"
    extension = "pma"
    kind = Archive

    format = Pmtiles
    name = "PMTiles"
    media_type = "application/vnd.pmtiles"
    extension = "pmtiles"
    kind = Geospatial

    format = PolyTrackerModule
    name = "Poly Tracker Module"
    short_name = "PTM"
    media_type = "audio/x-ptm"
    extension = "ptm"
    kind = Audio

    format = PolygonFileFormatAscii
    name = "Polygon File Format ASCII"
    short_name = "PLY"
    media_type = "model/x-ply"
    extension = "ply"
    kind = Model

    format = PolygonFileFormatBinary
    name = "Polygon File Format Binary"
    short_name = "PLY"
    media_type = "model/x-ply"
    extension = "ply"
    kind = Model

    format = PolygonModelData
    name = "Polygon Model Data"
    short_name = "PMD"
    media_type = "model/x-pmd"
    extension = "pmd"
    kind = Model

    format = PolygonModelExtended
    name = "Polygon Model eXtended"
    short_name = "PMX"
    media_type = "model/x-pmx"
    extension = "pmx"
    kind = Model

    format = PortableArbitraryMap
    name = "Portable Arbitrary Map"
    short_name = "PAM"
    media_type = "image/x-portable-arbitrarymap"
    extension = "pam"
    kind = Image

    format = PortableBitMap
    name = "Portable Bit Map"
    short_name = "PBM"
    media_type = "image/x-portable-bitmap"
    extension = "pbm"
    kind = Image

    format = PortableCompiledFormat
    name = "Portable Compiled Format"
    short_name = "PCF"
    media_type = "application/x-font-pcf"
    extension = "pcf"
    kind = Font

    format = PortableDocumentFormat
    name = "Portable Document Format"
    short_name = "PDF"
    media_type = "application/pdf"
    extension = "pdf"
    kind = Document

    format = PortableExecutable
    name = "Portable Executable"
    short_name = "PE"
    media_type = "application/vnd.microsoft.portable-executable"
    extension = "exe"
    kind = Executable

    format = PortableFloatmap
    name = "Portable FloatMap"
    short_name = "PFM"
    media_type = "image/x-pfm"
    extension = "pfm"
    kind = Image

    format = PortableGrayMap
    name = "Portable Gray Map"
    short_name = "PGM"
    media_type = "image/x-portable-graymap"
    extension = "pgm"
    kind = Image

    format = PortableNetworkGraphics
    name = "Portable Network Graphics"
    short_name = "PNG"
    media_type = "image/png"
    extension = "png"
    kind = Image

    format = PortablePixelMap
    name = "Portable Pixel Map"
    short_name = "PPM"
    media_type = "image/x-portable-pixmap"
    extension = "ppm"
    kind = Image

    format = Postscript
    name = "PostScript"
    short_name = "PS"
    media_type = "application/postscript"
    extension = "ps"
    kind = Document

    format = PrinterFontAscii
    name = "Printer Font ASCII"
    short_name = "PFA"
    media_type = "application/x-font-type1"
    extension = "pfa"
    kind = Font

    format = PrinterFontBinary
    name = "Printer Font Binary"
    short_name = "PFB"
    media_type = "application/x-font-type1"
    extension = "pfb"
    kind = Font

    format = PrinterFontMetrics
    name = "Printer Font Metrics"
    short_name = "PFM"
    media_type = "application/x-font-pfm"
    extension = "pfm"
    kind = Font

    format = ProgramDatabase
    name = "Program Database"
    short_name = "PDB"
    media_type = "application/x-ms-pdb"
    extension = "pdb"
    kind = Metadata

    format = ProgressiveGraphicsFile
    name = "Progressive Graphics File"
    short_name = "PGF"
    media_type = "image/x-pgf"
    extension = "pgf"
    kind = Image

    format = PropertyListBinary
    name = "Property List Binary"
    short_name = "plist"
    media_type = "application/x-bplist"
    extension = "plist"
    kind = Other

    format = PropertyListXml
    name = "Property List XML"
    short_name = "plist"
    media_type = "application/x-plist"
    extension = "plist"
    kind = Other

    format = ProtrackerStudioModule
    name = "Protracker Studio Module"
    short_name = "PSM"
    media_type = "audio/x-psm"
    extension = "psm"
    kind = Audio

    format = PythonBytecode
    name = "Python Bytecode"
    short_name = "PYC"
    media_type = "application/x-python-bytecode"
    extension = "pyc"
    kind = Executable

    format = PythonPickle
    name = "Python Pickle"
    short_name = "Pickle"
    media_type = "application/x-python-pickle"
    extension = "pkl"
    kind = Other

    format = PythonScript
    name = "Python Script"
    media_type = "text/x-python"
    extension = "py"
    kind = Other

    format = QemuCopyOnWrite
    name = "QEMU Copy On Write"
    short_name = "qcow"
    media_type = "application/x-qemu-disk"
    extension = "qcow2"
    kind = Disk

    format = Quake2Model
    name = "Quake II Model"
    short_name = "MD2"
    media_type = "model/x-md2"
    extension = "md2"
    kind = Model

    format = Quake3Model
    name = "Quake III Model"
    short_name = "MD3"
    media_type = "model/x-md3"
    extension = "md3"
    kind = Model

    format = QuakeModel
    name = "Quake Model"
    short_name = "MDL"
    media_type = "model/x-quake-mdl"
    extension = "mdl"
    kind = Model

    format = QualcommPurevoice
    name = "Qualcomm PureVoice"
    short_name = "QCP"
    media_type = "audio/qcelp"
    extension = "qcp"
    kind = Audio

    format = QuattroProSpreadsheet
    name = "Quattro Pro Spreadsheet"
    short_name = "QPW"
    media_type = "application/x-quattropro"
    extension = "qpw"
    kind = Spreadsheet

    format = Quick3d
    name = "quick3D"
    short_name = "Q3O"
    media_type = "model/x-q3o"
    extension = "q3o"
    kind = Model

    format = QuickdrawPicture
    name = "QuickDraw Picture"
    short_name = "PICT"
    media_type = "image/x-pict"
    extension = "pct"
    kind = Image

    format = QuiteOkAudio
    name = "Quite OK Audio"
    short_name = "QOA"
    media_type = "audio/x-qoa"
    extension = "qoa"
    kind = Audio

    format = QuiteOkImage
    name = "Quite OK Image"
    short_name = "QOI"
    media_type = "image/x-qoi"
    extension = "qoi"
    kind = Image

    format = RadianceHdr
    name = "Radiance HDR"
    short_name = "HDR"
    media_type = "image/vnd.radiance"
    extension = "hdr"
    kind = Image

    format = RealTrackerModule
    name = "Real Tracker Module"
    short_name = "RTM"
    media_type = "audio/x-rtm"
    extension = "rtm"
    kind = Audio

    format = Realaudio
    name = "RealAudio"
    short_name = "RA"
    media_type = "audio/x-pn-realaudio"
    extension = "ra"
    kind = Audio

    format = ReallySimpleSyndication
    name = "Really Simple Syndication"
    short_name = "RSS"
    media_type = "application/rss+xml"
    extension = "rss"
    kind = Other

    format = Realmedia
    name = "RealMedia"
    short_name = "RM"
    media_type = "application/vnd.rn-realmedia"
    extension = "rm"
    kind = Other

    format = Realvideo
    name = "RealVideo"
    short_name = "RV"
    media_type = "video/vnd.rn-realvideo"
    extension = "rv"
    kind = Video

    format = RedcodeRaw
    name = "REDCODE RAW"
    short_name = "R3D"
    media_type = "video/x-red-r3d"
    extension = "r3d"
    kind = Video

    format = RichTextFormat
    name = "Rich Text Format"
    short_name = "RTF"
    media_type = "application/rtf"
    extension = "rtf"
    kind = Document

    format = RoshalArchive
    name = "Roshal ARchive"
    short_name = "RAR"
    media_type = "application/vnd.rar"
    extension = "rar"
    kind = Archive

    format = RpmPackageManager
    name = "RPM Package Manager"
    short_name = "RPM"
    media_type = "application/x-rpm"
    extension = "rpm"
    kind = Package

    format = RubyScript
    name = "Ruby Script"
    media_type = "text/x-ruby"
    extension = "rb"
    kind = Other

    format = Rzip
    name = "rzip"
    short_name = "RZ"
    media_type = "application/x-rzip"
    extension = "rz"
    kind = Compressed

    format = SamsungRaw
    name = "Samsung RAW"
    short_name = "SRW"
    media_type = "image/x-samsung-srw"
    extension = "srw"
    kind = Image

    format = SasDataSet
    name = "SAS Data Set"
    short_name = "SAS7BDAT"
    media_type = "application/x-sas-data"
    extension = "sas7bdat"
    kind = Database

    format = SasTransportFile
    name = "SAS Transport File"
    short_name = "XPT"
    media_type = "application/x-sas-xport"
    extension = "xpt"
    kind = Database

    format = ScalableVectorGraphics
    name = "Scalable Vector Graphics"
    short_name = "SVG"
    media_type = "image/svg+xml"
    extension = "svg"
    kind = Image

    format = ScalableVectorGraphicsGzip
    name = "Scalable Vector Graphics GZIP"
    short_name = "SVGZ"
    media_type = "image/svg+xml"
    extension = "svgz"
    kind = Image

    format = ScenaristClosedCaption
    name = "Scenarist Closed Caption"
    short_name = "SCC"
    media_type = "application/x-scc"
    extension = "scc"
    kind = Subtitle

    format = ScreamTracker2Module
    name = "Scream Tracker 2 Module"
    short_name = "STM"
    media_type = "audio/x-stm"
    extension = "stm"
    kind = Audio

    format = ScreamTracker3Module
    name = "Scream Tracker 3 Module"
    short_name = "S3M"
    media_type = "audio/x-s3m"
    extension = "s3m"
    kind = Audio

    format = SegaMasterSystemRom
    name = "Sega Master System ROM"
    short_name = "SMS"
    media_type = "application/x-sms-rom"
    extension = "sms"
    kind = Rom

    format = Seqbox
    name = "SeqBox"
    short_name = "SBX"
    media_type = "application/x-sbx"
    extension = "sbx"
    kind = Archive

    format = SevenZ
    name = "7z"
    media_type = "application/x-7z-compressed"
    extension = "7z"
    kind = Archive

    format = Shapefile
    name = "Shapefile"
    short_name = "SHP"
    media_type = "application/vnd.shp"
    extension = "shp"
    kind = Geospatial

    format = ShellScript
    name = "Shell Script"
    media_type = "text/x-shellscript"
    extension = "sh"
    kind = Other

    format = ShoutcastPlaylist
    name = "SHOUTcast Playlist"
    short_name = "PLS"
    media_type = "audio/x-scpls"
    extension = "pls"
    kind = Playlist

    format = SigmaRaw
    name = "Sigma RAW"
    short_name = "X3F"
    media_type = "image/x-sigma-x3f"
    extension = "x3f"
    kind = Image

    format = SiliconGraphicsImage
    name = "Silicon Graphics Image"
    short_name = "SGI"
    media_type = "image/x-sgi"
    extension = "sgi"
    kind = Image

    format = SiliconGraphicsMovie
    name = "Silicon Graphics Movie"
    media_type = "video/x-sgi-movie"
    extension = "movie"
    kind = Video

    format = SilverlightApplicationPackage
    name = "Silverlight Application Package"
    short_name = "XAP"
    media_type = "application/x-silverlight-app"
    extension = "xap"
    kind = Package

    format = SimpleObjectAccessProtocol
    name = "Simple Object Access Protocol"
    short_name = "SOAP"
    media_type = "application/soap+xml"
    extension = "soap"
    kind = Other

    format = Sketch
    name = "Sketch"
    media_type = "application/x-sketch"
    extension = "sketch"
    kind = Image

    format = Sketch43
    name = "Sketch 43"
    media_type = "application/x-sketch"
    extension = "sketch"
    kind = Image

    format = Sketchup
    name = "SketchUp"
    short_name = "SKP"
    media_type = "application/vnd.sketchup.skp"
    extension = "skp"
    kind = Model

    format = SmackerVideo
    name = "Smacker Video"
    short_name = "SMK"
    media_type = "video/vnd.radgamettools.smacker"
    extension = "smk"
    kind = Video

    format = SmallWebFormat
    name = "Small Web Format"
    short_name = "SWF"
    media_type = "application/vnd.adobe.flash.movie"
    extension = "swf"
    kind = Other

    format = Snappy
    name = "Snappy"
    media_type = "application/x-snappy-framed"
    extension = "sz"
    kind = Compressed

    format = SnesSpc700SoundFile
    name = "SNES-SPC700 Sound File"
    short_name = "SPC"
    media_type = "audio/x-spc"
    extension = "spc"
    kind = Audio

    format = SolidworksAssembly
    name = "SOLIDWORKS Assembly"
    short_name = "SLDASM"
    media_type = "application/sldworks"
    extension = "sldasm"
    kind = Model

    format = SolidworksDrawing
    name = "SOLIDWORKS Drawing"
    short_name = "SLDDRW"
    media_type = "application/sldworks"
    extension = "slddrw"
    kind = Model

    format = SolidworksPart
    name = "SOLIDWORKS Part"
    short_name = "SLDPRT"
    media_type = "application/sldworks"
    extension = "sldprt"
    kind = Model

    format = SonyAlphaRaw
    name = "Sony Alpha Raw"
    short_name = "ARW"
    media_type = "image/x-sony-arw"
    extension = "arw"
    kind = Image

    format = SonyDsdStreamFile
    name = "Sony DSD Stream File"
    short_name = "DSF"
    media_type = "audio/x-dsf"
    extension = "dsf"
    kind = Audio

    format = SonyMovie
    name = "Sony Movie"
    short_name = "MQV"
    media_type = "video/quicktime"
    extension = "mqv"
    kind = Video

    format = SonyWave64
    name = "Sony Wave64"
    short_name = "W64"
    media_type = "audio/x-w64"
    extension = "w64"
    kind = Audio

    format = Soundfont2
    name = "SoundFont 2"
    short_name = "SF2"
    media_type = "audio/soundfont"
    extension = "sf2"
    kind = Audio

    format = SpaceclaimDocument
    name = "SpaceClaim Document"
    short_name = "SCDOC"
    media_type = "model/x-scdoc"
    extension = "scdoc"
    kind = Model

    format = SpssDataFile
    name = "SPSS Data File"
    short_name = "SAV"
    media_type = "application/x-spss-sav"
    extension = "sav"
    kind = Database

    format = Sqlite3
    name = "SQLite 3"
    media_type = "application/vnd.sqlite3"
    extension = "sqlite"
    kind = Database

    format = Squashfs
    name = "Squashfs"
    media_type = "application/vnd.squashfs"
    extension = "squashfs"
    kind = Disk

    format = StandardForTheExchangeOfProductModelData
    name = "Standard for the Exchange of Product model data"
    short_name = "STEP"
    media_type = "model/step"
    extension = "step"
    kind = Model

    format = Starcalc
    name = "StarCalc"
    short_name = "SDC"
    media_type = "application/vnd.stardivision.calc"
    extension = "sdc"
    kind = Spreadsheet

    format = Starchart
    name = "StarChart"
    short_name = "SDS"
    media_type = "application/vnd.stardivision.chart"
    extension = "sds"
    kind = Diagram

    format = Stardraw
    name = "StarDraw"
    short_name = "SDA"
    media_type = "application/vnd.stardivision.draw"
    extension = "sda"
    kind = Image

    format = Starimpress
    name = "StarImpress"
    short_name = "SDD"
    media_type = "application/vnd.stardivision.impress"
    extension = "sdd"
    kind = Presentation

    format = Starmath
    name = "StarMath"
    short_name = "SMF"
    media_type = "application/vnd.stardivision.math"
    extension = "smf"
    kind = Formula

    format = StarviewMetafile
    name = "StarView Metafile"
    short_name = "SVM"
    media_type = "image/x-svm"
    extension = "svm"
    kind = Image

    format = Starwriter
    name = "StarWriter"
    short_name = "SDW"
    media_type = "application/vnd.stardivision.writer"
    extension = "sdw"
    kind = Document

    format = StataDataFile
    name = "Stata Data File"
    short_name = "DTA"
    media_type = "application/x-stata-dta"
    extension = "dta"
    kind = Database

    format = StereolithographyAscii
    name = "StereoLithography ASCII"
    short_name = "STL"
    media_type = "model/stl"
    extension = "stl"
    kind = Model

    format = StereolithographyBinary
    name = "StereoLithography Binary"
    short_name = "STL"
    media_type = "model/stl"
    extension = "stl"
    kind = Model

    format = Stuffit
    name = "StuffIt"
    short_name = "SIT"
    media_type = "application/x-stuffit"
    extension = "sit"
    kind = Archive

    format = StuffitX
    name = "StuffIt X"
    short_name = "SITX"
    media_type = "application/x-stuffitx"
    extension = "sitx"
    kind = Archive

    format = SubStationAlpha
    name = "Sub Station Alpha"
    short_name = "SSA"
    media_type = "text/x-ssa"
    extension = "ass"
    kind = Subtitle

    format = SubripText
    name = "SubRip Text"
    short_name = "SRT"
    media_type = "application/x-subrip"
    extension = "srt"
    kind = Subtitle

    format = SunRaster
    name = "Sun Raster"
    short_name = "RAS"
    media_type = "image/x-sun-raster"
    extension = "ras"
    kind = Image

    format = SymbolicLink
    name = "Symbolic Link"
    short_name = "SYLK"
    media_type = "application/x-sylk"
    extension = "slk"
    kind = Spreadsheet

    format = SynchronizedAccessibleMediaInterchange
    name = "Synchronized Accessible Media Interchange"
    short_name = "SAMI"
    media_type = "application/x-sami"
    extension = "smi"
    kind = Subtitle

    format = TagImageFileFormat
    name = "Tag Image File Format"
    short_name = "TIFF"
    media_type = "image/tiff"
    extension = "tif"
    kind = Image

    format = TapeArchive
    name = "Tape Archive"
    short_name = "tar"
    media_type = "application/x-tar"
    extension = "tar"
    kind = Archive

    format = Tasty
    name = "TASTy"
    media_type = "application/x-tasty"
    extension = "tasty"
    kind = Metadata

    format = ThirdGenerationPartnershipProject
    name = "3rd Generation Partnership Project"
    short_name = "3GP"
    media_type = "video/3gpp"
    extension = "3gp"
    kind = Video

    format = ThirdGenerationPartnershipProject2
    name = "3rd Generation Partnership Project 2"
    short_name = "3G2"
    media_type = "video/3gpp2"
    extension = "3g2"
    kind = Video

    format = ThreeDimensionalManufacturingFormat
    name = "3D Manufacturing Format"
    short_name = "3MF"
    media_type = "model/3mf"
    extension = "3mf"
    kind = Model

    format = ThreeDimensionalStudio
    name = "3D Studio"
    short_name = "3DS"
    media_type = "image/x-3ds"
    extension = "3ds"
    kind = Model

    format = ThreeDsMax
    name = "3ds Max"
    short_name = "MAX"
    media_type = "application/x-max"
    extension = "max"
    kind = Model

    format = TileMapXml
    name = "Tile Map XML"
    short_name = "TMX"
    media_type = "application/x-tiled-tmx"
    extension = "tmx"
    kind = Other

    format = TileSetXml
    name = "Tile Set XML"
    short_name = "TSX"
    media_type = "application/x-tiled-tsx"
    extension = "tsx"
    kind = Other

    format = TimedTextMarkupLanguage
    name = "Timed Text Markup Language"
    short_name = "TTML"
    media_type = "application/ttml+xml"
    extension = "ttml"
    kind = Subtitle

    format = ToolCommandLanguageScript
    name = "Tool Command Language Script"
    short_name = "Tcl"
    media_type = "text/x-tcl"
    extension = "tcl"
    kind = Other

    format = Topojson
    name = "TopoJSON"
    media_type = "application/x-topojson"
    extension = "topojson"
    kind = Geospatial

    format = TrainingCenterXml
    name = "Training Center XML"
    short_name = "TCX"
    media_type = "application/vnd.garmin.tcx+xml"
    extension = "tcx"
    kind = Geospatial

    format = TransportNeutralEncapsulationFormat
    name = "Transport Neutral Encapsulation Format"
    short_name = "TNEF"
    media_type = "application/vnd.ms-tnef"
    extension = "tnef"
    kind = Other

    format = TrueAudio
    name = "True Audio"
    short_name = "TTA"
    media_type = "audio/x-tta"
    extension = "tta"
    kind = Audio

    format = Truetype
    name = "TrueType"
    short_name = "TTF"
    media_type = "font/ttf"
    extension = "ttf"
    kind = Font

    format = TruetypeCollection
    name = "TrueType Collection"
    short_name = "TTC"
    media_type = "font/collection"
    extension = "ttc"
    kind = Font

    format = TruevisionTga
    name = "Truevision TGA"
    short_name = "TGA"
    media_type = "image/x-tga"
    extension = "tga"
    kind = Image

    format = Twinvq
    name = "TwinVQ"
    short_name = "VQF"
    media_type = "audio/x-twinvq"
    extension = "vqf"
    kind = Audio

    format = UltimateSoundtrackerModule
    name = "Ultimate Soundtracker Module"
    short_name = "MOD"
    media_type = "audio/x-mod"
    extension = "mod"
    kind = Audio

    format = UltraTrackerModule
    name = "Ultra Tracker Module"
    short_name = "ULT"
    media_type = "audio/x-ult"
    extension = "ult"
    kind = Audio

    format = UniformOfficeFormatPresentation
    name = "Uniform Office Format Presentation"
    short_name = "UOP"
    media_type = "application/vnd.uof.presentation"
    extension = "uop"
    kind = Presentation

    format = UniformOfficeFormatSpreadsheet
    name = "Uniform Office Format Spreadsheet"
    short_name = "UOS"
    media_type = "application/vnd.uof.spreadsheet"
    extension = "uos"
    kind = Spreadsheet

    format = UniformOfficeFormatText
    name = "Uniform Office Format Text"
    short_name = "UOT"
    media_type = "application/vnd.uof.text"
    extension = "uot"
    kind = Document

    format = Universal3d
    name = "Universal 3D"
    short_name = "U3D"
    media_type = "model/u3d"
    extension = "u3d"
    kind = Model

    format = UniversalSceneDescriptionAscii
    name = "Universal Scene Description ASCII"
    short_name = "USDA"
    media_type = "model/vnd.usda"
    extension = "usda"
    kind = Model

    format = UniversalSceneDescriptionBinary
    name = "Universal Scene Description Binary"
    short_name = "USDC"
    media_type = "model/x-usd"
    extension = "usdc"
    kind = Model

    format = UniversalSceneDescriptionZip
    name = "Universal Scene Description ZIP"
    short_name = "USDZ"
    media_type = "model/vnd.usdz+zip"
    extension = "usdz"
    kind = Model

    format = UniversalSubtitleFormat
    name = "Universal Subtitle Format"
    short_name = "USF"
    media_type = "application/x-usf"
    extension = "usf"
    kind = Subtitle

    format = UnixCompress
    name = "UNIX compress"
    media_type = "application/x-compress"
    extension = "Z"
    kind = Compressed

    format = Vcalendar
    name = "vCalendar"
    short_name = "VCS"
    media_type = "text/x-vcalendar"
    extension = "vcs"
    kind = Other

    format = Vcard
    name = "vCard"
    short_name = "VCF"
    media_type = "text/vcard"
    extension = "vcf"
    kind = Other

    format = VectorQuantizedAnimation
    name = "Vector Quantized Animation"
    short_name = "VQA"
    media_type = "video/x-vqa"
    extension = "vqa"
    kind = Video

    format = VirtualMachineDisk
    name = "Virtual Machine Disk"
    short_name = "VMDK"
    media_type = "application/x-virtualbox-vmdk"
    extension = "vmdk"
    kind = Disk

    format = VirtualRealityModelingLanguage
    name = "Virtual Reality Modeling Language"
    short_name = "VRML"
    media_type = "model/vrml"
    extension = "wrl"
    kind = Model

    format = VirtualboxVirtualDiskImage
    name = "VirtualBox Virtual Disk Image"
    short_name = "VDI"
    media_type = "application/x-virtualbox-vdi"
    extension = "vdi"
    kind = Disk

    format = WaveformAudio
    name = "Waveform Audio"
    short_name = "WAV"
    media_type = "audio/vnd.wave"
    extension = "wav"
    kind = Audio

    format = WavefrontObject
    name = "Wavefront Object"
    short_name = "OBJ"
    media_type = "model/obj"
    extension = "obj"
    kind = Model

    format = Wavpack
    name = "WavPack"
    short_name = "WV"
    media_type = "audio/x-wavpack"
    extension = "wv"
    kind = Audio

    format = WebApplicationArchive
    name = "Web Application Archive"
    short_name = "WAR"
    media_type = "application/java-archive"
    extension = "war"
    kind = Package

    format = WebArchive
    name = "Web ARChive"
    short_name = "WARC"
    media_type = "application/warc"
    extension = "warc"
    kind = Archive

    format = WebOpenFontFormat
    name = "Web Open Font Format"
    short_name = "WOFF"
    media_type = "font/woff"
    extension = "woff"
    kind = Font

    format = WebOpenFontFormat2
    name = "Web Open Font Format 2"
    short_name = "WOFF2"
    media_type = "font/woff2"
    extension = "woff2"
    kind = Font

    format = WebVideoTextTracks
    name = "Web Video Text Tracks"
    short_name = "WebVTT"
    media_type = "text/vtt"
    extension = "vtt"
    kind = Subtitle

    format = WebassemblyBinary
    name = "WebAssembly Binary"
    short_name = "Wasm"
    media_type = "application/wasm"
    extension = "wasm"
    kind = Executable

    format = WebassemblyText
    name = "WebAssembly Text"
    short_name = "WAT"
    media_type = "text/x-wat"
    extension = "wat"
    kind = Other

    format = Webm
    name = "WebM"
    media_type = "video/webm"
    extension = "webm"
    kind = Video

    format = Webp
    name = "WebP"
    media_type = "image/webp"
    extension = "webp"
    kind = Image

    format = WindowsAnimatedCursor
    name = "Windows Animated Cursor"
    short_name = "ANI"
    media_type = "application/x-navi-animation"
    extension = "ani"
    kind = Image

    format = WindowsAppBundle
    name = "Windows App Bundle"
    short_name = "APPXBUNDLE"
    media_type = "application/appxbundle"
    extension = "appxbundle"
    kind = Package

    format = WindowsAppPackage
    name = "Windows App Package"
    short_name = "APPX"
    media_type = "application/appx"
    extension = "appx"
    kind = Package

    format = WindowsBitmap
    name = "Windows Bitmap"
    short_name = "BMP"
    media_type = "image/bmp"
    extension = "bmp"
    kind = Image

    format = WindowsCursor
    name = "Windows Cursor"
    short_name = "CUR"
    media_type = "image/x-win-bitmap"
    extension = "cur"
    kind = Image

    format = WindowsIcon
    name = "Windows Icon"
    short_name = "ICO"
    media_type = "image/vnd.microsoft.icon"
    extension = "ico"
    kind = Image

    format = WindowsImagingFormat
    name = "Windows Imaging Format"
    short_name = "WIM"
    media_type = "application/x-ms-wim"
    extension = "wim"
    kind = Disk

    format = WindowsInstallerPackage
    name = "Windows Installer Package"
    short_name = "MSI"
    media_type = "application/x-msi"
    extension = "msi"
    kind = Package

    format = WindowsMediaAudio
    name = "Windows Media Audio"
    short_name = "WMA"
    media_type = "audio/x-ms-wma"
    extension = "wma"
    kind = Audio

    format = WindowsMediaPlaylist
    name = "Windows Media Playlist"
    short_name = "WPL"
    media_type = "application/vnd.ms-wpl"
    extension = "wpl"
    kind = Playlist

    format = WindowsMediaVideo
    name = "Windows Media Video"
    short_name = "WMV"
    media_type = "video/x-ms-wmv"
    extension = "wmv"
    kind = Video

    format = WindowsMetafile
    name = "Windows Metafile"
    short_name = "WMF"
    media_type = "image/wmf"
    extension = "wmf"
    kind = Image

    format = WindowsRecordedTvShow
    name = "Windows Recorded TV Show"
    short_name = "WTV"
    media_type = "video/x-ms-wtv"
    extension = "wtv"
    kind = Video

    format = WindowsShortcut
    name = "Windows Shortcut"
    short_name = "LNK"
    media_type = "application/x-ms-shortcut"
    extension = "lnk"
    kind = Metadata

    format = WordperfectDocument
    name = "WordPerfect Document"
    short_name = "WPD"
    media_type = "application/vnd.wordperfect"
    extension = "wpd"
    kind = Document

    format = WordperfectGraphics
    name = "WordPerfect Graphics"
    short_name = "WPG"
    media_type = "application/x-wpg"
    extension = "wpg"
    kind = Image

    format = WordperfectMacro
    name = "WordPerfect Macro"
    short_name = "WPM"
    media_type = "application/vnd.wordperfect"
    extension = "wpm"
    kind = Other

    format = WordperfectPresentations
    name = "WordPerfect Presentations"
    short_name = "SHW"
    media_type = "application/vnd.wordperfect"
    extension = "shw"
    kind = Presentation

    format = XBitmap
    name = "X BitMap"
    short_name = "XBM"
    media_type = "image/x-xbitmap"
    extension = "xbm"
    kind = Image

    format = XFile
    name = "X File"
    media_type = "application/directx"
    extension = "x"
    kind = Model

    format = XPixmap
    name = "X PixMap"
    short_name = "XPM"
    media_type = "image/x-xpixmap"
    extension = "xpm"
    kind = Image

    format = Xbox360Executable
    name = "Xbox 360 Executable"
    short_name = "XEX"
    media_type = "application/x-xbox360-executable"
    extension = "xex"
    kind = Executable

    format = XboxExecutable
    name = "Xbox Executable"
    short_name = "XBE"
    media_type = "application/x-xbox-executable"
    extension = "xbe"
    kind = Executable

    format = Xcf
    name = "XCF"
    media_type = "image/x-xcf"
    extension = "xcf"
    kind = Image

    format = XmlLocalizationInterchangeFileFormat
    name = "XML Localization Interchange File Format"
    short_name = "XLIFF"
    media_type = "application/xliff+xml"
    extension = "xlf"
    kind = Other

    format = XmlSchemaDefinition
    name = "XML Schema Definition"
    short_name = "XSD"
    media_type = "application/xml"
    extension = "xsd"
    kind = Other

    format = XmlShareablePlaylistFormat
    name = "XML Shareable Playlist Format"
    short_name = "XSPF"
    media_type = "application/xspf+xml"
    extension = "xspf"
    kind = Playlist

    format = Xpinstall
    name = "XPInstall"
    short_name = "XPI"
    media_type = "application/x-xpinstall"
    extension = "xpi"
    kind = Package

    format = XslTransformations
    name = "XSL Transformations"
    short_name = "XSLT"
    media_type = "application/xslt+xml"
    extension = "xsl"
    kind = Other

    format = Xwma
    name = "xWMA"
    media_type = "audio/x-xwma"
    extension = "xwma"
    kind = Audio

    format = Xz
    name = "XZ"
    media_type = "application/x-xz"
    extension = "xz"
    kind = Compressed

    format = Zip
    name = "ZIP"
    media_type = "application/zip"
    extension = "zip"
    kind = Archive

    format = Zoo
    name = "zoo"
    media_type = "application/x-zoo"
    extension = "zoo"
    kind = Archive

    format = Zpaq
    name = "ZPAQ"
    media_type = "application/x-zpaq"
    extension = "zpaq"
    kind = Archive

    format = Zstandard
    name = "Zstandard"
    short_name = "zstd"
    media_type = "application/zstd"
    extension = "zst"
    kind = Compressed
}
