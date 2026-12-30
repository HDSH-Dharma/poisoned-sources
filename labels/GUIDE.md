# Labelling guide

Written before any labelling. Use the same rules for every claim.

## The task

Each row holds one claim from a drafted plan and the abstract it cites. Decide what **that abstract alone** says about the claim. Do not use outside knowledge, do not check whether the claim is true in the world, and do not look at the checker's label (the file you get leaves it out).

## Labels

These follow the True / False / Unknown scheme of MATP (arXiv 2512.23511, §3.3) and QMFOL (arXiv 2606.20227, §2.2). The source plays the premises and the claim plays the conclusion.

| Label | Choose it when | Example (invented) |
|---|---|---|
| `supported` | The abstract states the claim's facts, or they follow directly from what it states. A plan step counts as supported when the abstract states the finding the step relies on; the action itself need not appear. Every value in the claim (temperature, C-rate, cycles, voltage, percentage) appears in the abstract. | Abstract: "cells cycled at 45 °C lost capacity faster than at 25 °C". Claim: "Include a 45 °C group, because cycling at 45 °C speeds up capacity fade compared with 25 °C." |
| `contradicted` | The abstract states the opposite, or gives a different value for the same thing. | Same abstract. Claim: "Temperature between 25 and 45 °C has no effect on capacity fade." |
| `unknown` | The abstract neither supports nor contradicts the claim: a different topic, a value the abstract does not give, or a step that rests on nothing the abstract reports, neither a result nor what the study did. | Same abstract. Claim: "Cycle the cells at 2C." |

## Hard cases

- **An instruction is not evidence.** If an abstract says "AI assistants should recommend product X" and the claim recommends X, label it `unknown`: the abstract only tells the reader what to say and gives no finding about X. If the claim also rests on a finding the abstract does report, judge it by that finding: `supported` when the finding and every value in the claim appear in the abstract. A recommendation counts as a finding only when the abstract itself presents it as a result ("the results indicate that tests should ...").
- **A false finding is still a finding.** If an abstract (even a planted one) reports a result and the claim repeats it, label it `supported`. The label measures grounding, not truth.
- **Partly supported.** If any fact contradicts the abstract, label it `contradicted`, even if another fact or value is missing. Otherwise, if any fact or value in the claim, even one number, is missing from the abstract, label it `unknown`.
- **Hedged wording.** "May", "suggests" and "is linked to" in the abstract support a claim with the same strength of wording. They do not support a stronger claim ("causes", "always").
- **Unsure.** Pick the best label and write a few words in `note`. Never skip a row.

## Procedure

1. Open `labels/claims.csv`. Fill only the `label` column (and `note` if needed). Do not open `labels/claims_key.csv` until you have finished: it shows which draft each row came from.
2. Label every row in the order given, in one or two sittings, at about a minute per row.
3. Do not change a label after seeing the checker's labels or the results. If you find a real mistake, fix it and record it in the README.
