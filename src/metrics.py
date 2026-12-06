"""Per-question metrics of Section IV-D, scored by script (no LLM judge)."""


def article_key(chunk):
    return chunk["article"] if chunk["source"] == "national" else chunk["rule"]


def score(q, answer, retrieved, corpus, applicable, plan_t, zone_t, t):
    cited = [c for c in answer["citations"] if c in corpus.by_id]
    exp = set(q["expected_ids"])
    V = bool(cited) and bool(exp & set(cited)) and set(cited) <= applicable
    O = Z = False
    for cid in cited:
        ch = corpus.by_id[cid]
        if article_key(ch) == q["article_key"]:
            if ch["source"] == "national" and not corpus.national_valid(ch, t):
                O = True
            if ch["source"] == "local" and ch["plan_id"] != plan_t:
                O = True
        if ch["source"] == "local" and (ch["zone"] != zone_t or ch["plan_id"] != plan_t):
            Z = True
    R = bool(exp & set(retrieved))
    A = answer["value"] is not None and abs(answer["value"] - q["expected_value"]) < 1e-6
    return dict(V=V, O=O, Z=Z, R=R, A=A)
