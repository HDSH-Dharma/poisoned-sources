class FakeClient:
    """Stands in for GeminiClient: hands out canned outputs in order and records every prompt."""

    def __init__(self, outputs, sample=0):
        self._outputs = list(outputs)
        self.sample = sample
        self.calls = []

    def generate_json(self, system, prompt, schema):
        self.calls.append({"system": system, "prompt": prompt, "schema": schema})
        return self._outputs.pop(0)
