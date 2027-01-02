import os,sys,tempfile,subprocess,unittest
from pathlib import Path
from unittest.mock import patch
BIN=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(BIN))
import retrolinux_profiles as p
import retrolinux_performance as perf
class R114(unittest.TestCase):
    def test_input_and_resolution(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            v=perf.launch_tuning("N64")
            self.assertEqual(v["input_player1_l_x_minus"],"left")
            self.assertEqual(v["input_toggle_fullscreen"],"nul")
            self.assertEqual(v["input_mute_toggle"],"nul")
            p.atomic(p.base()/"game-display","stretch\n")
            self.assertEqual(perf.launch_tuning("PS1")["video_force_aspect"],"false")
            p.atomic(p.base()/"controller-mode","generic\n")
            self.assertEqual(perf.launch_tuning("N64")["input_player1_l_x_minus_axis"],"-0")
    def test_choices_are_read_only_until_confirmed(self):
        with tempfile.TemporaryDirectory() as h:
            def call(*args,value=""):
                return subprocess.run([str(BIN/"retrolinux-native"),*args],input=value,text=True,capture_output=True,env={**os.environ,"HOME":h},check=True).stdout
            target=Path(h)/".config/retrolinux/game-display"
            self.assertIn("option:stretch",call("act","retrolinux-performance","@choices:game-display"))
            self.assertFalse(target.exists())
            self.assertIn("Não foi possível",call("act","retrolinux-performance","game-display",value="invalid"))
            self.assertFalse(target.exists())
            call("act","retrolinux-performance","game-display",value="fit")
            self.assertEqual(target.read_text(),"fit\n")
    def test_game_override(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            k=p.key("N64","Mario.z64");perf.save_game_option(k,"display","stretch")
            self.assertEqual(perf.launch_tuning("N64","Mario.z64")["video_force_aspect"],"false")
            self.assertEqual(perf.launch_tuning("N64","Other.z64")["video_force_aspect"],"true")
    def test_launch_tuning_does_not_touch_saves(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            q=perf.LaunchProfile("N64","Mario.z64")
            args=q.prepare(["retroarch","--config","original.cfg","-L","core","Mario.z64"])
            self.assertIn("--appendconfig",args)
            cfg=Path(args[args.index("--appendconfig")+1]);data=cfg.read_text()
            self.assertNotIn("savestate_",data)
            self.assertNotIn("cheevos_",data)
            q.close();self.assertFalse(cfg.exists())
if __name__=="__main__":unittest.main()
