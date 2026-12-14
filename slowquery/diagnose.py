"""Asks Claude to diagnose one slow query.

Day 4, part B.
"""

import json
import os

from anthropic import Anthropic
from pydantic import ValidationError

from .models import Diagnosis, SlowQuery, TableInfo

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


def diagnose(query: SlowQuery, plan: dict, tables: list[TableInfo]) -> Diagnosis:
    """Send the evidence to Claude and get a typed Diagnosis back."""
    client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment (.env)
    try:
        response = client.messages.parse(
            model=os.environ.get("SLOWQUERY_MODEL", "claude-haiku-5-5"),
            max_tokens=4096,  # room for reasoning plus the answer
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": build_prompt(query, plan, tables)}],
            output_format=Diagnosis,
        )
    except ValidationError as e:
        # parse() validates the JSON before returning. Incomplete JSON almost
        # always means the answer hit max_tokens and was cut off.
        raise RuntimeError(
            "Claude's answer was incomplete JSON, probably cut off by max_tokens. "
            "Raise max_tokens in diagnose.py."
        ) from e
    return response.parsed_output
