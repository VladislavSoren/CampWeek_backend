"""Выпуск и проверка JWT с явным разделением access и refresh."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from jose import JWTError, jwt


def bearer_token(header: str | None) -> str:
    parts = header.split() if isinstance(header, str) else []
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1]:
        raise HTTPException(status_code=403, detail="Invalid authentication scheme.")
    return parts[1]


@dataclass(frozen=True)
class TokenService:
    access_key: str
    refresh_key: str
    algorithm: str = "HS256"
    access_minutes: int = 30
    refresh_minutes: int = 1440

    def issue(self, user_id, *, refresh: bool = False) -> str:
        key = self.refresh_key if refresh else self.access_key
        if not key:
            raise RuntimeError("JWT key is not configured")
        minutes = self.refresh_minutes if refresh else self.access_minutes
        payload = {
            "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes),
            "sub": str(user_id),
            "scope": "refresh_token" if refresh else "access_token",
        }
        return jwt.encode(payload, key, algorithm=self.algorithm)

    def decode(self, token: str | None, *, refresh: bool = False) -> dict:
        key = self.refresh_key if refresh else self.access_key
        if not key:
            raise RuntimeError("JWT key is not configured")
        try:
            if not isinstance(token, str) or not token or len(token) > 8192:
                raise ValueError("Invalid token")
            payload = jwt.decode(token, key, algorithms=[self.algorithm])
            expected_scope = "refresh_token" if refresh else "access_token"
            subject = payload.get("sub")
            if payload.get("scope") != expected_scope or "exp" not in payload:
                raise ValueError("Invalid token scope")
            if (
                not isinstance(subject, str)
                or not subject.isdecimal()
                or int(subject) < 1
            ):
                raise ValueError("Invalid subject")
            return payload
        except (JWTError, ValueError, TypeError) as error:
            raise HTTPException(
                status_code=401,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            ) from error
