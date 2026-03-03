from __future__ import annotations

from fastapi import APIRouter, Request, HTTPException, status
from pydantic import BaseModel

from server.adapters.auth_controller import AuthController

router = APIRouter(prefix="/auth", tags=["auth"])


class SignInBody(BaseModel):
    username: str
    password: str


def _controller(request: Request) -> AuthController:
    return request.app.state.auth_controller


@router.post(
    "/signin",
    summary="Sign in",
    description="Authenticate with username and password. Returns a JWT access token.",
)
def signin(
    request: Request,
    body: SignInBody,
):
    c = _controller(request)
    result = c.sign_in(body.username, body.password)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    return {"access_token": result.access_token, "token_type": result.token_type}
