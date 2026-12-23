from unittest.mock import patch

from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from .models import Company, KBEntry, QueryLog


class TeamBoardTests(APITestCase):
    body = {
        "username": "acmecorp",
        "password": "securepass123",
        "company_name": "Acme Corp",
        "email": "dev@acmecorp.com",
    }

    def setUp(self):
        KBEntry.objects.create(
            question="What is select_related?", answer="A SQL JOIN.", category="database"
        )
        KBEntry.objects.create(
            question="Joins?", answer="Use SELECT_RELATED.", category="database"
        )

    def register(self, **extra):
        return self.client.post("/api/auth/register/", {**self.body, **extra}, format="json")

    def authorize(self):
        token = self.register().data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def query(self, search):
        return self.client.post("/api/kb/query/", {"search": search}, format="json")

    def test_register_creates_company_and_ignores_role_and_api_key(self):
        response = self.register(role="admin", api_key="chosen-by-client")
        self.assertEqual(response.status_code, 201)
        company = Company.objects.get(user__username="acmecorp")
        self.assertEqual(company.company_name, "Acme Corp")
        self.assertEqual(company.role, Company.Role.CLIENT)
        self.assertEqual(response.data["api_key"], company.api_key)
        self.assertNotEqual(company.api_key, "chosen-by-client")
        self.assertTrue(response.data["access"])

    def test_register_duplicate_username(self):
        self.register()
        self.assertEqual(self.register().status_code, 400)
        self.assertEqual(User.objects.count(), 1)

    def test_login(self):
        key = self.register().data["api_key"]
        good = {"username": "acmecorp", "password": "securepass123"}
        response = self.client.post("/api/auth/login/", good, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["api_key"], key)
        self.assertEqual(response.data["company_name"], "Acme Corp")
        bad = {**good, "password": "wrong"}
        response = self.client.post("/api/auth/login/", bad, format="json")
        self.assertEqual(response.status_code, 401)

    def test_query_matches_both_fields_and_logs(self):
        self.authorize()
        response = self.query("select_related")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        self.assertIsInstance(response.data["results"][0]["id"], str)
        self.assertEqual(QueryLog.objects.get().results_count, 2)

    def test_query_with_no_match_is_logged(self):
        self.authorize()
        response = self.query("zzz-nothing")
        self.assertEqual((response.status_code, response.data["count"]), (200, 0))
        self.assertEqual(response.data["results"], [])
        self.assertEqual(QueryLog.objects.get().results_count, 0)

    def test_query_rejects_bad_input_without_logging(self):
        self.authorize()
        for body in ({}, {"search": ""}, {"search": "   "}, {"search": "x" * 256}):
            response = self.client.post("/api/kb/query/", body, format="json")
            self.assertEqual(response.status_code, 400, body)
        self.assertFalse(QueryLog.objects.exists())

    def test_query_requires_token(self):
        self.assertEqual(self.query("select").status_code, 401)

    def test_failed_log_write_fails_the_request(self):
        self.authorize()
        with patch.object(QueryLog.objects, "create", side_effect=RuntimeError("db down")):
            with self.assertRaises(RuntimeError):
                self.query("select")
        self.assertFalse(QueryLog.objects.exists())

    def test_usage_summary_permissions_and_totals(self):
        url = "/api/admin/usage-summary/"
        self.assertEqual(self.client.get(url).status_code, 401)
        self.authorize()
        for term in ["jwt", "jwt", "signals"]:
            self.query(term)
        self.assertEqual(self.client.get(url).status_code, 403)
        User.objects.update(is_staff=True, is_superuser=True)
        self.assertEqual(self.client.get(url).status_code, 403)
        Company.objects.update(role=Company.Role.ADMIN)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_queries"], 3)
        self.assertEqual(response.data["active_companies"], 1)
        self.assertEqual(response.data["top_search_terms"][0], {"search_term": "jwt", "count": 2})
