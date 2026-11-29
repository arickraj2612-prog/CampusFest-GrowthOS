"""One projection of source snapshots and optionally selected operations for every consumer."""
import sqlite3
from functools import lru_cache
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HISTORY = ROOT / "data/processed/history.sqlite"
TRAFFIC = ("spend", "reach", "impressions", "clicks", "sessions")


def ratio(numerator, denominator):
    return numerator / denominator if denominator and numerator is not None else None


class Workspace:
    def __init__(self, ops, history=HISTORY):
        self.ops = ops
        self.history = Path(history)

    @lru_cache(maxsize=128)
    def historical(self, day, ids):
        if not self.history.is_file():
            return {"overview": {}, "campaigns": []}
        from src.metrics import snapshot
        with sqlite3.connect(self.history.as_uri() + "?mode=ro", uri=True) as conn:
            conn.row_factory = sqlite3.Row
            return snapshot(conn, day, list(ids) if ids is not None else None)

    def snapshot(self, day, ids=None, sandbox=False):
        date.fromisoformat(day)
        ids = None if ids is None else tuple(sorted(set(ids)))
        raw = self.historical(day, ids)
        ov = raw["overview"].copy()
        campaigns = {str(row["campaign_id"]): dict(row) for row in raw["campaigns"]}
        if sandbox:
            for plan in self.ops.rows("campaigns"):
                cid = plan["id"]
                if ids is not None and cid not in ids:
                    continue
                if plan["start"] and plan["start"] > day:
                    continue
                if cid not in campaigns:
                    campaigns[cid] = dict(campaign_id=cid, **dict.fromkeys(TRAFFIC, 0),
                                          registrations=0, confirmed=0, attendees=0, identified=0)
                campaigns[cid].update(name=plan["name"], attendance_target=plan["target"], budget=plan["budget"],
                                      owner=plan["owner"],objective=plan["description"],start=plan["start"],deadline=plan["deadline"])
            for entry in self.ops.rows("activity"):
                cid = entry["campaign_id"]
                if entry["date"] > day or (ids is not None and cid not in ids):
                    continue
                if cid not in campaigns:
                    continue
                for key in TRAFFIC:
                    delta = entry.get(key) or 0
                    campaigns[cid][key] = (campaigns[cid].get(key) or 0) + delta
                    ov[key] = (ov.get(key) or 0) + delta
        if sandbox and ids and all(campaigns.get(cid, {}).get("budget") is not None for cid in ids):
            ov["budget"] = sum(campaigns[cid]["budget"] for cid in ids)
            ov["attendance_target"] = sum(campaigns[cid]["attendance_target"] for cid in ids)
        for row in [ov, *campaigns.values()]:
            row["cost_per_registration"] = ratio(row.get("spend"), row.get("registrations"))
            row["cost_per_attendee"] = ratio(row.get("spend"), row.get("attendees"))
            if row.get("campaign_id") == "unattributed":
                row["cost_per_attendee"] = row["cost_per_registration"] = None
            row["click_rate"] = ratio(row.get("clicks"), row.get("impressions"))
            row["session_registration_ratio"] = ratio(row.get("registrations"), row.get("sessions"))
            if row.get("budget") is not None and row.get("spend") is not None:
                row["remaining_budget"] = row["budget"] - row["spend"]
                row["budget_utilization"] = ratio(row["spend"], row["budget"])
            if row.get("attendance_target") is not None:
                row["gap"] = max(0, row["attendance_target"] - row.get("attendees", 0))
                row["achievement"] = ratio(row.get("attendees", 0), row["attendance_target"])
        return {"overview": ov, "campaigns": list(campaigns.values())}

    def catalog(self):
        catalog = {str(x["campaign_id"]): x.get("name", x["campaign_id"])
                   for x in self.historical("2025-04-20", None)["campaigns"]}
        catalog.update({x["id"]: x["name"] for x in self.ops.rows("campaigns")})
        return catalog

