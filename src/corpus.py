"""Versioned corpus and applicable rule A(p, t) (eq. (1) of the paper)."""
import csv, json
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def d(s):
    return None if s is None else date.fromisoformat(s)


class Corpus:
    def __init__(self, data_dir=DATA):
        data_dir = Path(data_dir)
        nat = json.load(open(data_dir / "national_versions.json", encoding="utf-8"))["versions"]
        loc = json.load(open(data_dir / "local_articles.json", encoding="utf-8"))["articles"]
        plans = json.load(open(data_dir / "plans.json", encoding="utf-8"))["plans"]
        for v in nat:
            v["valid_from"], v["valid_to"] = d(v["valid_from"]), d(v["valid_to"])
        self.national = nat
        self.local = loc
        self.chunks = nat + loc
        self.by_id = {c["chunk_id"]: c for c in self.chunks}
        self.plans = sorted(({"plan_id": p["plan_id"], "approved": d(p["approved"])} for p in plans),
                            key=lambda p: p["approved"])
        self.zone = {}
        with open(data_dir / "parcel_zones.csv", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.zone[(row["parcel"], row["plan_id"])] = row["zone"]
        self.parcels = sorted({p for p, _ in self.zone})

    # --- time and place -------------------------------------------------
    def plan_in_force(self, t):
        """P(t): latest plan version approved on or before t (None if none)."""
        cands = [p for p in self.plans if p["approved"] <= t]
        return cands[-1]["plan_id"] if cands else None

    def current_plan(self):
        return self.plans[-1]["plan_id"]

    def zone_of(self, parcel, plan_id):
        return self.zone.get((parcel, plan_id))

    @staticmethod
    def national_valid(v, t):
        return v["valid_from"] <= t and (v["valid_to"] is None or t < v["valid_to"])

    # --- eq. (1) ----------------------------------------------------------
    def applicable(self, parcel, t):
        """A(p, t) = {national versions valid at t} U {local articles of P(t) for zone_P(t)(p)}."""
        ids = {v["chunk_id"] for v in self.national if self.national_valid(v, t)}
        plan = self.plan_in_force(t)
        if plan is not None and parcel is not None:
            z = self.zone_of(parcel, plan)
            ids |= {a["chunk_id"] for a in self.local if a["plan_id"] == plan and a["zone"] == z}
        return ids
