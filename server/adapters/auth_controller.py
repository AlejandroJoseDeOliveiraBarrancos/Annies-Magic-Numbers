from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from server.logic.auth_service import AuthService, SignInResult


@dataclass
class AuthController:
    service: AuthService

    def sign_in(self, username: str, password: str) -> Optional[SignInResult]:
        return self.service.sign_in(username, password)
