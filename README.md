# NetPulse

**A full-stack network inventory and analytics dashboard**, built as the combined
result of NetPulse Hands-on 1–7. FastAPI manages devices and alerts in SQLite; a React
dashboard displays live inventory, filters, and analytics.

> This is a learning project, not a production monitoring system. The probe is a
> simulation: it does not contact devices. There is no authentication.

## Dashboard

The screenshot shows real application output using **demo data**; your totals depend
on the records in your database.

![NetPulse dashboard with device inventory](docs/screenshots/dashboard.png)

## Project stages

| Stage | Focus | Outcome |
| --- | --- | --- |
| Hands-on 1 | Network monitoring architecture | Built the layered device API with validation and offline-transition alerts. |
| Hands-on 2 | Python backend fundamentals | Added repository interfaces, device summaries, and simulated asynchronous probes. |
| Hands-on 3 | Database integration | Replaced in-memory storage with SQLAlchemy and SQLite, using transactions for device updates and alerts. |
| Hands-on 4 | Structured logging and tracing | Added structured JSON logs, request IDs, and sensitive-field redaction. |
| Hands-on 5 | Backend and frontend | Added a React dashboard, device filtering and pagination in the API, and repeatable demo-device seeding. |
| Hands-on 6 | Device management UI | Added device registration and combined search, status, and type filters in the dashboard. |
| Hands-on 7 | Advanced SQLite analytics | Added SQL-backed device and alert analytics, visual summaries, and optional demo alerts. |

This repository contains the combined final implementation of stages 1–7.
Hands-on 8 is a **separate Django application** and is not included here.

## What it does

- Register routers, switches, and servers with validated IPv4 addresses.
- Search devices and combine status and device-type filters.
- Show full-inventory totals independently of the selected filters.
- Save devices and alerts in SQLite so they persist after restart.
- Create one alert when a device changes from online to offline; repeated offline
  updates and initial offline registration do not create alerts.
- Show device counts by type, alerts per device, repeated-alert devices, and the most
  recent alert per device, using SQLAlchemy aggregation, joins, and a window function.
- Trace requests with a validated `X-Request-ID` and structured JSON logs.
- Simulate an asynchronous probe without contacting devices or changing their state.

## Architecture

```mermaid
flowchart LR
    Browser["React + TypeScript dashboard"] -->|"Vite proxy / HTTP"| API["FastAPI routes"]
    API --> Service["Device service"]
    Service --> Contract["Repository protocol"]
    Contract --> Repository["SQLAlchemy repository"]
    Repository --> DB[("SQLite: devices and alerts")]
    Service --> Events["Offline alert event"]
    Events --> Contract
    API --> Probe["Simulated async probe"]
    API --> Logs["Structured JSON logs<br/>request ID"]
```

The service owns the business rules. A request-scoped database session commits
successful writes and rolls back failures, so a status update and its alert are saved
together. The Django exercise is a **separate application**, not part of this app.

## Requirements

- Python 3.11 or newer
- Node.js and npm (use a version supported by the locked Vite package; Node 20.19+ or
  22.12+ is recommended)
- A terminal for the backend and another for the frontend

## Run locally

From the project directory, create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the backend and start FastAPI:

```bash
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

The first startup creates `netpulse.db` in the project directory. Keep this terminal
running. The API is at <http://127.0.0.1:8000>, and interactive API documentation is
at <http://127.0.0.1:8000/docs>.

In a second terminal, start the dashboard:

```bash
cd frontend
npm ci
npm run dev
```

Open the URL Vite prints, normally <http://localhost:5173>. Vite proxies `/devices`
and `/analytics` to the backend at `http://127.0.0.1:8000`.

If port 8000 is occupied, start Uvicorn on another port and set the proxy target
before starting Vite. For example:

```bash
# Terminal 1, project root
python -m uvicorn app.main:app --port 18000

# Terminal 2, frontend directory (macOS/Linux)
NETPULSE_API_TARGET=http://127.0.0.1:18000 npm run dev
```

PowerShell: `$env:NETPULSE_API_TARGET="http://127.0.0.1:18000"; npm run dev`.

## Optional demo data

With the backend started at least once so the database tables exist, open a terminal
in the project root and activate the same virtual environment:

```bash
python -m scripts.seed_devices
python -m scripts.seed_devices
```

The first run adds up to 15 predefined devices; the second skips existing demo IPs
without overwriting other devices. A fresh database has **15 devices: 11 online and
4 offline**.

To demonstrate alert analytics:

```bash
python -m scripts.seed_demo_alerts
python -m scripts.seed_demo_alerts
```

This adds marked demo alerts for up to two existing devices, including two for one
device. It is repeatable and creates a SQLite backup named
`netpulse-before-demo-alerts.db` before the first seed. Remove only the marked demo
alerts with:

```bash
python -m scripts.seed_demo_alerts --cleanup
```

Backups, SQLite databases, dependencies, and build outputs are ignored by Git.

## API overview

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `POST` | `/devices` | Register a device |
| `GET` | `/devices` | List devices; supports `search`, `status`, `device_type`, `limit`, and `offset` |
| `GET` | `/devices/summary` | Full-inventory counts and device types |
| `GET` | `/devices/{device_id}` | Retrieve a device |
| `PATCH` | `/devices/{device_id}/status` | Update status |
| `GET` | `/devices/{device_id}/probe` | Simulated probe |
| `GET` | `/alerts` | List offline-transition alerts |
| `GET` | `/analytics/devices` | Device and alert analytics |

`limit` accepts 1–100; an offset without a limit uses a page size of 20. Duplicate IDs
return `409`, missing devices return `404`, and invalid input returns `422`.

Example:

```bash
curl -X POST http://127.0.0.1:8000/devices \
  -H "Content-Type: application/json" \
  -d '{"device_id":"RTR-101","name":"Branch Router","device_type":"router","ip_address":"192.168.10.1","status":"online"}'

curl -X PATCH http://127.0.0.1:8000/devices/RTR-101/status \
  -H "Content-Type: application/json" \
  -H "X-Request-ID: demo-trace-101" \
  -d '{"status":"offline"}'

curl http://127.0.0.1:8000/alerts
```

## Tests and examples

Run backend tests from the project root:

```bash
python -m pytest -q
python -m examples.async_probe_demo
python -m scripts.explain_analytics
```

Tests use isolated temporary SQLite files. The async example compares sequential and
concurrent simulated probes. The query-plan script inspects the alert aggregation query.
Build the frontend with `cd frontend && npm run build`.

## Project layout

```text
app/
  db/                  SQLite engine, session, and ORM models
  repositories/        Repository contract and implementations
  services/            Device business rules and simulated probe
  routes/              Device and analytics API routes
  middleware/          Request ID and request logging
frontend/              React, TypeScript, and Vite dashboard
scripts/               Idempotent demo data and query-plan tools
examples/              Async probe timing example
tests/                 Isolated service and API tests
docs/screenshots/      Screenshots captured from the running app
```

## Logging and safety

Application logs include request IDs and event names. The redaction processor masks
specific top-level fields such as `password`, `token`, and `secret`; it is a safety
net, not a substitute for avoiding sensitive data in logs. Do not put credentials,
personal information, local databases, or `.env` files in Git.
