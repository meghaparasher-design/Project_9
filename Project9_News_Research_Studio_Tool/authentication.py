"""Google OIDC with an owner allowlist and optional expiring evaluator code."""
import argparse
import hashlib
import math
import re
import secrets as secure_random
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from threading import Lock

GOOGLE_METADATA = "https://accounts.google.com/.well-known/openid-configuration"


def allowed_email(email, emails):
    """Normalize email addresses; an empty allowlist never permits access."""
    return (isinstance(email, str) and bool(email.strip()) and
            email.strip().casefold() in {
                address.strip().casefold() for address in emails
                if isinstance(address, str) and address.strip()
            })


def access_decision(user, allowed_emails, *, now=None):
    """Check authenticated claims supplied by Streamlit, never by user input."""
    if not user.get("is_logged_in", False):
        return "sign_in"
    if user.get("email_verified") is not True:
        return "denied"
    # Streamlit's cookie can outlive the identity token. Expiry is enforced
    # on each app execution; require a new login for an expired/missing token.
    expiry = user.get("exp")
    now = time.time() if now is None else now
    if (isinstance(expiry, bool) or not isinstance(expiry, (int, float))
            or not math.isfinite(expiry) or expiry <= now):
        return "expired"
    return "allowed" if allowed_email(user.get("email"), allowed_emails) else "denied"


def auth_settings(secrets):
    """Check actual private configuration. Never expose values in messages."""
    cfg = secrets["auth"]
    emails = secrets["access"]["allowed_emails"]
    if cfg.get("server_metadata_url") != GOOGLE_METADATA:
        raise ValueError("Google identity configuration required.")
    for name in ("client_id", "client_secret", "cookie_secret", "redirect_uri"):
        value = cfg.get(name)
        if not isinstance(value, str) or not value.strip() or value.startswith("REPLACE_"):
            raise ValueError("Authentication is not configured.")
    if len(cfg["cookie_secret"]) < 32:
        raise ValueError("Set a strong random cookie secret.")
    if (not isinstance(emails, (list, tuple)) or not emails or
            not all(isinstance(e, str) and "@" in e and
                    not e.endswith("@example.com") and not e.startswith("REPLACE_")
                    for e in emails)):
        raise ValueError("Configure at least one authorized email address.")
    return emails


# Evaluator codes are 32 random bytes encoded with URL-safe Base64.
# SHA-256 is appropriate for this randomly generated high-entropy token,
# not for user-selected passwords. Only the digest is stored in secrets.
_CODE_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")
_HASH_PATTERN = re.compile(r"[0-9a-f]{64}")
_GRANT_KEY = "_p9_evaluator_grant"


def evaluator_settings(settings):
    """Optional evaluator configuration; absent or invalid never grants access."""
    access = settings["access"]
    digest = access.get("evaluator_code_hash")
    expires = access.get("evaluator_expires_utc")
    if digest is None and expires is None:
        return None
    if not isinstance(digest, str) or not _HASH_PATTERN.fullmatch(digest):
        raise ValueError("Use a generated evaluator code hash.")
    if not isinstance(expires, str):
        raise ValueError("Use a quoted UTC expiry timestamp.")
    try:
        dt = datetime.fromisoformat(expires.replace("Z", "+00:00"))
        if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
            raise ValueError("Expiry must be specified in UTC.")
        expiry = dt.timestamp()
    except (ValueError, OverflowError, OSError):
        raise ValueError("Invalid evaluator expiry.") from None
    return digest, expiry


def evaluator_active(config, *, now=None):
    return config is not None and (time.time() if now is None else now) < config[1]


def evaluator_identity(claims, *, now=None):
    """A grant must be attached to a current, verified Google identity."""
    if access_decision(claims, [claims.get("email")], now=now) != "allowed":
        return None
    email, subject = claims.get("email"), claims.get("sub")
    if not isinstance(subject, str) or not subject.strip():
        return None
    if not isinstance(email, str) or not email.strip():
        return None
    return subject, email.strip().casefold()


def code_matches(code, config, *, now=None):
    if (not evaluator_active(config, now=now) or not isinstance(code, str)
            or not _CODE_PATTERN.fullmatch(code.strip())):
        return False
    digest = hashlib.sha256(code.strip().encode("ascii")).hexdigest()
    return secure_random.compare_digest(digest, config[0])


def make_grant(claims, config, *, now=None):
    identity = evaluator_identity(claims, now=now)
    if identity is None or not evaluator_active(config, now=now):
        return None
    # A change to the identity, digest, or expiry invalidates the grant.
    return (identity[0], identity[1], config[0], config[1])


def grant_current(grant, claims, config, *, now=None):
    expected = make_grant(claims, config, now=now)
    return expected is not None and grant == expected


class AttemptLimiter:
    """Thread-safe, in-memory attempt limit shared within the server process.

    This is an additional safeguard; a restarted/replaced worker resets it.
    Do not substitute low-entropy human-chosen codes for generated tokens.
    """
    def __init__(self, max_attempts=5, window_seconds=600, max_accounts=4096):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.max_accounts = max_accounts
        self.attempts = {}
        self.lock = Lock()

    def permit(self, subject, *, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            cutoff = now - self.window_seconds
            for key, queue in list(self.attempts.items()):
                while queue and queue[0] <= cutoff:
                    queue.popleft()
                if not queue:
                    del self.attempts[key]
            if subject not in self.attempts:
                if len(self.attempts) >= self.max_accounts:
                    return False
                self.attempts[subject] = deque()
            queue = self.attempts[subject]
            if len(queue) >= self.max_attempts:
                return False
            queue.append(now)
            return True


_ATTEMPTS = AttemptLimiter()


def _logout(st):
    st.session_state.clear()
    st.logout()


def require_authorized_user(st):
    """Call before workspace widgets, API calls, uploads or downloads."""
    try:
        emails = auth_settings(st.secrets)
    except Exception:
        st.title("News Research Studio")
        st.error("Private workspace: authentication setup is required.")
        st.info("Configure Google sign-in and the authorized email list in the private Streamlit secrets file.")
        st.stop()
        return None

    try:
        evaluation = evaluator_settings(st.secrets)
        evaluation_invalid = False
    except (KeyError, TypeError, ValueError):
        evaluation = None
        evaluation_invalid = True

    user = st.user
    claims = {key: user.get(key) for key in ("email", "email_verified", "exp", "sub")}
    claims["is_logged_in"] = user.is_logged_in
    decision = access_decision(claims, emails)
    identity = evaluator_identity(claims)
    role = "owner" if decision == "allowed" else None
    if role is None and grant_current(st.session_state.get(_GRANT_KEY), claims, evaluation):
        role = "evaluator"

    if role is None:
        # Invalidate any grant for a previous identity or expired/rotated code.
        if st.session_state.get(_GRANT_KEY) is not None:
            st.session_state.pop(_GRANT_KEY, None)
        st.title("News Research Studio")
        if decision == "sign_in":
            st.subheader("Sign in to your research workspace")
            st.write("Sign in with Google. Approved accounts open the dashboard directly; invited evaluators can use a private access code.")
            if st.button("Sign in with Google", type="primary", key="auth_login"):
                st.login()
        elif decision == "expired":
            st.warning("Your sign-in has expired. Sign out and sign in again.")
            if st.button("Sign out", key="auth_expired_logout"):
                _logout(st)
        elif identity is not None and evaluator_active(evaluation):
            st.subheader("Evaluator access")
            st.write("Google verified your account. Enter the private evaluation code provided with the project submission.")
            with st.form("p9_evaluator_code", clear_on_submit=True):
                supplied = st.text_input("Evaluation access code", type="password", max_chars=80)
                submitted = st.form_submit_button("Verify & continue", type="primary")
            if submitted:
                if not _ATTEMPTS.permit(identity[0]):
                    st.warning("Too many attempts. Wait 10 minutes before trying again.")
                elif not code_matches(supplied, evaluation):
                    st.error("Invalid or expired evaluation code.")
                else:
                    grant = make_grant(claims, evaluation)
                    if grant is not None:
                        st.session_state[_GRANT_KEY] = grant
                        st.rerun()
                    else:
                        st.warning("Your access has expired. Sign in again or request a fresh code.")
            if st.button("Sign out", key="auth_evaluator_logout"):
                _logout(st)
        else:
            st.error("Access denied. Contact the workspace administrator for authorized access or a current evaluation code.")
            if st.button("Sign out", key="auth_denied_logout"):
                _logout(st)
        st.stop()
        return None

    with st.sidebar:
        st.caption("🔒 Evaluator access" if role == "evaluator" else "🔒 Authorized research session")
        if role == "owner" and evaluation_invalid:
            st.warning("Evaluator code configuration is invalid. Owner access remains available.")
        st.button("Sign out", key="auth_logout", on_click=_logout, args=(st,), use_container_width=True)
    return claims["email"]


def generate_evaluator_code(days=30):
    """Generate a fresh random code and the two TOML values (never writes secrets)."""
    if type(days) is not int or not 1 <= days <= 90:
        raise ValueError("Choose a validity period of 1 to 90 days.")
    code = secure_random.token_urlsafe(32)
    digest = hashlib.sha256(code.encode("ascii")).hexdigest()
    expiry = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(timespec="seconds").replace("+00:00", "Z")
    return code, digest, expiry


def _main():
    parser = argparse.ArgumentParser(description="Create a private evaluator access code.")
    parser.add_argument("--generate-evaluator-code", action="store_true")
    parser.add_argument("--days", type=int, default=30, help="Validity in days (1–90; default 30).")
    args = parser.parse_args()
    if not args.generate_evaluator_code:
        parser.print_help()
        return
    try:
        code, digest, expiry = generate_evaluator_code(args.days)
    except ValueError as exc:
        parser.error(str(exc))
    print("\nPRIVATE EVALUATOR ACCESS CODE (share privately, never commit):")
    print(code)
    print("\nAdd these two lines under your EXISTING [access] section in .streamlit/secrets.toml:")
    print(f'evaluator_code_hash = "{digest}"')
    print(f'evaluator_expires_utc = "{expiry}"')
    print("\nDo not paste the actual code or any secrets into GitHub, screenshots or chat.")


if __name__ == "__main__":
    _main()
