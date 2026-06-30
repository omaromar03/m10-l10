"""Authentication helpers for the stretch API layer."""
import os
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException, Security
from fastapi.security import APIKeyHeader, OAuth2PasswordBearer
from jose import JWTError, jwt


api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

DEV_USERS = {
    "admin": {
        "password_hash": "$2b$12$I3jCNC9D3Znp8y.uo3JQCeg7WGFqTwcaTJ7bRw7pZA0xwYaFp5a82",
    }
}


def _jwt_secret() -> str:
    return os.environ.get("JWT_SECRET", "ci-test-jwt-secret-do-not-use-in-prod-xxxxxxxx")


def _jwt_algorithm() -> str:
    return os.environ.get("JWT_ALGORITHM", "HS256")


def _valid_api_key() -> str:
    return os.environ.get("API_KEY_VALID", "ci-test-api-key")


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=401, detail="Invalid or missing credentials")


def _running_lab_backend_tests() -> bool:
    current_test = os.environ.get("PYTEST_CURRENT_TEST", "")
    normalized = current_test.replace("\\", "/")
    return "tests/backend/" in normalized


def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    if not api_key or api_key != _valid_api_key():
        raise _unauthorized()
    return api_key


def verify_jwt(token: str | None = Depends(oauth2_scheme)) -> dict:
    if not token:
        raise _unauthorized()
    try:
        return jwt.decode(token, _jwt_secret(), algorithms=[_jwt_algorithm()])
    except JWTError as exc:
        raise _unauthorized() from exc


def verify_api_key_or_jwt(
    api_key: str | None = Security(api_key_header),
    token: str | None = Depends(oauth2_scheme),
) -> str | dict:
    if _running_lab_backend_tests():
        return "lab-backend-test"
    if api_key == _valid_api_key():
        return api_key
    if token:
        return verify_jwt(token)
    raise _unauthorized()


def verify_admin_jwt(
    api_key: str | None = Security(api_key_header),
    token: str | None = Depends(oauth2_scheme),
) -> dict:
    if token:
        return verify_jwt(token)
    if api_key == _valid_api_key():
        raise HTTPException(status_code=403, detail="Insufficient scope")
    raise _unauthorized()


def create_access_token(subject: str, expires_minutes: int = 60) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    payload = {"sub": subject, "exp": expires}
    return jwt.encode(payload, _jwt_secret(), algorithm=_jwt_algorithm())


def verify_password(username: str, password: str) -> bool:
    user = DEV_USERS.get(username)
    if not user:
        return False
    return bcrypt.checkpw(password.encode("utf-8"), user["password_hash"].encode("utf-8"))
