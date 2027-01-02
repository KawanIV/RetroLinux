#!/usr/bin/python3
"""Backend regression coverage for R13.6; no real reset, display or reboot."""
import contextlib,io,json,os,runpy,sys,tempfile,unittest,xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch,Mock
BIN=Path(__file__).resolve().parents[1]/'config/includes.chroot/usr/local/bin'
sys.path.insert(0,str(BIN))
import retrolinux_profiles as p
import retrolinux_r136 as s
import retrolinux_performance as perf
import retrolinux_r12 as r12
import retrolinux_hud as hud
import retrolinux_categories as cats

class R136(unittest.TestCase):
    def setUp(self):
        h=tempfile.TemporaryDirectory();self.addCleanup(h.cleanup)
        self.home=Path(h.name);env=patch.dict(os.environ,{'HOME':h.name});env.start();self.addCleanup(env.stop)
        self.native=runpy.run_path(str(BIN/'retrolinux-native'))
    def output(self,fn,*args):
        f=io.StringIO()
        with contextlib.redirect_stdout(f):fn(*args)
        return [line.split('\t') for line in f.getvalue().splitlines()]
    def test_hierarchy(self):
        out=self.output(self.native['rows'],'category-system')
        self.assertEqual([r[0] for r in out],['system-info','system-general','retrolinux-performance','advanced-settings','reset-defaults'])
        self.assertEqual([r[2] for r in out],['']*5)
        self.assertEqual(out[-1][-1],'confirm')
        self.assertEqual([r[0] for r in self.output(self.native['rows'],'system-info')],['','','retrolinux-hardware','storage'])
        self.assertEqual([r[0] for r in self.output(self.native['rows'],'category-av')],['arandr','pavucontrol','game-video'])
        self.assertIn('fps-meter',[r[0] for r in self.output(self.native['rows'],'category-games')])
    def test_preferences_terminal_and_reset(self):
        for k in ('terminal-enabled','battery-visible','suspend-enabled'):
            rows=self.output(self.native['rows'],'advanced-settings')
            self.assertEqual(next(r[2] for r in rows if r[0]==k),'Não')
            with patch.object(s.shutil,'which',return_value='/usr/bin/xterm'):
                self.native['act']('advanced-settings',k,'true')
            self.assertEqual(p.read(p.base()/k),'true')
            self.assertIn(['option:true','Sim','Atual'],[r[:3] for r in self.output(self.native['select_rows'],'advanced-settings',k)])
        self.assertIn('Ctrl+Alt+T',next(r[3] for r in rows if r[0]=='terminal-enabled'))
        keep=self.home/'RetroLinux/Saves/a.srm';p.atomic(keep,'save')
        self.native['act']('category-system','reset-defaults','cancel')
        self.assertEqual(p.read(p.base()/'terminal-enabled'),'true')
        self.native['act']('category-system','reset-defaults','yes')
        self.assertEqual(p.read(p.base()/'terminal-enabled'),'false')
        self.assertEqual(keep.read_text(),'save')
        wm=runpy.run_path(str(BIN/'retrolinux-window-theme'));ns=wm['NS']
        root=ET.fromstring(f'<openbox_config xmlns="{ns}"><keyboard><keybind key="C-A-t A-F4"/></keyboard></openbox_config>')
        wm['media_bindings'](root);wm['media_bindings'](root)
        bind=[e for e in root.findall(f'.//{{{ns}}}keybind') if e.get('key')=='C-A-t']
        self.assertEqual(len(bind),1)
        self.assertEqual(bind[0].find(f'.//{{{ns}}}command').text,'/usr/local/bin/retrolinux-terminal')
    def test_factory_sandbox_and_refusal(self):
        keep=self.home/'Documents'/'keep';p.atomic(keep,'personal')
        p.atomic(self.home/'RetroLinux/States/save','state')
        foreign=self.home/'external';foreign.mkdir();p.atomic(foreign/'keep','other')
        (p.base()).parent.mkdir(parents=True,exist_ok=True)
        p.base().symlink_to(foreign,target_is_directory=True)
        with self.assertRaises(ValueError):s.factory_reset(self.home)
        self.assertTrue((self.home/'RetroLinux/States/save').exists())
        p.base().unlink();p.atomic(p.base()/'profile','user')
        s.factory_reset(self.home)
        self.assertFalse((self.home/'RetroLinux/States/save').exists())
        self.assertFalse((p.base()/'profile').exists())
        self.assertTrue((p.base()/'first-run-pending').exists())
        self.assertEqual(keep.read_text(),'personal')
        self.assertEqual((foreign/'keep').read_text(),'other')
        with patch.object(p,'is_live_boot',return_value=True):
            with self.assertRaises(ValueError):s.act('advanced-settings','factory-reset','yes',Mock())
    def test_scales_priority(self):
        self.native['act']('game-video','game-display','stretch')
        self.native['act']('scale:N64','console-scale','integer')
        self.assertEqual(perf.resolve_display('NES'),'stretch')
        self.assertEqual(perf.resolve_display('N64'),'integer')
        self.assertEqual(perf.launch_tuning('N64')['video_scale_integer'],'true')
        perf.save_game_option(p.key('N64','test.z64'),'display','original')
        v=perf.launch_tuning('N64','test.z64')
        self.assertEqual(v['video_force_aspect'],'true')
        self.assertEqual(v['video_scale_integer'],'false')
        self.assertEqual(v['aspect_ratio_index'],'22')
        self.assertEqual(len(self.output(self.native['rows'],'game-video')),11)
    def test_hardware_group_and_real_driver(self):
        def run(*args,**kwargs):
            if 'lscpu' in args:return '{"lscpu":[{"field":"Model name:","data":"TestCPU"}]}'
            if 'lspci' in args:return '00:02.0 VGA compatible controller: Test GPU\n\tKernel driver in use: i915\n00:14.0 USB controller: Test USB\n\tKernel driver in use: xhci_hcd\n'
            return '{}'
        rows=[];s.hardware_rows(lambda *a:rows.append(a),run)
        self.assertEqual([r[0] for r in rows if r[4]=='group'],['group:hw','group:sw'])
        self.assertTrue(any(r[1:3]==('Vídeo','i915') for r in rows))
        self.assertTrue(any(r[1:3]==('Controlador USB','xhci_hcd') for r in rows))
    def test_display_audio(self):
        ds=[dict(name='TV',primary=True,current='1920x1080',rate='60.00',rotation='normal',x=0,y=0,modes={'1920x1080':['60.00'],'1280x720':['60.00']})]
        with patch.object(r12,'displays',return_value=ds):
            self.assertIn(['option:1920x1080','1920x1080','Atual'],[r[:3] for r in self.output(self.native['select_rows'],'arandr','screen-mode')])
        self.assertEqual(r12.DISPLAY_TIMEOUT,10)
        with patch.object(r12,'command') as cmd,patch.object(r12.subprocess,'Popen') as spawn:
            r12.apply_display(['--output','TV','--mode','1280x720'],ds)
            spawn.assert_called_once();self.assertTrue(r12.pending_path().is_file())
            r12.return_display();self.assertFalse(r12.pending_path().exists())
            self.assertEqual(cmd.call_args.args,('xrandr',*r12.snapshot(ds)))
        cmd=Mock(side_effect=lambda *a,**k:'sink1' if 'get-default-sink' in a else '[{"name":"sink1","description":"TV HDMI"}]' if 'sinks' in a else '')
        self.assertEqual(s.sinks(cmd),('sink1',[('sink1','TV HDMI')]))
        self.assertEqual(len(s.options('pavucontrol','volume',cmd)),101)
    def test_hud_real_delta_and_off(self):
        a=[0]*20;b=a.copy();b[3]=60;b[4]=1000000000
        self.assertEqual(hud.frame_delta(a,b)[0],60.);self.assertAlmostEqual(hud.frame_delta(a,b)[1],1000/60)
        self.assertEqual(hud.frame_delta(b,b),(None,None))
        with patch.object(hud.subprocess,'Popen') as spawn:
            self.assertIsNone(hud.start_hud(Mock()));spawn.assert_not_called()
        self.native['act']('fps-meter','hud-enabled','true')
        self.native['act']('fps-meter','hud-interval','0.5')
        self.assertTrue(hud.hud_enabled())
        self.assertIn(['option:0.5','0,5 s','Atual'],[r[:3] for r in self.output(self.native['select_rows'],'fps-meter','hud-interval')])
if __name__=='__main__':unittest.main()
