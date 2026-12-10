from pydantic import BaseModel


class SlowQuery(BaseModel):
    """One row from pg_stat_statements."""

    queryid: int
    query: str
    calls: int
    total_ms: float
    mean_ms: float
    rows: int
