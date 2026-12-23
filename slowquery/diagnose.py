"""Builds the diagnosis prompt and asks the chosen model (Claude or Ollama)."""

import json

from .models import Diagnosis, SlowQuery, TableInfo
from .providers import Provider

SYSTEM_PROMPT = """You are a senior PostgreSQL performance engineer.
You receive one slow query, its runtime statistics, its query plan, and the
schema of the tables it uses. Diagnose the main reason it is slow and propose
the single most effective fix.

Rules:
- Base every claim on evidence in the plan or statistics (e.g. "Seq Scan on
  orders reading ~1,000,000 rows to return 20").
- Prefer the smallest safe fix. Check the existing indexes before suggesting one.
- Index SQL must use CREATE INDEX CONCURRENTLY so it doesn't lock the table.
- If the query is already efficient, say so and use fix_type "no_action".
"""


def build_prompt(query: SlowQuery, plan: dict, tables: list[TableInfo]) -> str:
    """Put all the evidence for one query into a single message for Claude."""
    rows_per_call = query.rows / query.calls if query.calls else 0

    parts = [
        "<query>",
        query.query,
        "</query>",
        "",
        "<statistics>",
        f"calls: {query.calls}",
        f"mean_ms: {query.mean_ms:.1f}",
        f"rows_per_call: {rows_per_call:.1f}",
        "</statistics>",
        "",
        "<plan>",
        json.dumps(plan, indent=2),
        "</plan>",
    ]

    for t in tables:
        parts += [
            "",
            f'<table name="{t.name}">',
            f"row_estimate: {t.row_estimate}",
            f"columns: {', '.join(t.columns)}",
            "indexes:",
            *[f"- {index}" for index in t.indexes],
            "</table>",
        ]

    return "\n".join(parts)


def diagnose(
    query: SlowQuery, plan: dict, tables: list[TableInfo], provider: Provider
) -> Diagnosis:
    """Build the prompt and let the chosen provider (Claude or Ollama) answer."""
    return provider.diagnose(SYSTEM_PROMPT, build_prompt(query, plan, tables))


async def adiagnose(
    query: SlowQuery, plan: dict, tables: list[TableInfo], provider: Provider
) -> Diagnosis:
    """Async version: other work can run while we wait for the model."""
    return await provider.adiagnose(SYSTEM_PROMPT, build_prompt(query, plan, tables))
