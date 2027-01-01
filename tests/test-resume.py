import importlib.machinery
import importlib.util
from pathlib import Path
import tempfile
import unittest
import subprocess

ROOT = Path(__file__).resolve().parents[1]
script = ROOT / "config/includes.chroot/usr/local/bin/retrolinux-resume"
loader = importlib.machinery.SourceFileLoader("resume", str(script))
spec = importlib.util.spec_from_loader(loader.name, loader)
resume = importlib.util.module_from_spec(spec)
loader.exec_module(resume)


class ResumeTest(unittest.TestCase):
    def test_toggle_preserves_other_settings(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "retroarch.cfg"
            other = 'cheevos_password = "test-secret"\ncheevos_hardcore_mode_enable = "true"\n# comentário\n'
            cfg.write_text(other + 'savestate_auto_save = "false"\nsavestate_auto_load = "false"\n')
            self.assertFalse(resume.enabled(cfg.read_text()))
            resume.save(cfg, True)
            self.assertTrue(resume.enabled(cfg.read_text()))
            self.assertEqual(cfg.read_text(), other + 'savestate_auto_save = "true"\nsavestate_auto_load = "true"\n')
            self.assertEqual(cfg.stat().st_mode & 0o777, 0o600)
            resume.save(cfg, False)
            self.assertFalse(resume.enabled(cfg.read_text()))
            self.assertTrue(cfg.read_text().startswith(other))

    def test_duplicate_and_missing_settings(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "retroarch.cfg"
            cfg.write_text('savestate_auto_load = "false"\nsavestate_auto_load = "true"\nvideo_vsync = "true"')
            self.assertFalse(resume.enabled(cfg.read_text()))
            resume.save(cfg, True)
            self.assertEqual(cfg.read_text().count("savestate_auto_load"), 1)
            self.assertTrue(resume.enabled(cfg.read_text()))
            self.assertIn('video_vsync = "true"\n', cfg.read_text())

    def test_core_download_list_unique(self):
        cores = subprocess.check_output(["python3", str(script.with_name("retrolinux-emulators")), "--list-cores"], text=True).splitlines()
        self.assertEqual(len(cores), 13)
        self.assertEqual(len(cores), len(set(cores)))
        self.assertTrue({"mupen64plus_next", "parallel_n64", "retro64_fbconv", "yabause", "mednafen_saturn"} <= set(cores))


if __name__ == "__main__":
    unittest.main()
