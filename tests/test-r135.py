#!/usr/bin/env python3
"""Offline regressions for the candidate-core package and hover timeline."""
from pathlib import Path
from unittest.mock import patch
import hashlib, importlib.machinery, importlib.util, json, os, shutil, subprocess, sys, tempfile, unittest, zipfile

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/'config/includes.chroot/usr/local/bin'
INFO=ROOT/'config/includes.chroot/usr/share/libretro/info/retro64_fbconv_libretro.info'
loader=importlib.machinery.SourceFileLoader('emulators_r135',str(BIN/'retrolinux-emulators'))
spec=importlib.util.spec_from_loader(loader.name,loader)
em=importlib.util.module_from_spec(spec)
loader.exec_module(em)
import retrolinux_profiles as profiles
import retrolinux_performance as perf

class R135(unittest.TestCase):
    def test_locked_source_and_candidate(self):
        z=ROOT/'scripts/vendor/retro64-0.5.1.zip'
        self.assertEqual(hashlib.sha256(z.read_bytes()).hexdigest(),'a247d5202a48e69f0040d8b50abeebd4ccd264b3eda5b555e46a110e45ca6a08')
        with zipfile.ZipFile(z) as f:
            self.assertIsNone(f.testzip())
            lock=json.loads(f.read('Retro64/sources.lock.json'))
            commit=lock['next']['commit']
            self.assertEqual(commit,'8623e490a8773fcb6c10f424cebbdb0ac44e88ea')
            p=json.loads(f.read('Retro64/optimization/fbconv051.json'))
            self.assertEqual(p['commit'],commit)
            self.assertFalse(any(n.lower().endswith(('.z64','.n64','.v64','.so')) for n in f.namelist()))
        script=(ROOT/'scripts/build-retro64.sh').read_text()
        self.assertIn('--target candidate-fbconv',script)
        self.assertIn('retro64_fbconv_libretro.so',script)
        self.assertIn('fbconv051_patch_sha256',script)

    def test_default_alternative_and_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); choices=root/'emulators.json'; cfg=root/'retroarch.cfg'
            cfg.write_text('savestate_auto_save = "true"\n')
            selected=em.read_choices(choices)
            self.assertEqual(selected['N64'],'mupen64plus_next')
            self.assertEqual(em.allowed('N64'),('mupen64plus_next','parallel_n64','retro64_fbconv'))
            selected['N64']='retro64_fbconv';em.save_choices(choices,selected)
            core=root/'retro64_fbconv_libretro.so';core.touch();shutil.copy2(INFO,root/INFO.name)
            with patch.object(em,'INFO_DIR',root),patch.object(em,'config_path',return_value=choices),patch.object(em,'retroarch_config',return_value=cfg),patch.object(em,'core_path',return_value=core):
                self.assertEqual(em.game_args('N64','/test/my game.z64')[-2:],[str(core),'/test/my game.z64'])

    def test_retro64_options_and_isolation(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{'HOME':h,'XDG_CONFIG_HOME':h+'/config'}):
            profiles.atomic(profiles.base()/'n64-resolution','320x240\n')
            original=profiles.data_root(profiles.active())/'States'/'Mupen64Plus-Next'
            original.mkdir(parents=True)
            keep=original/'test.state.auto';keep.write_text('untouched')
            p=perf.LaunchProfile('N64',core='retro64_fbconv_libretro')
            self.assertEqual(p.core_options['mupen64plus-43screensize'],'320x240')
            self.assertTrue(p.values['savestate_directory'].endswith('/States/Retro64-0.5.1'))
            self.assertTrue(p.values['savefile_directory'].endswith('/Saves/Retro64-0.5.1'))
            try:
                args=p.prepare(['retroarch','--config','config','--fullscreen','-L','test.so','game.z64'])
                self.assertIn('--appendconfig',args)
                self.assertTrue(Path(p.values['savestate_directory']).is_dir())
                self.assertTrue(Path(p.values['savefile_directory']).is_dir())
                self.assertEqual(keep.read_text(),'untouched')
            finally:p.close()

    def test_deb_contains_new_core_and_info(self):
        # Real Debian package assembly; synthetic payload to avoid network/GPU.
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);root=base/'root';out=base/'out'
            paths=['usr/local/bin/retrolinux-menu','usr/local/bin/retrolinux-emulators','usr/lib/retrolinux/cores/retro64_fbconv_libretro.so','opt/retrolinux/modern/test']
            for rel in paths:
                p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('synthetic')
            info=root/'usr/share/libretro/info'/INFO.name
            info.parent.mkdir(parents=True);shutil.copy2(INFO,info)
            env=dict(os.environ,RETROLINUX_PACKAGE_VERSION='0.1.13.5+99')
            r=subprocess.run([sys.executable,str(ROOT/'scripts/build-packages.py'),str(root),str(out)],env=env,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            m=json.loads((out/'manifest.json').read_text())
            c=next(x for x in m['components'] if x['name']=='cores');f=out/c['file']
            self.assertEqual(c['sha256'],hashlib.sha256(f.read_bytes()).hexdigest())
            unpacked=base/'unpacked'
            subprocess.run(['dpkg-deb','-x',str(f),str(unpacked)],check=True)
            self.assertTrue((unpacked/paths[2]).is_file())
            self.assertEqual((unpacked/'usr/share/libretro/info'/INFO.name).read_bytes(),INFO.read_bytes())

    def test_marquee_timing_native_cpp(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);p=base/'test.cpp';exe=base/'test'
            p.write_text("""#include "marquee.hpp"
#include <cassert>
int main(){
 assert(marquee::offset(150,0)==0);
 assert(marquee::offset(150,649)==0);
 assert(marquee::offset(150,1650)==48);
 assert(marquee::offset(150,3775)==150);
 assert(marquee::offset(150,4425)==150);
 assert(marquee::offset(150,5425)==102);
 assert(marquee::offset(150,7550)==0);
 for(unsigned n=0;n<10000;n++){int x=marquee::offset(19,n);assert(x>=0&&x<=19);assert(marquee::offset(0,n)==0);}
}
""")
            subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(ROOT/'src'),str(p),'-o',str(exe)],check=True)
            subprocess.run([str(exe)],check=True)

if __name__=='__main__':unittest.main(verbosity=2)
