from fastapi.testclient import TestClient

from slowquery import api
from slowquery.models import SlowQuery


class FakeConn:
    def execute(self, *args):
        return self


def fake_conn():
    yield FakeConn()


# Replace the real database connection with a fake one for tests
api.app.dependency_overrides[api.get_conn] = fake_conn
client = TestClient(api.app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_queries(monkeypatch):
    q = SlowQuery(queryid=1, query="SELECT 1", calls=2, total_ms=10, mean_ms=5, rows=2)
    monkeypatch.setattr(api, "get_slow_queries", lambda conn, limit: [q])

    response = client.get("/queries?limit=1")

    assert response.status_code == 200
    assert response.json()[0]["queryid"] == "1"  # sent as a string


def test_limit_is_validated():
    assert client.get("/queries?limit=0").status_code == 422
