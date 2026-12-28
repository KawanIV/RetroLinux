import os,sys,unittest,tempfile,runpy,subprocess,json
from pathlib import Path
from unittest.mock import patch
BIN=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(BIN))
import retrolinux_performance as perf
import retrolinux_profiles as p
import retrolinux_log as log
import retrolinux_ui as ui
class R115(unittest.TestCase):
    def test_all_libretro_consoles(self):
        m=runpy.run_path(str(BIN/"retrolinux-emulators"))
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            for system in m["SYSTEMS"]:
                with self.subTest(console=system):
                    v=perf.LaunchProfile(system,"game.rom")
                    self.assertEqual(v.values["input_quit_gamepad_combo"],"0")
                    self.assertEqual(v.values["input_menu_toggle_gamepad_combo"],"0")
                    self.assertFalse(any(k.startswith("savestate_") for k in v.values))
                    v.close()
    def test_n64_override_isolated(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            p.atomic(p.base()/"n64-resolution","320x240\n")
            for console,core,expected in [("N64","mupen64plus_next_libretro","320x240"),("N64","parallel_n64_libretro","320x240"),("PS1","pcsx_rearmed_libretro","auto")]:
                q=perf.LaunchProfile(console,"game.rom",core);self.assertEqual(q.n64_resolution,expected)
                q.prepare(["retroarch","--config","a","-L","core","rom"])
                if expected!="auto":
                    path=Path(q.values["core_options_path"]);self.assertIn(('mupen64plus-43screensize' if core=='mupen64plus_next_libretro' else 'parallel-n64-screensize')+' = "320x240"',path.read_text())
                else:self.assertNotIn("core_options_path",q.values)
                q.close()
    def test_start_select_preferences_and_drop_down(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            self.assertEqual(ui.preferences()["quick"],"1")
            def run(*args,v=""):
                return subprocess.check_output([str(BIN/"retrolinux-native"),*args],input=v,text=True)
            options=run("act","retrolinux-performance","@choices:game-display")
            self.assertIn("option:original\tProporção original\tAtual",options)
            self.assertFalse((p.base()/"game-display").exists())
            run("act","retrolinux-personalizar","quick",v="false")
            self.assertEqual(ui.preferences()["quick"],"0")
    def test_correlation_and_early_failed_launch(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            # All unsupported/missing binaries still produce a recorded attempt.
            for console in ("NES","MegaDrive","SNES","PS1","MasterSystem","N64","Saturn","PS2","PS3","Xbox360"):
                subprocess.run([str(BIN/"retrolinux-emulators"),"--launch",console,"/missing/game.test"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False,env={**os.environ,"DISPLAY":""})
            a=[json.loads(l) for l in (log.root()/"emuladores.log").read_text().splitlines()]
            attempts=[x for x in a if x["event"]=="solicitacao"]
            self.assertEqual(len(attempts),10)
            self.assertEqual(len({x["launch_id"] for x in attempts}),10)
            for x in attempts:
                self.assertIn(x["console"],("NES","MegaDrive","SNES","PS1","MasterSystem","N64","Saturn","PS2","PS3","Xbox360"))
if __name__=="__main__":unittest.main()
