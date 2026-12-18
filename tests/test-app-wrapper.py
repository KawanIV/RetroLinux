import importlib.machinery
import importlib.util
import pathlib
import unittest

path = pathlib.Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/local/bin/retrolinux-app"
loader = importlib.machinery.SourceFileLoader("retrolinux_app", str(path))
spec = importlib.util.spec_from_loader(loader.name, loader)
app = importlib.util.module_from_spec(spec)
loader.exec_module(app)


class AppWrapperTests(unittest.TestCase):
    def test_window_matching(self):
        self.assertTrue(app.window_matches("firefox-esr", "Navigator", "firefox"))
        self.assertTrue(app.window_matches("Pcmanfm", "pcmanfm", "pcmanfm"))
        self.assertTrue(app.window_matches(None, "xarchiver", "xarchiver"))
        self.assertFalse(app.window_matches("RetroLinux", "retrolinux", "firefox"))
        self.assertFalse(app.window_matches(None, None, "pcmanfm"))

    def test_single_desktop_design(self):
        source = path.read_text()
        self.assertNotIn("wmctrl", source)
        self.assertIn('screen.connect("window-opened"', source)
        self.assertIn("w.minimize()", source)
        self.assertNotIn("proc.kill()", source)


if __name__ == "__main__":
    unittest.main()
