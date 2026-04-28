# Expense Tracker

📖 **Full project documentation** with HLD/LLD diagrams, API reference, design system, deployment guide, and troubleshooting:
- HTML: [`docs/index.html`](docs/index.html) — `npm run docs` and open <http://localhost:8765>
- Word: [`docs/expense-tracker.docx`](docs/expense-tracker.docx) — regenerate with `npm run docs:docx` (requires `python-docx`)

A full-stack expense tracker:

- **Backend**: Spring Boot 3.5 (Java 17), Spring Security + JWT, Spring Data JPA, H2 (file-based)
- **Frontend**: React 18 + TypeScript + Vite, Chart.js, Bootstrap 5

## Features

- Register / login with JWT auth
- Per-user categories (name + color)
- Per-user expenses (amount, description, date, category) with date- and category-range filtering
- Monthly summary with a doughnut chart of spend by category

## Project layout

```
.
├── pom.xml                 # Spring Boot backend
├── mvnw, mvnw.cmd          # Maven Wrapper (no global Maven needed)
├── src/                    # Java sources + tests
└── frontend/               # Vite/React/TS SPA
```

## Prerequisites

- JDK 17 (`brew install openjdk@17` on macOS)
- Node 18+ and npm

## Run it (dev)

One-time setup, then a single command runs both backend and frontend:

```bash
npm install   # installs root deps + frontend deps (via postinstall)
npm run dev   # starts BE on :8080 and FE on :5173 with prefixed logs
```

Open <http://localhost:5173>. The frontend calls the backend directly at `http://localhost:8081` via CORS (Spring is configured to allow the Vite dev origin). To point the frontend at a different backend, set `VITE_API_BASE_URL=http://otherhost:port` before `npm run dev`.

A demo account is auto-seeded on first run (when the DB is empty):

- **Username**: `demo`
- **Password**: `demo1234`

It comes with 4 categories and 7 expenses in the current month so the dashboard chart has something to render. To reset, stop the server and `rm -rf data/`.

If `JAVA_HOME` isn't set in your shell, the npm scripts default to `/opt/homebrew/opt/openjdk@17` (brew install path on macOS). Override by exporting `JAVA_HOME` before running. To run the backend on a different port, set `SERVER_PORT=9000 npm run dev` (and update `frontend/vite.config.ts` proxy to match).

The H2 console is at <http://localhost:8081/h2-console> (JDBC URL `jdbc:h2:file:./data/expense-tracker`, user `sa`, no password).

### Run pieces individually

```bash
npm run dev:backend   # only the Spring Boot API
npm run dev:frontend  # only the Vite dev server
```

### Stopping

`Ctrl+C` in the `npm run dev` terminal stops both processes — `concurrently --kill-others` propagates the signal to both children, and `exec` in each script ensures the JVM/vite are direct children (no orphans).

If something is left running (e.g. you killed the terminal abruptly):

```bash
npm run stop          # SIGTERM anything on :8081/:5173, SIGKILL after 2s
```

## Build

```bash
npm run build         # builds frontend (dist/) then backend (target/*.jar)
```

To run the packaged backend:

```bash
java -jar target/expense-tracker-0.0.1-SNAPSHOT.jar
```

## Configuration

`src/main/resources/application.properties` — override via env vars:

| Property | Env var | Default |
| --- | --- | --- |
| `app.jwt.secret` | `JWT_SECRET` | dev placeholder (change in prod) |
| `app.jwt.expiration-ms` | — | 24h |
| `app.cors.allowed-origins` | `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` |
| `spring.datasource.url` | — | H2 file at `./data/expense-tracker` |

The JWT secret must be at least 32 bytes for HS256.

## API surface

```
POST   /api/auth/register       { username, email, password }     → { token, userId, username }
POST   /api/auth/login          { username, password }            → { token, userId, username }
POST   /api/auth/logout

GET    /api/categories
POST   /api/categories          { name, color }
PUT    /api/categories/{id}     { name, color }
DELETE /api/categories/{id}

GET    /api/expenses?from=&to=&categoryId=
POST   /api/expenses            { amount, description, date, categoryId }
PUT    /api/expenses/{id}       { amount, description, date, categoryId }
DELETE /api/expenses/{id}
GET    /api/expenses/summary?month=YYYY-MM    → { month, total, byCategory: [...] }
```

All `/api/**` endpoints other than `/api/auth/**` require an `Authorization: Bearer <token>` header (or `AUTH_TOKEN` cookie).

## Tests

```bash
npm test          # or: ./mvnw test
```

## Notes / not done

- No refresh tokens; the JWT TTL is 24h
- No CSRF protection on the REST API (stateless JWT, stored in localStorage)
- H2 file-based DB is fine for personal use; swap to Postgres by changing the JDBC URL and adding the driver
- No Docker / CI yet
