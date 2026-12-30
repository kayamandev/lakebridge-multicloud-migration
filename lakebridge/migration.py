import hashlib
import json
import sqlite3
from pathlib import Path

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False)

def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()

def normalize(record):
    customer_id=record["customer_no"]
    if type(customer_id) is not int or customer_id<=0:
        raise ValueError("invalid customer ID")
    name=record["full_name"].strip()
    region=record["region_code"].strip().upper()
    if not name or len(region)!=2 or not region.isascii() or not region.isalpha():
        raise ValueError("invalid customer fields")
    if type(record["active_flag"]) is not int or record["active_flag"] not in (0,1):
        raise ValueError("invalid active flag")
    return {"id":customer_id,"name":name,"region":region,"active":record["active_flag"]}

def connect(path:Path):
    db=sqlite3.connect(path)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY,name TEXT,region TEXT,active INTEGER);
    CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1),sequence INTEGER,snapshot_hash TEXT);
    CREATE TABLE IF NOT EXISTS journal(sequence INTEGER PRIMARY KEY,hash TEXT NOT NULL);
    """)
    return db

def upsert(db,row):
    db.execute("""INSERT INTO customers VALUES (?,?,?,?) ON CONFLICT(id)
        DO UPDATE SET name=excluded.name,region=excluded.region,active=excluded.active""",
        (row["id"],row["name"],row["region"],row["active"]))

def load_snapshot(db, records, start_sequence=0):
    if type(start_sequence) is not int or start_sequence<0:
        raise ValueError("invalid snapshot boundary")
    normalized=sorted((normalize(x) for x in records),key=lambda x:x["id"])
    if len({r["id"] for r in normalized})!=len(normalized):
        raise ValueError("duplicate snapshot key")
    fingerprint=digest({"start_sequence":start_sequence,"records":normalized})
    with db:
        state=db.execute("SELECT snapshot_hash FROM state WHERE id=1").fetchone()
        if state:
            if state[0]!=fingerprint:
                raise ValueError("snapshot differs; start a new migration")
            return False
        for row in normalized:
            upsert(db,row)
        db.execute("INSERT INTO state VALUES (1,?,?)",(start_sequence,fingerprint))
        return True

def apply_changes(db, events):
    state=db.execute("SELECT sequence FROM state WHERE id=1").fetchone()
    if not state:
        raise ValueError("load snapshot first")
    cursor=state[0]
    counts={"applied":0,"replayed":0,"checkpoint":cursor}
    with db:
        for event in events:
            sequence=event["sequence"]
            if type(sequence) is not int or sequence<1:
                raise ValueError("invalid sequence")
            fingerprint=digest(event)
            if sequence<=cursor:
                prior=db.execute("SELECT hash FROM journal WHERE sequence=?",(sequence,)).fetchone()
                if not prior or prior[0]!=fingerprint:
                    raise ValueError("unknown or conflicting replay")
                counts["replayed"]+=1
                continue
            if sequence!=cursor+1:
                raise ValueError("CDC gap")
            if event["op"]=="upsert":
                upsert(db,normalize(event["record"]))
            elif event["op"]=="delete":
                key=event["customer_no"]
                if type(key) is not int or key<1:
                    raise ValueError("invalid delete key")
                db.execute("DELETE FROM customers WHERE id=?",(key,))
            else:
                raise ValueError("unknown operation")
            db.execute("INSERT INTO journal VALUES (?,?)",(sequence,fingerprint))
            cursor=sequence
            counts["applied"]+=1
        db.execute("UPDATE state SET sequence=? WHERE id=1",(cursor,))
    counts["checkpoint"]=cursor
    return counts

def target_rows(db):
    return [dict(id=a,name=b,region=c,active=d) for a,b,c,d in
            db.execute("SELECT id,name,region,active FROM customers ORDER BY id")]

def validate(db,source_current):
    expected=sorted((normalize(x) for x in source_current),key=lambda r:r["id"])
    target=target_rows(db)
    if len({r["id"] for r in expected})!=len(expected):
        raise ValueError("duplicate source key")
    a={r["id"]:r for r in expected}; b={r["id"]:r for r in target}
    different=[key for key in sorted(set(a)|set(b)) if a.get(key)!=b.get(key)]
    return {"source_count":len(expected),"target_count":len(target),
            "source_hash":digest(expected),"target_hash":digest(target),
            "mismatched_ids":different,"cutover_ready_for_demo":not different}
