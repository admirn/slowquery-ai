# SlowQuery AI

[![CI](https://github.com/admirn/slowquery-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/admirn/slowquery-ai/actions/workflows/ci.yml)

> An AI agent that finds your slowest PostgreSQL queries, explains why they're slow, and suggests the fix, backed by evidence from the query plan.

🚧 **Work in progress.** See the [roadmap](#roadmap).

<!-- Demo GIF goes here: ![demo](docs/demo.gif) -->

## Example

```
$ slowquery diagnose --limit 1

──────────────── Query 1: 38 ms avg, 5 calls ────────────────
SELECT * FROM order_items WHERE order_id = $1
╭──────────────────────── Diagnosis ────────────────────────╮
│ Parallel sequential scan on order_items filters by        │
│ order_id with no supporting index, reading the whole      │
│ table to return a few rows.                               │
│                                                           │
│ The plan is a Gather over a Parallel Seq Scan on          │
│ order_items with Filter (order_id = $1), estimated over   │
│ roughly 3,000,000 rows to return about 4. The only index  │
│ is the primary key on id, so nothing can serve the        │
│ order_id predicate.                                       │
│                                                           │
│ Fix (add_index, risk: low):                               │
│ CREATE INDEX CONCURRENTLY idx_order_items_order_id        │
│   ON order_items (order_id);                              │
│                                                           │
│ Expected impact: Index Scan touching ~3 rows instead of   │
│ ~3,000,000; latency from ~38 ms to low single-digit ms.   │
╰───────────────────────────────────────────────────────────╯
```

## How it works

```mermaid
flowchart LR
    A[pg_stat_statements] -->|slowest queries| B[Collector]
    B --> C[Inspector]
    C -->|EXPLAIN GENERIC_PLAN<br/>+ schema + indexes| D[Prompt builder]
    D --> E[Claude API<br/>structured output]
    E -->|Pydantic Diagnosis| F[Report]
```

1. **Collect:** read the queries with the highest total execution time from `pg_stat_statements`.
2. **Inspect:** get each query's plan with `EXPLAIN (GENERIC_PLAN, FORMAT JSON)`, then the columns, indexes and row estimates of every table in the plan.
3. **Diagnose:** send the evidence to Claude, which must answer in a fixed schema: problem, explanation, fix type, fix SQL, expected impact and risk.
4. **Report:** print each diagnosis in the terminal.

## Design decisions

- **Plans without running queries.** `pg_stat_statements` stores queries with placeholders (`$1`), so plain `EXPLAIN` fails. PostgreSQL 16's `GENERIC_PLAN` plans them without executing anything, which is safe even on production.
- **Fixing normalized SQL.** Postgres normalizes `interval '7 days'` to `interval $1`, which isn't valid SQL. The inspector rewrites these as `$1::interval` before planning.
- **Structured outputs, not free text.** The response is validated against a Pydantic model, so the rest of the code works with typed fields instead of parsing text. Incomplete responses (for example, cut off by the token limit) raise a clear error.
- **Evidence-based prompts.** The prompt separates query, statistics, plan and tables with XML tags, and the system prompt requires every claim to cite the plan or statistics.

## Safety

- Connects as a **read-only** database user (`slowquery_ro`)
- Only analyzes `SELECT` queries
- Sends only query text, plans and schema to the LLM, never row data
- Suggests changes; never applies them

## Quick start

Requirements: Docker, Python 3.12+, an [Anthropic API key](https://console.anthropic.com).

```bash
# 1. Start Postgres with ~4 million rows of demo data (first start takes 1–2 minutes)
cd demo
docker compose up -d
docker compose logs -f db        # wait for "ready to accept connections", then Ctrl+C

# 2. Run the slow demo queries so Postgres records them
./run_slow_queries.sh

# 3. Install the CLI
cd ..
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env             # then add your ANTHROPIC_API_KEY

# 4. Run it
slowquery check                  # connection and demo data
slowquery analyze                # slowest queries
slowquery inspect                # plans and tables, no AI
slowquery diagnose --limit 3     # AI diagnosis
```

## Run the API with Docker

```bash
cd demo
docker compose --profile api up -d --build
```

Then open http://localhost:8000/docs. The API reads your `ANTHROPIC_API_KEY` from `.env`, and reaches Ollama on your machine at `host.docker.internal`.

## Commands

| Command | What it does |
|---|---|
| `slowquery check` | Checks the connection, `pg_stat_statements`, and demo tables |
| `slowquery analyze` | Lists the slowest queries by total time |
| `slowquery inspect` | Shows each query's top plan node, cost and tables (no API calls) |
| `slowquery diagnose` | Asks Claude to diagnose each query and suggest a fix |

Use `--limit N` to choose how many queries to process. Set `SLOWQUERY_MODEL` in `.env` to change the model (default: `claude-haiku-5-5`).

## Project structure

```
slowquery/
  cli.py          # Typer commands
  collector.py    # reads pg_stat_statements
  inspector.py    # EXPLAIN GENERIC_PLAN, tables, schema, indexes
  diagnose.py     # prompt + Claude structured output
  models.py       # Pydantic models
demo/
  docker-compose.yml, init/, slow_queries.sql
tests/
```

Run tests with `pytest`.

## Roadmap

- [x] Demo database with seeded slow queries
- [x] Collect slow queries from `pg_stat_statements`
- [x] Query plans with `EXPLAIN GENERIC_PLAN`
- [x] AI diagnosis with structured outputs
- [ ] Verify fixes with hypothetical indexes (HypoPG) and before/after timings
- [ ] Local open-weight models via Ollama, with routing between local and frontier models
- [ ] Eval suite measuring accuracy, latency and cost
- [ ] Agent workflow with human approval, and an MCP server
- [ ] MySQL support
