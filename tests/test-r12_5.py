"""R12.5 regression cases; no network, actual local file operations in isolated home."""
import contextlib,io,os,runpy,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
BIN=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(BIN))
import retrolinux_r125 as r
import retrolinux_profiles as p
import retrolinux_r12 as slots
import retrolinux_participation as co
import retrolinux_import as imp
class R125(unittest.TestCase):
    def setUp(self):
        self.home=tempfile.TemporaryDirectory();self.addCleanup(self.home.cleanup)
        env=patch.dict(os.environ,{"HOME":self.home.name});env.start();self.addCleanup(env.stop)
        self.native=runpy.run_path(str(BIN/"retrolinux-native"))
    def rows(self,page):
        out=[]
        r.rows(page,lambda *x:out.append(x))
        return out
    def game(self):
        path=imp.root()/"Jogos"/"NES"/"test.nes";path.parent.mkdir(parents=True);path.write_bytes(b'NES\x1a')
        return path,p.key("NES",path)
    def test_verified_account_and_isolation(self):
        r.act("retrolinux-achievements","username","PlayerOne")
        self.assertIn("não autenticada",r.verify_account("password",lambda *x:{"Success":False}))
        self.assertNotEqual(p.settings(p.retroarch_config()).get("cheevos_enable"),"true")
        self.assertIn("conectada",r.verify_account("password",lambda *x:{"Success":True,"Token":"test_token_123","User":"PlayerOne"}))
        c=p.settings(p.retroarch_config());self.assertEqual(c["cheevos_enable"],"true");self.assertEqual(c["cheevos_password"],"")
        self.assertNotIn("test_token_123",str(self.rows("retrolinux-achievements")))
        other=p.create("P2");self.assertEqual(p.settings(p.retroarch_config())["cheevos_enable"],"false")
        p.select("default");r.act("retrolinux-achievements","logout","yes");self.assertEqual(p.settings(p.retroarch_config())["cheevos_token"],"")
    def test_offline_verification(self):
        r.act("retrolinux-achievements","username","PlayerOne")
        def fail(*_):raise OSError("network")
        self.assertIn("Não foi possível",r.verify_account("secret",fail))
        self.assertIn("Sem conexão",r.account_status())
    def test_game_context_and_save_isolation(self):
        game,key=self.game();page="game:"+key
        state=p.data_root()/"States"/"Core"/"test.state.auto";state.parent.mkdir(parents=True);state.write_bytes(b"state")
        self.assertIn("resume-game",[x[0] for x in self.rows(page)])
        r.act(page,"favorite-game","");self.assertIn(key,p.read(p.profile()/"favorites"))
        pid=p.create("Other");self.assertNotIn("resume-game",[x[0] for x in self.rows(page)])
        self.assertNotIn(key,p.read(p.profile()/"favorites"))
        with self.assertRaises(ValueError):r.game(p.key("NES",Path(self.home.name)/"outside.nes"))
    def test_save_restore_export_and_confirmation(self):
        folder=p.data_root()/"States"/"Core";folder.mkdir(parents=True)
        old=folder/"test.state1";old.write_bytes(b"old")
        auto=folder/"test.state.auto";auto.write_bytes(b"new")
        page=r.save_key("States",old)
        r.act(page,"restore-state","cancel");self.assertEqual(auto.read_bytes(),b"new")
        r.act(page,"restore-state","yes");self.assertEqual(auto.read_bytes(),b"old")
        self.assertTrue(any(f.read_bytes()==b"new" for f in imp.downloads().rglob("test.state.auto")))
        r.act(page,"export-save","");self.assertTrue(any(imp.downloads().rglob("test.state1")))
        with self.assertRaises(ValueError):r.act(page,"delete-save","")
        r.act(page,"delete-save","yes");self.assertFalse(old.exists())
    def test_downloads_and_safe_delete(self):
        imp.downloads().mkdir(parents=True)
        a=imp.downloads()/"document.txt";a.write_text("hi")
        partial=imp.downloads()/"test.nes.part";partial.write_bytes(b"partial")
        symlink=imp.downloads()/"link";symlink.symlink_to(a)
        rows=self.rows("downloads")
        self.assertIn("document.txt",str(rows));self.assertIn("Incompleto",str(rows));self.assertNotIn("download:link",str(rows))
        with self.assertRaises(ValueError):r.act("download:"+r.encode(partial.name),"delete-download","yes")
        with self.assertRaises(ValueError):r.secure(imp.downloads(),"../document.txt")
        r.act("download:"+r.encode(a.name),"delete-download","cancel");self.assertTrue(a.exists())
        r.act("download:"+r.encode(a.name),"delete-download","yes");self.assertFalse(a.exists())
    def test_player_exclusive_and_guest(self):
        pid=p.create("Second");p.select("default")
        slots.assign_profile(1,pid)
        with self.assertRaises(ValueError):slots.assign_profile(2,pid)
        slots.assign_profile(1,"");self.assertEqual(slots.slot_profiles(),["default","","",""])
        slots.assign_profile(3,pid);p.select(pid);self.assertEqual(slots.slot_profiles(),[pid,"","",""])
    def test_participants_do_not_share_owner_save(self):
        game,key=self.game();pid=p.create("P2");p.select("default")
        session=Path(self.home.name)/"participants.json"
        co.join(session,1,pid,now=100);co.join(session,1,pid,now=110);co.leave(session,1,now=160)
        co.finish(session,"default","NES",game,now=200)
        self.assertEqual(co.summary(pid),(1,60));self.assertEqual(p.history(pid),{})
        self.assertEqual(co.summary("default"),(0,0))
    def test_app_context(self):
        r.write_apps([["A","https://example.com","webkit","globe"],["B","https://example.org","firefox","folder"]])
        r.act("app:0","app-name","Test")
        r.act("app:0","move-app","down");self.assertEqual(r.apps()[1][0],"Test")
        r.act("app:1","app-icon","game");self.assertEqual(r.apps()[1][3],"game")
        with self.assertRaises(ValueError):r.act("app:1","app-url","file:///etc/passwd")
        r.act("app:1","remove-app","cancel");self.assertEqual(len(r.apps()),2)
        r.act("app:1","remove-app","yes");self.assertEqual(len(r.apps()),1)
    def test_native_public_routes(self):
        for page in ("downloads","storage","save-manager","players","controller-test","controller-calibration","first-setup","system-info","retrolinux-achievements"):
            with patch.object(r,"can_suspend",return_value=False):
                buf=io.StringIO()
                with contextlib.redirect_stdout(buf):self.native["rows"](page)
                self.assertTrue(buf.getvalue(),page)
    def test_calibration(self):
        r.act("controller-calibration","deadzone","30")
        self.assertEqual(p.settings(p.retroarch_config())["input_axis_threshold"],"0.3")
    def test_create_profile_for_p2_keeps_p1(self):
        self.native["act"]("profile-new:1","create-name","Partner")
        self.assertEqual(p.active(),"default")
        self.assertEqual(p.read(p.profile(slots.slot_profiles()[1])/"name"),"Partner")
    def test_temporary_guest_cleanup(self):
        with patch.object(p,"boot_id",return_value="11111111-1111-1111-1111-111111111111"):
            guest=p.temporary_visitor();self.assertTrue(p.is_guest())
            self.assertEqual(p.temporary_visitor(),guest)
        permanent=p.create("Permanent",select_profile=False)
        with patch.object(p,"boot_id",return_value="22222222-2222-2222-2222-222222222222"):
            p.cleanup_guests()
        self.assertFalse(p.profile(guest).exists());self.assertTrue(p.profile(permanent).exists());self.assertEqual(p.active(),"default")
if __name__=="__main__":unittest.main()
