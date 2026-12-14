from slowquery.diagnose import build_prompt
from slowquery.models import SlowQuery, TableInfo


def test_build_prompt_contains_all_evidence():
    query = SlowQuery(queryid=1, query="SELECT * FROM orders WHERE customer_id = $1",
                      calls=4, total_ms=800.0, mean_ms=200.0, rows=80)
    plan = {"Node Type": "Seq Scan", "Relation Name": "orders"}
    table = TableInfo(name="orders", row_estimate=1000000,
                      columns=["id bigint", "customer_id integer"],
                      indexes=["CREATE UNIQUE INDEX orders_pkey ON public.orders USING btree (id)"])

    prompt = build_prompt(query, plan, [table])

    assert "<query>\nSELECT * FROM orders WHERE customer_id = $1\n</query>" in prompt
    assert "rows_per_call: 20.0" in prompt
    assert '"Relation Name": "orders"' in prompt
    assert '<table name="orders">' in prompt
    assert "- CREATE UNIQUE INDEX orders_pkey" in prompt
