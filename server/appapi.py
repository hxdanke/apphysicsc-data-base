"""Account, saved-paper and sharing endpoints.

Everything here mirrors the reference application's contract:

* ``/api/session`` is the only route that works without a cookie;
* drafts and publications are always filtered to the caller, and a cross-owner
  write is reported as "not found" rather than "forbidden", so the API never
  confirms that somebody else's paper exists;
* optimistic concurrency uses a ``version`` field and answers ``409`` with
  ``{"code": ...}`` so the UI can offer a reload instead of losing work.
"""

from __future__ import annotations

import time
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from server import accounts, appdb, auth, courses, papers  # noqa: E402

router = APIRouter()

CONFLICT_CODES = {
    papers.DraftConflictError: "draft_conflict",
    papers.PaperSharingConflictError: "sharing_conflict",
}


def _db() -> str:
    return str(auth.app_db_path())


def _fail(exc: Exception) -> HTTPException:
    """Map domain errors onto status codes the UI can act on."""
    if isinstance(exc, (papers.DraftConflictError, papers.PaperSharingConflictError)):
        return HTTPException(409, {"error": str(exc),
                                   "code": CONFLICT_CODES[type(exc)]})
    if isinstance(exc, accounts.AccountError):
        return HTTPException(exc.status, str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(400, str(exc))
    raise exc


def _record(request: Request, user: dict[str, Any], action: str, **kwargs) -> None:
    appdb.record_activity(_db(), user=user, action=action, **kwargs)


# --------------------------------------------------------------------------------------
# session
# --------------------------------------------------------------------------------------

class LoginBody(BaseModel):
    username: str
    password: str


class PasswordBody(BaseModel):
    current_password: str
    new_password: str


@router.get("/api/session")
def get_session(request: Request):
    """Who am I?  Returns ``{"user": null}`` when nobody is signed in.

    ``can_manage`` decides whether the Users tab exists, and ``owner_transfer``
    is only filled for the account an invitation was sent to.
    """
    db = _db()
    user = auth.user_for_request(request)
    if user is not None and appdb.mark_session_resumed(db, auth.cookie_value(request)):
        _record(request, user, "session.resumed", entity_type="user",
                entity_id=user["id"], summary="Browser session resumed")
    return _session_payload_for(db, user)


@router.post("/api/session")
def login(request: Request, body: LoginBody):
    db = _db()
    username = (body.username or "").strip().lower()
    host = request.client.host if request.client else "unknown"
    attempt_key = f"{host}:{username}"
    if auth.LOGIN_ATTEMPT_LIMITER.blocked(attempt_key) or \
            auth.LOGIN_IP_LIMITER.blocked(host):
        return auth.json_response(
            {"error": "Too many sign-in attempts. Try again later."}, status=429,
            headers=[("Retry-After", "900")])

    user = appdb.authenticate_user(db, username=username, password=body.password)
    if user is None:
        auth.LOGIN_ATTEMPT_LIMITER.record_failure(attempt_key)
        auth.LOGIN_IP_LIMITER.record_failure(host)
        return auth.json_response({"error": "Invalid username or password"}, status=401)

    auth.LOGIN_ATTEMPT_LIMITER.clear(attempt_key)
    token = appdb.create_session(db, user_id=user["id"])
    _record(request, user, "login", entity_type="user", entity_id=user["id"],
            summary="Logged in")
    # The same shape as GET /api/session: the page can act on the role straight
    # away instead of waiting for the next refresh.
    payload = _session_payload_for(db, user)
    payload["message"] = f"Signed in as {user['display_name']}"
    return auth.json_response(
        payload, headers=[auth.session_cookie_header(token)])


@router.post("/api/logout")
def logout(request: Request):
    db = _db()
    user = auth.user_for_request(request)
    appdb.delete_session(db, auth.cookie_value(request))
    if user is not None:
        _record(request, user, "logout", entity_type="user",
                entity_id=user["id"], summary="Logged out")
    return auth.json_response(
        {"message": "Signed out", "user": None},
        headers=[auth.clear_session_cookie_header()])


@router.post("/api/profile/password")
def change_password(request: Request, body: PasswordBody,
                    user: dict = Depends(auth.current_user)):
    try:
        saved = appdb.change_user_password(
            _db(), user_id=int(user["id"]),
            current_password=body.current_password,
            new_password=body.new_password,
            preserve_session_token=auth.cookie_value(request))
    except Exception as exc:  # noqa: BLE001 - mapped below
        raise _fail(exc)
    _record(request, saved, "password.change", entity_type="user",
            entity_id=saved["id"], summary="Changed own password")
    return {"message": "Password changed successfully", "user": saved}


# --------------------------------------------------------------------------------------
# sign-up and signed-out password change
# --------------------------------------------------------------------------------------

class RegisterBody(BaseModel):
    username: str
    password: str
    display_name: str = ""


class PublicPasswordBody(BaseModel):
    username: str
    current_password: str
    new_password: str


@router.post("/api/register")
def register(request: Request, body: RegisterBody):
    """Public self-service sign-up: anyone may join as a teacher.

    The role is decided here, never by the request, so a registration can never
    create an administrator.  Like the reference application, a successful
    sign-up signs the new account in immediately.
    """
    db = _db()
    try:
        created = accounts.register_account(
            db, username=body.username, password=body.password,
            display_name=body.display_name)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    token = appdb.create_session(db, user_id=created["id"])
    _record(request, created, "register", entity_type="user",
            entity_id=created["id"], summary="Created an account")
    return auth.json_response(
        {"message": f"Welcome, {created['display_name']}", "user": created},
        headers=[auth.session_cookie_header(token)])


@router.post("/api/password")
def change_password_signed_out(request: Request, body: PublicPasswordBody):
    """Change a password while signed out by proving the old one.

    There is no e-mail in this install, so "forgot my password" is an
    administrator reset; this route is for the person who still remembers the
    old password and would rather not wait for one.
    """
    db = _db()
    found = appdb.find_user_by_username(db, body.username)
    if not found:
        time.sleep(0.4)  # do not answer "does this account exist" quickly
        raise HTTPException(404, "Account not found")
    if found.get("deleted_at"):
        raise HTTPException(403, "That account has been deleted")
    try:
        saved = appdb.change_user_password(
            db, user_id=int(found["id"]), current_password=body.current_password,
            new_password=body.new_password)
    except Exception as exc:  # noqa: BLE001
        if str(exc) == "Current password is incorrect":
            time.sleep(0.4)
        raise _fail(exc)
    _record(request, saved, "password.change", entity_type="user",
            entity_id=saved["id"], summary="Changed own password")
    return {"message": "Password changed successfully", "user": saved}


# --------------------------------------------------------------------------------------
# account administration: owner -> admin -> teacher
# --------------------------------------------------------------------------------------

class UserCreateBody(BaseModel):
    username: str
    display_name: str = ""
    role: str = "teacher"
    password: str = ""
    active: bool = True


class UserUpdateBody(BaseModel):
    username: Optional[str] = None
    display_name: Optional[str] = None
    role: Optional[str] = None
    # an administrator's reset: the old password is not asked for, because the
    # point is that its owner no longer has it
    password: Optional[str] = None
    current_password: Optional[str] = None
    active: Optional[bool] = None


class TransferBody(BaseModel):
    account_id: int


def _account_state(db: str, viewer: dict) -> dict[str, Any]:
    """The account-management payload: live accounts, archive, invitation."""
    transfer = appdb.pending_owner_transfer(db)
    return {
        "users": appdb.list_users(db),
        "archived": appdb.list_deleted_users(db),
        "owner_transfer": transfer,
        "organizations": appdb.list_organizations(db),
        "self": viewer,
    }


def _session_payload_for(db: str, user: dict | None) -> dict[str, Any]:
    if not user:
        return {"user": None, "login_required": auth.login_required(),
                "can_manage": False, "is_owner": False, "owner_transfer": None}
    transfer = appdb.pending_owner_transfer(db)
    incoming = bool(transfer) and int(transfer["to_user_id"]) == int(user["id"])
    return {
        "user": user,
        "login_required": auth.login_required(),
        "can_manage": appdb.is_manager(user),
        "is_owner": appdb.is_owner(user),
        "owner_transfer": transfer if incoming else None,
    }


@router.get("/api/users")
def list_users(request: Request, viewer: dict = Depends(auth.manager_user)):
    """The account list, the archive and any pending owner invitation."""
    return _account_state(_db(), viewer)


@router.get("/api/users/lookup")
def lookup_user(username: str = Query(""),
                _user: dict = Depends(auth.current_user)):
    """Resolve one username exactly, so a share chip can show who was found.

    Exact match only.  This is a spelling check for a name the author already
    knows, not a search box over the staff list: a prefix search would hand back
    the very directory that per-account papers exist to keep closed.
    """
    found = appdb.find_user_by_username(_db(), username)
    if not found or not found.get("active") or found.get("deleted_at"):
        raise HTTPException(404, "No account with that username")
    return {"user": {key: found[key]
                     for key in ("id", "username", "display_name", "role")}}


@router.post("/api/users")
def create_user(request: Request, body: UserCreateBody,
                actor: dict = Depends(auth.manager_user)):
    db = _db()
    try:
        saved = accounts.create_account(
            db, actor, username=body.username, display_name=body.display_name,
            role=body.role, password=body.password, active=body.active)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, actor, "user.create", entity_type="user",
            entity_id=saved["id"], summary=f"Created {saved['role']} '{saved['username']}'")
    return {"message": "Saved", "user": saved, **_account_state(db, actor)}


@router.patch("/api/users/{user_id}")
def update_user(request: Request, user_id: int, body: UserUpdateBody,
                actor: dict = Depends(auth.manager_user)):
    db = _db()
    try:
        saved = accounts.update_account(
            db, actor, user_id, username=body.username, display_name=body.display_name,
            role=body.role, password=body.password,
            current_password=body.current_password, active=body.active)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    action = "user.reset-password" if body.password else "user.update"
    _record(request, actor, action, entity_type="user", entity_id=saved["id"],
            summary=f"Updated '{saved['username']}'")
    return {"message": "Saved", "user": saved, **_account_state(db, actor)}


@router.delete("/api/users/{user_id}")
def delete_user(request: Request, user_id: int,
                actor: dict = Depends(auth.owner_user)):
    """Soft delete: the account is archived and can be undone for three days."""
    db = _db()
    try:
        saved = accounts.delete_account(db, actor, user_id)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, actor, "user.delete", entity_type="user", entity_id=saved["id"],
            summary=f"Deleted '{saved['username']}' (restorable for three days)")
    return {"message": "Deleted", "user": saved, **_account_state(db, actor)}


@router.post("/api/users/{user_id}/restore")
def restore_user(request: Request, user_id: int,
                 actor: dict = Depends(auth.owner_user)):
    db = _db()
    try:
        saved = accounts.restore_account(db, actor, user_id)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, actor, "user.restore", entity_type="user", entity_id=saved["id"],
            summary=f"Restored '{saved['username']}'")
    return {"message": "Restored", "user": saved, **_account_state(db, actor)}


@router.post("/api/users/{user_id}/finalize")
def finalize_user(request: Request, user_id: int,
                  actor: dict = Depends(auth.owner_user)):
    """Close the undo window now; the archive entry stays until it is purged."""
    db = _db()
    try:
        saved = accounts.finalize_account(db, actor, user_id)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, actor, "user.finalize", entity_type="user", entity_id=saved["id"],
            summary=f"Closed the undo window for '{saved['username']}'")
    return {"message": "Finalized", "user": saved, **_account_state(db, actor)}


@router.delete("/api/users/{user_id}/purge")
def purge_user(request: Request, user_id: int,
               actor: dict = Depends(auth.owner_user)):
    """Irreversibly remove an account that is past its undo window."""
    db = _db()
    before = appdb.get_user(db, user_id) or {}
    try:
        accounts.purge_account(db, actor, user_id)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, actor, "user.purge", entity_type="user", entity_id=user_id,
            summary=f"Permanently deleted '{before.get('username', user_id)}'")
    return {"message": "Purged", **_account_state(db, actor)}


@router.post("/api/owner-transfer")
def start_owner_transfer(request: Request, body: TransferBody,
                         actor: dict = Depends(auth.manager_user)):
    db = _db()
    try:
        transfer = accounts.start_transfer(db, actor, body.account_id)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, actor, "owner.transfer.request", entity_type="user",
            entity_id=body.account_id,
            summary=f"Invited '{transfer.get('to_username', '?')}' to take over")
    return {"owner_transfer": transfer, **_account_state(db, actor)}


@router.delete("/api/owner-transfer")
def cancel_owner_transfer(request: Request,
                          actor: dict = Depends(auth.owner_user)):
    accounts.cancel_transfer(_db(), actor)
    _record(request, actor, "owner.transfer.cancel", entity_type="user",
            entity_id=actor["id"], summary="Cancelled the owner transfer")
    return {"owner_transfer": None, **_account_state(_db(), actor)}


@router.post("/api/owner-transfer/accept")
def accept_owner_transfer(request: Request,
                          actor: dict = Depends(auth.current_user)):
    db = _db()
    try:
        saved = accounts.accept_transfer(db, actor)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, saved, "owner.transfer.accept", entity_type="user",
            entity_id=saved["id"], summary="Accepted the owner role")
    return {"message": "You are now the owner", "user": saved,
            **_account_state(db, saved)}


@router.post("/api/owner-transfer/reject")
def reject_owner_transfer(request: Request,
                          actor: dict = Depends(auth.current_user)):
    try:
        accounts.reject_transfer(_db(), actor)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, actor, "owner.transfer.reject", entity_type="user",
            entity_id=actor["id"], summary="Declined the owner role")
    return {"owner_transfer": None, **_account_state(_db(), actor)}


@router.get("/api/activity")
def activity(limit: int = Query(100, le=500), user_id: Optional[int] = None,
             days: Optional[int] = None, action: Optional[str] = None,
             _admin: dict = Depends(auth.manager_user)):
    return {"activity": appdb.list_activity_log(
        _db(), limit=limit, user_id=user_id, days=days, action=action)}


# --------------------------------------------------------------------------------------
# saved papers
# --------------------------------------------------------------------------------------

class DraftBody(BaseModel):
    id: Optional[int] = None
    name: str = "Untitled paper"
    # Which course's bank this paper draws on.  A paper never spans courses.
    course: str = ""
    question_ids: list = Field(default_factory=list)
    question_overrides: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)
    settings: dict = Field(default_factory=dict)
    version: Optional[int] = None


@router.get("/api/paper-drafts")
def drafts(course: str = "", user: dict = Depends(auth.current_user)):
    course_id = courses.get(course).id
    items = papers.list_paper_drafts(_db(), user_id=int(user["id"]),
                                     course_id=course_id)
    for item in items:
        item["source_update"] = papers.publication_source_update(_db(), item)
    return {"drafts": items, "course": course_id}


@router.post("/api/paper-drafts")
def save_draft(request: Request, body: DraftBody,
               user: dict = Depends(auth.current_user)):
    try:
        saved = papers.save_paper_draft(
            _db(), user_id=int(user["id"]), name=body.name,
            question_ids=body.question_ids,
            question_overrides=body.question_overrides,
            metadata=body.metadata, settings=body.settings,
            draft_id=body.id, expected_version=body.version,
            course_id=courses.get(body.course).id)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, user, "paper_draft.save", entity_type="paper",
            entity_id=saved["id"], summary=f"Saved paper '{saved['name']}'",
            metadata={"questions": len(saved["question_ids"]),
                      "course": saved.get("course")})
    return {"draft": saved}


@router.post("/api/paper-drafts/delete")
def delete_draft(request: Request, body: DraftBody,
                 user: dict = Depends(auth.current_user)):
    if not body.id:
        raise HTTPException(400, "A saved paper id is required")
    removed = papers.delete_paper_draft(_db(), int(body.id), user_id=int(user["id"]))
    if not removed:
        raise HTTPException(404, "Saved paper not found")
    _record(request, user, "paper_draft.delete", entity_type="paper",
            entity_id=body.id, summary="Deleted a saved paper")
    return {"ok": True}


# --------------------------------------------------------------------------------------
# sharing
# --------------------------------------------------------------------------------------

class FolderBody(BaseModel):
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    member_ids: list = Field(default_factory=list)
    all_organization_teachers: bool = False
    version: Optional[int] = None


@router.get("/api/paper-sharing")
def sharing(course: str = "", user: dict = Depends(auth.current_user)):
    """Shared papers plus the people list, scoped to one course."""
    course_id = courses.get(course).id
    payload = papers.paper_sharing_payload(_db(), user_id=int(user["id"]),
                                           course_id=course_id)
    payload["course"] = course_id
    return payload


@router.post("/api/paper-folders")
def save_folder(request: Request, body: FolderBody,
                user: dict = Depends(auth.current_user)):
    try:
        saved = papers.save_paper_shared_folder(
            _db(), actor_user_id=int(user["id"]), name=body.name,
            description=body.description, member_ids=body.member_ids,
            all_organization_teachers=body.all_organization_teachers,
            folder_id=body.id, expected_version=body.version)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, user, "paper_folder.save", entity_type="folder",
            entity_id=saved["id"], summary=f"Saved sharing group '{saved['name']}'")
    return {"folder": saved,
            "folders": papers.list_paper_folders(_db(), viewer_user_id=int(user["id"]))}


@router.post("/api/paper-folders/archive")
def archive_folder(request: Request, body: FolderBody,
                   user: dict = Depends(auth.current_user)):
    if not body.id:
        raise HTTPException(400, "A sharing group id is required")
    if not papers.archive_paper_shared_folder(_db(), int(body.id),
                                              actor_user_id=int(user["id"])):
        raise HTTPException(404, "Sharing group not found")
    _record(request, user, "paper_folder.archive", entity_type="folder",
            entity_id=body.id, summary="Archived a sharing group")
    return {"ok": True}


class PublishBody(BaseModel):
    draft_id: int
    title: str
    message: str = ""
    folder_ids: list = Field(default_factory=list)
    # Sharing is addressed by username: the account list itself is never handed
    # to a teacher, so a paper can only reach somebody whose name is known.
    recipient_usernames: list = Field(default_factory=list)
    recipient_ids: list = Field(default_factory=list)
    version: Optional[int] = None


@router.post("/api/paper-publications")
def publish(request: Request, body: PublishBody,
            user: dict = Depends(auth.current_user)):
    try:
        saved = papers.publish_paper_draft(
            _db(), actor_user_id=int(user["id"]), draft_id=body.draft_id,
            title=body.title, message=body.message, folder_ids=body.folder_ids,
            recipient_usernames=body.recipient_usernames,
            recipient_ids=body.recipient_ids, expected_version=body.version)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, user, "paper_publication.publish", entity_type="paper",
            entity_id=saved["id"],
            summary=f"Shared '{saved['title']}' (revision {saved['revision_number']})",
            metadata={"questions": len(saved["question_ids"])})
    return {"publication": saved}


class PublicationBody(BaseModel):
    publication_id: int
    version: Optional[int] = None
    name: Optional[str] = None
    revision_id: Optional[int] = None
    follow: bool = True
    notification_ids: list = Field(default_factory=list)


@router.post("/api/paper-publications/withdraw")
def withdraw(request: Request, body: PublicationBody,
             user: dict = Depends(auth.current_user)):
    try:
        removed = papers.withdraw_paper_publication(
            _db(), body.publication_id, actor_user_id=int(user["id"]))
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    if not removed:
        raise HTTPException(404, "Shared paper not found")
    _record(request, user, "paper_publication.withdraw", entity_type="paper",
            entity_id=body.publication_id, summary="Withdrew a shared paper")
    return {"ok": True}


@router.post("/api/paper-publications/copy")
def copy_shared(request: Request, body: PublicationBody,
                user: dict = Depends(auth.current_user)):
    try:
        draft = papers.copy_paper_publication(
            _db(), body.publication_id, actor_user_id=int(user["id"]),
            name=body.name, expected_revision_id=body.revision_id)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    _record(request, user, "paper_copy.save", entity_type="paper",
            entity_id=draft["id"], summary=f"Copied a shared paper to '{draft['name']}'")
    return {"draft": draft}


@router.post("/api/paper-subscriptions")
def subscribe(request: Request, body: PublicationBody,
              user: dict = Depends(auth.current_user)):
    try:
        papers.set_paper_subscription(
            _db(), body.publication_id, user_id=int(user["id"]), follow=body.follow)
    except Exception as exc:  # noqa: BLE001
        raise _fail(exc)
    return {"ok": True, "follow": body.follow}


@router.post("/api/paper-notifications/read")
def read_notifications(body: PublicationBody,
                       user: dict = Depends(auth.current_user)):
    count = papers.mark_paper_notifications_read(
        _db(), user_id=int(user["id"]), notification_ids=body.notification_ids)
    return {"ok": True, "updated": count}
