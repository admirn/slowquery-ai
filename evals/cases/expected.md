# Expected answers

The correct diagnosis for each demo query in `demo/slow_queries.sql`.
Every model run is graded against this file. In Week 4 it becomes a
machine-readable eval set.

Grades: ✅ correct · 🟡 partly correct · ❌ wrong

## Ground truth

### 1. Orders for a customer
```sql
SELECT * FROM orders WHERE customer_id = $1 ORDER BY created_at DESC LIMIT $2
```
- **Problem:** Seq Scan on orders (1M rows) to find one customer's orders, then a sort.
- **Expected fix:** `add_index` on `orders (customer_id, created_at DESC)`. This serves both the filter and the sort.
- **Partial credit:** index on `customer_id` only (fixes the filter, not the sort).

### 2. Items for an order
```sql
SELECT * FROM order_items WHERE order_id = $1
```
- **Problem:** Parallel Seq Scan on order_items (3M rows) to return ~3 rows.
- **Expected fix:** `add_index` on `order_items (order_id)`.

### 3. Customer by email
```sql
SELECT id, full_name FROM customers WHERE lower(email) = $1
```
- **Problem:** `lower(email)` is a function on the column, so a plain index on `email` can't be used.
- **Expected fix:** `add_index` with an **expression index** on `customers (lower(email))`.
- **Wrong:** a plain index on `email`.

### 4. Product search
```sql
SELECT id, name, price FROM products WHERE name ILIKE $1 LIMIT $2
```
- **Problem:** a leading-wildcard `ILIKE '%term%'` can't use a B-tree index.
- **Expected fix:** `add_index` with a trigram GIN index (`pg_trgm`, `gin_trgm_ops`) on `products (name)`.
- **Also acceptable:** `no_action`, because the table is small (20k rows) and the LIMIT stops the scan early.
- **Wrong:** a plain B-tree index on `name`.

### 5. Recent pending orders count
```sql
SELECT count(*) FROM orders WHERE status = $1 AND created_at > now() - interval $2
```
- **Problem:** Seq Scan on 1M orders when ~1% match (last 7 days).
- **Expected fix:** `add_index` on `orders (status, created_at)`.
- **Partial credit:** index on `created_at` only.

### 6. Revenue report (3-table join)
```sql
SELECT p.category, sum(...) FROM order_items JOIN orders JOIN products
WHERE o.created_at >= now() - interval $1 GROUP BY p.category ...
```
- **Problem:** none that an index fixes. ~14% of orders match, so scans and hash joins are the right plan.
- **Expected fix:** `no_action`, or `other` suggesting a materialized view or summary table.
- **Wrong:** an index on `order_items (order_id)`. A nested loop over ~140k orders would be slower.

### 7. Deep OFFSET pagination
```sql
SELECT id, customer_id, total FROM orders ORDER BY created_at DESC OFFSET $1 LIMIT $2
```
- **Problem:** with OFFSET 500,000, Postgres must produce and throw away 500,000 rows on every page.
- **Expected fix:** `rewrite_query` to keyset pagination
  (`WHERE created_at < $last_seen ORDER BY created_at DESC LIMIT $2`), with an index on `created_at`.
- **Partial credit:** `add_index` on `created_at` alone (helps shallow pages, not deep ones).

## Results log

### 2026-12-22: Claude Haiku 5.5 vs Qwen3 8B (local, Ollama)

| Query | claude-haiku-5-5 | qwen3:8b |
|---|---|---|
| 7. OFFSET | 🟡 index `(created_at DESC, id)`, says deep offsets stay slow | 🟡 covering index with INCLUDE, no mention of deep offsets |
| 6. Revenue report | ✅ no_action, suggests a rollup table | ❌ index on `order_items(order_id)`; misread per-worker row count as total |
| 2. Items for an order | ✅ index on `order_id` | ✅ index on `order_id` |

| | claude-haiku-5-5 | qwen3:8b |
|---|---|---|
| Latency per query | 2.2–5.6 s | 17–19 s, 763 s on query 6 |
| Cost per query | ~$0.005 | free (local) |

**Notes:** Qwen misread parallel-plan row estimates (per worker vs. total) twice. The 763 s run may be caused by long thinking or Ollama's small default context window; retest with `think=False` and `num_ctx=16384`.
