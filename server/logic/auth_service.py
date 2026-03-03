from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import jwt
from datetime import datetime, timezone, timedelta

from server.config import settings
from server.repositories.auth_repository import AuthRepository


@dataclass
class SignInResult:
    access_token: str
    token_type: str = "bearer"


class AuthService:
    def __init__(self, repo: AuthRepository) -> None:
        self._repo = repo

    def sign_in(self, username: str, password: str) -> Optional[SignInResult]:
        if not self._repo.validate_credentials(username, password):
            return None
        payload = {
            "sub": username,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
            "iat": datetime.now(timezone.utc),
        }
        token = jwt.encode(
            payload,
            settings.JWT_SECRET,
            algorithm=settings.JWT_ALGORITHM,
        )
        return SignInResult(access_token=token)
