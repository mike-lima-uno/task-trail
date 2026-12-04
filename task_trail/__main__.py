"""Command line: ``python -m task_trail [serve|validate] [--data DIR]``."""

from __future__ import annotations

import argparse
import sys
import threading
import webbrowser
from pathlib import Path

from .server import make_server
from .store import Store, init_data_dir

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    """Parse the command line and run ``serve`` or ``validate``."""
    p = argparse.ArgumentParser(
        prog="task_trail", description="Local, Git-friendly task backlog."
    )
    p.add_argument(
        "command", nargs="?", default="serve", choices=("serve", "validate")
    )
    p.add_argument(
        "--data",
        type=Path,
        default=ROOT / "data",
        help="data directory (default: ./data, created from sample-data "
        "on first run)",
    )
    p.add_argument("--port", type=int, default=8765)
    p.add_argument(
        "--no-browser", action="store_true", help="do not open the browser"
    )
    args = p.parse_args(argv)

    if args.command == "validate":
        store = Store(args.data)
        problems = store.problems()
        for line in problems:
            print(f"  x {line}")
        for line in store.warnings():
            print(f"  ! {line}")
        result = f"{len(problems)} problem(s)" if problems else "OK"
        print(f"{args.data}: {result}")
        return 1 if problems else 0

    if init_data_dir(args.data, ROOT / "sample-data"):
        print(f"No data yet: copied the sample data to {args.data}")
    store = Store(args.data)
    problems = store.problems()
    if problems:
        print(
            f"Warning: {len(problems)} problem(s) in the data, "
            "run 'validate' to see them."
        )
    try:
        server = make_server(store, args.port)
    except OSError as exc:
        print(
            f"Port {args.port} is busy ({exc}). "
            "Is Task Trail already running? Try --port 8766."
        )
        return 1
    url = f"http://127.0.0.1:{args.port}/"
    print(
        f"Task Trail running at {url}  (data: {args.data})  - Ctrl+C to stop"
    )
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
