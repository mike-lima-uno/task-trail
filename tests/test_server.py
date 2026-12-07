import http.client
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from task_trail.backends import JsonBackend
from task_trail.server import make_server
from task_trail.store import Store

ROOT = Path(__file__).resolve().parent.parent


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / "sample" / "data", cls.tmp / "json")
        store = Store(JsonBackend(cls.tmp / "json"))
        cls.server = make_server(store, 0, {"test": True, "storage": "json"})
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp)

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        h = {"Host": f"127.0.0.1:{self.port}"}
        if body is not None:
            h["Content-Type"] = "application/json"
        h.update(headers or {})
        payload = json.dumps(body) if body is not None else None
        conn.request(method, path, payload, h)
        res = conn.getresponse()
        raw = res.read()
        conn.close()
        return res.status, raw

    def test_serves_app_and_data_with_mode(self):
        status, raw = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Task Trail", raw)
        status, raw = self.request("GET", "/api/data")
        data = json.loads(raw)
        self.assertEqual(status, 200)
        self.assertEqual(data["mode"], {"test": True, "storage": "json"})
        self.assertGreaterEqual(len(data["tasks"]), 20)

    def test_create_patch_and_bulk(self):
        status, raw = self.request(
            "POST", "/api/tasks", {"text": "Via API", "parent": "1003"}
        )
        self.assertEqual(status, 201)
        tid = json.loads(raw)["id"]
        status, raw = self.request(
            "PATCH", f"/api/tasks/{tid}", {"status": "in_progress"}
        )
        self.assertEqual(json.loads(raw)["status"], "in_progress")
        status, raw = self.request(
            "PATCH",
            "/api/tasks",
            {"ids": ["1008", "1009"], "fields": {"prio": 5}},
        )
        self.assertEqual(status, 200)
        self.assertEqual([t["prio"] for t in json.loads(raw)], [5, 5])
        status, _ = self.request("PATCH", "/api/tasks", {"ids": "1008"})
        self.assertEqual(status, 400)

    def test_log_solution_closes(self):
        status, raw = self.request(
            "POST",
            "/api/tasks/1010/log",
            {"kind": "solution", "text": "Fixed it.", "close": True},
        )
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(raw)["status"], "done")
        status, _ = self.request(
            "PATCH", "/api/tasks/1010", {"status": "open"}
        )
        self.assertEqual(status, 400)  # done is final
        status, raw = self.request(
            "POST", "/api/tasks/1010/reopen", {"note": "Nova tentativa."}
        )
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(raw)["log"][0]["text"], "Nova tentativa.")

    def test_compact_priorities(self):
        status, raw = self.request("POST", "/api/priorities/compact", {})
        self.assertEqual(status, 200)
        self.assertIsInstance(json.loads(raw), list)

    def test_undo_route(self):
        self.request("PATCH", "/api/tasks/1009", {"status": "done"})
        _, raw = self.request("GET", "/api/data")
        self.assertIn("1009", json.loads(raw)["undo"])
        status, raw = self.request("POST", "/api/tasks/1009/undo", {})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["status"], "open")
        status, _ = self.request("POST", "/api/tasks/1009/undo", {})
        self.assertEqual(status, 400)

    def test_restore_point_routes(self):
        status, raw = self.request("POST", "/api/restore-points", {})
        self.assertEqual(status, 201)
        name = json.loads(raw)["name"]
        _, raw = self.request("GET", "/api/restore-points")
        self.assertIn(name, [p["name"] for p in json.loads(raw)])
        status, _ = self.request(
            "POST", f"/api/restore-points/{name}/restore", {}
        )
        self.assertEqual(status, 200)
        status, _ = self.request(
            "POST", "/api/restore-points/nope/restore", {}
        )
        self.assertEqual(status, 404)

    def test_add_area(self):
        status, raw = self.request("POST", "/api/areas", {"name": "Garden"})
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(raw)["key"], "garden")

    def test_errors(self):
        cases = [
            ("GET", "/api/data", None, {"Host": "evil.example:80"}, 403),
            ("POST", "/api/tasks", None, {"Content-Type": "text/plain"}, 415),
            ("PATCH", "/api/tasks/1001", {"status": "nonsense"}, None, 400),
            ("PATCH", "/api/tasks/nope", {"status": "done"}, None, 404),
            ("POST", "/api/tasks/nope/log",
             {"kind": "comment", "text": "x"}, None, 404),
            ("GET", "/../task_trail/store.py", None, None, 404),
        ]  # fmt: skip
        for method, path, body, headers, expected in cases:
            with self.subTest(path=path):
                status, _ = self.request(method, path, body, headers)
                self.assertEqual(status, expected)


if __name__ == "__main__":
    unittest.main()
