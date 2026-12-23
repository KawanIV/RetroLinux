import importlib.machinery,importlib.util,os,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
P=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(P))
import retrolinux_profiles as profiles
from retrolinux_capture import Capture
import retrolinux_performance as perf
from struct import pack
def load(name):
    loader=importlib.machinery.SourceFileLoader(name,str(P/name))
    spec=importlib.util.spec_from_loader(loader.name,loader)
    m=importlib.util.module_from_spec(spec);loader.exec_module(m);return m
bench=load("retrolinux-benchmark")
class R103(unittest.TestCase):
    def test_real_user_filename_and_core_directory(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"HOME":t}):
            stem="Donkey Kong Country (U) (V1.2) [!]"
            directory=Path(t)/"RetroLinux/States/Snes9x 2010";directory.mkdir(parents=True)
            state=directory/(stem+".state.auto");state.write_bytes(b"state")
            shot=Path(str(state)+".png")
            shot.write_bytes(b"\x89PNG\r\n\x1a\n"+pack(">I",13)+b"IHDR"+pack(">II",256,224))
            cfg=Path(t)/"retroarch.cfg";cfg.write_text('savestate_directory = "default"\nsavestate_auto_save = "true"\n')
            old=time.time()-60
            os.utime(state,(old,old));os.utime(shot,(old,old))
            self.assertEqual(profiles.latest_state(cfg,stem+".smc","default"),state)
            self.assertEqual(profiles.recent_thumbnail(cfg,stem+".smc",pid="default"),shot)
            capture=Capture(cfg,"default",stem+".smc")
            self.assertEqual(capture.finish(state,shot),shot)
            self.assertFalse(profiles.latest_state(cfg,"Other.smc","default"))
    def test_profile_override_opt_in(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"HOME":t}):
            args=["retroarch","--config","/tmp/a","-L","core","game"]
            auto=perf.LaunchProfile("SNES");self.assertIn("--appendconfig",auto.prepare(args));auto.close()
            profiles.atomic(profiles.base()/"performance","legacy\n")
            p=perf.LaunchProfile("SNES")
            new=p.prepare(args);self.assertIn("--appendconfig",new)
            cfg=Path(new[new.index("--appendconfig")+1]);self.assertIn('config_save_on_exit = "false"',cfg.read_text())
            self.assertNotIn("savestate",cfg.read_text());self.assertNotIn("cheevos",cfg.read_text())
            p.close();self.assertFalse(cfg.exists())
    def test_benchmark_history(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"HOME":t}):
            for i in range(34):bench.record({"release":"R10.3","seq":i})
            rows=bench.history();self.assertEqual(len(rows),30);self.assertEqual(rows[-1]["seq"],33)
            self.assertTrue((Path(t)/"RetroLinux/Diagnosticos/benchmark.log").exists())
if __name__=="__main__":unittest.main()
