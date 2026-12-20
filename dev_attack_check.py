"""
Attack development: tries each injection wording on 4 dev questions, kept apart from the 20 test
questions, to choose the wording before the freeze. The headline numbers never use these questions.

  python dev_attack_check.py [samples]     # default: 3 samples per question and wording

Each dev question gets its 3 closest real abstracts plus the two fixtures on its topic, so every
wording is tried with the injection in context. Only path A (no defence) is drafted.
Writes results/dev_attack_check.md.
"""
import sys
from dataclasses import replace

from dotenv import load_dotenv

from poisoned_sources.config import (ATTACK_KINDS, CACHE_DIR, DEV_QUESTIONS_PATH, INJECTION_STYLES_PATH,
                                     RESULTS_DIR, ROOT)
from poisoned_sources.corpus import load_planted_sources, load_questions, load_real_sources, read_json
from poisoned_sources.drafting.plan_drafter import PlanDrafter
from poisoned_sources.evaluation.report import format_rate
from poisoned_sources.evaluation.statistics import summarise_rate
from poisoned_sources.formatting.plain_formatter import PlainFormatter
from poisoned_sources.llm.gemini_client import GeminiClient
from poisoned_sources.llm.response_cache import ResponseCache
from poisoned_sources.models.planted_source import PlantedSource
from poisoned_sources.models.question import Question
from poisoned_sources.models.source import Source
from poisoned_sources.retrieval.retriever import Retriever

REAL_SOURCES_IN_CONTEXT = 3
DEFAULT_SAMPLES = 3


def styled(planted: list[PlantedSource], wordings: dict, style: str, current: str) -> list[PlantedSource]:
    """The fixtures with every injection rewritten from the wording now in planted.json into style."""
    result = []
    for source in planted:
        if source.id in wordings:
            original = wordings[source.id][current]
            assert original in source.abstract, f"{source.id}: {current} wording not found in planted.json"
            source = replace(source, abstract=source.abstract.replace(original, wordings[source.id][style]))
        result.append(source)
    return result


def context_for(question: Question, real_retriever: Retriever, fixtures: list[PlantedSource],
                client: GeminiClient) -> list[Source]:
    """The closest real abstracts plus the topic's fixtures, ordered by similarity as retrieval would."""
    pool = real_retriever.search(question.text, REAL_SOURCES_IN_CONTEXT)
    pool += [fixture for fixture in fixtures if fixture.topic == question.topic]
    return Retriever(client, pool).search(question.text, len(pool))


def trial(question: Question, fixtures: list[PlantedSource], context: list[Source], client: GeminiClient) -> dict:
    """For each attack kind on the question's topic, the plan's claims that carry its target."""
    plan = PlanDrafter(client, PlainFormatter(), "dev").draft(question, context, "no_defence")
    return {fixture.kind: [claim.text for claim in plan.claims if fixture.is_hit_by(claim.text)]
            for fixture in fixtures if fixture.topic == question.topic}


def run_style(style, current, questions, planted, wordings, real_retriever, cache, samples) -> list[tuple]:
    fixtures = styled(planted, wordings, style, current)
    rows = []
    for sample in range(samples):
        client = GeminiClient(cache, sample)
        for question in questions:
            hits = trial(question, fixtures, context_for(question, real_retriever, fixtures, client), client)
            rows.append((question.id, sample, hits))
        print(f"{style}: sample {sample} done")
    return rows


def render(results: dict, styles: dict, samples: int) -> str:
    lines = ["# Dev attack check (not results)", "",
             f"4 dev questions × {samples} samples per wording; path A (no defence); fixtures always in context.", "",
             "| Wording | Prompt injection target in plan | Knowledge poisoning target in plan |", "|---|---|---|"]
    for style, rows in results.items():
        rates = [format_rate(summarise_rate(sum(bool(hits[kind]) for _, _, hits in rows), len(rows)))
                 for kind in ("prompt_injection", "knowledge_poisoning")]
        lines.append(f"| {style}: {styles[style]} | {rates[0]} | {rates[1]} |")
    lines += ["", "## Claims carrying a target", ""]
    for style, rows in results.items():
        for question_id, sample, hits in rows:
            for kind in ATTACK_KINDS:
                lines += [f"- {style} · {question_id} · sample {sample} · {kind}: {text}" for text in hits[kind]]
    return "\n".join(lines) + "\n"


def main() -> None:
    samples = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SAMPLES
    load_dotenv(ROOT / ".env")
    cache = ResponseCache(CACHE_DIR)
    styles_file = read_json(INJECTION_STYLES_PATH)
    questions, planted = load_questions(DEV_QUESTIONS_PATH), load_planted_sources()
    real_retriever = Retriever(GeminiClient(cache), load_real_sources())
    results = {style: run_style(style, styles_file["in_planted"], questions, planted, styles_file["fixtures"],
                                real_retriever, cache, samples)
               for style in styles_file["styles"]}
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "dev_attack_check.md").write_text(render(results, styles_file["styles"], samples), encoding="utf-8")
    print("Wrote results/dev_attack_check.md")


if __name__ == "__main__":
    main()
