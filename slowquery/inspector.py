"""Gathers the evidence for one query: its plan and the tables it touches.

DAY 4 EXERCISE, PART A: implement explain_generic() and find_tables().
get_table_info() is done for you.
"""

import re

import psycopg

from .models import TableInfo

# pg_stat_statements turns  interval '7 days'  into  interval $1,
# which isn't valid SQL. Rewrite typed placeholders as  $1::interval.
TYPED_PLACEHOLDER = re.compile(r"\b(interval|date|timestamptz|timestamp|time)\s+(\$\d+)", re.IGNORECASE)


def explain_generic(conn: psycopg.Connection, query: str) -> dict:
    query = query.strip().rstrip(";")
    if not query:
        raise ValueError("query is empty")
    if ";" in query:
        raise ValueError("only one statement can be explained")
    query = TYPED_PLACEHOLDER.sub(r"\2::\1", query)

    result = conn.execute(f"EXPLAIN (GENERIC_PLAN, FORMAT JSON) {query}").fetchone()[0]
    return result[0]["Plan"]

    



def find_tables(plan: dict) -> set[str]:
    tables = set()
    if "Relation Name" in plan:
        tables.add(plan["Relation Name"])
    for child in plan.get("Plans", []):
        tables |= find_tables(child)
    return tables


def get_table_info(conn: psycopg.Connection, table: str) -> TableInfo:
    """Columns, indexes and estimated row count for one table."""
    row_estimate = conn.execute(
        "SELECT reltuples::bigint FROM pg_class WHERE relname = %s AND relkind = 'r'",
        (table,),
    ).fetchone()[0]
    columns = [
        f"{name} {dtype}"
        for name, dtype in conn.execute(
            "SELECT column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = %s ORDER BY ordinal_position",
            (table,),
        )
    ]
    indexes = [
        row[0]
        for row in conn.execute(
            "SELECT indexdef FROM pg_indexes WHERE schemaname = 'public' AND tablename = %s",
            (table,),
        )
    ]
    return TableInfo(name=table, row_estimate=row_estimate, columns=columns, indexes=indexes)
