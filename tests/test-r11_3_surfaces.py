import os, pathlib, subprocess, tempfile, unittest, sys, importlib.machinery, importlib.util
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
BIN=ROOT/'config/includes.chroot/usr/local/bin'
sys.path.insert(0,str(BIN))
import retrolinux_surfaces as s
import retrolinux_profiles as p
class Surfaces(unittest.TestCase):
    def test_every_button_hit_with_no_overlap(self):
        for w in (320,640,800,1280,1920):
            for mode in ('files','browser','webkit','webapp','webapp-lite'):
                boxes=s.toolbar_layout(mode,w)
                spans=sorted((r[0],r[0]+r[2]) for _,_,r in boxes)
                self.assertGreaterEqual(spans[0][0],0)
                self.assertLessEqual(spans[-1][1],w)
                for i in range(1,len(spans)):self.assertLessEqual(spans[i-1][1],spans[i][0])
                for key,_,(x,y,a,b) in boxes:
                    self.assertEqual(s.hit([(k,r) for k,_,r in boxes],x+a/2,y+b/2),key)
    def test_guide_commands_and_tabs(self):
        for tab in ("game","profile"):
            for key,(x,y,w,h) in s.guide_rects(tab):
                self.assertEqual(s.hit(s.guide_rects(tab),x+w/2,y+h/2),key)
    def test_avatar_constrained_and_persistent(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            p.atomic(p.profile()/"avatar-v2","1 5 -1 7 x 9")
            self.assertEqual(s.avatar_values(),0)
            p.atomic(p.profile()/"emblem","63\n");self.assertEqual(s.avatar_values(),63)
            self.assertTrue(s.avatar_png().startswith(b"\x89PNG"))
    def test_render_real_surfaces(self):
        with tempfile.TemporaryDirectory() as h:
            for mode in ("guide","files","browser","webkit"):
                f=pathlib.Path(h)/(mode+".png");s.export_png(f,mode);self.assertGreater(f.stat().st_size,1000)
    def test_quick_setting_opt_out(self):
        with tempfile.TemporaryDirectory() as h:
            env={**os.environ,"HOME":h}
            out=subprocess.check_output([str(BIN/"retrolinux-native"),"list","retrolinux-personalizar"],env=env,text=True)
            self.assertIn("quick\tMenu rápido (F10 / Start + Select)\tAtivado",out)
            subprocess.run([str(BIN/"retrolinux-native"),"act","retrolinux-personalizar","quick"],env=env,input="false",text=True,stdout=subprocess.DEVNULL,check=True)
            self.assertIn("quick 0",(pathlib.Path(h)/".config/retrolinux/profiles/default/ui.conf").read_text())
    def test_web_address_validation(self):
        loader=importlib.machinery.SourceFileLoader("webapp",str(BIN/"retrolinux-webapp"))
        spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
        self.assertEqual(m.address("example.org"),"https://example.org")
        self.assertTrue(m.address("retro linux").startswith("https://duckduckgo.com/"))
        self.assertFalse(m.valid("file:///etc/passwd"))
        self.assertFalse(m.valid("javascript:alert(1)"))
if __name__=="__main__":unittest.main()
