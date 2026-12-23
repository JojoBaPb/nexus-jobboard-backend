import pytest
from django.contrib.auth import get_user_model
from rest_framework import status

User = get_user_model()


@pytest.mark.django_db
class TestAuthenticationAndJWT:
    def test_register_valid_user_returns_tokens(self, api_client):
        payload = {
            "username": "newdev",
            "email": "newdev@example.com",
            "password": "ComplexPassword!2026",
        }
        response = api_client.post("/api/users/register/", payload, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["user"]["username"] == "newdev"
        assert "access" in response.data["token"]
        assert "refresh" in response.data["token"]
        assert User.objects.filter(username="newdev").exists()

    def test_register_invalid_payload_returns_400(self, api_client):
        response = api_client.post(
            "/api/users/register/",
            {"username": "weakuser", "email": "not-an-email", "password": "123"},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data
        assert "password" in response.data

    def test_register_duplicate_username_returns_400(self, api_client, applicant_user):
        response = api_client.post(
            "/api/users/register/",
            {
                "username": applicant_user.username,
                "email": "unique@example.com",
                "password": "ComplexPassword!2026",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "username" in response.data

    def test_login_invalid_credentials_returns_401(self, api_client, applicant_user):
        response = api_client.post(
            "/api/token/",
            {"username": applicant_user.username, "password": "WrongPassword!"},
            format="json",
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.parametrize(
        "method,url",
        [
            ("get", "/api/users/profile/"),
            ("put", "/api/users/profile/"),
            ("post", "/api/users/logout/"),
            ("put", "/api/users/change-password/"),
        ],
    )
    def test_protected_user_endpoints_require_auth(self, api_client, method, url):
        response = getattr(api_client, method)(url, {}, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_logout_blacklists_refresh_token(self, api_client, applicant_user):
        login_res = api_client.post(
            "/api/token/",
            {"username": applicant_user.username, "password": "StrongPassword123!"},
            format="json",
        )
        assert login_res.status_code == status.HTTP_200_OK
        access = login_res.data["access"]
        refresh = login_res.data["refresh"]

        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        logout_res = api_client.post(
            "/api/users/logout/",
            {"refresh": refresh},
            format="json",
        )
        assert logout_res.status_code == status.HTTP_205_RESET_CONTENT

        # Reusing the blacklisted refresh token must fail
        reuse_res = api_client.post(
            "/api/token/refresh/",
            {"refresh": refresh},
            format="json",
        )
        assert reuse_res.status_code == status.HTTP_401_UNAUTHORIZED

    def test_refresh_token_rotation_blacklists_previous_token(self, api_client, applicant_user):
        login_res = api_client.post(
            "/api/token/",
            {"username": applicant_user.username, "password": "StrongPassword123!"},
            format="json",
        )
        old_refresh = login_res.data["refresh"]

        first_refresh = api_client.post(
            "/api/token/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        assert first_refresh.status_code == status.HTTP_200_OK
        assert "access" in first_refresh.data
        assert first_refresh.data["refresh"] != old_refresh

        replay_res = api_client.post(
            "/api/token/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        assert replay_res.status_code == status.HTTP_401_UNAUTHORIZED

    def test_logout_with_invalid_or_missing_token_returns_400(self, auth_client):
        missing_res = auth_client.post("/api/users/logout/", {}, format="json")
        invalid_res = auth_client.post(
            "/api/users/logout/",
            {"refresh": "not-a-valid-jwt"},
            format="json",
        )

        assert missing_res.status_code == status.HTTP_400_BAD_REQUEST
        assert invalid_res.status_code == status.HTTP_400_BAD_REQUEST

    def test_change_password_wrong_old_password_returns_400(self, auth_client):
        response = auth_client.put(
            "/api/users/change-password/",
            {"old_password": "IncorrectPassword!", "new_password": "NewStrongPassword!99"},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_change_password_success(self, api_client, applicant_user):
        api_client.force_authenticate(user=applicant_user)
        response = api_client.put(
            "/api/users/change-password/",
            {"old_password": "StrongPassword123!", "new_password": "NewStrongPassword!99"},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK

        api_client.force_authenticate(user=None)
        login_res = api_client.post(
            "/api/token/",
            {"username": applicant_user.username, "password": "NewStrongPassword!99"},
            format="json",
        )
        assert login_res.status_code == status.HTTP_200_OK
