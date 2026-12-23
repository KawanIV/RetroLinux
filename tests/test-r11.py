import os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
P=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(P))
import retrolinux_profiles as profiles
import retrolinux_ui as ui
class R11(unittest.TestCase):
    def test_preferences_per_profile(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"HOME":t}):
            prefs=ui.preferences();self.assertEqual(prefs["quick"],"1")
            prefs["volume"]="15";prefs["quick"]="0";ui.save(prefs)
            self.assertEqual(ui.preferences()["volume"],"15")
            self.assertEqual(ui.preferences()["quick"],"0")
            other=profiles.create("B")
            self.assertEqual(ui.preferences()["volume"],"70")
            self.assertEqual(ui.preferences()["quick"],"1")
            profiles.select("default")
            self.assertEqual(ui.preferences()["volume"],"15")
            self.assertEqual(ui.preferences()["quick"],"0")
    def test_preferences_corrupt_values(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"HOME":t}):
            profiles.atomic(profiles.profile()/"ui.conf","volume 999\ninterval 0\nquick yes\nsounds 0\n")
            self.assertEqual(ui.preferences()["volume"],"70")
            self.assertEqual(ui.preferences()["interval"],"6")
            self.assertEqual(ui.preferences()["quick"],"1")
            self.assertEqual(ui.preferences()["sounds"],"0")
    def test_visitor_isolation(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"HOME":t}):
            visitor=profiles.visitor();self.assertNotEqual(visitor,"default")
            self.assertTrue((profiles.data_root()/ "States").is_dir())
            profiles.select("default")
            self.assertEqual(profiles.visitor(),visitor)
    def test_quick_private_command_channel(self):
        text=(P/"retrolinux-emulators").read_text()
        self.assertIn('stdin_cmd_enable = "true"',text)
        self.assertIn('network_cmd_enable = "false"',text)
        self.assertIn("pass_fds=(fd,)",text)
        self.assertIn("result.returncode==0",text)
if __name__=="__main__":unittest.main()
