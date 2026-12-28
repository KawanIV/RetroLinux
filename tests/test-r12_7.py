"""R12.7 protocol and regressions: no real accounts, secrets, or network."""
import os,sys,tempfile,unittest,json,urllib.parse
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"))
import retrolinux_ra as ra
import retrolinux_profiles as p
import retrolinux_r125 as r
import retrolinux_stats as stats

class TestRA(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        old=os.environ.get("HOME");os.environ["HOME"]=self.tmp.name
        self.addCleanup(lambda:os.environ.__setitem__("HOME",old) if old is not None else os.environ.pop("HOME",None))
        self.pid="default";self.login(self.pid,"Fixture")
        self.calls=[]
    def login(self,pid,user):
        r.act("ra:"+pid,"username",user)
        r.verify_account("fixture-password",lambda *a:{"Success":True,"User":user,"Token":"fixture_token_abc","Score":80,"SoftcoreScore":23},pid)
    def mock(self,pid,endpoint,**args):
        self.calls.append((pid,endpoint,args))
        if endpoint=="login2":return {"Score":100,"SoftcoreScore":25}
        if endpoint=="allprogress":return {"Response":{"101":{"Achievements":4,"Unlocked":2,"UnlockedHardcore":1},"102":{"Achievements":3,"Unlocked":0,"UnlockedHardcore":0}} if args["c"]==7 else {"103":{"Achievements":6,"Unlocked":0,"UnlockedHardcore":3}} if args["c"]==39 else {}}
        if endpoint=="gameinfolist":return {"Response":[{"ID":int(i),"Title":"Jogo de teste "+i,"ImageIcon":""} for i in args["g"].split(",")]}
        if endpoint=="achievementsets":return {"GameId":101,"ConsoleId":7,"Title":"Jogo de teste 101","Sets":[{"GameId":101,"Title":"Principal","Achievements":[{"ID":1,"Title":"Primeira","Description":"Descrição","Flags":3,"Points":5},{"ID":2,"Title":"Segunda","Description":"Descrição","Flags":3,"Points":10},{"ID":3,"Title":"Terceira","Description":"Descrição","Flags":3,"Points":20},{"ID":4,"Title":"Não oficial","Flags":5,"Points":999}]},{"GameId":201,"Title":"Bônus","Achievements":[{"ID":5,"Title":"Bônus","Description":"Outra","Flags":3,"Points":5}]}]}
        if endpoint=="unlocks":return {"UserUnlocks":([1,2] if not args["h"] else [1]) if args["g"]==101 else []}
        raise AssertionError(endpoint)
    def rows(self,page):
        out=[];ra.rows(page,lambda *args:out.append(args));return out
    def test_login_points_and_no_key(self):
        self.assertEqual(stats.ra_cache()["hardcore"],80)
        self.assertEqual(stats.ra_cache()["achievements"],-1)
        self.assertEqual([x[1] for x in self.rows("ra:default")],["Usuário","Senha","Hardcore","Conquistas"])
        self.assertNotIn("chave",str(self.rows("ra-advanced:default")).lower())
        self.assertNotIn("fixture_token",str(self.rows("ra:default")))
        self.assertFalse((p.profile()/"ra-web-key").exists())
        self.assertNotIn("fixture-password",p.read(p.retroarch_config()))
    def test_allprogress_and_subsets(self):
        items=ra.games(self.pid,self.mock)
        self.assertEqual({g["id"] for g in items},{101,103})
        self.assertEqual(set(a["c"] for _,e,a in self.calls if e=="allprogress"),set(ra.CONSOLES))
        self.assertEqual(stats.ra_cache()["achievements"],5)
        detail=ra.detail(self.pid,101,self.mock,images=False)
        self.assertEqual([(x["id"],x["earned"],x["hardcore"]) for x in detail],[(1,True,True),(2,True,False),(3,False,False),(5,False,False)])
        self.assertEqual(set((a["g"],a["h"]) for _,e,a in self.calls if e=="unlocks"),{(101,0),(101,1),(201,0),(201,1)})
        rows=self.rows("ra-game:default:101")
        self.assertEqual([x[2] for x in rows[1:]],["Hardcore • 5 pts","Desbloqueada • 10 pts","Bloqueada • 20 pts","Bloqueada • 5 pts"])
    def test_partial_data_offline_migration_and_account_switch(self):
        # R12.6 old data does not contain the new IDs and cannot be rendered.
        p.atomic(p.profile()/"ra-games.json",json.dumps({"account":"Fixture","items":[{"name":"old"}]}))
        self.assertFalse(ra.cached(self.pid,"ra-games.json"))
        ra.games(self.pid,self.mock);ra.detail(self.pid,101,self.mock,images=False)
        before=ra.cached(self.pid,"ra-games.json")
        def unavailable(*a,**kw):raise ValueError("offline")
        with self.assertRaises(ValueError):ra.games(self.pid,unavailable)
        self.assertEqual(ra.cached(self.pid,"ra-games.json"),before)
        def only_nes(pid,e,**kw):
            if e=="allprogress" and kw["c"]!=7:raise ValueError("offline")
            return self.mock(pid,e,**kw)
        ra.games(self.pid,only_nes)
        self.assertTrue(ra.cached(self.pid,"ra-games.json")["partial"])
        self.assertEqual({g["id"] for g in ra.cached(self.pid,"ra-games.json")["items"]},{101,103})
        self.login(self.pid,"Other")
        self.assertFalse(ra.cached(self.pid,"ra-games.json"))
        self.assertFalse(ra.cached(self.pid,"ra-game-101.json"))
    def test_profile_isolation_and_guest(self):
        pid=p.create("Player Two",select_profile=False);self.login(pid,"Second")
        ra.games(pid,self.mock)
        self.assertFalse(ra.cached("default","ra-games.json"))
        self.assertEqual(p.active(),"default")
        self.assertEqual(ra.cached(pid,"ra-games.json")["account"],"Second")
    def test_actual_post_fields_no_web_key(self):
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,n):return b'{"Success":true,"Response":{}}'
        class Opener:
            def open(self,req,timeout):
                fields=urllib.parse.parse_qs(req.data.decode())
                self_outer.assertEqual(req.full_url,"https://retroachievements.org/dorequest.php")
                self_outer.assertIn(fields["r"][0],["allprogress","gameinfolist"])
                self_outer.assertNotIn("y",fields);self_outer.assertNotIn("p",fields)
                if fields["r"]==["allprogress"]:
                    self_outer.assertEqual(fields["t"],["fixture_token_abc"])
                    self_outer.assertEqual(fields["c"],["7"])
                else:self_outer.assertNotIn("t",fields)
                return Response()
        self_outer=self
        with patch.object(ra.urllib.request,"build_opener",return_value=Opener()):
            ra.request(self.pid,"allprogress",c=7)
            ra.request(self.pid,"gameinfolist",g="101")
        from retrolinux_performance import game_guard
        guard=game_guard()
        try:
            with self.assertRaises(ValueError):ra.request(self.pid,"allprogress",c=7)
        finally:guard.close()
    def test_game_id_and_art_whitelist(self):
        self.assertEqual(ra.identified_game('[INFO] [RCHEEVOS] Game 123 loaded, hardcore active'),123)
        self.assertEqual(ra.identified_game('[INFO] [RCHEEVOS] Identified game: 321 "Fixture" (hash)'),321)
        self.assertEqual(ra.identified_game('Game 123 loaded, hardcore active'),0)
        self.assertEqual(ra.icon_url("/Badge/123_lock.png","Badge"),"https://media.retroachievements.org/Badge/123_lock.png")
        self.assertFalse(ra.icon_url("https://example.com/Badge/123.png","Badge"))

if __name__=="__main__":unittest.main()
