import contextlib,io,json,os,runpy,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
BIN=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(BIN))
import retrolinux_categories as cats
import retrolinux_diagnostic_full as full
import retrolinux_profiles as p
import retrolinux_remote as remote
class R122(unittest.TestCase):
    def test_categories(self):
        for page in cats.CATEGORIES:
            rows=[]
            cats.category_rows(page,lambda k,l,v,d,t="":rows.append((k,l,v,d,t)),live=True,has_wifi=True,has_bt=True)
            self.assertTrue(rows)
            self.assertTrue(all(len(r)==5 for r in rows))
        rows=[];cats.category_rows("category-network",lambda k,l,v,d,t="":rows.append((k,l,v,d,t)),has_wifi=False,has_bt=False)
        self.assertEqual(rows[0][0],"")
        self.assertEqual(rows[2][0],"")
    def test_reset_scoped(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            p.atomic(p.base()/"game-display","stretch")
            p.atomic(p.profile()/"ra-web-key","secret")
            p.atomic(p.base()/"auto-import","false")
            cats.reset("category-av")
            self.assertEqual(p.read(p.base()/"game-display"),"original")
            self.assertEqual(p.read(p.base()/"auto-import"),"false")
            self.assertEqual(p.read(p.profile()/"ra-web-key"),"secret")
    def test_complete_report_export_and_remote(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}),patch.object(full,"run",return_value=None):
            report=full.collect(benchmark=False)
            self.assertEqual(full.latest()["id"],report["id"])
            self.assertIn("drivers",report["sections"])
            self.assertIn("pressure",report["sections"])
            self.assertIn("health",report)
            with zipfile.ZipFile(full.export()) as z:
                self.assertIn("diagnostico-completo.json",z.namelist())
                self.assertEqual(json.loads(z.read("diagnostico-completo.json"))["id"],report["id"])
            data=remote.report("manual")
            self.assertEqual(data["complete"]["id"],report["id"])
            self.assertNotIn("board_model",json.dumps(data["complete"]))
    def test_benchmark_after_full_collection(self):
        calls=[]
        def run(disk):
            calls.append(("run",disk));return {"schema":1}
        def record(result):
            calls.append(("record",full.latest()["sections"]["benchmark"]))
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}),patch.object(full,"run",return_value=None),patch.object(full.runpy,"run_path",return_value={"run":run,"record":record}):
            report=full.collect()
            self.assertEqual(calls,[("run",True),("record",{"schema":1})])
            self.assertEqual(report["sections"]["benchmark"],{"schema":1})
    def test_health_no_false_measurement(self):
        h=full.health({})
        self.assertEqual(h["Interface"],"Sem benchmark de interface")
        self.assertEqual(h["Temperatura"],"Sem sensor")
    def test_real_backend_menu(self):
        m=runpy.run_path(str(BIN/"retrolinux-native"))
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            out=io.StringIO()
            with contextlib.redirect_stdout(out):m["rows"]("retrolinux-diagnostics")
            self.assertEqual(len(out.getvalue().splitlines()),5)
            self.assertIn("Executar diagnóstico completo",out.getvalue())
            self.assertNotIn("Benchmark\t",out.getvalue())
if __name__=="__main__":unittest.main()
