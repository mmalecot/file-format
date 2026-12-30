# Fixtures

Complete and minimal files, made by the [generator](../scripts/generator) from the specifications of
their formats. Nothing in them is copied from existing files.

910 of the 934 fixtures are opened by a program that is independent of this crate.

## Unconfirmed

These fixtures follow the public documentation of their formats, but no free program confirms it.

- `image/jpeg_xs.jxs`: the only free reader of its boxes, oxideav-jpegxs, looks for the header under a type that the first edition of the standard misprints; it accepts all the rest
- `image/openoffice_org_xml_drawing_template.std`: LibreOffice refuses the media type of a template, OpenOffice.org 1 wrote another
- `other/wordperfect_macro.wpm`: its only free reader, Old File Viewer, is a web page, where it did open
- `presentation/corel_presentations.shw`: its layout is private, and no free program reads this version
- `presentation/corel_presentations7.shw`: its layout is private, and no free program reads this version
- `presentation/openoffice_org_xml_presentation_template.sti`: LibreOffice refuses the media type of a template, OpenOffice.org 1 wrote another

## Incomplete

The formats of these fixtures are closed, or need a protected content. This is what they lack:

- `audio/apple_itunes_protected_audio.m4p`: the keys of FairPlay, which only Apple can make
- `executable/xbox360_executable.xex`: the signature of Microsoft
- `executable/xbox_executable.xbe`: the signature of Microsoft
- `image/multi_resolution_seamless_image_database.sid`: the coefficients of its wavelet, whose coding LizardTech keeps secret
- `image/sketch.sketch`: most properties of its objects, whose classes are private to Sketch
- `model/autodesk_alias_1.wire`: the scene, since Autodesk does not document the packets that describe it
- `model/autodesk_alias_2.wire`: everything after the header, since Autodesk does not document this format
- `model/autodesk_inventor_assembly.iam`: the components, since Autodesk does not document the segments of its database
- `model/autodesk_inventor_drawing.idw`: the sheets, since Autodesk does not document the segments of its database
- `model/autodesk_inventor_presentation.ipn`: the views, since Autodesk does not document the segments of its database
- `model/spaceclaim_document.scdoc`: the settings and the signature of the design, which Ansys does not document
- `package/nintendo_submission_package.nsp`: the archives of the game, which Nintendo encrypts and signs
- `rom/nintendo64_rom_1.z64`: the boot code of Nintendo, whose checksum the console verifies
- `rom/nintendo64_rom_2.v64`: the boot code of Nintendo, whose checksum the console verifies
- `rom/nintendo64_rom_3.n64`: the boot code of Nintendo, whose checksum the console verifies
- `rom/nintendo_switch_rom.xci`: the signature, the certificate and the encrypted fields that Nintendo makes
- `video/flash_mp4_protected_video.f4p`: the key, which an Adobe Access server must give
- `video/redcode_raw_2.r3d`: the frames, whose compression is closed
