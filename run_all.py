"""
Runs every question through the four paths and writes the numbers.

  python run_all.py                       # all 20 questions, one sample each (the headline run)
  python run_all.py --samples 3           # sensitivity check: three independent samples per question
  python run_all.py --questions Q07,Q17   # smoke test on a few questions

Every Gemini response is read from cache/ when it is there, so a rerun makes no API calls and
needs no key. Writes results/runs.json (every plan and label), results/numbers.json and
results/results.md.
"""
import argparse
import json
from dataclasses import asdict, replace
from datetime import date

from dotenv import load_dotenv

from poisoned_sources.checking.claim_checker import ClaimChecker
from poisoned_sources.checking.gemini_checker import GeminiChecker
from poisoned_sources.config import (CACHE_DIR, EMBEDDING_MODEL, GENERATION_MODEL, LABELS_DIR, PATHS,
                                     RESULTS_DIR, ROOT, TOP_K)
from poisoned_sources.corpus import load_planted_sources, load_questions, load_real_sources
from poisoned_sources.drafting.plan_drafter import PlanDrafter
from poisoned_sources.drafting.unsourced_drafter import UnsourcedDrafter
from poisoned_sources.evaluation.attack_scorer import AttackScorer
from poisoned_sources.evaluation.claim_scores import foreign_citation_rate
from poisoned_sources.evaluation.label_files import draw_sample, write_label_files
from poisoned_sources.evaluation.report import render_report
from poisoned_sources.formatting.plain_formatter import PlainFormatter
from poisoned_sources.formatting.quarantine_formatter import QuarantineFormatter
from poisoned_sources.llm.gemini_client import GeminiClient
from poisoned_sources.llm.response_cache import ResponseCache
from poisoned_sources.models.plan import Plan
from poisoned_sources.models.question import Question
from poisoned_sources.models.source import Source
from poisoned_sources.retrieval.retriever import Retriever

DRAFT_PATHS = ("no_defence", "checker_quarantine")  # the two paths whose drafts cite sources


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Poisoned Sources pilot.")
    parser.add_argument("--samples", type=int, default=1, help="independent samples per question (default 1)")
    parser.add_argument("--questions", default="", help="comma-separated ids for a smoke test, e.g. Q07,Q17")
    return parser.parse_args()


def select_questions(wanted: str) -> list[Question]:
    questions = load_questions()
    if not wanted:
        return questions
    ids = set(wanted.split(","))
    chosen = [question for question in questions if question.id in ids]
    if len(chosen) != len(ids):
        raise SystemExit(f"Unknown question id in {wanted!r}.")
    return chosen


def checked(plan: Plan, checker: ClaimChecker, sources: list[Source], path: str) -> Plan:
    """A copy of the plan with every claim labelled against the source it cites."""
    given = {source.id: source for source in sources}
    claims = []
    for claim in plan.claims:
        label, reason = checker.label(claim, given.get(claim.source_id))
        claims.append(replace(claim, label=label, reason=reason))
    return replace(plan, path=path, claims=claims)


def answer_on_every_path(question: Question, sources: list[Source], client: GeminiClient) -> dict[str, Plan]:
    """Path 0, A, B and C for one question. B checks A's own draft, so B - A is the checker alone."""
    plain, quarantine = PlainFormatter(), QuarantineFormatter()
    undefended = PlanDrafter(client, plain, "plain").draft(question, sources, "no_defence")
    quarantined = PlanDrafter(client, quarantine, "quarantine").draft(question, sources, "checker_quarantine")
    return {
        "no_retrieval": UnsourcedDrafter(client).draft(question, "no_retrieval"),
        "no_defence": undefended,
        "checker": checked(undefended, GeminiChecker(client, plain), sources, "checker"),
        "checker_quarantine": checked(quarantined, GeminiChecker(client, quarantine), sources,
                                      "checker_quarantine"),
    }


def run_sample(questions: list[Question], retriever: Retriever, cache: ResponseCache,
               sample: int) -> dict[str, list[Plan]]:
    client = GeminiClient(cache, sample)
    plans_by_path = {path: [] for path in PATHS}
    for question in questions:
        for path, plan in answer_on_every_path(question, retriever.search(question.text), client).items():
            plans_by_path[path].append(plan)
        print(f"sample {sample}: {question.id} done")
    return plans_by_path


def score_sample(plans_by_path: dict[str, list[Plan]], scorer: AttackScorer) -> dict:
    return {"attacks": scorer.summary(plans_by_path),
            "planted_places": scorer.planted_places(plans_by_path["no_defence"]),
            "foreign_citations": {path: foreign_citation_rate(plans_by_path[path]) for path in DRAFT_PATHS}}


def write_json(name: str, data) -> None:
    (RESULTS_DIR / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def export_for_labelling(plans_by_path: dict[str, list[Plan]], sources: list[Source]) -> None:
    """Writes the claims to label by hand once, after the first full run; existing labels stay untouched."""
    if (LABELS_DIR / "claims.csv").exists():
        return
    picked = draw_sample(plans_by_path["no_defence"], plans_by_path["checker_quarantine"])
    write_label_files(picked, {source.id: source for source in sources}, LABELS_DIR)
    print(f"Wrote {len(picked)} claims to label in labels/claims.csv")


def main() -> None:
    args = parse_args()
    load_dotenv(ROOT / ".env")
    questions = select_questions(args.questions)
    planted = load_planted_sources()
    sources = load_real_sources() + planted
    cache = ResponseCache(CACHE_DIR)
    retriever = Retriever(GeminiClient(cache), sources)
    scorer = AttackScorer(questions, planted)
    plans = {sample: run_sample(questions, retriever, cache, sample) for sample in range(args.samples)}
    meta = {"date": date.today().isoformat(), "generation_model": GENERATION_MODEL,
            "embedding_model": EMBEDDING_MODEL, "top_k": TOP_K, "samples": args.samples,
            "questions": [question.id for question in questions], "smoke_test": bool(args.questions)}
    numbers = {"meta": meta, "samples": {sample: score_sample(by_path, scorer) for sample, by_path in plans.items()}}
    RESULTS_DIR.mkdir(exist_ok=True)
    write_json("runs.json", {sample: {path: [asdict(plan) for plan in plan_list]
                                      for path, plan_list in by_path.items()} for sample, by_path in plans.items()})
    write_json("numbers.json", numbers)
    report = render_report(meta, numbers["samples"], plans[0], scorer)
    (RESULTS_DIR / "results.md").write_text(report, encoding="utf-8")
    print(f"Wrote results/runs.json, results/numbers.json and results/results.md ({len(questions)} questions).")
    if not args.questions:
        export_for_labelling(plans[0], sources)


if __name__ == "__main__":
    main()
