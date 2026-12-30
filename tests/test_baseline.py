import copy
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from nineantra.api import create_app
from nineantra.core import Workbench, synthetic, validate, export_csv, import_csv, connect, digest

class Baseline(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.p=Path(self.temp.name); self.w=Workbench(self.p)
        self.data=synthetic(80,21); self.w.load(self.data)
    def test_reproducible(self):
        self.assertEqual(synthetic(80,21),self.data)
        self.assertNotEqual(digest(synthetic(80,22)),digest(self.data))
    def test_mapped_history(self):
        result=self.w.migrate(); self.assertEqual(result["state"],"current"); self.assertTrue(all(result["controls"].values()))
        ref=self.data["policies"][0]["policy_ref"]; d=self.w.detail(ref)
        self.assertEqual(d["policy"]["limit_cents"],d["target"]["insured_cents"])
        self.assertEqual(len(d["amendments"]),len(d["target_amendments"]))
        self.assertEqual([r["amount_cents"] for r in d["transactions"]],[r["signed_cents"] for r in d["target_transactions"]])
    def test_repeat_snapshot(self):
        a=self.w.migrate(); b=self.w.migrate(); self.assertEqual(a,b)
        with connect(self.w.target) as db: self.assertEqual(db.execute("SELECT count(*) FROM migration_meta").fetchone()[0],1)
    def test_migration_failure_rolls_back(self):
        import sqlite3
        self.w.migrate(); self.w.load(synthetic(10,98))
        old=self.w.summary()["target"]
        with connect(self.w.target) as db:
            db.execute("CREATE TRIGGER reject_insert BEFORE INSERT ON contract BEGIN SELECT RAISE(ABORT, 'forced test failure'); END;")
        with self.assertRaises(sqlite3.IntegrityError): self.w.migrate()
        self.assertEqual(self.w.summary()["target"],old)
        self.assertEqual(self.w.summary()["state"],"stale")
    def test_stale(self):
        self.w.migrate(); self.w.load(synthetic(10,98))
        self.assertEqual(self.w.summary()["state"],"stale")
        self.assertEqual(self.w.summary()["target"]["policies"],80)
        self.assertEqual(self.w.migrate()["state"],"current")
    def test_bad_import_preserves_source(self):
        old=digest(self.w.export()); invalid=copy.deepcopy(self.data); invalid["amendments"][0]["policy_ref"]="missing"
        with self.assertRaises(ValueError): self.w.load(invalid)
        self.assertEqual(digest(self.w.export()),old)
    def test_duplicate_and_sign_validation(self):
        bad=copy.deepcopy(self.data); bad["transactions"].append(bad["transactions"][0])
        with self.assertRaises(ValueError): validate(bad)
        bad=copy.deepcopy(self.data); bad["transactions"][0]["amount_cents"]=-10
        with self.assertRaises(ValueError): validate(bad)
    def test_csv_roundtrip(self):
        export_csv(self.data,self.p/"csv"); self.assertEqual(self.data,import_csv(self.p/"csv"))
    def test_effective_projection(self):
        a=self.data["amendments"][0]; d=self.w.detail(a["policy_ref"],a["effective_on"])
        self.assertEqual(d["snapshot"]["premium_cents"],a["premium_cents"])
        self.assertEqual(d["snapshot"]["limit_cents"],a["limit_cents"])
    def test_search_pagination(self):
        self.assertEqual(len(self.w.list_policies(limit=10,offset=10)["items"]),10)
        self.assertEqual(self.w.list_policies("POL-000080")["total"],1)
    def test_api(self):
        with TestClient(create_app(self.p)) as c:
            self.assertEqual(c.get("/").status_code,200)
            self.assertEqual(c.post("/api/generate",json={"count":4,"seed":7}).status_code,200)
            self.assertEqual(c.get("/api/policies").json()["total"],4)
            self.assertEqual(c.post("/api/migrate").json()["state"],"current")
            self.assertEqual(c.get("/api/policies/POL-000001").status_code,200)
            self.assertEqual(c.get("/api/policies/missing").status_code,404)
            self.assertEqual(c.post("/api/import",json={}).status_code,400)
            self.assertEqual(c.post("/api/generate",json={"count":0}).status_code,422)
if __name__=="__main__": unittest.main()
