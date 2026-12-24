import io
import json
import os
import socket
import threading
import unittest
from contextlib import redirect_stdout
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from types import SimpleNamespace
from unittest.mock import patch

import psutil

from ghostrecon import dashboard, inventory


def connection(ip, port, pid, status=psutil.CONN_LISTEN):
    return SimpleNamespace(
        status=status, laddr=(ip, port), pid=pid,
        family=socket.AF_INET6 if ":" in ip else socket.AF_INET,
    )


class InventoryTests(unittest.TestCase):
    def test_scope(self):
        cases = {
            "0.0.0.0": "All interfaces", "::": "All interfaces",
            "127.9.0.1": "Loopback", "::1": "Loopback",
            "::ffff:127.0.0.1": "Loopback", "192.0.2.1": "Specific IP",
            "fe80::2%3": "Specific IP",
        }
        for address, expected in cases.items():
            with self.subTest(address=address):
                self.assertEqual(inventory.bind_scope(address), expected)

    @patch("ghostrecon.inventory.psutil.Process")
    @patch("ghostrecon.inventory.psutil.net_connections")
    def test_snapshot(self, connections, process):
        connections.return_value = [
            connection("::", 443, 4),
            connection("127.0.0.1", 8765, os.getpid()),
            connection("::1", 8765, 4),
            connection("127.0.0.1", 135, None),
            connection("127.0.0.1", 12345, 7, psutil.CONN_ESTABLISHED),
        ]
        process.return_value.name.return_value = "example"
        rows = inventory.snapshot(server_port=8765)["listeners"]
        self.assertEqual([r["port"] for r in rows], [135, 443, 8765])
        self.assertIsNone(rows[0]["process"])
        self.assertEqual(rows[0]["service"], "MS RPC")
        self.assertEqual(rows[1]["family"], "IPv6")
        self.assertEqual(rows[2]["process"], "example")
        process.assert_called_once_with(4)
        connections.assert_called_once_with(kind="tcp")

    @patch("ghostrecon.inventory.psutil.Process", side_effect=psutil.AccessDenied(5))
    def test_hidden_owner(self, process):
        self.assertIsNone(inventory.process_name(5))

    @patch("ghostrecon.inventory.psutil.net_connections", return_value=[])
    def test_json_command(self, connections):
        output = io.StringIO()
        with redirect_stdout(output):
            dashboard.main(["--json"])
        self.assertEqual(json.loads(output.getvalue())["listeners"], [])


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), dashboard.Handler)
        thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(cls.server.shutdown)

    def request(self, path, headers=None):
        client = HTTPConnection(*self.server.server_address, timeout=3)
        self.addCleanup(client.close)
        client.request("GET", path, headers=headers or {})
        response = client.getresponse()
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        self.assertIsNone(response.getheader("Access-Control-Allow-Origin"))
        return response.status, response.read()

    def test_public_files_only(self):
        for path in dashboard.ASSETS:
            status, body = self.request(path)
            self.assertEqual(status, 200)
            self.assertTrue(body)
        for path in ("/../LICENSE", "/dashboard.py", "/.git/config"):
            self.assertEqual(self.request(path)[0], 404)

    @patch("ghostrecon.dashboard.snapshot")
    def test_reject_untrusted_requests(self, snapshot):
        for headers in [
            {}, {"Host": "example.test"}, {"Origin": "https://example.test"},
            {"Sec-Fetch-Site": "cross-site"},
        ]:
            if headers:
                headers["X-GhostRecon"] = "dashboard"
            self.assertEqual(self.request("/api/snapshot", headers)[0], 403)
        snapshot.assert_not_called()

    @patch("ghostrecon.dashboard.snapshot", return_value={"listeners": []})
    def test_snapshot(self, snapshot):
        status, body = self.request("/api/snapshot", {"X-GhostRecon": "dashboard"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"listeners": []})
        snapshot.assert_called_once_with(server_port=self.server.server_port)

    @patch("ghostrecon.dashboard.snapshot", side_effect=psutil.AccessDenied(5))
    def test_permission_error(self, snapshot):
        status, body = self.request("/api/snapshot", {"X-GhostRecon": "dashboard"})
        self.assertEqual(status, 503)
        self.assertIn("permissions", json.loads(body)["error"])
