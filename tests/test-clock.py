import contextlib, io, runpy, sys, unittest
from pathlib import Path
from unittest.mock import Mock, patch
BIN=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(BIN))
mod=runpy.run_path(str(BIN/"retrolinux-native"))
g=mod["time_rows"].__globals__
class Clock(unittest.TestCase):
    def status(self,**kwargs):
        return {"Timezone":"America/Sao_Paulo","CanNTP":"yes","NTP":"yes","NTPSynchronized":"no",**kwargs}
    def output(self,status):
        o=io.StringIO()
        with patch.dict(g,{"time_status":Mock(return_value=status)}),contextlib.redirect_stdout(o):mod["time_rows"]()
        return o.getvalue()
    def test_waiting_vs_synchronized(self):
        self.assertIn("Aguardando rede/servidor",self.output(self.status()))
        self.assertIn("Sincronizado",self.output(self.status(NTPSynchronized="yes")))
        self.assertIn("Desativado",self.output(self.status(NTP="no")))
        self.assertIn("Indisponível",self.output(self.status(CanNTP="no",NTP="no")))
    def test_act_with_confirmation(self):
        call=Mock()
        with patch.dict(g,{"command":call,"time_status":Mock(return_value=self.status())}):
            mod["act"]("system-general","ntp","true")
            call.assert_called_once_with("timedatectl","--no-ask-password","set-ntp","true",timeout=20)
        with patch.dict(g,{"command":Mock(),"time_status":Mock(return_value=self.status(NTP="no"))}):
            with self.assertRaises(RuntimeError):mod["act"]("system-general","ntp","true")
    def test_invalid_value(self):
        with patch.dict(g,{"command":Mock()}) as m:
            with self.assertRaises(RuntimeError):mod["act"]("system-general","ntp","invalid")
            m["command"].assert_not_called()
if __name__=="__main__":unittest.main()
