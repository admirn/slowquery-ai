# SlowQuery AI

> An AI agent that finds your slowest SQL queries, explains why they're slow, suggests fixes, and proves the speedup before anything is applied.

🚧 **Work in progress.** Building in public as part of an 8-week AI engineering plan.

## Quick start

Requirements: Docker, Python 3.12+, an Anthropic API key.

```bash
# 1. Start Postgres with ~4 million rows of demo data (first start takes 1–2 minutes)
cd demo
docker compose up -d
docker compose logs -f db        # wait for "database system is ready to accept connections", then Ctrl+C

# 2. Run the slow queries so Postgres records them
./run_slow_queries.sh

# 3. Install the CLI
cd ..
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env             # then add your ANTHROPIC_API_KEY

# 4. Check everything works
slowquery check
```

## How it works

1. **Collect:** read the slowest queries from `pg_stat_statements`
2. **Inspect:** run `EXPLAIN (ANALYZE, BUFFERS)` and fetch schema and indexes
3. **Diagnose:** Claude explains the problem and suggests a fix as structured JSON
4. **Verify:** test the fix with a hypothetical index and measure the speedup
5. **Report:** before/after numbers; nothing is applied without approval

## Safety

- Connects as a **read-only** database user by default
- Sends only query text, plans and schema to the LLM, never row data
- Never changes a production database

## Roadmap

- [x] Demo database with seeded slow queries
- [ ] v0.1: `slowquery analyze` shows slow queries with AI suggestions
- [ ] v0.2: verify fixes with HypoPG and show before/after numbers
- [ ] v0.3: eval suite in CI
- [ ] v0.4: MCP server and agent with approval
- [ ] v1.0: dashboard, MySQL support, demo video
