# -*- coding: utf-8 -*-
"""Тесты веб-обёртки: сервер поднимается на свободном порту и опрашивается."""

import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

import serve


class ServerTestCase(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
        cls.base = "http://127.0.0.1:%d" % cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.thread.join(timeout=5)
        cls.httpd.server_close()

    def get(self, path):
        with urlopen(self.base + path, timeout=5) as response:
            return response.status, response.read().decode("utf-8")

    def get_json(self, path):
        status, body = self.get(path)
        return status, json.loads(body)

    def get_error(self, path):
        with self.assertRaises(HTTPError) as caught:
            self.get(path)
        return caught.exception.code, json.loads(caught.exception.read().decode("utf-8"))


class TestPage(ServerTestCase):

    def test_index_is_served(self):
        status, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("Кузница имён", body)
        self.assertIn("/api/generate", body)

    def test_unknown_path_is_404(self):
        code, payload = self.get_error("/secrets")
        self.assertEqual(code, 404)
        self.assertIn("error", payload)


class TestApi(ServerTestCase):

    def test_catalog_lists_every_faction(self):
        status, payload = self.get_json("/api/catalog")
        self.assertEqual(status, 200)
        pairs = {(world["id"], faction["id"])
                 for world in payload["universes"] for faction in world["factions"]}
        self.assertEqual(len(pairs), 9)

    def test_generate_returns_names_with_segments(self):
        status, payload = self.get_json("/api/generate?count=5")
        self.assertEqual(status, 200)
        self.assertEqual(len(payload["names"]), 5)
        for item in payload["names"]:
            self.assertTrue(item["name"])
            rebuilt = " ".join("".join(part["text"] for part in word["segments"])
                               for word in item["words"])
            self.assertEqual(rebuilt, item["name"])

    def test_seed_makes_output_repeatable(self):
        _, first = self.get_json("/api/generate?count=8&seed=42")
        _, second = self.get_json("/api/generate?count=8&seed=42")
        self.assertEqual(first, second)

    def test_filters_are_applied(self):
        _, payload = self.get_json("/api/generate?count=6&universe=sanderson&faction=roshar")
        for item in payload["names"]:
            self.assertEqual(item["universe"], "sanderson")
            self.assertEqual(item["faction"], "roshar")

    def test_bad_count_is_rejected(self):
        for query in ("count=0", "count=999", "count=abc"):
            with self.subTest(query=query):
                code, payload = self.get_error("/api/generate?" + query)
                self.assertEqual(code, 400)
                self.assertIn("Количество", payload["error"])

    def test_unknown_filters_are_rejected(self):
        code, payload = self.get_error("/api/generate?universe=dune")
        self.assertEqual(code, 400)
        self.assertIn("dune", payload["error"])

    def test_empty_parameters_mean_no_filter(self):
        status, payload = self.get_json("/api/generate?universe=&faction=&seed=&count=4")
        self.assertEqual(status, 200)
        self.assertEqual(len(payload["names"]), 4)


if __name__ == "__main__":
    unittest.main()
