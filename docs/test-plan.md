# Test Plan — Nexus Job Board Backend

## 1. Scope

This test plan covers automated API verification for the Django REST Framework backend (`users`, `jobs`, and `applications` apps) with emphasis on **authentication, JWT lifecycle security, role-based authorization, data isolation, and failure-path validation**.

### In Scope
- User registration, credential login, profile access, password change, and logout
- JWT issuance, refresh-token rotation, and blacklist enforcement after logout/rotation
- Role-based access control across `jobs`, `categories`, `companies`, and `applications`
- Failure-path HTTP status codes (`400`, `401`, `403`, `404`) for invalid payloads, unauthenticated requests, forbidden writes, and missing resources
- Active-job filtering on public job listing endpoints

### Out of Scope
- Load/stress testing and DRF throttle rate saturation
- Celery task broker integration (`CELERY_BROKER_URL`)
- Live PostgreSQL/Render deployment smoke tests (CI uses in-memory SQLite)

---

## 2. Role & Permission Matrix

| Endpoint | Anonymous | Applicant (`role='user'`, `is_staff=False`) | Admin (`is_staff=True`) |
| :--- | :--- | :--- | :--- |
| `POST /api/users/register/` | `200` (`400` on invalid/duplicate) | `200` (`400` on invalid/duplicate) | `200` |
| `POST /api/token/` & `POST /api/token/refresh/` | `200` valid / `401` invalid or blacklisted | `200` valid / `401` invalid or blacklisted | `200` |
| `GET/PUT /api/users/profile/` | `401` | `200` (own profile only) | `200` |
| `POST /api/users/logout/` | `401` | `205` valid / `400` bad token | `205` |
| `PUT /api/users/change-password/` | `401` | `200` valid / `400` wrong old password | `200` |
| `GET /api/jobs/`, `categories/`, `companies/` | `200` (`404` missing) | `200` (`404` missing) | `200` |
| `POST/PUT/PATCH/DELETE /api/jobs/`, `categories/`, `companies/` | `401` | `403` | `201`/`200`/`204` |
| `GET /api/applications/` | `401` | `200` (own applications only) | `200` (all applications) |
| `POST /api/applications/` | `401` | `201` (`400` invalid `job_id`) | `201` |
| `GET/DELETE /api/applications/{id}/` | `401` | `200`/`204` own, `404` other user's | `200`/`204` |

> **Note:** `IsAdminOrReadOnly` in `jobs/permissions.py` gates writes on `request.user.is_staff`. See [`sample-bug-02.md`](bug-reports/sample-bug-02.md) for the mismatch with `User.is_admin()`.

---

## 3. Test Data Strategy

All tests are isolated per test function using `pytest-django` transactional database rollback against an in-memory SQLite database (`DATABASE_URL=sqlite:///:memory:`).

Shared fixtures in `conftest.py`:
- `api_client`: unauthenticated DRF `APIClient`
- `applicant_user` / `other_applicant`: standard non-staff users (`role="user"`, `is_staff=False`)
- `admin_user`: staff administrator (`role="admin"`, `is_staff=True`)
- `auth_client` / `admin_client`: pre-authenticated `APIClient` instances

App-level fixtures (`jobs/tests.py`, `applications/tests.py`) create minimal `Category`, `Company`, `Job`, and `Application` records with deterministic slugs and IDs.

---

## 4. CI Execution

- **Framework:** `pytest 8.4.2` + `pytest-django 4.11.1`
- **Configuration:** `pytest.ini` (`DJANGO_SETTINGS_MODULE = core.settings_test`, `addopts = -v --tb=short`)
- **Workflow:** `.github/workflows/ci.yml` runs on every `push` and `pull_request` to `main` on `ubuntu-latest` with Python 3.12.
- **Local run:**
  ```bash
  source .venv/bin/activate
  pytest
  ```
- **Pass criteria:** 100% of collected tests pass with exit code `0`.
