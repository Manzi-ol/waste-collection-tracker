"""Waste Collection - Zones, pickups and missed-collection reports"""
from flask import Response, flash, redirect, request, session, url_for
import kit
from kit import create_app as _create_app, execute, get_row, insert, money, one, page, query, rows, update_row

SPEC = {'title': 'Waste Collection', 'subtitle': 'Zones, pickups and missed-collection reports', 'tables': {'zones': {'label': 'Zones', 'display': 'name', 'columns': {'name': {'label': 'Zone', 'type': 'text', 'required': True}, 'day': {'label': 'Collection day', 'type': 'select', 'options': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']}, 'collector': {'label': 'Collector', 'type': 'text'}}}, 'pickups': {'label': 'Pickups', 'columns': {'zone_id': {'label': 'Zone', 'type': 'relation', 'relation': 'zones', 'display': 'name'}, 'date': {'label': 'Date', 'type': 'date', 'required': True}, 'status': {'label': 'Status', 'type': 'select', 'options': ['scheduled', 'done', 'missed']}, 'note': {'label': 'Note', 'type': 'text'}}}, 'reports': {'label': 'Reports', 'columns': {'zone_id': {'label': 'Zone', 'type': 'relation', 'relation': 'zones', 'display': 'name'}, 'issue': {'label': 'Issue', 'type': 'textarea', 'required': True}, 'status': {'label': 'Status', 'type': 'select', 'options': ['open', 'resolved']}, 'created': {'label': 'Created', 'type': 'date'}}}}, 'stats': [{'label': 'Zones', 'sql': 'SELECT COUNT(*) FROM zones'}, {'label': 'Done pickups', 'sql': "SELECT COUNT(*) FROM pickups WHERE status='done'"}, {'label': 'Open reports', 'sql': "SELECT COUNT(*) FROM reports WHERE status='open'"}], 'seed': {'zones': [{'name': 'Kimironko', 'day': 'Monday', 'collector': 'Coop Clean'}, {'name': 'Nyamirambo', 'day': 'Wednesday', 'collector': 'Green City'}, {'name': 'Remera', 'day': 'Friday', 'collector': 'Coop Clean'}], 'pickups': [{'zone_id': 1, 'date': '2026-12-01', 'status': 'done', 'note': 'On time'}, {'zone_id': 2, 'date': '2026-12-02', 'status': 'scheduled', 'note': ''}], 'reports': [{'zone_id': 3, 'issue': 'Bins not emptied for two weeks', 'status': 'open', 'created': '2026-11-28'}]}}

def create(db_path=None):
    app = _create_app(SPEC, db_path=db_path)
    @app.route("/pickups/<int:pid>/set", methods=["POST"])
    def set_pickup(pid):
        pickup = get_row("pickups", pid)
        if not pickup:
            return page("Not found", "<p>Pickup not found.</p>"), 404
        status = request.form.get("status")
        if status not in ("scheduled", "done", "missed"):
            flash("Unknown status.", "error")
        else:
            execute("UPDATE pickups SET status=? WHERE id=?", (status, pid))
            flash("Pickup marked %s." % status, "success")
        return redirect("/schedule")


    @app.route("/schedule")
    def schedule():
        items = query("SELECT pickups.*, zones.name AS zone, zones.day, zones.collector FROM pickups "
                      "JOIN zones ON zones.id=pickups.zone_id ORDER BY pickups.date DESC")
        body = "<table><thead><tr><th>Date</th><th>Zone</th><th>Collector</th><th>Status</th><th>Set</th></tr></thead><tbody>"
        for p in items:
            body += ("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>"
                     "<form class='inline' method='post' action='/pickups/%d/set'><select name='status'>"
                     "<option value='done'>done</option><option value='missed'>missed</option>"
                     "<option value='scheduled'>scheduled</option></select>"
                     "<button class='btn'>Save</button></form></td></tr>") % (
                kit.esc(p["date"]), kit.esc(p["zone"]), kit.esc(p["collector"] or ""), kit.esc(p["status"]), p["id"])
        body += "</tbody></table>"
        return page("Schedule", body, "Mark pickups as done or missed.")


    @app.route("/reports/<int:rid>/resolve", methods=["POST"])
    def resolve(rid):
        report = get_row("reports", rid)
        if not report:
            return page("Not found", "<p>Report not found.</p>"), 404
        execute("UPDATE reports SET status='resolved' WHERE id=?", (rid,))
        flash("Report resolved.", "success")
        return redirect("/reports")


    @app.route("/reports")
    def reports_page():
        items = query("SELECT reports.*, zones.name AS zone FROM reports JOIN zones ON zones.id=reports.zone_id ORDER BY reports.id DESC")
        body = "<table><thead><tr><th>Zone</th><th>Issue</th><th>Status</th><th></th></tr></thead><tbody>"
        for r in items:
            action = ""
            if r["status"] == "open":
                action = "<form class='inline' method='post' action='/reports/%d/resolve'><button class='btn'>Resolve</button></form>" % r["id"]
            body += "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                kit.esc(r["zone"]), kit.esc(r["issue"]), kit.esc(r["status"]), action)
        body += "</tbody></table>"
        return page("Citizen reports", body, "Close the loop on every complaint.")
    return app

app = create()

if __name__ == "__main__":
    app.run(debug=True)
