#!/usr/bin/env python3
"""Run a local web server so root-relative asset paths resolve correctly."""

from __future__ import annotations

import argparse
import http.server
import socketserver
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-p", "--port", type=int, default=8080)
    parser.add_argument("--open", action="store_true", help="Open the site in a browser")
    args = parser.parse_args()

    with socketserver.TCPServer(("", args.port), Handler) as httpd:
        url = f"http://127.0.0.1:{args.port}/"
        print(f"Serving {ROOT}")
        print(f"Open {url}")
        if args.open:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
