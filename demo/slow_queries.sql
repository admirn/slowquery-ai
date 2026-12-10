-- Queries an app might run that are slow on this schema.
-- Each one has a different problem for SlowQuery AI to find.

-- 1. Missing index on a foreign key + sort
SELECT * FROM orders WHERE customer_id = 4242 ORDER BY created_at DESC LIMIT 20;

-- 2. Missing index on a foreign key
SELECT * FROM order_items WHERE order_id = 777777;

-- 3. Function on a column (a plain index on email would not help)
SELECT id, full_name FROM customers WHERE lower(email) = 'user123456@example.com';

-- 4. Leading-wildcard search
SELECT id, name, price FROM products WHERE name ILIKE '%blue%' LIMIT 50;

-- 5. Filter on two columns with no index
SELECT count(*) FROM orders WHERE status = 'pending' AND created_at > now() - interval '7 days';

-- 6. Report: join three tables, filter by date
SELECT p.category, sum(oi.quantity * oi.unit_price) AS revenue
FROM order_items oi
JOIN orders o   ON o.id = oi.order_id
JOIN products p ON p.id = oi.product_id
WHERE o.created_at >= now() - interval '30 days'
GROUP BY p.category
ORDER BY revenue DESC;

-- 7. Deep OFFSET pagination
SELECT id, customer_id, total FROM orders ORDER BY created_at DESC OFFSET 500000 LIMIT 50;
