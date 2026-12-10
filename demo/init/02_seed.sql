-- About 4.2 million rows. Takes 1-2 minutes on first start.
INSERT INTO customers (email, full_name, country, created_at)
SELECT 'user' || g || '@example.com',
       'Customer ' || g,
       (ARRAY['ME','RS','DE','US','GB','TR','FR','IT'])[1 + g % 8],
       now() - (random() * 1000)::int * interval '1 day'
FROM generate_series(1, 200000) g;

INSERT INTO products (name, category, price)
SELECT 'Product ' || g || ' ' || (ARRAY['blue','red','green','black','white','silver'])[1 + g % 6],
       (ARRAY['books','electronics','toys','garden','sports','fashion','food','beauty','home','auto'])[1 + g % 10],
       round((5 + random() * 495)::numeric, 2)
FROM generate_series(1, 20000) g;

INSERT INTO orders (customer_id, status, total, created_at)
SELECT 1 + floor(random() * 200000)::int,
       (ARRAY['pending','paid','shipped','delivered','cancelled'])[1 + floor(random() * 5)::int],
       round((10 + random() * 990)::numeric, 2),
       now() - random() * interval '730 days'
FROM generate_series(1, 1000000);

INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT 1 + floor(random() * 1000000)::bigint,
       1 + floor(random() * 20000)::int,
       1 + floor(random() * 5)::int,
       round((5 + random() * 495)::numeric, 2)
FROM generate_series(1, 3000000);

ANALYZE;

-- Read-only user for SlowQuery AI (safety rule: never connect as a superuser)
CREATE ROLE slowquery_ro LOGIN PASSWORD 'readonly';
GRANT CONNECT ON DATABASE shop TO slowquery_ro;
GRANT USAGE ON SCHEMA public TO slowquery_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO slowquery_ro;
GRANT pg_read_all_stats TO slowquery_ro;
