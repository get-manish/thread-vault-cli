"""cli/commands.py — Thin CLI bridge (used only for non-TUI subcommands)."""
from __future__ import annotations
import sys
from pathlib import Path

from rich.console import Console

console = Console()


def cmd_reset_cache() -> None:
    from app.infra.cache import clear_session
    clear_session()
    console.print("[green]✓ Session cache cleared.[/green]")


def cmd_export(thread_id: str, output: Path) -> None:
    import time, orjson
    from app.storage.db import connect
    from app.storage.repository import MessageRepo, ThreadRepo
    conn = connect()
    repo = MessageRepo(conn)
    tr   = ThreadRepo(conn)
    thread = tr.get(thread_id)
    msgs   = repo.for_thread(thread_id, limit=500_000)
    conn.close()
    payload = {
        "thread_id":    thread_id,
        "thread_title": thread.title if thread else "",
        "exported_at":  int(time.time()),
        "messages":     [m.model_dump() for m in msgs],
    }
    out = output or Path(f"export_{thread_id[:12]}.json")
    out.write_bytes(orjson.dumps(payload, option=orjson.OPT_INDENT_2))
    console.print(f"[green]✓ Exported {len(msgs)} messages → {out}[/green]")
