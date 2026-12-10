#!/usr/bin/env bash
# Runs the slow queries several times so they show up in pg_stat_statements.
set -euo pipefail
cd "$(dirname "$0")"
RUNS=${1:-5}
for i in $(seq 1 "$RUNS"); do
  echo "Run $i/$RUNS..."
  docker compose exec -T db psql -q -U slowquery -d shop -f /demo/slow_queries.sql > /dev/null
done
echo "Done. Run 'slowquery analyze' to see them (after Day 3)."
