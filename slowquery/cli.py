import os
import time

import psycopg
import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .collector import get_slow_queries
from .diagnose import diagnose as ai_diagnose
from .providers import get_provider
from .inspector import explain_generic, find_tables, get_table_info

load_dotenv()
app = typer.Typer(help="SlowQuery AI: find and fix slow SQL queries.")
console = Console()


def connect() -> psycopg.Connection:
    url = os.environ.get("DATABASE_URL")
    if not url:
        console.print(
            "[red]DATABASE_URL is not set. Copy .env.example to .env first.[/red]"
        )
        raise typer.Exit(1)
    return psycopg.connect(url)


@app.command()
def check() -> None:
    """Check the database connection and the demo data."""
    with connect() as conn:
        version = conn.execute("SHOW server_version").fetchone()[0]
        console.print(f"[green]Connected[/green] to PostgreSQL {version}")

        has_pss = conn.execute(
            "SELECT count(*) FROM pg_extension WHERE extname = 'pg_stat_statements'"
        ).fetchone()[0]
        status = "[green]enabled[/green]" if has_pss else "[red]missing[/red]"
        console.print(f"pg_stat_statements: {status}")

        table = Table(title="Demo tables")
        table.add_column("Table")
        table.add_column("Rows (estimate)", justify="right")
        for name, rows in conn.execute(
            "SELECT relname, reltuples::bigint FROM pg_class "
            "WHERE relkind = 'r' AND relnamespace = 'public'::regnamespace ORDER BY relname"
        ):
            table.add_row(name, f"{rows:,}")
        console.print(table)


@app.command()
def analyze(limit: int = typer.Option(5, help="How many slow queries to show")) -> None:
    """Show the slowest queries (AI suggestions come on Day 4)."""
    with connect() as conn:
        queries = get_slow_queries(conn, limit)

    table = Table(title=f"Top {limit} slowest queries (by total time)")
    table.add_column("#", justify="right")
    table.add_column("Query", max_width=70)
    table.add_column("Calls", justify="right")
    table.add_column("Mean ms", justify="right")
    table.add_column("Total ms", justify="right")
    for i, q in enumerate(queries, 1):
        table.add_row(
            str(i),
            " ".join(q.query.split()),
            str(q.calls),
            f"{q.mean_ms:.1f}",
            f"{q.total_ms:.0f}",
        )
    console.print(table)


@app.command()
def inspect(limit: int = typer.Option(3, help="How many slow queries to inspect")) -> None:
    """Show the plan and tables for each slow query (Day 4 part A, no AI)."""
    with connect() as conn:
        for i, q in enumerate(get_slow_queries(conn, limit), 1):
            plan = explain_generic(conn, q.query)
            tables = sorted(find_tables(plan))
            console.rule(f"Query {i}")
            console.print(" ".join(q.query.split()))
            console.print(f"Top plan node: [bold]{plan['Node Type']}[/bold] (cost {plan['Total Cost']:,.0f})")
            console.print(f"Tables: {', '.join(tables) or '-'}")


@app.command()
def diagnose(
    limit: int = typer.Option(3, help="How many slow queries to diagnose"),
    provider: str = typer.Option(None, help="claude or ollama (default: SLOWQUERY_PROVIDER in .env)"),
) -> None:
    """Diagnose the slowest queries with Claude or a local model."""
    llm = get_provider(provider)
    console.print(f"Using [bold]{llm.name}[/bold]")
    with connect() as conn:
        for i, q in enumerate(get_slow_queries(conn, limit), 1):
            plan = explain_generic(conn, q.query)
            tables = [get_table_info(conn, t) for t in sorted(find_tables(plan))]
            console.rule(f"Query {i}: {q.mean_ms:.0f} ms avg, {q.calls} calls")
            console.print(" ".join(q.query.split()), style="dim")
            start = time.perf_counter()
            with console.status(f"Asking {llm.name}..."):
                d = ai_diagnose(q, plan, tables, llm)
            seconds = time.perf_counter() - start
            body = (
                f"[bold]{d.problem}[/bold]\n\n{d.explanation}\n\n"
                f"[bold]Fix ({d.fix_type}, risk: {d.risk}):[/bold]\n{d.fix_sql or '-'}\n\n"
                f"[bold]Expected impact:[/bold] {d.expected_impact}"
            )
            console.print(Panel(body, title=f"Diagnosis by {llm.name} in {seconds:.1f}s", border_style="cyan"))

if __name__ == "__main__":
    app()
