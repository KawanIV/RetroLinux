from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config/includes.chroot"
PACKAGES = set((ROOT / "config/package-lists/retrolinux.list.chroot").read_text().splitlines())

class R07(unittest.TestCase):
    def test_dependencies(self):
        self.assertTrue({"squashfs-tools", "rsync", "btrfs-progs", "e2fsprogs",
                         "unrar", "7zip", "7zip-rar", "bluez", "blueman",
                         "intel-microcode", "amd64-microcode", "initramfs-tools",
                         "pciutils", "usbutils", "mesa-utils"} <= PACKAGES)

    def test_archive_associations(self):
        mime = (CONFIG / "etc/xdg/mimeapps.list").read_text()
        for type_ in ("application/zip", "application/vnd.rar", "application/x-rar-compressed",
                      "application/x-7z-compressed"):
            self.assertEqual(mime.count(type_ + "=xarchiver.desktop;"), 2)
        app = (CONFIG / "usr/local/bin/retrolinux-app").read_text()
        self.assertIn('"rar", "RAR", "7z", "7Z"', app)
        self.assertIn('actions["archives"]=open_archive', app)
        self.assertIn('subprocess.Popen(["xarchiver",filename]',app)

    def test_preflight_and_diagnostics(self):
        install = (CONFIG / "usr/local/bin/retrolinux-install").read_text()
        self.assertLess(install.index("unsquashfs -s"), install.index("pkexec /usr"))
        hardware = (CONFIG / "usr/local/bin/retrolinux-hardware").read_text()
        for cmd in ('("lspci", "-nnk")', '("lsusb", "-t")', '("glxinfo", "-B")', '("lsmod",)', '("rfkill", "list")'):
            self.assertIn(cmd, hardware)
        self.assertNotIn("sudo", hardware)
        settings = (CONFIG / "usr/local/bin/retrolinux-settings").read_text()
        self.assertIn('"Bluetooth") blueman-manager', settings)
        self.assertIn('"Hardware e drivers") retrolinux-hardware', settings)

if __name__ == "__main__":
    unittest.main()
