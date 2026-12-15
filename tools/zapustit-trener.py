#!/usr/bin/env python3
"""Локальный сайт и API бонусного урока 3: http://127.0.0.1:8080/bonus-trener/."""

import argparse
import importlib.util
import os
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if name:
            os.environ.setdefault(name, value)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    load_env(KOREN / ".env")
    spec = importlib.util.spec_from_file_location("prompt_trener_api", KOREN / "api" / "proverit-prompt.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    server = ThreadingHTTPServer(
        (args.host, args.port),
        partial(module.handler, directory=str(KOREN / "site")),
    )
    print(f"Урок: http://{args.host}:{args.port}/bonus-trener/")
    print("Остановка: Ctrl+C. Живой API требует переменные из .env.example.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
