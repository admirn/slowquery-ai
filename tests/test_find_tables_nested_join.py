from slowquery.inspector import find_tables


def test_find_tables_nested_join():
    plan = {
        "Node Type": "Hash Join",
        "Plans": [
            {"Node Type": "Seq Scan", "Relation Name": "orders"},
            {
                "Node Type": "Hash",
                "Plans": [
                    {"Node Type": "Seq Scan", "Relation Name": "customers"},
                ],
            },
        ],
    }
    assert find_tables(plan) == {"orders", "customers"}


def test_find_tables_no_tables():
    assert find_tables({"Node Type": "Result"}) == set()
