import ast
import ctypes as C
import time
import runpy
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
BIN=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
class InputHotfix(unittest.TestCase):
    def test_quick_poll_uses_emulator_pid_and_f10(self):
        # Execute the actual poll function independently of GTK/X server.
        tree=ast.parse((BIN/"retrolinux-quick").read_text())
        fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="poll")
        pressed=[True]
        def query(display,keys):
            if pressed[0]:keys[2]|=1<<4
        kill=Mock();toggle=Mock()
        sdl=Mock()
        sdl.SDL_GameControllerGetButton.return_value=0
        sdl.SDL_GameControllerGetAxis.return_value=0
        sdl.SDL_JoystickCurrentPowerLevel.return_value=3
        g={"os":SimpleNamespace(kill=kill),"time":time,"clock_text":"","pid":4711,"display":1,"key":20,"x":SimpleNamespace(XQueryKeymap=query),"C":C,"oldkey":False,"previous":set(),"player_state":[],"sdl_ok":True,"sdl":sdl,"pads":{7:8},"opened":True,"pad_slots":{7:0},"associations":["default","","",""],"association_art":[None]*4,"modal":False,"target_slot":0,"toggle":toggle,"redraw":Mock()}
        exec(compile(ast.Module(body=[fn],type_ignores=[]),"<poll>","exec"),g)
        self.assertTrue(g["poll"]());kill.assert_called_with(4711,0);toggle.assert_called_once_with()
        self.assertTrue(g["poll"]());toggle.assert_called_once()
        pressed[0]=False;g["poll"]()
        pressed[0]=True;g["poll"]();self.assertEqual(toggle.call_count,2)
        # When the overlay is open, reading player details must not overwrite PID.
        self.assertEqual(g["player_state"][0]["power"],3)
        self.assertEqual(g["pid"],4711)
        pressed[0]=False;g["poll"]()
        sdl.SDL_GameControllerGetButton.side_effect=lambda _,b:b==5
        g["poll"]();toggle.assert_called_with(False,0)
    def test_touchpad_only(self):
        m=runpy.run_path(str(BIN/"retrolinux-touchpad"))
        cmd=Mock(side_effect=lambda *a: ("Mouse id=8\nTouchpad id=12\nKeyboard id=9" if a[1]=="--list" else "\tlibinput Tapping Enabled (300): 0\n" if a[1]=="list-props" and a[2]=="12" else ""))
        m["configure"](cmd)
        commands=[c.args for c in cmd.call_args_list]
        self.assertIn(("xinput","set-prop","12","libinput Tapping Enabled","1"),commands)
        self.assertNotIn(("xinput","enable","8"),commands)
        self.assertNotIn(("xinput","enable","9"),commands)
if __name__=="__main__":unittest.main()
