import runpy,sys,tempfile,unittest
import xml.etree.ElementTree as ET
from unittest.mock import Mock
from pathlib import Path
BIN=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(BIN))
media=runpy.run_path(str(BIN/"retrolinux-media-key"))
theme=runpy.run_path(str(BIN/"retrolinux-window-theme"))
class Media(unittest.TestCase):
    def test_openbox_preserves_nonmedia_and_is_idempotent(self):
        ns=theme["NS"];root=ET.fromstring(f'<openbox_config xmlns="{ns}"><keyboard><keybind key="W-e XF86AudioMute"><action name="Execute"><command>old</command></action></keybind><keybind key="A-F4"/></keyboard></openbox_config>')
        theme["media_bindings"](root);theme["media_bindings"](root)
        keys=[e.get("key") for e in root.findall(f".//{{{ns}}}keybind")]
        self.assertIn("W-e",keys);self.assertIn("A-F4",keys)
        for k in theme["MEDIA_KEYS"]:self.assertEqual(keys.count(k),1)
    def test_volume_capped(self):
        cmd=Mock(side_effect=lambda *a:"front-left: 65000 / 99% / 0 dB" if a[1]=="get-sink-volume" else "")
        self.assertTrue(media["audio"]("volume-up",cmd))
        cmd.assert_any_call("pactl","set-sink-volume","@DEFAULT_SINK@","+1%")
        cmd.assert_any_call("pactl","set-sink-mute","@DEFAULT_SINK@","0")
    def test_backlight_safe_minimum_and_no_external_display(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            self.assertFalse(media["brightness"]("brightness-down",Mock(),root))
            dev=root/"intel_backlight";dev.mkdir()
            for n,v in (("max_brightness","100"),("brightness","8"),("type","raw")):(dev/n).write_text(v)
            command=Mock(return_value="")
            self.assertTrue(media["brightness"]("brightness-down",command,root))
            self.assertEqual(command.call_args.args[-3:],("backlight","intel_backlight","5"))
    def test_mute(self):
        cmd=Mock(return_value="")
        self.assertTrue(media["audio"]("mic-mute",cmd))
        cmd.assert_called_once_with("pactl","set-source-mute","@DEFAULT_SOURCE@","toggle")
if __name__=="__main__":unittest.main()
