import { api } from "./api.js";
import { canManage, getUser, isOwner, refreshSession, toast } from "./session.js";

// Account management, modelled on the reference application: three levels
// (owner -> admin -> teacher), one owner who may hand the role over, a
// password reset that does not ask for the old password, and a deletion that
// stays reversible for three days before it can be purged.

let els = {};
let state = { users: [], archived: [], transfer: null, self: null };

function escapeHtml(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, ch => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

function setStatus(message, isError = false) {
  if (!els.status) return;
  els.status.textContent = message || "";
  els.status.className = "status" + (isError ? " err" : " ok");
}

function errorText(err) {
  return String(err && err.message || err).replace(/^\d+\s*/, "");
}

function roleName(role) {
  return role === "owner" ? "owner" : role === "admin" ? "admin" : "teacher";
}

function roleBadgeClass(role) {
  return `badge role-${roleName(role)}`;
}

function dateOnly(value) {
  return value ? String(value).slice(0, 16) : "";
}

// --------------------------------------------------------------------------------------
// modal shell
// --------------------------------------------------------------------------------------

function openModal({ title, body, submitText = "Save", danger = false, onSubmit }) {
  const root = document.getElementById("login-root");
  if (!root) return null;
  root.innerHTML = `
    <div class="login-backdrop">
      <form class="login-card wide" id="acct-form">
        <h2>${escapeHtml(title)}</h2>
        ${body}
        <p id="acct-status" class="status"></p>
        <div class="btn-row">
          <button class="btn ${danger ? "danger" : "btn-primary"}" type="submit"
            id="acct-submit">${escapeHtml(submitText)}</button>
          <button class="btn btn-ghost" type="button" id="acct-cancel">Cancel</button>
        </div>
      </form>
    </div>`;
  root.hidden = false;

  const status = document.getElementById("acct-status");
  const submit = document.getElementById("acct-submit");
  const close = () => { root.hidden = true; root.innerHTML = ""; };
  const showError = (message) => {
    status.textContent = message;
    status.className = "status err";
  };

  document.getElementById("acct-cancel").onclick = close;
  document.getElementById("acct-form").onsubmit = async (event) => {
    event.preventDefault();
    submit.disabled = true;
    try {
      const result = await onSubmit(new FormData(event.target), { close, showError });
      if (result !== false) close();
    } catch (err) {
      showError(errorText(err));
    } finally {
      submit.disabled = false;
    }
  };
  const first = root.querySelector("input, select");
  if (first) first.focus();
  return { close, showError };
}

function confirmModal({ title, message, submitText = "Confirm", danger = false }) {
  return new Promise((resolve) => {
    let settled = false;
    const modal = openModal({
      title,
      body: `<p class="muted small" style="white-space:pre-line">${escapeHtml(message)}</p>`,
      submitText,
      danger,
      onSubmit: async () => { settled = true; resolve(true); },
    });
    // Closing without submitting is a "no".
    const cancel = document.getElementById("acct-cancel");
    if (cancel) {
      cancel.addEventListener("click", () => { if (!settled) resolve(false); });
    }
    if (!modal) resolve(false);
  });
}

// --------------------------------------------------------------------------------------
// who may do what
// --------------------------------------------------------------------------------------

/** May I edit this account at all?  Admins stop at their peers. */
function mayEdit(account) {
  const me = state.self;
  if (!me) return false;
  if (account.id === me.id) return true;
  if (isOwner()) return true;
  return account.role === "teacher";
}

/** Which roles may I give this account? */
function assignableRoles(account) {
  const me = state.self;
  if (isOwner()) {
    if (account && account.id === me.id) return ["owner"];
    return ["teacher", "admin"];
  }
  // An administrator: teach roles are fixed, and the only change they may make
  // to themselves is to step down to teacher.
  if (account && account.id === me.id) return ["admin", "teacher"];
  return ["teacher"];
}

// --------------------------------------------------------------------------------------
// dialogs
// --------------------------------------------------------------------------------------

const createModal = () => {
  const roles = assignableRoles(null);
  openModal({
    title: "New account",
    body: `
      <label class="lbl">Username</label>
      <input class="input" name="username" autocomplete="off" spellcheck="false" required />
      <label class="lbl">Display name</label>
      <input class="input" name="display_name" autocomplete="off" />
      <label class="lbl">Role</label>
      <select class="input" name="role">
        ${roles.map(r => `<option value="${r}">${roleName(r)}</option>`).join("")}
      </select>
      <label class="lbl">Password</label>
      <input class="input" type="password" name="password"
        autocomplete="new-password" placeholder="at least 8 characters" required />
      <label class="chk"><input type="checkbox" name="active" checked /> active</label>
      ${roles.length === 1
        ? `<p class="muted small">Administrators can only create teacher accounts.</p>` : ""}`,
    submitText: "Create",
    onSubmit: async (values, { showError }) => {
      const password = String(values.get("password") || "");
      if (password.length < 8) { showError("Password must be at least 8 characters."); return false; }
      await api.createUser({
        username: String(values.get("username") || "").trim(),
        display_name: String(values.get("display_name") || "").trim(),
        role: String(values.get("role") || "teacher"),
        password,
        active: values.get("active") === "on",
      });
      toast("Account created.");
      await refresh();
      return true;
    },
  });
};

const editModal = (account) => {
  const me = state.self;
  const self = account.id === me.id;
  const roles = assignableRoles(account);
  const roleField = roles.length > 1
    ? `<label class="lbl">Role</label>
       <select class="input" name="role">
         ${roles.map(r => `<option value="${r}"${r === account.role ? " selected" : ""}>${roleName(r)}</option>`).join("")}
       </select>
       ${self && me.role === "admin"
         ? `<p class="muted small">You may step down to teacher, but not promote yourself.</p>` : ""}`
    : `<p class="muted small">Role: <strong>${roleName(account.role)}</strong></p>`;
  const ownerNote = account.role === "owner"
    ? `<p class="muted small">The owner role is handed over, not edited: use
       <em>Make owner</em> on an administrator's card.</p>` : "";
  openModal({
    title: self ? "Your account" : `Edit ${account.username}`,
    body: `
      <label class="lbl">Username</label>
      <input class="input" name="username" value="${escapeHtml(account.username)}"
        autocomplete="off" spellcheck="false" required />
      <label class="lbl">Display name</label>
      <input class="input" name="display_name" value="${escapeHtml(account.display_name || "")}" />
      ${roleField}
      ${ownerNote}
      ${self ? "" : `
        <label class="lbl">Reset password <span class="muted small">· leave blank to keep</span></label>
        <input class="input" type="password" name="password" autocomplete="new-password"
          placeholder="new password, at least 8 characters" />`}
      <label class="chk"><input type="checkbox" name="active"${account.active ? " checked" : ""} /> active</label>`,
    onSubmit: async (values, { showError }) => {
      const body = {
        username: String(values.get("username") || "").trim(),
        display_name: String(values.get("display_name") || "").trim(),
        active: values.get("active") === "on",
      };
      if (roles.length > 1) body.role = String(values.get("role") || account.role);
      const password = String(values.get("password") || "");
      if (password && password.length < 8) {
        showError("Password must be at least 8 characters.");
        return false;
      }
      if (password) body.password = password;
      await api.updateUser(account.id, body);
      if (self) await refreshSession();
      toast("Saved.");
      await refresh();
      return true;
    },
  });
};

const resetPasswordModal = (account) => {
  openModal({
    title: `Reset password for ${account.username}`,
    body: `
      <p class="muted small">
        The old password is not needed — this is the "I forgot it" path. The new
        one signs every device out, and the account holder should change it again
        after signing in.
      </p>
      <label class="lbl">New password</label>
      <input class="input" type="password" name="password"
        autocomplete="new-password" placeholder="at least 8 characters" required />`,
    submitText: "Reset password",
    onSubmit: async (values, { showError }) => {
      const password = String(values.get("password") || "");
      if (password.length < 8) { showError("Password must be at least 8 characters."); return false; }
      await api.updateUser(account.id, { password });
      toast(`Password reset for ${account.username}.`);
      await refresh();
      return true;
    },
  });
};

const deleteAccount = async (account) => {
  const ok = await confirmModal({
    title: "Delete account",
    message: `${account.username}\n\nThe account is archived, not destroyed: it can be restored for`
      + " three days. Papers already shared with colleagues stay readable until then.",
    submitText: "Delete account",
    danger: true,
  });
  if (!ok) return;
  try {
    await api.deleteUser(account.id);
    toast(`${account.username} deleted — restorable for three days.`);
    await refresh();
  } catch (err) {
    setStatus(errorText(err), true);
  }
};

const purgeAccount = (account) => {
  openModal({
    title: `Permanently delete ${account.username}?`,
    body: `
      <p class="muted small">
        This cannot be undone: the account, its saved papers and everything it
        shared are removed. Type the username to confirm.
      </p>
      <label class="lbl">Username</label>
      <input class="input" name="confirm" autocomplete="off" spellcheck="false" />`,
    submitText: "Delete permanently",
    danger: true,
    onSubmit: async (values, { showError }) => {
      if (String(values.get("confirm") || "").trim() !== account.username) {
        showError("The username did not match — nothing was deleted.");
        return false;
      }
      await api.purgeUser(account.id);
      toast(`${account.username} permanently deleted.`);
      await refresh();
      return true;
    },
  });
};

const offerOwnerRole = async (account) => {
  const ok = await confirmModal({
    title: "Transfer the owner role",
    message: `${account.username} is invited to become the owner.\n\n`
      + "Nothing changes until they accept; you stay the owner until then. If they accept, "
      + "you become an administrator.",
    submitText: "Send invitation",
  });
  if (!ok) return;
  try {
    await api.startOwnerTransfer(account.id);
    toast(`Invitation sent to ${account.username}.`);
    await refresh();
  } catch (err) {
    setStatus(errorText(err), true);
  }
};

// --------------------------------------------------------------------------------------
// rendering
// --------------------------------------------------------------------------------------

function accountCard(account) {
  const me = state.self;
  const self = me && account.id === me.id;
  const editable = mayEdit(account);
  const owner = isOwner();
  const canDelete = owner && !self && account.role === "teacher";
  const canPromote = owner && !self && account.role === "admin";
  const canReset = editable && !self;
  return `
    <div class="account-card${account.active ? "" : " disabled"}">
      <div class="account-main">
        <div class="account-name">
          <strong>${escapeHtml(account.display_name || account.username)}</strong>
          <span class="${roleBadgeClass(account.role)}">${roleName(account.role)}</span>
          ${self ? `<span class="badge">you</span>` : ""}
          ${account.active ? "" : `<span class="badge danger">disabled</span>`}
        </div>
        <div class="account-meta">
          @${escapeHtml(account.username)}
          ${account.last_login_at
            ? ` · last sign-in ${escapeHtml(dateOnly(account.last_login_at))}`
            : " · never signed in"}
        </div>
      </div>
      <div class="account-actions">
        ${editable ? `<button class="btn btn-sm" data-edit="${account.id}">Edit</button>` : ""}
        ${canReset ? `<button class="btn btn-sm btn-ghost" data-reset="${account.id}">Reset password</button>` : ""}
        ${canPromote ? `<button class="btn btn-sm btn-ghost" data-promote="${account.id}">Make owner</button>` : ""}
        ${canDelete ? `<button class="btn btn-sm danger" data-delete="${account.id}">Delete</button>` : ""}
      </div>
    </div>`;
}

function archivedCard(account) {
  const owner = isOwner();
  return `
    <div class="account-card archived">
      <div class="account-main">
        <div class="account-name">
          <strong>${escapeHtml(account.display_name || account.username)}</strong>
          <span class="badge danger">deleted</span>
        </div>
        <div class="account-meta">
          @${escapeHtml(account.username)} · deleted ${escapeHtml(dateOnly(account.deleted_at))}
          ${account.can_restore
            ? ` · restorable until ${escapeHtml(dateOnly(account.delete_expires_at))}`
            : " · undo window closed"}
        </div>
      </div>
      <div class="account-actions">
        ${owner && account.can_restore
          ? `<button class="btn btn-sm" data-restore="${account.id}">Restore</button>
             <button class="btn btn-sm btn-ghost" data-finalize="${account.id}">Close window</button>` : ""}
        ${owner && !account.can_restore
          ? `<button class="btn btn-sm danger" data-purge="${account.id}">Delete permanently</button>` : ""}
      </div>
    </div>`;
}

function renderTransfer() {
  const host = els.transfer;
  if (!host) return;
  const transfer = state.transfer;
  const me = state.self;
  if (!transfer || !me) { host.innerHTML = ""; return; }
  if (transfer.to_user_id === me.id) {
    host.innerHTML = `
      <div class="transfer-card">
        <strong>Owner invitation</strong>
        <p class="muted small">
          <b>${escapeHtml(transfer.from_username)}</b> wants to hand you the owner role.
          Accepting also demotes them to administrator.
        </p>
        <div class="btn-row">
          <button class="btn btn-primary btn-sm" id="tr-accept">Accept</button>
          <button class="btn btn-ghost btn-sm" id="tr-reject">Decline</button>
        </div>
      </div>`;
    document.getElementById("tr-accept").onclick = async () => {
      try {
        await api.acceptOwnerTransfer();
        await refreshSession();
        toast("You are now the owner.");
        location.reload();
      } catch (err) { setStatus(errorText(err), true); }
    };
    document.getElementById("tr-reject").onclick = async () => {
      try {
        await api.rejectOwnerTransfer();
        toast("Invitation declined.");
        await refresh();
      } catch (err) { setStatus(errorText(err), true); }
    };
    return;
  }
  if (transfer.from_user_id === me.id) {
    host.innerHTML = `
      <div class="transfer-card">
        <strong>Owner transfer pending</strong>
        <p class="muted small">
          Waiting for <b>${escapeHtml(transfer.to_username)}</b> to accept
          (expires ${escapeHtml(dateOnly(transfer.expires_at))}).
        </p>
        <button class="btn btn-ghost btn-sm" id="tr-cancel">Cancel invitation</button>
      </div>`;
    document.getElementById("tr-cancel").onclick = async () => {
      try {
        await api.cancelOwnerTransfer();
        toast("Invitation cancelled.");
        await refresh();
      } catch (err) { setStatus(errorText(err), true); }
    };
  }
}

export function init() {
  els = {
    list: document.getElementById("u-list"),
    archived: document.getElementById("u-archived"),
    activity: document.getElementById("u-activity"),
    status: document.getElementById("u-status"),
    summary: document.getElementById("u-summary"),
    count: document.getElementById("u-count"),
    transfer: document.getElementById("u-transfer"),
    create: document.getElementById("u-new"),
  };
  if (!els.list) return;
  if (els.create) els.create.onclick = () => createModal();
}

function paintActivity(activity) {
  if (!els.activity) return;
  els.activity.innerHTML = (activity || []).map(a => `
    <div class="activity-row">
      <span class="tag">${escapeHtml(a.action)}</span>
      <span>${escapeHtml(a.summary || "")}</span>
      <span class="muted small">${escapeHtml(a.username || "")} · ${escapeHtml(dateOnly(a.created_at))}</span>
    </div>`).join("") || `<p class="muted small">No activity yet.</p>`;
}

export async function refresh() {
  if (!els.list) return;
  try {
    const [accounts, activity] = await Promise.all([
      api.users(), api.activity({ limit: 60 }),
    ]);
    state.users = accounts.users || [];
    state.archived = accounts.archived || [];
    state.transfer = accounts.owner_transfer || null;
    state.self = accounts.self || getUser();
    if (state.self && getUser()) Object.assign(getUser(), state.self);

    const order = { owner: 0, admin: 1, teacher: 2 };
    const users = state.users.slice().sort((a, b) =>
      (order[a.role] ?? 3) - (order[b.role] ?? 3) || a.username.localeCompare(b.username));
    els.list.innerHTML = users.map(accountCard).join("")
      || `<p class="muted small">No accounts yet.</p>`;
    els.archived.innerHTML = state.archived.map(archivedCard).join("")
      || `<p class="muted small">Nothing archived.</p>`;
    if (els.count) {
      els.count.textContent = `${users.length} account${users.length === 1 ? "" : "s"}`
        + (state.archived.length ? ` · ${state.archived.length} archived` : "");
    }
    if (els.summary) {
      els.summary.textContent = canManage()
        ? (isOwner() ? "You are the owner: you may delete, promote and hand over."
                     : "You are an administrator: teachers only.")
        : "";
    }
    renderTransfer();
    paintActivity(activity.activity);

    const byId = id => state.users.find(u => u.id === Number(id))
      || state.archived.find(u => u.id === Number(id));
    els.list.querySelectorAll("[data-edit]").forEach(b => {
      b.onclick = () => editModal(byId(b.dataset.edit));
    });
    els.list.querySelectorAll("[data-reset]").forEach(b => {
      b.onclick = () => resetPasswordModal(byId(b.dataset.reset));
    });
    els.list.querySelectorAll("[data-promote]").forEach(b => {
      b.onclick = () => offerOwnerRole(byId(b.dataset.promote));
    });
    els.list.querySelectorAll("[data-delete]").forEach(b => {
      b.onclick = () => deleteAccount(byId(b.dataset.delete));
    });
    els.archived.querySelectorAll("[data-restore]").forEach(b => {
      b.onclick = async () => {
        try {
          await api.restoreUser(Number(b.dataset.restore));
          toast("Account restored.");
          await refresh();
        } catch (err) { setStatus(errorText(err), true); }
      };
    });
    els.archived.querySelectorAll("[data-finalize]").forEach(b => {
      b.onclick = async () => {
        const ok = await confirmModal({
          title: "Close the undo window",
          message: "The account stays in the archive but can no longer be restored. "
            + "It can be deleted permanently from there.",
          submitText: "Close window",
        });
        if (!ok) return;
        try {
          await api.finalizeUser(Number(b.dataset.finalize));
          toast("Undo window closed.");
          await refresh();
        } catch (err) { setStatus(errorText(err), true); }
      };
    });
    els.archived.querySelectorAll("[data-purge]").forEach(b => {
      b.onclick = () => purgeAccount(byId(b.dataset.purge));
    });
  } catch (err) {
    setStatus(errorText(err), true);
  }
}
