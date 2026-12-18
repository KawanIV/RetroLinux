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
    def test_desktop_detection(self):
        self.assertEqual(app.desktops("0 * DG: 1280x720\n1 - DG: 1280x720\n2 - DG: 1280x720"),
                         ([0, 1, 2], 0))
        self.assertEqual(app.desktops("0 - DG: 1280x720\n1 * DG: 1280x720"), ([0, 1], 1))
        with self.assertRaises(RuntimeError):
            app.desktops("")

    def test_window_matching(self):
        rows = ("0x00a001 2 Navigator.firefox-esr retrolinux Browser title\n"
                "0x00b002 1 pcmanfm.Pcmanfm retrolinux Files\n"
                "0x00c003 0 retrolinux.RetroLinux retrolinux Firefox text\n"
                "bad 0 firefox.fake host title\n")
        self.assertEqual(app.app_windows(rows, "firefox"), ["0x00a001"])
        self.assertEqual(app.app_windows(rows, "pcmanfm"), ["0x00b002"])

    def test_app_workspaces_separate(self):
        self.assertNotEqual(app.APPS["files"][0], app.APPS["browser"][0])


if __name__ == "__main__":
    unittest.main()
