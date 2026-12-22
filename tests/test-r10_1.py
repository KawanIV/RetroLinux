import importlib.machinery
import importlib.util
import os
from pathlib import Path
import struct
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile
import zlib
import sys
P=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(P))
import retrolinux_log as log
import retrolinux_profiles as profiles
from retrolinux_capture import Capture
def load(name):
    loader=importlib.machinery.SourceFileLoader(name,str(P/name))
    spec=importlib.util.spec_from_loader(loader.name,loader)
    m=importlib.util.module_from_spec(spec);loader.exec_module(m);return m
art=load("retrolinux-art")
watch=load("retrolinux-supervisor")
def chunk(kind,payload):
    return struct.pack(">I",len(payload))+kind+payload+struct.pack(">I",zlib.crc32(kind+payload)&0xffffffff)
PNG=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">II",16,16)+b"\x08\x02\x00\x00\x00")+chunk(b"IDAT",zlib.compress((b"\0"*49)*16))+chunk(b"IEND",b"")

class R101(unittest.TestCase):
    def test_art_exact_variant_and_mirror(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"HOME":t}):
            game=Path(t)/"Tetris (USA) (Tengen) (Unl).nes";game.write_bytes(b"fiction")
            urls=[]
            def fetch(url,limit):
                urls.append(url)
                if "raw.githubusercontent.com/libretro-thumbnails/" in url:return PNG,"ok"
                return None,"http_404"
            with patch.object(art,"fetch",side_effect=fetch):
                self.assertEqual(art.download("NES",game,force=True),3)
                self.assertEqual(len(urls),6)
                self.assertEqual(art.download("NES",game),3)
                self.assertEqual(len(urls),6)
            self.assertNotIn("Tetris (USA)",art.aliases(game.stem))
            self.assertTrue((Path(t)/"RetroLinux/Capas/NES"/(game.stem+".png")).is_file())
    def test_crc_and_catalog(self):
        with tempfile.TemporaryDirectory() as t:
            body=b"fictional rom data"*100
            file=Path(t)/"fixture.nes";file.write_bytes(b"NES\x1a"+b"\0"*12+body)
            crc=f"{zlib.crc32(body):08X}"
            self.assertIn(crc,art.crc_values(file,"NES"))
            dat=f'game (\n name "Exact title (USA)"\n rom ( name "fixture" crc {crc} )\n)\n'.encode()
            self.assertEqual(art.match_dat(dat,{crc}),"Exact title (USA)")
            self.assertIsNone(art.match_dat(dat+dat.replace(b"Exact title",b"Other title"),{crc}))
            xml=f'<datafile><game name="Exact title"><rom crc="{crc}"/></game></datafile>'.encode()
            self.assertEqual(art.match_dat(xml,{crc}),"Exact title")
    def test_capture_does_not_change_savestate_and_matches_new_state(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"HOME":t}):
            cfg=Path(t)/"retroarch.cfg"
            cfg.write_text('savestate_auto_save = "true"\nsavestate_auto_load = "true"\ninput_exit_emulator = "escape"\ninput_screenshot = "f8"\n')
            old=cfg.read_text()
            c=Capture(cfg,"default","/games/fixture.nes")
            args=["retroarch","--config",str(cfg),"-L","core","/games/fixture.nes"]
            self.assertEqual(args,c.prepare(args))
            self.assertEqual(cfg.read_text(),old)
            shot=Path(c.tmp.name)/"shot.png";shot.write_bytes(PNG)
            state=Path(t)/"fixture.state.auto";state.write_bytes(b"state")
            self.assertTrue(c.finish(state,"").is_file())
            c.close()
            self.assertEqual(cfg.read_text(),old)
            self.assertEqual(state.read_bytes(),b"state")
            self.assertEqual(profiles.settings(cfg)["savestate_auto_load"],"true")
    def test_capture_rejects_stale_state_and_hardcore(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"HOME":t}):
            cfg=Path(t)/"retroarch.cfg"
            cfg.write_text('savestate_auto_save = "true"\n')
            c=Capture(cfg,"default","/games/game.nes")
            args=["retroarch"];self.assertEqual(c.prepare(args),args)
            state=Path(t)/"game.state.auto";state.write_bytes(b"old")
            os.utime(state,(c.started-60,c.started-60))
            (Path(c.tmp.name)/"capture.png").write_bytes(PNG)
            self.assertEqual(c.finish(state,""),"")
            state.write_bytes(b"new")
            native=Path(str(state)+".png");native.write_bytes(PNG)
            self.assertEqual(c.finish(state,native),native)
            c.close()
            cfg.write_text('savestate_auto_save = "true"\ncheevos_enable = "true"\ncheevos_hardcore_mode_enable = "true"\n')
            c=Capture(cfg,"default","/games/game.nes");self.assertEqual(c.prepare(args),args)
            self.assertIsNone(c.tmp)
    def test_logs_rotation_export_and_redaction(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"HOME":t}),patch.object(log,"LIMIT",300),patch.object(log,"MIN_FREE",0):
            for i in range(15):
                log.log("falhas","error",True,message="token=private-secret "+str(i))
            self.assertLessEqual(len(list(log.root().glob("falhas.log*"))),4)
            dest=Path(t)/"export.zip";log.export(dest,"summary")
            with zipfile.ZipFile(dest) as z:
                self.assertIsNone(z.testzip())
                data=b"".join(z.read(n) for n in z.namelist())
                self.assertNotIn(b"private-secret",data)
                self.assertIn(b"REMOVIDO",data)
    def test_watchdog_guard(self):
        self.assertFalse(watch.may_recover("child",999,1))
        self.assertFalse(watch.may_recover("idle",999,2))
        self.assertFalse(watch.may_recover("idle",44,1))
        self.assertTrue(watch.may_recover("idle",76,1))
        self.assertFalse(watch.may_recover("boot",200,1))
        self.assertTrue(watch.may_recover("boot",211,1))
    def test_config_backup_recovery(self):
        with tempfile.TemporaryDirectory() as t:
            cfg=Path(t)/"retroarch.cfg"
            old='libretro_directory = "core"\nsavefile_directory = "saves"\nsavestate_directory = "states"\nsavestate_auto_load = "true"\n'
            cfg.write_text(old);profiles.backup_config(cfg)
            cfg.write_bytes(b"broken")
            self.assertTrue(profiles.recover_config(cfg))
            self.assertEqual(cfg.read_text(),old)
            self.assertEqual(next(cfg.parent.glob("*.damaged-*")).read_bytes(),b"broken")
if __name__=="__main__":unittest.main()
