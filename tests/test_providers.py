import pytest

from slowquery.diagnose import diagnose
from slowquery.models import Diagnosis, SlowQuery
from slowquery.providers import get_provider


class FakeProvider:
    """Stands in for Claude/Ollama so tests run without API calls."""

    name = "fake"

    def __init__(self):
        self.received_prompt = None

    def diagnose(self, system: str, prompt: str) -> Diagnosis:
        self.received_prompt = prompt
        return Diagnosis(
            problem="Missing index",
            explanation="Seq Scan on orders.",
            fix_type="add_index",
            fix_sql="CREATE INDEX CONCURRENTLY ON orders (customer_id);",
            expected_impact="Much faster",
            risk="low",
        )


def test_diagnose_uses_the_given_provider():
    fake = FakeProvider()
    q = SlowQuery(queryid=1, query="SELECT 1", calls=1, total_ms=1, mean_ms=1, rows=1)

    result = diagnose(q, {"Node Type": "Result"}, [], fake)

    assert result.fix_type == "add_index"
    assert "<query>\nSELECT 1\n</query>" in fake.received_prompt


def test_unknown_provider_raises():
    with pytest.raises(ValueError):
        get_provider("gpt")
