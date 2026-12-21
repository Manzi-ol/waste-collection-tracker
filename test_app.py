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

    def test_schedule_shows_pickup_details(self):
        page = self.c.get("/schedule").data
        self.assertIn(b"Kimironko", page)
        self.assertIn(b"Nyamirambo", page)
        self.assertIn(b"Coop Clean", page)
        self.assertIn(b"2026-12-02", page)

    def test_mark_pickup_missed_and_reject_unknown_status(self):
        self.c.post("/pickups/2/set", data={"status": "missed"})
        self.assertIn(b"missed", self.c.get("/schedule").data)
        self.c.post("/pickups/2/set", data={"status": "bad"})
        page = self.c.get("/schedule").data
        self.assertIn(b"Unknown status", page)
        self.assertIn(b"missed", page)

    def test_missing_pickup_and_missing_report_return_404(self):
        missing_pickup = self.c.post("/pickups/999/set", data={"status": "done"})
        self.assertEqual(missing_pickup.status_code, 404)
        self.assertIn(b"Pickup not found", missing_pickup.data)
        missing_report = self.c.post("/reports/999/resolve")
        self.assertEqual(missing_report.status_code, 404)
        self.assertIn(b"Report not found", missing_report.data)

    def test_reports_page_shows_open_issue_and_resolved_state(self):
        page = self.c.get("/reports").data
        self.assertIn(b"Remera", page)
        self.assertIn(b"Bins not emptied for two weeks", page)
        self.assertIn(b"Resolve</button>", page)
        self.c.post("/reports/1/resolve")
        resolved = self.c.get("/reports").data
        self.assertIn(b"resolved", resolved)
