import argparse
import json
from pathlib import Path
from .migration import connect,load_snapshot,apply_changes,validate

def main():
    p=argparse.ArgumentParser(description="Validate synthetic snapshot plus CDC migration")
    p.add_argument("--snapshot",type=Path,default=Path("data/legacy.json"))
    p.add_argument("--changes",type=Path,default=Path("data/changes.jsonl"))
    p.add_argument("--expected",type=Path,default=Path("data/current.json"))
    p.add_argument("--output",type=Path,default=Path("output"))
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    db=connect(args.output/"target.db")
    snap=json.loads(args.snapshot.read_text())
    created=load_snapshot(db,snap["records"],snap["start_sequence"])
    changes=apply_changes(db,[json.loads(x) for x in args.changes.read_text().splitlines() if x.strip()])
    verification=validate(db,json.loads(args.expected.read_text()))
    db.close()
    report={"snapshot_loaded":created,"cdc":changes,"validation":verification}
    (args.output/"cutover-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
    return 0 if verification["cutover_ready_for_demo"] else 2
if __name__=="__main__":
    raise SystemExit(main())
