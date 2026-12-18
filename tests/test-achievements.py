import importlib.machinery
import importlib.util
from pathlib import Path
import tempfile
import unittest

path = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/local/bin/retrolinux-achievements"
loader = importlib.machinery.SourceFileLoader("achievements", str(path))
spec = importlib.util.spec_from_loader(loader.name, loader)
ra = importlib.util.module_from_spec(spec)
loader.exec_module(ra)


class AchievementTests(unittest.TestCase):
    def test_enable_and_save(self):
        base = 'video_fullscreen = "true"\ncheevos_enable = "false"\n'
        updates = ra.changes(ra.read_settings(base), True, "player", "testPass-123!", False, True)
        text = ra.update_settings(base, updates)
        self.assertIn('video_fullscreen = "true"', text)
        self.assertEqual(text.count("cheevos_enable"), 1)
        settings = ra.read_settings(text)
        self.assertEqual(settings["cheevos_enable"], "true")
        self.assertEqual(settings["cheevos_username"], "player")
        self.assertEqual(settings["cheevos_password"], "testPass-123!")
        self.assertEqual(settings["cheevos_token"], "")
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "retroarch.cfg"
            ra.write_private(cfg, text)
            self.assertEqual(cfg.stat().st_mode & 0o777, 0o600)
            self.assertEqual(cfg.read_text(), text)

    def test_preserve_existing_token(self):
        old = {"cheevos_username": "player", "cheevos_token": "token", "cheevos_password": ""}
        changes = ra.changes(old, True, "player", "", True, False)
        self.assertNotIn("cheevos_token", changes)
        self.assertNotIn("cheevos_password", changes)
        self.assertEqual(changes["cheevos_hardcore_mode_enable"], "true")
        self.assertEqual(changes["cheevos_visibility_unlock"], "false")

    def test_require_new_password_and_clear_old_token(self):
        old = {"cheevos_username": "player", "cheevos_token": "token"}
        with self.assertRaises(ValueError):
            ra.changes(old, True, "other", "", False, True)
        changes = ra.changes(old, True, "other", "newPass", False, True)
        self.assertEqual(changes["cheevos_token"], "")
        self.assertEqual(changes["cheevos_password"], "newPass")

    def test_logout(self):
        old = 'cheevos_password = "old"\ncheevos_token = "token"\ncheevos_username = "player"\n'
        changes = ra.changes(ra.read_settings(old), True, "player", "", False, True, logout=True)
        new = ra.update_settings(old, changes)
        self.assertEqual(ra.read_settings(new)["cheevos_enable"], "false")
        for key in ("cheevos_username", "cheevos_password", "cheevos_token"):
            self.assertEqual(ra.read_settings(new)[key], "")
        self.assertNotIn('"old"', new)
        self.assertNotIn('"token"', new)

    def test_unsafe_config_strings(self):
        for password in ('a"b', "a\\b", "a#b", "a\nb"):
            with self.assertRaises(ValueError):
                ra.update_settings("", {"cheevos_password": password})


if __name__ == "__main__":
    unittest.main()
