import time
from flask import render_template, request, session
from flask_wtf.csrf import generate_csrf
from flask_limiter.errors import RateLimitExceeded


def inject_csrf_token():
    return dict(csrf_token=generate_csrf)


def add_security_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


def handle_rate_limit_error(e):
    return render_template("rate_limit.html"), 429


def validate_login_input(username, password, is_valid_username, is_valid_password):
    if not is_valid_username(username):
        return "Username must be 3–50 characters and contain only letters, numbers, or underscore."
    if not is_valid_password(password):
        return "Password must be at least 6 characters."
    return None


# ──────────────────────────────────────────────
# Per-IP login attempt tracking (in-memory)
# key: (ip, endpoint) → {"count": int, "lockout_until": float}
# ──────────────────────────────────────────────
_login_attempts = {}
MAX_ATTEMPTS = 5
LOCKOUT_SECONDS = 60


def _attempt_key():
    ip = request.remote_addr or "unknown"
    endpoint = request.endpoint or "unknown"
    return (ip, endpoint)


def check_lockout():
    """
    Returns (locked: bool, seconds_remaining: int).
    Call this at the start of a login POST handler.
    """
    key = _attempt_key()
    record = _login_attempts.get(key)
    if not record:
        return False, 0
    if record.get("lockout_until", 0) > time.time():
        remaining = int(record["lockout_until"] - time.time()) + 1
        return True, remaining
    return False, 0


def record_failed_attempt():
    """
    Increments failed attempt counter.
    Returns (locked: bool, seconds_remaining: int) if now locked, else (False, 0).
    """
    key = _attempt_key()
    record = _login_attempts.setdefault(key, {"count": 0, "lockout_until": 0})
    record["count"] += 1
    if record["count"] >= MAX_ATTEMPTS:
        record["lockout_until"] = time.time() + LOCKOUT_SECONDS
        record["count"] = 0          # reset so next window starts fresh
        return True, LOCKOUT_SECONDS
    return False, 0


def clear_attempts():
    """Call on successful login."""
    key = _attempt_key()
    _login_attempts.pop(key, None)


def no_cache_render(template, **kwargs):
    """
    Render a template and attach explicit no-store headers.
    This prevents browsers from bfcache-ing protected pages.
    """
    from flask import make_response, render_template
    resp = make_response(render_template(template, **kwargs))
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    return resp
