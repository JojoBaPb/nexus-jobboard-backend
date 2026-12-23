# Nexus Job Board Backend

[![CI](https://github.com/JojoBaPb/nexus-jobboard-backend/actions/workflows/ci.yml/badge.svg)](https://github.com/JojoBaPb/nexus-jobboard-backend/actions/workflows/ci.yml)

A Render-ready Django REST Framework API for job postings, company/category management, and role-based job applications with JWT authentication.

---

## What This Demonstrates

- **JWT auth with token blacklisting**: Access & refresh token issuance (`/api/token/`, `/api/token/refresh/`), refresh token rotation (`ROTATE_REFRESH_TOKENS=True`, `BLACKLIST_AFTER_ROTATION=True`), and logout blacklisting via `rest_framework_simplejwt.token_blacklist`.
- **Role-based permissions**: Public read access to job listings, categories, and companies; admin-only creation/modification of jobs, categories, companies, and application management; authenticated users can apply and withdraw their own applications.
- **OpenAPI docs**: Interactive Swagger UI (`/api/docs/swagger/`), ReDoc (`/api/docs/redoc/`), and live/exported OpenAPI 3.0.3 schema (`/api/schema/` and [`schema.yml`](schema.yml)) powered by `drf-spectacular`.

---

## Architecture

```mermaid
flowchart LR
    Client["Client / Swagger UI"] -->|"HTTP + Bearer JWT"| DRF["Django REST Framework"]
    DRF -->|"Auth & Token Blacklist"| Users["users app (SimpleJWT)"]
    DRF -->|"Jobs, Categories, Companies"| Jobs["jobs app"]
    DRF -->|"Job Applications"| Apps["applications app"]
    DRF -->|"OpenAPI 3.0.3"| Docs["drf-spectacular (/api/schema/)"]
    Users --> DB[("SQLite (dev) / PostgreSQL (prod)")]
    Jobs --> DB
    Apps --> DB
```

---

## Tech Stack

- **Backend**: Django 5.2, Django REST Framework 3.16
- **Authentication**: JWT (`djangorestframework-simplejwt` with token blacklisting)
- **API Docs**: `drf-spectacular` (Swagger UI, ReDoc, OpenAPI 3.0.3)
- **Database**: SQLite (local default) / PostgreSQL via `DATABASE_URL` (`dj-database-url`)
- **Static Files & Server**: WhiteNoise, Gunicorn (Render-ready)

---

## Project Structure

```text
core/          # Django settings, root URLs, WSGI/ASGI
users/         # Custom user model, registration, JWT auth & profile endpoints
jobs/          # Jobs, categories, and companies CRUD APIs
applications/  # Job applications linked to users and jobs
schema.yml     # Canonical OpenAPI 3.0.3 schema
```

---

## Local Development

1. Clone the repository and create a virtual environment:

   ```bash
   git clone https://github.com/JojoBaPb/nexus-jobboard-backend
   cd nexus-jobboard-backend
   python -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Set required environment variables (or add them to a `.env` file):

   ```bash
   export DJANGO_SECRET_KEY="dev-secret-key-change-me"
   export ALLOWED_HOSTS="localhost,127.0.0.1"
   export DEBUG="True"
   ```

4. Run migrations and start the development server:

   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

---

## API Documentation

Once the server is running locally:

- **Swagger UI**: `http://127.0.0.1:8000/api/docs/swagger/`
- **ReDoc**: `http://127.0.0.1:8000/api/docs/redoc/`
- **OpenAPI Schema**: `http://127.0.0.1:8000/api/schema/` (exported in [`schema.yml`](schema.yml))

---

## API Endpoints

### Users & Authentication

| Method | Endpoint                      | Description                      |
| ------ | ----------------------------- | -------------------------------- |
| POST   | `/api/users/register/`        | Register a new user              |
| POST   | `/api/token/`                 | Login (obtain JWT pair)          |
| POST   | `/api/token/refresh/`         | Refresh JWT access token         |
| GET    | `/api/users/profile/`         | Get user profile                 |
| PUT    | `/api/users/profile/`         | Update user profile              |
| POST   | `/api/users/change-password/` | Change password                  |
| POST   | `/api/users/logout/`          | Logout (blacklist refresh token) |

### Jobs

| Method | Endpoint          | Description                   |
| ------ | ----------------- | ----------------------------- |
| GET    | `/api/jobs/`      | List all jobs                 |
| POST   | `/api/jobs/`      | Create a new job (Admin only) |
| GET    | `/api/jobs/{id}/` | Retrieve job details          |
| PUT    | `/api/jobs/{id}/` | Update job (Admin only)       |
| DELETE | `/api/jobs/{id}/` | Delete job (Admin only)       |

### Categories

| Method | Endpoint                | Description                  |
| ------ | ----------------------- | ---------------------------- |
| GET    | `/api/categories/`      | List categories              |
| POST   | `/api/categories/`      | Create category (Admin only) |
| GET    | `/api/categories/{id}/` | Get category details         |
| PUT    | `/api/categories/{id}/` | Update category (Admin only) |
| DELETE | `/api/categories/{id}/` | Delete category (Admin only) |

### Companies

| Method | Endpoint               | Description                 |
| ------ | ---------------------- | --------------------------- |
| GET    | `/api/companies/`      | List companies              |
| POST   | `/api/companies/`      | Create company (Admin only) |
| GET    | `/api/companies/{id}/` | Get company details         |
| PUT    | `/api/companies/{id}/` | Update company (Admin only) |
| DELETE | `/api/companies/{id}/` | Delete company (Admin only) |

### Applications

| Method | Endpoint                  | Description                                |
| ------ | ------------------------- | ------------------------------------------ |
| GET    | `/api/applications/`      | List all applications (Admin only)         |
| POST   | `/api/applications/`      | Apply for a job (requires login)           |
| GET    | `/api/applications/{id}/` | Get details of a specific application      |
| DELETE | `/api/applications/{id}/` | Withdraw application (owner or admin only) |

Example payload (`POST /api/applications/`):

```json
{
  "job": 2,
  "cover_letter": "I'm a great fit!"
}
```

---

## Deployment (Render-ready)

This backend is **Render-ready** with Gunicorn, WhiteNoise static file serving, and `dj-database-url` for PostgreSQL configuration.

Build & start command for Render:

```bash
python manage.py migrate --noinput && python manage.py collectstatic --noinput && gunicorn core.wsgi:application --bind 0.0.0.0:$PORT
```

---

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.
