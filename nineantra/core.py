"""Synthetic legacy records and an explicit, deterministic target mapping.
This baseline intentionally does not implement an equivalence prover.
"""
from __future__ import annotations
import csv
import hashlib
import json
import random
import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path

FIELDS = {
    "policies": ("policy_ref","holder_ref","product_code","coverage_code","inception","expiry","limit_cents","premium_cents"),
    "amendments": ("policy_ref","revision","effective_on","recorded_on","limit_cents","premium_cents"),
    "transactions": ("entry_ref","policy_ref","posted_on","kind","amount_cents"),
}
INTS = {"revision","limit_cents","premium_cents","amount_cents"}
PRODUCTS = {"MOTOR": "AUTO", "HOME": "PROPERTY", "HEALTH": "HEALTH"}
COVERAGES = {"COLL": "COLLISION", "FIRE": "FIRE", "MED": "MEDICAL"}
KINDS = {"CHG": "CHARGE", "PAY": "PAYMENT", "REF": "REFUND"}
LEGACY = """
CREATE TABLE policy_master(policy_ref TEXT PRIMARY KEY, holder_ref TEXT NOT NULL, product_code TEXT NOT NULL, coverage_code TEXT NOT NULL, inception TEXT NOT NULL, expiry TEXT NOT NULL, limit_cents INTEGER NOT NULL, premium_cents INTEGER NOT NULL);
CREATE TABLE policy_change(policy_ref TEXT REFERENCES policy_master, revision INTEGER, effective_on TEXT NOT NULL, recorded_on TEXT NOT NULL, limit_cents INTEGER NOT NULL, premium_cents INTEGER NOT NULL, PRIMARY KEY(policy_ref,revision));
CREATE TABLE billing_entry(entry_ref TEXT PRIMARY KEY, policy_ref TEXT REFERENCES policy_master, posted_on TEXT NOT NULL, kind TEXT NOT NULL, amount_cents INTEGER NOT NULL);
"""
TARGET = """
CREATE TABLE customer(id TEXT PRIMARY KEY);
CREATE TABLE contract(id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customer, product TEXT NOT NULL, start_date TEXT NOT NULL, end_date TEXT NOT NULL);
CREATE TABLE coverage(contract_id TEXT PRIMARY KEY REFERENCES contract, type TEXT NOT NULL, insured_cents INTEGER NOT NULL, annual_cents INTEGER NOT NULL);
CREATE TABLE endorsement(contract_id TEXT REFERENCES contract, number INTEGER, effective_date TEXT NOT NULL, entered_date TEXT NOT NULL, insured_cents INTEGER NOT NULL, annual_cents INTEGER NOT NULL, PRIMARY KEY(contract_id,number));
CREATE TABLE ledger(external_id TEXT PRIMARY KEY, contract_id TEXT REFERENCES contract, booking_date TEXT NOT NULL, entry_type TEXT NOT NULL, signed_cents INTEGER NOT NULL);
CREATE TABLE migration_meta(source_digest TEXT NOT NULL);
"""
LEGACY_TABLES = {"policies":"policy_master","amendments":"policy_change","transactions":"billing_entry"}

def day(value: str) -> date:
    if not isinstance(value,str): raise ValueError("Date must be ISO YYYY-MM-DD")
    result = date.fromisoformat(value)
    if result.isoformat() != value: raise ValueError("Date must be ISO YYYY-MM-DD")
    return result

def validate(data: dict) -> None:
    if not isinstance(data,dict) or set(data)!=set(FIELDS): raise ValueError("Expected policies, amendments and transactions")
    for table, fields in FIELDS.items():
        rows = data[table]
        if not isinstance(rows,list): raise ValueError(f"{table} must be a list")
        if len(rows)>500_000: raise ValueError(f"Too many rows in {table}")
        for row in rows:
            if not isinstance(row,dict) or set(row)!=set(fields): raise ValueError(f"Invalid fields in {table}")
            for field in fields:
                value=row[field]
                if field in INTS:
                    if type(value) is not int or abs(value)>10**12: raise ValueError(f"Invalid integer {field}")
                    if field!="amount_cents" and value<0: raise ValueError(f"Negative {field}")
                elif not isinstance(value,str) or not value.strip() or len(value)>200:
                    raise ValueError(f"Invalid text {field}")
    policies={}
    for row in data["policies"]:
        ref=row["policy_ref"]
        if ref in policies: raise ValueError(f"Duplicate policy {ref}")
        if row["product_code"] not in PRODUCTS or row["coverage_code"] not in COVERAGES:
            raise ValueError(f"Unsupported product or coverage in {ref}")
        start,end=day(row["inception"]),day(row["expiry"])
        if start>=end: raise ValueError(f"Invalid dates in {ref}")
        policies[ref]=(start,end)
    revisions=set()
    for row in data["amendments"]:
        ref=row["policy_ref"]; key=(ref,row["revision"])
        if ref not in policies or key in revisions or row["revision"]<1:
            raise ValueError(f"Invalid amendment {key}")
        effective,recorded=day(row["effective_on"]),day(row["recorded_on"])
        start,end=policies[ref]
        if not start<=effective<end or recorded<start: raise ValueError(f"Invalid amendment dates {key}")
        revisions.add(key)
    entries=set()
    for row in data["transactions"]:
        ref=row["policy_ref"]; key=row["entry_ref"]; kind=row["kind"]; amount=row["amount_cents"]
        if ref not in policies or key in entries or kind not in KINDS: raise ValueError(f"Invalid entry {key}")
        if (kind=="CHG" and amount<=0) or (kind in {"PAY","REF"} and amount>=0):
            raise ValueError(f"Invalid signed amount {key}")
        day(row["posted_on"])
        entries.add(key)

def synthetic(count:int=250, seed:int=2026) -> dict:
    if type(count) is not int or not 1<=count<=10000: raise ValueError("Count must be 1–10000")
    rng=random.Random(seed); data={k:[] for k in FIELDS}
    for i in range(1,count+1):
        ref=f"POL-{i:06d}"; product,coverage=rng.choice(list(zip(PRODUCTS,COVERAGES)))
        start=date(2024,1,1)+timedelta(days=rng.randrange(365))
        end=start+timedelta(days=365)
        limit=rng.randrange(20000,200001,1000)*100; premium=rng.randrange(250,2501,25)*100
        data["policies"].append(dict(zip(FIELDS["policies"],(ref,f"SYN-{(i+1)//2:06d}",product,coverage,start.isoformat(),end.isoformat(),limit,premium))))
        n=rng.randrange(4)
        for j in range(1,n+1):
            effective=start+timedelta(days=j*70)
            recorded=effective+timedelta(days=rng.randrange(0,25))
            data["amendments"].append(dict(zip(FIELDS["amendments"],(ref,j,effective.isoformat(),recorded.isoformat(),limit+j*100000,premium+j*2500))))
        payment = rng.choice([premium, premium, premium//2, 0])
        entries = [("CHG",premium,0)]
        if payment: entries.append(("PAY",-payment,10))
        if rng.randrange(5)==0: entries.append(("REF",-premium//10,30))
        for j,(kind,amount,offset) in enumerate(entries,1):
            data["transactions"].append(dict(zip(FIELDS["transactions"],(f"{ref}-{j}",ref,(start+timedelta(days=offset)).isoformat(),kind,amount))))
    return data

@contextmanager
def connect(path:Path):
    conn=sqlite3.connect(path,timeout=20)
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn: yield conn
    finally: conn.close()

def rows(conn, sql, args=()):
    return [dict(r) for r in conn.execute(sql,args)]

def digest(data):
    normalized={key:sorted(values,key=lambda r:tuple(r[f] for f in FIELDS[key])) for key,values in data.items()}
    return hashlib.sha256(json.dumps(normalized,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def read_legacy(conn):
    return {key:rows(conn,"SELECT * FROM "+table) for key,table in LEGACY_TABLES.items()}

class Workbench:
    def __init__(self, root:Path):
        self.root=Path(root); self.root.mkdir(parents=True,exist_ok=True)
        self.source=self.root/"legacy.sqlite"; self.target=self.root/"target.sqlite"
        for p, schema in [(self.source,LEGACY),(self.target,TARGET)]:
            with connect(p) as db:
                if not db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone():
                    db.executescript(schema)
    def load(self,data):
        validate(data)
        with connect(self.source) as db:
            for key in reversed(FIELDS): db.execute("DELETE FROM "+LEGACY_TABLES[key])
            for key,fields in FIELDS.items():
                db.executemany("INSERT INTO "+LEGACY_TABLES[key]+" VALUES ("+",".join("?" for _ in fields)+")",
                               (tuple(row[f] for f in fields) for row in data[key]))
        return self.summary()
    def export(self):
        with connect(self.source) as db:
            db.execute("BEGIN")
            return read_legacy(db)
    def migrate(self):
        data=self.export(); validate(data)
        if not data["policies"]: raise ValueError("Import or generate a dataset first")
        # Rebuild the target snapshot within one transaction. A failure leaves the prior snapshot intact.
        with connect(self.target) as db:
            for table in ("ledger","endorsement","coverage","contract","customer","migration_meta"):
                db.execute("DELETE FROM "+table)
            for r in data["policies"]:
                ref=r["policy_ref"]
                db.execute("INSERT OR IGNORE INTO customer VALUES (?)",(r["holder_ref"],))
                db.execute("INSERT INTO contract VALUES (?,?,?,?,?)",(ref,r["holder_ref"],PRODUCTS[r["product_code"]],r["inception"],r["expiry"]))
                db.execute("INSERT INTO coverage VALUES (?,?,?,?)",(ref,COVERAGES[r["coverage_code"]],r["limit_cents"],r["premium_cents"]))
            db.executemany("INSERT INTO endorsement VALUES (?,?,?,?,?,?)",
                ((r["policy_ref"],r["revision"],r["effective_on"],r["recorded_on"],r["limit_cents"],r["premium_cents"]) for r in data["amendments"]))
            db.executemany("INSERT INTO ledger VALUES (?,?,?,?,?)",
                ((r["entry_ref"],r["policy_ref"],r["posted_on"],KINDS[r["kind"]],r["amount_cents"]) for r in data["transactions"]))
            db.execute("INSERT INTO migration_meta VALUES (?)",(digest(data),))
        return self.summary()
    def summary(self):
        data=self.export()
        source_counts={k:len(v) for k,v in data.items()}
        source_counts["net_cents"]=sum(r["amount_cents"] for r in data["transactions"])
        with connect(self.target) as db:
            db.execute("BEGIN")
            target_counts={key:db.execute("SELECT count(*) FROM "+table).fetchone()[0] for key,table in (("policies","contract"),("amendments","endorsement"),("transactions","ledger"))}
            target_counts["net_cents"]=db.execute("SELECT coalesce(sum(signed_cents),0) FROM ledger").fetchone()[0]
            row=db.execute("SELECT source_digest FROM migration_meta").fetchone()
        state="not_migrated" if not row else "current" if row[0]==digest(data) else "stale"
        return {"source":source_counts,"target":target_counts,"state":state,
                "controls":{key:source_counts[key]==target_counts[key] for key in source_counts} if row else {}}
    def list_policies(self, q="", limit=50, offset=0):
        if not 1<=limit<=100 or offset<0: raise ValueError("Invalid pagination")
        pattern="%"+q+"%"
        with connect(self.source) as db:
            args=(pattern,)*3
            sql=" FROM policy_master WHERE policy_ref LIKE ? OR holder_ref LIKE ? OR product_code LIKE ?"
            total=db.execute("SELECT count(*)"+sql,args).fetchone()[0]
            items=rows(db,"SELECT *"+sql+" ORDER BY policy_ref LIMIT ? OFFSET ?",(*args,limit,offset))
        return {"total":total,"items":items,"limit":limit,"offset":offset}
    def detail(self, ref, as_of=None):
        with connect(self.source) as src:
            src.execute("BEGIN")
            records=rows(src,"SELECT * FROM policy_master WHERE policy_ref=?",(ref,))
            if not records: raise KeyError(ref)
            policy=records[0]
            amendments=rows(src,"SELECT * FROM policy_change WHERE policy_ref=? ORDER BY effective_on,revision",(ref,))
            entries=rows(src,"SELECT * FROM billing_entry WHERE policy_ref=? ORDER BY posted_on,entry_ref",(ref,))
        # Effective-date projection; recorded-on timestamps are retained but not yet used for bitemporal queries.
        selected=as_of or policy["inception"]; day(selected)
        snapshot={"date":selected,"active":policy["inception"]<=selected<policy["expiry"],"limit_cents":policy["limit_cents"],"premium_cents":policy["premium_cents"]}
        for amendment in amendments:
            if amendment["effective_on"]<=selected:
                snapshot.update(limit_cents=amendment["limit_cents"],premium_cents=amendment["premium_cents"])
        with connect(self.target) as dst:
            dst.execute("BEGIN")
            target=rows(dst,"SELECT * FROM contract JOIN coverage ON id=contract_id WHERE id=?",(ref,))
            target_amendments=rows(dst,"SELECT * FROM endorsement WHERE contract_id=? ORDER BY effective_date,number",(ref,))
            target_entries=rows(dst,"SELECT * FROM ledger WHERE contract_id=? ORDER BY booking_date,external_id",(ref,))
        return {"policy":policy,"amendments":amendments,"transactions":entries,"snapshot":snapshot,"target":target[0] if target else None,
                "target_amendments":target_amendments,"target_transactions":target_entries}

def export_csv(data,directory):
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    for key,fields in FIELDS.items():
        with (directory/(key+".csv")).open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(data[key])

def import_csv(directory):
    data={}
    for key,fields in FIELDS.items():
        with (Path(directory)/(key+".csv")).open(newline="",encoding="utf-8") as f:
            reader=csv.DictReader(f)
            if reader.fieldnames!=list(fields): raise ValueError(f"Invalid {key} CSV header")
            data[key]=[{k:int(v) if k in INTS else v for k,v in row.items()} for row in reader]
    validate(data); return data
