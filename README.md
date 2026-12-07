# Waste Collection

> Project #80 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

A municipal waste collection tracker: zones and schedules, pickup status, citizen reports and completion stats.

## Features

- Zone registry with collection day and collector
- Pickup schedule with status
- Mark a pickup done or missed
- Citizen reports with resolution workflow
- Completion and open-report stats

## Run

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate      # macOS / Linux
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Data is stored in `app.db` (SQLite) next to the code.

## Routes

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | Dashboard |
| GET | `/t/zones/` | List Zones |
| GET/POST | `/t/zones/new` | Create Zone |
| GET/POST | `/t/zones/<id>/edit` | Edit Zone |
| POST | `/t/zones/<id>/delete` | Delete Zone |
| GET | `/t/pickups/` | List Pickups |
| GET/POST | `/t/pickups/new` | Create Pickup |
| GET/POST | `/t/pickups/<id>/edit` | Edit Pickup |
| POST | `/t/pickups/<id>/delete` | Delete Pickup |
| GET | `/t/reports/` | List Reports |
| GET/POST | `/t/reports/new` | Create Report |
| GET/POST | `/t/reports/<id>/edit` | Edit Report |
| POST | `/t/reports/<id>/delete` | Delete Report |
| GET | `/schedule` | Pickup schedule |
| POST | `/pickups/<id>/set` | Set status |
| GET | `/reports` | Citizen reports |
| POST | `/reports/<id>/resolve` | Resolve |

## Test

```bash
python -m unittest -v
```

## Layout

| File | Purpose |
|------|---------|
| `app.py` | App spec, custom routes and business rules |
| `kit.py` | Shared dashboard, CRUD screens, validation and UI |
| `test_app.py` | Tests |
| `requirements.txt` | Flask |

## How it works

Pickups move through `scheduled -> done/missed`. Citizen reports are a separate queue with an `open/resolved` status, so operations can close the loop without losing the original complaint.

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 4: Full Stack & Impact.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Manzi-ol/waste-collection-tracker)

The repo ships a `render.yaml` blueprint, a `Procfile`, and a `Dockerfile`, so it can run on any container host:

```bash
docker build -t waste-collection-tracker .
docker run -p 8000:8000 -e PORT=8000 waste-collection-tracker
```
