import os,sys,tempfile,unittest,runpy,subprocess,json,hashlib
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/'config/includes.chroot/usr/local/bin';sys.path.insert(0,str(BIN))
import retrolinux_r12 as r
import retrolinux_ui as ui
import retrolinux_profiles as p
FIXTURE='''eDP-1 connected primary 1366x768+0+0 (normal left inverted right x axis y axis)
   1366x768 60.00*+
   1024x768 60.00
HDMI-1 connected 1920x1080+1366+0 (normal left inverted right x axis y axis)
   1920x1080 60.00*+
   1024x768 60.00
'''
class R12(unittest.TestCase):
    def test_display(self):
        d=r.displays(FIXTURE);self.assertEqual(len(d),2)
        one=r.layout(d,'one');self.assertEqual(one[-1],'--off')
        mirror=r.layout(d,'mirror');self.assertEqual(mirror.count('1024x768'),2)
        self.assertIn('1366x0',r.layout(d,'extend'))
        self.assertIn('1366x0',r.snapshot(d))
        self.assertIn('--primary',r.layout(d,'two'))
        with self.assertRaises(ValueError):r.layout(d[:1],'mirror')
    def test_preferred_and_persistent_display(self):
        fixture=FIXTURE.replace("1920x1080+1366+0","1024x768+1366+0").replace("1920x1080 60.00*+","1920x1080 60.00+").replace("1024x768 60.00\n","1024x768 60.00*\n",1)
        ds=r.displays(fixture);self.assertEqual(ds[1]["preferred"],"1920x1080")
        self.assertIn("1920x1080",r.layout(ds,"extend"))
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}),patch.object(r,"displays",return_value=ds),patch.object(r,"command") as cmd:
            p.atomic(r.pending_path(),json.dumps({"restore":r.snapshot(ds),"token":"test"}))
            r.confirm_display()
            self.assertEqual(r.remembered()[r.topology(ds)],r.snapshot(ds))
            r.restore_display(initial=True)
            cmd.assert_called_once_with("xrandr",*r.snapshot(ds),timeout=10)
    def test_private_rom_single_console(self):
        with tempfile.TemporaryDirectory() as h:
            root=Path(h);src=root/"roms";(src/"NES").mkdir(parents=True)
            (src/"NES"/"synthetic.nes").write_bytes(b"synthetic test fixture")
            dst=root/"dest"
            subprocess.run([sys.executable,str(ROOT/"scripts/private-test-roms.py"),str(src),str(dst)],check=True,capture_output=True)
            self.assertEqual((dst/"NES"/"synthetic.nes").read_bytes(),b"synthetic test fixture")
    def test_music_and_backup(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{'HOME':h}):
            self.assertEqual(ui.preferences()['music'],'1')
            vals=ui.preferences();vals['music-volume']='20';ui.save(vals)
            self.assertEqual(ui.preferences()['music-volume'],'20')
            p.atomic(p.profile()/'ra-web-key','private')
            p.atomic(p.profile()/'name','Teste')
            p.atomic(Path(h)/'RetroLinux/Saves/save.srm','data')
            import zipfile
            with zipfile.ZipFile(r.backup()) as z:
                self.assertIn('RetroLinux/Saves/save.srm',z.namelist())
                self.assertTrue(all('ra-web-key' not in f for f in z.namelist()))
    def test_restore_and_safe_mode(self):
        import zipfile
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{'HOME':h}):
            data=Path(h)/'RetroLinux/Saves/save.srm'
            p.atomic(data,'before')
            p.atomic(p.profile()/'name','Original')
            p.atomic(p.profile()/'ra-web-key','secret')
            p.atomic(p.profile()/'ui.conf','music 0')
            archive=r.export_profile()
            p.atomic(data,'after');p.atomic(p.profile()/'name','New')
            r.restore_archive(archive)
            self.assertEqual(data.read_text(),'before')
            self.assertEqual(p.read(p.profile()/'name'),'Original')
            self.assertEqual(p.read(p.profile()/'ra-web-key'),'secret')
            p.atomic(Path(h)/'RetroLinux/Jogos/NES/game.nes','test')
            r.reset_preferences()
            self.assertFalse((p.profile()/'ui.conf').exists())
            self.assertEqual(data.read_text(),'before')
            self.assertTrue((Path(h)/'RetroLinux/Jogos/NES/game.nes').is_file())
            bad=Path(h)/'bad.zip'
            with zipfile.ZipFile(bad,'w') as z:z.writestr('../escape','bad')
            with self.assertRaises(ValueError):r.restore_archive(bad)
            r.safe_mode(True);self.assertTrue((p.base()/'safe-mode').exists())
            r.safe_mode(False);self.assertFalse((p.base()/'safe-mode').exists())
    def test_player_slots(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{'HOME':h}):
            pid=p.create('Segundo')
            p.select('default')
            r.assign_profile(1,pid);self.assertEqual(r.slot_profiles(),['default',pid,'',''])
            with self.assertRaises(ValueError):r.assign_profile(3,'default')
            r.assign_profile(1,'');self.assertEqual(r.slot_profiles(),['default','','',''])
            with self.assertRaises(ValueError):r.assign_profile(0,pid)
    def test_packages(self):
        with tempfile.TemporaryDirectory() as h:
            q=Path(h);stage=q/'root';out=q/'dist'
            for name in ('usr/local/bin/retrolinux-menu','usr/local/bin/tool','usr/local/libexec/tool','usr/local/share/retrolinux/music','usr/lib/retrolinux/cores/core.so','opt/retrolinux/modern/game'):
                f=stage/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(name)
            subprocess.run([sys.executable,str(ROOT/'scripts/build-packages.py'),str(stage),str(out)],check=True,stdout=subprocess.DEVNULL)
            data=json.loads((out/'manifest.json').read_text())
            self.assertEqual(len(data['components']),5)
            for item in data['components']:
                self.assertEqual(hashlib.sha256((out/item['file']).read_bytes()).hexdigest(),item['sha256'])
if __name__=='__main__':unittest.main()
