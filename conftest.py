import os
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

os.environ.setdefault("DJANGO_SECRET_KEY", "test-secret-key-for-pytest-only")
os.environ.setdefault("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver")
os.environ.setdefault("DEBUG", "False")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def applicant_user(db):
    User = get_user_model()
    return User.objects.create_user(
        username="applicant1",
        email="applicant1@example.com",
        password="StrongPassword123!",
        role="user",
    )


@pytest.fixture
def other_applicant(db):
    User = get_user_model()
    return User.objects.create_user(
        username="applicant2",
        email="applicant2@example.com",
        password="StrongPassword123!",
        role="user",
    )


@pytest.fixture
def admin_user(db):
    User = get_user_model()
    return User.objects.create_user(
        username="admin1",
        email="admin1@example.com",
        password="AdminPassword123!",
        role="admin",
        is_staff=True,
    )


@pytest.fixture
def auth_client(api_client, applicant_user):
    api_client.force_authenticate(user=applicant_user)
    return api_client


@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client
