from __future__ import annotations


ADMIN_USERNAME = "Admin123"
ADMIN_PASSWORD = "123456"


class AuthRepository:

    def validate_credentials(self, username: str, password: str) -> bool:
        return username == ADMIN_USERNAME and password == ADMIN_PASSWORD
