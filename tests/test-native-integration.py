import contextlib,io,os,runpy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
BIN=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(BIN))
import retrolinux_remote_menu as rm
import retrolinux_remote as remote
import retrolinux_profiles as p
class NativeIntegration(unittest.TestCase):
    def setUp(self):
        self.home=tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        env=patch.dict(os.environ,{"HOME":self.home.name});env.start();self.addCleanup(env.stop)
        self.native=runpy.run_path(str(BIN/"retrolinux-native"))
    def output(self,fn,*args):
        buf=io.StringIO()
        with contextlib.redirect_stdout(buf):fn(*args)
        return buf.getvalue()
    def test_remote_consent_and_history(self):
        with patch.object(rm,"spawn") as spawn,patch.object(remote,"check_connections") as check,patch.object(remote,"request") as req:
            self.assertIn("Nenhum diagnóstico",self.output(self.native["rows"],"remote-diagnostic"))
            self.assertIn("Desativado",self.output(self.native["rows"],"remote-advanced"))
            with self.assertRaises(RuntimeError):rm.act("send","yes")
            rm.act("test","")
            check.assert_called_once();req.assert_not_called()
            rm.act("enabled","true");self.assertTrue(remote.config()["enabled"]);spawn.assert_called_once()
            with patch.object(rm.full,"latest",return_value=None):
                with self.assertRaises(RuntimeError):rm.act("send","yes")
            with patch.object(rm.full,"latest",return_value={"id":"sample"}):rm.act("send","yes")
            req.assert_called_once_with("manual")
            rm.act("enabled","false");self.assertFalse(remote.config()["enabled"])
            remote.history("sent",target="relay")
            self.assertIn("sent",self.output(self.native["rows"],"remote-history"))
    def test_profile_rename_does_not_select(self):
        pid="a"*32
        p.atomic(p.profile(pid)/"name","Antigo\n")
        self.native["act"]("profile-edit:"+pid,"profile-name","Nome novo")
        self.assertEqual(p.read(p.profile(pid)/"name"),"Nome novo")
        self.assertEqual(p.active(),"default")
        with self.assertRaises(ValueError):self.native["act"]("profile-edit:"+pid,"profile-name","  ")
        self.assertIn("Nome novo",self.output(self.native["rows"],"profile-edit:"+pid))
    def test_boolean_display_and_current_selection(self):
        self.assertIn("\tAtivado\t",self.output(self.native["row"],"auto-import","Importar","true","","choice"))
        self.assertIn("\tDesativado\t",self.output(self.native["row"],"auto-import","Importar","false","","choice"))
        self.assertIn("option:true\tAtivado\tAtual",self.output(self.native["select_rows"],"retrolinux-art","auto-import"))
        self.assertIn("\ttrue\t",self.output(self.native["row"],"profile-name","Nome","true","","text"))
    def test_choice_labels_and_current_selection(self):
        for page,key,label in (("retrolinux-personalizar","theme","Horizonte"),("retrolinux-personalizar","ui-mode","Automático"),("game-video","game-display","Proporção original"),("game-video","n64-resolution","Automática (320 × 240 no legado)")):
            self.assertIn(label,self.output(self.native["rows"],page))
            result=self.output(self.native["select_rows"],page,key)
            self.assertTrue(any(line.split("\t")[1:3]==[label,"Atual"] for line in result.splitlines()),result)
        self.assertIn("70%",self.output(self.native["rows"],"retrolinux-personalizar"))
    def test_display_layout_current_selection(self):
        import retrolinux_r12 as r12
        screens=[dict(name="eDP-1",current="1366x768",primary=True,x=0,y=0,rotation="normal"),dict(name="HDMI-1",current="1920x1080",primary=False,x=1366,y=0,rotation="normal")]
        with patch.dict(self.native["rows"].__globals__,{"resolution":lambda:("eDP-1","1366x768",["1366x768"])}),patch.object(r12,"displays",return_value=screens):
            self.assertIn("option:extend\tEstender\tAtual",self.output(self.native["select_rows"],"arandr","display-layout"))
            screens[1]["x"]=0
            self.assertIn("option:mirror\tEspelhar\tAtual",self.output(self.native["select_rows"],"arandr","display-layout"))
            screens[0]["current"]=""
            self.assertIn("option:two\tSomente tela 2\tAtual",self.output(self.native["select_rows"],"arandr","display-layout"))
    def test_maintenance_pages_and_cancel(self):
        rows=self.output(self.native["rows"],"category-maintenance")
        self.assertIn("recovery\tBackup\tAbrir\t",rows)
        self.assertIn("recovery\tBackup\tAbrir\tCópias de segurança e modo seguro.\tpage",rows)
        with patch.object(rm.full,"collect") as collect:
            self.native["act"]("recovery","reset-preferences","cancel")
            collect.assert_not_called()
if __name__=="__main__":unittest.main()
