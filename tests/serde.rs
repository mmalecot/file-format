#![cfg(feature = "serde")]

use file_format::{FileFormat, Kind};
use serde_test::{Token, assert_de_tokens_error, assert_tokens};

#[test]
fn test_file_format() {
    assert_tokens(&FileFormat::Zip, &[Token::Str("Zip")]);
}

#[test]
fn test_kind() {
    assert_tokens(&Kind::Archive, &[Token::Str("Archive")]);
}

#[test]
fn test_unknown_variant() {
    assert_de_tokens_error::<FileFormat>(
        &[Token::Str("Unknown")],
        "invalid value: string \"Unknown\", expected the name of a `FileFormat` variant",
    );
}
