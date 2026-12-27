"""Exercise real quick-overlay functions with no display, no ROM or system writes."""
import ast,ctypes as C,os,runpy,sys,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
ROOT=Path(__file__).resolve().parents[1];BIN=ROOT/'config/includes.chroot/usr/local/bin'
sys.path.insert(0,str(BIN))
import retrolinux_session_metrics as metrics
import retrolinux_diagnostic_full as full
import retrolinux_remote as remote
def functions(names,g):
    code=ast.parse((BIN/'retrolinux-quick').read_text())
    fn=[n for n in code.body if isinstance(n,ast.FunctionDef) and n.name in names]
    exec(compile(ast.Module(body=fn,type_ignores=[]),'<actual quick helper>','exec'),g)
    return g
class R124(unittest.TestCase):
    def test_switch_even_with_modal(self):
        g=dict(opened=True,target_slot=0,modal=True,modal_kind="profile",closing=False,refresh_profile=Mock(),switch_tab=Mock(),switch=Mock(),animate=Mock())
        functions(['toggle'],g)
        for i in (1,2,3,0):
            g['toggle'](True,i)
            self.assertEqual(g['target_slot'],i)
            g['switch'].assert_called()
        self.assertEqual(g['refresh_profile'].call_count,4)
    def test_chord_priority_and_ownership(self):
        pressed=set()
        sdl=Mock();sdl.SDL_GameControllerGetButton.side_effect=lambda c,b:int((c,b) in pressed)
        sdl.SDL_GameControllerGetAxis.return_value=0;sdl.SDL_JoystickCurrentPowerLevel.return_value=3
        g=dict(os=SimpleNamespace(kill=Mock()),time=time,clock_text='',pid=10,display=None,key=0,C=C,oldkey=False,previous=set(),player_state=[],sdl_ok=True,sdl=sdl,pads={10:10,20:20,30:30,40:40},opened=True,pad_slots={10:0,20:1,30:2,40:3},association_art=[None]*4,modal=True,modal_kind='profile',target_slot=0,toggle=Mock(),redraw=Mock(),confirm_picker=Mock(),dismiss_picker=Mock(),move_picker=Mock())
        functions(['poll'],g)
        for ident,slot in ((20,1),(30,2),(40,3),(10,0)):
            pressed.clear();g['poll']();pressed.update(((ident,4),(ident,6)));g['poll']()
            g['toggle'].assert_called_with(True,slot)
            g['target_slot']=slot
        pressed.clear();g['poll']();pressed.add((20,0));g['poll']();g['confirm_picker'].assert_not_called()
        pressed.clear();g['poll']();pressed.add((10,0));g['poll']();g['confirm_picker'].assert_called_once()
    def test_exit_requires_confirmation(self):
        g=dict(modal=False,modal_kind="",picker_index=-1,animate=Mock(),dismiss_picker=Mock(),quit_game=Mock())
        functions(['ask_quit','confirm_picker','move_picker'],g);g['redraw']=Mock()
        g['ask_quit']();self.assertEqual(g['picker_index'],0);g['confirm_picker']();g['quit_game'].assert_not_called()
        g['ask_quit']();g['move_picker'](1);g['confirm_picker']();g['quit_game'].assert_called_once()
    def test_video_does_not_infer_fps(self):
        self.assertEqual(metrics.parse_video_line("refresh rate: 60 fps"),{})
        self.assertEqual(metrics.parse_video_line("Measured FPS: 43.25 average frame time: 23.8 ms"),{"game_fps":43.25,"game_frame_ms":23.8})
        self.assertEqual(metrics.parse_video_line("average FPS: 90000"),{})
    def test_session_sampling_and_privacy(self):
        self.assertGreater(metrics.process_sample(os.getpid())['rss_kib'],0)
        data=remote.clean_record('emuladores',{'event':'session_sample','game_fps':43.3,'gpu_engine_pct':21,'collection_ms':3,'rss_kib':500,'game':'private','password':'secret'})
        self.assertEqual(data['gpu_engine_pct'],21);self.assertNotIn('game',data);self.assertNotIn('password',data)
        tech=full.technical_snapshot({'sections':{'memory':{'MemTotal':100,'private':7},'network':[{'type':'wifi','state':'up','ssid':'secret'}],'cpu':{'temperatures_c':[42]}}})
        self.assertEqual(tech['metrics']['cpu.temperatures_c.0'],42)
        self.assertNotIn('private',str(tech));self.assertNotIn('secret',str(tech))
    def test_update_preflight(self):
        m=runpy.run_path(str(ROOT/'config/includes.chroot/usr/local/libexec/retrolinux-update'))
        scope=m['preflight'].__globals__
        with patch.dict(scope,{'run':Mock(return_value='Inst retrolinux-tools (1.2)')}):m['preflight'](['/tmp/test.deb'])
        for bad in ('Remv libc6','Inst unauthorized (1.0)','Purg retrolinux-tools'):
            with patch.dict(scope,{'run':Mock(return_value=bad)}):
                with self.assertRaises(ValueError):m['preflight'](['/tmp/test.deb'])
    def test_tab_geometry(self):
        self.assertEqual((409+3*154/2),640)
        source=(ROOT/'src/dashboard.hpp').read_text()
        self.assertIn('409+i*154',source)
        self.assertIn('radius<=21',source)
if __name__=='__main__':unittest.main()
