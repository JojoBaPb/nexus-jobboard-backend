# Bug Report 02 — `IsAdminOrReadOnly` Ignores `User.role='admin'` Without `is_staff=True`

| Field | Value |
| :--- | :--- |
| **ID** | `NEXUS-BUG-002` |
| **Severity** | Medium (authorization inconsistency) |
| **Status** | Open (documented) |
| **Component** | `jobs/permissions.py` (`IsAdminOrReadOnly`) & `applications/views.py` |
| **Found By** | Code review & RBAC test plan mapping |

## Summary
The custom `User` model defines a `role` field (`'user'` / `'admin'`) and an `is_admin()` helper (`self.role == 'admin' or self.is_superuser`), but `IsAdminOrReadOnly` and `ApplicationViewSet.get_queryset()` only check `request.user.is_staff`.

## Steps to Reproduce
1. Create a user with `role='admin'` and `is_staff=False`:
   ```python
   User.objects.create_user(username="ops_admin", email="ops@example.com", password="Password123!", role="admin")
   ```
2. Obtain a JWT access token for `ops_admin`.
3. Send `POST /api/jobs/` with a valid job payload.

## Expected Result
A user with `role='admin'` (for whom `user.is_admin()` returns `True`) should be authorized to create, edit, and delete jobs, categories, and companies—or the redundant `role` field should be removed/synchronized with `is_staff`.

## Actual Result
`POST /api/jobs/` returns `403 Forbidden` because `IsAdminOrReadOnly.has_permission()` only evaluates:
```python
return request.user and request.user.is_authenticated and request.user.is_staff
```

## Root Cause
Two parallel admin concepts exist (`User.role == 'admin'` via `User.is_admin()` vs. Django's built-in `is_staff`), and permission classes check only `is_staff`.

## Proposed Fix
Update `IsAdminOrReadOnly.has_permission()` (and `ApplicationViewSet.get_queryset()` / `IsAdminOrOwner`) to use:
```python
return bool(request.user and request.user.is_authenticated and request.user.is_admin())
```
or ensure `User.save()` sets `self.is_staff = True` when `self.role == 'admin'`, then add a regression test for a `role='admin', is_staff=False` account.
