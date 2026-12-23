import pytest
from rest_framework import status

from jobs.models import Category, Company, Job
from .models import Application


@pytest.fixture
def sample_job(db, admin_user):
    category = Category.objects.create(name="Data Engineering", slug="data-engineering")
    company = Company.objects.create(name="Nexus Corp", website="https://nexus.example.com")
    return Job.objects.create(
        title="Backend API Developer",
        description="Build reliable APIs.",
        company=company,
        category=category,
        location="Remote",
        job_type=Job.FULL_TIME,
        posted_by=admin_user,
    )


@pytest.mark.django_db
class TestApplicationsSecurityAndValidation:
    @pytest.mark.parametrize(
        "method,url",
        [
            ("get", "/api/applications/"),
            ("post", "/api/applications/"),
            ("get", "/api/applications/1/"),
            ("delete", "/api/applications/1/"),
        ],
    )
    def test_unauthenticated_requests_return_401(self, api_client, method, url):
        response = getattr(api_client, method)(url, {}, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_applicant_can_create_and_list_own_applications(self, auth_client, applicant_user, sample_job):
        create_res = auth_client.post(
            "/api/applications/",
            {"job_id": sample_job.id, "cover_letter": "Excited to contribute."},
            format="json",
        )
        assert create_res.status_code == status.HTTP_201_CREATED
        assert create_res.data["applicant"]["id"] == applicant_user.id

        list_res = auth_client.get("/api/applications/")
        assert list_res.status_code == status.HTTP_200_OK
        assert len(list_res.data) == 1
        assert list_res.data[0]["id"] == create_res.data["id"]

    def test_applicant_cannot_access_other_applicants_application(
        self, auth_client, other_applicant, sample_job
    ):
        other_app = Application.objects.create(
            applicant=other_applicant,
            job=sample_job,
            cover_letter="Private application.",
        )

        list_res = auth_client.get("/api/applications/")
        assert list_res.status_code == status.HTTP_200_OK
        assert all(item["id"] != other_app.id for item in list_res.data)

        detail_res = auth_client.get(f"/api/applications/{other_app.id}/")
        delete_res = auth_client.delete(f"/api/applications/{other_app.id}/")
        assert detail_res.status_code == status.HTTP_404_NOT_FOUND
        assert delete_res.status_code == status.HTTP_404_NOT_FOUND
        assert Application.objects.filter(id=other_app.id).exists()

    def test_admin_can_list_all_applications(self, admin_client, applicant_user, sample_job):
        Application.objects.create(
            applicant=applicant_user,
            job=sample_job,
            cover_letter="Admin visible.",
        )

        response = admin_client.get("/api/applications/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1

    def test_invalid_application_payload_returns_400(self, auth_client):
        missing_res = auth_client.post("/api/applications/", {"cover_letter": "No job id"}, format="json")
        bad_job_res = auth_client.post("/api/applications/", {"job_id": 99999}, format="json")

        assert missing_res.status_code == status.HTTP_400_BAD_REQUEST
        assert "job_id" in missing_res.data
        assert bad_job_res.status_code == status.HTTP_400_BAD_REQUEST
        assert "job_id" in bad_job_res.data

    def test_non_existent_application_returns_404(self, auth_client):
        response = auth_client.get("/api/applications/99999/")
        assert response.status_code == status.HTTP_404_NOT_FOUND
