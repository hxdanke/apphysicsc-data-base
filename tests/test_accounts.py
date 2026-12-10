"""The account hierarchy, at the level a rule lives: owner > admin > teacher.

Nothing here goes through HTTP.  Each case builds a fresh database, signs the
owner in, and then asks the policy module to do something it should either allow
or refuse -- which is the only way to check a rule like "an administrator may not
delete an account" without also testing the router.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from server import accounts, appdb, papers  # noqa: E402


def new_db(temp_dir: str) -> Path:
    return Path(temp_dir) / "app.sqlite"


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._env = {k: os.environ.get(k) for k in
                     ("QB_ADMIN_USERNAME", "QB_ADMIN_PASSWORD")}
        os.environ["QB_ADMIN_USERNAME"] = "admin"
        os.environ["QB_ADMIN_PASSWORD"] = "admin"
        self._tmp = tempfile.TemporaryDirectory()
        self.db = new_db(self._tmp.name)
        appdb.init_db(self.db)
        self.owner = appdb.authenticate_user(
            self.db, username="admin", password="admin")

    def tearDown(self) -> None:
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self._tmp.cleanup()

    def make(self, username: str, role: str = "teacher",
             password: str = "physics2026") -> dict:
        return accounts.create_account(
            self.db, self.owner, username=username, display_name=username.title(),
            role=role, password=password)

    def sign_in(self, username: str, password: str = "physics2026") -> dict:
        return appdb.authenticate_user(self.db, username=username, password=password)


class CreateTest(Base):
    def test_the_founder_is_the_only_owner(self) -> None:
        self.assertEqual(self.owner["role"], "owner")
        self.assertEqual(
            [u["username"] for u in appdb.list_users(self.db) if u["role"] == "owner"],
            ["admin"])

    def test_the_owner_may_create_an_administrator(self) -> None:
        created = self.make("aki", "admin")
        self.assertEqual(created["role"], "admin")
        # A manager belongs to no organisation; a teacher belongs to the school.
        self.assertIsNone(created["organization_id"])

    def test_an_administrator_may_only_create_teachers(self) -> None:
        admin = self.make("aki", "admin")
        self.assertEqual(self.make("msli", "teacher")["role"], "teacher")
        with self.assertRaisesRegex(accounts.AccountError, "only create teachers"):
            accounts.create_account(self.db, admin, username="mswang",
                                    role="admin", password="physics2026")

    def test_a_teacher_may_not_create_anybody(self) -> None:
        teacher = self.make("msli")
        with self.assertRaisesRegex(accounts.AccountError, "Administrator access"):
            accounts.create_account(self.db, teacher, username="x",
                                    role="teacher", password="physics2026")

    def test_the_owner_role_is_never_assigned(self) -> None:
        with self.assertRaisesRegex(accounts.AccountError, "transferred"):
            self.make("wannabe", "owner")


class HierarchyTest(Base):
    def test_an_administrator_cannot_edit_another_administrator(self) -> None:
        admin = self.make("aki", "admin")
        other = self.make("mei", "admin")
        with self.assertRaises(accounts.AccountError) as caught:
            accounts.update_account(self.db, admin, other, display_name="X")
        self.assertEqual(caught.exception.status, 403)

    def test_an_administrator_cannot_edit_the_owner(self) -> None:
        admin = self.make("aki", "admin")
        with self.assertRaises(accounts.AccountError) as caught:
            accounts.update_account(self.db, admin, self.owner, display_name="X")
        self.assertEqual(caught.exception.status, 403)

    def test_an_administrator_may_edit_a_teacher(self) -> None:
        admin = self.make("aki", "admin")
        teacher = self.make("msli")
        saved = accounts.update_account(self.db, admin, teacher, display_name="Ms Li")
        self.assertEqual(saved["display_name"], "Ms Li")

    def test_only_the_owner_promotes_a_teacher(self) -> None:
        admin = self.make("aki", "admin")
        teacher = self.make("msli")
        with self.assertRaisesRegex(accounts.AccountError, "Only the owner"):
            accounts.update_account(self.db, admin, teacher, role="admin")
        promoted = accounts.update_account(self.db, self.owner, teacher, role="admin")
        self.assertEqual(promoted["role"], "admin")

    def test_an_administrator_may_demote_themselves(self) -> None:
        admin = self.make("aki", "admin")
        saved = accounts.update_account(self.db, admin, admin, role="teacher")
        self.assertEqual(saved["role"], "teacher")

    def test_the_owner_is_not_demoted_by_an_edit(self) -> None:
        with self.assertRaisesRegex(accounts.AccountError, "Transfer the owner role"):
            accounts.update_account(self.db, self.owner, self.owner, role="teacher")


class PasswordTest(Base):
    def test_an_administrator_resets_a_password_without_the_old_one(self) -> None:
        admin = self.make("aki", "admin")
        teacher = self.make("msli")
        old_token = appdb.create_session(self.db, user_id=teacher["id"])

        accounts.update_account(self.db, admin, teacher, password="changed123")

        self.assertIsNone(appdb.user_for_session_token(self.db, old_token))
        self.assertIsNotNone(self.sign_in("msli", "changed123"))

    def test_changing_your_own_password_through_the_admin_route_proves_it(self) -> None:
        admin = self.make("aki", "admin")
        with self.assertRaisesRegex(accounts.AccountError, "Current password"):
            accounts.update_account(self.db, admin, admin, password="changed123")
        saved = accounts.update_account(
            self.db, admin, admin, password="changed123",
            current_password="physics2026")
        self.assertEqual(saved["role"], "admin")
        self.assertIsNotNone(self.sign_in("aki", "changed123"))


class DeleteTest(Base):
    def test_only_the_owner_deletes(self) -> None:
        admin = self.make("aki", "admin")
        teacher = self.make("msli")
        with self.assertRaises(accounts.AccountError) as caught:
            accounts.delete_account(self.db, admin, teacher)
        self.assertEqual(caught.exception.status, 403)

    def test_an_administrator_must_be_demoted_before_deletion(self) -> None:
        admin = self.make("aki", "admin")
        with self.assertRaisesRegex(accounts.AccountError, "Demote the administrator"):
            accounts.delete_account(self.db, self.owner, admin)

    def test_the_owner_cannot_be_deleted(self) -> None:
        with self.assertRaisesRegex(accounts.AccountError, "cannot delete your own"):
            accounts.delete_account(self.db, self.owner, self.owner)

    def test_a_deleted_teacher_cannot_sign_in_and_keeps_their_papers(self) -> None:
        teacher = self.make("msli")
        token = appdb.create_session(self.db, user_id=teacher["id"])
        papers.init_papers(self.db)
        draft = papers.save_paper_draft(
            self.db, user_id=teacher["id"], name="Unit 1", question_ids=["Q1"])

        accounts.delete_account(self.db, self.owner, teacher)

        self.assertIsNone(appdb.user_for_session_token(self.db, token))
        self.assertIsNone(self.sign_in("msli"))
        self.assertEqual([u["username"] for u in appdb.list_users(self.db)], ["admin"])
        archived = appdb.list_deleted_users(self.db)
        self.assertEqual([entry["username"] for entry in archived], ["msli"])
        self.assertTrue(archived[0]["can_restore"])
        # The saved paper survives the deletion: it is only removed on purge.
        drafts = papers.list_paper_drafts(self.db, user_id=teacher["id"])
        self.assertEqual([d["name"] for d in drafts], ["Unit 1"])

    def test_a_deletion_can_be_undone_within_the_window(self) -> None:
        teacher = self.make("msli")
        accounts.delete_account(self.db, self.owner, teacher)
        restored = accounts.restore_account(self.db, self.owner, teacher["id"])
        self.assertIsNone(restored["deleted_at"])
        self.assertIsNotNone(self.sign_in("msli"))

    def test_purging_is_refused_until_the_window_closes(self) -> None:
        teacher = self.make("msli")
        accounts.delete_account(self.db, self.owner, teacher)
        with self.assertRaisesRegex(accounts.AccountError, "undo window"):
            accounts.purge_account(self.db, self.owner, teacher["id"])

    def test_finalize_closes_the_window_and_then_purge_removes_everything(self) -> None:
        teacher = self.make("msli")
        accounts.delete_account(self.db, self.owner, teacher)
        accounts.finalize_account(self.db, self.owner, teacher["id"])
        archived = appdb.list_deleted_users(self.db)[0]
        self.assertFalse(archived["can_restore"])
        with self.assertRaisesRegex(accounts.AccountError, "undo window"):
            accounts.restore_account(self.db, self.owner, teacher["id"])

        accounts.purge_account(self.db, self.owner, teacher["id"])
        self.assertEqual(appdb.get_user(self.db, teacher["id"]), None)
        self.assertEqual(appdb.list_deleted_users(self.db), [])

    def test_only_the_owner_restores_or_purges(self) -> None:
        admin = self.make("aki", "admin")
        teacher = self.make("msli")
        accounts.delete_account(self.db, self.owner, teacher)
        for call in (accounts.restore_account, accounts.finalize_account,
                     accounts.purge_account):
            with self.subTest(call=call.__name__):
                with self.assertRaises(accounts.AccountError):
                    call(self.db, admin, teacher["id"])

    def test_purging_removes_the_papers_the_account_shared(self) -> None:
        teacher = self.make("msli")
        papers.init_papers(self.db)
        draft = papers.save_paper_draft(
            self.db, user_id=teacher["id"], name="Unit 1", question_ids=["Q1"])
        publication = papers.publish_paper_draft(
            self.db, actor_user_id=teacher["id"], draft_id=draft["id"],
            title="Unit 1", recipient_ids=[self.owner["id"]])

        accounts.delete_account(self.db, self.owner, teacher)
        accounts.finalize_account(self.db, self.owner, teacher["id"])
        accounts.purge_account(self.db, self.owner, teacher["id"])

        self.assertEqual(
            papers.paper_sharing_payload(
                self.db, user_id=self.owner["id"])["publications"], [])
        self.assertEqual(publication["title"], "Unit 1")


class OwnerTransferTest(Base):
    def test_the_owner_invites_an_administrator_and_they_accept(self) -> None:
        admin = self.make("aki", "admin")
        transfer = accounts.start_transfer(self.db, self.owner, admin)
        self.assertEqual(transfer["to_user_id"], admin["id"])

        accepted = accounts.accept_transfer(self.db, self.sign_in("aki"))
        self.assertEqual(accepted["role"], "owner")
        self.assertEqual(appdb.get_user(self.db, self.owner["id"])["role"], "admin")

    def test_a_teacher_cannot_be_invited(self) -> None:
        teacher = self.make("msli")
        with self.assertRaisesRegex(accounts.AccountError, "administrator"):
            accounts.start_transfer(self.db, self.owner, teacher)

    def test_only_the_invited_account_can_accept(self) -> None:
        admin = self.make("aki", "admin")
        other = self.make("mei", "admin")
        accounts.start_transfer(self.db, self.owner, admin)
        with self.assertRaises(accounts.AccountError):
            accounts.accept_transfer(self.db, other)

    def test_the_invitation_can_be_cancelled_or_declined(self) -> None:
        admin = self.make("aki", "admin")
        accounts.start_transfer(self.db, self.owner, admin)
        accounts.cancel_transfer(self.db, self.owner)
        self.assertIsNone(appdb.pending_owner_transfer(self.db))

        accounts.start_transfer(self.db, self.owner, admin)
        accounts.reject_transfer(self.db, self.sign_in("aki"))
        self.assertIsNone(appdb.pending_owner_transfer(self.db))
        self.assertEqual(appdb.get_user(self.db, admin["id"])["role"], "admin")

    def test_a_second_invitation_replaces_the_first(self) -> None:
        first = self.make("aki", "admin")
        second = self.make("mei", "admin")
        accounts.start_transfer(self.db, self.owner, first)
        accounts.start_transfer(self.db, self.owner, second)
        transfer = appdb.pending_owner_transfer(self.db)
        self.assertEqual(transfer["to_user_id"], second["id"])


class RegistrationTest(Base):
    def test_self_signup_is_always_a_teacher(self) -> None:
        created = accounts.register_account(
            self.db, username="student1", password="physics2026")
        self.assertEqual(created["role"], "teacher")
        self.assertTrue(created["active"])

    def test_a_duplicate_username_is_refused(self) -> None:
        accounts.register_account(self.db, username="student1", password="physics2026")
        with self.assertRaisesRegex(accounts.AccountError, "already exists"):
            accounts.register_account(
                self.db, username="Student1", password="physics2026")


class MigrationTest(unittest.TestCase):
    """An install created before the owner role existed must still start."""

    def test_a_legacy_student_becomes_a_teacher_and_the_oldest_admin_owner(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            db = new_db(temp_dir)
            import sqlite3
            conn = sqlite3.connect(str(db))
            conn.executescript(
                """
                CREATE TABLE users (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT NOT NULL UNIQUE,
                  display_name TEXT NOT NULL,
                  role TEXT NOT NULL DEFAULT 'teacher'
                    CHECK(role IN ('admin', 'teacher', 'student')),
                  organization_id INTEGER,
                  password_hash TEXT NOT NULL,
                  active INTEGER NOT NULL DEFAULT 1,
                  created_at TEXT NOT NULL,
                  updated_at TEXT NOT NULL,
                  last_login_at TEXT
                );
                INSERT INTO users (username, display_name, role, password_hash, active,
                                   created_at, updated_at)
                VALUES ('admin', 'Admin', 'admin', 'x', 1, '2026-01-01 00:00:00',
                        '2026-01-01 00:00:00'),
                       ('aki', 'Aki', 'admin', 'x', 1, '2026-02-01 00:00:00',
                        '2026-02-01 00:00:00'),
                       ('pupil', 'Pupil', 'student', 'x', 1, '2026-03-01 00:00:00',
                        '2026-03-01 00:00:00');
                """
            )
            conn.commit()
            conn.close()

            appdb.init_db(db)

            roles = {u["username"]: u["role"] for u in appdb.list_users(db)}
            self.assertEqual(roles["admin"], "owner")
            self.assertEqual(roles["aki"], "admin")
            self.assertEqual(roles["pupil"], "teacher")


if __name__ == "__main__":
    unittest.main()
