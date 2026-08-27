#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Локальный веб-интерфейс генератора: python serve.py

Поднимает сервер на 127.0.0.1 и открывает страницу в браузере. Имена
по-прежнему делает nickgen.py — страница только показывает их, поэтому
правки словаря в lexicon.py сразу видны и в браузере, и в консоли.
"""

import argparse
import json
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import nickgen

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "index.html")
MAX_COUNT = 200


class Handler(BaseHTTPRequestHandler):
    """Три маршрута: страница, каталог фракций, генерация."""

    server_version = "nickgen"
    quiet = True

    def do_GET(self):
        route = urlparse(self.path)
        if route.path == "/":
            self._send_page()
        elif route.path == "/api/catalog":
            self._send_json(200, {"universes": nickgen.catalog()})
        elif route.path == "/api/generate":
            self._send_names(parse_qs(route.query))
        else:
            self._send_json(404, {"error": "Такой страницы нет"})

    # ------------------------------------------------------------- маршруты

    def _send_page(self):
        try:
            with open(PAGE, "rb") as page:
                body = page.read()
        except OSError:
            self._send_json(500, {"error": "Не найден index.html рядом с serve.py"})
            return
        self._send(200, "text/html; charset=utf-8", body)

    def _send_names(self, query):
        def value(key, default=None):
            found = query.get(key, [])
            return found[0].strip() if found and found[0].strip() else default

        try:
            count = int(value("count", "12"))
        except ValueError:
            self._send_json(400, {"error": "Количество должно быть числом"})
            return

        if not 1 <= count <= MAX_COUNT:
            self._send_json(400, {"error": "Количество — от 1 до %d" % MAX_COUNT})
            return

        try:
            names = nickgen.generate_detailed(
                count=count,
                universe=value("universe"),
                faction=value("faction"),
                seed=value("seed"),
            )
        except (ValueError, RuntimeError) as error:
            self._send_json(400, {"error": str(error)})
            return

        self._send_json(200, {"names": names})

    # --------------------------------------------------------------- ответы

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, "application/json; charset=utf-8", body)

    def _send(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        if not self.quiet:
            super().log_message(fmt, *args)


def serve(port=8765, open_browser=True):
    """Запустить сервер и (по желанию) открыть браузер. Ctrl+C — остановка."""
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as error:
        print("Не удалось занять порт %d: %s" % (port, error), file=sys.stderr)
        print("Попробуйте другой порт: python serve.py --port 880", file=sys.stderr)
        return 1

    address = "http://127.0.0.1:%d/" % httpd.server_address[1]
    print("Генератор открыт: %s" % address)
    print("Остановить — Ctrl+C")
    if open_browser:
        webbrowser.open(address)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен")
    finally:
        httpd.server_close()
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Веб-интерфейс генератора никнеймов.")
    parser.add_argument("--port", type=int, default=8765, help="порт (по умолчанию 8765)")
    parser.add_argument("--no-browser", action="store_true", help="не открывать браузер")
    args = parser.parse_args(argv)

    return serve(port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    sys.exit(main())
