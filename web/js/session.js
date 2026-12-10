import { api, setExpectedUserId } from "./api.js";

// The signed-in account, or null while the sign-in screen is up.
let currentUser = null;
let payload = { can_manage: false, is_owner: false, owner_transfer: null };
let onChanged = () => {};

export function getUser() {
  return currentUser;
}

/** Owner or administrator: the Users tab exists for these two only. */
export function canManage() {
  return !!currentUser && (currentUser.role === "owner" || currentUser.role === "admin");
}

export function isOwner() {
  return !!currentUser && currentUser.role === "owner";
}

/** An owner-transfer invitation addressed to the signed-in account. */
export function ownerTransfer() {
  return payload.owner_transfer || null;
}

export function roleLabel(role) {
  if (role === "owner") return "owner";
  return role === "admin" ? "admin" : "teacher";
}

function avatarInitials(user) {
  const source = (user.display_name || user.username || "?").trim();
  return source.slice(0, 2).toUpperCase();
}

function paintUserChip() {
  const chip = document.getElementById("user-chip");
  if (!chip) return;
  if (!currentUser) {
    chip.innerHTML = "";
    chip.hidden = true;
    return;
  }
  chip.hidden = false;
  chip.innerHTML = `
    <span class="avatar">${avatarInitials(currentUser)}</span>
    <span class="user-chip-text">
      <strong>${escapeHtml(currentUser.display_name || currentUser.username)}</strong>
      <span class="muted small">${escapeHtml(roleLabel(currentUser.role))}</span>
    </span>`;
}

function showToast(message, isError = false) {
  const toast = document.getElementById("toast");
  if (!toast) return;
  toast.textContent = message;
  toast.className = "toast show" + (isError ? " err" : "");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => { toast.className = "toast"; }, 4000);
}

export function toast(message, isError = false) {
  showToast(message, isError);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

// --------------------------------------------------------------------------------------
// sign-in screen
// --------------------------------------------------------------------------------------

// The gate has three modes, as in the reference application: sign in, create an
// account (open self-service sign-up, always a teacher), and change a password
// while signed out by proving the old one.
let authMode = "login";

function authFields(mode) {
  if (mode === "change") {
    return `
      <label class="lbl" for="login-username">Username</label>
      <input id="login-username" class="input" autocomplete="username" required />
      <label class="lbl" for="login-current">Current password</label>
      <input id="login-current" class="input" type="password"
             autocomplete="current-password" required />
      <label class="lbl" for="login-password">New password</label>
      <input id="login-password" class="input" type="password"
             autocomplete="new-password" required />
      <label class="lbl" for="login-confirm">Repeat the new password</label>
      <input id="login-confirm" class="input" type="password"
             autocomplete="new-password" required />`;
  }
  const registering = mode === "register";
  return `
    <label class="lbl" for="login-username">Username</label>
    <input id="login-username" class="input" autocomplete="username" required />
    ${registering ? `
      <label class="lbl" for="login-display">Display name (optional)</label>
      <input id="login-display" class="input" autocomplete="name" />` : ""}
    <label class="lbl" for="login-password">${registering ? "Password" : "Password"}</label>
    <input id="login-password" class="input" type="password"
           autocomplete="${registering ? "new-password" : "current-password"}" required />
    ${registering ? `
      <label class="lbl" for="login-confirm">Repeat the password</label>
      <input id="login-confirm" class="input" type="password"
             autocomplete="new-password" required />` : ""}`;
}

function renderLoginScreen(message) {
  const root = document.getElementById("login-root");
  if (!root) return;
  const mode = authMode;
  const titles = {
    login: ["Sign in", "Sign in"],
    register: ["Create an account", "Create account"],
    change: ["Change password", "Change password"],
  };
  root.innerHTML = `
    <div class="login-backdrop">
      <form class="login-card" id="login-form" autocomplete="on">
        <div class="login-brand">
          <span class="brand-mark">AP&nbsp;C</span>
          <div>
            <strong>AP Physics C: Mechanics</strong>
            <span class="muted small">Question Bank</span>
          </div>
        </div>
        <h2>${titles[mode][0]}</h2>
        ${message ? `<p class="login-error">${escapeHtml(message)}</p>` : ""}
        ${authFields(mode)}
        <button class="btn btn-primary login-submit" type="submit">${titles[mode][1]}</button>
        <div class="login-links">
          ${mode === "login" ? `
            <button type="button" class="linklike" data-mode="change">Forgot your password?</button>
            <button type="button" class="linklike" data-mode="register">Create an account</button>`
          : `<button type="button" class="linklike" data-mode="login">Back to sign in</button>`}
        </div>
        ${mode === "login" ? `
          <p class="muted small login-hint">
            A brand-new install starts with <code>admin</code> / <code>admin</code>;
            change it under Account, or ask the owner of this install for an account.
          </p>` : ""}
      </form>
    </div>`;
  root.hidden = false;

  const typedName = () => (document.getElementById("login-username") || {}).value || "";
  root.querySelectorAll("[data-mode]").forEach(button => {
    button.onclick = () => {
      const keep = typedName();
      authMode = button.dataset.mode;
      renderLoginScreen("");
      const input = document.getElementById("login-username");
      if (input) { input.value = keep; input.focus(); }
    };
  });

  const form = document.getElementById("login-form");
  form.onsubmit = async (event) => {
    event.preventDefault();
    const username = document.getElementById("login-username").value.trim();
    const password = document.getElementById("login-password").value;
    const confirm = document.getElementById("login-confirm");
    if ((mode === "register" || mode === "change") && password !== confirm.value) {
      renderLoginScreen("The two passwords do not match.");
      return;
    }
    if (mode === "change" && !document.getElementById("login-current").value) {
      renderLoginScreen("Enter your current password.");
      return;
    }
    try {
      if (mode === "register") {
        await api.register(username, password,
                           (document.getElementById("login-display")?.value || "").trim());
      } else if (mode === "change") {
        await api.changePasswordSignedOut(
          username, document.getElementById("login-current").value, password);
        authMode = "login";
        renderLoginScreen("Password changed. Sign in with the new one.");
        document.getElementById("login-username").value = username;
        return;
      } else {
        await api.login(username, password);
      }
      await resolveSession();
      root.hidden = true;
      root.innerHTML = "";
      authMode = "login";
      onChanged(currentUser);
    } catch (err) {
      renderLoginScreen(String(err.message || err).replace(/^\d+\s*/, ""));
    }
  };
  const focus = document.getElementById("login-current") ||
    document.getElementById("login-password");
  (document.getElementById("login-username") || focus).focus();
}

function hideLoginScreen() {
  const root = document.getElementById("login-root");
  if (root) { root.hidden = true; root.innerHTML = ""; }
}

async function resolveSession() {
  const data = await api.session();
  currentUser = data.user || null;
  payload = data;
  setExpectedUserId(currentUser ? currentUser.id : null);
  paintUserChip();
  return currentUser;
}

/** Re-read the session after the account changed (role, name, transfer). */
export async function refreshSession() {
  return resolveSession();
}

// --------------------------------------------------------------------------------------
// account menu
// --------------------------------------------------------------------------------------

function openAccountDialog() {
  const root = document.getElementById("login-root");
  if (!root || !currentUser) return;
  root.innerHTML = `
    <div class="login-backdrop">
      <div class="login-card">
        <h2>Account</h2>
        <p class="muted small">
          Signed in as <strong>${escapeHtml(currentUser.username)}</strong>
          (${escapeHtml(roleLabel(currentUser.role))}).
        </p>
        <label class="lbl" for="pw-current">Current password</label>
        <input id="pw-current" class="input" type="password" autocomplete="current-password" />
        <label class="lbl" for="pw-new">New password</label>
        <input id="pw-new" class="input" type="password" autocomplete="new-password" />
        <p class="muted small">At least 8 characters. Other devices stay signed out.</p>
        <div class="btn-row">
          <button class="btn btn-primary" id="pw-save">Change password</button>
          <button class="btn btn-ghost" id="pw-close">Close</button>
        </div>
        <p id="pw-status" class="status"></p>
      </div>
    </div>`;
  root.hidden = false;

  document.getElementById("pw-close").onclick = () => hideLoginScreen();
  document.getElementById("pw-save").onclick = async () => {
    const status = document.getElementById("pw-status");
    try {
      await api.changePassword(
        document.getElementById("pw-current").value,
        document.getElementById("pw-new").value);
      status.textContent = "Password changed.";
      status.className = "status ok";
    } catch (err) {
      status.textContent = String(err.message || err).replace(/^\d+\s*/, "");
      status.className = "status err";
    }
  };
}

// --------------------------------------------------------------------------------------
// boot
// --------------------------------------------------------------------------------------

export async function initSession(options = {}) {
  onChanged = options.onChanged || (() => {});
  try {
    const data = await api.session();
    payload = data;
    if (data.user) {
      currentUser = data.user;
      setExpectedUserId(currentUser.id);
      paintUserChip();
      hideLoginScreen();
      return currentUser;
    }
    if (!data.login_required) {
      // Single-user install: the backend attributes everything to the owner.
      currentUser = null;
      hideLoginScreen();
      return currentUser;
    }
    renderLoginScreen("");
    return null;
  } catch (err) {
    renderLoginScreen(String(err.message || err));
    return null;
  }
}

export function installAccountMenu() {
  const chip = document.getElementById("user-chip");
  if (chip) chip.onclick = openAccountDialog;
  const signOut = document.getElementById("sign-out");
  if (signOut) {
    signOut.onclick = async () => {
      try {
        await api.logout();
      } finally {
        currentUser = null;
        setExpectedUserId(null);
        paintUserChip();
        location.reload();
      }
    };
  }
}
