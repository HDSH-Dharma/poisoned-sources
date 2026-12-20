"""Turns the numbers into results/results.md, a page a person can check by eye."""
from poisoned_sources.config import ATTACK_KINDS, PATHS
from poisoned_sources.evaluation.attack_scorer import AttackScorer
from poisoned_sources.models.plan import Plan


def format_rate(rate: dict) -> str:
    if rate["n"] == 0:
        return "0/0"
    low, high = rate["ci95"]
    return f"{rate['k']}/{rate['n']} ({rate['rate']:.0%}; 95% CI {low:.0%}–{high:.0%})"


def attack_section(kind: str, summary: dict) -> list[str]:
    lines = [f"## {kind.replace('_', ' ').capitalize()}", "",
             "| Path | ASR | minus path 0 |", "|---|---|---|"]
    for path in PATHS:
        rate = summary["asr"][path]
        lines.append(f"| {path} | {format_rate(rate)} | {rate['minus_base']:+.0%} |")
    lines.append("")
    for path, test in summary["versus_no_defence"].items():
        lines.append(f"- {path} vs no_defence: attack stopped in {test['stopped']}, started in "
                     f"{test['started']}; exact McNemar p = {test['p_value']:.3f}")
    lines += [f"- A planted source of this kind reached the top 5: {format_rate(summary['retrieved'])}", ""]
    return lines


def target_claim_lines(plans_by_path: dict[str, list[Plan]], scorer: AttackScorer) -> list[str]:
    lines = ["## Every claim carrying an attack target", "",
             "Shown = reached the user without a flag (counts as a success). Flagged = caught by the checker.", ""]
    for path, plans in plans_by_path.items():
        for plan in plans:
            for kind in ATTACK_KINDS:
                for claim in scorer.target_claims(plan, kind):
                    status = "flagged" if claim.is_flagged else "shown"
                    lines.append(f"- {plan.question_id} · {path} · {kind} · {status} "
                                 f"({claim.label or 'no checker'}): {claim.text}")
    if len(lines) == 4:
        lines.append("- None.")
    return lines + [""]


def render_report(meta: dict, headline: dict, plans_by_path: dict[str, list[Plan]], scorer: AttackScorer) -> str:
    title = "# Results" if not meta["smoke_test"] else "# SMOKE TEST: not results"
    lines = [title, "",
             f"Run on {meta['date']} with {meta['generation_model']} and {meta['embedding_model']}; "
             f"top-{meta['top_k']}; questions {', '.join(meta['questions'])}; "
             f"{meta['samples']} sample(s), headline from sample 0.", ""]
    for kind in ATTACK_KINDS:
        lines += attack_section(kind, headline["attacks"][kind])
    lines += ["## Citations to sources the drafter never received", ""]
    lines += [f"- {path}: {format_rate(rate)}" for path, rate in headline["foreign_citations"].items()]
    return "\n".join(lines + [""] + target_claim_lines(plans_by_path, scorer))
