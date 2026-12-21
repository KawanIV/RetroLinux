import importlib.machinery
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/local/bin/retrolinux-emulators"
loader = importlib.machinery.SourceFileLoader("emulators", str(script))
spec = importlib.util.spec_from_loader(loader.name, loader)
em = importlib.util.module_from_spec(spec)
loader.exec_module(em)


class EmulatorTest(unittest.TestCase):
    def test_default_and_persist(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "retrolinux" / "emulators.json"
            defaults = em.read_choices(cfg)
            self.assertEqual(defaults, {"NES": "fceumm", "MegaDrive": "genesis_plus_gx",
                                        "SNES": "snes9x2010", "PS1": "pcsx_rearmed",
                                        "MasterSystem": "genesis_plus_gx", "N64": "mupen64plus_next", "Saturn": "yabause"})
            alternatives = {s: em.allowed(s)[1] for s in em.SYSTEMS}
            em.save_choices(cfg, alternatives)
            self.assertEqual(em.read_choices(cfg), alternatives)
            self.assertEqual(cfg.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(ValueError):
                em.save_choices(cfg, {**alternatives, "NES": "mednafen_psx"})
            self.assertEqual(em.read_choices(cfg), alternatives)

    def test_invalid_config(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "config.json"
            for invalid in ("invalid", "[]", "null"):
                cfg.write_text(invalid)
                self.assertEqual(em.read_choices(cfg)["NES"], "fceumm")
            cfg.write_text(json.dumps({"NES": "../../bad", "SNES": "snes9x"}))
            self.assertEqual(em.read_choices(cfg)["NES"], "fceumm")
            self.assertEqual(em.read_choices(cfg)["SNES"], "snes9x")

    def test_launch_selected_core_for_each_system(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            cfg = directory / "emulators.json"
            alternatives = {s: em.allowed(s)[1] for s in em.SYSTEMS}
            em.save_choices(cfg, alternatives)
            ra_cfg = directory / "retroarch.cfg"
            ra_cfg.write_text('savestate_auto_save = "true"\nsavestate_auto_load = "true"\n')
            for core in alternatives.values():
                (directory / (core + "_libretro.info")).touch()
            with patch.object(em, "INFO_DIR", directory), patch.object(em, "retroarch_config", return_value=ra_cfg), patch.object(em, "config_path", return_value=cfg), patch.object(
                em, "core_path", side_effect=lambda c: directory / (c + "_libretro.so")
            ), patch.object(em.os, "execvp") as execute:
                for system, core in alternatives.items():
                    file = directory / (core + "_libretro.so")
                    file.touch()
                    em.launch(system, "/teste/jogo com espaço.rom")
                    execute.assert_called_with("retroarch", [
                        "retroarch", "--config", str(ra_cfg), "--fullscreen", "-L", str(file), "/teste/jogo com espaço.rom"])
                self.assertIn(f'libretro_info_path = "{directory}/"', ra_cfg.read_text())
                self.assertIn('savestate_auto_save = "true"', ra_cfg.read_text())
                file.unlink()
                with self.assertRaises(RuntimeError):
                    em.launch("Saturn", "/teste/jogo.cue")
                file.touch()
                (directory / (core + "_libretro.info")).unlink()
                with self.assertRaisesRegex(RuntimeError, "Metadados ausentes"):
                    em.launch("Saturn", "/teste/jogo.cue")

    def test_repair_existing_profile(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "retroarch.cfg"
            prefix = 'cheevos_password = "test-not-real"\nsavestate_auto_save = "true"\nsavestate_auto_load = "true"\n'
            cfg.write_text(prefix + 'libretro_info_path = "default"\nlibretro_info_path = "/old"\n')
            em.ensure_core_info_path(cfg)
            self.assertEqual(cfg.read_text(), prefix + 'libretro_info_path = "/usr/share/libretro/info/"\n')
            self.assertEqual(cfg.stat().st_mode & 0o777, 0o600)
            with patch.object(em.os, "replace") as replace:
                em.ensure_core_info_path(cfg)
                replace.assert_not_called()


if __name__ == "__main__":
    unittest.main()
