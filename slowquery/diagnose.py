"""Asks Claude to diagnose one slow query.

DAY 4 EXERCISE, PART B: implement build_prompt() and diagnose().
"""

import json
import os

from anthropic import Anthropic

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
    """Put all the evidence into one message for Claude.

    Hints:
    - Include: the query text, calls, mean_ms, rows per call
      (rows / calls), the plan (json.dumps(plan, indent=2)), and for each
      table its row estimate, columns and existing indexes.
    - Use clear section labels or XML-style tags like <query>...</query>.
      Claude follows clearly separated sections much better than one blob.
    """
    raise NotImplementedError("Day 4 part B: implement me!")


def diagnose(query: SlowQuery, plan: dict, tables: list[TableInfo]) -> Diagnosis:
    """Send the evidence to Claude and get a Diagnosis back.

    Hints:
    - client = Anthropic()  reads ANTHROPIC_API_KEY from the environment.
    - Use client.messages.parse(...) with:
        model=os.environ.get("SLOWQUERY_MODEL", "claude-haiku-5-5"),
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_prompt(...)}],
        output_format=Diagnosis,
    - The result is in response.parsed_output (already a Diagnosis).
    - Docs: https://platform.claude.com/docs/en/build-with-claude/structured-outputs
    """
    raise NotImplementedError("Day 4 part B: implement me!")
