"""Reads the slowest queries from pg_stat_statements.

DAY 3 EXERCISE: implement get_slow_queries().

Hints:
- pg_stat_statements has columns: queryid, query, calls, total_exec_time,
  mean_exec_time, rows (times are in milliseconds).
- Order by total_exec_time DESC: a query that is a bit slow but runs
  thousands of times can cost more than one very slow query.
- Leave out noise: queries on pg_catalog / pg_stat_statements itself,
  and statements like BEGIN, COMMIT, SET, SHOW.
- Use a parameterized query (%s) for the limit, never string formatting.
- Return a list of SlowQuery models (see models.py).
"""

import psycopg

from .models import SlowQuery


def get_slow_queries(conn: psycopg.Connection, limit: int = 5) -> list[SlowQuery]:
    raise NotImplementedError("Day 3: implement me!")
