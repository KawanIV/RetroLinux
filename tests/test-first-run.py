"""Installed first-run state, navigation and data preservation."""
import os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch, Mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"config/includes.chroot/usr/local/bin"))
import retrolinux_profiles as p
import retrolinux_wizard as w

class FirstRun(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.env=patch.dict(os.environ,{"HOME":self.temp.name})
        self.env.start();self.addCleanup(self.env.stop)
        self.boot=patch.object(p,"is_live_boot",return_value=False)
        self.boot.start();self.addCleanup(self.boot.stop)
        self.marker=p.base()/"first-run-pending"
        self.resume=Mock()
    def pending(self,step=1):
        p.atomic(self.marker,str(step)+"\n")
    def act(self,k,v=""):w.act(k,v,self.resume)
    def rows(self):
        rs=[];w.rows(lambda *a:rs.append(a));return rs
    def test_no_marker_no_welcome(self):
        self.assertFalse(p.first_run_pending())
        self.assertEqual(w.stage(),0)
        with self.assertRaises(ValueError):p.name_first_profile("Ana")
    def test_live_never_consumes_marker(self):
        self.pending()
        with patch.object(p,"is_live_boot",return_value=True):
            self.assertFalse(p.first_run_pending())
            self.assertEqual(w.stage(),0)
            with self.assertRaises(ValueError):self.act("wizard-next")
        self.assertTrue(self.marker.exists())
    def test_all_steps_and_completion(self):
        self.pending()
        for step in range(1,15):
            self.assertEqual(w.stage(),step)
            rs=self.rows()
            self.assertEqual(rs[0][-1],"wizard-meta")
            self.assertIn("wizard-next",[r[0] for r in rs])
            self.act("wizard-next")
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.rows()[0][-1],"welcome-done")
        self.resume.assert_not_called()
    def test_reboot_and_back(self):
        self.pending(5)
        self.act("wizard-next")
        self.assertEqual(self.marker.read_text(),"6\n")
        self.assertEqual(w.stage(),6)
        self.act("wizard-back")
        self.assertEqual(w.stage(),5)
    def test_name_and_preserve_existing_save(self):
        self.pending(7)
        state=p.data_root("default")/"States"/"test.state"
        p.atomic(state,"original")
        self.act("wizard-name","  João  ")
        self.assertEqual(p.read(p.profile("default")/"name"),"João")
        self.assertEqual(state.read_text(),"original")
        self.assertEqual(p.active(),"default")
        self.assertEqual(w.stage(),7)
        other=p.create("Maria")
        self.assertNotEqual(p.data_root(other),p.data_root("default"))
    def test_invalid_name_retains_stage(self):
        self.pending(7)
        for name in ("","a"*33,"a\nb"):
            with self.assertRaises(ValueError):self.act("wizard-name",name)
            self.assertEqual(w.stage(),7)
        self.assertFalse((p.profile("default")/"name").exists())
    def test_no_implicit_consent_or_resume(self):
        self.pending(12)
        import retrolinux_remote as remote
        self.assertFalse(remote.config()["enabled"])
        self.act("wizard-next")
        self.assertFalse(remote.config()["enabled"])
        self.pending(11)
        self.act("wizard-next")
        self.resume.assert_not_called()
        self.pending(11)
        self.act("wizard-resume","true")
        self.resume.assert_called_once_with("true")
        self.pending(12)
        with patch("retrolinux_remote_menu.act") as consent:
            self.act("wizard-privacy","false")
            consent.assert_called_once_with("enabled","false")
    def test_wrong_stage_is_rejected(self):
        self.pending(5)
        with self.assertRaises(ValueError):self.act("wizard-name","Ana")
        with self.assertRaises(ValueError):self.act("wizard-privacy","true")
    def test_install_skeleton_marker(self):
        self.assertEqual((ROOT/"config/includes.chroot/etc/skel/.config/retrolinux/first-run-pending").read_text(),"1\n")

if __name__=="__main__":unittest.main()
