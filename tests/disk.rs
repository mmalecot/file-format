use file_format::FileFormat;

#[test]
fn test_amiga_disk_file() {
    let fmt = FileFormat::from_file("fixtures/disk/sample.adf").unwrap();
    assert_eq!(fmt, FileFormat::AmigaDiskFile);
}

#[cfg(feature = "reader-dmg")]
#[test]
fn test_apple_disk_image_1() {
    let fmt = FileFormat::from_file("fixtures/disk/sample1.dmg").unwrap();
    assert_eq!(fmt, FileFormat::AppleDiskImage);
}

#[cfg(feature = "reader-dmg")]
#[test]
fn test_apple_disk_image_2() {
    let fmt = FileFormat::from_file("fixtures/disk/sample2.dmg").unwrap();
    assert_eq!(fmt, FileFormat::AppleDiskImage);
}

#[test]
fn test_apple_disk_image_other_zlib_data() {
    // A Git object, which starts like many disk images
    let data =
        b"\x78\x01\x4B\xCA\xC9\x4F\x52\x30\x63\xF0\x48\xCD\xC9\xC9\xE7\x02\x00\x1D\x05\x03\xF4";
    assert_eq!(
        FileFormat::from_bytes(data),
        FileFormat::ArbitraryBinaryData
    );
}

#[test]
fn test_iso9660() {
    let fmt = FileFormat::from_file("fixtures/disk/sample.iso").unwrap();
    assert_eq!(fmt, FileFormat::Iso9660);
}

#[test]
fn test_microsoft_virtual_hard_disk() {
    let fmt = FileFormat::from_file("fixtures/disk/sample.vhd").unwrap();
    assert_eq!(fmt, FileFormat::MicrosoftVirtualHardDisk);
}

#[test]
fn test_microsoft_virtual_hard_disk2() {
    let fmt = FileFormat::from_file("fixtures/disk/sample.vhdx").unwrap();
    assert_eq!(fmt, FileFormat::MicrosoftVirtualHardDisk2);
}

#[test]
fn test_qemu_copy_on_write() {
    let fmt = FileFormat::from_file("fixtures/disk/sample.qcow").unwrap();
    assert_eq!(fmt, FileFormat::QemuCopyOnWrite);
}

#[test]
fn test_virtual_machine_disk_1() {
    let fmt = FileFormat::from_file("fixtures/disk/sample1.vmdk").unwrap();
    assert_eq!(fmt, FileFormat::VirtualMachineDisk);
}

#[test]
fn test_virtual_machine_disk_2() {
    let fmt = FileFormat::from_file("fixtures/disk/sample2.vmdk").unwrap();
    assert_eq!(fmt, FileFormat::VirtualMachineDisk);
}

#[test]
fn test_virtualbox_virtual_disk_image() {
    let fmt = FileFormat::from_file("fixtures/disk/sample.vdi").unwrap();
    assert_eq!(fmt, FileFormat::VirtualboxVirtualDiskImage);
}
