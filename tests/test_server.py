import http.client
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from task_trail.server import make_server
from task_trail.store import Store, init_data_dir

ROOT = Path(__file__).resolve().parent.parent


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        init_data_dir(cls.tmp, ROOT / "sample-data")
        cls.server = make_server(Store(cls.tmp), port=0)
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
        conn.request(
            method, path, json.dumps(body) if body is not None else None, h
        )
        res = conn.getresponse()
        raw = res.read()
        conn.close()
        return res.status, raw

    def test_serves_app_and_data(self):
        status, raw = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Task Trail", raw)
        status, raw = self.request("GET", "/api/data")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(json.loads(raw)["tasks"]), 15)

    def test_create_and_patch(self):
        status, raw = self.request(
            "POST",
            "/api/tasks",
            {"text": "Via API", "label": "API", "area": "tech", "prio": 3},
        )
        self.assertEqual(status, 201)
        tid = json.loads(raw)["id"]
        status, raw = self.request(
            "PATCH", f"/api/tasks/{tid}", {"status": "done"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["status"], "done")

    def test_rejects_foreign_host(self):
        status, _ = self.request(
            "GET", "/api/data", headers={"Host": "evil.example:80"}
        )
        self.assertEqual(status, 403)

    def test_rejects_non_json_post(self):
        status, _ = self.request(
            "POST", "/api/tasks", headers={"Content-Type": "text/plain"}
        )
        self.assertEqual(status, 415)

    def test_validation_error_is_400(self):
        status, _ = self.request(
            "PATCH", "/api/tasks/1001", {"status": "nonsense"}
        )
        self.assertEqual(status, 400)

    def test_unknown_task_is_404(self):
        status, _ = self.request(
            "PATCH", "/api/tasks/nope", {"status": "done"}
        )
        self.assertEqual(status, 404)

    def test_no_path_traversal(self):
        status, _ = self.request("GET", "/../task_trail/store.py")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
