# Date- and zone-conditioned retrieval — small end-to-end case

Code for the V0 paper *When the Applicable Rule Depends on a Date and a Parcel*
(A. Ndiaye, F. Boye — Université de Pau et des Pays de l'Adour).

It runs the whole protocol of Sections III–IV on a **small case**:
versioned corpus → applicable rule A(p, t) (eq. 1) → dated questions with expected
answers computed by script → five strategies S0–S4 → structured answers with citations
→ metrics V, O, Z, R@k, A → Table III and Figs. 2–3.

> **Important — the data are a test case, not results.**
> `data/national_versions.json` holds a simplified wording of art. R.431-2 (architect
> threshold: 170 m² before 1 March 2017, 150 m² after, décret n° 2016-1738).
> `data/plans.json`, `local_articles.json` and `parcel_zones.csv` describe a
> **synthetic** municipality (two plan versions, three zones, eight parcels).
> The numbers produced here only show that the pipeline works; do not report them in the paper.

## Run

```bash
python -m pip install -r requirements.txt
python -m unittest -v tests/test_pipeline.py     # 5 checks of A(p,t) and of the expected answers
python run.py                                    # extractive reader, k = 5
python run.py --k 3 5 10                         # several k
```

Outputs in `results/`: `questions.json`, `per_question.csv` (one line per strategy × question,
with retrieved and cited chunks), `results_table.md`, `fig2_correct_version.png`, `fig3_wrong_zone.png`.

### With a language model

Any OpenAI-compatible endpoint works, e.g. a local model served by Ollama:

```bash
ollama pull qwen2.5:7b
python run.py --reader llm --base-url http://localhost:11434/v1 --model qwen2.5:7b --runs 3
```

The model gets the retrieved chunks with their ids and must answer in JSON
`{"value": ..., "citations": [...]}` at temperature 0; the citations are what the metrics score.

## Files

| File | Role |
|---|---|
| `src/corpus.py` | loads the corpus; `plan_in_force(t)`, `zone_of(p, plan)`, `applicable(p, t)` = eq. (1) |
| `src/questions.py` | builds dated questions and their expected chunk and value |
| `src/retriever.py` | TF-IDF retriever restricted to the chunks a strategy allows |
| `src/strategies.py` | S0 model only, S1 static, S2 date only, S3 date + today's zone, S4 date + zone at t |
| `src/reader.py` | extractive reader (no model, deterministic) and LLM reader |
| `src/metrics.py` | V, O, Z, R@k, A per question, scored by script |
| `run.py` | runs everything and writes tables and figures |

## Next steps for the real experiment

1. Replace the synthetic plan by the two plan versions of the chosen municipality
   (regulation split by zone and article; parcel → zone for each plan version).
2. Replace the simplified R.431-2 text by the real versions from the Légifrance API, and add 8–10 articles.
3. Replace TF-IDF by the dense embedding model of the paper, and the extractive reader by the LLM.
