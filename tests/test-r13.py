"""R13: exercise the real native proxy through libretro ABI, no ROM or account."""
import ctypes as c, importlib.machinery, importlib.util, json, os, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/'config/includes.chroot/usr/local/bin'
sys.path.insert(0,str(BIN))
import retrolinux_frame_meter as fm
import retrolinux_remote as remote
import retrolinux_profiles as p
import retrolinux_performance as perf
import retrolinux_log as log
class Geometry(c.Structure):
    _fields_=[('w',c.c_uint),('h',c.c_uint),('mw',c.c_uint),('mh',c.c_uint),('aspect',c.c_float)]
class Timing(c.Structure):
    _fields_=[('fps',c.c_double),('rate',c.c_double)]
class AV(c.Structure):
    _fields_=[('geometry',Geometry),('timing',Timing)]
class R13(unittest.TestCase):
    def test_native_proxy_report(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{'HOME':t}):
            root=Path(t);real=root/'fixture_libretro.so';shim=root/'meter.so'
            for src,dst in [(ROOT/'tests/fixtures/r13_core.c',real),(ROOT/'src/libretro_meter.c',shim)]:
                subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',str(src),'-ldl','-o',str(dst)],check=True)
            meter=fm.FrameMeter('NES',shim);args=meter.prepare(['retroarch','-L',str(real)],os.environ)
            try:
                self.assertNotEqual(args[-1],str(real));self.assertEqual(Path(args[-1]).name,real.name)
                lib=c.CDLL(args[-1]);lib.retro_api_version.restype=c.c_uint
                self.assertEqual(lib.retro_api_version(),1)
                @c.CFUNCTYPE(c.c_bool,c.c_uint,c.c_void_p)
                def env(cmd,data):return True
                frames=[]
                @c.CFUNCTYPE(None,c.c_void_p,c.c_uint,c.c_uint,c.c_size_t)
                def video(data,w,h,pitch):frames.append(bool(data))
                @c.CFUNCTYPE(c.c_size_t,c.c_void_p,c.c_size_t)
                def batch(data,n):return n-1
                lib.retro_set_environment(env);lib.retro_set_video_refresh(video);lib.retro_set_audio_sample_batch(batch)
                lib.retro_init();av=AV();lib.retro_get_system_av_info(c.byref(av))
                for i in range(124):
                    lib.retro_run();time.sleep(.011 if i%20 else .024)
                time.sleep(.51);lib.retro_run()
                value=c.c_uint();lib.retro_serialize.argtypes=[c.c_void_p,c.c_size_t];lib.retro_serialize.restype=c.c_bool
                self.assertTrue(lib.retro_serialize(c.byref(value),c.sizeof(value)));self.assertEqual(value.value,125)
                lib.retro_deinit()
                result=meter.emit(final=True)
                self.assertEqual(result['fps_status'],'available');self.assertEqual(result['run_frames'],125)
                self.assertEqual(result['video_callbacks'],125);self.assertEqual(result['duplicate_callbacks'],frames.count(False))
                self.assertEqual(result['audio_frames'],500);self.assertEqual(result['audio_short_writes'],125)
                self.assertEqual(result['target_fps'],60);self.assertEqual(result['long_gaps'],1)
                self.assertGreater(result['game_fps'],0);self.assertIn('game_fps_1pct_low',result);self.assertIn('game_fps_min',result)
                self.assertEqual(result['dropped_frames_status'],'unavailable')
                data=remote.report('manual')
                ev=[e for e in data['events'] if e['event']=='video_summary'][-1]
                self.assertEqual(ev['game_fps'],result['game_fps']);self.assertEqual(ev['metric_source'],'libretro_run')
                self.assertEqual(data['system_release'],'R13');self.assertNotIn('game',ev)
                # Real collected event, not a hand-written JSON value, survives export.
                dest=root/'report.zip';log.export(dest,'R13 fixture',extra={'relatorio.json':data})
                import zipfile
                with zipfile.ZipFile(dest) as z:self.assertEqual(json.loads(z.read('relatorio.json'))['events'][-1]['event'],'video_summary')
                if shutil.which('node'):
                    wire=root/'wire.json';wire.write_text(json.dumps(data))
                    subprocess.run(['node',str(ROOT/'tests/test-report-relay.js'),str(wire)],check=True)
                print('Real fixture telemetry:',json.dumps(result,sort_keys=True))
            finally:meter.close()
    def test_missing_meter_fails_open(self):
        m=fm.FrameMeter('N64','/nonexistent');args=['retroarch','-L','real.so']
        self.assertEqual(m.prepare(args,{}),args);self.assertEqual(m.status,'unavailable')
    def test_n64_profiles(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{'HOME':h}):
            p.atomic(p.base()/'performance','legacy')
            m=perf.LaunchProfile('N64',core='mupen64plus_next_libretro')
            self.assertEqual(m.core_options['mupen64plus-43screensize'],'320x240')
            q=perf.LaunchProfile('N64',core='parallel_n64_libretro')
            self.assertEqual(q.core_options,{'parallel-n64-screensize':'320x240','parallel-n64-gfxplugin':'glide64'})
            p.atomic(p.base()/'n64-renderer','rice');p.atomic(p.base()/'n64-resolution','core-default')
            q=perf.LaunchProfile('N64',core='parallel_n64_libretro')
            self.assertEqual(q.core_options,{'parallel-n64-gfxplugin':'rice'})
            self.assertEqual(p.read(p.base()/'n64-resolution'),'core-default')
    def test_browser_pressure(self):
        from retrolinux_browser_policy import pressure_status
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);m=d/'meminfo';m.write_text('MemTotal: 1024000 kB\nMemAvailable: 512000 kB\n')
            self.assertEqual(pressure_status(d,m),(True,False))
            (d/'Downloads').mkdir();(d/'Downloads/game.part').touch()
            self.assertEqual(pressure_status(d,m),(True,True))
            m.write_text('MemTotal: 8192000 kB\nMemAvailable: 6000000 kB\n')
            self.assertEqual(pressure_status(d,m),(False,False))
    @unittest.skipUnless(shutil.which('gpg') and shutil.which('gpgv'),'GPG/gpgv unavailable')
    def test_signed_update_rejects_tamper(self):
        mod=ROOT/'config/includes.chroot/usr/local/libexec/retrolinux-update'
        loader=importlib.machinery.SourceFileLoader('r13_updater',str(mod))
        spec=importlib.util.spec_from_loader(loader.name,loader);u=importlib.util.module_from_spec(spec);loader.exec_module(u)
        with tempfile.TemporaryDirectory() as h:
            root=Path(h);g=root/'gpg';g.mkdir(mode=0o700);source=root/'source';source.mkdir();stage=root/'stage';stage.mkdir()
            env={**os.environ,'GNUPGHOME':str(g)}
            def gpg(*args):return subprocess.run(['gpg','--batch','--pinentry-mode','loopback',*args],env=env,check=True,capture_output=True)
            gpg('--passphrase','','--quick-generate-key','RetroLinux fixture <fixture@example.invalid>','ed25519','sign','1d')
            key=root/'public.gpg';key.write_bytes(gpg('--export').stdout)
            version='0.1.13.0+1';m={'schema':1,'version':version,'components':[{'name':n,'package':'retrolinux-'+n,'file':f'retrolinux-{n}_{version}_amd64.deb','sha256':'a'*64,'content':'b'*64,'size':100} for n in sorted(u.NAMES)]}
            manifest=source/'manifest.json';manifest.write_text(json.dumps(m));gpg('--detach-sign','--output',str(source/'manifest.json.sig'),str(manifest))
            def copy(_base,name,dst,_limit):shutil.copyfile(source/name,dst)
            with patch.object(u,'KEY',key),patch.object(u,'download',copy):
                self.assertEqual(u.manifest('unused',stage),m)
                manifest.write_text(json.dumps({**m,'version':'0.1.13.0+2'}))
                with self.assertRaises(subprocess.CalledProcessError):u.manifest('unused',stage)
    def test_package_digest_and_incremental_update(self):
        from unittest.mock import Mock
        loader=importlib.machinery.SourceFileLoader('r13_updater_test',str(ROOT/'config/includes.chroot/usr/local/libexec/retrolinux-update'))
        spec=importlib.util.spec_from_loader(loader.name,loader);u=importlib.util.module_from_spec(spec);loader.exec_module(u)
        with tempfile.TemporaryDirectory() as h:
            root=Path(h);mark=root/'components';mark.mkdir()
            (mark/'tools').write_text('a'*64)
            (mark/'interface').write_text('b'*64)
            m={'version':'0.1.13.0','components':[{'name':'tools','package':'retrolinux-tools','content':'a'*64},{'name':'interface','package':'retrolinux-interface','content':'c'*64}]}
            original=u.subprocess.run
            def installed(*args,**kw):
                if args[0][0]=='dpkg-query':return subprocess.CompletedProcess(args[0],0,'0.1.12.7','')
                return original(*args,**kw)
            with patch.object(u,'MARK',mark),patch.object(u.subprocess,'run',installed):
                self.assertEqual([e['name'] for e in u.changes(m)],['interface'])
                with self.assertRaises(ValueError):u.changes({**m,'version':'0.1.12.6'})
            pkg=root/'pkg.deb';pkg.write_bytes(b'test package')
            row={'file':pkg.name,'size':pkg.stat().st_size,'sha256':u.digest(pkg),'package':'retrolinux-tools'}
            with patch.object(u,'run',side_effect=lambda *a,**kw:{'Package':'retrolinux-tools','Version':'0.1.13.0','Architecture':'amd64'}[a[-1]]):
                u.verify_download(pkg,row,'0.1.13.0')
                pkg.write_bytes(b'test packagE')
                with self.assertRaises(ValueError):u.verify_download(pkg,row,'0.1.13.0')
if __name__=='__main__':unittest.main()
