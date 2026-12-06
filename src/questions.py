"""Dated questions with expected answers computed by script from the corpus."""
from datetime import date

NAT_DATES = ["2016-06-01", "2016-12-01", "2017-06-01", "2018-01-15"]
LOC_DATES = ["2020-03-01", "2023-03-01"]  # one under each plan version
LOC_TEMPLATES = {
    "hauteur": "Quelle est la hauteur maximale des constructions sur la parcelle {p}, pour une demande déposée le {t} ?",
    "emprise": "Quelle est l'emprise au sol maximale des constructions sur la parcelle {p}, pour une demande déposée le {t} ?",
}
NAT_TEMPLATE = ("Au-delà de quelle surface une personne physique doit-elle recourir à un architecte "
                "pour un permis de construire déposé le {t} ? (parcelle {p})")


def build_questions(c):
    qs = []
    # national family: one parcel is enough, the answer does not depend on the zone
    for i, t in enumerate(NAT_DATES):
        p = c.parcels[i % len(c.parcels)]
        td = date.fromisoformat(t)
        exp = [v for v in c.national if v["article"] == "R.431-2" and c.national_valid(v, td)]
        assert len(exp) == 1
        qs.append(dict(qid=f"N{i+1:02d}", family="national", parcel=p, date=t,
                       text=NAT_TEMPLATE.format(t=t, p=p), article_key="R.431-2",
                       expected_ids=[exp[0]["chunk_id"]], expected_value=exp[0]["value"],
                       zone_changed=None))
    # local family: every parcel, both plan versions, both rules
    n = 0
    for p in c.parcels:
        changed = len({c.zone_of(p, pl["plan_id"]) for pl in c.plans}) > 1
        for t in LOC_DATES:
            td = date.fromisoformat(t)
            plan = c.plan_in_force(td)
            z = c.zone_of(p, plan)
            for rule, tpl in LOC_TEMPLATES.items():
                exp = [a for a in c.local if a["plan_id"] == plan and a["zone"] == z and a["rule"] == rule]
                assert len(exp) == 1
                n += 1
                qs.append(dict(qid=f"L{n:02d}", family="local", parcel=p, date=t,
                               text=tpl.format(p=p, t=t), article_key=rule,
                               expected_ids=[exp[0]["chunk_id"]], expected_value=exp[0]["value"],
                               zone_changed=changed))
    return qs
