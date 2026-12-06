import os
import tempfile
import unittest

from app import create


class AppCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.app = create(os.path.join(self.tmp, "test.db"))
        self.app.config.update(TESTING=True)
        self.c = self.app.test_client()

class WasteTests(AppCase):
    def test_schedule_renders(self):
        self.assertIn(b"Kimironko", self.c.get("/schedule").data)

    def test_mark_pickup_done(self):
        self.c.post("/pickups/2/set", data={"status": "done"})
        self.assertIn(b"done", self.c.get("/schedule").data)
        self.assertIn(b"2", self.c.get("/").data)

    def test_resolve_report(self):
        self.c.post("/reports/1/resolve")
        html = self.c.get("/reports").data
        self.assertIn(b"resolved", html)
        self.assertNotIn(b"Resolve</button>", html)

    def test_report_requires_issue(self):
        r = self.c.post("/t/reports/new", data={"zone_id": "1", "issue": "", "status": "open", "created": "2026-12-01"})
        self.assertIn(b"required", r.data)
