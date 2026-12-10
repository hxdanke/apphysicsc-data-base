"""The account hierarchy: who may create, edit, delete or promote whom.

This module is the policy half of account management; ``server.appdb`` is the
storage half.  Splitting them keeps the rules in one readable place and lets the
tests drive the hierarchy directly, without HTTP.

The model is the reference application's:

* there are three levels -- **owner**, **admin**, **teacher**;
* exactly one owner exists.  The owner role is never assigned directly, it is
  *transferred*: the owner invites an administrator, who has to accept, and only
  then do the two swap;
* an administrator may create and edit teachers, may edit themselves, and may
  demote themselves, but may not touch another administrator or the owner;
* only the owner may delete an account, and only a teacher's: an administrator
  has to be demoted to teacher first, and the owner's own account is never
  deletable;
* a deletion is reversible for three days, after which an owner may purge it.

Every refusal is an ``AccountError`` carrying the status the API should answer
with, so the same sentence reaches the browser from every caller.
"""

from __future__ import annotations

from typing import Any

from server import appdb  # noqa: E402

ROLE_OWNER = "owner"
ROLE_ADMIN = "admin"
ROLE_TEACHER = "teacher"


class AccountError(ValueError):
    """A rule was broken.  ``status`` is the HTTP answer, 400 by default."""

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def _require_manager(actor: dict[str, Any] | None) -> dict[str, Any]:
    if not appdb.is_manager(actor):
        raise AccountError("Administrator access required", 403)
    return actor or {}


def _require_owner(actor: dict[str, Any] | None) -> dict[str, Any]:
    if not appdb.is_owner(actor):
        raise AccountError("Only the owner can do that", 403)
    return actor or {}


def _target(db_path, target: Any) -> dict[str, Any]:
    """Resolve a target account, refusing one that has been deleted."""
    account = (target if isinstance(target, dict) else appdb.get_user(db_path, int(target)))
    if not account:
        raise AccountError("Account not found", 404)
    if account.get("deleted_at"):
        raise AccountError("That account has been deleted")
    return account


def _may_edit(actor: dict[str, Any], account: dict[str, Any]) -> None:
    """An administrator stops at their peers; the owner does not."""
    if appdb.is_owner(actor) or account["id"] == actor["id"]:
        return
    if account["role"] in appdb.MANAGER_ROLES:
        raise AccountError("Administrators cannot manage another administrator", 403)


def create_account(db_path, actor: dict[str, Any] | None, *, username: str,
                   display_name: str = "", role: str = ROLE_TEACHER,
                   password: str = "", active: bool = True) -> dict[str, Any]:
    """Create an account, within what the actor is allowed to hand out."""
    actor = _require_manager(actor)
    try:
        requested = appdb.normalize_role(role)
    except ValueError as exc:
        raise AccountError(str(exc)) from exc
    if requested == ROLE_OWNER:
        raise AccountError(
            "The owner role can only be transferred to an existing administrator")
    if not appdb.is_owner(actor) and requested != ROLE_TEACHER:
        raise AccountError("Administrators can only create teachers", 403)
    try:
        return appdb.create_user(
            db_path, username=username, display_name=display_name,
            role=requested, password=password, active=active)
    except ValueError as exc:
        raise AccountError(str(exc)) from exc


def update_account(db_path, actor: dict[str, Any] | None, target: Any, *,
                   username: str | None = None, display_name: str | None = None,
                   role: str | None = None, password: str | None = None,
                   current_password: str | None = None,
                   active: bool | None = None) -> dict[str, Any]:
    """Apply an edit, enforcing the hierarchy.

    A password set here is an administrator's reset: the old password is not
    asked for, because the point is that its owner has lost it.  Changing your
    *own* password through this route still requires the current one.
    """
    actor = _require_manager(actor)
    account = _target(db_path, target)
    _may_edit(actor, account)

    if password and account["id"] == actor["id"]:
        if not appdb.check_password(db_path, account["id"], current_password or ""):
            raise AccountError("Current password is incorrect")

    requested: str | None = None
    if role is not None and role:
        try:
            requested = appdb.normalize_role(role)
        except ValueError as exc:
            raise AccountError(str(exc)) from exc
        current = account["role"]
        if requested == current:
            requested = None
        elif requested == ROLE_OWNER:
            # Not a role change: an invitation to take over, which the target
            # must accept.  Nothing is written to the account yet.
            if current != ROLE_OWNER:
                _start_transfer(db_path, actor, account)
            requested = None
        elif current == ROLE_OWNER:
            raise AccountError("Transfer the owner role instead of demoting it")
        elif (not appdb.is_owner(actor) and current == ROLE_TEACHER
              and requested == ROLE_ADMIN):
            raise AccountError("Only the owner can promote a teacher to administrator", 403)

    try:
        return appdb.update_user(
            db_path, account["id"], username=username or None,
            display_name=display_name, role=requested, password=password or None,
            active=active)
    except ValueError as exc:
        raise AccountError(str(exc)) from exc


def _start_transfer(db_path, actor: dict[str, Any], account: dict[str, Any]) -> None:
    """Owner invites an administrator; only the owner may send the invitation."""
    if not appdb.is_owner(actor):
        raise AccountError("Only the owner can transfer the owner role", 403)
    if account["id"] == actor["id"]:
        raise AccountError("Choose another administrator")
    if account["role"] != ROLE_ADMIN:
        raise AccountError(
            "The owner role can only be transferred to an administrator")
    try:
        appdb.start_owner_transfer(
            db_path, from_user_id=int(actor["id"]), to_user_id=int(account["id"]))
    except ValueError as exc:
        raise AccountError(str(exc)) from exc


def start_transfer(db_path, actor: dict[str, Any] | None,
                   target: Any) -> dict[str, Any]:
    actor = _require_manager(actor)
    account = _target(db_path, target)
    _start_transfer(db_path, actor, account)
    return appdb.pending_owner_transfer(db_path) or {}


def cancel_transfer(db_path, actor: dict[str, Any] | None) -> None:
    _require_owner(actor)
    appdb.clear_owner_transfer(db_path)


def accept_transfer(db_path, actor: dict[str, Any] | None) -> dict[str, Any]:
    """The invited administrator takes over; the previous owner steps down."""
    if not actor:
        raise AccountError("Sign in with the invited account first", 403)
    transfer = appdb.pending_owner_transfer(db_path)
    if not transfer:
        raise AccountError("No pending owner transfer", 404)
    if int(transfer["to_user_id"]) != int(actor["id"]):
        raise AccountError("That transfer was not sent to you", 403)
    if actor.get("role") != ROLE_ADMIN:
        appdb.clear_owner_transfer(db_path)
        raise AccountError(
            "Only an administrator can accept the owner role", 409)
    try:
        return appdb.swap_owner(db_path, to_user_id=int(actor["id"]))
    except ValueError as exc:
        raise AccountError(str(exc), 409) from exc


def reject_transfer(db_path, actor: dict[str, Any] | None) -> None:
    if not actor:
        raise AccountError("Sign in with the invited account first", 403)
    transfer = appdb.pending_owner_transfer(db_path)
    if not transfer:
        raise AccountError("No pending owner transfer", 404)
    if int(transfer["to_user_id"]) != int(actor["id"]):
        raise AccountError("That transfer was not sent to you", 403)
    appdb.clear_owner_transfer(db_path)


def delete_account(db_path, actor: dict[str, Any] | None, target: Any) -> dict[str, Any]:
    """Owner-only, teacher-only soft delete with a three-day undo window."""
    actor = _require_owner(actor)
    account = _target(db_path, target)
    if account["id"] == actor["id"]:
        raise AccountError("You cannot delete your own account")
    if account["role"] == ROLE_OWNER:
        raise AccountError("The owner account cannot be deleted", 403)
    if account["role"] == ROLE_ADMIN:
        raise AccountError("Demote the administrator to teacher before deleting")
    if account["role"] != ROLE_TEACHER:
        raise AccountError("Only teacher accounts can be deleted")
    try:
        return appdb.soft_delete_user(
            db_path, account["id"], deleted_by=int(actor["id"]))
    except ValueError as exc:
        raise AccountError(str(exc)) from exc


def restore_account(db_path, actor: dict[str, Any] | None, target: Any) -> dict[str, Any]:
    _require_owner(actor)
    account = _target_deleted(db_path, target)
    try:
        return appdb.restore_user(db_path, account["id"])
    except ValueError as exc:
        raise AccountError(str(exc)) from exc


def finalize_account(db_path, actor: dict[str, Any] | None, target: Any) -> dict[str, Any]:
    _require_owner(actor)
    account = _target_deleted(db_path, target)
    try:
        return appdb.finalize_user_deletion(db_path, account["id"])
    except ValueError as exc:
        raise AccountError(str(exc)) from exc


def purge_account(db_path, actor: dict[str, Any] | None, target: Any) -> None:
    _require_owner(actor)
    account = _target_deleted(db_path, target)
    if account["id"] == actor["id"]:
        raise AccountError("You cannot delete your own account")
    try:
        appdb.purge_user(db_path, account["id"])
    except ValueError as exc:
        raise AccountError(str(exc)) from exc


def _target_deleted(db_path, target: Any) -> dict[str, Any]:
    account = (target if isinstance(target, dict) else appdb.get_user(db_path, int(target)))
    if not account:
        raise AccountError("Account not found", 404)
    if not account.get("deleted_at"):
        raise AccountError("That account is not deleted")
    return account


def register_account(db_path, *, username: str, password: str,
                     display_name: str = "") -> dict[str, Any]:
    """Public self-service sign-up: always the lowest role, always active."""
    try:
        return appdb.create_user(
            db_path, username=username, display_name=display_name,
            role=ROLE_TEACHER, password=password, active=True)
    except ValueError as exc:
        raise AccountError(str(exc)) from exc
