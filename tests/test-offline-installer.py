#!/usr/bin/env python3
"""Exercise real APT resolution and dpkg installation in disposable roots.

Synthetic packages only; no real system packages are changed, no disk is
mounted and no network is needed. The real installer arguments are reused.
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
        self.env = dict(os.environ, LC_ALL="C", PATH="/usr/sbin:/usr/bin:/sbin:/bin")
        for mode, pkg in (("bios", "grub-pc"), ("uefi", "grub-efi-amd64")):
            self.deb(mode, pkg, "rl-fixture-grub-support (= 1)")
            self.deb(mode, "rl-fixture-grub-support")
            self.checksum(mode)

    def directory(self, mode):
        return self.root / BUNDLE / mode

    def deb(self, mode, package, depends=None, version="1", filename=None, extra=""):
        with tempfile.TemporaryDirectory() as work:
            control = Path(work) / "DEBIAN/control"
            control.parent.mkdir()
            control.write_text(f"Package: {package}\nVersion: {version}\nArchitecture: all\nMaintainer: Test\nDescription: Synthetic package\n" +
                               (f"Depends: {depends}\n" if depends else "") + extra)
            payload = Path(work) / "usr/share/retrolinux-offline-test" / package
            payload.parent.mkdir(parents=True)
            payload.write_text("synthetic test payload\n")
            dest = self.directory(mode)
            dest.mkdir(parents=True, exist_ok=True)
            subprocess.run(["dpkg-deb", "-b", work, str(dest / (filename or (package + ".deb")))],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=self.env)

    def checksum(self, mode):
        d = self.directory(mode)
        (d / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  ./{p.name}\n" for p in sorted(d.glob("*.deb"))))

    def check_mode(self, mode, env=None):
        return subprocess.run(["bash", str(HELPER), "check", mode, str(self.root)],
                              env=env or self.env, capture_output=True, text=True, timeout=40)

    def actual_install(self, mode, pkg):
        # Exercise the same APT argument construction used by the installer.
        # An adapter turns the simulation command into a *real* dpkg
        # transaction isolated by --root, --log and an empty APT config.
        # This catches the R13.2 --no-download bug that -s could not see.
        self.deb(mode, "rl-fixture-grub-support", "ucf (= 3.0052)")
        self.deb(mode, "ucf", version="3.0052", filename="ucf_3.0052_all.deb")
        self.checksum(mode)
        for d in ("info", "updates", "triggers", "parts"):
            (self.status.parent / d).mkdir(exist_ok=True)
        isolated = self.root / "apt-fixture"
        for d in ("conf.d", "sources.d", "lists/partial", "archives/partial", "log", "bin"):
            (isolated / d).mkdir(parents=True, exist_ok=True)
        for f in ("conf.empty", "sources.list", "extended_states"):
            (isolated / f).touch()
        config = isolated / "apt.conf"
        config.write_text(f"""
Dir::Etc::parts "{isolated}/conf.d";
Dir::Etc::main "{isolated}/conf.empty";
Dir::Etc::sourcelist "{isolated}/sources.list";
Dir::Etc::sourceparts "{isolated}/sources.d";
Dir::State::lists "{isolated}/lists";
Dir::State::status "{self.status}";
Dir::State::extended_states "{isolated}/extended_states";
Dir::Cache::archives "{isolated}/archives";
Dir::Cache::pkgcache "";
Dir::Cache::srcpkgcache "";
Dir::Log "{isolated}/log";
Debug::NoLocking "true";
DPkg::Use-Pty "false";
DPkg::Options {{ "--root={self.root}"; "--force-not-root"; "--log={isolated}/dpkg.log"; }};
""")
        adapter = isolated / "bin/apt-get"
        adapter.write_text("""#!/usr/bin/python3
import os, sys
args=sys.argv[1:]
# Refuse all invocations against any package database except the fixture.
if "Dir::State::status="+os.environ["RL_FIXTURE_STATUS"] not in args:
    sys.exit("Not a test root")
if "-s" in args:
    args[args.index("-s")]="-y"
    with open(os.environ["RL_FIXTURE_MARKER"],"w") as f:
        f.write("actual transaction")
os.execv("/usr/bin/apt-get",["apt-get",*args])
""")
        adapter.chmod(0o755)
        marker = isolated / "executed"
        env = dict(self.env, PATH=f"{isolated}/bin:/usr/bin:/bin", APT_CONFIG=str(config),
                   RL_FIXTURE_STATUS=str(self.status), RL_FIXTURE_MARKER=str(marker))
        result = self.check_mode(mode, env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(marker.is_file())
        self.assertIn("Setting up ucf", result.stdout)
        for name in (pkg, "rl-fixture-grub-support", "ucf"):
            status = subprocess.check_output(
                ["/usr/bin/dpkg-query", "--admindir="+str(self.status.parent), "-W",
                 "-f=${db:Status-Status}", name], text=True, env=self.env)
            self.assertEqual(status, "installed", name)
            self.assertTrue((self.root / "usr/share/retrolinux-offline-test" / name).is_file())

    def test_actual_bios_transaction(self):
        self.actual_install("bios", "grub-pc")

    def test_actual_uefi_transaction(self):
        self.actual_install("uefi", "grub-efi-amd64")

    def test_non_local_archive_plan_is_rejected(self):
        wrappers = self.root / "bin"
        wrappers.mkdir()
        apt = wrappers / "apt-get"
        # A synthetic remote URI is never actually fetched.
        apt.write_text("#!/bin/sh\nprintf \"'%s' fake.deb 1\\n\" 'https://example.invalid/fake.deb'\n")
        apt.chmod(0o755)
        result = self.check_mode("bios", dict(self.env, PATH=f"{wrappers}:/usr/bin:/bin"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("origem de pacote", result.stderr)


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

    def test_wrong_dependency_version(self):
        self.deb("bios", "rl-fixture-grub-support", version="2")
        self.checksum("bios")
        self.assertNotEqual(self.check_mode("bios").returncode, 0)

    def test_conflicting_flavor_is_not_removed(self):
        self.deb("bios", "grub-pc", "rl-fixture-grub-support (= 1)",
                 extra="Conflicts: grub-efi-amd64\n")
        self.checksum("bios")
        with self.status.open("a") as f:
            f.write("Package: grub-efi-amd64\nStatus: install ok installed\nArchitecture: all\nVersion: 1\nMaintainer: Test\nDescription: Test\n\n")
        result = self.check_mode("bios")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("removed", result.stdout + result.stderr)

    def test_final_image_validation_and_stale_helper(self):
        # Mock ONLY unsquashfs extraction; the exact packed helper runs real APT.
        # The fixture contains the expected files from a hypothetical image.
        lib = self.root / "usr/local/libexec"
        lib.mkdir(parents=True)
        for name in ("retrolinux-grub-offline", "retrolinux-bootloader-config", "retrolinux-install-root", "retrolinux-live-cleanup"):
            shutil.copy2(LIB / name, lib / name)
        etc = self.root / "etc/calamares"
        (etc / "modules").mkdir(parents=True)
        settings = etc / "settings.conf"
        settings.write_text("sequence:\n- exec:\n  - unpackfs\n  - bootloader\n  - retrolinux-apt-refresh\n  - retrolinux-bootloader-config\n  - retrolinux-live-cleanup\n")
        (etc / "modules/bootloader.conf").write_text("efiBootloaderId: debian\n")
        (etc / "modules/packages.conf").write_text("update_db: false\nupdate_system: false\n")
        bindir = self.root / "fake-bin"
        bindir.mkdir()
        unsquashfs = bindir / "unsquashfs"
        unsquashfs.write_text("""#!/bin/sh
set -eu
while [ "$1" != "-d" ]; do shift; done
shift; dest="$1"
mkdir -p "$dest"
cp -a "$RL_FIXTURE_ROOT/." "$dest/"
""")
        unsquashfs.chmod(0o755)
        env = dict(self.env, PATH=f"{bindir}:/usr/bin:/bin", RL_FIXTURE_ROOT=str(self.root))
        cmd = ["bash", str(ROOT / "scripts/verify-offline-installer.sh"), "fixture.squashfs"]
        def verify():
            return subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=45)
        result = verify()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        # Validate that stale helper bytes block the ISO before attempting apt.
        with (lib / "retrolinux-grub-offline").open("a") as f:
            f.write("# stale image helper\n")
        result = verify()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("não corresponde", result.stderr)
        shutil.copy2(LIB / "retrolinux-grub-offline", lib / "retrolinux-grub-offline")
        original = settings.read_text()
        settings.write_text(original + "  - packages\n")
        self.assertNotEqual(verify().returncode, 0)
        settings.write_text(original.replace("  - unpackfs\n", ""))
        self.assertNotEqual(verify().returncode, 0)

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
        self.assertIn("grub-script-check /boot/grub/grub.cfg", job)
        hook = (ROOT / "config/hooks/live/0910-retrolinux-installer.hook.chroot").read_text()
        self.assertIn("retrolinux-grub-offline prepare", hook)

class LiveCleanup(unittest.TestCase):
    helper = LIB / "retrolinux-live-cleanup"
    old_list = ("live-boot live-boot-doc live-config-doc live-config-systemd "
                "live-config live-tools live-task-localisation live-task-recommended "
                "calamares-settings-debian").split()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.status = self.root / "var/lib/dpkg/status"
        self.status.parent.mkdir(parents=True)
        self.status.touch()
        for d in ("info", "updates", "triggers", "parts"):
            (self.status.parent / d).mkdir()
        self.env = dict(os.environ, LC_ALL="C", PATH="/usr/sbin:/usr/bin:/sbin:/bin")
        self.apt = self.root / "apt-fixture"
        for d in ("conf.d", "sources.d", "lists/partial", "archives/partial", "log", "bin"):
            (self.apt / d).mkdir(parents=True)
        for f in ("conf.empty", "sources.list", "extended_states"):
            (self.apt / f).touch()
        config = self.apt / "apt.conf"
        config.write_text(f"""
Dir::Etc::parts "{self.apt}/conf.d";
Dir::Etc::main "{self.apt}/conf.empty";
Dir::Etc::sourcelist "{self.apt}/sources.list";
Dir::Etc::sourceparts "{self.apt}/sources.d";
Dir::State::lists "{self.apt}/lists";
Dir::State::status "{self.status}";
Dir::State::extended_states "{self.apt}/extended_states";
Dir::Cache::archives "{self.apt}/archives";
Dir::Cache::pkgcache "";
Dir::Cache::srcpkgcache "";
Dir::Log "{self.apt}/log";
Debug::NoLocking "true";
DPkg::Use-Pty "false";
DPkg::Options {{ "--root={self.root}"; "--force-not-root"; "--log={self.apt}/dpkg.log"; }};
""")
        self.env["APT_CONFIG"] = str(config)

    def state(self, pkg, status="installed", depends=""):
        with self.status.open("a") as f:
            f.write(f"Package: {pkg}\nStatus: install ok {status}\nArchitecture: all\nVersion: 1\nMaintainer: Test\nDescription: Synthetic test\n" +
                    (f"Depends: {depends}\n" if depends else "") + "\n")

    def check(self, env=None):
        return subprocess.run(["bash", str(self.helper), "check", str(self.root)],
                              env=env or self.env, capture_output=True, text=True, timeout=45)

    def test_old_static_purge_fails_with_missing_packages(self):
        for pkg in ("live-boot", "live-config", "live-config-systemd", "calamares-settings-debian", "systemd"):
            self.state(pkg)
        old = subprocess.run(["/usr/bin/apt-get", "-s", "--purge", "-q", "-y", "remove", *self.old_list],
                             env=self.env, capture_output=True, text=True)
        self.assertEqual(old.returncode, 100, old.stdout + old.stderr)
        self.assertIn("Unable to locate package live-boot-doc", old.stderr)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Purg live-boot ", result.stdout)
        self.assertNotIn("Purg systemd ", result.stdout)
        self.assertNotIn("live-boot-doc", result.stdout)

    def test_protected_reverse_dependency_blocks_purge(self):
        self.state("live-boot")
        self.state("retrolinux-fixture-essential", depends="live-boot")
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("remoção não permitida: retrolinux-fixture-essential", result.stderr)

    def test_empty_live_package_set(self):
        self.state("systemd")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("nenhum pacote", result.stdout)

    def test_residual_configuration_is_purged(self):
        self.state("live-config-doc", "config-files")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Purg live-config-doc", result.stdout)

    def test_partial_package_state_rejected(self):
        self.state("live-boot", "half-configured")
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("estado inesperado", result.stderr)

    def test_real_purge_preserves_system_payload(self):
        # Install disposable .debs (no maintainer scripts) in the test root,
        # then run the helper with a guarded APT adapter replacing only -s.
        packages = ("live-boot", "live-config", "systemd", "grub-pc", "linux-image-fixture")
        for pkg in packages:
            with tempfile.TemporaryDirectory() as tmp:
                tree = Path(tmp)
                (tree / "DEBIAN").mkdir()
                (tree / "DEBIAN/control").write_text(f"Package: {pkg}\nArchitecture: all\nVersion: 1\nMaintainer: Test\nDescription: Synthetic payload\n")
                payload = tree / "usr/share/rl-cleanup-test" / pkg
                payload.parent.mkdir(parents=True)
                payload.write_text(pkg)
                deb = self.root / (pkg + ".deb")
                subprocess.run(["dpkg-deb", "-b", tmp, str(deb)], env=self.env, check=True, capture_output=True)
                installed = subprocess.run(["dpkg","--root="+str(self.root),"--force-not-root",
                                "--log="+str(self.apt/"dpkg.log"),"-i",str(deb)],
                               env=self.env,capture_output=True,text=True)
                self.assertEqual(installed.returncode,0,installed.stdout + installed.stderr)
        simulated = self.check()
        self.assertEqual(simulated.returncode, 0, simulated.stdout + simulated.stderr)
        adapter = self.apt / "bin/apt-get"
        adapter.write_text("""#!/usr/bin/python3
import os,sys
args=sys.argv[1:]
if "Dir::State::status="+os.environ["RL_FIXTURE_STATUS"] not in args or "-s" not in args:
    sys.exit("Not a test root or simulation")
args[args.index("-s")]="-y"
os.execv("/usr/bin/apt-get",["apt-get",*args])
""")
        adapter.chmod(0o755)
        env = dict(self.env, PATH=f"{self.apt}/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                   RL_FIXTURE_STATUS=str(self.status))
        result = self.check(env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Removing live-boot", result.stdout)
        for pkg in packages:
            payload = self.root / "usr/share/rl-cleanup-test" / pkg
            self.assertEqual(payload.exists(), not pkg.startswith("live-"), pkg)
        self.assertIn("nenhum pacote", self.check().stdout)

if __name__ == "__main__":
    unittest.main(verbosity=2)
