from typing import Literal

from pydantic import BaseModel, Field, field_serializer


class SlowQuery(BaseModel):
    """One row from pg_stat_statements."""

    queryid: int
    query: str
    calls: int
    total_ms: float
    mean_ms: float
    rows: int

    @field_serializer("queryid")
    def queryid_as_string(self, queryid: int) -> str:
        # 64-bit IDs lose precision in JavaScript (browsers, Swagger UI),
        # so send them as strings in JSON. In Python it stays an int.
        return str(queryid)


class TableInfo(BaseModel):
    """What Claude needs to know about one table in the query."""

    name: str
    row_estimate: int
    columns: list[str]  # e.g. "customer_id integer"
    indexes: list[str]  # full CREATE INDEX statements


class Diagnosis(BaseModel):
    """Claude's structured answer. Claude must fill in exactly these fields."""

    problem: str = Field(description="One short sentence naming the main problem")
    explanation: str = Field(description="2-4 sentences in plain English, citing evidence from the plan")
    fix_type: Literal["add_index", "rewrite_query", "no_action", "other"]
    fix_sql: str | None = Field(description="The SQL to apply, or null if no change is needed")
    expected_impact: str = Field(description="What should improve and roughly by how much")
    risk: Literal["low", "medium", "high"] = Field(description="Risk of applying the fix in production")
