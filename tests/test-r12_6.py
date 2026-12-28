"""R12.6 scenario tests against production backends; no real accounts, ROMs or network."""
import contextlib,io,json,os,runpy,sys,tempfile,time,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
BIN=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(BIN))
import retrolinux_downloads as dl
import retrolinux_profiles as p
import retrolinux_r125 as r
import retrolinux_ra as ra
import retrolinux_import as imp
import retrolinux_r12 as slots
import retrolinux_remote_menu as rm
import retrolinux_remote as remote

class R126(unittest.TestCase):
    def setUp(self):
        self.home=tempfile.TemporaryDirectory();self.addCleanup(self.home.cleanup)
        env=patch.dict(os.environ,{"HOME":self.home.name});env.start();self.addCleanup(env.stop)
        self.native=runpy.run_path(str(BIN/"retrolinux-native"))
    def rows(self,page):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):self.native["rows"](page)
        return [x.split("\t") for x in out.getvalue().splitlines()]
    def test_two_simultaneous_downloads(self):
        now=[1.];clock=lambda:now[0]
        a=dl.Transfer("A.zip",clock);b=dl.Transfer("B.zip",clock);now[0]=3.
        a.update(.8,8192);b.update(.2,1024)
        self.assertEqual((a.fraction,b.fraction),(.8,.2));self.assertGreater(a.speed,b.speed)
        self.assertTrue(a.finish("complete"));self.assertFalse(a.finish("failed"))
        self.assertEqual(b.state,"active");now[0]=6.;b.update(.3,3000)
        records={x["name"]:x for x in dl.entries(now=time.time()+60,alive=lambda pid:True)}
        self.assertEqual(records["B.zip"]["state"],"active");self.assertEqual(records["A.zip"]["state"],"complete")
        b.finish("cancelled");self.assertEqual({x["state"] for x in dl.entries()},{"complete","cancelled"})
    def test_dead_webkit_process(self):
        dl.Transfer("Arquivo")
        self.assertEqual(dl.entries(alive=lambda pid:False)[0]["state"],"failed")
    def test_profile_independent_ra(self):
        pid=p.create("Player 2",select_profile=False);slots.assign_profile(1,pid)
        self.assertEqual(p.active(),"default")
        r.act("ra:"+pid,"username","PlayerTwo")
        self.assertEqual(r.verify_account("secret",lambda *a:{"Success":True,"Token":"test_token_123","User":"PlayerTwo"},pid),"Conta conectada e conquistas ativadas.")
        self.assertEqual(p.settings(p.retroarch_config(pid))["cheevos_enable"],"true")
        self.assertNotEqual(p.settings(p.retroarch_config()).get("cheevos_enable"),"true")
        self.assertEqual([x[1] for x in self.rows("ra:"+pid)],["Usuário","Senha","Hardcore","Conquistas"])
        self.assertNotIn("test_token_123",str(self.rows("ra:"+pid)))
        r.act("ra:"+pid,"hardcore","true");self.assertEqual(p.settings(p.retroarch_config(pid))["cheevos_hardcore_mode_enable"],"true")
        self.assertEqual(p.active(),"default")
        self.assertIn("Emblema",str(self.rows("profile-edit:"+pid)))
    def test_game_achievements_both_states(self):
        pid="default";r.act("ra:"+pid,"username","PlayerOne")
        r.verify_account("secret",lambda *a:{"Success":True,"Token":"test_token_123","User":"PlayerOne"},pid)
        def mock(_pid,endpoint,**args):
            if endpoint=="allprogress":return {"Response":{"1":{"Achievements":2,"Unlocked":1,"UnlockedHardcore":0}} if args["c"]==7 else {}}
            if endpoint=="gameinfolist":return {"Response":[{"ID":1,"Title":"Jogo fictício","ImageIcon":""}]}
            if endpoint=="login2":return {"Score":5,"SoftcoreScore":0}
            if endpoint=="achievementsets":return {"GameId":1,"Title":"Jogo fictício","ConsoleId":7,"Sets":[{"GameId":1,"Title":"Principal","Achievements":[{"ID":1,"Title":"Primeira","Description":"Teste","Points":5,"Flags":3},{"ID":2,"Title":"Segunda","Description":"Teste","Points":10,"Flags":3}]}]}
            if endpoint=="unlocks":return {"UserUnlocks":[1] if args["h"]==0 else []}
            raise AssertionError(endpoint)
        ra.games(pid,mock)
        ra.detail(pid,1,mock)
        rows=self.rows("ra-game:default:1")
        self.assertIn("Desbloqueada",str(rows));self.assertIn("Bloqueada",str(rows))
        r.act("ra:default","username","OutraConta")
        self.assertFalse(ra.cached(pid,"ra-games.json"))
    def test_bios_direct_and_zip_and_duplicates(self):
        path=imp.downloads();path.mkdir(parents=True)
        fixture=path/"scph5501.bin";fixture.write_bytes(b"\0"*524288)
        self.assertIn("BIOS importada",imp.prepare(fixture)[0]);self.assertTrue(fixture.exists())
        self.assertEqual((imp.root()/"BIOS"/fixture.name).stat().st_size,524288);self.assertFalse(imp.pending(True))
        self.assertIn("já disponível",imp.prepare(fixture)[0])
        archive=path/"test.zip"
        with zipfile.ZipFile(archive,"w") as z:z.writestr("firmware/bios_CD_U.bin",b"\0"*131072);z.writestr("game.nes",b"NES\x1a"+b"\0"*16)
        imp.prepare(archive);self.assertTrue((imp.root()/"BIOS/bios_CD_U.bin").exists());self.assertTrue((imp.root()/"Jogos/NES/game.nes").is_file())
        bad=path/"scph5500.bin";bad.write_bytes(b"bad");self.assertIn("incompatível",imp.prepare(bad)[0]);self.assertFalse((imp.root()/"BIOS"/bad.name).exists())
    def test_explicit_unknown_firmware(self):
        folder=imp.downloads();folder.mkdir(parents=True);f=folder/"unknown.rom";f.write_bytes(b"fixture")
        imp.prepare(f);job=imp.pending()[0];self.assertEqual(job["choices"],[])
        imp.resolve(job["id"],"BIOS");self.assertTrue((imp.root()/"BIOS/unknown.rom").exists())
    def test_diagnostics_consent_and_direct_action(self):
        rows=self.rows("retrolinux-diagnostics")
        self.assertEqual([x[1] for x in rows][:2],["Gerar diagnóstico completo","Enviar relatório"])
        with patch.object(rm.full,"latest",return_value={"id":"test","date":"hoje"}),patch.object(rm,"spawn"),patch.object(remote,"request") as req:
            self.assertIn("Autorizar envio",str(self.rows("remote-diagnostic")))
            with self.assertRaises(RuntimeError):rm.act("send","yes")
            rm.act("enabled","true")
            self.assertEqual(self.rows("retrolinux-diagnostics")[1][0],"send")
            self.native["act"]("retrolinux-diagnostics","send","yes");req.assert_called_once_with("manual")
    def test_all_category_pages_and_unavailable_hardware(self):
        import retrolinux_categories as cats
        pages=list(cats.CATEGORIES)+list(dict.fromkeys(k for items in cats.CATEGORIES.values() for k,_,_ in items if k not in cats.LAUNCH))+["profile-new","profile-edit:default","ra:default","ra-games:default","ra-advanced:default","retrolinux-diagnostics","diagnostic-advanced","remote-diagnostic","remote-advanced","remote-history","report-export"]
        for page in pages:
            with self.subTest(page=page):
                rows=self.rows(page)
                self.assertTrue(rows)
                self.assertTrue(all(len(x)==5 for x in rows))
        with patch.dict(self.native["rows"].__globals__,{"command":lambda *a,**k:(_ for _ in ()).throw(RuntimeError("offline"))}):
            self.assertIn("Vídeo indisponível",str(self.rows("arandr")))
            self.assertIn("Áudio indisponível",str(self.rows("pavucontrol")))
    def test_filter_telemetry_no_private_fields(self):
        item=remote.clean_record("interface",{"event":"download_complete","count":1,"filename":"secret","url":"https://secret"})
        self.assertEqual(item,{"channel":"interface","event":"download_complete","count":1})
        item=remote.clean_record("interface",{"event":"operacao","action":"keyboard_open","ms":0,"password":"secret"})
        self.assertEqual(item["action"],"keyboard_open");self.assertNotIn("password",item)
if __name__=="__main__":unittest.main()
