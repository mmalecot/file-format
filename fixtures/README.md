# Fixtures

Complete and minimal files, made by the [generator](../scripts/generator) from the specifications of
their formats. Nothing in them is copied from existing files.

563 of the 584 fixtures are opened by a program that is independent of this crate.

## Unconfirmed

These fixtures follow the public documentation of their formats, but no free program confirms it.

- `image/sample.std`: LibreOffice refuses the media type of a template, OpenOffice.org 1 wrote another
- `other/sample.wpm`: its only free reader, Old File Viewer, is a web page, where it did open
- `presentation/sample.sti`: LibreOffice refuses the media type of a template, OpenOffice.org 1 wrote another
- `presentation/sample1.shw`: its layout is private, and no free program reads this version
- `presentation/sample2.shw`: its layout is private, and no free program reads this version

## Incomplete

The formats of these fixtures are closed, or need a protected content. This is what they lack:

- `audio/sample.m4p`: the keys of FairPlay, which only Apple can make
- `executable/sample.xbe`: the signature of Microsoft
- `executable/sample.xex`: the signature of Microsoft
- `image/sample1.sketch`: most properties of its objects, whose classes are private to Sketch
- `model/sample.iam`: the components, since Autodesk does not document the segments of its database
- `model/sample.idw`: the sheets, since Autodesk does not document the segments of its database
- `model/sample.ipn`: the views, since Autodesk does not document the segments of its database
- `model/sample.scdoc`: the settings and the signature of the design, which Ansys does not document
- `model/sample1.wire`: the scene, since Autodesk does not document the packets that describe it
- `model/sample2.wire`: everything after the header, since Autodesk does not document this format
- `package/sample.nsp`: the archives of the game, which Nintendo encrypts and signs
- `rom/sample.n64`: the boot code of Nintendo, whose checksum the console verifies
- `rom/sample.v64`: the boot code of Nintendo, whose checksum the console verifies
- `rom/sample.xci`: the signature, the certificate and the encrypted fields that Nintendo makes
- `rom/sample.z64`: the boot code of Nintendo, whose checksum the console verifies
- `video/sample.f4p`: the key, which an Adobe Access server must give
