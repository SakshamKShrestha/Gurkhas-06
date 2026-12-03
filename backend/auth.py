
import os
import secrets
import json
import asyncio

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from dotenv import load_dotenv
from fastapi import Request as FastAPIRequest
from fastapi.responses import JSONResponse


load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_PUBLISHABLE_KEY = os.getenv(
    "SUPABASE_PUBLISHABLE_KEY", ""
)
SIMULATOR_API_KEY = os.getenv("SIMULATOR_API_KEY", "")


def auth_error(message, status_code=401):
    return JSONResponse(
        status_code=status_code,
        content={"detail": message}
    )


def valid_simulator_key(request):
    supplied_key = request.headers.get("X-Simulator-Key", "")

    return bool(
        SIMULATOR_API_KEY
        and supplied_key
        and secrets.compare_digest(
            supplied_key,
            SIMULATOR_API_KEY
        )
    )


def verify_farmer_token(token):
    if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
        return None, 503

    request = Request(
        f"{SUPABASE_URL}/auth/v1/user",
        headers={
            "apikey": SUPABASE_PUBLISHABLE_KEY,
            "Authorization": f"Bearer {token}"
        },
        method="GET"
    )

    try:
        with urlopen(request, timeout=5) as response:
            user = json.loads(response.read().decode("utf-8"))

            if not user.get("id"):
                return None, 401

            return user, 200

    except HTTPError as error:
        if error.code in (400, 401, 403):
            return None, 401

        return None, 503

    except (URLError, TimeoutError, OSError, ValueError):
        return None, 503


async def authentication_middleware(
    request: FastAPIRequest,
    call_next
):
    path = request.url.path.rstrip("/")
    method = request.method.upper()

    if method == "OPTIONS":
        return await call_next(request)

    # Public authentication configuration and health check.
    if method == "GET" and path in (
        "/api/auth/config",
        "/api/health"
    ):
        return await call_next(request)

    # Protect API endpoints.
    if not path.startswith("/api/"):
        return await call_next(request)

    # Sensor submissions require the private device key.
    if path == "/api/sensors" and method == "POST":
        if not valid_simulator_key(request):
            return auth_error("Invalid simulator credentials")

        return await call_next(request)

    # The simulator may retrieve environmental controls.
    if (
        method == "GET"
        and path.startswith("/api/zones/")
        and path.endswith("/control")
        and valid_simulator_key(request)
    ):
        return await call_next(request)

    # All other API operations require farmer authentication.
    authorization = request.headers.get("Authorization", "")

    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not token:
        return auth_error("Please sign in to continue")

    user, status = await asyncio.to_thread(
        verify_farmer_token,
        token
    )

    if status == 503:
        return auth_error(
            "Authentication service temporarily unavailable",
            503
        )

    if user is None:
        return auth_error("Your session is invalid or expired")

    request.state.user = user

    return await call_next(request)
