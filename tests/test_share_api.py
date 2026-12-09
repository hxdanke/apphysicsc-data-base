"""The sharing API as a teacher uses it: a username, not a dropdown.

Two rules are checked here rather than in ``test_papers.py``, because they are
about the HTTP surface:

* ``/api/users`` stays admin-only, so the account list cannot be read by a
  teacher; ``/api/users/lookup`` resolves one exact username so a share chip can
  show who was found, and nothing else;
* publishing with ``recipient_usernames`` gives that account the paper and gives
  nobody else anything.
"""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

SERVER_MODULES = ("server.main", "server.appapi", "server.auth", "server.appdb",
                  "server.papers", "server.courses", "server.bank")


def build_client(temp_dir: str) -> TestClient:
    """A fresh app pointed at a throw-away database."""
    os.environ["QB_APP_DB"] = str(Path(temp_dir) / "app.sqlite")
    os.environ["QB_REQUIRE_LOGIN"] = "1"
    os.environ["QB_ADMIN_USERNAME"] = "admin"
    os.environ["QB_ADMIN_PASSWORD"] = "admin"
    for name in SERVER_MODULES:
        sys.modules.pop(name, None)
    main = importlib.import_module("server.main")
    return TestClient(main.app)


def sign_in(client: TestClient, username: str, password: str) -> dict:
    response = client.post("/api/session", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["user"]


class UsernameShareApiTest(unittest.TestCase):
    def test_lookup_resolves_one_exact_username(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            admin = sign_in(client, "admin", "admin")
            created = client.post("/api/users", json={
                "username": "msli", "display_name": "Ms Li", "role": "teacher",
                "password": "physics2026"})
            self.assertEqual(created.status_code, 200, created.text)
            self.assertEqual(admin["role"], "admin")

            found = client.get("/api/users/lookup", params={"username": "  MSLi "})
            self.assertEqual(found.status_code, 200, found.text)
            self.assertEqual(found.json()["user"]["display_name"], "Ms Li")
            self.assertNotIn("password_hash", found.json()["user"])

            # Exact only: a prefix must not turn the endpoint into a directory.
            self.assertEqual(
                client.get("/api/users/lookup", params={"username": "ms"}).status_code, 404)
            self.assertEqual(
                client.get("/api/users/lookup", params={"username": "nobody"}).status_code, 404)

    def test_the_account_list_stays_admin_only(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            client.post("/api/users", json={
                "username": "msli", "display_name": "Ms Li", "role": "teacher",
                "password": "physics2026"})

            client.post("/api/logout")
            sign_in(client, "msli", "physics2026")
            self.assertEqual(client.get("/api/users").status_code, 403)

    def test_publishing_by_username_reaches_exactly_that_account(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            author = build_client(temp_dir)
            sign_in(author, "admin", "admin")
            for name, display in (("msli", "Ms Li"), ("mswang", "Ms Wang")):
                created = author.post("/api/users", json={
                    "username": name, "display_name": display,
                    "role": "teacher", "password": "physics2026"})
                self.assertEqual(created.status_code, 200, created.text)

            saved = author.post("/api/paper-drafts", json={
                "name": "Unit 3 set", "question_ids": ["Q1", "Q2"],
                "settings": {}, "metadata": {"title": "Unit 3 set"}})
            self.assertEqual(saved.status_code, 200, saved.text)
            draft_id = saved.json()["draft"]["id"]

            published = author.post("/api/paper-publications", json={
                "draft_id": draft_id, "title": "Unit 3 set",
                "recipient_usernames": ["msli"]})
            self.assertEqual(published.status_code, 200, published.text)
            publication = published.json()["publication"]
            self.assertEqual([p["username"] for p in publication["recipient_names"]], ["msli"])

            reader = build_client(temp_dir)
            sign_in(reader, "msli", "physics2026")
            shared = reader.get("/api/paper-sharing").json()["publications"]
            self.assertEqual([p["title"] for p in shared], ["Unit 3 set"])
            # A recipient sees the paper, not the rest of the audience.
            self.assertEqual(shared[0]["recipient_names"], [])

            outsider = build_client(temp_dir)
            sign_in(outsider, "mswang", "physics2026")
            self.assertEqual(outsider.get("/api/paper-sharing").json()["publications"], [])

    def test_an_unknown_username_is_an_error_not_a_short_list(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            draft_id = client.post("/api/paper-drafts", json={
                "name": "Unit 4 set", "question_ids": ["Q1"], "settings": {},
                "metadata": {}}).json()["draft"]["id"]

            response = client.post("/api/paper-publications", json={
                "draft_id": draft_id, "title": "Unit 4 set",
                "recipient_usernames": ["msli"]})
            self.assertEqual(response.status_code, 400, response.text)
            self.assertIn("No account with the username 'msli'",
                          response.json().get("error") or response.json().get("detail", ""))


if __name__ == "__main__":
    unittest.main()
