"""End-to-end run: corpus -> questions -> 5 strategies -> answers -> metrics -> tables and figures.

Usage:
  python run.py                      # extractive reader, k=5
  python run.py --k 3 10             # several k values
  python run.py --reader llm --base-url http://localhost:11434/v1 --model qwen2.5:7b
"""
import argparse, csv, json, sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.corpus import Corpus
from src.questions import build_questions
from src.retriever import Retriever
from src.strategies import STRATEGIES, LABELS, allowed_chunks
from src.reader import ExtractiveReader, LLMReader
from src.metrics import score

METRICS = ["V", "O", "Z", "R", "A"]


def mean(rows, m):
    return sum(r[m] for r in rows) / len(rows) if rows else float("nan")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results")
    ap.add_argument("--k", type=int, nargs="+", default=[5])
    ap.add_argument("--today", default="2026-12-01", help="date used by S1 and S3 as 'today'")
    ap.add_argument("--reader", choices=["extractive", "llm"], default="extractive")
    ap.add_argument("--base-url", default="http://localhost:11434/v1")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--api-key", default="none")
    ap.add_argument("--runs", type=int, default=1)
    a = ap.parse_args(argv)

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    c = Corpus(a.data)
    qs = build_questions(c)
    json.dump(qs, open(out / "questions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ret = Retriever(c.chunks)
    reader = ExtractiveReader() if a.reader == "extractive" else LLMReader(a.base_url, a.model, a.api_key)
    today = date.fromisoformat(a.today)
    print(f"{len(c.chunks)} chunks, {len(qs)} questions "
          f"({sum(q['family']=='national' for q in qs)} national, {sum(q['family']=='local' for q in qs)} local), "
          f"reader={reader.name}")

    rows = []
    for k in a.k:
        for run in range(a.runs):
            for s in STRATEGIES:
                for q in qs:
                    t = date.fromisoformat(q["date"])
                    plan_t = c.plan_in_force(t)
                    zone_t = c.zone_of(q["parcel"], plan_t)
                    retrieved = ret.search(q["text"], allowed_chunks(s, c, q["parcel"], t, today), k)
                    ans = reader.answer(q["text"], retrieved, c)
                    m = score(q, ans, retrieved, c, c.applicable(q["parcel"], t), plan_t, zone_t, t)
                    rows.append(dict(k=k, run=run, strategy=s, qid=q["qid"], family=q["family"],
                                     zone_changed=q["zone_changed"], date=q["date"], parcel=q["parcel"],
                                     answer=ans["value"], expected=q["expected_value"],
                                     cited="|".join(ans["citations"]), retrieved="|".join(retrieved), **m))

    with open(out / "per_question.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    # summary table (Table III of the paper), one per k
    lines = []
    for k in a.k:
        lines += [f"\n### k = {k}  (all questions, mean over runs)\n",
                  "| Strategy | V | O | Z | R@k | A | V national | V local |",
                  "|---|---|---|---|---|---|---|---|"]
        for s in STRATEGIES:
            r = [x for x in rows if x["k"] == k and x["strategy"] == s]
            nat = [x for x in r if x["family"] == "national"]; loc = [x for x in r if x["family"] == "local"]
            lines.append(f"| {LABELS[s]} | " + " | ".join(f"{mean(r, m):.2f}" for m in METRICS)
                         + f" | {mean(nat, 'V'):.2f} | {mean(loc, 'V'):.2f} |")
    (out / "results_table.md").write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    print("\n".join(lines))

    # figures (Fig. 2 and Fig. 3 of the paper), for the first k
    k0 = a.k[0]
    r0 = [x for x in rows if x["k"] == k0]
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.8), sharey=True)
    for ax, fam in zip(axes, ["national", "local"]):
        vals = [mean([x for x in r0 if x["strategy"] == s and x["family"] == fam], "V") for s in STRATEGIES]
        ax.bar(STRATEGIES, vals, color="#2F6B55")
        ax.set_title(f"{fam} questions"); ax.set_ylim(0, 1.05)
    axes[0].set_ylabel("correct-version rate V")
    fig.tight_layout(); fig.savefig(out / "fig2_correct_version.png", dpi=200); plt.close(fig)

    fig, ax = plt.subplots(figsize=(4.5, 2.8))
    w = 0.38
    for j, (grp, lab, col) in enumerate([(True, "zone changed", "#B4532A"), (False, "zone unchanged", "#8AA9C1")]):
        vals = [mean([x for x in r0 if x["strategy"] == s and x["family"] == "local" and x["zone_changed"] == grp], "Z")
                for s in STRATEGIES]
        ax.bar([i + (j - 0.5) * w for i in range(len(STRATEGIES))], vals, w, label=lab, color=col)
    ax.set_xticks(range(len(STRATEGIES))); ax.set_xticklabels(STRATEGIES)
    ax.set_ylabel("wrong-zone rate Z"); ax.set_ylim(0, 1.05); ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(out / "fig3_wrong_zone.png", dpi=200); plt.close(fig)
    print(f"\nWritten to {out}/: questions.json, per_question.csv, results_table.md, fig2_correct_version.png, fig3_wrong_zone.png")
    return rows


if __name__ == "__main__":
    main()
