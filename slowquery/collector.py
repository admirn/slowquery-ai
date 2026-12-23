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

SQL = r"""
    select pss.queryid, pss.query, pss.calls, pss.total_exec_time, pss.mean_exec_time, pss.rows
    from pg_stat_statements pss
    where pss.query not ILIKE '%%pg_catalog%%' 
      AND pss.query NOT ILIKE '%%pg_stat_statements%%'
      AND pss.query NOT ILIKE '%%information_schema%%'
      AND pss.query ~* '^\s*(select|with)'
      AND pss.dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
    order by pss.total_exec_time desc
    limit %s
"""


def get_slow_queries(conn: psycopg.Connection, limit: int = 5) -> list[SlowQuery]:
    results = conn.execute(SQL, (limit,)).fetchall()
    return [
        SlowQuery(
            queryid=row[0],
            query=row[1],
            calls=row[2],
            total_ms=row[3],
            mean_ms=row[4],
            rows=row[5],
        )
        for row in results
    ]


def get_query_by_id(conn: psycopg.Connection, queryid: int) -> SlowQuery | None:
    """Return one query from pg_stat_statements by its queryid, or None.

    WEEK 2 EXERCISE (used by POST /diagnose in api.py).

    Hints:
    - Same columns as SQL above, but WHERE pss.queryid = %s instead of LIMIT.
    - Add the same dbid condition, so you only find queries from this database.
    - fetchone() returns None when nothing matches. Return None in that case,
      otherwise build a SlowQuery from the row.
    """

    SQL_SINGLE = r"""
        select pss.queryid, pss.query, pss.calls, pss.total_exec_time, pss.mean_exec_time, pss.rows
        from pg_stat_statements pss
        where pss.query not ILIKE '%%pg_catalog%%' 
          AND pss.query NOT ILIKE '%%pg_stat_statements%%'
          AND pss.query NOT ILIKE '%%information_schema%%'
          AND pss.query ~* '^\s*(select|with)'
          AND pss.dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
          AND pss.queryid = %s
    """
    row = conn.execute(SQL_SINGLE, (queryid, )).fetchone();

    if row is None:
        return None
    return SlowQuery(
                queryid=row[0],
                query=row[1],
                calls=row[2],
                total_ms=row[3],
                mean_ms=row[4],
                rows=row[5],
            )
