import os, pathlib, subprocess, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
BIN=ROOT/'config/includes.chroot/usr/local/bin'
class Native(unittest.TestCase):
 def call(self,home,*args,data=""):
  return subprocess.run([str(BIN/'retrolinux-native'),*args],input=data,text=True,env={**os.environ,"HOME":str(home)},capture_output=True,check=True).stdout
 def test_emulator_listing(self):
  with tempfile.TemporaryDirectory() as h:
   out=self.call(h,'list','retrolinux-emulators')
   self.assertEqual(len(out.splitlines()),10);self.assertIn("Snes9x",out)
 def test_personalization_persistence(self):
  with tempfile.TemporaryDirectory() as h:
   out=self.call(h,'act','retrolinux-personalizar','sounds',data="false")
   self.assertIn("sounds\tSons\tDesativado",out)
   self.assertIn("sounds 0", (pathlib.Path(h)/'.config/retrolinux/profiles/default/ui.conf').read_text())
 def test_resume_preserves_other_values(self):
  with tempfile.TemporaryDirectory() as h:
   p=pathlib.Path(h)/'.config/retroarch/retroarch.cfg';p.parent.mkdir(parents=True);p.write_text('savestate_auto_save = "false"\nsavestate_auto_load = "false"\nvideo_vsync = "true"\n')
   out=self.call(h,'act','retrolinux-resume','resume',data="true")
   self.assertIn("Ativado",out);self.assertIn('video_vsync = "true"',p.read_text())
 def test_no_password_in_output(self):
  with tempfile.TemporaryDirectory() as h:
   p=pathlib.Path(h)/'.config/retroarch/retroarch.cfg';p.parent.mkdir(parents=True);p.write_text('cheevos_password = "verysecret"\n')
   self.assertNotIn("verysecret",self.call(h,'list','retrolinux-achievements'))
if __name__=='__main__':unittest.main()
