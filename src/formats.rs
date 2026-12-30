//! Declarative definitions of all supported file formats, listed in alphabetical order.
//!
//! They are written in [Rusty Object Notation (RON)](https://github.com/ron-rs/ron), as a map from
//! each [`FileFormat`] variant to the format's full name, optional short name, media type, common
//! file extension, [`Kind`](`crate::Kind`), and signatures. The [`formats!`] macro consumes them to
//! generate the [`FileFormat`] enum and its methods.
//!
//! # Rules
//!
//! The following rules govern every entry in this file. They ensure consistency, traceability, and
//! correctness as the database grows. Uniqueness is only guaranteed on the enum variant itself —
//! all other fields reflect the real world as-is, collisions included.
//!
//! ## Variant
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
//!
//! ## Signatures (`signatures`)
//!
//! Bytes that identify the format. One signature of the list is enough to match: either the bytes
//! at the beginning of the data, or a map from offsets to the bytes that the data must all hold
//! there, or must not hold there if they are inside `Not`.
//!
//! Words are written in letters, and other bytes in hexadecimal (`b"AMF\x01"`). The signatures of a
//! format are sorted by offset, then by bytes.
//!
//! When the signatures of several formats match, the longest one wins, because it is more specific,
//! which reduces the risk of false positives. The length of the bytes inside `Not` does not count.
//! The few signatures that are not in the first page of the data are matched after all the others,
//! whatever their length, to spare reading other pages.
//!
//! If only a reader can tell the format, the field is omitted, as for the text formats whose
//! beginning varies, such as the ones based on JSON and XML.

formats! {
    Abiword: (
        name: "AbiWord",
        short_name: "ABW",
        media_type: "application/x-abiword",
        extension: "abw",
        kind: Document,
    ),

    AbiwordTemplate: (
        name: "AbiWord Template",
        short_name: "AWT",
        media_type: "application/x-abiword-template",
        extension: "awt",
        kind: Document,
    ),

    Ac3d: (
        name: "AC3D",
        media_type: "model/x-ac3d",
        extension: "ac",
        kind: Model,
        signatures: [
            b"AC3Db\n",
            b"AC3Db\r\n",
            b"AC3Dc\n",
            b"AC3Dc\r\n",
        ],
    ),

    Ace: (
        name: "ACE",
        media_type: "application/x-ace-compressed",
        extension: "ace",
        kind: Archive,
        signatures: [{ 7: b"**ACE**" }],
    ),

    ActionsMediaVideo: (
        name: "Actions Media Video",
        short_name: "AMV",
        media_type: "video/x-amv",
        extension: "amv",
        kind: Video,
        signatures: [{ 0: b"RIFF", 8: b"AMV " }],
    ),

    Activemime: (
        name: "ActiveMime",
        short_name: "MSO",
        media_type: "application/x-mso",
        extension: "mso",
        kind: Other,
        signatures: [b"ActiveMime\0\0"],
    ),

    AdaptiveMultiRate: (
        name: "Adaptive Multi-Rate",
        short_name: "AMR",
        media_type: "audio/amr",
        extension: "amr",
        kind: Audio,
        signatures: [b"#!AMR"],
    ),

    AdaptiveScalableTextureCompression: (
        name: "Adaptive Scalable Texture Compression",
        short_name: "ASTC",
        media_type: "image/astc",
        extension: "astc",
        kind: Image,
        signatures: [b"\x13\xAB\xA1\x5C"],
    ),

    AdditiveManufacturingFileFormat: (
        name: "Additive Manufacturing File Format",
        short_name: "AMF",
        media_type: "application/x-amf",
        extension: "amf",
        kind: Model,
    ),

    AdobeFontMetrics: (
        name: "Adobe Font Metrics",
        short_name: "AFM",
        media_type: "application/x-font-afm",
        extension: "afm",
        kind: Font,
        signatures: [
            b"StartFontMetrics\t",
            b"StartFontMetrics ",
        ],
    ),

    AdobeIllustratorArtwork: (
        name: "Adobe Illustrator Artwork",
        short_name: "AI",
        media_type: "application/vnd.adobe.illustrator",
        extension: "ai",
        kind: Image,
    ),

    AdobeIndesignDocument: (
        name: "Adobe InDesign Document",
        short_name: "INDD",
        media_type: "application/x-indesign",
        extension: "indd",
        kind: Document,
        signatures: [b"\x06\x06\xED\xF5\xD8\x1D\x46\xE5\xBD\x31\xEF\xE7\xFE\x74\xB7\x1DDOCUMENT"],
    ),

    AdobeIntegratedRuntime: (
        name: "Adobe Integrated Runtime",
        short_name: "AIR",
        media_type: "application/vnd.adobe.air-application-installer-package+zip",
        extension: "air",
        kind: Package,
    ),

    AdobePhotoshopDocument: (
        name: "Adobe Photoshop Document",
        short_name: "PSD",
        media_type: "image/vnd.adobe.photoshop",
        extension: "psd",
        kind: Image,
        signatures: [b"8BPS"],
    ),

    AdobePhotoshopLargeDocument: (
        name: "Adobe Photoshop Large Document",
        short_name: "PSB",
        media_type: "image/vnd.adobe.photoshop",
        extension: "psb",
        kind: Image,
        signatures: [b"8BPS\0\x02"],
    ),

    AdvancedAudioCoding: (
        name: "Advanced Audio Coding",
        short_name: "AAC",
        media_type: "audio/aac",
        extension: "aac",
        kind: Audio,
        signatures: [
            b"\xFF\xF0",
            b"\xFF\xF1",
            b"\xFF\xF8",
            b"\xFF\xF9",
        ],
    ),

    AdvancedModuleFormat: (
        name: "Advanced Module Format",
        short_name: "AMF",
        media_type: "audio/x-amf",
        extension: "amf",
        kind: Audio,
        signatures: [
            b"AMF\x01",
            b"AMF\x08",
            { 0: b"AMF\x09", 35: b"\x00" },
            { 0: b"AMF\x0A", 35: b"\x00" },
            b"AMF\x0B",
            b"AMF\x0C",
            { 0: b"AMF\x0D", 35: b"\x00" },
            b"AMF\x0E",
        ],
    ),

    AdvancedStreamRedirector: (
        name: "Advanced Stream Redirector",
        short_name: "ASX",
        media_type: "application/x-ms-asx",
        extension: "asx",
        kind: Playlist,
    ),

    AdvancedSystemsFormat: (
        name: "Advanced Systems Format",
        short_name: "ASF",
        media_type: "application/vnd.ms-asf",
        extension: "asf",
        kind: Other,
        signatures: [b"\x30\x26\xB2\x75\x8E\x66\xCF\x11\xA6\xD9\x00\xAA\x00\x62\xCE\x6C"],
    ),

    AdvancedVideoCoding: (
        name: "Advanced Video Coding",
        short_name: "H.264",
        media_type: "video/H264",
        extension: "h264",
        kind: Video,
    ),

    Age: (
        name: "age",
        media_type: "application/vnd.age",
        extension: "age",
        kind: Other,
        signatures: [
            b"-----BEGIN AGE ENCRYPTED FILE-----",
            b"age-encryption.org/",
        ],
    ),

    Alz: (
        name: "ALZ",
        media_type: "application/x-alz",
        extension: "alz",
        kind: Archive,
        signatures: [b"ALZ\x01"],
    ),

    AmiPro: (
        name: "Ami Pro",
        short_name: "SAM",
        media_type: "application/x-amipro",
        extension: "sam",
        kind: Document,
        signatures: [b"[ver]\r\n\t"],
    ),

    AmigaDiskFile: (
        name: "Amiga Disk File",
        short_name: "ADF",
        media_type: "application/x-amiga-disk-format",
        extension: "adf",
        kind: Disk,
        signatures: [
            b"DOS\0",
            b"DOS\x01",
            b"DOS\x02",
            b"DOS\x03",
            b"DOS\x04",
            b"DOS\x05",
            b"DOS\x06",
            b"DOS\x07",
        ],
    ),

    AndroidAppBundle: (
        name: "Android App Bundle",
        short_name: "AAB",
        media_type: "application/vnd.android.app-bundle",
        extension: "aab",
        kind: Package,
    ),

    AndroidBinaryXml: (
        name: "Android Binary XML",
        short_name: "AXML",
        media_type: "application/vnd.android.axml",
        extension: "xml",
        kind: Other,
        signatures: [b"\x03\x00\x08\x00"],
    ),

    AndroidPackage: (
        name: "Android Package",
        short_name: "APK",
        media_type: "application/vnd.android.package-archive",
        extension: "apk",
        kind: Package,
    ),

    AndroidResourceTable: (
        name: "Android Resource Table",
        short_name: "ARSC",
        media_type: "application/x-arsc",
        extension: "arsc",
        kind: Other,
        signatures: [b"\x02\x00\x0C\x00"],
    ),

    AnimatedPortableNetworkGraphics: (
        name: "Animated Portable Network Graphics",
        short_name: "APNG",
        media_type: "image/apng",
        extension: "apng",
        kind: Image,
        signatures: [
            { 0: b"\x89PNG\r\n\x1A\n", 37: b"acTL" },
            { 0: b"\x89PNG\r\n\x1A\n", 58: b"acTL" },
        ],
    ),

    ApacheArrowIpcFile: (
        name: "Apache Arrow IPC File",
        short_name: "Arrow",
        media_type: "application/vnd.apache.arrow.file",
        extension: "arrow",
        kind: Database,
        signatures: [b"ARROW1"],
    ),

    ApacheAvro: (
        name: "Apache Avro",
        short_name: "Avro",
        media_type: "application/vnd.apache.avro",
        extension: "avro",
        kind: Database,
        signatures: [b"Obj\x01"],
    ),

    ApacheOrc: (
        name: "Apache ORC",
        short_name: "ORC",
        media_type: "application/x-orc",
        extension: "orc",
        kind: Database,
    ),

    ApacheParquet: (
        name: "Apache Parquet",
        short_name: "Parquet",
        media_type: "application/vnd.apache.parquet",
        extension: "parquet",
        kind: Database,
        signatures: [b"PAR1"],
    ),

    Appimage: (
        name: "AppImage",
        media_type: "application/vnd.appimage",
        extension: "AppImage",
        kind: Package,
        signatures: [
            { 0: b"\x7FELF", 8: b"AI\x01\0\0\0\0\0" },
            { 0: b"\x7FELF", 8: b"AI\x02\0\0\0\0\0" },
        ],
    ),

    AppleDiskImage: (
        name: "Apple Disk Image",
        short_name: "DMG",
        media_type: "application/x-apple-diskimage",
        extension: "dmg",
        kind: Disk,
        signatures: [b"encrcdsa"],
    ),

    AppleIbooks: (
        name: "Apple iBooks",
        short_name: "iBooks",
        media_type: "application/x-ibooks+zip",
        extension: "ibooks",
        kind: Ebook,
    ),

    AppleIconImage: (
        name: "Apple Icon Image",
        short_name: "icns",
        media_type: "image/x-icns",
        extension: "icns",
        kind: Image,
        signatures: [b"icns"],
    ),

    AppleItunesAudio: (
        name: "Apple iTunes Audio",
        short_name: "M4A",
        media_type: "audio/mp4",
        extension: "m4a",
        kind: Audio,
        signatures: [{ 4: b"ftypM4A" }],
    ),

    AppleItunesAudiobook: (
        name: "Apple iTunes Audiobook",
        short_name: "M4B",
        media_type: "audio/mp4",
        extension: "m4b",
        kind: Audio,
        signatures: [{ 4: b"ftypM4B" }],
    ),

    AppleItunesProtectedAudio: (
        name: "Apple iTunes Protected Audio",
        short_name: "M4P",
        media_type: "audio/mp4",
        extension: "m4p",
        kind: Audio,
        signatures: [{ 4: b"ftypM4P" }],
    ),

    AppleItunesVideo: (
        name: "Apple iTunes Video",
        short_name: "M4V",
        media_type: "video/mp4",
        extension: "m4v",
        kind: Video,
        signatures: [{ 4: b"ftypM4V" }],
    ),

    AppleKeynote: (
        name: "Apple Keynote",
        short_name: "Keynote",
        media_type: "application/vnd.apple.keynote",
        extension: "key",
        kind: Presentation,
    ),

    AppleNumbers: (
        name: "Apple Numbers",
        short_name: "Numbers",
        media_type: "application/vnd.apple.numbers",
        extension: "numbers",
        kind: Spreadsheet,
    ),

    ApplePages: (
        name: "Apple Pages",
        short_name: "Pages",
        media_type: "application/vnd.apple.pages",
        extension: "pages",
        kind: Document,
    ),

    AppleQuicktime: (
        name: "Apple QuickTime",
        short_name: "MOV",
        media_type: "video/quicktime",
        extension: "mov",
        kind: Video,
        signatures: [
            { 0: b"\x00", 4: b"free" },
            { 0: b"\x00", 4: b"pnot" },
            { 0: b"\x00", 4: b"skip" },
            { 0: b"\x00", 4: b"wide" },
            { 4: b"ftypqt" },
            { 4: b"mdat" },
            { 4: b"moov" },
        ],
    ),

    Appledouble: (
        name: "AppleDouble",
        media_type: "application/applefile",
        extension: "adf",
        kind: Metadata,
        signatures: [
            b"\x00\x05\x16\x07\x00\x01\x00\x00",
            b"\x00\x05\x16\x07\x00\x02\x00\x00",
        ],
    ),

    Applesingle: (
        name: "AppleSingle",
        media_type: "application/applefile",
        extension: "as",
        kind: Other,
        signatures: [
            b"\x00\x05\x16\x00\x00\x01\x00\x00",
            b"\x00\x05\x16\x00\x00\x02\x00\x00",
        ],
    ),

    Appleworks: (
        name: "AppleWorks",
        short_name: "CWK",
        media_type: "application/x-appleworks",
        extension: "cwk",
        kind: Document,
        signatures: [
            { 0: b"\x01", 4: b"BOBO" },
            { 0: b"\x02", 4: b"BOBO" },
            { 0: b"\x03", 4: b"BOBO" },
            { 0: b"\x04", 4: b"BOBO" },
            { 0: b"\x05", 4: b"BOBO" },
            { 0: b"\x06", 4: b"BOBO" },
        ],
    ),

    Ar: (
        name: "ar",
        media_type: "application/x-archive",
        extension: "a",
        kind: Archive,
        signatures: [
            b"!<arch>",
            b"!<thin>",
        ],
    ),

    ArbitraryBinaryData: (
        name: "Arbitrary Binary Data",
        short_name: "BIN",
        media_type: "application/octet-stream",
        extension: "bin",
        kind: Other,
    ),

    Arc: (
        name: "ARC",
        media_type: "application/x-arc",
        extension: "arc",
        kind: Archive,
    ),

    ArchivedByRobertJung: (
        name: "Archived by Robert Jung",
        short_name: "ARJ",
        media_type: "application/x-arj",
        extension: "arj",
        kind: Archive,
        signatures: [{ 0: b"\x60\xEA", 10: b"\x02" }],
    ),

    ArcinfoInterchangeFile: (
        name: "ArcInfo Interchange File",
        short_name: "E00",
        media_type: "application/x-e00",
        extension: "e00",
        kind: Geospatial,
        signatures: [
            b"EXP  0 ",
            b"EXP  1 ",
        ],
    ),

    AsciiSceneExport: (
        name: "ASCII Scene Export",
        short_name: "ASE",
        media_type: "model/x-ase",
        extension: "ase",
        kind: Model,
        signatures: [b"*3DSMAX_ASCIIEXPORT"],
    ),

    AsylumMusicFormat: (
        name: "ASYLUM Music Format",
        short_name: "AMF",
        media_type: "audio/x-amf",
        extension: "amf",
        kind: Audio,
        signatures: [b"ASYLUM Music Format V1.0\0"],
    ),

    Atari7800Rom: (
        name: "Atari 7800 ROM",
        short_name: "A78",
        media_type: "application/x-atari-7800-rom",
        extension: "a78",
        kind: Rom,
        signatures: [{ 1: b"ATARI7800" }],
    ),

    Atom: (
        name: "Atom",
        media_type: "application/atom+xml",
        extension: "atom",
        kind: Other,
    ),

    Au: (
        name: "AU",
        media_type: "audio/basic",
        extension: "au",
        kind: Audio,
        signatures: [b".snd"],
    ),

    AudibleAudio: (
        name: "Audible Audio",
        short_name: "AA",
        media_type: "audio/x-pn-audibleaudio",
        extension: "aa",
        kind: Audio,
        signatures: [{ 4: b"\x57\x90\x75\x36" }],
    ),

    AudioCodec3: (
        name: "Audio Codec 3",
        short_name: "AC-3",
        media_type: "audio/ac3",
        extension: "ac3",
        kind: Audio,
        signatures: [b"\x0B\x77"],
    ),

    AudioCodec4: (
        name: "Audio Codec 4",
        short_name: "AC-4",
        media_type: "audio/ac4",
        extension: "ac4",
        kind: Audio,
    ),

    AudioInterchangeFileFormat: (
        name: "Audio Interchange File Format",
        short_name: "AIFF",
        media_type: "audio/x-aiff",
        extension: "aiff",
        kind: Audio,
        signatures: [
            { 0: b"FORM", 8: b"AIFC" },
            { 0: b"FORM", 8: b"AIFF" },
        ],
    ),

    AudioVideoInterleave: (
        name: "Audio Video Interleave",
        short_name: "AVI",
        media_type: "video/x-msvideo",
        extension: "avi",
        kind: Video,
        signatures: [{ 0: b"RIFF", 8: b"AVI " }],
    ),

    AudioVisualResearch: (
        name: "Audio Visual Research",
        short_name: "AVR",
        media_type: "audio/x-avr",
        extension: "avr",
        kind: Audio,
        signatures: [b"2BIT"],
    ),

    AutocadDrawing: (
        name: "AutoCAD Drawing",
        short_name: "DWG",
        media_type: "image/vnd.dwg",
        extension: "dwg",
        kind: Model,
        signatures: [
            b"AC1.",
            b"AC10",
            b"AC2.",
            b"MC0.",
        ],
    ),

    Autodesk123d: (
        name: "Autodesk 123D",
        short_name: "123DX",
        media_type: "model/x-123dx",
        extension: "123dx",
        kind: Model,
    ),

    AutodeskAlias: (
        name: "Autodesk Alias",
        short_name: "WIRE",
        media_type: "model/x-wire",
        extension: "wire",
        kind: Model,
        signatures: [
            b"\x8FStudioPacketFile",
            { 12: b"Alias PowerAnimator" },
            { 12: b"Alias Studio" },
        ],
    ),

    AutodeskAnimator: (
        name: "Autodesk Animator",
        short_name: "FLI",
        media_type: "video/x-fli",
        extension: "fli",
        kind: Video,
        signatures: [{ 4: b"\x11\xAF" }],
    ),

    AutodeskAnimatorPro: (
        name: "Autodesk Animator Pro",
        short_name: "FLC",
        media_type: "video/x-flc",
        extension: "flc",
        kind: Video,
        signatures: [{ 4: b"\x12\xAF" }],
    ),

    AutodeskInventorAssembly: (
        name: "Autodesk Inventor Assembly",
        short_name: "IAM",
        media_type: "model/x-autodesk-iam",
        extension: "iam",
        kind: Model,
    ),

    AutodeskInventorDrawing: (
        name: "Autodesk Inventor Drawing",
        short_name: "IDW",
        media_type: "model/x-autodesk-idw",
        extension: "idw",
        kind: Model,
    ),

    AutodeskInventorPart: (
        name: "Autodesk Inventor Part",
        short_name: "IPT",
        media_type: "model/x-autodesk-ipt",
        extension: "ipt",
        kind: Model,
    ),

    AutodeskInventorPresentation: (
        name: "Autodesk Inventor Presentation",
        short_name: "IPN",
        media_type: "model/x-autodesk-ipn",
        extension: "ipn",
        kind: Model,
    ),

    Av1ImageFileFormat: (
        name: "AV1 Image File Format",
        short_name: "AVIF",
        media_type: "image/avif",
        extension: "avif",
        kind: Image,
        signatures: [
            { 4: b"ftypavif" },
            { 4: b"ftypmif1", 16: b"avif" },
            { 4: b"ftypmif1", 20: b"avif" },
            { 4: b"ftypmif1", 24: b"avif" },
            { 4: b"ftypmif3avif" },
        ],
    ),

    Av1ImageFileFormatSequence: (
        name: "AV1 Image File Format Sequence",
        short_name: "AVIFS",
        media_type: "image/avif",
        extension: "avif",
        kind: Image,
        signatures: [{ 4: b"ftypavis" }],
    ),

    BasisUniversal: (
        name: "Basis Universal",
        short_name: "Basis",
        media_type: "image/x-basis",
        extension: "basis",
        kind: Image,
        signatures: [b"sB\x13\0\x4D\0"],
    ),

    BathymetricAttributedGrid: (
        name: "Bathymetric Attributed Grid",
        short_name: "BAG",
        media_type: "application/x-bag",
        extension: "bag",
        kind: Geospatial,
    ),

    BdavMpeg2TransportStream: (
        name: "BDAV MPEG-2 Transport Stream",
        short_name: "M2TS",
        media_type: "video/mp2t",
        extension: "m2ts",
        kind: Video,
        signatures: [{ 4: b"\x47", 196: b"\x47", 388: b"\x47" }],
    ),

    BetterPortableGraphics: (
        name: "Better Portable Graphics",
        short_name: "BPG",
        media_type: "image/bpg",
        extension: "bpg",
        kind: Image,
        signatures: [b"BPG\xFB"],
    ),

    BinaryCafeStream: (
        name: "Binary Cafe Stream",
        short_name: "BFSTM",
        media_type: "audio/x-bfstm",
        extension: "bfstm",
        kind: Audio,
        signatures: [
            b"FSTM\xFE\xFF",
            b"FSTM\xFF\xFE",
        ],
    ),

    BinaryCtrStream: (
        name: "Binary CTR Stream",
        short_name: "BCSTM",
        media_type: "audio/x-bcstm",
        extension: "bcstm",
        kind: Audio,
        signatures: [b"CSTM\xFF\xFE"],
    ),

    BinaryRevolutionStream: (
        name: "Binary Revolution Stream",
        short_name: "BRSTM",
        media_type: "audio/x-brstm",
        extension: "brstm",
        kind: Audio,
        signatures: [b"RSTM\xFE\xFF"],
    ),

    Binhex: (
        name: "BinHex",
        short_name: "HQX",
        media_type: "application/mac-binhex40",
        extension: "hqx",
        kind: Archive,
        signatures: [b"(This file must be converted with BinHex"],
    ),

    Bink2: (
        name: "Bink 2",
        short_name: "BK2",
        media_type: "video/vnd.radgamettools.bink",
        extension: "bk2",
        kind: Video,
        signatures: [
            b"KB2a",
            b"KB2d",
            b"KB2f",
            b"KB2g",
            b"KB2h",
            b"KB2i",
            b"KB2j",
            b"KB2k",
            b"KB2m",
            b"KB2n",
        ],
    ),

    BinkVideo: (
        name: "Bink Video",
        short_name: "BIK",
        media_type: "video/vnd.radgamettools.bink",
        extension: "bik",
        kind: Video,
        signatures: [
            b"BIKb",
            b"BIKd",
            b"BIKf",
            b"BIKg",
            b"BIKh",
            b"BIKi",
            b"BIKk",
        ],
    ),

    BiovisionHierarchy: (
        name: "Biovision Hierarchy",
        short_name: "BVH",
        media_type: "model/x-bvh",
        extension: "bvh",
        kind: Model,
        signatures: [
            b"HIERARCHY\nROOT",
            b"HIERARCHY\r\nROOT",
        ],
    ),

    Bittorrent: (
        name: "BitTorrent",
        short_name: "torrent",
        media_type: "application/x-bittorrent",
        extension: "torrent",
        kind: Metadata,
        signatures: [
            b"d10:created by",
            b"d13:announce-list",
            b"d13:creation date",
            b"d4:info",
            b"d7:comment",
            b"d8:announce",
            b"d8:encoding",
            b"d8:url-list",
        ],
    ),

    Blender: (
        name: "Blender",
        short_name: "BLEND",
        media_type: "application/x-blender",
        extension: "blend",
        kind: Model,
        signatures: [b"BLENDER"],
    ),

    Blitz3d: (
        name: "Blitz3D",
        short_name: "B3D",
        media_type: "model/x-b3d",
        extension: "b3d",
        kind: Model,
        signatures: [{ 0: b"BB3D", 9: b"\x00\x00\x00" }],
    ),

    BlizzardPicture: (
        name: "Blizzard Picture",
        short_name: "BLP",
        media_type: "image/x-blp",
        extension: "blp",
        kind: Image,
        signatures: [
            b"BLP1\0\0\0\0",
            b"BLP1\x01\0\0\0",
            b"BLP2\x01\0\0\0",
        ],
    ),

    BmfontAscii: (
        name: "BMFont ASCII",
        short_name: "FNT",
        media_type: "application/x-angelcode-bmfont",
        extension: "fnt",
        kind: Font,
        signatures: [b"info face="],
    ),

    BmfontBinary: (
        name: "BMFont Binary",
        short_name: "FNT",
        media_type: "application/x-angelcode-bmfont",
        extension: "fnt",
        kind: Font,
        signatures: [b"BMF\x03"],
    ),

    BroadBandEbook: (
        name: "Broad Band eBook",
        short_name: "BBeB",
        media_type: "application/x-sony-bbeb",
        extension: "lrf",
        kind: Ebook,
        signatures: [b"L\0R\0F\0\0\0"],
    ),

    BsbNauticalChart: (
        name: "BSB Nautical Chart",
        short_name: "KAP",
        media_type: "application/x-bsb",
        extension: "kap",
        kind: Geospatial,
    ),

    Bzip: (
        name: "bzip",
        short_name: "BZ",
        media_type: "application/x-bzip",
        extension: "bz",
        kind: Compressed,
        signatures: [b"BZ0"],
    ),

    Bzip2: (
        name: "bzip2",
        short_name: "BZ2",
        media_type: "application/x-bzip2",
        extension: "bz2",
        kind: Compressed,
        signatures: [
            { 0: b"BZh", 4: b"\x17\x72\x45\x38\x50\x90" },
            { 0: b"BZh", 4: b"1AY&SY" },
        ],
    ),

    Bzip3: (
        name: "BZip3",
        short_name: "BZ3",
        media_type: "application/vnd.bzip3",
        extension: "bz3",
        kind: Compressed,
        signatures: [b"BZ3v1"],
    ),

    Cabinet: (
        name: "Cabinet",
        short_name: "CAB",
        media_type: "application/vnd.ms-cab-compressed",
        extension: "cab",
        kind: Archive,
        signatures: [
            b"ISc(",
            b"MSCF",
        ],
    ),

    CaligariTruespace: (
        name: "Caligari trueSpace",
        short_name: "COB",
        media_type: "model/x-cob",
        extension: "cob",
        kind: Model,
        signatures: [b"Caligari V00.01"],
    ),

    CanonRaw: (
        name: "Canon RAW",
        short_name: "CRW",
        media_type: "image/x-canon-crw",
        extension: "crw",
        kind: Image,
        signatures: [b"II\x1A\0\0\0HEAPCCDR"],
    ),

    CanonRaw2: (
        name: "Canon RAW 2",
        short_name: "CR2",
        media_type: "image/x-canon-cr2",
        extension: "cr2",
        kind: Image,
        signatures: [
            { 0: b"II\x2A\0", 8: b"CR" },
            { 0: b"MM\0\x2A", 8: b"CR" },
        ],
    ),

    CanonRaw3: (
        name: "Canon RAW 3",
        short_name: "CR3",
        media_type: "image/x-canon-cr3",
        extension: "cr3",
        kind: Image,
        signatures: [{ 4: b"ftypcrx" }],
    ),

    CdAudio: (
        name: "CD Audio",
        short_name: "CDA",
        media_type: "application/x-cdf",
        extension: "cda",
        kind: Metadata,
        signatures: [{ 0: b"RIFF", 8: b"CDDAfmt " }],
    ),

    ChemdrawExchange: (
        name: "ChemDraw Exchange",
        short_name: "CDX",
        media_type: "chemical/x-cdx",
        extension: "cdx",
        kind: Diagram,
        signatures: [b"VjCD0100"],
    ),

    ChemicalMarkupLanguage: (
        name: "Chemical Markup Language",
        short_name: "CML",
        media_type: "chemical/x-cml",
        extension: "cml",
        kind: Model,
    ),

    Cinema4d: (
        name: "Cinema 4D",
        short_name: "C4D",
        media_type: "model/x-c4d",
        extension: "c4d",
        kind: Model,
        signatures: [{ 1: b"C4DC4D6" }],
    ),

    Cineon: (
        name: "Cineon",
        short_name: "CIN",
        media_type: "image/x-cineon",
        extension: "cin",
        kind: Image,
        signatures: [
            b"\x80\x2A\x5F\xD7",
            b"\xD7\x5F\x2A\x80",
        ],
    ),

    CircuitDiagramDocument: (
        name: "Circuit Diagram Document",
        short_name: "CDDX",
        media_type: "application/vnd.circuitdiagram.document.main+xml",
        extension: "cddx",
        kind: Diagram,
    ),

    ClojureScript: (
        name: "Clojure Script",
        media_type: "text/x-clojure",
        extension: "clj",
        kind: Other,
        signatures: [
            b"#!/usr/bin/clj",
            b"#!/usr/bin/clojure",
            b"#!/usr/bin/env clj",
            b"#!/usr/bin/env clojure",
            b"#!/usr/local/bin/clj",
            b"#!/usr/local/bin/clojure",
        ],
    ),

    CollaborativeDesignActivity: (
        name: "Collaborative Design Activity",
        short_name: "COLLADA",
        media_type: "model/vnd.collada+xml",
        extension: "dae",
        kind: Model,
    ),

    Commodore64Cartridge: (
        name: "Commodore 64 Cartridge",
        short_name: "CRT",
        media_type: "application/x-commodore-crt",
        extension: "crt",
        kind: Rom,
        signatures: [b"C64 CARTRIDGE"],
    ),

    Commodore64Program: (
        name: "Commodore 64 Program",
        short_name: "PRG",
        media_type: "application/x-commodore-exec",
        extension: "prg",
        kind: Executable,
        signatures: [{ 0: b"\x01\x08", 6: b"\x9E" }],
    ),

    CommonDataFormat: (
        name: "Common Data Format",
        short_name: "CDF",
        media_type: "application/x-cdf",
        extension: "cdf",
        kind: Other,
        signatures: [
            b"\xCD\xF2\x60\x02\x00\x00\xFF\xFF",
            b"\xCD\xF2\x60\x02\xCC\xCC\x00\x01",
            b"\xCD\xF3\x00\x01\x00\x00\xFF\xFF",
            b"\xCD\xF3\x00\x01\xCC\xCC\x00\x01",
        ],
    ),

    CommonObjectFileFormat: (
        name: "Common Object File Format",
        short_name: "COFF",
        media_type: "application/x-coff",
        extension: "obj",
        kind: Executable,
        signatures: [
            { 0: b"\x00\x02", 16: b"\x00\x00" },
            { 0: b"\x4C\x01", 16: b"\x00\x00" },
            { 0: b"\x4C\x01", 16: b"\x1C\x00" },
            { 0: b"\x64\x86", 16: b"\x00\x00" },
            { 0: b"\x64\xAA", 16: b"\x00\x00" },
        ],
    ),

    CompoundFileBinary: (
        name: "Compound File Binary",
        short_name: "CFB",
        media_type: "application/x-cfb",
        extension: "cfb",
        kind: Other,
        signatures: [b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"],
    ),

    ComputerGraphicsMetafile: (
        name: "Computer Graphics Metafile",
        short_name: "CGM",
        media_type: "image/cgm",
        extension: "cgm",
        kind: Image,
        signatures: [
            b"BEGMF ",
            b"BegMF ",
            b"begmf ",
        ],
    ),

    CoreAudioFormat: (
        name: "Core Audio Format",
        short_name: "CAF",
        media_type: "audio/x-caf",
        extension: "caf",
        kind: Audio,
        signatures: [b"caff\0\x01"],
    ),

    CorelPresentations: (
        name: "Corel Presentations",
        short_name: "SHW",
        media_type: "application/x-corelpresentations",
        extension: "shw",
        kind: Presentation,
        signatures: [
            { 0: b"\xFFWPC", 8: b"\x0F\x0F" },
            { 0: b"\xFFWPC", 8: b"\x0F\x10" },
        ],
    ),

    CorelPresentations7: (
        name: "Corel Presentations 7",
        short_name: "SHW",
        media_type: "application/x-corelpresentations",
        extension: "shw",
        kind: Presentation,
    ),

    CoreldrawDrawing: (
        name: "CorelDRAW Drawing",
        short_name: "CDR",
        media_type: "application/vnd.corel-draw",
        extension: "cdr",
        kind: Image,
        signatures: [
            { 0: b"RIFF", 8: b"CDR", 11: Not(b"X") },
            { 0: b"RIFF", 8: b"cdr" },
        ],
    ),

    Cpio: (
        name: "cpio",
        media_type: "application/x-cpio",
        extension: "cpio",
        kind: Archive,
        signatures: [
            b"070701",
            b"070702",
            b"070707",
            { 0: b"070727", 30: b"m" },
            b"\x71\xC7",
            b"\xC7\x71",
        ],
    ),

    Cramfs: (
        name: "Cramfs",
        media_type: "application/x-cramfs",
        extension: "cramfs",
        kind: Disk,
        signatures: [
            { 0: b"\x28\xCD\x3D\x45", 16: b"Compressed ROMFS" },
            { 0: b"\x45\x3D\xCD\x28", 16: b"Compressed ROMFS" },
        ],
    ),

    CreativeVoice: (
        name: "Creative Voice",
        short_name: "VOC",
        media_type: "audio/x-voc",
        extension: "voc",
        kind: Audio,
        signatures: [b"Creative Voice File\x1A\x1A\0"],
    ),

    DalvikExecutable: (
        name: "Dalvik Executable",
        short_name: "DEX",
        media_type: "application/x-dex",
        extension: "dex",
        kind: Executable,
        signatures: [{ 0: b"dex\n", 7: b"\x00" }],
    ),

    DataForkSuitcase: (
        name: "Data Fork Suitcase",
        short_name: "DFONT",
        media_type: "application/x-dfont",
        extension: "dfont",
        kind: Font,
    ),

    DataInterchangeFormat: (
        name: "Data Interchange Format",
        short_name: "DIF",
        media_type: "application/x-dif",
        extension: "dif",
        kind: Spreadsheet,
        signatures: [
            b"TABLE\n0,1\n",
            b"TABLE\r\n0,1\r\n",
            b"TABLE\r0,1\r",
        ],
    ),

    Dbase: (
        name: "dBASE",
        short_name: "DBF",
        media_type: "application/vnd.dbf",
        extension: "dbf",
        kind: Database,
    ),

    Dcx: (
        name: "DCX",
        media_type: "image/x-dcx",
        extension: "dcx",
        kind: Image,
        signatures: [b"\xB1\x68\xDE\x3A"],
    ),

    DebianPackage: (
        name: "Debian Package",
        short_name: "deb",
        media_type: "application/vnd.debian.binary-package",
        extension: "deb",
        kind: Package,
        signatures: [b"!<arch>\ndebian-binary"],
    ),

    DerCertificate: (
        name: "DER Certificate",
        short_name: "DER",
        media_type: "application/pkix-cert",
        extension: "der",
        kind: Other,
        signatures: [
            { 0: b"\x30\x81", 3: b"\x30\x81", 6: b"\xA0\x03\x02\x01\x02\x02" },
            { 0: b"\x30\x82", 4: b"\x30\x81", 7: b"\xA0\x03\x02\x01\x02\x02" },
            { 0: b"\x30\x82", 4: b"\x30\x82", 8: b"\xA0\x03\x02\x01\x02\x02" },
        ],
    ),

    DesignWebFormat: (
        name: "Design Web Format",
        short_name: "DWF",
        media_type: "model/vnd.dwf",
        extension: "dwf",
        kind: Model,
        signatures: [b"(DWF V"],
    ),

    DesignWebFormatXps: (
        name: "Design Web Format XPS",
        short_name: "DWFx",
        media_type: "model/vnd.dwfx+xps",
        extension: "dwfx",
        kind: Model,
    ),

    DigiboosterProModule: (
        name: "DigiBooster Pro Module",
        short_name: "DBM",
        media_type: "audio/x-dbm",
        extension: "dbm",
        kind: Audio,
        signatures: [
            b"DBM0\x02",
            b"DBM0\x03",
        ],
    ),

    DigitalImagingAndCommunicationsInMedicine: (
        name: "Digital Imaging and Communications in Medicine",
        short_name: "DICOM",
        media_type: "application/dicom",
        extension: "dcm",
        kind: Image,
        signatures: [{ 128: b"DICM" }],
    ),

    DigitalNegative: (
        name: "Digital Negative",
        short_name: "DNG",
        media_type: "image/x-adobe-dng",
        extension: "dng",
        kind: Image,
    ),

    DigitalPictureExchange: (
        name: "Digital Picture Exchange",
        short_name: "DPX",
        media_type: "image/dpx",
        extension: "dpx",
        kind: Image,
        signatures: [
            b"SDPX",
            b"XPDS",
        ],
    ),

    DigitalSpeechStandard: (
        name: "Digital Speech Standard",
        short_name: "DSS",
        media_type: "audio/x-dss",
        extension: "dss",
        kind: Audio,
        signatures: [
            b"\x02dss",
            b"\x03dss",
            b"\x06dss",
        ],
    ),

    DigitalSpeechStandardPro: (
        name: "Digital Speech Standard Pro",
        short_name: "DS2",
        media_type: "audio/x-ds2",
        extension: "ds2",
        kind: Audio,
        signatures: [
            b"\x01ds2",
            b"\x03ds2",
            b"\x03enc",
            b"\x07ds2",
            b"\x11ds2",
        ],
    ),

    DigitalTrackerModule: (
        name: "Digital Tracker Module",
        short_name: "DTM",
        media_type: "audio/x-dtm",
        extension: "dtm",
        kind: Audio,
        signatures: [{ 0: b"D.T.\0\0\0", 8: b"\x00\x00" }],
    ),

    DigitalVideo: (
        name: "Digital Video",
        short_name: "DV",
        media_type: "video/dv",
        extension: "dv",
        kind: Video,
        signatures: [{ 0: b"\x1F\x07\x00", 80: b"\x3F\x07\x00" }],
    ),

    DigitrakkerModule: (
        name: "Digitrakker Module",
        short_name: "MDL",
        media_type: "audio/x-mdl",
        extension: "mdl",
        kind: Audio,
        signatures: [
            b"DMDL\0",
            b"DMDL\x10",
            b"DMDL\x11",
        ],
    ),

    DirectStreamDigitalInterchangeFileFormat: (
        name: "Direct Stream Digital Interchange File Format",
        short_name: "DSDIFF",
        media_type: "audio/x-dff",
        extension: "dff",
        kind: Audio,
        signatures: [{ 0: b"FRM8", 12: b"DSD " }],
    ),

    Djvu: (
        name: "DjVu",
        media_type: "image/vnd.djvu",
        extension: "djvu",
        kind: Document,
        signatures: [
            { 0: b"AT&TFORM", 12: b"DJVI" },
            { 0: b"AT&TFORM", 12: b"DJVM" },
            { 0: b"AT&TFORM", 12: b"DJVU" },
            { 0: b"AT&TFORM", 12: b"THUM" },
        ],
    ),

    DownloadableSounds: (
        name: "Downloadable Sounds",
        short_name: "DLS",
        media_type: "audio/dls",
        extension: "dls",
        kind: Audio,
        signatures: [{ 0: b"RIFF", 8: b"DLS " }],
    ),

    DrawIo: (
        name: "draw.io",
        media_type: "application/vnd.jgraph.mxfile",
        extension: "drawio",
        kind: Diagram,
    ),

    DrawingInterchangeFormatAscii: (
        name: "Drawing Interchange Format ASCII",
        short_name: "DXF",
        media_type: "image/vnd.dxf",
        extension: "dxf",
        kind: Model,
    ),

    DrawingInterchangeFormatBinary: (
        name: "Drawing Interchange Format Binary",
        short_name: "DXF",
        media_type: "image/vnd.dxf",
        extension: "dxf",
        kind: Model,
        signatures: [b"AutoCAD Binary DXF"],
    ),

    DtsCoherentAcoustics: (
        name: "DTS Coherent Acoustics",
        short_name: "DTS",
        media_type: "audio/vnd.dts",
        extension: "dts",
        kind: Audio,
        signatures: [
            b"\x1F\xFF\xE8\x00\x07",
            b"\x7F\xFE\x80\x01",
            b"\xFE\x7F\x01\x80",
            b"\xFF\x1F\x00\xE8",
        ],
    ),

    DtsHd: (
        name: "DTS-HD",
        media_type: "audio/vnd.dts.hd",
        extension: "dtshd",
        kind: Audio,
        signatures: [b"DTSHDHDR"],
    ),

    Duckdb: (
        name: "DuckDB",
        media_type: "application/x-duckdb",
        extension: "duckdb",
        kind: Database,
        signatures: [{ 8: b"DUCK" }],
    ),

    DynamicLinkLibrary: (
        name: "Dynamic-Link Library",
        short_name: "DLL",
        media_type: "application/vnd.microsoft.portable-executable",
        extension: "dll",
        kind: Executable,
    ),

    E57: (
        name: "E57",
        media_type: "model/e57",
        extension: "e57",
        kind: Model,
        signatures: [b"ASTM-E57"],
    ),

    EightBitSampledVoice: (
        name: "8-Bit Sampled Voice",
        short_name: "8SVX",
        media_type: "audio/x-8svx",
        extension: "8svx",
        kind: Audio,
        signatures: [{ 0: b"FORM", 8: b"8SVX" }],
    ),

    ElectronArchive: (
        name: "Electron Archive",
        short_name: "ASAR",
        media_type: "application/x-asar",
        extension: "asar",
        kind: Archive,
        signatures: [{ 0: b"\x04\x00\x00\x00", 16: b"{\"files\":" }],
    ),

    ElectronicPublication: (
        name: "Electronic Publication",
        short_name: "EPUB",
        media_type: "application/epub+zip",
        extension: "epub",
        kind: Ebook,
    ),

    EmbeddedOpentype: (
        name: "Embedded OpenType",
        short_name: "EOT",
        media_type: "application/vnd.ms-fontobject",
        extension: "eot",
        kind: Font,
        signatures: [
            { 8: b"\x00\x00\x01", 34: b"LP" },
            { 8: b"\x01\x00\x02", 34: b"LP" },
            { 8: b"\x02\x00\x02", 34: b"LP" },
        ],
    ),

    Empty: (
        name: "Empty",
        media_type: "application/x-empty",
        extension: "empty",
        kind: Other,
    ),

    EncapsulatedPostscript: (
        name: "Encapsulated PostScript",
        short_name: "EPS",
        media_type: "image/x-eps",
        extension: "eps",
        kind: Image,
        signatures: [
            { 0: b"%!PS-Adobe-", 14: b" EPSF-" },
            b"\xC5\xD0\xD3\xC6",
        ],
    ),

    EnhancedCompressionWavelet: (
        name: "Enhanced Compression Wavelet",
        short_name: "ECW",
        media_type: "image/x-ecw",
        extension: "ecw",
        kind: Image,
        signatures: [
            b"\0\0\0\x10ecw \n\r\x87\n",
            { 0: b"e\x02\x01\x01", 5: b"\x04" },
            { 0: b"e\x02\x01\x02", 5: b"\x04" },
            { 0: b"e\x02\x01\x03", 5: b"\x04" },
        ],
    ),

    EnhancedMetafile: (
        name: "Enhanced Metafile",
        short_name: "EMF",
        media_type: "image/emf",
        extension: "emf",
        kind: Image,
        signatures: [{ 0: b"\x01\x00\x00\x00", 40: b" EMF" }],
    ),

    EnterpriseApplicationArchive: (
        name: "Enterprise Application Archive",
        short_name: "EAR",
        media_type: "application/java-archive",
        extension: "ear",
        kind: Package,
    ),

    ExecutableAndLinkingFormat: (
        name: "Executable and Linking Format",
        short_name: "ELF",
        media_type: "application/x-executable",
        extension: "elf",
        kind: Executable,
        signatures: [b"\x7FELF"],
    ),

    ExpertWitnessCompressionFormat: (
        name: "Expert Witness Compression Format",
        short_name: "EWF",
        media_type: "application/x-ewf",
        extension: "e01",
        kind: Disk,
        signatures: [
            b"EVF\t\r\n\xFF\0",
            b"EVF2\r\n\x81\0",
            b"LEF2\r\n\x81\0",
            b"LVF\t\r\n\xFF\0",
        ],
    ),

    Extensible3d: (
        name: "Extensible 3D",
        short_name: "X3D",
        media_type: "model/x3d+xml",
        extension: "x3d",
        kind: Model,
    ),

    ExtensibleArchive: (
        name: "eXtensible ARchive",
        short_name: "XAR",
        media_type: "application/x-xar",
        extension: "xar",
        kind: Archive,
        signatures: [b"xar!"],
    ),

    ExtensibleBinaryMetaLanguage: (
        name: "Extensible Binary Meta Language",
        short_name: "EBML",
        media_type: "application/x-ebml",
        extension: "ebml",
        kind: Other,
        signatures: [b"\x1A\x45\xDF\xA3"],
    ),

    ExtensibleImageSerializationFormat: (
        name: "Extensible Image Serialization Format",
        short_name: "XISF",
        media_type: "image/x-xisf",
        extension: "xisf",
        kind: Image,
        signatures: [b"XISF0100"],
    ),

    ExtensibleMarkupLanguage: (
        name: "Extensible Markup Language",
        short_name: "XML",
        media_type: "text/xml",
        extension: "xml",
        kind: Other,
        signatures: [
            b"<?xml",
            b"\xEF\xBB\xBF<?xml",
            b"\xFE\xFF\0<\0?\0x\0m\0l",
            b"\xFF\xFE<\0?\0x\0m\0l\0",
        ],
    ),

    ExtensibleMetadataPlatform: (
        name: "Extensible Metadata Platform",
        short_name: "XMP",
        media_type: "application/rdf+xml",
        extension: "xmp",
        kind: Metadata,
    ),

    FarandoleComposerModule: (
        name: "Farandole Composer Module",
        short_name: "FAR",
        media_type: "audio/x-far",
        extension: "far",
        kind: Audio,
        signatures: [{ 0: b"FAR\xFE", 44: b"\x0D\x0A\x1A" }],
    ),

    Farbfeld: (
        name: "farbfeld",
        short_name: "FF",
        media_type: "image/x-farbfeld",
        extension: "ff",
        kind: Image,
        signatures: [b"farbfeld"],
    ),

    Fasttracker2ExtendedModule: (
        name: "FastTracker 2 Extended Module",
        short_name: "XM",
        media_type: "audio/x-xm",
        extension: "xm",
        kind: Audio,
        signatures: [b"Extended Module:"],
    ),

    Fictionbook: (
        name: "FictionBook",
        short_name: "FB2",
        media_type: "application/x-fictionbook+xml",
        extension: "fb2",
        kind: Ebook,
    ),

    FictionbookZip: (
        name: "FictionBook ZIP",
        short_name: "FBZ",
        media_type: "application/x-zip-compressed-fb2",
        extension: "fbz",
        kind: Ebook,
    ),

    Figfont: (
        name: "FIGfont",
        short_name: "FLF",
        media_type: "application/x-figlet",
        extension: "flf",
        kind: Font,
        signatures: [b"flf2a"],
    ),

    FigmaDesign: (
        name: "Figma Design",
        short_name: "FIG",
        media_type: "image/x-figma",
        extension: "fig",
        kind: Image,
        signatures: [b"fig-kiwi"],
    ),

    Filmbox: (
        name: "Filmbox",
        short_name: "FBX",
        media_type: "application/vnd.autodesk.fbx",
        extension: "fbx",
        kind: Model,
        signatures: [
            b"; FBX ",
            b"Kaydara FBX Binary  \0",
        ],
    ),

    FlashCs5Document: (
        name: "Flash CS5 Document",
        short_name: "FLA",
        media_type: "application/vnd.adobe.fla",
        extension: "fla",
        kind: Other,
    ),

    FlashDocument: (
        name: "Flash Document",
        short_name: "FLA",
        media_type: "application/vnd.adobe.fla",
        extension: "fla",
        kind: Other,
    ),

    FlashMp4Audio: (
        name: "Flash MP4 Audio",
        short_name: "F4A",
        media_type: "audio/mp4",
        extension: "f4a",
        kind: Audio,
        signatures: [
            { 4: b"ftypF4A" },
            { 4: b"ftypf4a" },
        ],
    ),

    FlashMp4Audiobook: (
        name: "Flash MP4 Audiobook",
        short_name: "F4B",
        media_type: "audio/mp4",
        extension: "f4b",
        kind: Audio,
        signatures: [
            { 4: b"ftypF4B" },
            { 4: b"ftypf4b" },
        ],
    ),

    FlashMp4ProtectedVideo: (
        name: "Flash MP4 Protected Video",
        short_name: "F4P",
        media_type: "video/mp4",
        extension: "f4p",
        kind: Video,
        signatures: [
            { 4: b"ftypF4P" },
            { 4: b"ftypf4p" },
        ],
    ),

    FlashMp4Video: (
        name: "Flash MP4 Video",
        short_name: "F4V",
        media_type: "video/mp4",
        extension: "f4v",
        kind: Video,
        signatures: [
            { 4: b"ftypF4V" },
            { 4: b"ftypf4v" },
        ],
    ),

    FlashVideo: (
        name: "Flash Video",
        short_name: "FLV",
        media_type: "video/x-flv",
        extension: "flv",
        kind: Video,
        signatures: [b"FLV\x01"],
    ),

    Flashpix: (
        name: "FlashPix",
        short_name: "FPX",
        media_type: "image/vnd.fpx",
        extension: "fpx",
        kind: Image,
    ),

    Flatgeobuf: (
        name: "FlatGeobuf",
        short_name: "FGB",
        media_type: "application/vnd.fgb",
        extension: "fgb",
        kind: Geospatial,
        signatures: [b"fgb\x03fgb"],
    ),

    FlexibleAndInteroperableDataTransfer: (
        name: "Flexible and Interoperable Data Transfer",
        short_name: "FIT",
        media_type: "application/vnd.ant.fit",
        extension: "fit",
        kind: Geospatial,
        signatures: [{ 8: b".FIT" }],
    ),

    FlexibleFileFormat: (
        name: "Flexible File Format",
        short_name: "3F",
        media_type: "image/x-hasselblad-fff",
        extension: "fff",
        kind: Image,
    ),

    FlexibleImageTransportSystem: (
        name: "Flexible Image Transport System",
        short_name: "FITS",
        media_type: "application/fits",
        extension: "fits",
        kind: Image,
        signatures: [b"SIMPLE  =                    T"],
    ),

    FourXMovie: (
        name: "4X Movie",
        short_name: "4XM",
        media_type: "video/x-4xmv",
        extension: "4xm",
        kind: Video,
        signatures: [{ 0: b"RIFF", 8: b"4XMV" }],
    ),

    FourthExtendedFileSystem: (
        name: "Fourth Extended File System",
        short_name: "ext4",
        media_type: "application/x-ext4",
        extension: "ext4",
        kind: Disk,
    ),

    FreeLosslessAudioCodec: (
        name: "Free Lossless Audio Codec",
        short_name: "FLAC",
        media_type: "audio/flac",
        extension: "flac",
        kind: Audio,
        signatures: [b"fLaC"],
    ),

    FreeLosslessImageFormat: (
        name: "Free Lossless Image Format",
        short_name: "FLIF",
        media_type: "image/flif",
        extension: "flif",
        kind: Image,
        signatures: [b"FLIF"],
    ),

    FujifilmRaw: (
        name: "Fujifilm RAW",
        short_name: "RAF",
        media_type: "image/x-fuji-raf",
        extension: "raf",
        kind: Image,
        signatures: [b"FUJIFILMCCD-RAW"],
    ),

    Fusion360: (
        name: "Fusion 360",
        short_name: "F3D",
        media_type: "model/x-f3d",
        extension: "f3d",
        kind: Model,
    ),

    GalaxyMusicSystemModule: (
        name: "Galaxy Music System Module",
        short_name: "J2B",
        media_type: "audio/x-j2b",
        extension: "j2b",
        kind: Audio,
        signatures: [
            b"MUSE\xDE\xAD\xBA\xBE",
            b"MUSE\xDE\xAD\xBE\xAF",
        ],
    ),

    GameBoyAdvanceRom: (
        name: "Game Boy Advance ROM",
        short_name: "GBA",
        media_type: "application/x-gba-rom",
        extension: "gba",
        kind: Rom,
        signatures: [{ 4: b"\x24\xFF\xAE\x51\x69\x9A\xA2\x21" }],
    ),

    GameBoyColorRom: (
        name: "Game Boy Color ROM",
        short_name: "GBC",
        media_type: "application/x-gameboy-color-rom",
        extension: "gbc",
        kind: Rom,
        signatures: [
            { 260: b"\xCE\xED\x66\x66\xCC\x0D\x00\x0B", 323: b"\x80" },
            { 260: b"\xCE\xED\x66\x66\xCC\x0D\x00\x0B", 323: b"\xC0" },
        ],
    ),

    GameBoyRom: (
        name: "Game Boy ROM",
        short_name: "GB",
        media_type: "application/x-gameboy-rom",
        extension: "gb",
        kind: Rom,
        signatures: [{ 260: b"\xCE\xED\x66\x66\xCC\x0D\x00\x0B" }],
    ),

    GameGearRom: (
        name: "Game Gear ROM",
        short_name: "GG",
        media_type: "application/x-gamegear-rom",
        extension: "gg",
        kind: Rom,
        signatures: [
            { 32752: b"TMR SEGA", 32767: b"\x50" },
            { 32752: b"TMR SEGA", 32767: b"\x51" },
            { 32752: b"TMR SEGA", 32767: b"\x5C" },
            { 32752: b"TMR SEGA", 32767: b"\x5E" },
            { 32752: b"TMR SEGA", 32767: b"\x5F" },
            { 32752: b"TMR SEGA", 32767: b"\x60" },
            { 32752: b"TMR SEGA", 32767: b"\x61" },
            { 32752: b"TMR SEGA", 32767: b"\x6C" },
            { 32752: b"TMR SEGA", 32767: b"\x6E" },
            { 32752: b"TMR SEGA", 32767: b"\x6F" },
            { 32752: b"TMR SEGA", 32767: b"\x70" },
            { 32752: b"TMR SEGA", 32767: b"\x71" },
            { 32752: b"TMR SEGA", 32767: b"\x7C" },
            { 32752: b"TMR SEGA", 32767: b"\x7E" },
            { 32752: b"TMR SEGA", 32767: b"\x7F" },
        ],
    ),

    GdalVirtualFormat: (
        name: "GDAL Virtual Format",
        short_name: "VRT",
        media_type: "application/x-gdal-vrt+xml",
        extension: "vrt",
        kind: Geospatial,
    ),

    GeneralDigitalMusic: (
        name: "General Digital Music",
        short_name: "GDM",
        media_type: "audio/x-gdm",
        extension: "gdm",
        kind: Audio,
        signatures: [{ 0: b"GDM\xFE", 68: b"\r\n\x1AGMFS" }],
    ),

    GeographyMarkupLanguage: (
        name: "Geography Markup Language",
        short_name: "GML",
        media_type: "application/gml+xml",
        extension: "gml",
        kind: Geospatial,
    ),

    Geojson: (
        name: "GeoJSON",
        media_type: "application/geo+json",
        extension: "geojson",
        kind: Geospatial,
    ),

    Geopackage: (
        name: "GeoPackage",
        short_name: "GPKG",
        media_type: "application/geopackage+sqlite3",
        extension: "gpkg",
        kind: Geospatial,
        signatures: [
            { 0: b"SQLite format 3\0", 68: b"GP10" },
            { 0: b"SQLite format 3\0", 68: b"GP11" },
            { 0: b"SQLite format 3\0", 68: b"GPKG" },
        ],
    ),

    GettextMachineObject: (
        name: "gettext Machine Object",
        short_name: "MO",
        media_type: "application/x-gettext-translation",
        extension: "mo",
        kind: Other,
        signatures: [
            b"\x95\x04\x12\xDE",
            b"\xDE\x12\x04\x95",
        ],
    ),

    GimpBrush: (
        name: "GIMP Brush",
        short_name: "GBR",
        media_type: "image/x-gimp-gbr",
        extension: "gbr",
        kind: Image,
        signatures: [
            { 4: b"\x00\x00\x00\x02", 20: b"GIMP" },
            { 4: b"\x00\x00\x00\x03", 20: b"GIMP" },
        ],
    ),

    GimpGradient: (
        name: "GIMP Gradient",
        short_name: "GGR",
        media_type: "application/x-gimp-gradient",
        extension: "ggr",
        kind: Other,
        signatures: [
            b"GIMP Gradient\n",
            b"GIMP Gradient\r\n",
        ],
    ),

    GimpImagePipe: (
        name: "GIMP Image Pipe",
        short_name: "GIH",
        media_type: "image/x-gimp-gih",
        extension: "gih",
        kind: Image,
    ),

    GimpPalette: (
        name: "GIMP Palette",
        short_name: "GPL",
        media_type: "application/x-gimp-palette",
        extension: "gpl",
        kind: Other,
        signatures: [
            b"GIMP Palette\n",
            b"GIMP Palette\r\n",
        ],
    ),

    GimpPattern: (
        name: "GIMP Pattern",
        short_name: "PAT",
        media_type: "image/x-gimp-pat",
        extension: "pat",
        kind: Image,
        signatures: [{ 4: b"\x00\x00\x00\x01", 20: b"GPAT" }],
    ),

    GlTransmissionFormat: (
        name: "GL Transmission Format",
        short_name: "glTF",
        media_type: "model/gltf+json",
        extension: "gltf",
        kind: Model,
    ),

    GlTransmissionFormatBinary: (
        name: "GL Transmission Format Binary",
        short_name: "GLB",
        media_type: "model/gltf-binary",
        extension: "glb",
        kind: Model,
        signatures: [{ 0: b"glTF", 5: b"\x00" }],
    ),

    GlyphBitmapDistributionFormat: (
        name: "Glyph Bitmap Distribution Format",
        short_name: "BDF",
        media_type: "application/x-font-bdf",
        extension: "bdf",
        kind: Font,
        signatures: [b"STARTFONT 2."],
    ),

    Glyphs: (
        name: "Glyphs",
        media_type: "font/x-glyphs",
        extension: "glyphs",
        kind: Font,
        signatures: [
            b"{\n.appVersion = \"",
            b"{\r\n.appVersion = \"",
            b"{\r.appVersion = \"",
        ],
    ),

    Gnumeric: (
        name: "Gnumeric",
        media_type: "application/x-gnumeric",
        extension: "gnumeric",
        kind: Spreadsheet,
    ),

    GoogleChromeExtension: (
        name: "Google Chrome Extension",
        short_name: "CRX",
        media_type: "application/x-chrome-extension",
        extension: "crx",
        kind: Package,
        signatures: [b"Cr24"],
    ),

    GoogleDraco: (
        name: "Google Draco",
        short_name: "Draco",
        media_type: "model/x-draco",
        extension: "drc",
        kind: Model,
        signatures: [
            b"DRACO\x01",
            b"DRACO\x02",
        ],
    ),

    GpsExchangeFormat: (
        name: "GPS Exchange Format",
        short_name: "GPX",
        media_type: "application/gpx+xml",
        extension: "gpx",
        kind: Geospatial,
    ),

    GraphicsInterchangeFormat: (
        name: "Graphics Interchange Format",
        short_name: "GIF",
        media_type: "image/gif",
        extension: "gif",
        kind: Image,
        signatures: [
            b"GIF87a",
            b"GIF89a",
        ],
    ),

    Grib: (
        name: "GRIB",
        media_type: "application/grib",
        extension: "grib",
        kind: Geospatial,
        signatures: [
            { 0: b"GRIB", 7: b"\x01" },
            { 0: b"GRIB", 7: b"\x02" },
        ],
    ),

    GuitarPro: (
        name: "Guitar Pro",
        short_name: "GP5",
        media_type: "application/x-guitar-pro",
        extension: "gp5",
        kind: Other,
        signatures: [
            b"\x16FICHIER GUITARE PRO v",
            b"\x18FICHIER GUITAR PRO ",
            b"\x19FICHIER GUITARE PRO v",
        ],
    ),

    Gzip: (
        name: "gzip",
        short_name: "GZ",
        media_type: "application/gzip",
        extension: "gz",
        kind: Compressed,
        signatures: [b"\x1F\x8B"],
    ),

    HaikuVectorIconFormat: (
        name: "Haiku Vector Icon Format",
        short_name: "HVIF",
        media_type: "image/x-hvif",
        extension: "hvif",
        kind: Image,
        signatures: [
            { 0: b"ncif", 5: b"\x01" },
            { 0: b"ncif", 5: b"\x02" },
            { 0: b"ncif", 5: b"\x03" },
            { 0: b"ncif", 5: b"\x04" },
            { 0: b"ncif", 5: b"\x05" },
        ],
    ),

    HalfLifeModel: (
        name: "Half-Life Model",
        short_name: "MDL",
        media_type: "model/x-half-life-mdl",
        extension: "mdl",
        kind: Model,
        signatures: [
            b"IDSQ\x0A\0\0\0",
            b"IDST\x0A\0\0\0",
        ],
    ),

    HangulWordProcessor: (
        name: "Hangul Word Processor",
        short_name: "HWP",
        media_type: "application/x-hwp",
        extension: "hwp",
        kind: Document,
        signatures: [b"HWP Document File"],
    ),

    Hasselblad3fRaw: (
        name: "Hasselblad 3F RAW",
        short_name: "3FR",
        media_type: "image/x-hasselblad-3fr",
        extension: "3fr",
        kind: Image,
    ),

    HermesBytecode: (
        name: "Hermes Bytecode",
        short_name: "HBC",
        media_type: "application/x-hermes-bytecode",
        extension: "hbc",
        kind: Executable,
        signatures: [b"\xC6\x1F\xBC\x03\xC1\x03\x19\x1F"],
    ),

    HierarchicalDataFormat4: (
        name: "Hierarchical Data Format 4",
        short_name: "HDF4",
        media_type: "application/vnd.hdfgroup.hdf4",
        extension: "hdf",
        kind: Other,
        signatures: [b"\x0E\x03\x13\x01"],
    ),

    HierarchicalDataFormat5: (
        name: "Hierarchical Data Format 5",
        short_name: "HDF5",
        media_type: "application/vnd.hdfgroup.hdf5",
        extension: "h5",
        kind: Other,
        signatures: [
            b"\x89HDF\r\n\x1A\n",
            { 512: b"\x89HDF\r\n\x1A\n" },
            { 1024: b"\x89HDF\r\n\x1A\n" },
            { 2048: b"\x89HDF\r\n\x1A\n" },
        ],
    ),

    HighEfficiencyImageCoding: (
        name: "High Efficiency Image Coding",
        short_name: "HEIC",
        media_type: "image/heic",
        extension: "heic",
        kind: Image,
        signatures: [
            { 4: b"ftypheic" },
            { 4: b"ftypheim" },
            { 4: b"ftypheis" },
            { 4: b"ftypheix" },
        ],
    ),

    HighEfficiencyImageCodingSequence: (
        name: "High Efficiency Image Coding Sequence",
        short_name: "HEICS",
        media_type: "image/heic-sequence",
        extension: "heics",
        kind: Image,
        signatures: [
            { 4: b"ftyphevc" },
            { 4: b"ftyphevm" },
            { 4: b"ftyphevs" },
            { 4: b"ftyphevx" },
        ],
    ),

    HighEfficiencyImageFileFormat: (
        name: "High Efficiency Image File Format",
        short_name: "HEIF",
        media_type: "image/heif",
        extension: "heif",
        kind: Image,
        signatures: [
            { 4: b"ftypavci" },
            { 4: b"ftypmif1" },
        ],
    ),

    HighEfficiencyImageFileFormatSequence: (
        name: "High Efficiency Image File Format Sequence",
        short_name: "HEIFS",
        media_type: "image/heif-sequence",
        extension: "heifs",
        kind: Image,
        signatures: [
            { 4: b"ftypavcs" },
            { 4: b"ftypmsf1" },
        ],
    ),

    HypertextMarkupLanguage: (
        name: "HyperText Markup Language",
        short_name: "HTML",
        media_type: "text/html",
        extension: "html",
        kind: Other,
        signatures: [
            b"<!DOCTYPE HTML",
            b"<!DOCTYPE html",
            b"<!doctype HTML",
            b"<!doctype html",
            b"<HTML",
            b"<html",
            b"\xEF\xBB\xBF<!DOCTYPE HTML",
            b"\xEF\xBB\xBF<!DOCTYPE html",
            b"\xEF\xBB\xBF<!doctype HTML",
            b"\xEF\xBB\xBF<!doctype html",
            b"\xEF\xBB\xBF<HTML",
            b"\xEF\xBB\xBF<html",
        ],
    ),

    Icalendar: (
        name: "iCalendar",
        short_name: "ICS",
        media_type: "text/calendar",
        extension: "ics",
        kind: Other,
        signatures: [b"BEGIN:VCALENDAR"],
    ),

    IccProfile: (
        name: "ICC Profile",
        short_name: "ICC",
        media_type: "application/vnd.iccprofile",
        extension: "icc",
        kind: Other,
        signatures: [{ 36: b"acsp" }],
    ),

    Id3v2: (
        name: "ID3v2",
        short_name: "ID3",
        media_type: "application/x-id3v2",
        extension: "mp3",
        kind: Metadata,
        signatures: [
            b"ID3\x02",
            b"ID3\x03",
            b"ID3\x04",
        ],
    ),

    IdlSave: (
        name: "IDL Save",
        short_name: "SAV",
        media_type: "application/x-idl-save-file",
        extension: "sav",
        kind: Other,
        signatures: [
            b"SR\0\x04\0\0\0\x0A",
            b"SR\0\x06\0\0\0\x0A",
        ],
    ),

    ImagoOrpheusModule: (
        name: "IMAGO Orpheus Module",
        short_name: "IMF",
        media_type: "audio/x-imf",
        extension: "imf",
        kind: Audio,
        signatures: [{ 60: b"IM10" }],
    ),

    ImmersiveAudioModelAndFormats: (
        name: "Immersive Audio Model and Formats",
        short_name: "IAMF",
        media_type: "audio/x-iamf",
        extension: "iamf",
        kind: Audio,
        signatures: [
            b"\xF8\x06iamf",
            b"\xFC\x06iamf",
        ],
    ),

    ImpulseTrackerModule: (
        name: "Impulse Tracker Module",
        short_name: "IT",
        media_type: "audio/x-it",
        extension: "it",
        kind: Audio,
        signatures: [b"IMPM"],
    ),

    IndesignInterchange: (
        name: "InDesign Interchange",
        short_name: "INX",
        media_type: "application/x-adobe-indesign-interchange",
        extension: "inx",
        kind: Document,
    ),

    IndesignMarkupLanguage: (
        name: "InDesign Markup Language",
        short_name: "IDML",
        media_type: "application/vnd.adobe.indesign-idml-package",
        extension: "idml",
        kind: Document,
    ),

    InitialGraphicsExchangeSpecification: (
        name: "Initial Graphics Exchange Specification",
        short_name: "IGES",
        media_type: "model/iges",
        extension: "igs",
        kind: Model,
        signatures: [
            { 72: b"S      1\n" },
            { 72: b"S      1\r" },
            { 72: b"S0000001\n" },
            { 72: b"S0000001\r" },
        ],
    ),

    IntelligentImageQuality: (
        name: "Intelligent Image Quality",
        short_name: "IIQ",
        media_type: "image/x-phaseone-iiq",
        extension: "iiq",
        kind: Image,
        signatures: [
            { 0: b"II\x2A\0", 8: b"IIII" },
            { 0: b"MM\0\x2A", 8: b"MMMM" },
        ],
    ),

    InterQuakeExport: (
        name: "Inter-Quake Export",
        short_name: "IQE",
        media_type: "model/x-iqe",
        extension: "iqe",
        kind: Model,
        signatures: [b"# Inter-Quake Export"],
    ),

    InterQuakeModel: (
        name: "Inter-Quake Model",
        short_name: "IQM",
        media_type: "model/x-iqm",
        extension: "iqm",
        kind: Model,
        signatures: [b"INTERQUAKEMODEL\0"],
    ),

    InterleavedBitmap: (
        name: "Interleaved Bitmap",
        short_name: "ILBM",
        media_type: "image/x-ilbm",
        extension: "iff",
        kind: Image,
        signatures: [
            { 0: b"FORM", 8: b"ILBM" },
            { 0: b"FORM", 8: b"PBM " },
        ],
    ),

    InternetMessageFormat: (
        name: "Internet Message Format",
        short_name: "EML",
        media_type: "message/rfc822",
        extension: "eml",
        kind: Other,
    ),

    IosAppStorePackage: (
        name: "iOS App Store Package",
        short_name: "IPA",
        media_type: "application/x-ios-app",
        extension: "ipa",
        kind: Package,
    ),

    Iso9660: (
        name: "ISO 9660",
        short_name: "ISO",
        media_type: "application/vnd.efi.iso",
        extension: "iso",
        kind: Disk,
        signatures: [
            { 32769: b"CD001" },
            { 34817: b"CD001" },
            { 36865: b"CD001" },
        ],
    ),

    Ivf: (
        name: "IVF",
        media_type: "video/x-ivf",
        extension: "ivf",
        kind: Video,
        signatures: [b"DKIF\0\0\x20\0"],
    ),

    JavaArchive: (
        name: "Java Archive",
        short_name: "JAR",
        media_type: "application/java-archive",
        extension: "jar",
        kind: Package,
    ),

    JavaClass: (
        name: "Java Class",
        media_type: "application/java-vm",
        extension: "class",
        kind: Executable,
        signatures: [b"\xCA\xFE\xBA\xBE"],
    ),

    JavaKeystore: (
        name: "Java KeyStore",
        short_name: "JKS",
        media_type: "application/x-java-keystore",
        extension: "jks",
        kind: Other,
        signatures: [
            b"\xCE\xCE\xCE\xCE",
            b"\xFE\xED\xFE\xED",
        ],
    ),

    JavascriptObjectNotation: (
        name: "JavaScript Object Notation",
        short_name: "JSON",
        media_type: "application/json",
        extension: "json",
        kind: Other,
    ),

    JointPhotographicExpertsGroup: (
        name: "Joint Photographic Experts Group",
        short_name: "JPEG",
        media_type: "image/jpeg",
        extension: "jpg",
        kind: Image,
        signatures: [b"\xFF\xD8\xFF"],
    ),

    JournallingFlashFileSystem2: (
        name: "Journalling Flash File System 2",
        short_name: "JFFS2",
        media_type: "application/x-jffs2",
        extension: "jffs2",
        kind: Disk,
        signatures: [
            b"\x19\x84\x20\x03\0\0\0\x0C",
            b"\x19\x84\xE0\x01",
            b"\x19\x84\xE0\x02",
            b"\x19\x85\x20\x03\0\0\0\x0C",
            b"\x19\x85\xE0\x01",
            b"\x19\x85\xE0\x02",
            b"\x84\x19\x01\xE0",
            b"\x84\x19\x02\xE0",
            b"\x84\x19\x03\x20\x0C\0\0\0",
            b"\x85\x19\x01\xE0",
            b"\x85\x19\x02\xE0",
            b"\x85\x19\x03\x20\x0C\0\0\0",
        ],
    ),

    Jpeg2000Codestream: (
        name: "JPEG 2000 Codestream",
        short_name: "J2C",
        media_type: "image/j2c",
        extension: "j2k",
        kind: Image,
        signatures: [b"\xFF\x4F\xFF\x51"],
    ),

    Jpeg2000Part1: (
        name: "JPEG 2000 Part 1",
        short_name: "JP2",
        media_type: "image/jp2",
        extension: "jp2",
        kind: Image,
        signatures: [
            { 16: b"ftypJP2 " },
            { 16: b"ftypjp2 " },
        ],
    ),

    Jpeg2000Part2: (
        name: "JPEG 2000 Part 2",
        short_name: "JPX",
        media_type: "image/jpx",
        extension: "jpf",
        kind: Image,
        signatures: [{ 16: b"ftypjpx " }],
    ),

    Jpeg2000Part6: (
        name: "JPEG 2000 Part 6",
        short_name: "JPM",
        media_type: "image/jpm",
        extension: "jpm",
        kind: Image,
        signatures: [{ 16: b"ftypjpm " }],
    ),

    JpegLs: (
        name: "JPEG-LS",
        short_name: "JLS",
        media_type: "image/jls",
        extension: "jls",
        kind: Image,
        signatures: [b"\xFF\xD8\xFF\xF7"],
    ),

    JpegNetworkGraphics: (
        name: "JPEG Network Graphics",
        short_name: "JNG",
        media_type: "image/x-jng",
        extension: "jng",
        kind: Image,
        signatures: [b"\x8BJNG\r\n\x1A\n"],
    ),

    JpegXl: (
        name: "JPEG XL",
        short_name: "JXL",
        media_type: "image/jxl",
        extension: "jxl",
        kind: Image,
        signatures: [
            b"\0\0\0\x0CJXL \r\n\x87\n",
            b"\xFF\x0A",
        ],
    ),

    JpegXr: (
        name: "JPEG XR",
        short_name: "JXR",
        media_type: "image/jxr",
        extension: "jxr",
        kind: Image,
        signatures: [b"II\xBC"],
    ),

    JpegXs: (
        name: "JPEG XS",
        short_name: "JXS",
        media_type: "image/jxs",
        extension: "jxs",
        kind: Image,
        signatures: [b"\0\0\0\x0CJXS \r\n\x87\n"],
    ),

    JpegXsCodestream: (
        name: "JPEG XS Codestream",
        short_name: "JXSC",
        media_type: "image/jxsc",
        extension: "jxsc",
        kind: Image,
        signatures: [b"\xFF\x10\xFF\x50"],
    ),

    JsonFeed: (
        name: "JSON Feed",
        media_type: "application/feed+json",
        extension: "json",
        kind: Other,
    ),

    JsonLines: (
        name: "JSON Lines",
        short_name: "JSONL",
        media_type: "application/x-ndjson",
        extension: "jsonl",
        kind: Other,
    ),

    JupiterTessellation: (
        name: "Jupiter Tessellation",
        short_name: "JT",
        media_type: "model/jt",
        extension: "jt",
        kind: Model,
        signatures: [
            { 0: b"Version ", 80: b"\x00\x00\x00\x00\x00" },
            { 0: b"Version ", 80: b"\x01\x00\x00\x00\x00" },
        ],
    ),

    JupyterNotebook: (
        name: "Jupyter Notebook",
        short_name: "ipynb",
        media_type: "application/vnd.jupyter",
        extension: "ipynb",
        kind: Document,
    ),

    KeepassDatabase: (
        name: "KeePass Database",
        short_name: "KDBX",
        media_type: "application/x-keepass2",
        extension: "kdbx",
        kind: Database,
        signatures: [b"\x03\xD9\xA2\x9A\x67\xFB\x4B\xB5"],
    ),

    KeyholeMarkupLanguage: (
        name: "Keyhole Markup Language",
        short_name: "KML",
        media_type: "application/vnd.google-earth.kml+xml",
        extension: "kml",
        kind: Geospatial,
    ),

    KeyholeMarkupLanguageZip: (
        name: "Keyhole Markup Language ZIP",
        short_name: "KMZ",
        media_type: "application/vnd.google-earth.kmz",
        extension: "kmz",
        kind: Geospatial,
    ),

    KhronosTexture: (
        name: "Khronos Texture",
        short_name: "KTX",
        media_type: "image/ktx",
        extension: "ktx",
        kind: Image,
        signatures: [b"\xABKTX 11\xBB\r\n\x1A\n"],
    ),

    KhronosTexture2: (
        name: "Khronos Texture 2",
        short_name: "KTX2",
        media_type: "image/ktx2",
        extension: "ktx2",
        kind: Image,
        signatures: [b"\xABKTX 20\xBB\r\n\x1A\n"],
    ),

    KodakDigitalCamera: (
        name: "Kodak Digital Camera",
        short_name: "KDC",
        media_type: "image/x-kodak-kdc",
        extension: "kdc",
        kind: Image,
    ),

    KodakDigitalCameraRaw: (
        name: "Kodak Digital Camera Raw",
        short_name: "DCR",
        media_type: "image/x-kodak-dcr",
        extension: "dcr",
        kind: Image,
    ),

    KodakPhotoCd: (
        name: "Kodak Photo CD",
        short_name: "PCD",
        media_type: "image/x-photo-cd",
        extension: "pcd",
        kind: Image,
        signatures: [
            b"PCD_OPA",
            { 2048: b"PCD_IPI" },
        ],
    ),

    KritaDocument: (
        name: "Krita Document",
        short_name: "KRA",
        media_type: "application/x-krita",
        extension: "kra",
        kind: Image,
    ),

    Larc: (
        name: "LArc",
        short_name: "LZS",
        media_type: "application/x-lzh-compressed",
        extension: "lzs",
        kind: Archive,
        signatures: [
            { 2: b"-lz2-" },
            { 2: b"-lz3-" },
            { 2: b"-lz4-" },
            { 2: b"-lz5-" },
            { 2: b"-lz7-" },
            { 2: b"-lz8-" },
            { 2: b"-lzs-" },
        ],
    ),

    Laser: (
        name: "LASer",
        short_name: "LAS",
        media_type: "application/vnd.las",
        extension: "las",
        kind: Geospatial,
        signatures: [{ 0: b"LASF", 24: b"\x01" }],
    ),

    Laszip: (
        name: "LASzip",
        short_name: "LAZ",
        media_type: "application/vnd.laszip",
        extension: "laz",
        kind: Geospatial,
        signatures: [
            { 0: b"LASF", 24: b"\x01", 104: b"\x80" },
            { 0: b"LASF", 24: b"\x01", 104: b"\x81" },
            { 0: b"LASF", 24: b"\x01", 104: b"\x82" },
            { 0: b"LASF", 24: b"\x01", 104: b"\x83" },
            { 0: b"LASF", 24: b"\x01", 104: b"\x84" },
            { 0: b"LASF", 24: b"\x01", 104: b"\x85" },
            { 0: b"LASF", 24: b"\x01", 104: b"\x86" },
            { 0: b"LASF", 24: b"\x01", 104: b"\x87" },
            { 0: b"LASF", 24: b"\x01", 104: b"\x88" },
            { 0: b"LASF", 24: b"\x01", 104: b"\x89" },
            { 0: b"LASF", 24: b"\x01", 104: b"\x8A" },
        ],
    ),

    Latex: (
        name: "LaTeX",
        media_type: "text/x-tex",
        extension: "tex",
        kind: Document,
        signatures: [
            b"\\documentclass",
            b"\\documentstyle",
        ],
    ),

    LeafMosaic: (
        name: "Leaf Mosaic",
        short_name: "MOS",
        media_type: "image/x-leaf-mos",
        extension: "mos",
        kind: Image,
    ),

    LempelZivFiniteStateEntropy: (
        name: "Lempel-Ziv Finite State Entropy",
        short_name: "LZFSE",
        media_type: "application/x-lzfse",
        extension: "lzfse",
        kind: Compressed,
        signatures: [
            b"bvx-",
            b"bvx1",
            b"bvx2",
            b"bvxn",
        ],
    ),

    LempelZivMarkovChainAlgorithm: (
        name: "Lempel-Ziv-Markov chain algorithm",
        short_name: "LZMA",
        media_type: "application/x-lzma",
        extension: "lzma",
        kind: Compressed,
        signatures: [
            { 0: b"\x5D\x00\x00", 12: b"\x00\x00" },
            { 0: b"\x5D\x00\x00", 12: b"\xFF\x00" },
        ],
    ),

    Lha: (
        name: "LHA",
        media_type: "application/x-lzh-compressed",
        extension: "lzh",
        kind: Archive,
        signatures: [
            { 2: b"-lh0-" },
            { 2: b"-lh1-" },
            { 2: b"-lh2-" },
            { 2: b"-lh3-" },
            { 2: b"-lh4-" },
            { 2: b"-lh5-" },
            { 2: b"-lh6-" },
            { 2: b"-lh7-" },
            { 2: b"-lh8-" },
            { 2: b"-lhd-" },
        ],
    ),

    LightwaveObject: (
        name: "LightWave Object",
        short_name: "LWO",
        media_type: "image/x-lwo",
        extension: "lwo",
        kind: Model,
        signatures: [
            { 0: b"FORM", 8: b"LWLO" },
            { 0: b"FORM", 8: b"LWO2" },
            { 0: b"FORM", 8: b"LWO3" },
            { 0: b"FORM", 8: b"LWOB" },
        ],
    ),

    LinearExecutable: (
        name: "Linear Executable",
        short_name: "LE",
        media_type: "application/x-dosexec",
        extension: "exe",
        kind: Executable,
    ),

    LiquidTrackerModule: (
        name: "Liquid Tracker Module",
        short_name: "LIQ",
        media_type: "audio/x-liq",
        extension: "liq",
        kind: Audio,
        signatures: [
            { 0: b"Liquid Module:", 64: b"\x1A" },
            b"NO\0\0",
        ],
    ),

    Litert: (
        name: "LiteRT",
        short_name: "TFLite",
        media_type: "application/x-tflite",
        extension: "tflite",
        kind: Other,
        signatures: [{ 4: b"TFL3" }],
    ),

    LlvmBitcode: (
        name: "LLVM Bitcode",
        short_name: "BC",
        media_type: "application/x-llvm",
        extension: "bc",
        kind: Executable,
        signatures: [
            b"BC\xC0\xDE",
            b"\xDE\xC0\x17\x0B",
        ],
    ),

    LongRangeZip: (
        name: "Long Range ZIP",
        short_name: "lrzip",
        media_type: "application/x-lrzip",
        extension: "lrz",
        kind: Compressed,
        signatures: [b"LRZI"],
    ),

    Lotus123Worksheet: (
        name: "Lotus 1-2-3 Worksheet",
        short_name: "WK1",
        media_type: "application/vnd.lotus-1-2-3",
        extension: "wk1",
        kind: Spreadsheet,
        signatures: [
            b"\x00\x00\x02\x00\x04\x04",
            b"\x00\x00\x02\x00\x05\x04",
            b"\x00\x00\x02\x00\x06\x04",
            b"\x00\x00\x1A\x00\x00\x10\x04\x00",
            b"\x00\x00\x1A\x00\x02\x10\x04\x00",
            b"\x00\x00\x1A\x00\x03\x10\x04\x00",
            b"\x00\x00\x1A\x00\x05\x10\x04\x00",
        ],
    ),

    LotusWordPro: (
        name: "Lotus Word Pro",
        short_name: "LWP",
        media_type: "application/vnd.lotus-wordpro",
        extension: "lwp",
        kind: Document,
        signatures: [b"WordPro"],
    ),

    Lrc: (
        name: "LRC",
        media_type: "text/x-lrc",
        extension: "lrc",
        kind: Subtitle,
    ),

    LuaBytecode: (
        name: "Lua Bytecode",
        media_type: "application/x-lua-bytecode",
        extension: "luac",
        kind: Executable,
        signatures: [b"\x1BLua"],
    ),

    LuaScript: (
        name: "Lua Script",
        media_type: "text/x-lua",
        extension: "lua",
        kind: Other,
        signatures: [
            b"#!/usr/bin/env lua",
            b"#!/usr/bin/lua",
            b"#!/usr/local/bin/lua",
        ],
    ),

    LytroLightFieldPicture: (
        name: "Lytro Light Field Picture",
        short_name: "LFP",
        media_type: "image/x-lytro-lfp",
        extension: "lfp",
        kind: Image,
        signatures: [b"\x89LFP\r\n\x1A\n"],
    ),

    Lz4: (
        name: "LZ4",
        media_type: "application/x-lz4",
        extension: "lz4",
        kind: Compressed,
        signatures: [
            b"\x02\x21\x4C\x18",
            b"\x04\x22\x4D\x18",
        ],
    ),

    Lzip: (
        name: "lzip",
        short_name: "LZ",
        media_type: "application/x-lzip",
        extension: "lz",
        kind: Compressed,
        signatures: [b"LZIP"],
    ),

    Lzop: (
        name: "lzop",
        short_name: "LZO",
        media_type: "application/x-lzop",
        extension: "lzo",
        kind: Compressed,
        signatures: [b"\x89LZO\0\r\n\x1A\n"],
    ),

    MaccaptionClosedCaption: (
        name: "MacCaption Closed Caption",
        short_name: "MCC",
        media_type: "application/x-mcc",
        extension: "mcc",
        kind: Subtitle,
        signatures: [b"File Format=MacCaption_MCC V"],
    ),

    MachO: (
        name: "Mach-O",
        media_type: "application/x-mach-binary",
        extension: "dylib",
        kind: Executable,
        signatures: [
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x01" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x02" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x03" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x04" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x05" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x06" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x07" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x08" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x09" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x0A" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x0B" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x0C" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x0D" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x0E" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x0F" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x10" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x11" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\x12" },
            { 0: b"\xCA\xFE\xBA\xBE", 7: b"\xFF" },
            b"\xCA\xFE\xBA\xBF",
            b"\xCE\xFA\xED\xFE",
            b"\xCF\xFA\xED\xFE",
            b"\xFE\xED\xFA\xCE",
            b"\xFE\xED\xFA\xCF",
        ],
    ),

    MacosAlias: (
        name: "macOS Alias",
        media_type: "application/x-apple-alias",
        extension: "alias",
        kind: Metadata,
        signatures: [b"book\0\0\0\0mark\0\0\0\0"],
    ),

    Magicavoxel: (
        name: "MagicaVoxel",
        short_name: "VOX",
        media_type: "model/x-vox",
        extension: "vox",
        kind: Model,
        signatures: [b"VOX "],
    ),

    MagickImageFileFormat: (
        name: "Magick Image File Format",
        short_name: "MIFF",
        media_type: "image/x-miff",
        extension: "miff",
        kind: Image,
        signatures: [b"id=ImageMagick"],
    ),

    MapinfoInterchangeFormat: (
        name: "MapInfo Interchange Format",
        short_name: "MIF",
        media_type: "application/x-mapinfo-mif",
        extension: "mif",
        kind: Geospatial,
        signatures: [
            { 0: b"Version ", 12: b"Charset" },
            { 0: b"Version ", 13: b"Charset" },
            { 0: b"Version ", 14: b"Charset" },
            { 0: b"Version ", 15: b"Charset" },
            { 0: b"Version ", 16: b"Charset" },
        ],
    ),

    MapinfoTable: (
        name: "MapInfo Table",
        short_name: "TAB",
        media_type: "application/x-mapinfo-tab",
        extension: "tab",
        kind: Geospatial,
        signatures: [
            b"!TABLE\n",
            b"!TABLE\r\n",
            b"!Table\n",
            b"!Table\r\n",
            b"!table\n",
            b"!table\r\n",
        ],
    ),

    MaterialExchangeFormat: (
        name: "Material Exchange Format",
        short_name: "MXF",
        media_type: "application/mxf",
        extension: "mxf",
        kind: Video,
        signatures: [b"\x06\x0E\x2B\x34\x02\x05\x01\x01\x0D\x01\x02\x01\x01\x02"],
    ),

    MathematicalMarkupLanguage: (
        name: "Mathematical Markup Language",
        short_name: "MathML",
        media_type: "application/mathml+xml",
        extension: "mml",
        kind: Formula,
    ),

    MatlabMatFile: (
        name: "MATLAB MAT-File",
        short_name: "MAT",
        media_type: "application/x-matlab-data",
        extension: "mat",
        kind: Other,
        signatures: [
            { 0: b"MATLAB 5.0 MAT-file", 124: b"\0\x01IM" },
            { 0: b"MATLAB 5.0 MAT-file", 124: b"\x01\0MI" },
            { 0: b"MATLAB 7.3 MAT-file", 124: b"\0\x02IM" },
        ],
    ),

    Matroska3dVideo: (
        name: "Matroska 3D Video",
        short_name: "MK3D",
        media_type: "video/matroska-3d",
        extension: "mk3d",
        kind: Video,
    ),

    MatroskaAudio: (
        name: "Matroska Audio",
        short_name: "MKA",
        media_type: "audio/matroska",
        extension: "mka",
        kind: Audio,
    ),

    MatroskaSubtitles: (
        name: "Matroska Subtitles",
        short_name: "MKS",
        media_type: "application/x-matroska",
        extension: "mks",
        kind: Subtitle,
    ),

    MatroskaVideo: (
        name: "Matroska Video",
        short_name: "MKV",
        media_type: "video/matroska",
        extension: "mkv",
        kind: Video,
    ),

    MayaAscii: (
        name: "Maya ASCII",
        short_name: "MA",
        media_type: "application/x-maya-ascii",
        extension: "ma",
        kind: Model,
        signatures: [b"//Maya ASCII"],
    ),

    MayaBinary: (
        name: "Maya Binary",
        short_name: "MB",
        media_type: "application/x-maya-binary",
        extension: "mb",
        kind: Model,
        signatures: [
            { 0: b"FOR4", 8: b"MAYA" },
            { 0: b"FOR4", 8: b"Maya" },
            { 0: b"FOR8", 16: b"MAYA" },
            { 0: b"FOR8", 16: b"Maya" },
        ],
    ),

    Mbtiles: (
        name: "MBTiles",
        media_type: "application/x-mbtiles",
        extension: "mbtiles",
        kind: Geospatial,
        signatures: [{ 0: b"SQLite format 3\0", 68: b"MPBX" }],
    ),

    Md5Mesh: (
        name: "MD5 Mesh",
        media_type: "model/x-md5mesh",
        extension: "md5mesh",
        kind: Model,
    ),

    MegaDriveRom: (
        name: "Mega Drive ROM",
        short_name: "MD",
        media_type: "application/x-genesis-rom",
        extension: "md",
        kind: Rom,
        signatures: [
            { 256: b"SEGA GENESIS" },
            { 256: b"SEGA MEGA DRIVE" },
            { 257: b"SEGA GENESIS" },
            { 257: b"SEGA MEGA DRIVE" },
        ],
    ),

    MetaInformationEncapsulation: (
        name: "Meta Information Encapsulation",
        short_name: "MIE",
        media_type: "application/x-mie",
        extension: "mie",
        kind: Metadata,
        signatures: [
            { 0: b"\x7E\x10\x04", 4: b"0MIE" },
            { 0: b"\x7E\x18\x04", 4: b"0MIE" },
        ],
    ),

    MicrosoftAccess2007Database: (
        name: "Microsoft Access 2007 Database",
        short_name: "ACCDB",
        media_type: "application/x-msaccess",
        extension: "accdb",
        kind: Database,
        signatures: [{ 4: b"Standard ACE DB" }],
    ),

    MicrosoftAccessDatabase: (
        name: "Microsoft Access Database",
        short_name: "MDB",
        media_type: "application/x-msaccess",
        extension: "mdb",
        kind: Database,
        signatures: [{ 4: b"Standard Jet DB" }],
    ),

    MicrosoftCompiledHtmlHelp: (
        name: "Microsoft Compiled HTML Help",
        short_name: "CHM",
        media_type: "application/vnd.ms-htmlhelp",
        extension: "chm",
        kind: Document,
        signatures: [b"ITSF"],
    ),

    MicrosoftDigitalVideoRecording: (
        name: "Microsoft Digital Video Recording",
        short_name: "DVR-MS",
        media_type: "video/x-ms-dvr",
        extension: "dvr-ms",
        kind: Video,
    ),

    MicrosoftDirectdrawSurface: (
        name: "Microsoft DirectDraw Surface",
        short_name: "DDS",
        media_type: "image/vnd.ms-dds",
        extension: "dds",
        kind: Image,
        signatures: [b"DDS "],
    ),

    MicrosoftExcelBinaryWorkbook: (
        name: "Microsoft Excel Binary Workbook",
        short_name: "XLSB",
        media_type: "application/vnd.ms-excel.sheet.binary.macroEnabled.12",
        extension: "xlsb",
        kind: Spreadsheet,
    ),

    MicrosoftExcelSpreadsheet: (
        name: "Microsoft Excel Spreadsheet",
        short_name: "XLS",
        media_type: "application/vnd.ms-excel",
        extension: "xls",
        kind: Spreadsheet,
        signatures: [
            { 0: b"\x09\x00\x04\x00", 6: b"\x10\x00" },
            { 0: b"\x09\x02\x06\x00", 6: b"\x10\x00" },
            { 0: b"\x09\x04\x06\x00", 6: b"\x10\x00" },
        ],
    ),

    MicrosoftOnenote: (
        name: "Microsoft OneNote",
        short_name: "ONE",
        media_type: "application/onenote",
        extension: "one",
        kind: Document,
        signatures: [
            b"\xA1\x2F\xFF\x43\xD9\xEF\x76\x4C\x9E\xE2\x10\xEA\x57\x22\x76\x5F",
            b"\xE4\x52\x5C\x7B\x8C\xD8\xA7\x4D\xAE\xB1\x53\x78\xD0\x29\x96\xD3",
        ],
    ),

    MicrosoftPaint: (
        name: "Microsoft Paint",
        short_name: "MSP",
        media_type: "image/x-msp",
        extension: "msp",
        kind: Image,
        signatures: [
            { 0: b"DanM", 26: b"\x00\x00\x00\x00\x00\x00" },
            { 0: b"LinS", 26: b"\x00\x00\x00\x00\x00\x00" },
        ],
    ),

    MicrosoftPowerpointPresentation: (
        name: "Microsoft PowerPoint Presentation",
        short_name: "PPT",
        media_type: "application/vnd.ms-powerpoint",
        extension: "ppt",
        kind: Presentation,
    ),

    MicrosoftProjectPlan: (
        name: "Microsoft Project Plan",
        short_name: "MPP",
        media_type: "application/vnd.ms-project",
        extension: "mpp",
        kind: Other,
    ),

    MicrosoftPublisherDocument: (
        name: "Microsoft Publisher Document",
        short_name: "PUB",
        media_type: "application/vnd.ms-publisher",
        extension: "pub",
        kind: Document,
    ),

    MicrosoftReader: (
        name: "Microsoft Reader",
        short_name: "LIT",
        media_type: "application/x-ms-reader",
        extension: "lit",
        kind: Ebook,
        signatures: [
            {
                0: b"ITOLITLS\x01\0\0\0\x28\0\0\0",
                24: b"\xC1\x07\x90\x0A\x76\x40\xD3\x11\x87\x89\x00\x00\xF8\x10\x57\x54",
            },
        ],
    ),

    MicrosoftVirtualHardDisk: (
        name: "Microsoft Virtual Hard Disk",
        short_name: "VHD",
        media_type: "application/x-virtualbox-vhd",
        extension: "vhd",
        kind: Disk,
        signatures: [b"conectix"],
    ),

    MicrosoftVirtualHardDisk2: (
        name: "Microsoft Virtual Hard Disk 2",
        short_name: "VHDX",
        media_type: "application/x-virtualbox-vhdx",
        extension: "vhdx",
        kind: Disk,
        signatures: [b"vhdxfile"],
    ),

    MicrosoftVisio2013Drawing: (
        name: "Microsoft Visio 2013 Drawing",
        short_name: "VSDX",
        media_type: "application/vnd.ms-visio.drawing.main+xml",
        extension: "vsdx",
        kind: Diagram,
    ),

    MicrosoftVisioDrawing: (
        name: "Microsoft Visio Drawing",
        short_name: "VSD",
        media_type: "application/vnd.visio",
        extension: "vsd",
        kind: Diagram,
        signatures: [b"Visio (TM) Drawing\r\n"],
    ),

    MicrosoftVisualStudioExtension: (
        name: "Microsoft Visual Studio Extension",
        short_name: "VSIX",
        media_type: "application/vsix",
        extension: "vsix",
        kind: Package,
    ),

    MicrosoftVisualStudioSolution: (
        name: "Microsoft Visual Studio Solution",
        short_name: "SLN",
        media_type: "text/x-sln",
        extension: "sln",
        kind: Other,
        signatures: [
            b"Microsoft Visual Studio Solution File, Format Version ",
            b"\xEF\xBB\xBF\nMicrosoft Visual Studio Solution File, Format Version ",
            b"\xEF\xBB\xBF\r\nMicrosoft Visual Studio Solution File, Format Version ",
        ],
    ),

    MicrosoftWordDocument: (
        name: "Microsoft Word Document",
        short_name: "DOC",
        media_type: "application/msword",
        extension: "doc",
        kind: Document,
        signatures: [
            b"\x9B\xA5\x21\x00",
            b"\xDB\xA5\x2D\x00",
        ],
    ),

    MicrosoftWorks6Spreadsheet: (
        name: "Microsoft Works 6 Spreadsheet",
        short_name: "XLR",
        media_type: "application/vnd.ms-works",
        extension: "xlr",
        kind: Spreadsheet,
    ),

    MicrosoftWorksDatabase: (
        name: "Microsoft Works Database",
        short_name: "WDB",
        media_type: "application/vnd.ms-works",
        extension: "wdb",
        kind: Database,
        signatures: [
            b"\x20\x54\x02\x00\x00\x00\x05\x54\x02\x00",
            b"\xFF\x54\x02\x00\x00\x00\x05\x54\x02\x00",
        ],
    ),

    MicrosoftWorksSpreadsheet: (
        name: "Microsoft Works Spreadsheet",
        short_name: "WKS",
        media_type: "application/vnd.ms-works",
        extension: "wks",
        kind: Spreadsheet,
        signatures: [
            b"\x00\x00\x02\x00\x04\x04\x05\x54\x02\x00",
            b"\xFF\x00\x02\x00\x04\x04\x05\x54\x02\x00",
        ],
    ),

    MicrosoftWorksWordProcessor: (
        name: "Microsoft Works Word Processor",
        short_name: "WPS",
        media_type: "application/vnd.ms-works",
        extension: "wps",
        kind: Document,
        signatures: [{ 0: b"\x01\xFE", 112: b"\x01\x00" }],
    ),

    MicrosoftWrite: (
        name: "Microsoft Write",
        short_name: "WRI",
        media_type: "application/x-mswrite",
        extension: "wri",
        kind: Document,
        signatures: [
            b"\x31\xBE\x00\x00\x00\xAB",
            b"\x32\xBE\x00\x00\x00\xAB",
        ],
    ),

    MicrostationDesign: (
        name: "MicroStation Design",
        short_name: "DGN",
        media_type: "image/vnd.dgn",
        extension: "dgn",
        kind: Model,
        signatures: [
            b"\x08\x09\xFE\x02",
            b"\xC8\x09\xFE\x02",
        ],
    ),

    Milkshape3d: (
        name: "MilkShape 3D",
        short_name: "MS3D",
        media_type: "model/x-ms3d",
        extension: "ms3d",
        kind: Model,
        signatures: [b"MS3D000000"],
    ),

    MinoltaRaw: (
        name: "Minolta RAW",
        short_name: "MRW",
        media_type: "image/x-minolta-mrw",
        extension: "mrw",
        kind: Image,
        signatures: [b"\0MRM"],
    ),

    Mobipocket: (
        name: "Mobipocket",
        short_name: "MOBI",
        media_type: "application/x-mobipocket-ebook",
        extension: "mobi",
        kind: Ebook,
        signatures: [{ 60: b"BOOKMOBI" }],
    ),

    Model3dAscii: (
        name: "Model 3D ASCII",
        short_name: "A3D",
        media_type: "text/x-3d-model",
        extension: "a3d",
        kind: Model,
        signatures: [b"3dmodel"],
    ),

    Model3dBinary: (
        name: "Model 3D Binary",
        short_name: "M3D",
        media_type: "model/x-3d-model",
        extension: "m3d",
        kind: Model,
        signatures: [b"3DMO"],
    ),

    ModoScene: (
        name: "Modo Scene",
        short_name: "LXO",
        media_type: "model/x-lxo",
        extension: "lxo",
        kind: Model,
        signatures: [{ 0: b"FORM", 8: b"LXOB" }],
    ),

    Moflex: (
        name: "Moflex",
        media_type: "video/x-moflex",
        extension: "moflex",
        kind: Video,
    ),

    MonkeysAudio: (
        name: "Monkey's Audio",
        short_name: "APE",
        media_type: "audio/x-ape",
        extension: "ape",
        kind: Audio,
        signatures: [
            { 0: b"MAC ", 11: b"\x00" },
            { 0: b"MACF", 11: b"\x00" },
        ],
    ),

    MotionJpeg2000: (
        name: "Motion JPEG 2000",
        short_name: "MJ2",
        media_type: "video/mj2",
        extension: "mj2",
        kind: Video,
        signatures: [{ 16: b"ftypmjp2" }],
    ),

    MozillaArchive: (
        name: "Mozilla ARchive",
        short_name: "MAR",
        media_type: "application/x-mozilla-archive",
        extension: "mar",
        kind: Package,
        signatures: [b"MAR1"],
    ),

    Mp3Url: (
        name: "MP3 URL",
        short_name: "M3U",
        media_type: "audio/x-mpegurl",
        extension: "m3u",
        kind: Playlist,
        signatures: [
            b"#EXTM3U",
            b"\xEF\xBB\xBF#EXTM3U",
        ],
    ),

    Mpeg12AudioLayer2: (
        name: "MPEG-1/2 Audio Layer II",
        short_name: "MP2",
        media_type: "audio/mpeg",
        extension: "mp2",
        kind: Audio,
        signatures: [
            b"\xFF\xF4",
            b"\xFF\xF5",
            b"\xFF\xFC",
            b"\xFF\xFD",
        ],
    ),

    Mpeg12AudioLayer3: (
        name: "MPEG-1/2 Audio Layer III",
        short_name: "MP3",
        media_type: "audio/mpeg",
        extension: "mp3",
        kind: Audio,
        signatures: [
            b"\xFF\xE2",
            b"\xFF\xE3",
            b"\xFF\xF2",
            b"\xFF\xF3",
            b"\xFF\xFA",
            b"\xFF\xFB",
        ],
    ),

    Mpeg12Video: (
        name: "MPEG-1/2 Video",
        short_name: "MPG",
        media_type: "video/mpeg",
        extension: "mpg",
        kind: Video,
        signatures: [
            b"\x00\x00\x01\xB3",
            b"\x00\x00\x01\xBA",
        ],
    ),

    Mpeg2TransportStream: (
        name: "MPEG-2 Transport Stream",
        short_name: "TS",
        media_type: "video/mp2t",
        extension: "ts",
        kind: Video,
        signatures: [
            { 0: b"\x47", 188: b"\x47", 376: b"\x47" },
            { 0: b"\x47", 204: b"\x47", 408: b"\x47" },
        ],
    ),

    Mpeg4Part14: (
        name: "MPEG-4 Part 14",
        short_name: "MP4",
        media_type: "application/mp4",
        extension: "mp4",
        kind: Other,
        signatures: [
            { 4: b"ftypARRI" },
            { 4: b"ftypFACE" },
            { 4: b"ftypMSNV" },
            { 4: b"ftypNDAS" },
            { 4: b"ftypNDSC" },
            { 4: b"ftypNDSH" },
            { 4: b"ftypNDSM" },
            { 4: b"ftypNDSP" },
            { 4: b"ftypNDSS" },
            { 4: b"ftypNDXC" },
            { 4: b"ftypNDXH" },
            { 4: b"ftypNDXM" },
            { 4: b"ftypNDXP" },
            { 4: b"ftypNDXS" },
            { 4: b"ftypXAVC" },
            { 4: b"ftypav01" },
            { 4: b"ftypavc1" },
            { 4: b"ftypcaqv" },
            { 4: b"ftypccff" },
            { 4: b"ftypcmf2" },
            { 4: b"ftypcmfc" },
            { 4: b"ftypdash" },
            { 4: b"ftypdby1" },
            { 4: b"ftypisml" },
            { 4: b"ftypiso2" },
            { 4: b"ftypiso3" },
            { 4: b"ftypiso4" },
            { 4: b"ftypiso5" },
            { 4: b"ftypiso6" },
            { 4: b"ftypiso7" },
            { 4: b"ftypiso8" },
            { 4: b"ftypiso9" },
            { 4: b"ftypisoa" },
            { 4: b"ftypisob" },
            { 4: b"ftypisoc" },
            { 4: b"ftypisod" },
            { 4: b"ftypisom" },
            { 4: b"ftypmmp4" },
            { 4: b"ftypmobi" },
            { 4: b"ftypmp21" },
            { 4: b"ftypmp41" },
            { 4: b"ftypmp42" },
            { 4: b"ftypmp4v" },
            { 4: b"ftypmp71" },
            { 4: b"ftypmsdh" },
            { 4: b"ftypmsix" },
            { 4: b"ftypnvr1" },
            { 4: b"ftyppiff" },
        ],
    ),

    Mpeg4Part14Audio: (
        name: "MPEG-4 Part 14 Audio",
        short_name: "MP4",
        media_type: "audio/mp4",
        extension: "mp4",
        kind: Audio,
    ),

    Mpeg4Part14Subtitles: (
        name: "MPEG-4 Part 14 Subtitles",
        short_name: "MP4",
        media_type: "application/mp4",
        extension: "mp4",
        kind: Subtitle,
    ),

    Mpeg4Part14Video: (
        name: "MPEG-4 Part 14 Video",
        short_name: "MP4",
        media_type: "video/mp4",
        extension: "mp4",
        kind: Video,
    ),

    MpegDashMediaPresentationDescription: (
        name: "MPEG-DASH Media Presentation Description",
        short_name: "MPD",
        media_type: "application/dash+xml",
        extension: "mpd",
        kind: Playlist,
    ),

    MsDosBatch: (
        name: "MS-DOS Batch",
        short_name: "BAT",
        media_type: "text/x-msdos-batch",
        extension: "bat",
        kind: Other,
        signatures: [
            b"@ECHO OFF",
            b"@Echo Off",
            b"@Echo off",
            b"@echo off",
        ],
    ),

    MsDosExecutable: (
        name: "MS-DOS Executable",
        short_name: "EXE",
        media_type: "application/x-dosexec",
        extension: "exe",
        kind: Executable,
        signatures: [
            b"MZ",
            b"ZM",
        ],
    ),

    Mtv: (
        name: "MTV",
        media_type: "video/x-mtv",
        extension: "mtv",
        kind: Video,
        signatures: [{ 0: b"AMV", 43: b"MP3" }],
    ),

    MultiLayerArchive: (
        name: "Multi Layer Archive",
        short_name: "MLA",
        media_type: "application/x-mla",
        extension: "mla",
        kind: Archive,
        signatures: [
            b"MLA\x01\0\0\0",
            b"MLAFAAAA",
        ],
    ),

    MultiPictureFormat: (
        name: "Multi-Picture Format",
        short_name: "MPO",
        media_type: "image/x-mpo",
        extension: "mpo",
        kind: Image,
    ),

    MultiResolutionSeamlessImageDatabase: (
        name: "Multi-resolution Seamless Image Database",
        short_name: "MrSID",
        media_type: "image/x-mrsid",
        extension: "sid",
        kind: Image,
        signatures: [{ 0: b"msid", 5: b"\0" }],
    ),

    MultipleImageNetworkGraphics: (
        name: "Multiple-image Network Graphics",
        short_name: "MNG",
        media_type: "video/x-mng",
        extension: "mng",
        kind: Image,
        signatures: [b"\x8AMNG\r\n\x1A\n"],
    ),

    MultitrackerModule: (
        name: "MultiTracker Module",
        short_name: "MTM",
        media_type: "audio/x-mtm",
        extension: "mtm",
        kind: Audio,
        signatures: [b"MTM\x10"],
    ),

    Musepack: (
        name: "Musepack",
        short_name: "MPC",
        media_type: "audio/x-musepack",
        extension: "mpc",
        kind: Audio,
        signatures: [
            b"MP+",
            b"MPCK",
        ],
    ),

    Musescore: (
        name: "MuseScore",
        short_name: "MSCX",
        media_type: "application/x-musescore+xml",
        extension: "mscx",
        kind: Other,
    ),

    MusescoreZip: (
        name: "MuseScore ZIP",
        short_name: "MSCZ",
        media_type: "application/x-musescore",
        extension: "mscz",
        kind: Other,
    ),

    MusicEncodingInitiative: (
        name: "Music Encoding Initiative",
        short_name: "MEI",
        media_type: "application/x-mei+xml",
        extension: "mei",
        kind: Other,
    ),

    MusicalInstrumentDigitalInterface: (
        name: "Musical Instrument Digital Interface",
        short_name: "MIDI",
        media_type: "audio/midi",
        extension: "mid",
        kind: Audio,
        signatures: [b"MThd"],
    ),

    Musicxml: (
        name: "MusicXML",
        media_type: "application/vnd.recordare.musicxml+xml",
        extension: "musicxml",
        kind: Other,
    ),

    MusicxmlZip: (
        name: "MusicXML ZIP",
        short_name: "MXL",
        media_type: "application/vnd.recordare.musicxml",
        extension: "mxl",
        kind: Other,
    ),

    NationalImageryTransmissionFormat: (
        name: "National Imagery Transmission Format",
        short_name: "NITF",
        media_type: "application/vnd.nitf",
        extension: "ntf",
        kind: Geospatial,
        signatures: [
            b"NITF0",
            b"NSIF0",
        ],
    ),

    NavigationControlFile: (
        name: "Navigation Control File",
        short_name: "NCX",
        media_type: "application/x-dtbncx+xml",
        extension: "ncx",
        kind: Metadata,
    ),

    NearlyRawRasterData: (
        name: "Nearly Raw Raster Data",
        short_name: "NRRD",
        media_type: "image/x.nrrd",
        extension: "nrrd",
        kind: Image,
        signatures: [b"NRRD00"],
    ),

    NeogeoPocketColorRom: (
        name: "NEOGEO Pocket Color ROM",
        short_name: "NGPC",
        media_type: "application/x-neo-geo-pocket-color-rom",
        extension: "ngc",
        kind: Rom,
        signatures: [
            { 0: b" LICENSED BY SNK CORPORATION", 35: b"\x10" },
            { 0: b"COPYRIGHT BY SNK CORPORATION", 35: b"\x10" },
        ],
    ),

    NeogeoPocketRom: (
        name: "NEOGEO Pocket ROM",
        short_name: "NGP",
        media_type: "application/x-neo-geo-pocket-rom",
        extension: "ngp",
        kind: Rom,
        signatures: [
            b" LICENSED BY SNK CORPORATION",
            b"COPYRIGHT BY SNK CORPORATION",
        ],
    ),

    NesSoundFormat: (
        name: "NES Sound Format",
        short_name: "NSF",
        media_type: "audio/x-nsf",
        extension: "nsf",
        kind: Audio,
        signatures: [b"NESM\x1A"],
    ),

    NetworkCommonDataForm: (
        name: "Network Common Data Form",
        short_name: "netCDF",
        media_type: "application/x-netcdf",
        extension: "nc",
        kind: Other,
        signatures: [
            b"CDF\x01",
            b"CDF\x02",
            b"CDF\x05",
        ],
    ),

    NeuroimagingInformaticsTechnologyInitiative: (
        name: "Neuroimaging Informatics Technology Initiative",
        short_name: "NIfTI",
        media_type: "image/x.nifti",
        extension: "nii",
        kind: Image,
        signatures: [
            { 0: b"\x00\x00\x01\x5C", 344: b"n+1\0" },
            { 0: b"\x00\x00\x01\x5C", 344: b"ni1\0" },
            { 0: b"\x5C\x01\x00\x00", 344: b"n+1\0" },
            { 0: b"\x5C\x01\x00\x00", 344: b"ni1\0" },
            { 4: b"n+2\0\r\n\x1A\n" },
            { 4: b"ni2\0\r\n\x1A\n" },
        ],
    ),

    NewExecutable: (
        name: "New Executable",
        short_name: "NE",
        media_type: "application/x-ms-ne-executable",
        extension: "exe",
        kind: Executable,
    ),

    NikonElectronicFormat: (
        name: "Nikon Electronic Format",
        short_name: "NEF",
        media_type: "image/x-nikon-nef",
        extension: "nef",
        kind: Image,
        signatures: [
            {
                0: b"II\x2A\0\x08\0\0\0",
                10: b"\xFE\x00\x04\x00\x01\x00\x00\x00\x01\x00\x00\x00",
                22: b"\x03\x01\x03\x00\x01\x00\x00\x00\x06\x00\x00\x00",
                34: b"\x0F\x01\x02\x00\x12\x00\x00\x00",
            },
            {
                0: b"II\x2A\0\x08\0\0\0",
                82: b"\x0E\x01\x02\x00\x0B\x00\x00\x00",
                94: b"\x0F\x01\x02\x00\x06\x00\x00\x00",
                166: b"\x17\x01\x04\x00\x01\x00\x00\x00\x00\xE1\x00\x00",
            },
            {
                0: b"II\x2A\0\x08\0\0\0",
                82: b"\x0F\x01\x02\x00\x12\x00\x00\x00",
                154: b"\x17\x01\x04\x00\x01\x00\x00\x00\x00\xE1\x00\x00",
            },
            {
                0: b"MM\0\x2A\0\0\0\x08",
                82: b"\x01\x0F\x00\x02\x00\x00\x00\x12",
                154: b"\x01\x17\x00\x04\x00\x00\x00\x01\x00\x00\xE1\x00",
            },
            {
                0: b"MM\0\x2A\0\0\0\x08",
                94: b"\x01\x0F\x00\x02\x00\x00\x00\x12",
                154: b"\x01\x17\x00\x04\x00\x00\x00\x01\x00\x00\xE1\x00",
            },
        ],
    ),

    Nintendo64Rom: (
        name: "Nintendo 64 ROM",
        short_name: "N64",
        media_type: "application/x-n64-rom",
        extension: "z64",
        kind: Rom,
        signatures: [
            b"\x12\x40\x80\x37",
            b"\x37\x80\x40\x12",
            b"\x40\x12\x37\x80",
            b"\x80\x37\x12\x40",
        ],
    ),

    NintendoDsRom: (
        name: "Nintendo DS ROM",
        short_name: "NDS",
        media_type: "application/vnd.nintendo.nitro.rom",
        extension: "nds",
        kind: Rom,
        signatures: [
            { 192: b"\x24\xFF\xAE\x51\x69\x9A\xA2\x21" },
            { 192: b"\xC8\x60\x4F\xE2\x01\x70\x8F\xE2" },
        ],
    ),

    NintendoEntertainmentSystemRom: (
        name: "Nintendo Entertainment System ROM",
        short_name: "NES",
        media_type: "application/x-nes-rom",
        extension: "nes",
        kind: Rom,
        signatures: [b"NES\x1A"],
    ),

    NintendoRelocatableObject: (
        name: "Nintendo Relocatable Object",
        short_name: "NRO",
        media_type: "application/x-nintendo-switch-nro",
        extension: "nro",
        kind: Executable,
        signatures: [{ 16: b"NRO0" }],
    ),

    NintendoSharedObject: (
        name: "Nintendo Shared Object",
        short_name: "NSO",
        media_type: "application/x-nintendo-switch-nso",
        extension: "nso",
        kind: Executable,
        signatures: [b"NSO0"],
    ),

    NintendoSubmissionPackage: (
        name: "Nintendo Submission Package",
        short_name: "NSP",
        media_type: "application/x-nintendo-switch-nsp",
        extension: "nsp",
        kind: Package,
        signatures: [b"PFS0"],
    ),

    NintendoSwitchRom: (
        name: "Nintendo Switch ROM",
        short_name: "XCI",
        media_type: "application/x-nintendo-switch-xci",
        extension: "xci",
        kind: Rom,
        signatures: [
            { 256: b"HEAD", 269: b"\xE0" },
            { 256: b"HEAD", 269: b"\xE1" },
            { 256: b"HEAD", 269: b"\xE2" },
            { 256: b"HEAD", 269: b"\xF0" },
            { 256: b"HEAD", 269: b"\xF8" },
            { 256: b"HEAD", 269: b"\xFA" },
        ],
    ),

    NoteworthyComposer: (
        name: "NoteWorthy Composer",
        short_name: "NWC",
        media_type: "application/x-nwc",
        extension: "nwc",
        kind: Other,
        signatures: [
            b"[NWZ]\0",
            b"[NoteWorthy ArtWare]\0",
        ],
    ),

    NugetPackage: (
        name: "NuGet Package",
        short_name: "NUPKG",
        media_type: "application/x-nupkg",
        extension: "nupkg",
        kind: Package,
    ),

    NullsoftVideo: (
        name: "Nullsoft Video",
        short_name: "NSV",
        media_type: "video/x-nsv",
        extension: "nsv",
        kind: Video,
        signatures: [
            b"NSVf",
            b"NSVs",
        ],
    ),

    NumpyArray: (
        name: "NumPy Array",
        short_name: "NPY",
        media_type: "application/x-numpy-data",
        extension: "npy",
        kind: Other,
        signatures: [b"\x93NUMPY"],
    ),

    NumpyArrayZip: (
        name: "NumPy Array ZIP",
        short_name: "NPZ",
        media_type: "application/x-npz",
        extension: "npz",
        kind: Other,
    ),

    Nuppelvideo: (
        name: "NuppelVideo",
        short_name: "NUV",
        media_type: "video/x-nuv",
        extension: "nuv",
        kind: Video,
        signatures: [
            b"MythTVVideo\0",
            b"NuppelVideo\0",
        ],
    ),

    Nut: (
        name: "NUT",
        media_type: "video/x-nut",
        extension: "nut",
        kind: Video,
        signatures: [b"nut/multimedia container\0"],
    ),

    ObjectFileFormat: (
        name: "Object File Format",
        short_name: "OFF",
        media_type: "model/x-off",
        extension: "off",
        kind: Model,
    ),

    OctamedModule: (
        name: "OctaMED Module",
        short_name: "MED",
        media_type: "audio/x-med",
        extension: "med",
        kind: Audio,
        signatures: [
            b"MED\x02",
            b"MED\x03",
            b"MED\x04",
            b"MMD0\0",
            b"MMD1\0",
            b"MMD2\0",
            b"MMD3\0",
        ],
    ),

    OfficeOpenXmlDocument: (
        name: "Office Open XML Document",
        short_name: "DOCX",
        media_type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        extension: "docx",
        kind: Document,
    ),

    OfficeOpenXmlPresentation: (
        name: "Office Open XML Presentation",
        short_name: "PPTX",
        media_type: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        extension: "pptx",
        kind: Presentation,
    ),

    OfficeOpenXmlSpreadsheet: (
        name: "Office Open XML Spreadsheet",
        short_name: "XLSX",
        media_type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        extension: "xlsx",
        kind: Spreadsheet,
    ),

    OggFlac: (
        name: "Ogg FLAC",
        short_name: "OGA",
        media_type: "audio/ogg",
        extension: "oga",
        kind: Audio,
        signatures: [{ 0: b"OggS", 28: b"\x7FFLAC" }],
    ),

    OggMedia: (
        name: "Ogg Media",
        short_name: "OGM",
        media_type: "video/ogg",
        extension: "ogm",
        kind: Video,
        signatures: [{ 0: b"OggS", 28: b"\x01video" }],
    ),

    OggMultiplexProfile: (
        name: "Ogg Multiplex Profile",
        short_name: "OGX",
        media_type: "application/ogg",
        extension: "ogx",
        kind: Other,
        signatures: [b"OggS"],
    ),

    OggOpus: (
        name: "Ogg Opus",
        short_name: "Opus",
        media_type: "audio/ogg",
        extension: "opus",
        kind: Audio,
        signatures: [{ 0: b"OggS", 28: b"OpusHead" }],
    ),

    OggSpeex: (
        name: "Ogg Speex",
        short_name: "Speex",
        media_type: "audio/ogg",
        extension: "spx",
        kind: Audio,
        signatures: [{ 0: b"OggS", 28: b"Speex  " }],
    ),

    OggTheora: (
        name: "Ogg Theora",
        short_name: "Theora",
        media_type: "video/ogg",
        extension: "ogv",
        kind: Video,
        signatures: [
            { 0: b"OggS", 28: b"fishead\0", 120: b"\x80theora" },
            { 0: b"OggS", 28: b"fishead\0", 136: b"\x80theora" },
            { 0: b"OggS", 28: b"\x80theora" },
        ],
    ),

    OggVorbis: (
        name: "Ogg Vorbis",
        short_name: "Vorbis",
        media_type: "audio/ogg",
        extension: "ogg",
        kind: Audio,
        signatures: [{ 0: b"OggS", 28: b"\x01vorbis" }],
    ),

    OktalyzerModule: (
        name: "Oktalyzer Module",
        short_name: "OKT",
        media_type: "audio/x-okt",
        extension: "okt",
        kind: Audio,
        signatures: [b"OKTASONG"],
    ),

    OlympusRawFormat: (
        name: "Olympus RAW Format",
        short_name: "ORF",
        media_type: "image/x-olympus-orf",
        extension: "orf",
        kind: Image,
        signatures: [
            b"IIRO",
            b"IIRS",
            b"MMOR",
        ],
    ),

    OpenWordProcessorMarkupLanguage: (
        name: "Open Word-Processor Markup Language",
        short_name: "HWPX",
        media_type: "application/hwp+zip",
        extension: "hwpx",
        kind: Document,
    ),

    OpenXmlPaperSpecification: (
        name: "Open XML Paper Specification",
        short_name: "OpenXPS",
        media_type: "application/oxps",
        extension: "oxps",
        kind: Document,
    ),

    OpendocumentDatabase: (
        name: "OpenDocument Database",
        short_name: "ODB",
        media_type: "application/vnd.oasis.opendocument.base",
        extension: "odb",
        kind: Database,
    ),

    OpendocumentFormula: (
        name: "OpenDocument Formula",
        short_name: "ODF",
        media_type: "application/vnd.oasis.opendocument.formula",
        extension: "odf",
        kind: Formula,
    ),

    OpendocumentFormulaTemplate: (
        name: "OpenDocument Formula Template",
        short_name: "OTF",
        media_type: "application/vnd.oasis.opendocument.formula-template",
        extension: "otf",
        kind: Formula,
    ),

    OpendocumentGlobalText: (
        name: "OpenDocument Global Text",
        short_name: "ODM",
        media_type: "application/vnd.oasis.opendocument.text-master",
        extension: "odm",
        kind: Document,
    ),

    OpendocumentGlobalTextTemplate: (
        name: "OpenDocument Global Text Template",
        short_name: "OTM",
        media_type: "application/vnd.oasis.opendocument.text-master-template",
        extension: "otm",
        kind: Document,
    ),

    OpendocumentGraphics: (
        name: "OpenDocument Graphics",
        short_name: "ODG",
        media_type: "application/vnd.oasis.opendocument.graphics",
        extension: "odg",
        kind: Image,
    ),

    OpendocumentGraphicsFlatXml: (
        name: "OpenDocument Graphics Flat XML",
        short_name: "FODG",
        media_type: "application/vnd.oasis.opendocument.graphics-flat-xml",
        extension: "fodg",
        kind: Image,
    ),

    OpendocumentGraphicsTemplate: (
        name: "OpenDocument Graphics Template",
        short_name: "OTG",
        media_type: "application/vnd.oasis.opendocument.graphics-template",
        extension: "otg",
        kind: Image,
    ),

    OpendocumentPresentation: (
        name: "OpenDocument Presentation",
        short_name: "ODP",
        media_type: "application/vnd.oasis.opendocument.presentation",
        extension: "odp",
        kind: Presentation,
    ),

    OpendocumentPresentationFlatXml: (
        name: "OpenDocument Presentation Flat XML",
        short_name: "FODP",
        media_type: "application/vnd.oasis.opendocument.presentation-flat-xml",
        extension: "fodp",
        kind: Presentation,
    ),

    OpendocumentPresentationTemplate: (
        name: "OpenDocument Presentation Template",
        short_name: "OTP",
        media_type: "application/vnd.oasis.opendocument.presentation-template",
        extension: "otp",
        kind: Presentation,
    ),

    OpendocumentSpreadsheet: (
        name: "OpenDocument Spreadsheet",
        short_name: "ODS",
        media_type: "application/vnd.oasis.opendocument.spreadsheet",
        extension: "ods",
        kind: Spreadsheet,
    ),

    OpendocumentSpreadsheetFlatXml: (
        name: "OpenDocument Spreadsheet Flat XML",
        short_name: "FODS",
        media_type: "application/vnd.oasis.opendocument.spreadsheet-flat-xml",
        extension: "fods",
        kind: Spreadsheet,
    ),

    OpendocumentSpreadsheetTemplate: (
        name: "OpenDocument Spreadsheet Template",
        short_name: "OTS",
        media_type: "application/vnd.oasis.opendocument.spreadsheet-template",
        extension: "ots",
        kind: Spreadsheet,
    ),

    OpendocumentText: (
        name: "OpenDocument Text",
        short_name: "ODT",
        media_type: "application/vnd.oasis.opendocument.text",
        extension: "odt",
        kind: Document,
    ),

    OpendocumentTextFlatXml: (
        name: "OpenDocument Text Flat XML",
        short_name: "FODT",
        media_type: "application/vnd.oasis.opendocument.text-flat-xml",
        extension: "fodt",
        kind: Document,
    ),

    OpendocumentTextTemplate: (
        name: "OpenDocument Text Template",
        short_name: "OTT",
        media_type: "application/vnd.oasis.opendocument.text-template",
        extension: "ott",
        kind: Document,
    ),

    Openexr: (
        name: "OpenEXR",
        short_name: "EXR",
        media_type: "image/x-exr",
        extension: "exr",
        kind: Image,
        signatures: [b"\x76\x2F\x31\x01"],
    ),

    OpenmgAudio: (
        name: "OpenMG Audio",
        short_name: "OMA",
        media_type: "audio/x-oma",
        extension: "oma",
        kind: Audio,
        signatures: [
            b"EA3\x01\0",
            b"ea3\x03",
        ],
    ),

    Opennurbs: (
        name: "openNURBS",
        short_name: "3DM",
        media_type: "model/x-3dm",
        extension: "3dm",
        kind: Model,
        signatures: [b"3D Geometry File Format"],
    ),

    OpenofficeOrgXmlDrawing: (
        name: "OpenOffice.org XML Drawing",
        short_name: "SXD",
        media_type: "application/vnd.sun.xml.draw",
        extension: "sxd",
        kind: Image,
    ),

    OpenofficeOrgXmlDrawingTemplate: (
        name: "OpenOffice.org XML Drawing Template",
        short_name: "STD",
        media_type: "application/vnd.sun.xml.draw.template",
        extension: "std",
        kind: Image,
    ),

    OpenofficeOrgXmlFormula: (
        name: "OpenOffice.org XML Formula",
        short_name: "SXM",
        media_type: "application/vnd.sun.xml.math",
        extension: "sxm",
        kind: Formula,
    ),

    OpenofficeOrgXmlMasterDocument: (
        name: "OpenOffice.org XML Master Document",
        short_name: "SXG",
        media_type: "application/vnd.sun.xml.writer.global",
        extension: "sxg",
        kind: Document,
    ),

    OpenofficeOrgXmlPresentation: (
        name: "OpenOffice.org XML Presentation",
        short_name: "SXI",
        media_type: "application/vnd.sun.xml.impress",
        extension: "sxi",
        kind: Presentation,
    ),

    OpenofficeOrgXmlPresentationTemplate: (
        name: "OpenOffice.org XML Presentation Template",
        short_name: "STI",
        media_type: "application/vnd.sun.xml.impress.template",
        extension: "sti",
        kind: Presentation,
    ),

    OpenofficeOrgXmlSpreadsheet: (
        name: "OpenOffice.org XML Spreadsheet",
        short_name: "SXC",
        media_type: "application/vnd.sun.xml.calc",
        extension: "sxc",
        kind: Spreadsheet,
    ),

    OpenofficeOrgXmlSpreadsheetTemplate: (
        name: "OpenOffice.org XML Spreadsheet Template",
        short_name: "STC",
        media_type: "application/vnd.sun.xml.calc.template",
        extension: "stc",
        kind: Spreadsheet,
    ),

    OpenofficeOrgXmlTextDocument: (
        name: "OpenOffice.org XML Text Document",
        short_name: "SXW",
        media_type: "application/vnd.sun.xml.writer",
        extension: "sxw",
        kind: Document,
    ),

    OpenofficeOrgXmlTextDocumentTemplate: (
        name: "OpenOffice.org XML Text Document Template",
        short_name: "STW",
        media_type: "application/vnd.sun.xml.writer.template",
        extension: "stw",
        kind: Document,
    ),

    Openraster: (
        name: "OpenRaster",
        short_name: "ORA",
        media_type: "image/openraster",
        extension: "ora",
        kind: Image,
    ),

    OpenstreetmapProtocolbufferBinaryFormat: (
        name: "OpenStreetMap Protocolbuffer Binary Format",
        short_name: "PBF",
        media_type: "application/x-osm-pbf",
        extension: "pbf",
        kind: Geospatial,
        signatures: [{ 4: b"\n\tOSMHeader" }],
    ),

    OpenstreetmapXml: (
        name: "OpenStreetMap XML",
        short_name: "OSM",
        media_type: "application/vnd.openstreetmap.data+xml",
        extension: "osm",
        kind: Geospatial,
    ),

    Opentype: (
        name: "OpenType",
        short_name: "OTF",
        media_type: "font/otf",
        extension: "otf",
        kind: Font,
        signatures: [b"OTTO\0"],
    ),

    OptimizedDalvikExecutable: (
        name: "Optimized Dalvik Executable",
        short_name: "ODEX",
        media_type: "application/x-odex",
        extension: "odex",
        kind: Executable,
        signatures: [b"dey\n"],
    ),

    Os2Icon: (
        name: "OS/2 Icon",
        short_name: "ICO",
        media_type: "image/x-os2-ico",
        extension: "ico",
        kind: Image,
        signatures: [
            { 0: b"BA", 4: b"\0\0", 14: b"CI" },
            { 0: b"BA", 4: b"\0\0", 14: b"IC" },
            { 0: b"CI", 4: b"\0\0", 14: b"\x0C\0\0\0" },
            { 0: b"CI", 4: b"\0\0", 14: b"\x40\0\0\0" },
            { 0: b"IC", 4: b"\0\0", 14: b"\x0C\0\0\0" },
            { 0: b"IC", 4: b"\0\0", 14: b"\x40\0\0\0" },
        ],
    ),

    OutlookItem: (
        name: "Outlook Item",
        short_name: "MSG",
        media_type: "application/vnd.ms-outlook",
        extension: "msg",
        kind: Other,
    ),

    Pack200: (
        name: "Pack200",
        media_type: "application/x-java-pack200",
        extension: "pack",
        kind: Compressed,
        signatures: [b"\xCA\xFE\xD0\x0D"],
    ),

    PaintshopProImage: (
        name: "PaintShop Pro Image",
        short_name: "PSP",
        media_type: "image/x-paintshoppro",
        extension: "pspimage",
        kind: Image,
        signatures: [b"Paint Shop Pro Image File\n\x1A"],
    ),

    PanasonicRaw: (
        name: "Panasonic RAW",
        short_name: "RW2",
        media_type: "image/x-panasonic-rw2",
        extension: "rw2",
        kind: Image,
        signatures: [
            b"II\x55\0\x08\0\0\0",
            b"II\x55\0\x18\0\0\0\x88\xE7\x74\xD8",
        ],
    ),

    PcapCapture: (
        name: "PCAP Capture",
        short_name: "pcap",
        media_type: "application/vnd.tcpdump.pcap",
        extension: "pcap",
        kind: Other,
        signatures: [
            b"\x4D\x3C\xB2\xA1",
            b"\xA1\xB2\x3C\x4D",
            b"\xA1\xB2\xC3\xD4",
            b"\xD4\xC3\xB2\xA1",
        ],
    ),

    PcapNowGenericCapture: (
        name: "PCAP Now Generic Capture",
        short_name: "pcapng",
        media_type: "application/x-pcapng",
        extension: "pcapng",
        kind: Other,
        signatures: [
            { 0: b"\x0A\x0D\x0D\x0A", 8: b"\x1A\x2B\x3C\x4D" },
            { 0: b"\x0A\x0D\x0D\x0A", 8: b"\x4D\x3C\x2B\x1A" },
        ],
    ),

    PemCertificate: (
        name: "PEM Certificate",
        short_name: "PEM",
        media_type: "application/pem-certificate-chain",
        extension: "crt",
        kind: Other,
        signatures: [
            b"-----BEGIN CERTIFICATE-----",
            b"-----BEGIN TRUSTED CERTIFICATE-----",
            b"-----BEGIN X509 CERTIFICATE-----",
        ],
    ),

    PemCertificateRevocationList: (
        name: "PEM Certificate Revocation List",
        short_name: "CRL",
        media_type: "application/x-pem-file",
        extension: "crl",
        kind: Other,
        signatures: [b"-----BEGIN X509 CRL-----"],
    ),

    PemCertificateSigningRequest: (
        name: "PEM Certificate Signing Request",
        short_name: "CSR",
        media_type: "application/x-pem-file",
        extension: "csr",
        kind: Other,
        signatures: [
            b"-----BEGIN CERTIFICATE REQUEST-----",
            b"-----BEGIN NEW CERTIFICATE REQUEST-----",
        ],
    ),

    PemPrivateKey: (
        name: "PEM Private Key",
        short_name: "PEM",
        media_type: "application/x-pem-file",
        extension: "key",
        kind: Other,
        signatures: [
            b"-----BEGIN DSA PRIVATE KEY-----",
            { 0: b"-----BEGIN EC PARAMETERS-----", 71: b"-----BEGIN EC PRIVATE KEY-----" },
            { 0: b"-----BEGIN EC PARAMETERS-----", 74: b"-----BEGIN EC PRIVATE KEY-----" },
            { 0: b"-----BEGIN EC PARAMETERS-----", 75: b"-----BEGIN EC PRIVATE KEY-----" },
            { 0: b"-----BEGIN EC PARAMETERS-----", 78: b"-----BEGIN EC PRIVATE KEY-----" },
            b"-----BEGIN EC PRIVATE KEY-----",
            b"-----BEGIN ECDSA PRIVATE KEY-----",
            b"-----BEGIN ENCRYPTED PRIVATE KEY-----",
            b"-----BEGIN OPENSSH PRIVATE KEY-----",
            b"-----BEGIN PRIVATE KEY-----",
            b"-----BEGIN RSA PRIVATE KEY-----",
        ],
    ),

    PemPublicKey: (
        name: "PEM Public Key",
        short_name: "PEM",
        media_type: "application/x-pem-file",
        extension: "pub",
        kind: Other,
        signatures: [
            b"-----BEGIN DSA PUBLIC KEY-----",
            b"-----BEGIN EC PUBLIC KEY-----",
            b"-----BEGIN ECDSA PUBLIC KEY-----",
            b"-----BEGIN PUBLIC KEY-----",
            b"-----BEGIN RSA PUBLIC KEY-----",
        ],
    ),

    PentaxElectronicFile: (
        name: "Pentax Electronic File",
        short_name: "PEF",
        media_type: "image/x-pentax-pef",
        extension: "pef",
        kind: Image,
    ),

    PerlScript: (
        name: "Perl Script",
        media_type: "text/x-perl",
        extension: "pl",
        kind: Other,
        signatures: [
            b"#!/usr/bin/env perl",
            b"#!/usr/bin/perl",
        ],
    ),

    PersonalStorageTable: (
        name: "Personal Storage Table",
        short_name: "PST",
        media_type: "application/vnd.ms-outlook",
        extension: "pst",
        kind: Other,
        signatures: [b"!BDN"],
    ),

    PgpMessage: (
        name: "PGP Message",
        short_name: "PGP",
        media_type: "application/pgp-encrypted",
        extension: "asc",
        kind: Other,
        signatures: [b"-----BEGIN PGP MESSAGE-----"],
    ),

    PgpPrivateKeyBlock: (
        name: "PGP Private Key Block",
        short_name: "PGP",
        media_type: "application/pgp-keys",
        extension: "asc",
        kind: Other,
        signatures: [b"-----BEGIN PGP PRIVATE KEY BLOCK-----"],
    ),

    PgpPublicKeyBlock: (
        name: "PGP Public Key Block",
        short_name: "PGP",
        media_type: "application/pgp-keys",
        extension: "asc",
        kind: Other,
        signatures: [b"-----BEGIN PGP PUBLIC KEY BLOCK-----"],
    ),

    PgpSignature: (
        name: "PGP Signature",
        short_name: "PGP",
        media_type: "application/pgp-signature",
        extension: "asc",
        kind: Other,
        signatures: [b"-----BEGIN PGP SIGNATURE-----"],
    ),

    PgpSignedMessage: (
        name: "PGP Signed Message",
        short_name: "PGP",
        media_type: "application/pgp",
        extension: "asc",
        kind: Other,
        signatures: [b"-----BEGIN PGP SIGNED MESSAGE-----"],
    ),

    PhantomCine: (
        name: "Phantom Cine",
        short_name: "Cine",
        media_type: "video/x-cine",
        extension: "cine",
        kind: Video,
        signatures: [{ 0: b"CI\x2C\0", 5: b"\x00", 7: b"\x00", 24: b"\x2C\x00\x00\x00" }],
    ),

    PictureExchange: (
        name: "Picture Exchange",
        short_name: "PCX",
        media_type: "image/vnd.zbrush.pcx",
        extension: "pcx",
        kind: Image,
        signatures: [
            { 0: b"\x0A\x00\x00", 64: b"\x00" },
            { 0: b"\x0A\x00\x01", 64: b"\x00" },
            { 0: b"\x0A\x02\x00", 64: b"\x00" },
            { 0: b"\x0A\x02\x01", 64: b"\x00" },
            { 0: b"\x0A\x03\x00", 64: b"\x00" },
            { 0: b"\x0A\x03\x01", 64: b"\x00" },
            { 0: b"\x0A\x04\x00", 64: b"\x00" },
            { 0: b"\x0A\x04\x01", 64: b"\x00" },
            { 0: b"\x0A\x05\x00", 64: b"\x00" },
            { 0: b"\x0A\x05\x01", 64: b"\x00" },
        ],
    ),

    Pkcs12: (
        name: "PKCS #12",
        short_name: "P12",
        media_type: "application/pkcs12",
        extension: "p12",
        kind: Other,
        signatures: [
            { 0: b"\x30\x80\x02\x01\x03\x30\x80\x06\x09\x2A\x86\x48\x86\xF7\x0D\x01\x07" },
            {
                0: b"\x30\x82",
                4: b"\x02\x01\x03\x30\x82",
                11: b"\x06\x09\x2A\x86\x48\x86\xF7\x0D\x01\x07",
            },
            {
                0: b"\x30\x83",
                5: b"\x02\x01\x03\x30\x83",
                13: b"\x06\x09\x2A\x86\x48\x86\xF7\x0D\x01\x07",
            },
        ],
    ),

    PlainText: (
        name: "Plain Text",
        short_name: "TXT",
        media_type: "text/plain",
        extension: "txt",
        kind: Other,
    ),

    PlaystationVag: (
        name: "PlayStation VAG",
        short_name: "VAG",
        media_type: "audio/x-vag",
        extension: "vag",
        kind: Audio,
        signatures: [b"VAGp\0"],
    ),

    Pmarc: (
        name: "PMarc",
        short_name: "PMA",
        media_type: "application/x-lzh-compressed",
        extension: "pma",
        kind: Archive,
        signatures: [
            { 2: b"-pc1-" },
            { 2: b"-pm0-" },
            { 2: b"-pm1-" },
            { 2: b"-pm2-" },
            { 2: b"-pms-" },
        ],
    ),

    Pmtiles: (
        name: "PMTiles",
        media_type: "application/vnd.pmtiles",
        extension: "pmtiles",
        kind: Geospatial,
        signatures: [b"PMTiles"],
    ),

    PointCloudData: (
        name: "Point Cloud Data",
        short_name: "PCD",
        media_type: "model/x-pcd",
        extension: "pcd",
        kind: Model,
        signatures: [
            b"# .PCD v",
            b"VERSION .7\nFIELDS ",
            b"VERSION 0.7\nFIELDS ",
        ],
    ),

    PolyTrackerModule: (
        name: "Poly Tracker Module",
        short_name: "PTM",
        media_type: "audio/x-ptm",
        extension: "ptm",
        kind: Audio,
        signatures: [{ 28: b"\x1A", 44: b"PTMF" }],
    ),

    PolygonFileFormatAscii: (
        name: "Polygon File Format ASCII",
        short_name: "PLY",
        media_type: "model/x-ply",
        extension: "ply",
        kind: Model,
        signatures: [
            b"ply\nformat ascii",
            b"ply\r\nformat ascii",
            b"ply\rformat ascii",
        ],
    ),

    PolygonFileFormatBinary: (
        name: "Polygon File Format Binary",
        short_name: "PLY",
        media_type: "model/x-ply",
        extension: "ply",
        kind: Model,
        signatures: [
            b"ply\nformat binary_big_endian",
            b"ply\nformat binary_little_endian",
            b"ply\r\nformat binary_big_endian",
            b"ply\r\nformat binary_little_endian",
            b"ply\rformat binary_big_endian",
            b"ply\rformat binary_little_endian",
        ],
    ),

    PolygonModelData: (
        name: "Polygon Model Data",
        short_name: "PMD",
        media_type: "model/x-pmd",
        extension: "pmd",
        kind: Model,
        signatures: [b"Pmd\0\0\x80\x3F"],
    ),

    PolygonModelExtended: (
        name: "Polygon Model eXtended",
        short_name: "PMX",
        media_type: "model/x-pmx",
        extension: "pmx",
        kind: Model,
        signatures: [
            b"PMX \0\0\0\x40",
            b"PMX \x66\x66\x06\x40",
        ],
    ),

    PortableArbitraryMap: (
        name: "Portable Arbitrary Map",
        short_name: "PAM",
        media_type: "image/x-portable-arbitrarymap",
        extension: "pam",
        kind: Image,
        signatures: [
            b"P7\t",
            b"P7\n",
            b"P7\r",
        ],
    ),

    PortableBitMap: (
        name: "Portable Bit Map",
        short_name: "PBM",
        media_type: "image/x-portable-bitmap",
        extension: "pbm",
        kind: Image,
        signatures: [
            b"P1\t",
            b"P1\n",
            b"P1\r",
            b"P1 ",
            b"P4\t",
            b"P4\n",
            b"P4\r",
            b"P4 ",
        ],
    ),

    PortableCompiledFormat: (
        name: "Portable Compiled Format",
        short_name: "PCF",
        media_type: "application/x-font-pcf",
        extension: "pcf",
        kind: Font,
        signatures: [b"\x01fcp"],
    ),

    PortableDocumentFormat: (
        name: "Portable Document Format",
        short_name: "PDF",
        media_type: "application/pdf",
        extension: "pdf",
        kind: Document,
        signatures: [b"%PDF-"],
    ),

    PortableExecutable: (
        name: "Portable Executable",
        short_name: "PE",
        media_type: "application/vnd.microsoft.portable-executable",
        extension: "exe",
        kind: Executable,
    ),

    PortableFloatmap: (
        name: "Portable FloatMap",
        short_name: "PFM",
        media_type: "image/x-pfm",
        extension: "pfm",
        kind: Image,
        signatures: [
            b"PF\t",
            b"PF\n",
            b"PF\r",
            b"PF ",
            b"Pf\t",
            b"Pf\n",
            b"Pf\r",
            b"Pf ",
        ],
    ),

    PortableGrayMap: (
        name: "Portable Gray Map",
        short_name: "PGM",
        media_type: "image/x-portable-graymap",
        extension: "pgm",
        kind: Image,
        signatures: [
            b"P2\t",
            b"P2\n",
            b"P2\r",
            b"P2 ",
            b"P5\t",
            b"P5\n",
            b"P5\r",
            b"P5 ",
        ],
    ),

    PortableNetworkGraphics: (
        name: "Portable Network Graphics",
        short_name: "PNG",
        media_type: "image/png",
        extension: "png",
        kind: Image,
        signatures: [b"\x89PNG\r\n\x1A\n"],
    ),

    PortablePixelMap: (
        name: "Portable Pixel Map",
        short_name: "PPM",
        media_type: "image/x-portable-pixmap",
        extension: "ppm",
        kind: Image,
        signatures: [
            b"P3\t",
            b"P3\n",
            b"P3\r",
            b"P3 ",
            b"P6\t",
            b"P6\n",
            b"P6\r",
            b"P6 ",
        ],
    ),

    Postscript: (
        name: "PostScript",
        short_name: "PS",
        media_type: "application/postscript",
        extension: "ps",
        kind: Document,
        signatures: [
            b"\x04%!",
            b"%!",
        ],
    ),

    PowerTab: (
        name: "Power Tab",
        short_name: "PTB",
        media_type: "application/x-power-tab",
        extension: "ptb",
        kind: Other,
        signatures: [{ 0: b"ptab", 5: b"\0" }],
    ),

    PowervrTexture: (
        name: "PowerVR Texture",
        short_name: "PVR",
        media_type: "image/x-pvr",
        extension: "pvr",
        kind: Image,
        signatures: [
            b"\x03RVP",
            b"PVR\x03",
            { 0: b"\x34\0\0\0", 44: b"PVR!" },
        ],
    ),

    PrinterFontAscii: (
        name: "Printer Font ASCII",
        short_name: "PFA",
        media_type: "application/x-font-type1",
        extension: "pfa",
        kind: Font,
        signatures: [
            b"%!FontType1",
            b"%!PS-Adobe-3.0 Resource-Font",
            b"%!PS-AdobeFont",
        ],
    ),

    PrinterFontBinary: (
        name: "Printer Font Binary",
        short_name: "PFB",
        media_type: "application/x-font-type1",
        extension: "pfb",
        kind: Font,
        signatures: [
            { 0: b"\x80\x01", 6: b"%!" },
            { 0: b"\x80\x01", 6: b"%PS-AdobeFont" },
        ],
    ),

    PrinterFontMetrics: (
        name: "Printer Font Metrics",
        short_name: "PFM",
        media_type: "application/x-font-pfm",
        extension: "pfm",
        kind: Font,
    ),

    PrivacyEnhancedMail: (
        name: "Privacy-Enhanced Mail",
        short_name: "PEM",
        media_type: "application/x-pem-file",
        extension: "pem",
        kind: Other,
        signatures: [b"-----BEGIN "],
    ),

    ProgramDatabase: (
        name: "Program Database",
        short_name: "PDB",
        media_type: "application/x-ms-pdb",
        extension: "pdb",
        kind: Metadata,
        signatures: [
            { 0: b"BSJB", 16: b"PDB v1.0" },
            b"Microsoft C/C++ MSF 7.00\r\n\x1ADS\0\0\0",
            b"Microsoft C/C++ program database 2.00\r\n\x1AJG\0\0",
        ],
    ),

    ProgressiveGraphicsFile: (
        name: "Progressive Graphics File",
        short_name: "PGF",
        media_type: "image/x-pgf",
        extension: "pgf",
        kind: Image,
        signatures: [
            b"PGF\x06",
            b"PGF\x0E",
            b"PGF\x16",
            b"PGF\x1E",
            { 0: b"PGF\x36", 7: b"\x00" },
            { 0: b"PGF\x3E", 7: b"\x00" },
            { 0: b"PGF\x76", 7: b"\x00" },
            { 0: b"PGF\x7E", 7: b"\x00" },
        ],
    ),

    PropertyListBinary: (
        name: "Property List Binary",
        short_name: "plist",
        media_type: "application/x-bplist",
        extension: "plist",
        kind: Other,
        signatures: [b"bplist"],
    ),

    PropertyListXml: (
        name: "Property List XML",
        short_name: "plist",
        media_type: "application/x-plist",
        extension: "plist",
        kind: Other,
    ),

    ProteinDataBank: (
        name: "Protein Data Bank",
        short_name: "PDB",
        media_type: "chemical/x-pdb",
        extension: "pdb",
        kind: Model,
        signatures: [{ 0: b"HEADER    ", 52: b"-", 56: b"-" }],
    ),

    ProtrackerStudioModule: (
        name: "Protracker Studio Module",
        short_name: "PSM",
        media_type: "audio/x-psm",
        extension: "psm",
        kind: Audio,
        signatures: [
            { 0: b"PSM ", 8: b"FILE" },
            { 0: b"PSM\xFE", 63: b"\x1A" },
        ],
    ),

    PythonBytecode: (
        name: "Python Bytecode",
        short_name: "PYC",
        media_type: "application/x-python-bytecode",
        extension: "pyc",
        kind: Executable,
    ),

    PythonPickle: (
        name: "Python Pickle",
        short_name: "Pickle",
        media_type: "application/x-python-pickle",
        extension: "pkl",
        kind: Other,
    ),

    PythonScript: (
        name: "Python Script",
        media_type: "text/x-python",
        extension: "py",
        kind: Other,
        signatures: [
            b"#!/usr/bin/env python",
            b"#!/usr/bin/python",
            b"#!/usr/local/bin/python",
        ],
    ),

    QemuCopyOnWrite: (
        name: "QEMU Copy On Write",
        short_name: "qcow",
        media_type: "application/x-qemu-disk",
        extension: "qcow2",
        kind: Disk,
        signatures: [b"QFI\xFB"],
    ),

    QgisProject: (
        name: "QGIS Project",
        short_name: "QGS",
        media_type: "application/x-qgis-project",
        extension: "qgs",
        kind: Geospatial,
    ),

    QgisProjectZip: (
        name: "QGIS Project ZIP",
        short_name: "QGZ",
        media_type: "application/x-qgis-project-container",
        extension: "qgz",
        kind: Geospatial,
    ),

    Quake2Model: (
        name: "Quake II Model",
        short_name: "MD2",
        media_type: "model/x-md2",
        extension: "md2",
        kind: Model,
        signatures: [b"IDP2\x08\0\0\0"],
    ),

    Quake3Model: (
        name: "Quake III Model",
        short_name: "MD3",
        media_type: "model/x-md3",
        extension: "md3",
        kind: Model,
        signatures: [b"IDP3\x0F\0\0\0"],
    ),

    QuakeModel: (
        name: "Quake Model",
        short_name: "MDL",
        media_type: "model/x-quake-mdl",
        extension: "mdl",
        kind: Model,
        signatures: [b"IDPO\x06\0\0\0"],
    ),

    QualcommPurevoice: (
        name: "Qualcomm PureVoice",
        short_name: "QCP",
        media_type: "audio/qcelp",
        extension: "qcp",
        kind: Audio,
        signatures: [{ 0: b"RIFF", 8: b"QLCM" }],
    ),

    QuattroProSpreadsheet: (
        name: "Quattro Pro Spreadsheet",
        short_name: "QPW",
        media_type: "application/x-quattropro",
        extension: "qpw",
        kind: Spreadsheet,
        signatures: [
            b"\x00\x00\x02\x00\x01\x10",
            b"\x00\x00\x02\x00\x02\x10",
            b"\x00\x00\x02\x00\x20\x51",
            b"\x00\x00\x02\x00\x21\x51",
        ],
    ),

    Quick3d: (
        name: "quick3D",
        short_name: "Q3O",
        media_type: "model/x-q3o",
        extension: "q3o",
        kind: Model,
        signatures: [
            b"quick3Do",
            b"quick3Ds",
        ],
    ),

    QuickdrawPicture: (
        name: "QuickDraw Picture",
        short_name: "PICT",
        media_type: "image/x-pict",
        extension: "pct",
        kind: Image,
        signatures: [
            { 10: b"\x00\x11\x02\xFF\x0C\x00" },
            { 522: b"\x00\x11\x02\xFF\x0C\x00" },
            { 522: b"\x11\x01\x01\x00\x0A" },
        ],
    ),

    QuiteOkAudio: (
        name: "Quite OK Audio",
        short_name: "QOA",
        media_type: "audio/x-qoa",
        extension: "qoa",
        kind: Audio,
        signatures: [b"qoaf"],
    ),

    QuiteOkImage: (
        name: "Quite OK Image",
        short_name: "QOI",
        media_type: "image/x-qoi",
        extension: "qoi",
        kind: Image,
        signatures: [b"qoif"],
    ),

    RadianceHdr: (
        name: "Radiance HDR",
        short_name: "HDR",
        media_type: "image/vnd.radiance",
        extension: "hdr",
        kind: Image,
        signatures: [
            b"#?RADIANCE\n",
            b"#?RGBE\n",
        ],
    ),

    RealTrackerModule: (
        name: "Real Tracker Module",
        short_name: "RTM",
        media_type: "audio/x-rtm",
        extension: "rtm",
        kind: Audio,
        signatures: [{ 0: b"RTMM ", 37: b"\x1A" }],
    ),

    Realaudio: (
        name: "RealAudio",
        short_name: "RA",
        media_type: "audio/x-pn-realaudio",
        extension: "ra",
        kind: Audio,
        signatures: [b".ra\xFD"],
    ),

    ReallySimpleSyndication: (
        name: "Really Simple Syndication",
        short_name: "RSS",
        media_type: "application/rss+xml",
        extension: "rss",
        kind: Other,
    ),

    Realmedia: (
        name: "RealMedia",
        short_name: "RM",
        media_type: "application/vnd.rn-realmedia",
        extension: "rm",
        kind: Other,
        signatures: [b".RMF\0\0\0\x12"],
    ),

    Realvideo: (
        name: "RealVideo",
        short_name: "RV",
        media_type: "video/vnd.rn-realvideo",
        extension: "rv",
        kind: Video,
    ),

    RedcodeRaw: (
        name: "REDCODE RAW",
        short_name: "R3D",
        media_type: "video/x-red-r3d",
        extension: "r3d",
        kind: Video,
        signatures: [
            { 0: b"\x00\x00", 4: b"RED1" },
            { 0: b"\x00\x00", 4: b"RED2" },
        ],
    ),

    RichTextFormat: (
        name: "Rich Text Format",
        short_name: "RTF",
        media_type: "application/rtf",
        extension: "rtf",
        kind: Document,
        signatures: [b"{\\rtf"],
    ),

    RomFileSystem: (
        name: "ROM File System",
        short_name: "ROMFS",
        media_type: "application/x-romfs",
        extension: "romfs",
        kind: Disk,
        signatures: [b"-rom1fs-"],
    ),

    RoshalArchive: (
        name: "Roshal ARchive",
        short_name: "RAR",
        media_type: "application/vnd.rar",
        extension: "rar",
        kind: Archive,
        signatures: [
            b"Rar!\x1A\x07\0",
            b"Rar!\x1A\x07\x01\0",
        ],
    ),

    RpmPackageManager: (
        name: "RPM Package Manager",
        short_name: "RPM",
        media_type: "application/x-rpm",
        extension: "rpm",
        kind: Package,
        signatures: [b"\xED\xAB\xEE\xDB"],
    ),

    RubyScript: (
        name: "Ruby Script",
        media_type: "text/x-ruby",
        extension: "rb",
        kind: Other,
        signatures: [
            b"#!/usr/bin/env ruby",
            b"#!/usr/bin/ruby",
            b"#!/usr/local/bin/ruby",
        ],
    ),

    Rzip: (
        name: "rzip",
        short_name: "RZ",
        media_type: "application/x-rzip",
        extension: "rz",
        kind: Compressed,
        signatures: [b"RZIP"],
    ),

    SamsungRaw: (
        name: "Samsung RAW",
        short_name: "SRW",
        media_type: "image/x-samsung-srw",
        extension: "srw",
        kind: Image,
    ),

    SasCatalog: (
        name: "SAS Catalog",
        short_name: "SAS7BCAT",
        media_type: "application/x-sas-catalog",
        extension: "sas7bcat",
        kind: Database,
        signatures: [
            {
                0: b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xC2\xEA\x81\x63",
                16: b"\xB3\x14\x11\xCF\xBD\x92\x08\x00\x09\xC7\x31\x8C\x18\x1F\x10\x11",
                156: b"CATALOG",
            },
        ],
    ),

    SasDataSet: (
        name: "SAS Data Set",
        short_name: "SAS7BDAT",
        media_type: "application/x-sas-data",
        extension: "sas7bdat",
        kind: Database,
        signatures: [
            {
                0: b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xC2\xEA\x81\x60",
                16: b"\xB3\x14\x11\xCF\xBD\x92\x08\x00\x09\xC7\x31\x8C\x18\x1F\x10\x11",
                156: b"DATA",
            },
        ],
    ),

    SasTransportFile: (
        name: "SAS Transport File",
        short_name: "XPT",
        media_type: "application/x-sas-xport",
        extension: "xpt",
        kind: Database,
        signatures: [b"HEADER RECORD*******LIB"],
    ),

    ScalableVectorGraphics: (
        name: "Scalable Vector Graphics",
        short_name: "SVG",
        media_type: "image/svg+xml",
        extension: "svg",
        kind: Image,
    ),

    ScalableVectorGraphicsGzip: (
        name: "Scalable Vector Graphics GZIP",
        short_name: "SVGZ",
        media_type: "image/svg+xml",
        extension: "svgz",
        kind: Image,
    ),

    ScenaristClosedCaption: (
        name: "Scenarist Closed Caption",
        short_name: "SCC",
        media_type: "application/x-scc",
        extension: "scc",
        kind: Subtitle,
        signatures: [b"Scenarist_SCC V1.0"],
    ),

    ScreamTracker2Module: (
        name: "Scream Tracker 2 Module",
        short_name: "STM",
        media_type: "audio/x-stm",
        extension: "stm",
        kind: Audio,
        signatures: [{ 28: b"\x1A\x02\x02" }],
    ),

    ScreamTracker3Module: (
        name: "Scream Tracker 3 Module",
        short_name: "S3M",
        media_type: "audio/x-s3m",
        extension: "s3m",
        kind: Audio,
        signatures: [{ 44: b"SCRM" }],
    ),

    SecondExtendedFileSystem: (
        name: "Second Extended File System",
        short_name: "ext2",
        media_type: "application/x-ext2",
        extension: "ext2",
        kind: Disk,
    ),

    SegaMasterSystemRom: (
        name: "Sega Master System ROM",
        short_name: "SMS",
        media_type: "application/x-sms-rom",
        extension: "sms",
        kind: Rom,
        signatures: [
            { 32752: b"TMR SEGA", 32767: b"\x30" },
            { 32752: b"TMR SEGA", 32767: b"\x31" },
            { 32752: b"TMR SEGA", 32767: b"\x3C" },
            { 32752: b"TMR SEGA", 32767: b"\x3E" },
            { 32752: b"TMR SEGA", 32767: b"\x3F" },
            { 32752: b"TMR SEGA", 32767: b"\x40" },
            { 32752: b"TMR SEGA", 32767: b"\x41" },
            { 32752: b"TMR SEGA", 32767: b"\x4C" },
            { 32752: b"TMR SEGA", 32767: b"\x4E" },
            { 32752: b"TMR SEGA", 32767: b"\x4F" },
        ],
    ),

    Seqbox: (
        name: "SeqBox",
        short_name: "SBX",
        media_type: "application/x-sbx",
        extension: "sbx",
        kind: Archive,
        signatures: [b"SBx"],
    ),

    SevenZ: (
        name: "7z",
        media_type: "application/x-7z-compressed",
        extension: "7z",
        kind: Archive,
        signatures: [b"7z\xBC\xAF\x27\x1C"],
    ),

    Shapefile: (
        name: "Shapefile",
        short_name: "SHP",
        media_type: "application/vnd.shp",
        extension: "shp",
        kind: Geospatial,
        signatures: [{ 0: b"\x00\x00\x27\x0A", 28: b"\xE8\x03\x00\x00" }],
    ),

    ShellScript: (
        name: "Shell Script",
        media_type: "text/x-shellscript",
        extension: "sh",
        kind: Other,
        signatures: [
            b"#! /bin/bash",
            b"#! /bin/sh",
            b"#!/bin/ash",
            b"#!/bin/bash",
            b"#!/bin/csh",
            b"#!/bin/dash",
            b"#!/bin/ksh",
            b"#!/bin/sh",
            b"#!/bin/tcsh",
            b"#!/bin/zsh",
            b"#!/usr/bin/bash",
            b"#!/usr/bin/dash",
            b"#!/usr/bin/env bash",
            b"#!/usr/bin/env dash",
            b"#!/usr/bin/env fish",
            b"#!/usr/bin/env ksh",
            b"#!/usr/bin/env sh",
            b"#!/usr/bin/env zsh",
            b"#!/usr/bin/fish",
            b"#!/usr/bin/ksh",
            b"#!/usr/bin/sh",
            b"#!/usr/bin/tcsh",
            b"#!/usr/bin/zsh",
            b"#!/usr/local/bash",
            b"#!/usr/local/bin/ash",
            b"#!/usr/local/bin/bash",
            b"#!/usr/local/bin/fish",
            b"#!/usr/local/bin/tcsh",
            b"#!/usr/local/bin/zsh",
            b"#!/usr/local/tcsh",
        ],
    ),

    Shorten: (
        name: "Shorten",
        short_name: "SHN",
        media_type: "application/x-shorten",
        extension: "shn",
        kind: Audio,
        signatures: [
            b"ajkg\x01",
            b"ajkg\x02",
            b"ajkg\x03",
        ],
    ),

    ShoutcastPlaylist: (
        name: "SHOUTcast Playlist",
        short_name: "PLS",
        media_type: "audio/x-scpls",
        extension: "pls",
        kind: Playlist,
        signatures: [
            b"[PLAYLIST]\n",
            b"[PLAYLIST]\r",
            b"[Playlist]\n",
            b"[Playlist]\r",
            b"[playlist]\n",
            b"[playlist]\r",
        ],
    ),

    SidTune: (
        name: "SID Tune",
        short_name: "SID",
        media_type: "audio/prs.sid",
        extension: "sid",
        kind: Audio,
        signatures: [
            b"PSID\0",
            b"RSID\0",
        ],
    ),

    SigmaRaw: (
        name: "Sigma RAW",
        short_name: "X3F",
        media_type: "image/x-sigma-x3f",
        extension: "x3f",
        kind: Image,
        signatures: [b"FOVb"],
    ),

    SiliconGraphicsImage: (
        name: "Silicon Graphics Image",
        short_name: "SGI",
        media_type: "image/x-sgi",
        extension: "sgi",
        kind: Image,
        signatures: [b"\x01\xDA"],
    ),

    SiliconGraphicsMovie: (
        name: "Silicon Graphics Movie",
        media_type: "video/x-sgi-movie",
        extension: "movie",
        kind: Video,
        signatures: [b"MOVI\0"],
    ),

    SilverlightApplicationPackage: (
        name: "Silverlight Application Package",
        short_name: "XAP",
        media_type: "application/x-silverlight-app",
        extension: "xap",
        kind: Package,
    ),

    SimpleObjectAccessProtocol: (
        name: "Simple Object Access Protocol",
        short_name: "SOAP",
        media_type: "application/soap+xml",
        extension: "soap",
        kind: Other,
    ),

    Sketch: (
        name: "Sketch",
        media_type: "application/x-sketch",
        extension: "sketch",
        kind: Image,
    ),

    Sketch43: (
        name: "Sketch 43",
        media_type: "application/x-sketch",
        extension: "sketch",
        kind: Image,
    ),

    Sketchup: (
        name: "SketchUp",
        short_name: "SKP",
        media_type: "application/vnd.sketchup.skp",
        extension: "skp",
        kind: Model,
        signatures: [b"\xFF\xFE\xFF\x0ES\0k\0e\0t\0c\0h\0U\0p\0 \0M\0o\0d\0e\0l\0"],
    ),

    SmackerVideo: (
        name: "Smacker Video",
        short_name: "SMK",
        media_type: "video/vnd.radgamettools.smacker",
        extension: "smk",
        kind: Video,
        signatures: [
            b"SMK2",
            b"SMK4",
        ],
    ),

    SmallWebFormat: (
        name: "Small Web Format",
        short_name: "SWF",
        media_type: "application/vnd.adobe.flash.movie",
        extension: "swf",
        kind: Other,
        signatures: [
            b"CWS",
            b"FWS",
            b"ZWS",
        ],
    ),

    Snappy: (
        name: "Snappy",
        media_type: "application/x-snappy-framed",
        extension: "sz",
        kind: Compressed,
        signatures: [b"\xFF\x06\0\0sNaPpY"],
    ),

    SnesSpc700SoundFile: (
        name: "SNES-SPC700 Sound File",
        short_name: "SPC",
        media_type: "audio/x-spc",
        extension: "spc",
        kind: Audio,
        signatures: [b"SNES-SPC700 Sound File Data"],
    ),

    SolidworksAssembly: (
        name: "SOLIDWORKS Assembly",
        short_name: "SLDASM",
        media_type: "application/sldworks",
        extension: "sldasm",
        kind: Model,
    ),

    SolidworksDrawing: (
        name: "SOLIDWORKS Drawing",
        short_name: "SLDDRW",
        media_type: "application/sldworks",
        extension: "slddrw",
        kind: Model,
    ),

    SolidworksPart: (
        name: "SOLIDWORKS Part",
        short_name: "SLDPRT",
        media_type: "application/sldworks",
        extension: "sldprt",
        kind: Model,
    ),

    SonyAlphaRaw: (
        name: "Sony Alpha Raw",
        short_name: "ARW",
        media_type: "image/x-sony-arw",
        extension: "arw",
        kind: Image,
        signatures: [
            {
                0: b"II\x2A\0\x08\0\0\0",
                10: b"\xFE\x00\x04\x00\x01\x00\x00\x00\x01\x00\x00\x00",
                46: b"\x03\x01\x03\x00\x01\x00\x00\x00\x06\x00\x00\x00",
                58: b"\x0E\x01\x02\x00\x20\x00\x00\x00",
                70: b"\x0F\x01\x02\x00\x10\x00\x00\x00",
            },
            {
                0: b"II\x2A\0\x08\0\0\0",
                10: b"\xFE\x00\x04\x00\x01\x00\x00\x00\x01\x00\x00\x00",
                22: b"\x03\x01\x03\x00\x01\x00\x00\x00\x06\x00\x00\x00",
                34: b"\x0E\x01\x02\x00",
                46: b"\x0F\x01\x02\x00\x05\x00\x00\x00",
            },
            {
                0: b"II\x2A\0\x08\0\0\0",
                10: b"\xFE\x00\x04\x00\x01\x00\x00\x00\x01\x00\x00\x00",
                22: b"\x03\x01\x03\x00\x01\x00\x00\x00\x06\x00\x00\x00",
                34: b"\x0E\x01\x02\x00",
                46: b"\x0F\x01\x02\x00\x0B\x00\x00\x00",
            },
            {
                0: b"II\x2A\0\x08\0\0\0",
                10: b"\xFE\x00\x04\x00\x01\x00\x00\x00\x01\x00\x00\x00",
                22: b"\x03\x01\x03\x00\x01\x00\x00\x00\x06\x00\x00\x00",
                34: b"\x0E\x01\x02\x00\x09\x00\x00\x00",
                46: b"\x0F\x01\x02\x00\x06\x00\x00\x00",
            },
        ],
    ),

    SonyDsdStreamFile: (
        name: "Sony DSD Stream File",
        short_name: "DSF",
        media_type: "audio/x-dsf",
        extension: "dsf",
        kind: Audio,
        signatures: [b"DSD "],
    ),

    SonyMovie: (
        name: "Sony Movie",
        short_name: "MQV",
        media_type: "video/quicktime",
        extension: "mqv",
        kind: Video,
        signatures: [{ 4: b"ftypmqt" }],
    ),

    SonyWave64: (
        name: "Sony Wave64",
        short_name: "W64",
        media_type: "audio/x-w64",
        extension: "w64",
        kind: Audio,
        signatures: [b"riff\x2E\x91\xCF\x11\xA5\xD6\x28\xDB\x04\xC1\0\0"],
    ),

    Soundfont2: (
        name: "SoundFont 2",
        short_name: "SF2",
        media_type: "audio/soundfont",
        extension: "sf2",
        kind: Audio,
        signatures: [{ 0: b"RIFF", 8: b"sfbk" }],
    ),

    SpaceclaimDocument: (
        name: "SpaceClaim Document",
        short_name: "SCDOC",
        media_type: "model/x-scdoc",
        extension: "scdoc",
        kind: Model,
    ),

    SplineFontDatabase: (
        name: "Spline Font Database",
        short_name: "SFD",
        media_type: "application/vnd.font-fontforge-sfd",
        extension: "sfd",
        kind: Font,
        signatures: [b"SplineFontDB: "],
    ),

    SpssDataFile: (
        name: "SPSS Data File",
        short_name: "SAV",
        media_type: "application/x-spss-sav",
        extension: "sav",
        kind: Database,
        signatures: [
            b"$FL2",
            b"$FL3",
        ],
    ),

    SpssPortableFile: (
        name: "SPSS Portable File",
        short_name: "POR",
        media_type: "application/x-spss-por",
        extension: "por",
        kind: Database,
        signatures: [{ 40: b"ASCII SPSS PORT FILE" }],
    ),

    Sqlite3: (
        name: "SQLite 3",
        media_type: "application/vnd.sqlite3",
        extension: "sqlite",
        kind: Database,
        signatures: [b"SQLite format 3\0"],
    ),

    Squashfs: (
        name: "Squashfs",
        media_type: "application/vnd.squashfs",
        extension: "squashfs",
        kind: Disk,
        signatures: [
            b"hsqs",
            { 0: b"sqsh", 28: b"\x00" },
        ],
    ),

    StandardForTheExchangeOfProductModelData: (
        name: "Standard for the Exchange of Product model data",
        short_name: "STEP",
        media_type: "model/step",
        extension: "step",
        kind: Model,
        signatures: [b"ISO-10303-21;"],
    ),

    Starcalc: (
        name: "StarCalc",
        short_name: "SDC",
        media_type: "application/vnd.stardivision.calc",
        extension: "sdc",
        kind: Spreadsheet,
    ),

    Starchart: (
        name: "StarChart",
        short_name: "SDS",
        media_type: "application/vnd.stardivision.chart",
        extension: "sds",
        kind: Diagram,
    ),

    Stardraw: (
        name: "StarDraw",
        short_name: "SDA",
        media_type: "application/vnd.stardivision.draw",
        extension: "sda",
        kind: Image,
    ),

    Starimpress: (
        name: "StarImpress",
        short_name: "SDD",
        media_type: "application/vnd.stardivision.impress",
        extension: "sdd",
        kind: Presentation,
    ),

    Starmath: (
        name: "StarMath",
        short_name: "SMF",
        media_type: "application/vnd.stardivision.math",
        extension: "smf",
        kind: Formula,
    ),

    StarviewMetafile: (
        name: "StarView Metafile",
        short_name: "SVM",
        media_type: "image/x-svm",
        extension: "svm",
        kind: Image,
        signatures: [b"VCLMTF"],
    ),

    Starwriter: (
        name: "StarWriter",
        short_name: "SDW",
        media_type: "application/vnd.stardivision.writer",
        extension: "sdw",
        kind: Document,
    ),

    StataDataFile: (
        name: "Stata Data File",
        short_name: "DTA",
        media_type: "application/x-stata-dta",
        extension: "dta",
        kind: Database,
        signatures: [
            b"<stata_dta><header><release>",
            b"\x66\x00\x01\x00",
            b"\x67\x01\x01\x00",
            b"\x67\x02\x01\x00",
            b"\x68\x01\x01\x00",
            b"\x68\x02\x01\x00",
            b"\x69\x01\x01\x00",
            b"\x69\x02\x01\x00",
            b"\x6A\x01\x01\x00",
            b"\x6A\x02\x01\x00",
            b"\x6B\x01\x01\x00",
            b"\x6B\x02\x01\x00",
            b"\x6C\x01\x01\x00",
            b"\x6C\x02\x01\x00",
            b"\x6D\x01\x01\x00",
            b"\x6D\x02\x01\x00",
            b"\x6E\x01\x01\x00",
            b"\x6E\x02\x01\x00",
            b"\x6F\x01\x01\x00",
            b"\x6F\x02\x01\x00",
            b"\x70\x01\x01\x00",
            b"\x70\x02\x01\x00",
            b"\x71\x01\x01\x00",
            b"\x71\x02\x01\x00",
            b"\x72\x01\x01\x00",
            b"\x72\x02\x01\x00",
            b"\x73\x01\x01\x00",
            b"\x73\x02\x01\x00",
        ],
    ),

    StereolithographyAscii: (
        name: "StereoLithography ASCII",
        short_name: "STL",
        media_type: "model/stl",
        extension: "stl",
        kind: Model,
        signatures: [
            b"solid\t",
            b"solid\n",
            b"solid\r\n",
            b"solid ",
        ],
    ),

    StereolithographyBinary: (
        name: "StereoLithography Binary",
        short_name: "STL",
        media_type: "model/stl",
        extension: "stl",
        kind: Model,
    ),

    Stuffit: (
        name: "StuffIt",
        short_name: "SIT",
        media_type: "application/x-stuffit",
        extension: "sit",
        kind: Archive,
        signatures: [
            { 0: b"SIT!", 10: b"rLau" },
            { 0: b"StuffIt (c)1997", 82: b"\x05" },
            { 128: b"SIT!", 138: b"rLau" },
            { 128: b"StuffIt (c)1997", 210: b"\x05" },
        ],
    ),

    StuffitX: (
        name: "StuffIt X",
        short_name: "SITX",
        media_type: "application/x-stuffitx",
        extension: "sitx",
        kind: Archive,
        signatures: [
            b"StuffIt!",
            b"StuffIt?",
        ],
    ),

    SubStationAlpha: (
        name: "Sub Station Alpha",
        short_name: "SSA",
        media_type: "text/x-ssa",
        extension: "ass",
        kind: Subtitle,
        signatures: [
            b"[Script Info]",
            b"\xEF\xBB\xBF[Script Info]",
        ],
    ),

    SubripText: (
        name: "SubRip Text",
        short_name: "SRT",
        media_type: "application/x-subrip",
        extension: "srt",
        kind: Subtitle,
    ),

    SunRaster: (
        name: "Sun Raster",
        short_name: "RAS",
        media_type: "image/x-sun-raster",
        extension: "ras",
        kind: Image,
        signatures: [b"\x59\xA6\x6A\x95"],
    ),

    SuperNintendoEntertainmentSystemRom: (
        name: "Super Nintendo Entertainment System ROM",
        short_name: "SNES",
        media_type: "application/vnd.nintendo.snes.rom",
        extension: "sfc",
        kind: Rom,
    ),

    SupercolliderSynthDefinition: (
        name: "SuperCollider Synth Definition",
        short_name: "SCSYNDEF",
        media_type: "audio/x-scsyndef",
        extension: "scsyndef",
        kind: Audio,
        signatures: [
            b"SCgf\0\0\0\x01",
            b"SCgf\0\0\0\x02",
        ],
    ),

    SymbolicLink: (
        name: "Symbolic Link",
        short_name: "SYLK",
        media_type: "application/x-sylk",
        extension: "slk",
        kind: Spreadsheet,
    ),

    SynchronizedAccessibleMediaInterchange: (
        name: "Synchronized Accessible Media Interchange",
        short_name: "SAMI",
        media_type: "application/x-sami",
        extension: "smi",
        kind: Subtitle,
    ),

    SynchronizedMultimediaIntegrationLanguage: (
        name: "Synchronized Multimedia Integration Language",
        short_name: "SMIL",
        media_type: "application/smil+xml",
        extension: "smil",
        kind: Presentation,
    ),

    TagImageFileFormat: (
        name: "Tag Image File Format",
        short_name: "TIFF",
        media_type: "image/tiff",
        extension: "tif",
        kind: Image,
        signatures: [
            b"II\x2A\0",
            b"II\x2B\0",
            b"MM\0\x2A",
            b"MM\0\x2B",
        ],
    ),

    TapeArchive: (
        name: "Tape Archive",
        short_name: "tar",
        media_type: "application/x-tar",
        extension: "tar",
        kind: Archive,
        signatures: [
            { 257: b"ustar\0\x30\x30" },
            { 257: b"ustar  \0" },
        ],
    ),

    Tasty: (
        name: "TASTy",
        media_type: "application/x-tasty",
        extension: "tasty",
        kind: Metadata,
        signatures: [b"\x5C\xA1\xAB\x1F"],
    ),

    ThirdExtendedFileSystem: (
        name: "Third Extended File System",
        short_name: "ext3",
        media_type: "application/x-ext3",
        extension: "ext3",
        kind: Disk,
    ),

    ThirdGenerationPartnershipProject: (
        name: "3rd Generation Partnership Project",
        short_name: "3GP",
        media_type: "video/3gpp",
        extension: "3gp",
        kind: Video,
        signatures: [
            { 4: b"ftyp3ge" },
            { 4: b"ftyp3gf" },
            { 4: b"ftyp3gg" },
            { 4: b"ftyp3gh" },
            { 4: b"ftyp3gm" },
            { 4: b"ftyp3gp" },
            { 4: b"ftyp3gr" },
            { 4: b"ftyp3gs" },
            { 4: b"ftyp3gt" },
        ],
    ),

    ThirdGenerationPartnershipProject2: (
        name: "3rd Generation Partnership Project 2",
        short_name: "3G2",
        media_type: "video/3gpp2",
        extension: "3g2",
        kind: Video,
        signatures: [
            { 4: b"ftyp3g2" },
            { 4: b"ftypKDDI" },
            { 4: b"ftypkddi" },
        ],
    ),

    ThreeDimensionalManufacturingFormat: (
        name: "3D Manufacturing Format",
        short_name: "3MF",
        media_type: "model/3mf",
        extension: "3mf",
        kind: Model,
    ),

    ThreeDimensionalStudio: (
        name: "3D Studio",
        short_name: "3DS",
        media_type: "image/x-3ds",
        extension: "3ds",
        kind: Model,
        signatures: [
            { 0: b"MM", 2: Not(b"\x00\x2A"), 6: b"\x02", 8: b"\x0A", 16: b"==" },
            { 0: b"MM", 2: Not(b"\x00\x2A"), 6: b"==" },
        ],
    ),

    ThreeDimensionalXml: (
        name: "3D XML",
        short_name: "3DXML",
        media_type: "model/x-3dxml",
        extension: "3dxml",
        kind: Model,
    ),

    ThreeDsMax: (
        name: "3ds Max",
        short_name: "MAX",
        media_type: "application/x-max",
        extension: "max",
        kind: Model,
    ),

    TileMapXml: (
        name: "Tile Map XML",
        short_name: "TMX",
        media_type: "application/x-tiled-tmx",
        extension: "tmx",
        kind: Other,
    ),

    TileSetXml: (
        name: "Tile Set XML",
        short_name: "TSX",
        media_type: "application/x-tiled-tsx",
        extension: "tsx",
        kind: Other,
    ),

    TimedTextMarkupLanguage: (
        name: "Timed Text Markup Language",
        short_name: "TTML",
        media_type: "application/ttml+xml",
        extension: "ttml",
        kind: Subtitle,
    ),

    TomsLosslessAudioKompressor: (
        name: "Tom's lossless Audio Kompressor",
        short_name: "TAK",
        media_type: "audio/x-tak",
        extension: "tak",
        kind: Audio,
        signatures: [b"tBaK"],
    ),

    ToolCommandLanguageScript: (
        name: "Tool Command Language Script",
        short_name: "Tcl",
        media_type: "text/x-tcl",
        extension: "tcl",
        kind: Other,
        signatures: [
            b"#!/usr/bin/env tcl",
            b"#!/usr/bin/env wish",
            b"#!/usr/bin/tcl",
            b"#!/usr/bin/wish",
            b"#!/usr/local/bin/tcl",
            b"#!/usr/local/bin/wish",
        ],
    ),

    Topojson: (
        name: "TopoJSON",
        media_type: "application/x-topojson",
        extension: "topojson",
        kind: Geospatial,
    ),

    TrainingCenterXml: (
        name: "Training Center XML",
        short_name: "TCX",
        media_type: "application/vnd.garmin.tcx+xml",
        extension: "tcx",
        kind: Geospatial,
    ),

    TransportNeutralEncapsulationFormat: (
        name: "Transport Neutral Encapsulation Format",
        short_name: "TNEF",
        media_type: "application/vnd.ms-tnef",
        extension: "tnef",
        kind: Other,
        signatures: [b"\x78\x9F\x3E\x22"],
    ),

    TrueAudio: (
        name: "True Audio",
        short_name: "TTA",
        media_type: "audio/x-tta",
        extension: "tta",
        kind: Audio,
        signatures: [b"TTA1"],
    ),

    Truetype: (
        name: "TrueType",
        short_name: "TTF",
        media_type: "font/ttf",
        extension: "ttf",
        kind: Font,
        signatures: [
            b"\x00\x01\x00\x00\x00",
            b"true\0",
        ],
    ),

    TruetypeCollection: (
        name: "TrueType Collection",
        short_name: "TTC",
        media_type: "font/collection",
        extension: "ttc",
        kind: Font,
        signatures: [b"ttcf\0"],
    ),

    TruevisionTga: (
        name: "Truevision TGA",
        short_name: "TGA",
        media_type: "image/x-tga",
        extension: "tga",
        kind: Image,
    ),

    Twinvq: (
        name: "TwinVQ",
        short_name: "VQF",
        media_type: "audio/x-twinvq",
        extension: "vqf",
        kind: Audio,
        signatures: [b"TWIN97012000"],
    ),

    UbiFileSystem: (
        name: "UBI File System",
        short_name: "UBIFS",
        media_type: "application/x-ubifs",
        extension: "ubifs",
        kind: Disk,
        signatures: [{ 0: b"\x31\x18\x10\x06", 20: b"\x06\0\0\0" }],
    ),

    UltimateSoundtrackerModule: (
        name: "Ultimate Soundtracker Module",
        short_name: "MOD",
        media_type: "audio/x-mod",
        extension: "mod",
        kind: Audio,
        signatures: [
            { 1080: b"16CH" },
            { 1080: b"16CN" },
            { 1080: b"32CH" },
            { 1080: b"32CN" },
            { 1080: b"4CHN" },
            { 1080: b"6CHN" },
            { 1080: b"8CHN" },
            { 1080: b"CD61" },
            { 1080: b"CD81" },
            { 1080: b"FLT4" },
            { 1080: b"FLT8" },
            { 1080: b"M!K!" },
            { 1080: b"M.K." },
            { 1080: b"OKTA" },
        ],
    ),

    UltraTrackerModule: (
        name: "Ultra Tracker Module",
        short_name: "ULT",
        media_type: "audio/x-ult",
        extension: "ult",
        kind: Audio,
        signatures: [b"MAS_UTrack_V00"],
    ),

    UniformOfficeFormatPresentation: (
        name: "Uniform Office Format Presentation",
        short_name: "UOP",
        media_type: "application/vnd.uof.presentation",
        extension: "uop",
        kind: Presentation,
    ),

    UniformOfficeFormatSpreadsheet: (
        name: "Uniform Office Format Spreadsheet",
        short_name: "UOS",
        media_type: "application/vnd.uof.spreadsheet",
        extension: "uos",
        kind: Spreadsheet,
    ),

    UniformOfficeFormatText: (
        name: "Uniform Office Format Text",
        short_name: "UOT",
        media_type: "application/vnd.uof.text",
        extension: "uot",
        kind: Document,
    ),

    Universal3d: (
        name: "Universal 3D",
        short_name: "U3D",
        media_type: "model/u3d",
        extension: "u3d",
        kind: Model,
        signatures: [b"U3D\0"],
    ),

    UniversalSceneDescriptionAscii: (
        name: "Universal Scene Description ASCII",
        short_name: "USDA",
        media_type: "model/vnd.usda",
        extension: "usda",
        kind: Model,
        signatures: [b"#usda "],
    ),

    UniversalSceneDescriptionBinary: (
        name: "Universal Scene Description Binary",
        short_name: "USDC",
        media_type: "model/x-usd",
        extension: "usdc",
        kind: Model,
        signatures: [b"PXR-USDC"],
    ),

    UniversalSceneDescriptionZip: (
        name: "Universal Scene Description ZIP",
        short_name: "USDZ",
        media_type: "model/vnd.usdz+zip",
        extension: "usdz",
        kind: Model,
    ),

    UniversalSubtitleFormat: (
        name: "Universal Subtitle Format",
        short_name: "USF",
        media_type: "application/x-usf",
        extension: "usf",
        kind: Subtitle,
    ),

    UnixCompress: (
        name: "UNIX compress",
        media_type: "application/x-compress",
        extension: "Z",
        kind: Compressed,
        signatures: [
            b"\x1F\x9D",
            b"\x1F\xA0",
        ],
    ),

    UnixDump: (
        name: "UNIX dump",
        media_type: "application/x-unix-dump",
        extension: "dump",
        kind: Archive,
    ),

    UnsortedBlockImages: (
        name: "Unsorted Block Images",
        short_name: "UBI",
        media_type: "application/x-ubi-image",
        extension: "ubi",
        kind: Disk,
        signatures: [b"UBI#\x01"],
    ),

    Vcalendar: (
        name: "vCalendar",
        short_name: "VCS",
        media_type: "text/x-vcalendar",
        extension: "vcs",
        kind: Other,
        signatures: [
            b"BEGIN:VCALENDAR\nVERSION:1.0",
            b"BEGIN:VCALENDAR\r\nVERSION:1.0",
            b"BEGIN:VCALENDAR\rVERSION:1.0",
        ],
    ),

    Vcard: (
        name: "vCard",
        short_name: "VCF",
        media_type: "text/vcard",
        extension: "vcf",
        kind: Other,
        signatures: [b"BEGIN:VCARD"],
    ),

    VectorQuantizedAnimation: (
        name: "Vector Quantized Animation",
        short_name: "VQA",
        media_type: "video/x-vqa",
        extension: "vqa",
        kind: Video,
        signatures: [{ 0: b"FORM", 8: b"WVQA" }],
    ),

    VirtualMachineDisk: (
        name: "Virtual Machine Disk",
        short_name: "VMDK",
        media_type: "application/x-virtualbox-vmdk",
        extension: "vmdk",
        kind: Disk,
        signatures: [
            b"# Disk DescriptorFile",
            b"COWD\x01",
            b"KDMV\x01",
            b"KDMV\x02",
            b"KDMV\x03",
        ],
    ),

    VirtualRealityModelingLanguage: (
        name: "Virtual Reality Modeling Language",
        short_name: "VRML",
        media_type: "model/vrml",
        extension: "wrl",
        kind: Model,
        signatures: [
            b"#VRML V1.0 ascii",
            b"#VRML V2.0 utf8",
        ],
    ),

    VirtualboxVirtualDiskImage: (
        name: "VirtualBox Virtual Disk Image",
        short_name: "VDI",
        media_type: "application/x-virtualbox-vdi",
        extension: "vdi",
        kind: Disk,
        signatures: [{ 64: b"\x7F\x10\xDA\xBE" }],
    ),

    VisualizationToolkit: (
        name: "Visualization Toolkit",
        short_name: "VTK",
        media_type: "model/x-vtk",
        extension: "vtk",
        kind: Model,
        signatures: [b"# vtk DataFile Version "],
    ),

    WaveformAudio: (
        name: "Waveform Audio",
        short_name: "WAV",
        media_type: "audio/vnd.wave",
        extension: "wav",
        kind: Audio,
        signatures: [
            { 0: b"BW64", 8: b"WAVE" },
            { 0: b"RF64", 8: b"WAVE" },
            { 0: b"RIFF", 8: b"WAVE" },
            { 0: b"RIFX", 8: b"WAVE" },
        ],
    ),

    WavefrontObject: (
        name: "Wavefront Object",
        short_name: "OBJ",
        media_type: "model/obj",
        extension: "obj",
        kind: Model,
    ),

    Wavpack: (
        name: "WavPack",
        short_name: "WV",
        media_type: "audio/x-wavpack",
        extension: "wv",
        kind: Audio,
        signatures: [b"wvpk"],
    ),

    WebApplicationArchive: (
        name: "Web Application Archive",
        short_name: "WAR",
        media_type: "application/java-archive",
        extension: "war",
        kind: Package,
    ),

    WebArchive: (
        name: "Web ARChive",
        short_name: "WARC",
        media_type: "application/warc",
        extension: "warc",
        kind: Archive,
        signatures: [
            b"WARC/0.",
            b"WARC/1.",
        ],
    ),

    WebOpenFontFormat: (
        name: "Web Open Font Format",
        short_name: "WOFF",
        media_type: "font/woff",
        extension: "woff",
        kind: Font,
        signatures: [b"wOFF"],
    ),

    WebOpenFontFormat2: (
        name: "Web Open Font Format 2",
        short_name: "WOFF2",
        media_type: "font/woff2",
        extension: "woff2",
        kind: Font,
        signatures: [b"wOF2"],
    ),

    WebVideoTextTracks: (
        name: "Web Video Text Tracks",
        short_name: "WebVTT",
        media_type: "text/vtt",
        extension: "vtt",
        kind: Subtitle,
        signatures: [
            b"WEBVTT",
            b"\xEF\xBB\xBFWEBVTT",
        ],
    ),

    WebassemblyBinary: (
        name: "WebAssembly Binary",
        short_name: "Wasm",
        media_type: "application/wasm",
        extension: "wasm",
        kind: Executable,
        signatures: [b"\0asm"],
    ),

    WebassemblyText: (
        name: "WebAssembly Text",
        short_name: "WAT",
        media_type: "text/x-wat",
        extension: "wat",
        kind: Other,
        signatures: [b"(module"],
    ),

    Webm: (
        name: "WebM",
        media_type: "video/webm",
        extension: "webm",
        kind: Video,
    ),

    Webp: (
        name: "WebP",
        media_type: "image/webp",
        extension: "webp",
        kind: Image,
        signatures: [{ 0: b"RIFF", 8: b"WEBP" }],
    ),

    WindowsAnimatedCursor: (
        name: "Windows Animated Cursor",
        short_name: "ANI",
        media_type: "application/x-navi-animation",
        extension: "ani",
        kind: Image,
        signatures: [{ 0: b"RIFF", 8: b"ACON" }],
    ),

    WindowsAppBundle: (
        name: "Windows App Bundle",
        short_name: "APPXBUNDLE",
        media_type: "application/appxbundle",
        extension: "appxbundle",
        kind: Package,
    ),

    WindowsAppPackage: (
        name: "Windows App Package",
        short_name: "APPX",
        media_type: "application/appx",
        extension: "appx",
        kind: Package,
    ),

    WindowsBitmap: (
        name: "Windows Bitmap",
        short_name: "BMP",
        media_type: "image/bmp",
        extension: "bmp",
        kind: Image,
        signatures: [
            { 0: b"BM", 12: b"\x00\x00", 15: b"\x00\x00\x00", 26: b"\x01\x00" },
            { 0: b"BM", 14: b"\x0C\x00\x00\x00", 22: b"\x01\x00" },
        ],
    ),

    WindowsCursor: (
        name: "Windows Cursor",
        short_name: "CUR",
        media_type: "image/x-win-bitmap",
        extension: "cur",
        kind: Image,
        signatures: [{ 0: b"\x00\x00\x02\x00", 4: Not(b"\x00"), 5: b"\x00" }],
    ),

    WindowsEventLog: (
        name: "Windows Event Log",
        short_name: "EVT",
        media_type: "application/x-ms-evt",
        extension: "evt",
        kind: Other,
        signatures: [b"\x30\0\0\0LfLe"],
    ),

    WindowsFont: (
        name: "Windows Font",
        short_name: "FON",
        media_type: "font/x-fon",
        extension: "fon",
        kind: Font,
    ),

    WindowsIcon: (
        name: "Windows Icon",
        short_name: "ICO",
        media_type: "image/vnd.microsoft.icon",
        extension: "ico",
        kind: Image,
        signatures: [{ 0: b"\x00\x00\x01\x00", 4: Not(b"\x00"), 5: b"\x00" }],
    ),

    WindowsImagingFormat: (
        name: "Windows Imaging Format",
        short_name: "WIM",
        media_type: "application/x-ms-wim",
        extension: "wim",
        kind: Disk,
        signatures: [
            b"MSWIM\0\0\0",
            b"WLPWM\0\0\0",
        ],
    ),

    WindowsInstallerPackage: (
        name: "Windows Installer Package",
        short_name: "MSI",
        media_type: "application/x-msi",
        extension: "msi",
        kind: Package,
    ),

    WindowsMediaAudio: (
        name: "Windows Media Audio",
        short_name: "WMA",
        media_type: "audio/x-ms-wma",
        extension: "wma",
        kind: Audio,
    ),

    WindowsMediaPlaylist: (
        name: "Windows Media Playlist",
        short_name: "WPL",
        media_type: "application/vnd.ms-wpl",
        extension: "wpl",
        kind: Playlist,
        signatures: [b"<?wpl version=\"1.0\"?>"],
    ),

    WindowsMediaVideo: (
        name: "Windows Media Video",
        short_name: "WMV",
        media_type: "video/x-ms-wmv",
        extension: "wmv",
        kind: Video,
    ),

    WindowsMetafile: (
        name: "Windows Metafile",
        short_name: "WMF",
        media_type: "image/wmf",
        extension: "wmf",
        kind: Image,
        signatures: [
            b"\x01\x00\x09\x00",
            b"\x02\x00\x09\x00",
            b"\xD7\xCD\xC6\x9A",
        ],
    ),

    WindowsPrefetch: (
        name: "Windows Prefetch",
        short_name: "PF",
        media_type: "application/x-windows-prefetch",
        extension: "pf",
        kind: Other,
        signatures: [
            b"MAM\x04",
            { 1: b"\0\0\0SCCA" },
        ],
    ),

    WindowsRecordedTvShow: (
        name: "Windows Recorded TV Show",
        short_name: "WTV",
        media_type: "video/x-ms-wtv",
        extension: "wtv",
        kind: Video,
        signatures: [b"\xB7\xD8\x00\x20\x37\x49\xDA\x11\xA6\x4E\x00\x07\xE9\x5E\xAD\x8D"],
    ),

    WindowsRegistryHive: (
        name: "Windows Registry Hive",
        short_name: "REGF",
        media_type: "application/x-windows-registry-hive",
        extension: "hiv",
        kind: Database,
        signatures: [{ 0: b"regf", 20: b"\x01\x00\x00\x00" }],
    ),

    WindowsResource: (
        name: "Windows Resource",
        short_name: "RES",
        media_type: "application/x-windows-resource",
        extension: "res",
        kind: Other,
        signatures: [b"\0\0\0\0\x20\0\0\0\xFF\xFF\0\0\xFF\xFF\0\0"],
    ),

    WindowsShortcut: (
        name: "Windows Shortcut",
        short_name: "LNK",
        media_type: "application/x-ms-shortcut",
        extension: "lnk",
        kind: Metadata,
        signatures: [
            b"\x4C\x00\x00\x00\x01\x14\x02\x00\x00\x00\x00\x00\xC0\x00\x00\x00\x00\x00\x00\x46",
        ],
    ),

    WindowsXmlEventLog: (
        name: "Windows XML Event Log",
        short_name: "EVTX",
        media_type: "application/x-ms-evtx",
        extension: "evtx",
        kind: Other,
        signatures: [b"ElfFile\0"],
    ),

    WordperfectDocument: (
        name: "WordPerfect Document",
        short_name: "WPD",
        media_type: "application/vnd.wordperfect",
        extension: "wpd",
        kind: Document,
        signatures: [b"\xFFWPC"],
    ),

    WordperfectGraphics: (
        name: "WordPerfect Graphics",
        short_name: "WPG",
        media_type: "application/x-wpg",
        extension: "wpg",
        kind: Image,
        signatures: [{ 0: b"\xFFWPC", 8: b"\x01\x16" }],
    ),

    WordperfectMacro: (
        name: "WordPerfect Macro",
        short_name: "WPM",
        media_type: "application/vnd.wordperfect",
        extension: "wpm",
        kind: Other,
        signatures: [{ 0: b"\xFFWPC", 8: b"\x01\x01" }],
    ),

    WordperfectPresentations: (
        name: "WordPerfect Presentations",
        short_name: "SHW",
        media_type: "application/vnd.wordperfect",
        extension: "shw",
        kind: Presentation,
        signatures: [{ 0: b"\xFFWPC", 8: b"\x0F\x0A" }],
    ),

    XBitmap: (
        name: "X BitMap",
        short_name: "XBM",
        media_type: "image/x-xbitmap",
        extension: "xbm",
        kind: Image,
    ),

    XFile: (
        name: "X File",
        media_type: "application/directx",
        extension: "x",
        kind: Model,
        signatures: [
            b"xof 0302",
            b"xof 0303",
        ],
    ),

    XPixmap: (
        name: "X PixMap",
        short_name: "XPM",
        media_type: "image/x-xpixmap",
        extension: "xpm",
        kind: Image,
        signatures: [
            b"! XPM2",
            b"/* XPM */",
        ],
    ),

    XWindowDump: (
        name: "X Window Dump",
        short_name: "XWD",
        media_type: "image/x-xwindowdump",
        extension: "xwd",
        kind: Image,
    ),

    Xbox360Executable: (
        name: "Xbox 360 Executable",
        short_name: "XEX",
        media_type: "application/x-xbox360-executable",
        extension: "xex",
        kind: Executable,
        signatures: [
            b"XEX1",
            b"XEX2",
        ],
    ),

    XboxExecutable: (
        name: "Xbox Executable",
        short_name: "XBE",
        media_type: "application/x-xbox-executable",
        extension: "xbe",
        kind: Executable,
        signatures: [b"XBEH"],
    ),

    Xcf: (
        name: "XCF",
        media_type: "image/x-xcf",
        extension: "xcf",
        kind: Image,
        signatures: [b"gimp xcf"],
    ),

    XmlLocalizationInterchangeFileFormat: (
        name: "XML Localization Interchange File Format",
        short_name: "XLIFF",
        media_type: "application/xliff+xml",
        extension: "xlf",
        kind: Other,
    ),

    XmlSchemaDefinition: (
        name: "XML Schema Definition",
        short_name: "XSD",
        media_type: "application/xml",
        extension: "xsd",
        kind: Other,
    ),

    XmlShareablePlaylistFormat: (
        name: "XML Shareable Playlist Format",
        short_name: "XSPF",
        media_type: "application/xspf+xml",
        extension: "xspf",
        kind: Playlist,
    ),

    Xpinstall: (
        name: "XPInstall",
        short_name: "XPI",
        media_type: "application/x-xpinstall",
        extension: "xpi",
        kind: Package,
    ),

    XslTransformations: (
        name: "XSL Transformations",
        short_name: "XSLT",
        media_type: "application/xslt+xml",
        extension: "xsl",
        kind: Other,
    ),

    Xwma: (
        name: "xWMA",
        media_type: "audio/x-xwma",
        extension: "xwma",
        kind: Audio,
        signatures: [{ 0: b"RIFF", 8: b"XWMA" }],
    ),

    Xz: (
        name: "XZ",
        media_type: "application/x-xz",
        extension: "xz",
        kind: Compressed,
        signatures: [b"\xFD7zXZ\0"],
    ),

    YetAnotherFlashFileSystem: (
        name: "Yet Another Flash File System",
        short_name: "YAFFS",
        media_type: "application/x-yaffs",
        extension: "yaffs2",
        kind: Disk,
        signatures: [
            { 0: b"\0\0\0\x01\0\0\0\x01\xFF\xFF", 10: Not(b"\xFF") },
            { 0: b"\0\0\0\x02\0\0\0\x01\xFF\xFF", 10: Not(b"\xFF") },
            { 0: b"\0\0\0\x03\0\0\0\x01\xFF\xFF", 10: Not(b"\xFF") },
            { 0: b"\x01\0\0\0\x01\0\0\0\xFF\xFF", 10: Not(b"\xFF") },
            { 0: b"\x02\0\0\0\x01\0\0\0\xFF\xFF", 10: Not(b"\xFF") },
            { 0: b"\x03\0\0\0\x01\0\0\0\xFF\xFF", 10: Not(b"\xFF") },
        ],
    ),

    Zip: (
        name: "ZIP",
        media_type: "application/zip",
        extension: "zip",
        kind: Archive,
        signatures: [
            b"PK\x03\x04",
            b"PK\x05\x06",
            b"PK\x07\x08",
            b"PK00",
        ],
    ),

    Zlib: (
        name: "zlib",
        media_type: "application/zlib",
        extension: "zz",
        kind: Compressed,
    ),

    Zoo: (
        name: "zoo",
        media_type: "application/x-zoo",
        extension: "zoo",
        kind: Archive,
        signatures: [{ 20: b"\xDC\xA7\xC4\xFD" }],
    ),

    Zpaq: (
        name: "ZPAQ",
        media_type: "application/x-zpaq",
        extension: "zpaq",
        kind: Archive,
        signatures: [
            b"7kSt",
            b"zPQ",
        ],
    ),

    Zstandard: (
        name: "Zstandard",
        short_name: "zstd",
        media_type: "application/zstd",
        extension: "zst",
        kind: Compressed,
        signatures: [b"\x28\xB5\x2F\xFD"],
    ),
}
