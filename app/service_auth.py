# A service token for 1A's API (loan-precheck Week 17, its ADR-017; 18 Dec 2026). 1A had no login, and /v1/answer calls
# paid models. Hosted, 1A has no public IP (Flycast only); this token is the second lock: if a public address were ever
# allocated by mistake, or another app in the Fly organisation called it, every call except the health check is refused.
#
#   ONEA_SERVICE_TOKEN   the shared secret (Fly secret on 1A; the same value as LOANPRECHECK_1A_TOKEN on loan-precheck).
#                        Sent as  Authorization: Bearer <token>  (or X-Service-Token). At least 32 characters.
#   ONEA_REQUIRE_TOKEN=1 (set in the Dockerfile): 1A does not start without a token.
# Unset (local runs, tests): the API is open, as before - bind it to 127.0.0.1 only.
# Make one: python -c "import secrets; print(secrets.token_urlsafe(32))"
import hmac, os
from fastapi import Request
from fastapi.responses import JSONResponse

TOKEN, REQUIRE = "ONEA_SERVICE_TOKEN", "ONEA_REQUIRE_TOKEN"
OPEN = {"/v1/health", "/docs", "/openapi.json", "/docs/oauth2-redirect", "/redoc"}
MIN_LEN = 32

def check_config(env=os.environ):
    """At start: refuse a missing token when one is required, and a short one always."""
    token = env.get(TOKEN)
    if env.get(REQUIRE) == "1" and not token:
        raise RuntimeError(f"{REQUIRE}=1 but {TOKEN} is not set; refusing to start")
    if token is not None and len(token) < MIN_LEN:
        raise RuntimeError(f"{TOKEN} is shorter than {MIN_LEN} characters; refusing to start")

def on() -> bool:
    return bool(os.environ.get(TOKEN))

async def middleware(request: Request, call_next):
    token = os.environ.get(TOKEN)                      # read per request: tests (and a rotated secret) need no restart
    if token and request.url.path not in OPEN:
        auth = request.headers.get("authorization", "")
        given = auth[7:].strip() if auth.lower().startswith("bearer ") else request.headers.get("x-service-token", "")
        if not hmac.compare_digest(given.encode(), token.encode()):
            return JSONResponse({"detail": "service token required"}, status_code=401,
                                headers={"WWW-Authenticate": "Bearer"})
    return await call_next(request)
