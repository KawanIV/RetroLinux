import contextlib, io, runpy, sys, unittest, subprocess
from pathlib import Path
from unittest.mock import patch
BIN=Path(__file__).resolve().parents[1]/'config/includes.chroot/usr/local/bin'
sys.path.insert(0,str(BIN))
native=runpy.run_path(str(BIN/'retrolinux-native'))
g=native['rows'].__globals__

def capture(page,refresh=False):
    out=io.StringIO()
    with contextlib.redirect_stdout(out):native['rows'](page,refresh)
    return [line.split('\t') for line in out.getvalue().splitlines()]
class NetworkSignal(unittest.TestCase):
    def test_wifi_status_sort_and_actual_refresh(self):
        seen=[]
        def command(*a,**kw):
            seen.append(a)
            return 'enabled' if a[1]=='radio' else ':Weak:20:WPA2\n*:Home:65:WPA2\n:Home:90:WPA2\n:Strong\\:office:82:--\n:Unknown:--:WPA3'
        with patch.dict(g,command=command):
            rows=capture('nm-connection-editor',True)
            self.assertEqual(seen[1][-1],'yes')
            self.assertEqual(rows[1][:3],['refresh','Atualizar redes','Buscar'])
            self.assertEqual([r[1] for r in rows[2:]],['Home','Strong:office','Weak','Unknown'])
            self.assertIn('65%',rows[2][2]);self.assertIn('Conectado',rows[2][2])
            self.assertEqual(rows[3][0],'wifi:Strong:office');self.assertEqual(rows[3][4],'')
            self.assertEqual(rows[4][4],'secret');self.assertEqual(rows[5][2],'Sem leitura')
            capture('nm-connection-editor')
            self.assertEqual(seen[-1][-1],'no')
    def test_wifi_connection_keeps_password_off_argv(self):
        out=io.StringIO()
        password="fixture-password"
        with patch("subprocess.run",return_value=subprocess.CompletedProcess([],0,"","")) as run,contextlib.redirect_stdout(out):
            native["act"]("nm-connection-editor","wifi:Home",password)
        args=run.call_args.args[0]
        self.assertNotIn(password,args)
        self.assertIn("--ask",args)
        self.assertEqual(run.call_args.kwargs["input"],password+"\n")
        self.assertGreaterEqual(run.call_args.kwargs["timeout"],60)
        self.assertIn("wifi-success",out.getvalue())
        self.assertNotIn(password,out.getvalue())
    def test_wifi_timeout_checks_actual_connection(self):
        out=io.StringIO()
        with patch("subprocess.run",side_effect=subprocess.TimeoutExpired("nmcli",70)),patch.dict(g,command=lambda *a,**kw:"*:Home"),contextlib.redirect_stdout(out):
            native["act"]("nm-connection-editor","wifi:Home","test")
        self.assertIn("wifi-success",out.getvalue())
        out=io.StringIO()
        with patch("subprocess.run",side_effect=subprocess.TimeoutExpired("nmcli",70)),patch.dict(g,command=lambda *a,**kw:":Home"),contextlib.redirect_stdout(out):
            native["act"]("nm-connection-editor","wifi:Home","test")
        self.assertIn("wifi-failure",out.getvalue())
    def test_wifi_escaped_backslash_and_colon(self):
        self.assertEqual(native['split_nmcli'](r':A\\B\:C:50:WPA2'),['','A\\B:C','50','WPA2'])
    def test_wifi_disabled(self):
        with patch.dict(g,command=lambda *a,**kw:'disabled'):
            rows=capture('nm-connection-editor',True)
            self.assertEqual(rows[0][2],'Desativado');self.assertEqual(rows[-1][1],'Wi-Fi desligado')
    def test_bt_signal_not_fabricated(self):
        devices=[('AA:BB:CC:DD:EE:01','Sem sinal',None,False,True),('AA:BB:CC:DD:EE:02','Controle',-52,True,True),('AA:BB:CC:DD:EE:03','Fone',-92,False,False)]
        calls=[]
        def snapshot(refresh):calls.append(refresh);return devices,True,True
        with patch.dict(g,bluetooth_snapshot=snapshot):
            rows=capture('blueman-manager',True)
        self.assertEqual(calls,[True]);self.assertEqual(rows[1][:3],['scan','Atualizar dispositivos','Buscar'])
        self.assertIn('-52 dBm',rows[2][2]);self.assertIn('Conectado',rows[2][2]);self.assertIn('Fraco',rows[3][3]);self.assertEqual(rows[4][2],'Sem leitura')
    def test_bt_no_adapter(self):
        with patch.dict(g,bluetooth_snapshot=lambda refresh:([],False,False)):
            self.assertEqual(capture('blueman-manager')[-1][1],'Adaptador não encontrado')
    def test_bt_failure_retains_refresh(self):
        def fail(*a,**kw):raise RuntimeError('missing')
        with patch.dict(g,bluetooth_snapshot=fail,command=fail):
            rows=capture('blueman-manager',True)
            self.assertEqual(rows[1][0],'scan');self.assertEqual(rows[-1][1],'Busca indisponível')
if __name__=='__main__':unittest.main()
