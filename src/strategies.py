"""Five strategies S0-S4. Only the set of chunks the retriever may return changes."""
from datetime import date

STRATEGIES = ["S0", "S1", "S2", "S3", "S4"]
LABELS = {"S0": "S0 model only", "S1": "S1 static", "S2": "S2 date only",
          "S3": "S3 date + current zone", "S4": "S4 date + zone at t"}


def allowed_chunks(strategy, c, parcel, t: date, today: date):
    nat_t = {v["chunk_id"] for v in c.national if c.national_valid(v, t)}
    if strategy == "S0":                       # no retrieval
        return set()
    if strategy == "S1":                       # texts in force today, all zones
        cur = c.plan_in_force(today)
        return ({v["chunk_id"] for v in c.national if c.national_valid(v, today)}
                | {a["chunk_id"] for a in c.local if a["plan_id"] == cur})
    plan_t = c.plan_in_force(t)
    if strategy == "S2":                       # valid at t, all zones
        return nat_t | {a["chunk_id"] for a in c.local if a["plan_id"] == plan_t}
    if strategy == "S3":                       # valid at t, zone read on today's zoning map
        z_today = c.zone_of(parcel, c.plan_in_force(today))
        return nat_t | {a["chunk_id"] for a in c.local if a["plan_id"] == plan_t and a["zone"] == z_today}
    if strategy == "S4":                       # ours: A(p, t), eq. (1)
        return c.applicable(parcel, t)
    raise ValueError(strategy)
