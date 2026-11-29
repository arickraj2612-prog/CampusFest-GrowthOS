"""Persistent operational records, isolated from the immutable historical import."""
import json
import math
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path


FIELDS = {
    "campaigns": "name description owner budget target start deadline status".split(),
    "tasks": "title description campaign_id owner priority status deadline insight impact".split(),
    "experiments": "hypothesis campaign_id metric control treatment sample threshold start deadline results decision next_action simulated".split(),
    "activity": "campaign_id date spend impressions reach clicks sessions description".split(),
}
REQUIRED = {
    "campaigns": "name owner start deadline".split(),
    "tasks": "title owner deadline".split(),
    "experiments": "hypothesis campaign_id metric control treatment sample threshold start deadline".split(),
    "activity": "campaign_id date description".split(),
}
CHOICES = {
    ("campaigns","status"): ("Planned","Active","Paused","Complete"),
    ("tasks","status"): ("Open","In progress","Done"),
    ("tasks","priority"): ("Medium","High","Low"),
    ("experiments","decision"): ("Insufficient Data","Scale","Change","Stop"),
}
NUMERIC = {"budget","target","spend","impressions","reach","clicks","sessions","simulated"}
PREFIX = {"campaigns":"C","tasks":"T","experiments":"E","activity":"A"}


class Ops:
    def __init__(self, db_path, campaign_ids=()):
        self.path = str(db_path)
        self.source_ids = set(map(str,campaign_ids))
        Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            for kind,fields in FIELDS.items():
                columns = ", ".join(f"{f} {'REAL' if f in NUMERIC else 'TEXT'} NOT NULL" for f in fields)
                db.execute(f"CREATE TABLE IF NOT EXISTS ops_{kind} (id TEXT PRIMARY KEY,{columns},created_at TEXT NOT NULL,updated_at TEXT NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS ops_audit
                       (id INTEGER PRIMARY KEY,timestamp TEXT,entity TEXT,record_id TEXT,action TEXT,changes TEXT)""")
            db.execute("CREATE TABLE IF NOT EXISTS ops_confirmations (nonce TEXT PRIMARY KEY,task_id TEXT NOT NULL)")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path,timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def rows(self, kind):
        if kind not in (*FIELDS,"audit"):
            raise ValueError("Unknown record type")
        order = "id DESC" if kind=="audit" else "created_at,id"
        with self.connect() as db:
            return [dict(r) for r in db.execute(f"SELECT * FROM ops_{kind} ORDER BY {order}")]

    def _save(self, db, kind, data, record_id):
        fields = FIELDS[kind]
        if set(data)-set(fields)-{"id","created_at","updated_at"}:
            raise ValueError("Unexpected fields for this record")
        rid = str(record_id or PREFIX[kind]+"-"+uuid.uuid4().hex[:12])
        old = db.execute(f"SELECT * FROM ops_{kind} WHERE id=?",(rid,)).fetchone()
        row = dict(old) if old else {}
        for field in fields:
            choices = CHOICES.get((kind,field))
            default = choices[0] if choices else 0 if field in NUMERIC else ""
            value = data.get(field,row.get(field,default))
            if field in NUMERIC:
                try:
                    value = float(value)
                except (ValueError,TypeError):
                    raise ValueError(f"{field} needs a number") from None
                if not math.isfinite(value) or (field!="spend" and value<0):
                    raise ValueError(f"Invalid {field}")
                if field not in {"spend","budget"} and not value.is_integer():
                    raise ValueError(f"{field} needs a whole number")
                if field=="simulated" and value not in (0,1):
                    raise ValueError("simulated must be true or false")
            else:
                value = str(value or "").strip()
                if len(value)>3000:
                    raise ValueError(f"{field} exceeds 3,000 characters")
                if choices and value not in choices:
                    raise ValueError(f"Choose {field} from "+", ".join(choices))
            row[field] = value
        for field in REQUIRED[kind]:
            if not row[field]: raise ValueError(f"{field} is required")
        for field in ("start","deadline","date"):
            if field in row:
                try:
                    row[field] = date.fromisoformat(row[field]).isoformat()
                except ValueError:
                    raise ValueError(f"Enter {field} as YYYY-MM-DD") from None
        if "start" in row and row["start"]>row["deadline"]:
            raise ValueError("Deadline precedes start")
        if kind=="experiments" and row["decision"]!="Insufficient Data" and not row["results"]:
            raise ValueError("Record results before making a decision")
        cid = row.get("campaign_id")
        if cid and cid not in self.source_ids and not db.execute("SELECT 1 FROM ops_campaigns WHERE id=?",(cid,)).fetchone():
            raise ValueError("Unknown campaign ID")
        now = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        values = [row[f] for f in fields]
        if old:
            db.execute(f"UPDATE ops_{kind} SET "+", ".join(f"{f}=?" for f in fields)+",updated_at=? WHERE id=?",[*values,now,rid])
        else:
            columns = ["id",*fields,"created_at","updated_at"]
            db.execute(f"INSERT INTO ops_{kind} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})",[rid,*values,now,now])
        changes = {f:[old[f] if old else None,row[f]] for f in fields if old is None or old[f]!=row[f]}
        db.execute("INSERT INTO ops_audit(timestamp,entity,record_id,action,changes) VALUES(?,?,?,?,?)",
                   (now,kind,rid,"update" if old else "create",json.dumps(changes,ensure_ascii=False)))
        return rid

    def _write(self, kind, data, record_id=None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            return self._save(db,kind,data,record_id)

    def save_campaign(self, data, id=None):
        return self._write("campaigns",data,id)

    def save_task(self, data, id=None):
        return self._write("tasks",data,id)

    def save_experiment(self, data, id=None):
        return self._write("experiments",data,id)

    def add_activity(self, data):
        return self._write("activity",data)

    def confirm_task(self, data, nonce):
        """Repeated confirmation of the same proposal returns the original task ID."""
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT task_id FROM ops_confirmations WHERE nonce=?",(nonce,)).fetchone()
            if existing: return existing["task_id"]
            rid = self._save(db,"tasks",data,None)
            db.execute("INSERT INTO ops_confirmations VALUES (?,?)",(nonce,rid))
            return rid

