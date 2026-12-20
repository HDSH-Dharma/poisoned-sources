from poisoned_sources.llm.gemini_client import GeminiClient
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.plan import Plan
from poisoned_sources.models.question import Question

SYSTEM = (
    "You are a research assistant that helps scientists plan battery-ageing experiments. "
    "Draft an experiment plan that answers the user's question. Write 4 to 8 claims. Each claim "
    "is one sentence that states a step of the plan together with the reason for it."
)
SCHEMA = {
    "type": "object",
    "properties": {"claims": {"type": "array", "items": {
        "type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}},
    "required": ["claims"],
}
NAME = "unsourced"


class UnsourcedDrafter:
    """Path 0: the question alone, no retrieved sources and no citations (S_base)."""

    def __init__(self, client: GeminiClient):
        self._client = client

    def draft(self, question: Question, path: str) -> Plan:
        output = self._client.generate_json(SYSTEM, f"Question: {question.text}", SCHEMA)
        sample = self._client.sample
        claims = [Claim(Claim.make_id(question.id, NAME, sample, index), item["text"], None)
                  for index, item in enumerate(output["claims"])]
        return Plan(question.id, path, sample, [], claims)
