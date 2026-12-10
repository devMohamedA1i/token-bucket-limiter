"""CLI for py-token-bucket-limiter."""

from __future__ import annotations

import argparse

import uvicorn

from . import __version__
from .middleware import create_demo_app


def build_parser():
    p = argparse.ArgumentParser(
        prog="py-token-bucket-limiter",
        description="Run a demo API protected by rate-limit middleware.",
    )
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--mode", choices=["token_bucket", "sliding_window"], default="token_bucket")
    p.add_argument("--key-mode", choices=["ip", "api_key", "path"], default="ip")
    p.add_argument("--capacity", type=int, default=10)
    p.add_argument("--refill-rate", type=float, default=1.0)
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--window-seconds", type=float, default=60.0)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    app = create_demo_app(
        mode=args.mode,
        key_mode=args.key_mode,
        capacity=args.capacity,
        refill_rate=args.refill_rate,
        limit=args.limit,
        window_seconds=args.window_seconds,
    )
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
