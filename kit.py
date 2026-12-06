"""Small shared Flask + SQLite kit used by the roadmap projects.

It provides a dashboard, generic list/create/edit/delete screens for each
table declared in the app spec, validation, flash messages and helpers that
custom routes can use. No external services and no JavaScript required.
"""
import html
import os
import sqlite3
from datetime import date

from flask import Flask, current_app, flash, g, redirect, request, url_for, get_flashed_messages

CSS = """
:root{--bg:#0d1117;--panel:#161b22;--line:#30363d;--text:#f5f0e8;--muted:#9aa4b2;--gold:#c9973a;--green:#6ee7a0;--red:#ff7b72}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.55 system-ui,Segoe UI,Roboto,sans-serif}
a{color:var(--gold);text-decoration:none}a:hover{text-decoration:underline}
header{border-bottom:1px solid var(--line);background:#0b0f14;padding:14px 22px;display:flex;flex-wrap:wrap;gap:16px;align-items:center}
header .brand{font-weight:700;font-size:1.1rem;color:var(--text)}header nav{display:flex;flex-wrap:wrap;gap:14px}
.wrap{max-width:1100px;margin:0 auto;padding:26px 20px 60px}
h1{font-size:1.7rem;margin:0 0 4px}h2{font-size:1.2rem;margin:0 0 10px}.muted{color:var(--muted)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin:18px 0}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}
.card .n{font-size:1.9rem;font-weight:700;color:var(--gold)}
table{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line);border-radius:12px;overflow:hidden}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-size:.8rem;text-transform:uppercase;letter-spacing:.04em}
tr:last-child td{border-bottom:none}
form.inline{display:inline}button,.btn{background:var(--gold);color:#111;border:0;border-radius:8px;padding:8px 14px;font-weight:600;cursor:pointer;font-size:.9rem}
.btn.ghost{background:transparent;color:var(--gold);border:1px solid var(--gold)}.btn.danger{background:var(--red);color:#111}
input,select,textarea{width:100%;background:#0b0f14;color:var(--text);border:1px solid var(--line);border-radius:8px;padding:9px 11px;font:inherit}
label{display:block;font-weight:600;margin:12px 0 5px}.field{max-width:560px}
.flash{padding:10px 14px;border-radius:8px;margin:0 0 14px;border:1px solid}.flash.success{border-color:var(--green);color:var(--green)}
.flash.error{border-color:var(--red);color:var(--red)}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;background:#21262d;border:1px solid var(--line);font-size:.8rem}
.toolbar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between;margin:14px 0}
.search{display:flex;gap:8px;max-width:380px;width:100%}.search input{flex:1}
pre{background:#0b0f14;border:1px solid var(--line);border-radius:10px;padding:14px;overflow:auto;white-space:pre-wrap}
.slide{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--gold);border-radius:10px;padding:18px;margin:12px 0}
.slide h3{margin:0 0 6px}
"""


def esc(value):
    return html.escape("" if value is None else str(value))


def money(value):
    try:
        return "{:,.2f}".format(float(value))
    except (TypeError, ValueError):
        return "0.00"


def today_iso():
    return date.today().isoformat()


def get_db():
    if "_db" not in g:
        g._db = sqlite3.connect(current_app.config["DB_PATH"])
        g._db.row_factory = sqlite3.Row
    return g._db


def close_db(_exc=None):
    db = g.pop("_db", None)
    if db is not None:
        db.close()


def query(sql, args=()):
    return get_db().execute(sql, args).fetchall()


def one(sql, args=()):
    return get_db().execute(sql, args).fetchone()


def execute(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur


def rows(table):
    return query("SELECT * FROM %s ORDER BY id" % table)


def get_row(table, rid):
    return one("SELECT * FROM %s WHERE id = ?" % table, (rid,))


def insert(table, data):
    keys = list(data)
    execute("INSERT INTO %s (%s) VALUES (%s)" % (
        table, ", ".join(keys), ", ".join("?" for _ in keys)),
        [data[k] for k in keys])


def update_row(table, rid, data):
    keys = list(data)
    execute("UPDATE %s SET %s WHERE id = ?" % (table, ", ".join(k + " = ?" for k in keys)),
            [data[k] for k in keys] + [rid])


def delete_row(table, rid):
    execute("DELETE FROM %s WHERE id = ?" % table, (rid,))


def column_sql(col):
    t = col.get("type", "text")
    if t in ("number", "money"):
        return "REAL"
    if t == "integer":
        return "INTEGER"
    if t == "relation":
        return "INTEGER"
    return "TEXT"


def init_db(tables):
    db = get_db()
    for name, spec in tables.items():
        cols = ["id INTEGER PRIMARY KEY AUTOINCREMENT"]
        for cname, col in spec["columns"].items():
            cols.append("%s %s" % (cname, column_sql(col)))
        db.execute("CREATE TABLE IF NOT EXISTS %s (%s)" % (name, ", ".join(cols)))
    db.commit()


def seed_db(seed):
    for table, items in seed.items():
        if one("SELECT COUNT(*) AS n FROM %s" % table)["n"] == 0:
            for item in items:
                insert(table, item)


def resolve(table_spec, col, value):
    rel = col.get("relation")
    if rel:
        target = table_spec["tables"][rel]["columns"]
        display = col.get("display") or ("name" if "name" in target else "id")
        row = one("SELECT * FROM %s WHERE id = ?" % rel, (value,))
        return row[display] if row else "-"
    if col.get("type") in ("money",):
        return money(value)
    return value if value is not None else "-"


def label_of(table_spec, table, rid):
    spec = table_spec["tables"][table]
    row = get_row(table, rid)
    if not row:
        return "-"
    field = spec.get("display") or ("name" if "name" in spec["columns"] else "id")
    return row[field]


def page(title, body, subtitle="", nav_extra=None):
    links = ["<a href='%s'>%s</a>" % ("/", "Dashboard")]
    for name, spec in g.table_spec["tables"].items():
        links.append("<a href='/t/%s/'>%s</a>" % (name, esc(spec["label"])))
    for href, text in (nav_extra or []):
        links.append("<a href='%s'>%s</a>" % (esc(href), esc(text)))
    flashes = []
    for category, message in get_flashed_messages(with_categories=True):
        flashes.append("<div class='flash %s'>%s</div>" % (esc(category), esc(message)))
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>%s - %s</title><style>%s</style></head><body>"
        "<header><span class='brand'>%s</span><nav>%s</nav></header>"
        "<div class='wrap'><h1>%s</h1><p class='muted'>%s</p>%s%s</div></body></html>"
        % (esc(title), esc(g.title), CSS, esc(g.title), "".join(links), esc(title), esc(subtitle), "".join(flashes), body)
    )


def html_table(headers, rows_list, actions=None):
    out = ["<table><thead><tr>"]
    for h in headers:
        out.append("<th>%s</th>" % esc(h))
    if actions:
        out.append("<th>Actions</th>")
    out.append("</tr></thead><tbody>")
    if not rows_list:
        out.append("<tr><td colspan='%d' class='muted'>Nothing here yet.</td></tr>" % (len(headers) + (1 if actions else 0)))
    for cells, acts in rows_list:
        out.append("<tr>")
        for c in cells:
            out.append("<td>%s</td>" % c)
        if actions:
            out.append("<td>%s</td>" % " ".join(acts))
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def render_list(table):
    spec = g.table_spec["tables"][table]
    q = request.args.get("q", "").strip()
    base = "SELECT * FROM %s" % table
    args = []
    text_cols = [n for n, c in spec["columns"].items() if c.get("type", "text") in ("text", "textarea", "email")]
    if q and text_cols:
        base += " WHERE " + " OR ".join("%s LIKE ?" % n for n in text_cols)
        args = ["%" + q + "%"] * len(text_cols)
    base += " ORDER BY id DESC"
    data = query(base, args)
    headers = [c["label"] for c in spec["columns"].values()]
    body_rows = []
    for row in data:
        cells = [esc(resolve(g.table_spec, col, row[name])) for name, col in spec["columns"].items()]
        acts = ["<a class='btn ghost' href='/t/%s/%s/edit'>Edit</a>" % (table, row["id"]),
                "<form class='inline' method='post' action='/t/%s/%s/delete' onsubmit=\"return confirm('Delete this row?')\">"
                "<button class='btn danger' type='submit'>Delete</button></form>" % (table, row["id"])]
        body_rows.append((cells, acts))
    search = ("<form class='search' method='get'><input name='q' value='%s' placeholder='Search'>"
              "<button class='btn' type='submit'>Search</button></form>" % esc(q))
    toolbar = ("<div class='toolbar'>%s<a class='btn' href='/t/%s/new'>New %s</a></div>"
               % (search, table, esc(spec["label"].rstrip("s"))))
    return page(spec["label"], toolbar + html_table(headers, body_rows, actions=True), spec.get("hint", ""))


def field_html(name, col, value, table_spec, rid=None):
    label = esc(col["label"]) + (" *" if col.get("required") else "")
    ftype = col.get("type", "text")
    if ftype == "relation":
        rel = col["relation"]
        target = table_spec["tables"][rel]
        display = col.get("display") or ("name" if "name" in target["columns"] else "id")
        opts = ["<option value=''>--</option>"]
        for row in rows(rel):
            sel = " selected" if str(value) == str(row["id"]) else ""
            opts.append("<option value='%s'%s>%s</option>" % (row["id"], sel, esc(row[display])))
        control = "<select name='%s'>%s</select>" % (name, "".join(opts))
    elif ftype == "select":
        opts = ["<option value=''>--</option>"]
        for choice in col.get("options", []):
            val = choice[0] if isinstance(choice, (tuple, list)) else choice
            text = choice[1] if isinstance(choice, (tuple, list)) else choice
            sel = " selected" if str(value) == str(val) else ""
            opts.append("<option value='%s'%s>%s</option>" % (esc(val), sel, esc(text)))
        control = "<select name='%s'>%s</select>" % (name, "".join(opts))
    elif ftype == "textarea":
        control = "<textarea name='%s' rows='4'>%s</textarea>" % (name, esc(value))
    else:
        input_type = {"number": "number", "money": "number", "integer": "number", "date": "date", "email": "email"}.get(ftype, "text")
        step = " step='0.01'" if ftype in ("money", "number") else ""
        control = "<input type='%s' name='%s' value='%s'%s>" % (input_type, name, esc(value), step)
    return "<div class='field'><label>%s</label>%s</div>" % (label, control)


def render_form(table, rid=None):
    spec = g.table_spec["tables"][table]
    row = get_row(table, rid) if rid else None
    errors = []
    if request.method == "POST":
        data = {}
        try:
            for name, col in spec["columns"].items():
                raw = request.form.get(name, "").strip()
                if col.get("required") and raw == "":
                    raise ValueError("%s is required." % col["label"])
                if raw == "":
                    data[name] = None
                elif col.get("type") in ("number", "money", "integer"):
                    data[name] = float(raw) if col.get("type") != "integer" else int(raw)
                else:
                    data[name] = raw
            if "before_save" in spec:
                data = spec["before_save"](data, rid)
            if rid:
                update_row(table, rid, data)
                flash("%s updated." % spec["label"].rstrip("s"), "success")
            else:
                insert(table, data)
                flash("%s created." % spec["label"].rstrip("s"), "success")
            return redirect("/t/%s/" % table)
        except (ValueError, sqlite3.IntegrityError) as exc:
            errors = [str(exc)]
    title = ("Edit " if rid else "New ") + spec["label"].rstrip("s")
    fields = []
    for name, col in spec["columns"].items():
        value = ""
        if request.method == "POST":
            value = request.form.get(name, "")
        elif row:
            value = row[name] if row[name] is not None else ""
        fields.append(field_html(name, col, value, g.table_spec, rid))
    body = "".join("<div class='flash error'>%s</div>" % esc(e) for e in errors)
    body += ("<form method='post'><div class='card'>%s<div style='margin-top:18px'>"
             "<button class='btn' type='submit'>Save</button> "
             "<a class='btn ghost' href='/t/%s/'>Cancel</a></div></div></form>"
             % ("".join(fields), table))
    return page(title, body, spec.get("hint", ""))


def register_routes(app):
    @app.route("/")
    def dashboard():
        cards = []
        for name, spec in g.table_spec["tables"].items():
            cards.append("<div class='card'><div class='n'>%d</div><div>%s</div>"
                         "<a href='/t/%s/'>Open</a></div>" % (
                             one("SELECT COUNT(*) AS n FROM %s" % name)["n"], esc(spec["label"]), name))
        stats = []
        for stat in g.table_spec.get("stats", []):
            value = one(stat["sql"])[0]
            if stat.get("money"):
                value = money(value)
            stats.append("<div class='card'><div class='n'>%s</div><div>%s</div></div>"
                         % (esc(value if value is not None else 0), esc(stat["label"])))
        body = ("<div class='grid'>%s</div><div class='grid'>%s</div>" % ("".join(stats), "".join(cards)))
        if g.table_spec.get("home_note"):
            body += "<p class='muted'>%s</p>" % esc(g.table_spec["home_note"])
        return page(g.title, body, g.subtitle)

    @app.route("/t/<table>/")
    def list_view(table):
        if table not in g.table_spec["tables"]:
            return page("Not found", "<p>Unknown table.</p>"), 404
        return render_list(table)

    @app.route("/t/<table>/new", methods=["GET", "POST"])
    def new_view(table):
        if table not in g.table_spec["tables"]:
            return page("Not found", "<p>Unknown table.</p>"), 404
        return render_form(table)

    @app.route("/t/<table>/<int:rid>/edit", methods=["GET", "POST"])
    def edit_view(table, rid):
        if table not in g.table_spec["tables"]:
            return page("Not found", "<p>Unknown table.</p>"), 404
        return render_form(table, rid)

    @app.route("/t/<table>/<int:rid>/delete", methods=["POST"])
    def delete_view(table, rid):
        if table not in g.table_spec["tables"]:
            return page("Not found", "<p>Unknown table.</p>"), 404
        delete_row(table, rid)
        flash("Deleted.", "success")
        return redirect("/t/%s/" % table)


def create_app(spec, db_path=None):
    app = Flask(__name__)
    app.secret_key = os.environ.get("SECRET_KEY", "roadmap-dev-secret")
    app.config["DB_PATH"] = db_path or os.environ.get(
        "DB_PATH", os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.db"))
    app.config["SPEC"] = spec

    @app.before_request
    def prepare():
        g.table_spec = spec
        g.title = spec["title"]
        g.subtitle = spec.get("subtitle", "")

    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db(spec["tables"])
        if spec.get("seed"):
            seed_db(spec["seed"])
    register_routes(app)
    return app
