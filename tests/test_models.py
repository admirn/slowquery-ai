from slowquery.models import SlowQuery


def test_slow_query_model():
    q = SlowQuery(
        queryid=1, query="SELECT 1", calls=3, total_ms=30.0, mean_ms=10.0, rows=3
    )
    assert q.mean_ms == 10.0
