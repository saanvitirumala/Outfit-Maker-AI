import hmac
import os
import secrets
import time
from collections import defaultdict, deque


MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_WINDOW_SECONDS = 15 * 60  # 15 minutes


def is_production():
    return bool(
        os.environ.get("PYTHONANYWHERE_DOMAIN")
        or os.environ.get("PRODUCTION", "").strip().lower() in ("1", "true", "yes")
    )


def get_secret_key():
    configured = os.environ.get("FLASK_SECRET_KEY", "").strip()
    if configured:
        return configured
    if is_production():
        return None
    # Ephemeral local-only fallback when running tests or local dev without a configured key.
    return secrets.token_hex(32)


def get_app_password():
    return os.environ.get("APP_PASSWORD", "")


def check_password(submitted, configured):
    if not isinstance(submitted, str) or not configured:
        return False
    return hmac.compare_digest(submitted.encode("utf-8"), configured.encode("utf-8"))


def ensure_csrf_token(session):
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def is_valid_csrf(session, submitted):
    expected = session.get("csrf_token")
    if not expected or not isinstance(submitted, str) or not submitted:
        return False
    return hmac.compare_digest(expected, submitted)


class LoginRateLimiter:
    """In-memory per-IP limit for failed login attempts."""

    def __init__(
        self,
        max_attempts=MAX_LOGIN_ATTEMPTS,
        window_seconds=LOCKOUT_WINDOW_SECONDS,
        clock=time.monotonic,
    ):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._clock = clock
        self._failures = defaultdict(deque)

    def _prune(self, key, now):
        attempts = self._failures[key]
        cutoff = now - self.window_seconds
        while attempts and attempts[0] <= cutoff:
            attempts.popleft()
        if not attempts:
            self._failures.pop(key, None)

    def is_blocked(self, key):
        now = self._clock()
        self._prune(key, now)
        attempts = self._failures.get(key)
        if not attempts or len(attempts) < self.max_attempts:
            return False, 0
        retry_after = max(1, int(self.window_seconds - (now - attempts[0])))
        return True, retry_after

    def record_failure(self, key):
        now = self._clock()
        self._prune(key, now)
        self._failures[key].append(now)

    def reset(self, key):
        self._failures.pop(key, None)
