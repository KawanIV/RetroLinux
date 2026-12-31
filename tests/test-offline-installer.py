#!/usr/bin/env python3
"""Exercise real APT resolution against synthetic dpkg status and .debs.

No package is installed, no disk is mounted, no network is needed.
"""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "config/includes.chroot/usr/local/libexec"
HELPER = LIB / "retrolinux-grub-offline"
BUNDLE = Path("usr/share/retrolinux-installer/grub")

class OfflineInstaller(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.status = self.root / "var/lib/dpkg/status"
        self.status.parent.mkdir(parents=True)
        self.status.write_text("Package: rl-fixture-installed\nStatus: install ok installed\nArchitecture: all\nVersion: 1\nMaintainer: Test\nDescription: Test\n\n")
        self.env = dict(os.environ, LC_ALL="C", PATH="/usr/bin:/bin")
        for mode, pkg in (("bios", "grub-pc"), ("uefi", "grub-efi-amd64")):
            self.deb(mode, pkg, "rl-fixture-grub-support (= 1)")
            self.deb(mode, "rl-fixture-grub-support")
            self.checksum(mode)

    def directory(self, mode):
        return self.root / BUNDLE / mode

    def deb(self, mode, package, depends=None):
        with tempfile.TemporaryDirectory() as work:
            control = Path(work) / "DEBIAN/control"
            control.parent.mkdir()
            control.write_text(f"Package: {package}\nVersion: 1\nArchitecture: all\nMaintainer: Test\nDescription: Synthetic package\n" +
                               (f"Depends: {depends}\n" if depends else ""))
            dest = self.directory(mode)
            dest.mkdir(parents=True, exist_ok=True)
            subprocess.run(["dpkg-deb", "--root-owner-group", "-b", work, str(dest / (package + ".deb"))],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=self.env)

    def checksum(self, mode):
        d = self.directory(mode)
        (d / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  ./{p.name}\n" for p in sorted(d.glob("*.deb"))))

    def check_mode(self, mode):
        return subprocess.run(["bash", str(HELPER), "check", mode, str(self.root)],
                              env=self.env, capture_output=True, text=True, timeout=40)

    def test_real_apt_both_modes(self):
        for mode, pkg in (("bios", "grub-pc"), ("uefi", "grub-efi-amd64")):
            with self.subTest(mode=mode):
                result = self.check_mode(mode)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("Inst " + pkg, result.stdout)
                self.assertIn("Inst rl-fixture-grub-support", result.stdout)
                other = "grub-efi-amd64" if mode == "bios" else "grub-pc"
                self.assertNotIn("Inst " + other, result.stdout)

    def test_missing_flavor_even_with_valid_checksums(self):
        (self.directory("bios") / "grub-pc.deb").unlink()
        self.checksum("bios")
        result = self.check_mode("bios")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("grub-pc ausente", result.stderr)

    def test_corrupt_and_unlisted_archives(self):
        with (self.directory("uefi") / "grub-efi-amd64.deb").open("ab") as f:
            f.write(b"damaged")
        self.assertNotEqual(self.check_mode("uefi").returncode, 0)
        shutil.copy(self.directory("bios") / "grub-pc.deb", self.directory("bios") / "extra.deb")
        self.assertNotEqual(self.check_mode("bios").returncode, 0)

    def test_missing_dependency_even_with_valid_checksums(self):
        (self.directory("uefi") / "rl-fixture-grub-support.deb").unlink()
        self.checksum("uefi")
        result = self.check_mode("uefi")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("rl-fixture-grub-support", result.stdout + result.stderr)

    def test_invalid_mode(self):
        self.assertNotEqual(self.check_mode("unexpected").returncode, 0)

    def test_no_online_refresh_and_preflight_before_launch(self):
        refresh = (LIB / "retrolinux-apt-refresh").read_text()
        self.assertNotIn("apt-get update", refresh)
        launch = (LIB / "retrolinux-install-root").read_text()
        self.assertLess(launch.index('retrolinux-grub-offline check "$firmware"'), launch.index("/usr/bin/calamares"))
        job = (LIB / "retrolinux-bootloader-config").read_text()
        self.assertIn('retrolinux-grub-offline install "$firmware"', job)
        self.assertNotIn("apt-get", job)
        self.assertIn('chroot "$target" /usr/sbin/update-grub', job)
        hook = (ROOT / "config/hooks/live/0910-retrolinux-installer.hook.chroot").read_text()
        self.assertIn("retrolinux-grub-offline prepare", hook)

if __name__ == "__main__":
    unittest.main(verbosity=2)
