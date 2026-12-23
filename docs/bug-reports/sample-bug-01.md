# Bug Report 01 — `ApplicationViewSet` Queries Wrong Field Name (`user` vs. `applicant`)

| Field | Value |
| :--- | :--- |
| **ID** | `NEXUS-BUG-001` |
| **Severity** | High (core user flow broken) |
| **Status** | Fixed |
| **Component** | `applications/views.py` (`ApplicationViewSet`) |
| **Found By** | `pytest` security & failure-path audit (`applications/tests.py`) |

## Summary
Authenticated non-staff users received an unhandled server error (`500 Internal Server Error`) when listing or creating job applications because `ApplicationViewSet` referenced `user` instead of the model's `applicant` foreign key.

## Steps to Reproduce
1. Authenticate as a standard applicant (`is_staff=False`).
2. Send `GET /api/applications/` with `Authorization: Bearer <access_token>`.
3. Send `POST /api/applications/` with payload `{"job_id": 1, "cover_letter": "Interested."}`.

## Expected Result
- `GET /api/applications/` returns `200 OK` with only the authenticated applicant's records.
- `POST /api/applications/` returns `201 Created` with the created application linked to the authenticated applicant.

## Actual Result
- `GET /api/applications/` raised `django.core.exceptions.FieldError: Cannot resolve keyword 'user' into field.`
- `POST /api/applications/` raised `TypeError: Application() got unexpected keyword arguments: 'user'`.

## Root Cause
`applications/models.py` defines the foreign key as `applicant`, whereas `applications/views.py` previously used:
```python
return Application.objects.filter(user=user)

def perform_create(self, serializer):
    serializer.save(user=self.request.user)
```

## Fix
Updated both lines in `applications/views.py` to use `applicant`:
```python
return Application.objects.filter(applicant=user)

def perform_create(self, serializer):
    serializer.save(applicant=self.request.user)
```

## Regression Coverage
Verified by `TestApplicationsSecurityAndValidation.test_applicant_can_create_and_list_own_applications` and `test_applicant_cannot_access_other_applicants_application` in `applications/tests.py`.
