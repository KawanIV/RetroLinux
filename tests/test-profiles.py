import importlib.util
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"))
import retrolinux_profiles as p

class ProfilesTest(unittest.TestCase):
    def test_default_and_new_profile_isolation(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"HOME": d}):
            default=p.retroarch_config()
            p.atomic(default,'cheevos_password = "old-secret"\n')
            a=p.create("Ana")
            self.assertEqual(p.active(),a)
            self.assertNotIn("old-secret",p.retroarch_config().read_text())
            self.assertIn(str(p.data_root(a)/"States"),p.retroarch_config().read_text())
            self.assertEqual(p.retroarch_config().stat().st_mode & 0o777,0o600)
            self.assertIn(str(Path(d)/"RetroLinux/BIOS"),p.retroarch_config().read_text())
            b=p.create("Bruno")
            self.assertNotEqual(a,b)
            self.assertNotEqual(p.retroarch_config(a),p.retroarch_config(b))
            self.assertNotEqual(p.data_root(a),p.data_root(b))
            p.select("default")
            self.assertEqual(p.retroarch_config(),default)
            self.assertIn("old-secret",default.read_text())
            with self.assertRaises(ValueError): p.select("../bad")
    def test_history_and_thumbnail(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"HOME": d}):
            a=p.create("A")
            game=Path(d)/"RetroLinux/Jogos/NES/Meu jogo #.nes"
            state=p.data_root(a)/"States/fceumm/Meu jogo #.state.auto"
            state.parent.mkdir(parents=True)
            state.touch()
            shot=Path(str(state)+".png")
            shot.touch()
            self.assertEqual(p.latest_state(p.retroarch_config(),game),state)
            self.assertEqual(p.recent_thumbnail(p.retroarch_config(),game,0),shot)
            p.update_history(a,"NES",game,60,shot,state)
            p.update_history(a,"NES",game,35)
            h=p.history(a)[p.key("NES",game)]
            self.assertEqual(h[1:3],(95,2))
            self.assertIn("%23",h[3])
            self.assertEqual(p.read(p.profile(a)/"last-game"),p.key("NES",game))
            p.update_history(a,"NES",Path(d)/"other.nes",1)
            self.assertEqual(p.history(a)[p.key("NES",Path(d)/"other.nes")][1],1)
            b=p.create("B")
            self.assertEqual(p.history(b),{})
            self.assertEqual(p.history(a)[p.key("NES",game)][1],95)

if __name__=="__main__": unittest.main()
