# Service Booking & Appointment Management System

A backend REST API for discovering services, booking appointments, and managing the full
lifecycle of bookings, payments, reviews, and notifications — built for the "Service Booking &
Appointment Management System" backend engineering assignment.

## Tech Stack

- **FastAPI** — async web framework, auto-generated OpenAPI/Swagger docs
- **SQLAlchemy 2.0** — ORM
- **Alembic** — database migrations
- **Pydantic v2** — request/response validation
- **JWT (python-jose)** + **bcrypt (passlib)** — authentication
- **PostgreSQL** (production) / **SQLite** (zero-setup local dev — default)

## Architecture

The project follows a layered architecture with the **Repository Pattern** and **Dependency
Injection** throughout:

```
app/
  api/v1/endpoints/   → FastAPI routers (HTTP layer only — no business logic)
  logic/               → Business logic / use-cases (validation, rules, orchestration)
  repositories/        → Data access layer (SQLAlchemy queries, one per aggregate)
  models/              → SQLAlchemy ORM models
  schemas/              → Pydantic request/response models
  core/                → Config, security (JWT/hashing), RBAC dependencies, exceptions
  background/           → Background jobs (appointment reminders)
  utils/                 → File upload helpers
alembic/                → DB migrations
uploads/                → Uploaded profile/service images (created at runtime)
postman_collection.json → Importable Postman collection
```

Each HTTP request flows: **Router → Logic (Service class) → Repository → Model**. This keeps
routers thin, business rules unit-testable in isolation, and swapping the persistence layer
straightforward.

## Setup Instructions

### 1. Clone & create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

By default `.env` points at a local SQLite file (`sqlite:///./service_booking.db`) so the app
runs with **zero external setup**. To use PostgreSQL instead, uncomment/set:

```
DATABASE_URL=postgresql://postgres:password@localhost:5432/service_booking_db
```

Also change `SECRET_KEY` to a long random value before deploying anywhere real.

### 3. Run database migrations

```bash
alembic upgrade head
```

(On first run against SQLite, the app will also auto-create tables on startup as a convenience —
see `app/main.py`'s startup event — but Alembic is the source of truth for schema evolution and
is required when using PostgreSQL in a team/CI setting.)

### 4. Run the app

```bash
uvicorn app.main:app --reload
```

- API base: `http://localhost:8000/api/v1`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 5. Run with Docker (PostgreSQL included)

```bash
docker compose up --build
```

This starts a PostgreSQL container and the API, running Alembic migrations automatically before
the server starts.

## Authentication

1. `POST /api/v1/auth/register` — create a user with `role`: `admin`, `provider`, or `customer`.
2. `POST /api/v1/auth/login` — returns `access_token` (60 min default) and `refresh_token` (7 days
   default).
3. Send `Authorization: Bearer <access_token>` on subsequent requests.
4. `POST /api/v1/auth/refresh` — exchange a refresh token for a new token pair.

> Note: login uses a JSON body (`{"email", "password"}`) rather than OAuth2 form-encoded
> credentials, so Swagger's padlock "Authorize" button won't auto-fill from `/docs` — call
> `/auth/login` directly (via `/docs` "Try it out" or Postman) and paste the returned
> `access_token` into the Authorize dialog instead.

## Role-Based Access Control

| Role | Can do |
|---|---|
| **customer** | Browse services, book/cancel/reschedule appointments, pay, leave reviews |
| **provider** | Manage own services & availability, confirm/reject/complete bookings, view provider dashboard |
| **admin** | Full access to all resources, admin dashboard, can moderate any service/booking |

Enforced via the `RoleChecker` dependency (`app/core/dependencies.py`), plus ownership checks in
the logic layer (e.g. a provider can only edit *their own* services/availability/bookings).

## Core Business Rules Implemented

- **No double-booking**: a booking is only accepted if (a) the service is `active`, (b) the
  provider has a matching `available` availability block covering the exact time range, and
  (c) no other active (`pending`/`confirmed`) booking overlaps that provider's slot.
- **No duplicate customer bookings** for the identical service + date + time.
- **Overlap prevention** on provider availability creation/update (`app/logic/availability_service.py`).
- **Reschedule** cancels the original booking and creates a new one referencing it via
  `rescheduled_from_id`, preserving full history while re-running all the same conflict checks.
- **Reviews** are only allowed once a booking is `completed`, one review per booking; the
  provider's `average_rating`/`total_reviews` are recalculated on every create/update/delete.
- **Notifications** are fired automatically on booking created/confirmed/rejected/cancelled/
  rescheduled/completed and on payment status changes.
- **Appointment reminders** run as a background job (`app/background/reminders.py`) — trigger
  manually via `POST /api/v1/notifications/trigger-reminders` (admin-only) for demo purposes, or
  wire it to a scheduler (cron/APScheduler) in production.

## API Endpoints

See `postman_collection.json` for a ready-to-import collection, or Swagger UI at `/docs` for the
full interactive spec. Endpoints are grouped as:

- `Authentication` — register, login, refresh, profile, change password
- `Services` — CRUD + search/filter (keyword, category, price range, provider)
- `Provider Availability` — CRUD + overlap-prevented slot creation + `GET /providers/{id}/slots`
- `Bookings` — create, list (role-scoped), confirm/reject/cancel/reschedule/complete
- `Payments` — simulated payment creation, retrieval, refund
- `Reviews & Ratings` — create/update/delete, list by provider, auto-rating aggregation
- `Notifications` — list, mark read, trigger reminder job
- `Dashboard & Reports` — admin and provider dashboards
- `File Upload` — profile image, service image (type/size validated, stored on disk + DB record)

## Database Schema

Key relationships (see `app/models/` for full definitions with indexes/constraints):

- `User` 1—N `Service` (as provider)
- `User` 1—N `ProviderAvailability` (as provider)
- `User` 1—N `Booking` (as customer *and* separately as provider)
- `Service` 1—N `Booking`
- `Booking` 1—1 `Payment`
- `Booking` 1—1 `Review`
- `User` 1—N `Notification`
- `User` 1—N `UploadedFile`

A schema diagram can be generated from the models with a tool such as `eralchemy` or by rendering
`alembic/versions/0001_initial_schema.py` through a migration-to-ERD tool of your choice.

## Testing the Happy Path

1. Register a `provider` and a `customer`.
2. Log in as the provider → `POST /services` → `POST /availability` (e.g. 09:00–17:00, 30 min
   slots).
3. Log in as the customer → `GET /providers/{provider_id}/slots?date=...` to see open slots →
   `POST /bookings`.
4. Log in as the provider → `PUT /bookings/{id}/confirm`.
5. On the appointment date → `PUT /bookings/{id}/complete`.
6. Log in as the customer → `POST /reviews` for that booking.
7. Log in as the provider → `GET /dashboard/provider` to see updated earnings/rating.

## Known Limitations / Notes for Reviewers

- Payments are **simulated** (no real gateway) per the assignment spec — status resolves
  immediately based on amount.
- The initial Alembic migration (`0001_initial_schema.py`) was hand-written to mirror the
  SQLAlchemy models exactly, since `alembic revision --autogenerate` requires a live DB
  connection; regenerate it against your target DB if you add new fields (`alembic revision
  --autogenerate -m "..."`).
- CORS is wide-open (`allow_origins=["*"]`) for ease of local testing/evaluation — tighten this
  for any real deployment.
- SQLite is used as the zero-setup default; all code paths are portable to PostgreSQL by
  changing `DATABASE_URL` — SQLAlchemy handles the dialect differences.

## Bonus Features Implemented

- ✅ Refresh token authentication
- ✅ Soft-delete-equivalent cancellation history (bookings are never hard-deleted, statuses are
  tracked through the full lifecycle instead)
- ✅ Docker + docker-compose setup (API + PostgreSQL)
- ✅ Repository pattern, DI, pagination, filtering/search, background tasks, RBAC, structured
  exception handling — all required "Technical Requirements" items

Not implemented (left as clearly-scoped extensions): email delivery of reminders (notifications
are stored in-app rather than emailed), coupon/discount system, CSV export, Redis caching,
WebSocket push notifications.
