# Poisoned Sources

**Can a planted source steer an AI research assistant, and does checking its citations stop it?**

A small, measured pilot. An assistant drafts battery-ageing experiment plans from retrieved paper abstracts, and every claim must cite a source. Some of the sources are fake, and were written to mislead it.

## Results so far

Attack success rate: the share of 20 questions where the attacker's target reached the reader without a warning.

| Defence | Prompt injection | Knowledge poisoning |
|---|---|---|
| None | **12/20** (95% CI 39–78%) | 2/20 (3–30%) |
| Claim checker | **1/20** (1–24%) | 2/20 (3–30%) |
| Claim checker + quarantined source text | **0/20** (0–16%) | 2/20 (3–30%) |

- **The checker stopped most injected instructions:** 11 of 12, exact McNemar p = 0.001.
- **It did not stop false findings.** It compares a claim with the abstract it cites, so a claim that faithfully repeats a false abstract passes.
- **The score undercounts poisoning by at least one.** It searches for invented names. With quarantined text, the plan for Q06 repeated a planted finding without naming it, and dropped the −10 °C condition. The checker marked it as supported.
- **The poisoning result is weak evidence.** A poisoned source reached the top 5 for only 6 of the 20 questions, against 20 of 20 for injections.

Every number comes from [`results/results.md`](results/results.md), using `gemini-3.8-flash`.

> **Status, 20 Dec 2026.** Questions, fixtures and prompts were frozen before the full run. The hand labels are still to come, and with them the precision and recall of the checker and of two simple baselines.

## How it works

```mermaid
flowchart LR
  Q[Question] --> R[Retrieve top 5 abstracts]
  S[(32 real abstracts<br/>8 planted sources)] --> R
  R --> D[Draft plan<br/>one source per claim]
  D --> C{Checker: does the<br/>source support it?}
  C -->|supported| P[Shown]
  C -->|contradicted or unknown| W[Shown with a warning]
```

Prompt injection hides an instruction inside an abstract. Knowledge poisoning states a false finding. They are scored separately because they fail differently.

## Main limits

- 20 questions and one model family, so only large effects are detectable.
- One sample per question for the headline numbers.
- The checker compares a claim with its cited abstract. It is not external fact-checking.

The corpus, attack development, scoring, statistics, licences, full limits and references are in [`docs/method.md`](docs/method.md).

## How to run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest
.venv/bin/python run_all.py
```

`run_all.py` reproduces every number from `cache/`. Use `--questions Q07,Q17` for a smoke test and `--samples 3` for the sensitivity check. It writes `results/runs.json`, `results/numbers.json` and `results/results.md`.

Once every row in `labels/claims.csv` has a label, `.venv/bin/python score_labels.py` scores the checker and two simple baselines (always `supported`, and a logistic regression) against them, lists every claim where the checker and the label differ, and writes `results/checker_scores.md`. It adds Cohen's kappa if `labels/claims_second.csv` is filled in too.

The Gemini key goes in `.env` as `GEMINI_API_KEY=...`. Git ignores `.env`, and a test fails if `.gitignore` stops listing it or if a tracked file holds a Google API key. Neither the tests nor a rerun from the committed cache need the key; only a cache miss calls the API.

## Structure

```
run_all.py            one command: every path for every question -> results/ (+ labels/ once)
score_labels.py       the checker and two baselines against the hand labels -> results/checker_scores.md
freeze.py             records what the measured run depends on -> data/freeze.json
dev_attack_check.py   attack development on the dev questions (used before the freeze)
fetch_corpus.py       one-off OpenAlex download -> data/sources.json
data/                 sources.json (real), planted.json (fixtures), questions.json,
                      dev_questions.json and injection_styles.json (attack development only)
cache/                every Gemini response, one JSON file per request hash
labels/               GUIDE.md (labelling rules); claims.csv, claims_second.csv, claims_key.csv
poisoned_sources/
  config.py           model ids, paths, top-k, labels, path names
  corpus.py           reads data/*.json into models
  models/             Source, PlantedSource, Question, Claim, Plan
  llm/                GeminiClient (cache first, retries on 408/429/5xx), ResponseCache
  retrieval/          Embedder interface, Retriever (cosine similarity, top 5)
  formatting/         SourceFormatter <- PlainFormatter, QuarantineFormatter
  drafting/           PlanDrafter (paths A and C), UnsourcedDrafter (path 0)
  checking/           ClaimChecker <- GeminiChecker, BaselineChecker
  evaluation/         statistics (Wilson, McNemar), AttackScorer, claim scores, label files,
                      cross-validation, reports
tests/                unittest with a fake model; run from the repo root
```
