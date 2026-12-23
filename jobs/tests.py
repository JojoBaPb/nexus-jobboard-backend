import pytest
from rest_framework import status

from .models import Category, Company, Job


@pytest.fixture
def category(db):
    return Category.objects.create(name="Backend Engineering", slug="backend-engineering")


@pytest.fixture
def company(db):
    return Company.objects.create(name="Acme Labs", website="https://acme.example.com")


@pytest.fixture
def job(db, category, company, admin_user):
    return Job.objects.create(
        title="Senior Python Engineer",
        description="Build Django REST APIs.",
        company=company,
        category=category,
        location="Remote",
        job_type=Job.FULL_TIME,
        is_active=True,
        posted_by=admin_user,
    )


@pytest.mark.django_db
class TestJobPermissionsAndValidation:
    def test_public_can_list_and_retrieve_active_jobs(self, api_client, job, category, company):
        inactive = Job.objects.create(
            title="Archived Role",
            description="No longer open.",
            company=company,
            category=category,
            location="Lusaka",
            is_active=False,
        )

        list_res = api_client.get("/api/jobs/")
        assert list_res.status_code == status.HTTP_200_OK
        ids = [item["id"] for item in list_res.data]
        assert job.id in ids
        assert inactive.id not in ids

        detail_res = api_client.get(f"/api/jobs/{job.id}/")
        assert detail_res.status_code == status.HTTP_200_OK
        assert detail_res.data["title"] == job.title

    def test_unauthenticated_write_to_jobs_returns_401(self, api_client, job, category, company):
        payload = {
            "title": "Unauthorized Job",
            "description": "Should fail.",
            "company_id": company.id,
            "category_id": category.id,
            "location": "Remote",
            "job_type": Job.FULL_TIME,
        }
        assert api_client.post("/api/jobs/", payload, format="json").status_code == status.HTTP_401_UNAUTHORIZED
        assert api_client.patch(f"/api/jobs/{job.id}/", {"title": "Hacked"}, format="json").status_code == status.HTTP_401_UNAUTHORIZED
        assert api_client.delete(f"/api/jobs/{job.id}/").status_code == status.HTTP_401_UNAUTHORIZED

    def test_applicant_cannot_create_edit_or_delete_job(self, auth_client, job, category, company):
        payload = {
            "title": "Applicant Job",
            "description": "Not allowed.",
            "company_id": company.id,
            "category_id": category.id,
            "location": "Remote",
            "job_type": Job.FULL_TIME,
        }
        create_res = auth_client.post("/api/jobs/", payload, format="json")
        put_res = auth_client.put(f"/api/jobs/{job.id}/", payload, format="json")
        patch_res = auth_client.patch(f"/api/jobs/{job.id}/", {"title": "Edited"}, format="json")
        delete_res = auth_client.delete(f"/api/jobs/{job.id}/")

        assert create_res.status_code == status.HTTP_403_FORBIDDEN
        assert put_res.status_code == status.HTTP_403_FORBIDDEN
        assert patch_res.status_code == status.HTTP_403_FORBIDDEN
        assert delete_res.status_code == status.HTTP_403_FORBIDDEN
        assert Job.objects.filter(id=job.id).exists()

    def test_admin_can_create_update_and_delete_job(self, admin_client, category, company):
        payload = {
            "title": "Platform Engineer",
            "description": "Own CI/CD and PostgreSQL.",
            "company_id": company.id,
            "category_id": category.id,
            "location": "Remote",
            "job_type": Job.CONTRACT,
        }
        create_res = admin_client.post("/api/jobs/", payload, format="json")
        assert create_res.status_code == status.HTTP_201_CREATED
        job_id = create_res.data["id"]

        patch_res = admin_client.patch(
            f"/api/jobs/{job_id}/",
            {"title": "Senior Platform Engineer"},
            format="json",
        )
        assert patch_res.status_code == status.HTTP_200_OK
        assert patch_res.data["title"] == "Senior Platform Engineer"

        delete_res = admin_client.delete(f"/api/jobs/{job_id}/")
        assert delete_res.status_code == status.HTTP_204_NO_CONTENT
        assert not Job.objects.filter(id=job_id).exists()

    def test_applicant_cannot_modify_categories_or_companies(self, auth_client, category, company):
        assert auth_client.post("/api/categories/", {"name": "DevOps", "slug": "devops"}, format="json").status_code == status.HTTP_403_FORBIDDEN
        assert auth_client.delete(f"/api/categories/{category.slug}/").status_code == status.HTTP_403_FORBIDDEN
        assert auth_client.post("/api/companies/", {"name": "Evil Corp"}, format="json").status_code == status.HTTP_403_FORBIDDEN
        assert auth_client.delete(f"/api/companies/{company.id}/").status_code == status.HTTP_403_FORBIDDEN

    def test_invalid_job_payload_returns_400(self, admin_client):
        response = admin_client.post(
            "/api/jobs/",
            {
                "title": "Broken Job",
                "company_id": 99999,
                "category_id": 99999,
                "job_type": "INVALID",
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "description" in response.data
        assert "company_id" in response.data
        assert "category_id" in response.data
        assert "job_type" in response.data

    @pytest.mark.parametrize(
        "url",
        [
            "/api/jobs/99999/",
            "/api/categories/does-not-exist/",
            "/api/companies/99999/",
        ],
    )
    def test_non_existent_resources_return_404(self, api_client, url):
        response = api_client.get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND
