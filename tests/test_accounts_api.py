"""The account API as the browser uses it: hierarchy, reset, deletion, transfer.

The rules themselves are covered in ``test_accounts.py``; these cases check what
the HTTP surface adds -- who gets a 403 rather than a 400, what the session
payload tells the UI, and that a signed-out stranger can register but cannot
promote themselves.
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
                  "server.accounts", "server.papers", "server.courses", "server.bank")


def build_client(temp_dir: str) -> TestClient:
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


def make(client: TestClient, username: str, role: str = "teacher",
         password: str = "physics2026") -> dict:
    response = client.post("/api/users", json={
        "username": username, "display_name": username.title(),
        "role": role, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["user"]


class SessionPayloadTest(unittest.TestCase):
    def test_the_payload_says_who_may_manage(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            owner = sign_in(client, "admin", "admin")
            self.assertEqual(owner["role"], "owner")
            data = client.get("/api/session").json()
            self.assertTrue(data["can_manage"])
            self.assertTrue(data["is_owner"])

            make(client, "msli")
            teacher = build_client(temp_dir)
            sign_in(teacher, "msli", "physics2026")
            data = teacher.get("/api/session").json()
            self.assertFalse(data["can_manage"])
            self.assertFalse(data["is_owner"])

    def test_signing_in_answers_the_same_payload_as_the_session(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            signed_in = client.post("/api/session",
                                    json={"username": "admin", "password": "admin"}).json()
            self.assertTrue(signed_in["can_manage"])
            self.assertTrue(signed_in["is_owner"])
            self.assertIn("Signed in as", signed_in["message"])

            make(client, "msli")
            teacher = build_client(temp_dir)
            data = teacher.post("/api/session",
                                json={"username": "msli",
                                      "password": "physics2026"}).json()
            self.assertFalse(data["can_manage"])
            self.assertFalse(data["is_owner"])


class CreateEditTest(unittest.TestCase):
    def test_administrators_create_teachers_and_only_the_owner_creates_admins(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            admin = make(client, "aki", "admin")
            self.assertEqual(admin["role"], "admin")

            as_admin = build_client(temp_dir)
            sign_in(as_admin, "aki", "physics2026")

            # An administrator may only add teachers, never a peer.
            refused = as_admin.post("/api/users", json={
                "username": "mei", "role": "admin", "password": "physics2026"})
            self.assertEqual(refused.status_code, 403, refused.text)
            self.assertIn("only create teachers", refused.text)

            self.assertEqual(make(as_admin, "msli")["role"], "teacher")
            self.assertEqual(as_admin.get("/api/users").status_code, 200)

    def test_a_teacher_cannot_read_the_account_list(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            make(client, "msli")
            teacher = build_client(temp_dir)
            sign_in(teacher, "msli", "physics2026")
            self.assertEqual(teacher.get("/api/users").status_code, 403)
            self.assertEqual(teacher.get("/api/activity").status_code, 403)

    def test_an_administrator_cannot_touch_a_peer(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            admin = make(client, "aki", "admin")
            peer = make(client, "mei", "admin")

            as_admin = build_client(temp_dir)
            sign_in(as_admin, "aki", "physics2026")
            response = as_admin.patch(f"/api/users/{peer['id']}",
                                      json={"display_name": "X"})
            self.assertEqual(response.status_code, 403, response.text)

            demote = as_admin.patch(f"/api/users/{admin['id']}", json={"role": "teacher"})
            self.assertEqual(demote.status_code, 200, demote.text)
            self.assertEqual(demote.json()["user"]["role"], "teacher")

    def test_a_reset_password_signs_the_target_out(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            teacher = make(client, "msli")

            victim = build_client(temp_dir)
            sign_in(victim, "msli", "physics2026")
            self.assertEqual(victim.get("/api/session").json()["user"]["username"], "msli")

            # A new client in the same database: the owner resets the password.
            owner = build_client(temp_dir)
            sign_in(owner, "admin", "admin")
            response = owner.patch(f"/api/users/{teacher['id']}",
                                   json={"password": "changed123"})
            self.assertEqual(response.status_code, 200, response.text)

            self.assertIsNone(victim.get("/api/session").json()["user"])
            again = build_client(temp_dir)
            sign_in(again, "msli", "changed123")


class DeleteApiTest(unittest.TestCase):
    def test_delete_is_owner_only_and_reversible(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            admin = make(client, "aki", "admin")
            teacher = make(client, "msli")

            as_admin = build_client(temp_dir)
            sign_in(as_admin, "aki", "physics2026")
            self.assertEqual(as_admin.delete(f"/api/users/{teacher['id']}").status_code, 403)

            owner = build_client(temp_dir)
            sign_in(owner, "admin", "admin")
            deleted = owner.delete(f"/api/users/{teacher['id']}")
            self.assertEqual(deleted.status_code, 200, deleted.text)
            self.assertEqual(deleted.json()["user"]["deleted_at"][:4], "2026")
            self.assertEqual([a["username"] for a in deleted.json()["archived"]], ["msli"])

            # The deleted account cannot sign in any more.
            gone = build_client(temp_dir)
            self.assertEqual(
                gone.post("/api/session", json={"username": "msli",
                                                "password": "physics2026"}).status_code, 401)

            restored = owner.post(f"/api/users/{teacher['id']}/restore")
            self.assertEqual(restored.status_code, 200, restored.text)
            back = build_client(temp_dir)
            sign_in(back, "msli", "physics2026")

            # Admin accounts have to be demoted before they can be deleted.
            refused = owner.delete(f"/api/users/{admin['id']}")
            self.assertEqual(refused.status_code, 400, refused.text)

    def test_purge_needs_a_closed_window(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            teacher = make(client, "msli")
            client.delete(f"/api/users/{teacher['id']}")

            early = client.delete(f"/api/users/{teacher['id']}/purge")
            self.assertEqual(early.status_code, 400, early.text)

            client.post(f"/api/users/{teacher['id']}/finalize")
            purged = client.delete(f"/api/users/{teacher['id']}/purge")
            self.assertEqual(purged.status_code, 200, purged.text)
            self.assertEqual(purged.json()["archived"], [])


class OwnerTransferApiTest(unittest.TestCase):
    def test_the_invitation_is_seen_by_the_target_and_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            owner = build_client(temp_dir)
            sign_in(owner, "admin", "admin")
            admin = make(owner, "aki", "admin")

            started = owner.post("/api/owner-transfer", json={"account_id": admin["id"]})
            self.assertEqual(started.status_code, 200, started.text)
            self.assertEqual(started.json()["owner_transfer"]["to_username"], "aki")

            invited = build_client(temp_dir)
            sign_in(invited, "aki", "physics2026")
            session = invited.get("/api/session").json()
            self.assertEqual(session["owner_transfer"]["from_username"], "admin")

            accepted = invited.post("/api/owner-transfer/accept")
            self.assertEqual(accepted.status_code, 200, accepted.text)
            self.assertEqual(accepted.json()["user"]["role"], "owner")

            # The previous owner is now an administrator.
            owner = build_client(temp_dir)
            previous = sign_in(owner, "admin", "admin")
            self.assertEqual(previous["role"], "admin")

    def test_only_the_owner_sends_an_invitation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            admin = make(client, "aki", "admin")
            teacher = make(client, "msli")

            as_admin = build_client(temp_dir)
            sign_in(as_admin, "aki", "physics2026")
            response = as_admin.post("/api/owner-transfer", json={"account_id": teacher["id"]})
            self.assertEqual(response.status_code, 403, response.text)

            as_owner = build_client(temp_dir)
            sign_in(as_owner, "admin", "admin")
            assert owner_transfer_ok(as_owner.post("/api/owner-transfer",
                                                   json={"account_id": admin["id"]}))


def owner_transfer_ok(response) -> bool:
    return response.status_code == 200


class RegistrationAndPasswordTest(unittest.TestCase):
    def test_anybody_can_register_but_only_as_a_teacher(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            # No session: /api/register is public.
            response = client.post("/api/register", json={
                "username": "newcomer", "password": "physics2026",
                "display_name": "New Comer", "role": "owner"})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()["user"]["role"], "teacher")
            self.assertEqual(client.get("/api/session").json()["user"]["username"], "newcomer")

            duplicate = build_client(temp_dir)
            clash = duplicate.post("/api/register", json={
                "username": "newcomer", "password": "physics2026"})
            self.assertEqual(clash.status_code, 400, clash.text)

    def test_a_forgotten_password_is_changed_signed_out_or_by_the_owner(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            make(client, "msli")

            signed_out = build_client(temp_dir)
            wrong = signed_out.post("/api/password", json={
                "username": "msli", "current_password": "nope",
                "new_password": "changed123"})
            self.assertEqual(wrong.status_code, 400, wrong.text)

            changed = signed_out.post("/api/password", json={
                "username": "msli", "current_password": "physics2026",
                "new_password": "changed123"})
            self.assertEqual(changed.status_code, 200, changed.text)
            sign_in(build_client(temp_dir), "msli", "changed123")

    def test_a_deleted_account_cannot_change_its_password(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            client = build_client(temp_dir)
            sign_in(client, "admin", "admin")
            teacher = make(client, "msli")
            client.delete(f"/api/users/{teacher['id']}")

            response = build_client(temp_dir).post("/api/password", json={
                "username": "msli", "current_password": "physics2026",
                "new_password": "changed123"})
            self.assertEqual(response.status_code, 403, response.text)


if __name__ == "__main__":
    unittest.main()
