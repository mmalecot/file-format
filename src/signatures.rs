//! Magic-byte signature definitions for all recognized file formats.
//!
//! Signatures are listed in descending order of byte length to ensure that longer, more specific
//! patterns are matched first, reducing the risk of false positives. Each entry maps a byte
//! sequence (with an optional offset) to a [`FileFormat`](crate::FileFormat) variant. The length of
//! a sequence preceded by `not`, which the data must not hold there, does not count.
//!
//! The few signatures that are not in the first page of the data are matched after all the others,
//! whatever their length, to spare reading other pages.

signatures! {
    // 59 bytes
    format = MicrosoftVisualStudioSolution
    value = b"\xEF\xBB\xBF\r\nMicrosoft Visual Studio Solution File, Format Version "
    value = b"\xEF\xBB\xBF\nMicrosoft Visual Studio Solution File, Format Version "
    value = b"Microsoft Visual Studio Solution File, Format Version "

    // 54 bytes
    format = PropertyListXml
    value = b"<!DOCTYPE plist"
    value = b"<plist"
    value = b"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<!DOCTYPE plist"

    // 52 bytes
    format = Abiword
    value = b"\xEF\xBB\xBF<!DOCTYPE abiword PUBLIC", b"<abiword template=\"false\"" offset = 102
    value = b"<!DOCTYPE abiword PUBLIC", b"<abiword template=\"false\"" offset = 102
    value = b"\xEF\xBB\xBF<abiword template=\"false\""
    value = b"<abiword template=\"false\""

    // 51 bytes
    format = AbiwordTemplate
    value = b"\xEF\xBB\xBF<!DOCTYPE abiword PUBLIC", b"<abiword template=\"true\"" offset = 102
    value = b"<!DOCTYPE abiword PUBLIC", b"<abiword template=\"true\"" offset = 102
    value = b"\xEF\xBB\xBF<abiword template=\"true\""
    value = b"<abiword template=\"true\""

    // 48 bytes
    format = JsonFeed
    value = b"{\r\n    \"version\": \"https://jsonfeed.org/version/"
    value = b"{\n    \"version\": \"https://jsonfeed.org/version/"
    value = b"{\r    \"version\": \"https://jsonfeed.org/version/"
    value = b"{\r\n  \"version\": \"https://jsonfeed.org/version/"
    value = b"{\r\n\t\"version\": \"https://jsonfeed.org/version/"
    value = b"{\n  \"version\": \"https://jsonfeed.org/version/"
    value = b"{\n\t\"version\": \"https://jsonfeed.org/version/"
    value = b"{\r  \"version\": \"https://jsonfeed.org/version/"
    value = b"{\r\t\"version\": \"https://jsonfeed.org/version/"
    value = b"{\"version\": \"https://jsonfeed.org/version/"
    value = b"{\"version\":\"https://jsonfeed.org/version/"

    format = SonyAlphaRaw
    value = b"\x49\x49\x2A\x00\x08\x00\x00\x00", b"\xFE\x00\x04\x00\x01\x00\x00\x00\x01\x00\x00\x00\x03\x01\x03\x00\x01\x00\x00\x00\x06\x00\x00\x00\x0E\x01\x02\x00\x09\x00\x00\x00" offset = 10, b"\x0F\x01\x02\x00\x06\x00\x00\x00" offset = 46
    value = b"\x49\x49\x2A\x00\x08\x00\x00\x00", b"\xFE\x00\x04\x00\x01\x00\x00\x00\x01\x00\x00\x00" offset = 10, b"\x03\x01\x03\x00\x01\x00\x00\x00\x06\x00\x00\x00\x0E\x01\x02\x00\x20\x00\x00\x00" offset = 46, b"\x0F\x01\x02\x00\x10\x00\x00\x00" offset = 70
    value = b"\x49\x49\x2A\x00\x08\x00\x00\x00", b"\xFE\x00\x04\x00\x01\x00\x00\x00\x01\x00\x00\x00\x03\x01\x03\x00\x01\x00\x00\x00\x06\x00\x00\x00\x0E\x01\x02\x00" offset = 10, b"\x0F\x01\x02\x00\x05\x00\x00\x00" offset = 46
    value = b"\x49\x49\x2A\x00\x08\x00\x00\x00", b"\xFE\x00\x04\x00\x01\x00\x00\x00\x01\x00\x00\x00\x03\x01\x03\x00\x01\x00\x00\x00\x06\x00\x00\x00\x0E\x01\x02\x00" offset = 10, b"\x0F\x01\x02\x00\x0B\x00\x00\x00" offset = 46

    // 44 bytes
    format = ProgramDatabase
    value = b"Microsoft C/C++ MSF 7.00\r\n\x1ADS\0\0\0"
    value = b"Microsoft C/C++ program database 2.00\r\n\x1AJG\0\0"
    value = b"BSJB", b"PDB v1.0" offset = 16

    // 40 bytes
    format = Binhex
    value = b"(This file must be converted with BinHex"

    format = NikonElectronicFile
    value = b"\x49\x49\x2A\x00\x08\x00\x00\x00", b"\xFE\x00\x04\x00\x01\x00\x00\x00\x01\x00\x00\x00\x03\x01\x03\x00\x01\x00\x00\x00\x06\x00\x00\x00\x0F\x01\x02\x00\x12\x00\x00\x00" offset = 10
    value = b"\x49\x49\x2A\x00\x08\x00\x00\x00", b"\x0E\x01\x02\x00\x0B\x00\x00\x00" offset = 82, b"\x0F\x01\x02\x00\x06\x00\x00\x00" offset = 94, b"\x17\x01\x04\x00\x01\x00\x00\x00\x00\xE1\x00\x00" offset = 166
    value = b"\x49\x49\x2A\x00\x08\x00\x00\x00", b"\x0F\x01\x02\x00\x12\x00\x00\x00" offset = 82, b"\x17\x01\x04\x00\x01\x00\x00\x00\x00\xE1\x00\x00" offset = 154
    value = b"\x4D\x4D\x00\x2A\x00\x00\x00\x08", b"\x01\x0F\x00\x02\x00\x00\x00\x12" offset = 82, b"\x01\x17\x00\x04\x00\x00\x00\x01\x00\x00\xE1\x00" offset = 154
    value = b"\x4D\x4D\x00\x2A\x00\x00\x00\x08", b"\x01\x0F\x00\x02\x00\x00\x00\x12" offset = 94, b"\x01\x17\x00\x04\x00\x00\x00\x01\x00\x00\xE1\x00" offset = 154

    format = TimedTextMarkupLanguage
    value = b"\xEF\xBB\xBF<tt xmlns=\"http://www.w3.org/ns/ttml\""
    value = b"<tt xmlns=\"http://www.w3.org/ns/ttml\""
    value = b"<tt:tt xmlns:tt="
    value = b"<tt xml:lang="

    // 39 bytes
    format = PemCertificateSigningRequest
    value = b"-----BEGIN NEW CERTIFICATE REQUEST-----"
    value = b"-----BEGIN CERTIFICATE REQUEST-----"

    // 37 bytes
    format = PemPrivateKey
    value = b"-----BEGIN ENCRYPTED PRIVATE KEY-----"
    value = b"-----BEGIN OPENSSH PRIVATE KEY-----"
    value = b"-----BEGIN ECDSA PRIVATE KEY-----"
    value = b"-----BEGIN DSA PRIVATE KEY-----"
    value = b"-----BEGIN RSA PRIVATE KEY-----"
    value = b"-----BEGIN EC PRIVATE KEY-----"
    value = b"-----BEGIN PRIVATE KEY-----"

    format = PgpPrivateKeyBlock
    value = b"-----BEGIN PGP PRIVATE KEY BLOCK-----"

    // 36 bytes
    format = PgpPublicKeyBlock
    value = b"-----BEGIN PGP PUBLIC KEY BLOCK-----"

    format = SasDataSet
    value = b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xC2\xEA\x81\x60\xB3\x14\x11\xCF\xBD\x92\x08\x00\x09\xC7\x31\x8C\x18\x1F\x10\x11", b"DATA" offset = 156

    // 34 bytes
    format = AgeEncryption
    value = b"-----BEGIN AGE ENCRYPTED FILE-----"
    value = b"age-encryption.org/"

    format = PgpSignedMessage
    value = b"-----BEGIN PGP SIGNED MESSAGE-----"

    // 32 bytes
    format = MicrosoftReader
    value = b"ITOLITLS\x01\0\0\0(\0\0\0", b"\xC1\x07\x90\x0A\x76\x40\xD3\x11\x87\x89\x00\x00\xF8\x10\x57\x54" offset = 24

    format = PemPublicKey
    value = b"-----BEGIN ECDSA PUBLIC KEY-----"
    value = b"-----BEGIN DSA PUBLIC KEY-----"
    value = b"-----BEGIN RSA PUBLIC KEY-----"
    value = b"-----BEGIN EC PUBLIC KEY-----"
    value = b"-----BEGIN PUBLIC KEY-----"

    format = PolygonBinary
    value = b"ply\r\nformat binary_little_endian"
    value = b"ply\nformat binary_little_endian"
    value = b"ply\rformat binary_little_endian"
    value = b"ply\r\nformat binary_big_endian"
    value = b"ply\nformat binary_big_endian"
    value = b"ply\rformat binary_big_endian"

    format = Sketchup
    value = b"\xFF\xFE\xFF\x0ES\0k\0e\0t\0c\0h\0U\0p\0 \0M\0o\0d\0e\0l\0"

    // 30 bytes
    format = FlexibleImageTransportSystem
    value = b"SIMPLE  =                    T"

    // 29 bytes
    format = NeoGeoPocketColorRom
    value = b" LICENSED BY SNK CORPORATION", b"\x10" offset = 35
    value = b"COPYRIGHT BY SNK CORPORATION", b"\x10" offset = 35

    format = PgpSignature
    value = b"-----BEGIN PGP SIGNATURE-----"

    // 28 bytes
    format = MaccaptionClosedCaptions
    value = b"File Format=MacCaption_MCC V"

    format = NeoGeoPocketRom
    value = b" LICENSED BY SNK CORPORATION"
    value = b"COPYRIGHT BY SNK CORPORATION"

    format = PrinterFontAscii
    value = b"%!FontType1"
    value = b"%!PS-Adobe-3.0 Resource-Font"
    value = b"%!PS-AdobeFont"

    format = StataDataFile
    value = b"<stata_dta><header><release>"
    value = b"\x67\x01\x01\x00"
    value = b"\x67\x02\x01\x00"
    value = b"\x68\x01\x01\x00"
    value = b"\x68\x02\x01\x00"
    value = b"\x69\x01\x01\x00"
    value = b"\x69\x02\x01\x00"
    value = b"\x6A\x01\x01\x00"
    value = b"\x6A\x02\x01\x00"
    value = b"\x6B\x01\x01\x00"
    value = b"\x6B\x02\x01\x00"
    value = b"\x6C\x01\x01\x00"
    value = b"\x6C\x02\x01\x00"
    value = b"\x6D\x01\x01\x00"
    value = b"\x6D\x02\x01\x00"
    value = b"\x6E\x01\x01\x00"
    value = b"\x6E\x02\x01\x00"
    value = b"\x6F\x01\x01\x00"
    value = b"\x6F\x02\x01\x00"
    value = b"\x70\x01\x01\x00"
    value = b"\x70\x02\x01\x00"
    value = b"\x71\x01\x01\x00"
    value = b"\x71\x02\x01\x00"
    value = b"\x72\x01\x01\x00"
    value = b"\x72\x02\x01\x00"
    value = b"\x73\x01\x01\x00"
    value = b"\x73\x02\x01\x00"
    value = b"\x66\x00\x01\x00"

    format = Vcalendar
    value = b"BEGIN:VCALENDAR\r\nVERSION:1.0"
    value = b"BEGIN:VCALENDAR\nVERSION:1.0"
    value = b"BEGIN:VCALENDAR\rVERSION:1.0"

    // 27 bytes
    format = PaintshopProImage
    value = b"Paint Shop Pro Image File\n\x1A"

    format = PemCertificate
    value = b"-----BEGIN CERTIFICATE-----"

    format = PgpMessage
    value = b"-----BEGIN PGP MESSAGE-----"

    format = SnesSpc700SoundFile
    value = b"SNES-SPC700 Sound File Data"

    // 26 bytes
    format = TrainingCenterXml
    value = b"\xEF\xBB\xBF<TrainingCenterDatabase"
    value = b"<TrainingCenterDatabase"

    // 25 bytes
    format = AsylumMusicFormat
    value = b"ASYLUM Music Format V1.0\0"

    format = Nut
    value = b"nut/multimedia container\0"

    // 24 bytes
    format = AdobeIndesignDocument
    value = b"\x06\x06\xED\xF5\xD8\x1D\x46\xE5\xBD\x31\xEF\xE7\xFE\x74\xB7\x1DDOCUMENT"

    format = ClojureScript
    value = b"#!/usr/local/bin/clojure"
    value = b"#!/usr/bin/env clojure"
    value = b"#!/usr/local/bin/clj"
    value = b"#!/usr/bin/clojure"
    value = b"#!/usr/bin/env clj"
    value = b"#!/usr/bin/clj"

    format = MathematicalMarkupLanguage
    value = b"\xEF\xBB\xBF<!DOCTYPE math PUBLIC"
    value = b"<!DOCTYPE math PUBLIC"
    value = b"\xEF\xBB\xBF<math"
    value = b"<math"
    value = b"\xEF\xBB\xBF<mml:math"
    value = b"<mml:math"

    // 23 bytes
    format = Extensible3d
    value = b"\xEF\xBB\xBF<!DOCTYPE X3D PUBLIC"
    value = b"<!DOCTYPE X3D PUBLIC"
    value = b"\xEF\xBB\xBF<X3D"
    value = b"\xEF\xBB\xBF<x3d"
    value = b"<X3D"
    value = b"<x3d"

    format = MatlabMatFile
    value = b"MATLAB 5.0 MAT-file", b"\x00\x01\x49\x4D" offset = 124
    value = b"MATLAB 5.0 MAT-file", b"\x01\x00\x4D\x49" offset = 124
    value = b"MATLAB 7.3 MAT-file", b"\x00\x02\x49\x4D" offset = 124

    format = Opennurbs
    value = b"3D Geometry File Format"

    format = PythonScript
    value = b"#!/usr/local/bin/python"
    value = b"#!/usr/bin/env python"
    value = b"#!/usr/bin/python"

    format = SasTransportFile
    value = b"HEADER RECORD*******LIB"

    // 22 bytes
    format = CreativeVoice
    value = b"Creative Voice File\x1A\x1A\0"

    format = ToolCommandLanguageScript
    value = b"#!/usr/local/bin/tclsh"
    value = b"#!/usr/local/bin/wish"
    value = b"#!/usr/bin/env tclsh"
    value = b"#!/usr/local/bin/tcl"
    value = b"#!/usr/bin/env wish"
    value = b"#!/usr/bin/env tcl"
    value = b"#!/usr/bin/tclsh"
    value = b"#!/usr/bin/wish"
    value = b"#!/usr/bin/tcl"

    // 21 bytes
    format = DebianPackage
    value = b"!<arch>\ndebian-binary"

    format = Filmbox
    value = b"Kaydara FBX Binary  \0"
    value = b"; FBX "

    format = RubyScript
    value = b"#!/usr/local/bin/ruby"
    value = b"#!/usr/bin/env ruby"
    value = b"#!/usr/bin/ruby"

    format = ShellScript
    value = b"#!/usr/local/bin/bash"
    value = b"#!/usr/local/bin/fish"
    value = b"#!/usr/local/bin/tcsh"
    value = b"#!/usr/local/bin/ash"
    value = b"#!/usr/local/bin/zsh"
    value = b"#!/usr/bin/env bash"
    value = b"#!/usr/bin/env dash"
    value = b"#!/usr/bin/env fish"
    value = b"#!/usr/bin/env ksh"
    value = b"#!/usr/bin/env zsh"
    value = b"#!/usr/bin/env sh"
    value = b"#!/usr/local/bash"
    value = b"#!/usr/local/tcsh"
    value = b"#!/usr/bin/bash"
    value = b"#!/usr/bin/dash"
    value = b"#!/usr/bin/fish"
    value = b"#!/usr/bin/tcsh"
    value = b"#!/usr/bin/ksh"
    value = b"#!/usr/bin/zsh"
    value = b"#!/usr/bin/sh"
    value = b"#! /bin/bash"
    value = b"#!/bin/bash"
    value = b"#!/bin/dash"
    value = b"#!/bin/tcsh"
    value = b"#!/bin/ash"
    value = b"#!/bin/csh"
    value = b"#!/bin/ksh"
    value = b"#!/bin/zsh"
    value = b"#! /bin/sh"
    value = b"#!/bin/sh"

    format = VirtualMachineDisk
    value = b"# Disk DescriptorFile"
    value = b"COWD\x01"
    value = b"KDMV\x01"
    value = b"KDMV\x02"
    value = b"KDMV\x03"

    format = WindowsMediaPlaylist
    value = b"<?wpl version=\"1.0\"?>"

    // 20 bytes
    format = Geopackage
    value = b"SQLite format 3\0", b"GPKG" offset = 68
    value = b"SQLite format 3\0", b"GP10" offset = 68
    value = b"SQLite format 3\0", b"GP11" offset = 68

    format = InterQuakeExport
    value = b"# Inter-Quake Export"

    format = LuaScript
    value = b"#!/usr/local/bin/lua"
    value = b"#!/usr/bin/env lua"
    value = b"#!/usr/bin/lua"

    format = Mbtiles
    value = b"SQLite format 3\0", b"MPBX" offset = 68

    format = MicrosoftVisioDrawing
    value = b"Visio (TM) Drawing\r\n"

    format = WindowsShortcut
    value = b"\x4C\x00\x00\x00\x01\x14\x02\x00\x00\x00\x00\x00\xC0\x00\x00\x00\x00\x00\x00\x46"

    // 19 bytes
    format = AsciiSceneExport
    value = b"*3DSMAX_ASCIIEXPORT"

    format = AutodeskAlias
    value = b"Alias PowerAnimator" offset = 12
    value = b"\x8FStudioPacketFile"
    value = b"Alias Studio" offset = 12

    format = OggTheora
    value = b"OggS", b"fishead\0" offset = 28, b"\x80theora" offset = 120
    value = b"OggS", b"fishead\0" offset = 28, b"\x80theora" offset = 136
    value = b"OggS", b"\x80theora" offset = 28

    format = PerlScript
    value = b"#!/usr/bin/env perl"
    value = b"#!/usr/bin/perl"

    // 18 bytes
    format = DrawingExchangeFormatBinary
    value = b"AutoCAD Binary DXF"

    format = Glyphs
    value = b"{\r\n.appVersion = \""
    value = b"{\n.appVersion = \""
    value = b"{\r.appVersion = \""

    format = Musicxml
    value = b"\xEF\xBB\xBF<score-partwise"
    value = b"<score-partwise"
    value = b"\xEF\xBB\xBF<score-timewise"
    value = b"<score-timewise"

    format = ScenaristClosedCaptions
    value = b"Scenarist_SCC V1.0"

    // 17 bytes
    format = AdobeFontMetrics
    value = b"StartFontMetrics "
    value = b"StartFontMetrics\t"

    format = Bittorrent
    value = b"d13:announce-list"
    value = b"d13:creation date"
    value = b"d10:created by"
    value = b"d8:announce"
    value = b"d8:encoding"
    value = b"d8:url-list"
    value = b"d7:comment"
    value = b"d4:info"

    format = EncapsulatedPostscript
    value = b"%!PS-Adobe-", b" EPSF-" offset = 14
    value = b"\xC5\xD0\xD3\xC6"

    format = HangulWordProcessor
    value = b"HWP Document File"

    format = HypertextMarkupLanguage
    value = b"\xEF\xBB\xBF<!DOCTYPE HTML"
    value = b"\xEF\xBB\xBF<!DOCTYPE html"
    value = b"\xEF\xBB\xBF<!doctype HTML"
    value = b"\xEF\xBB\xBF<!doctype html"
    value = b"\xEF\xBB\xBF<html"
    value = b"\xEF\xBB\xBF<HTML"
    value = b"<!DOCTYPE HTML"
    value = b"<!DOCTYPE html"
    value = b"<!doctype HTML"
    value = b"<!doctype html"
    value = b"<html"
    value = b"<HTML"

    format = PolygonAscii
    value = b"ply\r\nformat ascii"
    value = b"ply\nformat ascii"
    value = b"ply\rformat ascii"

    // 16 bytes
    format = AdvancedSystemsFormat
    value = b"\x30\x26\xB2\x75\x8E\x66\xCF\x11\xA6\xD9\x00\xAA\x00\x62\xCE\x6C"

    format = DrawIo
    value = b"\xEF\xBB\xBF<mxfile"
    value = b"<mxfile"
    value = b"\xEF\xBB\xBF<mxGraphModel"
    value = b"<mxGraphModel"

    format = Fasttracker2ExtendedModule
    value = b"Extended Module:"

    format = InterQuakeModel
    value = b"INTERQUAKEMODEL\0"

    format = MacosAlias
    value = b"book\0\0\0\0mark\0\0\0\0"

    format = ScalableVectorGraphics
    value = b"\xEF\xBB\xBF<!DOCTYPE svg"
    value = b"<!DOCTYPE svg"
    value = b"\xEF\xBB\xBF<SVG"
    value = b"\xEF\xBB\xBF<svg"
    value = b"<SVG"
    value = b"<svg"

    format = SonyWave64
    value = b"\x72\x69\x66\x66\x2E\x91\xCF\x11\xA5\xD6\x28\xDB\x04\xC1\x00\x00"

    format = Sqlite3
    value = b"SQLite format 3\0"

    format = Stuffit
    value = b"StuffIt (c)1997", b"\x05" offset = 82
    value = b"StuffIt (c)1997" offset = 128, b"\x05" offset = 210
    value = b"SIT!" offset = 128, b"rLau" offset = 138
    value = b"SIT!", b"rLau" offset = 10

    format = SubstationAlpha
    value = b"[Script Info]"
    value = b"\xEF\xBB\xBF[Script Info]"

    format = UniversalSubtitleFormat
    value = b"\xEF\xBB\xBF<USFSubtitles"
    value = b"<USFSubtitles"

    format = VirtualRealityModelingLanguage
    value = b"#VRML V1.0 ascii"
    value = b"#VRML V2.0 utf8"

    format = WindowsRecordedTvShow
    value = b"\xB7\xD8\x00\x20\x37\x49\xDA\x11\xA6\x4E\x00\x07\xE9\x5E\xAD\x8D"

    // 15 bytes
    format = BiovisionHierarchy
    value = b"HIERARCHY\nROOT"
    value = b"HIERARCHY\r\nROOT"

    format = CaligariTruespace
    value = b"Caligari V00.01"

    format = Fictionbook
    value = b"\xEF\xBB\xBF<FictionBook"
    value = b"<FictionBook"

    format = FujifilmRaw
    value = b"FUJIFILMCCD-RAW"

    format = Icalendar
    value = b"BEGIN:VCALENDAR"

    format = LiquidTrackerModule
    value = b"Liquid Module:", b"\x1A" offset = 64
    value = b"NO\0\0"

    format = MapinfoInterchangeFormat
    value = b"Version ", b"Charset" offset = 12
    value = b"Version ", b"Charset" offset = 13
    value = b"Version ", b"Charset" offset = 14
    value = b"Version ", b"Charset" offset = 15
    value = b"Version ", b"Charset" offset = 16

    format = MegaDriveRom
    value = b"SEGA MEGA DRIVE" offset = 256
    value = b"SEGA MEGA DRIVE" offset = 257
    value = b"SEGA GENESIS" offset = 256
    value = b"SEGA GENESIS" offset = 257

    format = MicrosoftAccess2007Database
    value = b"Standard ACE DB" offset = 4

    format = MicrosoftAccessDatabase
    value = b"Standard Jet DB" offset = 4

    format = PrinterFontBinary
    value = b"\x80\x01", b"%!" offset = 6
    value = b"\x80\x01", b"%PS-AdobeFont" offset = 6

    // 14 bytes
    format = CanonRaw
    value = b"II\x1A\0\0\0HEAPCCDR"

    format = Latex
    value = b"\\documentclass"
    value = b"\\documentstyle"

    format = MagickImageFileFormat
    value = b"id=ImageMagick"

    format = MaterialExchangeFormat
    value = b"\x06\x0E\x2B\x34\x02\x05\x01\x01\x0D\x01\x02\x01\x01\x02"

    format = UltraTrackerModule
    value = b"MAS_UTrack_V00"

    // 13 bytes
    format = Commodore64Cartridge
    value = b"C64 CARTRIDGE"

    format = JupiterTessellation
    value = b"Version ", b"\x00\x00\x00\x00\x00" offset = 80
    value = b"Version ", b"\x01\x00\x00\x00\x00" offset = 80

    format = StandardForTheExchangeOfProductModelData
    value = b"ISO-10303-21;"

    // 12 bytes
    format = Activemime
    value = b"ActiveMime\0\0"

    format = AnimatedPortableNetworkGraphics
    value = b"\x89PNG\r\n\x1A\n", b"acTL" offset = 37
    value = b"\x89PNG\r\n\x1A\n", b"acTL" offset = 58

    format = Appimage
    value = b"\x7FELF", b"AI\x01\x00\x00\x00\x00\x00" offset = 8
    value = b"\x7FELF", b"AI\x02\x00\x00\x00\x00\x00" offset = 8

    format = Av1ImageFileFormat
    value = b"ftypavif" offset = 4
    value = b"ftypmif3avif" offset = 4

    format = CdAudio
    value = b"RIFF", b"CDDAfmt " offset = 8

    format = DataInterchangeFormat
    value = b"TABLE\n0,1\n"
    value = b"TABLE\r0,1\r"
    value = b"TABLE\r\n0,1\r\n"

    format = Djvu
    value = b"AT&TFORM", b"DJVI" offset = 12
    value = b"AT&TFORM", b"DJVM" offset = 12
    value = b"AT&TFORM", b"DJVU" offset = 12
    value = b"AT&TFORM", b"THUM" offset = 12

    format = DrawingExchangeFormatAscii
    value = b"999\r\ndxflib"
    value = b"999\r\ndxfrw"
    value = b"999\ndxflib"
    value = b"999\ndxfrw"
    value = b"  0\r\nSECTION"
    value = b" 0\r\nSECTION"
    value = b"0\r\nSECTION"
    value = b"  0\nSECTION"
    value = b" 0\nSECTION"
    value = b"0\nSECTION"

    format = ExtensibleMarkupLanguage
    value = b"\xFE\xFF\0<\0?\0x\0m\0l"
    value = b"\xFF\xFE<\0?\0x\0m\0l\0"
    value = b"\xEF\xBB\xBF<?xml"
    value = b"<?xml"

    format = GlyphBitmapDistributionFormat
    value = b"STARTFONT 2."

    format = JpegXl
    value = b"\0\0\0\x0CJXL \r\n\x87\n"
    value = b"\xFF\n"

    format = JpegXs
    value = b"\x00\x00\x00\x0C\x4A\x58\x53\x20\x0D\x0A\x87\x0A"

    format = KhronosTexture
    value = b"\xABKTX 11\xBB\r\n\x1A\n"

    format = KhronosTexture2
    value = b"\xABKTX 20\xBB\r\n\x1A\n"

    format = MayaAscii
    value = b"//Maya ASCII"

    format = Nuppelvideo
    value = b"MythTVVideo\0"
    value = b"NuppelVideo\0"

    format = OggOpus
    value = b"OggS", b"OpusHead" offset = 28

    format = PanasonicRaw
    value = b"\x49\x49\x55\x00\x18\x00\x00\x00\x88\xE7\x74\xD8"
    value = b"\x49\x49\x55\x00\x08\x00\x00\x00"

    format = ShoutcastPlaylist
    value = b"[PLAYLIST]\r\n"
    value = b"[Playlist]\r\n"
    value = b"[playlist]\r\n"
    value = b"[PLAYLIST]\n"
    value = b"[Playlist]\n"
    value = b"[playlist]\n"
    value = b"[PLAYLIST]\r"
    value = b"[Playlist]\r"
    value = b"[playlist]\r"

    format = Twinvq
    value = b"TWIN97012000"

    format = XmlShareablePlaylistFormat
    value = b"\xEF\xBB\xBF<playlist"
    value = b"<playlist"

    // 11 bytes
    format = CollaborativeDesignActivity
    value = b"\xEF\xBB\xBF<COLLADA"
    value = b"\xEF\xBB\xBF<collada"
    value = b"<COLLADA"
    value = b"<collada"

    format = GeneralDigitalMusic
    value = b"\x47\x44\x4D\xFE", b"\r\n\x1AGMFS" offset = 68

    format = OggSpeex
    value = b"OggS", b"Speex  " offset = 28

    format = OggVorbis
    value = b"OggS", b"\x01vorbis" offset = 28

    format = OpenstreetmapProtocolbufferBinaryFormat
    value = b"\n\tOSMHeader" offset = 4

    format = RadianceHdr
    value = b"#?RADIANCE\n"
    value = b"#?RGBE\n"

    format = TiledTilesetXml
    value = b"\xEF\xBB\xBF<tileset"
    value = b"<tileset"

    format = Vcard
    value = b"BEGIN:VCARD"

    // 10 bytes
    format = BmfontAscii
    value = b"info face="

    format = DerCertificate
    value = b"\x30\x82", b"\x30\x82" offset = 4, b"\xA0\x03\x02\x01\x02\x02" offset = 8
    value = b"\x30\x82", b"\x30\x81" offset = 4, b"\xA0\x03\x02\x01\x02\x02" offset = 7
    value = b"\x30\x81", b"\x30\x81" offset = 3, b"\xA0\x03\x02\x01\x02\x02" offset = 6

    format = InitialGraphicsExchangeSpecification
    value = b"S      1\r\n" offset = 72
    value = b"S0000001\r\n" offset = 72
    value = b"S      1\n" offset = 72
    value = b"S      1\r" offset = 72
    value = b"S0000001\n" offset = 72
    value = b"S0000001\r" offset = 72

    format = MicrosoftPaint
    value = b"DanM", b"\x00\x00\x00\x00\x00\x00" offset = 26
    value = b"LinS", b"\x00\x00\x00\x00\x00\x00" offset = 26

    format = MicrosoftWorksDatabase
    value = b"\x20\x54\x02\x00\x00\x00\x05\x54\x02\x00"
    value = b"\xFF\x54\x02\x00\x00\x00\x05\x54\x02\x00"

    format = MicrosoftWorksSpreadsheet
    value = b"\x00\x00\x02\x00\x04\x04\x05\x54\x02\x00"
    value = b"\xFF\x00\x02\x00\x04\x04\x05\x54\x02\x00"

    format = Milkshape3d
    value = b"MS3D000000"

    format = Mp3Url
    value = b"\xEF\xBB\xBF#EXTM3U"
    value = b"#EXTM3U"

    format = OggMedia
    value = b"OggS", b"\x01video" offset = 28

    format = PhantomCine
    value = b"\x43\x49\x2C\x00", b"\x00" offset = 5, b"\x00" offset = 7, b"\x2C\x00\x00\x00" offset = 24

    format = Snappy
    value = b"\xFF\x06\0\0sNaPpY"

    // 9 bytes
    format = Atari7800Rom
    value = b"ATARI7800" offset = 1

    format = Bzip2
    value = b"BZh", b"\x17\x72\x45\x38\x50\x90" offset = 4
    value = b"BZh", b"1AY&SY" offset = 4

    format = DigitalTrackerModule
    value = b"D.T.\0\0\0", b"\x00\x00" offset = 8

    format = GameBoyColorRom
    value = b"\xCE\xED\x66\x66\xCC\x0D\x00\x0B" offset = 260, b"\x80" offset = 323
    value = b"\xCE\xED\x66\x66\xCC\x0D\x00\x0B" offset = 260, b"\xC0" offset = 323

    format = GameGearRom
    value = b"TMR SEGA" offset = 32752, b"\x50" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x51" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x5C" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x5E" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x5F" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x60" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x61" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x6C" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x6E" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x6F" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x70" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x71" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x7C" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x7E" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x7F" offset = 32767

    format = Lzop
    value = b"\x89LZO\0\r\n\x1A\n"

    format = MsDosBatch
    value = b"@ECHO OFF"
    value = b"@Echo Off"
    value = b"@Echo off"
    value = b"@echo off"

    format = OggFlac
    value = b"OggS", b"\x7FFLAC" offset = 28

    format = SegaMasterSystemRom
    value = b"TMR SEGA" offset = 32752, b"\x30" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x31" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x3C" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x3E" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x3F" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x40" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x41" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x4C" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x4E" offset = 32767
    value = b"TMR SEGA" offset = 32752, b"\x4F" offset = 32767

    format = SubripText
    value = b"\xEF\xBB\xBF0\r\n00:"
    value = b"\xEF\xBB\xBF1\r\n00:"
    value = b"\xEF\xBB\xBF0\n00:"
    value = b"\xEF\xBB\xBF1\n00:"
    value = b"\r\n1\r\n00:"
    value = b"0\r\n00:"
    value = b"1\r\n00:"
    value = b"\n1\n00:"
    value = b"0\n00:"
    value = b"1\n00:"

    format = SynchronizedAccessibleMediaInterchange
    value = b"<SAMI>"
    value = b"<sami>"
    value = b"\xEF\xBB\xBF<SAMI>"

    format = WebVideoTextTracks
    value = b"\xEF\xBB\xBFWEBVTT"
    value = b"WEBVTT"

    format = WindowsBitmap
    value = b"BM", b"\0\0" offset = 12, b"\0\0\0" offset = 15, b"\x01\x00" offset = 26
    value = b"BM", b"\x0C\x00\x00\x00" offset = 14, b"\x01\x00" offset = 22

    format = XPixmap
    value = b"/* XPM */"
    value = b"! XPM2"

    format = XmlLocalizationInterchangeFileFormat
    value = b"\xEF\xBB\xBF<xliff"
    value = b"<xliff"

    // 8 bytes
    format = ActionsMediaVideo
    value = b"RIFF", b"AMV " offset = 8

    format = AmiPro
    value = b"[ver]\r\n\t"

    format = AppleDiskImage
    value = b"encrcdsa"

    format = AppleDouble
    value = b"\x00\x05\x16\x07\x00\x01\x00\x00"
    value = b"\x00\x05\x16\x07\x00\x02\x00\x00"

    format = AppleSingle
    value = b"\x00\x05\x16\x00\x00\x01\x00\x00"
    value = b"\x00\x05\x16\x00\x00\x02\x00\x00"

    format = Atom
    value = b"\xEF\xBB\xBF<feed"
    value = b"<feed"

    format = AudioInterchangeFileFormat
    value = b"FORM", b"AIFC" offset = 8
    value = b"FORM", b"AIFF" offset = 8

    format = AudioVideoInterleave
    value = b"RIFF", b"AVI " offset = 8

    format = Av1ImageFileFormatSequence
    value = b"ftypavis" offset = 4

    format = BlizzardPicture
    value = b"\x42\x4C\x50\x31\x00\x00\x00\x00"
    value = b"\x42\x4C\x50\x31\x01\x00\x00\x00"
    value = b"\x42\x4C\x50\x32\x01\x00\x00\x00"

    format = BroadBandEbook
    value = b"L\0R\0F\0\0\0"

    format = CommonDataFormat
    value = b"\xCD\xF3\x00\x01\x00\x00\xFF\xFF"
    value = b"\xCD\xF3\x00\x01\xCC\xCC\x00\x01"
    value = b"\xCD\xF2\x60\x02\x00\x00\xFF\xFF"
    value = b"\xCD\xF2\x60\x02\xCC\xCC\x00\x01"

    format = CompoundFileBinary
    value = b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"

    format = DirectxModel
    value = b"xof 0302"
    value = b"xof 0303"

    format = DtsHd
    value = b"DTSHDHDR"

    format = E57
    value = b"ASTM-E57"

    format = EightBitSampledVoice
    value = b"FORM", b"8SVX" offset = 8

    format = EnhancedMetafile
    value = b"\x01\x00\x00\x00", b" EMF" offset = 40

    format = ExperimentalComputingFacility
    value = b"gimp xcf"

    format = ExtensibleImageSerializationFormat
    value = b"XISF0100"

    format = Farbfeld
    value = b"farbfeld"

    format = FigmaDesign
    value = b"fig-kiwi"

    format = FourXMovie
    value = b"RIFF", b"4XMV" offset = 8

    format = GalaxyMusicSystemModule
    value = b"\x4D\x55\x53\x45\xDE\xAD\xBA\xBE"
    value = b"\x4D\x55\x53\x45\xDE\xAD\xBE\xAF"

    format = GameBoyAdvanceRom
    value = b"\x24\xFF\xAE\x51\x69\x9A\xA2\x21" offset = 4

    format = GameBoyRom
    value = b"\xCE\xED\x66\x66\xCC\x0D\x00\x0B" offset = 260

    format = GimpBrush
    value = b"\x00\x00\x00\x02" offset = 4, b"GIMP" offset = 20
    value = b"\x00\x00\x00\x03" offset = 4, b"GIMP" offset = 20

    format = HalfLifeModel
    value = b"\x49\x44\x53\x51\x0A\x00\x00\x00"
    value = b"\x49\x44\x53\x54\x0A\x00\x00\x00"

    format = HermesBytecode
    value = b"\xC6\x1F\xBC\x03\xC1\x03\x19\x1F"

    format = HierarchicalDataFormat5
    value = b"\x89HDF\r\n\x1A\n"
    value = b"\x89HDF\r\n\x1A\n" offset = 512
    value = b"\x89HDF\r\n\x1A\n" offset = 1024
    value = b"\x89HDF\r\n\x1A\n" offset = 2048

    format = HighEfficiencyImageCoding
    value = b"ftypheic" offset = 4
    value = b"ftypheim" offset = 4
    value = b"ftypheis" offset = 4
    value = b"ftypheix" offset = 4

    format = HighEfficiencyImageCodingSequence
    value = b"ftyphevc" offset = 4
    value = b"ftyphevm" offset = 4
    value = b"ftyphevs" offset = 4
    value = b"ftyphevx" offset = 4

    format = HighEfficiencyImageFileFormat
    value = b"ftypavci" offset = 4
    value = b"ftypmif1" offset = 4

    format = HighEfficiencyImageFileFormatSequence
    value = b"ftypavcs" offset = 4
    value = b"ftypmsf1" offset = 4

    format = InterleavedBitmap
    value = b"FORM", b"ILBM" offset = 8
    value = b"FORM", b"PBM " offset = 8

    format = Ivf
    value = b"DKIF\0\0 \0"

    format = Jpeg2000Part1
    value = b"ftypJP2 " offset = 16
    value = b"ftypjp2 " offset = 16

    format = Jpeg2000Part2
    value = b"ftypjpx " offset = 16

    format = Jpeg2000Part3
    value = b"ftypmjp2" offset = 16

    format = Jpeg2000Part6
    value = b"ftypjpm " offset = 16

    format = JpegNetworkGraphics
    value = b"\x8BJNG\r\n\x1A\n"

    format = KeepassDatabase
    value = b"\x03\xD9\xA2\x9A\x67\xFB\x4B\xB5"

    format = LightwaveObject
    value = b"FORM", b"LWLO" offset = 8
    value = b"FORM", b"LWO2" offset = 8
    value = b"FORM", b"LWO3" offset = 8
    value = b"FORM", b"LWOB" offset = 8

    format = Lotus123Worksheet
    value = b"\x00\x00\x02\x00\x04\x04"
    value = b"\x00\x00\x02\x00\x05\x04"
    value = b"\x00\x00\x02\x00\x06\x04"
    value = b"\x00\x00\x1A\x00\x00\x10\x04\x00"
    value = b"\x00\x00\x1A\x00\x02\x10\x04\x00"
    value = b"\x00\x00\x1A\x00\x03\x10\x04\x00"
    value = b"\x00\x00\x1A\x00\x05\x10\x04\x00"

    format = LytroLightFieldPicture
    value = b"\x89\x4C\x46\x50\x0D\x0A\x1A\x0A"

    format = MapinfoTable
    value = b"!TABLE\r\n"
    value = b"!TABLE\n"
    value = b"!Table\r\n"
    value = b"!Table\n"
    value = b"!table\r\n"
    value = b"!table\n"

    format = MayaBinary
    value = b"FOR4", b"MAYA" offset = 8
    value = b"FOR4", b"Maya" offset = 8
    value = b"FOR8", b"MAYA" offset = 16
    value = b"FOR8", b"Maya" offset = 16

    format = MicrosoftVirtualHardDisk
    value = b"conectix"

    format = MicrosoftVirtualHardDisk2
    value = b"vhdxfile"

    format = Mobipocket
    value = b"BOOKMOBI" offset = 60

    format = ModoScene
    value = b"FORM", b"LXOB" offset = 8

    format = Mpeg4Part14
    value = b"ftypARRI" offset = 4
    value = b"ftypFACE" offset = 4
    value = b"ftypMSNV" offset = 4
    value = b"ftypNDAS" offset = 4
    value = b"ftypNDSC" offset = 4
    value = b"ftypNDSH" offset = 4
    value = b"ftypNDSM" offset = 4
    value = b"ftypNDSP" offset = 4
    value = b"ftypNDSS" offset = 4
    value = b"ftypNDXC" offset = 4
    value = b"ftypNDXH" offset = 4
    value = b"ftypNDXM" offset = 4
    value = b"ftypNDXP" offset = 4
    value = b"ftypNDXS" offset = 4
    value = b"ftypXAVC" offset = 4
    value = b"ftypav01" offset = 4
    value = b"ftypavc1" offset = 4
    value = b"ftypcaqv" offset = 4
    value = b"ftypccff" offset = 4
    value = b"ftypcmf2" offset = 4
    value = b"ftypcmfc" offset = 4
    value = b"ftypdash" offset = 4
    value = b"ftypdby1" offset = 4
    value = b"ftypisml" offset = 4
    value = b"ftypiso2" offset = 4
    value = b"ftypiso3" offset = 4
    value = b"ftypiso4" offset = 4
    value = b"ftypiso5" offset = 4
    value = b"ftypiso6" offset = 4
    value = b"ftypiso7" offset = 4
    value = b"ftypiso8" offset = 4
    value = b"ftypiso9" offset = 4
    value = b"ftypisoa" offset = 4
    value = b"ftypisob" offset = 4
    value = b"ftypisoc" offset = 4
    value = b"ftypisod" offset = 4
    value = b"ftypisom" offset = 4
    value = b"ftypmmp4" offset = 4
    value = b"ftypmobi" offset = 4
    value = b"ftypmp21" offset = 4
    value = b"ftypmp41" offset = 4
    value = b"ftypmp42" offset = 4
    value = b"ftypmp4v" offset = 4
    value = b"ftypmp71" offset = 4
    value = b"ftypmsdh" offset = 4
    value = b"ftypmsix" offset = 4
    value = b"ftypnvr1" offset = 4
    value = b"ftyppiff" offset = 4

    format = MultiLayerArchive
    value = b"MLA\x01\x00\x00\x00"
    value = b"MLAFAAAA"

    format = MultipleImageNetworkGraphics
    value = b"\x8AMNG\r\n\x1A\n"

    format = NintendoDsRom
    value = b"\x24\xFF\xAE\x51\x69\x9A\xA2\x21" offset = 192
    value = b"\xC8\x60\x4F\xE2\x01\x70\x8F\xE2" offset = 192

    format = OktalyzerModule
    value = b"OKTASONG"

    format = PcapNextGenerationDump
    value = b"\x0A\x0D\x0D\x0A", b"\x1A\x2B\x3C\x4D" offset = 8
    value = b"\x0A\x0D\x0D\x0A", b"\x4D\x3C\x2B\x1A" offset = 8

    format = PhaseOneRaw
    value = b"\x49\x49\x2A\x00", b"IIII" offset = 8
    value = b"\x4D\x4D\x00\x2A", b"MMMM" offset = 8

    format = PolygonModelExtended
    value = b"\x50\x4D\x58\x20\x00\x00\x00\x40"
    value = b"\x50\x4D\x58\x20\x66\x66\x06\x40"

    format = PortableNetworkGraphics
    value = b"\x89PNG\r\n\x1A\n"

    format = ProtrackerStudioModule
    value = b"PSM ", b"FILE" offset = 8
    value = b"\x50\x53\x4D\xFE", b"\x1A" offset = 63

    format = Quake2Model
    value = b"\x49\x44\x50\x32\x08\x00\x00\x00"

    format = Quake3Model
    value = b"\x49\x44\x50\x33\x0F\x00\x00\x00"

    format = QuakeModel
    value = b"\x49\x44\x50\x4F\x06\x00\x00\x00"

    format = QualcommPurevoice
    value = b"RIFF", b"QLCM" offset = 8

    format = Quick3d
    value = b"quick3Do"
    value = b"quick3Ds"

    format = Realmedia
    value = b".RMF\0\0\0\x12"

    format = RoshalArchive
    value = b"Rar!\x1A\x07\x01\0"
    value = b"Rar!\x1A\x07\0"

    format = SimpleObjectAccessProtocol
    value = b"\xEF\xBB\xBF<soap"
    value = b"<soap"

    format = Soundfont2
    value = b"RIFF", b"sfbk" offset = 8

    format = StuffitX
    value = b"StuffIt!"
    value = b"StuffIt?"

    format = TapeArchive
    value = b"ustar\0\x30\x30" offset = 257
    value = b"ustar  \0" offset = 257

    format = ThirdGenerationPartnershipProject2
    value = b"ftypKDDI" offset = 4
    value = b"ftypkddi" offset = 4
    value = b"ftyp3g2" offset = 4

    format = UniversalSceneDescriptionBinary
    value = b"PXR-USDC"

    format = VectorQuantizedAnimation
    value = b"FORM", b"WVQA" offset = 8

    format = WaveformAudio
    value = b"BW64", b"WAVE" offset = 8
    value = b"RF64", b"WAVE" offset = 8
    value = b"RIFF", b"WAVE" offset = 8
    value = b"RIFX", b"WAVE" offset = 8

    format = Webp
    value = b"RIFF", b"WEBP" offset = 8

    format = WindowsAnimatedCursor
    value = b"RIFF", b"ACON" offset = 8

    format = WindowsImagingFormat
    value = b"MSWIM\0\0\0"
    value = b"WLPWM\0\0\0"

    format = Xwma
    value = b"RIFF", b"XWMA" offset = 8

    // 7 bytes
    format = Ac3d
    value = b"AC3Db\n"
    value = b"AC3Db\r\n"
    value = b"AC3Dc\n"
    value = b"AC3Dc\r\n"

    format = Ace
    value = b"**ACE**" offset = 7

    format = AdditiveManufacturingFormat
    value = b"\xEF\xBB\xBF<amf"
    value = b"<amf"

    format = AdvancedStreamRedirector
    value = b"\xEF\xBB\xBF<ASX"
    value = b"\xEF\xBB\xBF<Asx"
    value = b"\xEF\xBB\xBF<asx"
    value = b"<ASX"
    value = b"<Asx"
    value = b"<asx"

    format = AppleItunesAudio
    value = b"ftypM4A" offset = 4

    format = AppleItunesAudiobook
    value = b"ftypM4B" offset = 4

    format = AppleItunesProtectedAudio
    value = b"ftypM4P" offset = 4

    format = AppleItunesVideo
    value = b"ftypM4V" offset = 4

    format = ArcinfoInterchangeFile
    value = b"EXP  0 "
    value = b"EXP  1 "

    format = Blender
    value = b"BLENDER"

    format = Blitz3d
    value = b"BB3D", b"\x00\x00\x00" offset = 9

    format = CanonRaw3
    value = b"ftypcrx" offset = 4

    format = Cinema4d
    value = b"C4DC4D6" offset = 1

    format = CoreldrawDrawing
    value = b"RIFF", b"CDR" offset = 8, not b"X" offset = 11
    value = b"RIFF", b"cdr" offset = 8

    format = ExtensibleStylesheetLanguageTransformations
    value = b"\xEF\xBB\xBF<xsl"
    value = b"<xsl"

    format = FarandoleComposerModule
    value = b"\x46\x41\x52\xFE", b"\x0D\x0A\x1A" offset = 44

    format = FlashMp4Audio
    value = b"ftypF4A" offset = 4
    value = b"ftypf4a" offset = 4

    format = FlashMp4Audiobook
    value = b"ftypF4B" offset = 4
    value = b"ftypf4b" offset = 4

    format = FlashMp4ProtectedVideo
    value = b"ftypF4P" offset = 4
    value = b"ftypf4p" offset = 4

    format = FlashMp4Video
    value = b"ftypF4V" offset = 4
    value = b"ftypf4v" offset = 4

    format = Flatgeobuf
    value = b"\x66\x67\x62\x03\x66\x67\x62"

    format = GeographyMarkupLanguage
    value = b"\xEF\xBB\xBF<gml"
    value = b"<gml"

    format = GpsExchangeFormat
    value = b"\xEF\xBB\xBF<gpx"
    value = b"<gpx"

    format = KeyholeMarkupLanguage
    value = b"\xEF\xBB\xBF<kml"
    value = b"<kml"

    format = KodakPhotoCd
    value = b"PCD_OPA"
    value = b"PCD_IPI" offset = 2048

    format = LotusWordPro
    value = b"WordPro"

    format = MetaInformationEncapsulation
    value = b"\x7E\x10\x04", b"0MIE" offset = 4
    value = b"\x7E\x18\x04", b"0MIE" offset = 4

    format = Model3dAscii
    value = b"3dmodel"

    format = MpegDashMpd
    value = b"\xEF\xBB\xBF<MPD"
    value = b"<MPD"

    format = Pmtiles
    value = b"PMTiles"

    format = PolygonModelData
    value = b"\x50\x6D\x64\x00\x00\x80\x3F"

    format = ReallySimpleSyndication
    value = b"\xEF\xBB\xBF<rss"
    value = b"<rss"

    format = SonyMovie
    value = b"ftypmqt" offset = 4

    format = StereolithographyAscii
    value = b"solid\r\n"
    value = b"solid\n"
    value = b"solid "
    value = b"solid\t"

    format = ThirdGenerationPartnershipProject
    value = b"ftyp3ge" offset = 4
    value = b"ftyp3gf" offset = 4
    value = b"ftyp3gg" offset = 4
    value = b"ftyp3gh" offset = 4
    value = b"ftyp3gm" offset = 4
    value = b"ftyp3gp" offset = 4
    value = b"ftyp3gr" offset = 4
    value = b"ftyp3gs" offset = 4
    value = b"ftyp3gt" offset = 4

    format = TiledMapXml
    value = b"\xEF\xBB\xBF<map"
    value = b"<map"

    format = UnixArchiver
    value = b"!<arch>"
    value = b"!<thin>"

    format = WebArchive
    value = b"WARC/0."
    value = b"WARC/1."

    format = WebassemblyText
    value = b"(module"

    // 6 bytes
    format = ApacheArrowColumnar
    value = b"ARROW1"

    format = AppleQuicktime
    value = b"ftypqt" offset = 4
    value = b"\0", b"free" offset = 4
    value = b"mdat" offset = 4
    value = b"moov" offset = 4
    value = b"\0", b"pnot" offset = 4
    value = b"\0", b"skip" offset = 4
    value = b"\0", b"wide" offset = 4

    format = BasisUniversal
    value = b"\x73\x42\x13\x00\x4D\x00"

    format = BinaryCafeStream
    value = b"\x46\x53\x54\x4D\xFE\xFF"
    value = b"\x46\x53\x54\x4D\xFF\xFE"

    format = BinaryCtrStream
    value = b"\x43\x53\x54\x4D\xFF\xFE"

    format = BinaryRevolutionStream
    value = b"\x52\x53\x54\x4D\xFE\xFF"

    format = CanonRaw2
    value = b"\x49\x49\x2A\x00", b"CR" offset = 8
    value = b"\x4D\x4D\x00\x2A", b"CR" offset = 8

    format = ComputerGraphicsMetafile
    value = b"BEGMF "
    value = b"BegMF "
    value = b"begmf "

    format = CoreAudioFormat
    value = b"caff\0\x01"

    format = CorelPresentations
    value = b"\xFFWPC", b"\x0F\x0F" offset = 8
    value = b"\xFFWPC", b"\x0F\x10" offset = 8

    format = Cpio
    value = b"070701"
    value = b"070702"
    value = b"070707"
    value = b"\x71\xC7"
    value = b"\xC7\x71"

    format = DesignWebFormat
    value = b"(DWF V"

    format = DigitalVideo
    value = b"\x1F\x07\x00", b"\x3F\x07\x00" offset = 80

    format = GoogleDraco
    value = b"DRACO\x01"
    value = b"DRACO\x02"

    format = GraphicsInterchangeFormat
    value = b"GIF87a"
    value = b"GIF89a"

    format = ImmersiveAudioModelAndFormats
    value = b"\xF8\x06\x69\x61\x6D\x66"
    value = b"\xFC\x06\x69\x61\x6D\x66"

    format = MicrosoftExcelSpreadsheet
    value = b"\x09\x00\x04\x00", b"\x10\x00" offset = 6
    value = b"\x09\x02\x06\x00", b"\x10\x00" offset = 6
    value = b"\x09\x04\x06\x00", b"\x10\x00" offset = 6

    format = MicrosoftWrite
    value = b"\x31\xBE\x00\x00\x00\xAB"
    value = b"\x32\xBE\x00\x00\x00\xAB"

    format = Mtv
    value = b"AMV", b"MP3" offset = 43

    format = PropertyListBinary
    value = b"bplist"

    format = QuattroProSpreadsheet
    value = b"\x00\x00\x02\x00\x20\x51"
    value = b"\x00\x00\x02\x00\x21\x51"
    value = b"\x00\x00\x02\x00\x01\x10"
    value = b"\x00\x00\x02\x00\x02\x10"

    format = QuickdrawPicture
    value = b"\x00\x11\x02\xFF\x0C\x00" offset = 10
    value = b"\x00\x11\x02\xFF\x0C\x00" offset = 522
    value = b"\x11\x01\x01\x00\x0A" offset = 522

    format = RealTrackerModule
    value = b"RTMM ", b"\x1A" offset = 37

    format = RedcodeRaw
    value = b"\x00\x00", b"RED1" offset = 4
    value = b"\x00\x00", b"RED2" offset = 4

    format = SevenZip
    value = b"7z\xBC\xAF\x27\x1C"

    format = StarviewMetafile
    value = b"VCLMTF"

    format = ThreeDimensionalStudio
    value = b"MM", not b"\x00\x2A" offset = 2, b"\x02" offset = 6, b"\n" offset = 8, b"==" offset = 16
    value = b"MM", not b"\x00\x2A" offset = 2, b"==" offset = 6

    format = UniversalSceneDescriptionAscii
    value = b"#usda "

    format = WordperfectGraphics
    value = b"\xFFWPC", b"\x01\x16" offset = 8

    format = WordperfectMacro
    value = b"\xFFWPC", b"\x01\x01" offset = 8

    format = WordperfectPresentations
    value = b"\xFFWPC", b"\x0F\x0A" offset = 8

    format = Xz
    value = b"\xFD7zXZ\0"

    // 5 bytes
    format = AdaptiveMultiRate
    value = b"#!AMR"

    format = AdvancedModuleFormat
    value = b"\x41\x4D\x46\x01"
    value = b"\x41\x4D\x46\x08"
    value = b"\x41\x4D\x46\x09", b"\x00" offset = 35
    value = b"\x41\x4D\x46\x0A", b"\x00" offset = 35
    value = b"\x41\x4D\x46\x0B"
    value = b"\x41\x4D\x46\x0C"
    value = b"\x41\x4D\x46\x0D", b"\x00" offset = 35
    value = b"\x41\x4D\x46\x0E"

    format = Appleworks
    value = b"\x01", b"BOBO" offset = 4
    value = b"\x02", b"BOBO" offset = 4
    value = b"\x03", b"BOBO" offset = 4
    value = b"\x04", b"BOBO" offset = 4
    value = b"\x05", b"BOBO" offset = 4
    value = b"\x06", b"BOBO" offset = 4

    format = Bzip3
    value = b"BZ3v1"

    format = DalvikExecutable
    value = b"dex\n", b"\0" offset = 7

    format = DigiboosterProModule
    value = b"\x44\x42\x4D\x30\x02"
    value = b"\x44\x42\x4D\x30\x03"

    format = DigitrakkerModule
    value = b"\x44\x4D\x44\x4C\x00"
    value = b"\x44\x4D\x44\x4C\x10"
    value = b"\x44\x4D\x44\x4C\x11"

    format = DtsCoherentAcoustics
    value = b"\x7F\xFE\x80\x01"
    value = b"\xFE\x7F\x01\x80"
    value = b"\x1F\xFF\xE8\x00\x07"
    value = b"\xFF\x1F\x00\xE8"

    format = EmbeddedOpentype
    value = b"\x00\x00\x01" offset = 8, b"LP" offset = 34
    value = b"\x01\x00\x02" offset = 8, b"LP" offset = 34
    value = b"\x02\x00\x02" offset = 8, b"LP" offset = 34

    format = FigletFont
    value = b"flf2a"

    format = GlTransmissionFormatBinary
    value = b"glTF", b"\x00" offset = 5

    format = Grib
    value = b"GRIB", b"\x01" offset = 7
    value = b"GRIB", b"\x02" offset = 7

    format = Iso9660
    value = b"CD001" offset = 32769
    value = b"CD001" offset = 34817
    value = b"CD001" offset = 36865

    format = Larc
    value = b"-lz2-" offset = 2
    value = b"-lz3-" offset = 2
    value = b"-lz4-" offset = 2
    value = b"-lz5-" offset = 2
    value = b"-lz7-" offset = 2
    value = b"-lz8-" offset = 2
    value = b"-lzs-" offset = 2

    format = LempelZivMarkovChainAlgorithm
    value = b"\x5D\x00\x00", b"\x00\x00" offset = 12
    value = b"\x5D\x00\x00", b"\xFF\x00" offset = 12

    format = Lha
    value = b"-lh0-" offset = 2
    value = b"-lh1-" offset = 2
    value = b"-lh2-" offset = 2
    value = b"-lh3-" offset = 2
    value = b"-lh4-" offset = 2
    value = b"-lh5-" offset = 2
    value = b"-lh6-" offset = 2
    value = b"-lh7-" offset = 2
    value = b"-lh8-" offset = 2
    value = b"-lhd-" offset = 2

    format = MachO
    value = b"\xCA\xFE\xBA\xBE", b"\x01" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x02" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x03" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x04" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x05" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x06" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x07" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x08" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x09" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x0A" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x0B" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x0C" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x0D" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x0E" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x0F" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x10" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x11" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\x12" offset = 7
    value = b"\xCA\xFE\xBA\xBE", b"\xFF" offset = 7
    value = b"\xCA\xFE\xBA\xBF"
    value = b"\xCE\xFA\xED\xFE"
    value = b"\xCF\xFA\xED\xFE"
    value = b"\xFE\xED\xFA\xCE"
    value = b"\xFE\xED\xFA\xCF"

    format = MonkeysAudio
    value = b"MAC ", b"\x00" offset = 11
    value = b"MACF", b"\x00" offset = 11

    format = NationalImageryTransmissionFormat
    value = b"NITF0"
    value = b"NSIF0"

    format = NintendoSwitchRom
    value = b"HEAD" offset = 256, b"\xE0" offset = 269
    value = b"HEAD" offset = 256, b"\xE1" offset = 269
    value = b"HEAD" offset = 256, b"\xE2" offset = 269
    value = b"HEAD" offset = 256, b"\xF0" offset = 269
    value = b"HEAD" offset = 256, b"\xF8" offset = 269
    value = b"HEAD" offset = 256, b"\xFA" offset = 269

    format = OctamedModule
    value = b"MED\x02"
    value = b"MED\x03"
    value = b"MED\x04"
    value = b"MMD0\0"
    value = b"MMD1\0"
    value = b"MMD2\0"
    value = b"MMD3\0"

    format = OpenmgAudio
    value = b"EA3\x01\0"
    value = b"ea3\x03"

    format = Opentype
    value = b"OTTO\0"

    format = PlaystationVag
    value = b"VAGp\0"

    format = Pmarc
    value = b"-pc1-" offset = 2
    value = b"-pm0-" offset = 2
    value = b"-pm1-" offset = 2
    value = b"-pm2-" offset = 2
    value = b"-pms-" offset = 2

    format = PolyTrackerModule
    value = b"\x1A" offset = 28, b"PTMF" offset = 44

    format = PortableDocumentFormat
    value = b"%PDF-"

    format = ProgressiveGraphicsFile
    value = b"\x50\x47\x46\x06"
    value = b"\x50\x47\x46\x0E"
    value = b"\x50\x47\x46\x16"
    value = b"\x50\x47\x46\x1E"
    value = b"\x50\x47\x46\x36", b"\x00" offset = 7
    value = b"\x50\x47\x46\x3E", b"\x00" offset = 7
    value = b"\x50\x47\x46\x76", b"\x00" offset = 7
    value = b"\x50\x47\x46\x7E", b"\x00" offset = 7

    format = RichTextFormat
    value = b"{\\rtf"

    format = SiliconGraphicsMovie
    value = b"MOVI\x00"

    format = Squashfs
    value = b"hsqs"
    value = b"sqsh", b"\x00" offset = 28

    format = Truetype
    value = b"\x00\x01\x00\x00\x00"
    value = b"true\x00"

    format = TruetypeCollection
    value = b"ttcf\x00"

    format = WindowsCursor
    value = b"\x00\x00\x02\x00", not b"\x00" offset = 4, b"\x00" offset = 5

    format = WindowsIcon
    value = b"\x00\x00\x01\x00", not b"\x00" offset = 4, b"\x00" offset = 5

    // 4 bytes
    format = AdaptableScalableTextureCompression
    value = b"\x13\xAB\xA1\x5C"

    format = AdobePhotoshopDocument
    value = b"8BPS"

    format = Alz
    value = b"ALZ\x01"

    format = AmigaDiskFile
    value = b"DOS\0"
    value = b"DOS\x01"
    value = b"DOS\x02"
    value = b"DOS\x03"
    value = b"DOS\x04"
    value = b"DOS\x05"
    value = b"DOS\x06"
    value = b"DOS\x07"

    format = AndroidBinaryXml
    value = b"\x03\x00\x08\x00"

    format = AndroidResourceStorageContainer
    value = b"\x02\x00\x0C\x00"

    format = ApacheAvro
    value = b"Obj\x01"

    format = ApacheParquet
    value = b"PAR1"

    format = AppleIconImage
    value = b"icns"

    format = Au
    value = b".snd"

    format = AudibleAudio
    value = b"\x57\x90\x75\x36" offset = 4

    format = AudioVisualResearch
    value = b"2BIT"

    format = AutocadDrawing
    value = b"AC1."
    value = b"AC10"
    value = b"AC2."
    value = b"MC0."

    format = BetterPortableGraphics
    value = b"BPG\xFB"

    format = BinkVideo
    value = b"BIKb"
    value = b"BIKd"
    value = b"BIKf"
    value = b"BIKg"
    value = b"BIKh"
    value = b"BIKi"
    value = b"BIKk"

    format = BinkVideo2
    value = b"KB2a"
    value = b"KB2d"
    value = b"KB2f"
    value = b"KB2g"
    value = b"KB2h"
    value = b"KB2i"
    value = b"KB2j"
    value = b"KB2k"
    value = b"KB2m"
    value = b"KB2n"

    format = BmfontBinary
    value = b"BMF\x03"

    format = Cabinet
    value = b"ISc("
    value = b"MSCF"

    format = Cineon
    value = b"\x80\x2A\x5F\xD7"
    value = b"\xD7\x5F\x2A\x80"

    format = Dcx
    value = b"\xB1\x68\xDE\x3A"

    format = DigitalImagingAndCommunicationsInMedicine
    value = b"DICM" offset = 128

    format = DigitalPictureExchange
    value = b"SDPX"
    value = b"XPDS"

    format = DigitalSpeechStandard
    value = b"\x02dss"
    value = b"\x03dss"
    value = b"\x06dss"

    format = DigitalSpeechStandardPro
    value = b"\x01ds2"
    value = b"\x03ds2"
    value = b"\x03enc"
    value = b"\x07ds2"
    value = b"\x11ds2"

    format = Duckdb
    value = b"DUCK" offset = 8

    format = ExecutableAndLinkableFormat
    value = b"\x7FELF"

    format = ExtensibleArchive
    value = b"xar!"

    format = ExtensibleBinaryMetaLanguage
    value = b"\x1A\x45\xDF\xA3"

    format = FlashVideo
    value = b"FLV\x01"

    format = FlexibleAndInteroperableDataTransfer
    value = b".FIT" offset = 8

    format = FreeLosslessAudioCodec
    value = b"fLaC"

    format = FreeLosslessImageFormat
    value = b"FLIF"

    format = GettextMachineObject
    value = b"\x95\x04\x12\xDE"
    value = b"\xDE\x12\x04\x95"

    format = GoogleChromeExtension
    value = b"Cr24"

    format = HierarchicalDataFormat4
    value = b"\x0E\x03\x13\x01"

    format = IccProfile
    value = b"acsp" offset = 36

    format = Id3v2
    value = b"ID3\x02"
    value = b"ID3\x03"
    value = b"ID3\x04"

    format = ImagoOrpheusModule
    value = b"IM10" offset = 60

    format = ImpulseTrackerModule
    value = b"IMPM"

    format = JavaClass
    value = b"\xCA\xFE\xBA\xBE"

    format = JavaKeystore
    value = b"\xCE\xCE\xCE\xCE"
    value = b"\xFE\xED\xFE\xED"

    format = Jpeg2000Codestream
    value = b"\xFF\x4F\xFF\x51"

    format = JpegLs
    value = b"\xFF\xD8\xFF\xF7"

    format = JpegXsCodestream
    value = b"\xFF\x10\xFF\x50"

    format = LempelZivFiniteStateEntropy
    value = b"bvx-"
    value = b"bvx1"
    value = b"bvx2"
    value = b"bvxn"

    format = LlvmBitcode
    value = b"BC\xC0\xDE"
    value = b"\xDE\xC0\x17\x0B"

    format = LongRangeZip
    value = b"LRZI"

    format = LuaBytecode
    value = b"\x1BLua"

    format = Lz4
    value = b"\x02\x21\x4C\x18"
    value = b"\x04\x22\x4D\x18"

    format = Lzip
    value = b"LZIP"

    format = Magicavoxel
    value = b"VOX "

    format = MicrosoftCompiledHtmlHelp
    value = b"ITSF"

    format = MicrosoftDirectdrawSurface
    value = b"DDS "

    format = MicrosoftWordDocument
    value = b"\x9B\xA5\x21\x00"
    value = b"\xDB\xA5\x2D\x00"

    format = MicrosoftWorksWordProcessor
    value = b"\x01\xFE", b"\x01\x00" offset = 112

    format = MicrostationDesign
    value = b"\x08\x09\xFE\x02"
    value = b"\xC8\x09\xFE\x02"

    format = MinoltaRaw
    value = b"\0MRM"

    format = Model3dBinary
    value = b"3DMO"

    format = MozillaArchive
    value = b"MAR1"

    format = Mpeg12Video
    value = b"\x00\x00\x01\xB3"
    value = b"\x00\x00\x01\xBA"

    format = MultitrackerModule
    value = b"\x4D\x54\x4D\x10"

    format = Musepack
    value = b"MPCK"
    value = b"MP+"

    format = MusicalInstrumentDigitalInterface
    value = b"MThd"

    format = NetworkCommonDataForm
    value = b"CDF\x01"
    value = b"CDF\x02"
    value = b"CDF\x05"

    format = Nintendo64Rom
    value = b"\x12\x40\x80\x37"
    value = b"\x37\x80\x40\x12"
    value = b"\x40\x12\x37\x80"
    value = b"\x80\x37\x12\x40"

    format = NintendoEntertainmentSystemRom
    value = b"NES\x1A"

    format = NintendoRelocatableObject
    value = b"NRO0" offset = 16

    format = NintendoSwitchExecutable
    value = b"NSO0"

    format = NintendoSwitchPackage
    value = b"PFS0"

    format = NullsoftVideo
    value = b"NSVf"
    value = b"NSVs"

    format = OggMultiplexedMedia
    value = b"OggS"

    format = OlympusRawFormat
    value = b"\x49\x49\x52\x4F"
    value = b"\x49\x49\x52\x53"
    value = b"\x4D\x4D\x4F\x52"

    format = Openexr
    value = b"\x76\x2F\x31\x01"

    format = OptimizedDalvikExecutable
    value = b"dey\n"

    format = PcapDump
    value = b"\x4D\x3C\xB2\xA1"
    value = b"\xA1\xB2\x3C\x4D"
    value = b"\xA1\xB2\xC3\xD4"
    value = b"\xD4\xC3\xB2\xA1"

    format = PersonalStorageTable
    value = b"!BDN"

    format = PictureExchange
    value = b"\x0A\x00\x00", b"\x00" offset = 64
    value = b"\x0A\x00\x01", b"\x00" offset = 64
    value = b"\x0A\x02\x00", b"\x00" offset = 64
    value = b"\x0A\x02\x01", b"\x00" offset = 64
    value = b"\x0A\x03\x00", b"\x00" offset = 64
    value = b"\x0A\x03\x01", b"\x00" offset = 64
    value = b"\x0A\x04\x00", b"\x00" offset = 64
    value = b"\x0A\x04\x01", b"\x00" offset = 64
    value = b"\x0A\x05\x00", b"\x00" offset = 64
    value = b"\x0A\x05\x01", b"\x00" offset = 64

    format = PortableCompiledFormat
    value = b"\x01\x66\x63\x70"

    format = QemuCopyOnWrite
    value = b"QFI\xFB"

    format = QuiteOkAudio
    value = b"qoaf"

    format = QuiteOkImage
    value = b"qoif"

    format = Realaudio
    value = b".ra\xFD"

    format = RedHatPackageManager
    value = b"\xED\xAB\xEE\xDB"

    format = Rzip
    value = b"RZIP"

    format = ScreamTracker3Module
    value = b"SCRM" offset = 44

    format = Shapefile
    value = b"\0\0'\n"

    format = SigmaRaw
    value = b"FOVb"

    format = SmackerVideo
    value = b"SMK2"
    value = b"SMK4"

    format = SonyDsdStreamFile
    value = b"DSD "

    format = SpssDataFile
    value = b"$FL2"
    value = b"$FL3"

    format = SunRaster
    value = b"\x59\xA6\x6A\x95"

    format = TagImageFileFormat
    value = b"\x49\x49\x2A\x00"
    value = b"\x49\x49\x2B\x00"
    value = b"\x4D\x4D\x00\x2A"
    value = b"\x4D\x4D\x00\x2B"

    format = Tasty
    value = b"\x5C\xA1\xAB\x1F"

    format = TransportNeutralEncapsulationFormat
    value = b"\x78\x9F\x3E\x22"

    format = TrueAudio
    value = b"TTA1"

    format = UltimateSoundtrackerModule
    value = b"16CH" offset = 1080
    value = b"16CN" offset = 1080
    value = b"32CH" offset = 1080
    value = b"32CN" offset = 1080
    value = b"4CHN" offset = 1080
    value = b"6CHN" offset = 1080
    value = b"8CHN" offset = 1080
    value = b"CD81" offset = 1080
    value = b"FLT4" offset = 1080
    value = b"FLT8" offset = 1080
    value = b"M!K!" offset = 1080
    value = b"M.K." offset = 1080
    value = b"OKTA" offset = 1080
    value = b"CD61" offset = 1080

    format = Universal3d
    value = b"U3D\0"

    format = VirtualboxVirtualDiskImage
    value = b"\x7F\x10\xDA\xBE" offset = 64

    format = Wavpack
    value = b"wvpk"

    format = WebOpenFontFormat
    value = b"wOFF"

    format = WebOpenFontFormat2
    value = b"wOF2"

    format = WebassemblyBinary
    value = b"\0asm"

    format = WindowsMetafile
    value = b"\x01\x00\x09\x00"
    value = b"\x02\x00\x09\x00"
    value = b"\xD7\xCD\xC6\x9A"

    format = WordperfectDocument
    value = b"\xFFWPC"

    format = Xbox360Executable
    value = b"XEX1"
    value = b"XEX2"

    format = XboxExecutable
    value = b"XBEH"

    format = Zip
    value = b"PK\x03\x04"
    value = b"PK\x05\x06"
    value = b"PK\x07\x08"
    value = b"PK\x30\x30"

    format = Zoo
    value = b"\xDC\xA7\xC4\xFD" offset = 20

    format = Zpaq
    value = b"7kSt"
    value = b"zPQ"

    format = Zstandard
    value = b"\x28\xB5\x2F\xFD"

    // 3 bytes
    format = ArchivedByRobertJung
    value = b"\x60\xEA", b"\x02" offset = 10

    format = BdavMpeg2TransportStream
    value = b"\x47" offset = 4, b"\x47" offset = 196, b"\x47" offset = 388

    format = Bzip
    value = b"BZ0"

    format = Commodore64Program
    value = b"\x01\x08", b"\x9E" offset = 6

    format = JointPhotographicExpertsGroup
    value = b"\xFF\xD8\xFF"

    format = JpegExtendedRange
    value = b"\x49\x49\xBC"

    format = Mpeg2TransportStream
    value = b"\x47", b"\x47" offset = 188, b"\x47" offset = 376
    value = b"\x47", b"\x47" offset = 204, b"\x47" offset = 408

    format = PortableArbitraryMap
    value = b"P7\n"
    value = b"P7\r"
    value = b"P7\t"

    format = PortableBitmap
    value = b"P1 "
    value = b"P1\n"
    value = b"P1\r"
    value = b"P1\t"
    value = b"P4 "
    value = b"P4\n"
    value = b"P4\r"
    value = b"P4\t"

    format = PortableFloatmap
    value = b"PF "
    value = b"PF\n"
    value = b"PF\r"
    value = b"PF\t"
    value = b"Pf "
    value = b"Pf\n"
    value = b"Pf\r"
    value = b"Pf\t"

    format = PortableGraymap
    value = b"P2 "
    value = b"P2\n"
    value = b"P2\r"
    value = b"P2\t"
    value = b"P5 "
    value = b"P5\n"
    value = b"P5\r"
    value = b"P5\t"

    format = PortablePixmap
    value = b"P3 "
    value = b"P3\n"
    value = b"P3\r"
    value = b"P3\t"
    value = b"P6 "
    value = b"P6\n"
    value = b"P6\r"
    value = b"P6\t"

    format = Postscript
    value = b"\x04%!"
    value = b"%!"

    format = ScreamTracker2Module
    value = b"\x1A\x02\x02" offset = 28

    format = Seqbox
    value = b"SBx"

    format = SmallWebFormat
    value = b"CWS"
    value = b"FWS"
    value = b"ZWS"

    // 2 bytes
    format = AdvancedAudioCoding
    value = b"\xFF\xF0"
    value = b"\xFF\xF1"
    value = b"\xFF\xF8"
    value = b"\xFF\xF9"

    format = AudioCodec3
    value = b"\x0B\x77"

    format = AutodeskAnimator
    value = b"\x11\xAF" offset = 4

    format = AutodeskAnimatorPro
    value = b"\x12\xAF" offset = 4

    format = CommonObjectFileFormat
    value = b"\x00\x02"
    value = b"\x4C\x01"
    value = b"\x64\x86"
    value = b"\x64\xAA"

    format = Gzip
    value = b"\x1F\x8B"

    format = Mpeg12AudioLayer2
    value = b"\xFF\xF4"
    value = b"\xFF\xF5"
    value = b"\xFF\xFC"
    value = b"\xFF\xFD"

    format = Mpeg12AudioLayer3
    value = b"\xFF\xE2"
    value = b"\xFF\xE3"
    value = b"\xFF\xF2"
    value = b"\xFF\xF3"
    value = b"\xFF\xFA"
    value = b"\xFF\xFB"

    format = MsDosExecutable
    value = b"MZ"
    value = b"ZM"

    format = SiliconGraphicsImage
    value = b"\x01\xDA"

    format = UnixCompress
    value = b"\x1F\x9D"
    value = b"\x1F\xA0"
}
