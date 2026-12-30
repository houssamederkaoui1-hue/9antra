import argparse
import json
import os
from pathlib import Path
from .core import Workbench, synthetic, export_csv, import_csv

def main():
    p=argparse.ArgumentParser(prog="9antra")
    p.add_argument("--data-dir",type=Path,default=Path(os.environ.get("NINEANTRA_DATA","data")))
    sub=p.add_subparsers(dest="command",required=True)
    gen=sub.add_parser("generate"); gen.add_argument("--count",type=int,default=250); gen.add_argument("--seed",type=int,default=2026)
    sub.add_parser("migrate"); sub.add_parser("status")
    for name in ("export-json","import-json","export-csv","import-csv"):
        s=sub.add_parser(name); s.add_argument("path",type=Path)
    a=p.parse_args(); w=Workbench(a.data_dir)
    try:
        if a.command=="generate": result=w.load(synthetic(a.count,a.seed))
        elif a.command=="migrate": result=w.migrate()
        elif a.command=="status": result=w.summary()
        elif a.command=="export-json": a.path.write_text(json.dumps(w.export(),indent=2)); result={"exported":str(a.path)}
        elif a.command=="import-json": result=w.load(json.loads(a.path.read_text()))
        elif a.command=="export-csv": export_csv(w.export(),a.path); result={"exported":str(a.path)}
        else: result=w.load(import_csv(a.path))
        print(json.dumps(result,indent=2))
    except (ValueError,OSError) as e: p.exit(2,f"Error: {e}\n")

if __name__=="__main__": main()
