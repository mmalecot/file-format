//! Internal macros for generating the [`FileFormat`](crate::FileFormat) enum and its associated
//! methods from the declarative definitions of the formats.
//!
//! These macros are not part of the public API.

/// Generates the [`FileFormat`](crate::FileFormat) enum with methods for retrieving information,
/// from a map in [Rusty Object Notation (RON)](https://github.com/ron-rs/ron).
///
/// # Parameters
///
/// - `format`: Variant representing the file format.
/// - `name`: Full name of the file format.
/// - `short_name`: Abbreviated name of the file format (optional), also an alias in the
///   documentation.
/// - `media_type`: Common media type associated with the file format.
/// - `extension`: Common file extension used for the file format, also an alias in the
///   documentation.
/// - `kind`: Type or category of the file format.
/// - `signatures`: Signatures that identify the file format (optional), in the forms that the
///   `signature` macro takes.
macro_rules! formats {
    {
        $(
            $format:ident: (
                name: $name:literal,
                $(short_name: $short_name:literal,)?
                media_type: $media_type:literal,
                extension: $extension:literal,
                kind: $kind:ident,
                $(signatures: [$($signature:tt),+ $(,)?],)?
            ),
        )*
    } => {
        /// Represents a specific file format identified by its magic-byte signature or
        /// internal structure.
        ///
        /// Each variant corresponds to a single file format and provides associated metadata
        /// accessible via [`name`](Self::name), [`short_name`](Self::short_name),
        /// [`media_type`](Self::media_type), [`extension`](Self::extension), and
        /// [`kind`](Self::kind).
        #[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
        #[expect(unused_attributes, reason = "some short names are the same as the extension")]
        #[non_exhaustive]
        pub enum FileFormat {
            $(
                #[doc=concat!($name, $(" (", $short_name, ")",)? ".")]
                #[doc=concat!("- Media type: `", $media_type, "`")]
                #[doc=concat!("- Extension: `.", $extension, "`")]
                #[doc=concat!("- Kind: [", stringify!($kind), "](crate::Kind::", stringify!($kind), ")")]
                $(#[doc(alias = $short_name)])?
                #[doc(alias = $extension)]
                $format,
            )*
        }

        impl crate::FileFormat {
            /// Returns the full name of the file format.
            ///
            /// # Examples
            ///
            /// Basic usage:
            ///
            /// ```
            /// use file_format::FileFormat;
            ///
            /// let fmt = FileFormat::Mpeg12AudioLayer3;
            /// assert_eq!(fmt.name(), "MPEG-1/2 Audio Layer III");
            ///```
            #[must_use]
            pub const fn name(&self) -> &'static str {
                match self {
                    $(
                        Self::$format => $name,
                    )*
                }
            }

            /// Returns the short name (abbreviation) of the file format, if one exists.
            ///
            /// Returns `None` for formats that do not have a widely recognized abbreviation.
            ///
            /// Note: this value is not necessarily unique, as multiple file formats may share
            /// the same short name.
            ///
            /// # Examples
            ///
            /// Basic usage:
            ///
            /// ```
            /// use file_format::FileFormat;
            ///
            /// let fmt = FileFormat::MusicalInstrumentDigitalInterface;
            /// assert_eq!(fmt.short_name(), Some("MIDI"));
            ///```
            #[must_use]
            pub const fn short_name(&self) -> Option<&'static str> {
                match self {
                    $(
                        $(Self::$format => Some($short_name),)?
                    )*
                    _ => None,
                }
            }

            /// Returns the common media type (formerly known as MIME type) of the file format as
            /// defined in [IETF RFC 6838](https://tools.ietf.org/html/rfc6838).
            ///
            /// Note: some media types may not be defined in the
            /// [IANA registry](https://www.iana.org/assignments/media-types/media-types.xhtml).
            ///
            /// # Examples
            ///
            /// Basic usage:
            ///
            /// ```
            /// use file_format::FileFormat;
            ///
            /// let fmt = FileFormat::Zstandard;
            /// assert_eq!(fmt.media_type(), "application/zstd");
            ///```
            #[doc(alias = "mime")]
            #[must_use]
            pub const fn media_type(&self) -> &'static str {
                match self {
                    $(
                        Self::$format => $media_type,
                    )*
                }
            }

            /// Returns the common file extension of the file format (without the leading dot).
            ///
            /// Note: this value is never empty.
            ///
            /// # Examples
            ///
            /// Basic usage:
            ///
            /// ```
            /// use file_format::FileFormat;
            ///
            /// let fmt = FileFormat::WindowsMediaVideo;
            /// assert_eq!(fmt.extension(), "wmv");
            ///```
            ///
            /// Names a file after its content:
            ///
            /// ```
            /// use file_format::FileFormat;
            ///
            /// let extension = FileFormat::from_bytes(b"\xFF\xD8\xFF").extension();
            /// assert_eq!(format!("photo.{extension}"), "photo.jpg");
            ///```
            #[must_use]
            pub const fn extension(&self) -> &'static str {
                match self {
                    $(
                        Self::$format => $extension,
                    )*
                }
            }

            /// Returns the [`Kind`](crate::Kind) of the file format.
            ///
            /// # Examples
            ///
            /// Basic usage:
            ///
            /// ```
            /// use file_format::{FileFormat, Kind};
            ///
            /// let fmt = FileFormat::Zip;
            /// assert_eq!(fmt.kind(), Kind::Archive);
            ///```
            #[must_use]
            pub const fn kind(&self) -> crate::Kind {
                match self {
                    $(
                        Self::$format => crate::Kind::$kind,
                    )*
                }
            }
        }

        /// All the file formats.
        pub(crate) const FORMATS: &[FileFormat] = &[$(FileFormat::$format),*];

        /// Extensions of the file formats, in the same order.
        pub(crate) const EXTENSIONS: &[&[u8]] = &[$($extension.as_bytes()),*];

        /// Kinds of the file formats, in the same order.
        pub(crate) const KINDS: &[&[u8]] = &[$(&[crate::Kind::$kind as u8]),*];

        /// Media types of the file formats, in the same order.
        pub(crate) const MEDIA_TYPES: &[&[u8]] = &[$($media_type.as_bytes()),*];

        /// Signatures of the file formats, the longest of which wins when several ones match.
        pub(crate) const SIGNATURES: &[crate::index::Signature] = &[
            $($($(crate::index::Signature {
                fmt: FileFormat::$format,
                parts: signature!($signature),
            },)+)?)*
        ];

        #[cfg(feature = "serde")]
        impl_serde! { FileFormat { $($format)* } }
    };
}

/// Generates the [`Part`](crate::index::Part)s of a signature: bytes at the beginning of the data,
/// or a map from offsets to bytes.
///
/// # Parameters
///
/// - `offset`: Offset of the bytes in the data.
/// - `value`: Bytes that the data must hold.
/// - `negated`: Bytes that the data must not hold.
macro_rules! signature {
    ($value:literal) => {
        signature!({ 0: $value })
    };
    ({ $($offset:literal: $($value:literal)? $(Not($negated:literal))?),+ $(,)? }) => {
        &[$(crate::index::Part {
            offset: $offset,
            value: $($value)? $($negated)?,
            is_negated: false $(|| !$negated.is_empty())?,
        }),+]
    };
}

/// Implements [`Serialize`](serde::Serialize) and [`Deserialize`](serde::Deserialize) for an enum
/// of the crate root, representing each value by the name of its variant.
///
/// The traits are not derived because compact data formats, such as postcard, would then store the
/// position of the variant, which changes whenever another one is inserted before it.
///
/// # Parameters
///
/// - `type`: Enum to implement the traits for.
/// - `variant`: Variant of the enum (all of them must be listed).
#[cfg(feature = "serde")]
macro_rules! impl_serde {
    { $type:ident { $($variant:ident)* } } => {
        impl serde::Serialize for crate::$type {
            fn serialize<S: serde::Serializer>(
                &self,
                serializer: S,
            ) -> std::result::Result<S::Ok, S::Error> {
                serializer.serialize_str(match self {
                    $(
                        Self::$variant => stringify!($variant),
                    )*
                })
            }
        }

        impl<'de> serde::Deserialize<'de> for crate::$type {
            fn deserialize<D: serde::Deserializer<'de>>(
                deserializer: D,
            ) -> std::result::Result<Self, D::Error> {
                struct Visitor;

                impl serde::de::Visitor<'_> for Visitor {
                    type Value = crate::$type;

                    fn expecting(
                        &self,
                        formatter: &mut std::fmt::Formatter<'_>,
                    ) -> std::fmt::Result {
                        formatter.write_str(concat!(
                            "the name of a `", stringify!($type), "` variant",
                        ))
                    }

                    fn visit_str<E: serde::de::Error>(
                        self,
                        value: &str,
                    ) -> std::result::Result<Self::Value, E> {
                        match value {
                            $(
                                stringify!($variant) => Ok(crate::$type::$variant),
                            )*
                            _ => Err(E::invalid_value(serde::de::Unexpected::Str(value), &self)),
                        }
                    }
                }

                deserializer.deserialize_str(Visitor)
            }
        }
    };
}
