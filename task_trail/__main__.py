"""Command line: ``python -m task_trail [serve|validate] [--test] [--sqlite]``.

The folders each option uses are described in :mod:`task_trail.workspace`.
"""

from __future__ import annotations

import argparse
import sys
import threading
import webbrowser

from .server import make_server
from .workspace import ensure_data_folder, old_layout, open_store


def main(argv: list[str] | None = None) -> int:
    """Parse the command line and run ``serve`` or ``validate``."""
    p = argparse.ArgumentParser(
        prog="task_trail", description="Local, Git-friendly task backlog."
    )
    p.add_argument(
        "command", nargs="?", default="serve", choices=("serve", "validate")
    )
    p.add_argument(
        "--test", action="store_true", help="use the demo data in sample/"
    )
    p.add_argument(
        "--sqlite", action="store_true", help="use SQLite instead of JSON"
    )
    p.add_argument(
        "--reset",
        action="store_true",
        help="with --test: start again from the original demo data",
    )
    p.add_argument("--port", type=int, help="default 8765, test mode 8766")
    p.add_argument(
        "--no-browser", action="store_true", help="do not open the browser"
    )
    args = p.parse_args(argv)
    if args.reset and not args.test:
        p.error("--reset only works together with --test")

    if not args.test and old_layout():
        print(
            "Your data is still in the old place. Move these from data/ to "
            f"data/json/ and start again: {', '.join(old_layout())}"
        )
        return 1

    if not args.test:
        for made in ensure_data_folder():
            print(f"Created {made}")
    store = open_store(args.test, args.sqlite, args.reset)
    where = store.backend.describe()

    if args.command == "validate":
        problems = store.problems()
        for line in problems:
            print(f"  x {line}")
        for line in store.warnings():
            print(f"  ! {line}")
        result = f"{len(problems)} problem(s)" if problems else "OK"
        print(f"{where}: {result}")
        return 1 if problems else 0

    problems = store.problems()
    if problems:
        print(
            f"Warning: {len(problems)} problem(s) in the data, "
            "run 'validate' to see them."
        )
    mode = {"test": args.test, "storage": "sqlite" if args.sqlite else "json"}
    port = args.port or (8766 if args.test else 8765)
    try:
        server = make_server(store, port, mode)
    except OSError as exc:
        print(
            f"Port {port} is busy ({exc}). "
            "Is Task Trail already running? Try --port 8767."
        )
        return 1
    url = f"http://127.0.0.1:{port}/"
    label = "TEST" if args.test else "Task Trail"
    print(f"{label} running at {url}  ({where})  - Ctrl+C to stop")
    if not args.no_browser:
        threading.Timer(0.6, webbrowser.open, (url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
