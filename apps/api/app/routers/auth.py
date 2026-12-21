from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.db import Session
from app.deps import CurrentUser
from app.models import User
from app.services.auth import create_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


@router.post("/login")
async def login(body: LoginIn, s: Session):
    user = await s.scalar(select(User).where(User.email == body.email.strip().lower()))
    # Argon2 is CPU-heavy and synchronous: keep it off the event loop
    valid = await run_in_threadpool(
        verify_password, user.password_hash if user else None, body.password
    )
    if not valid or user is None:
        raise HTTPException(401, "Invalid email or password")
    token, expires = create_token(user.email, user.role)
    return {"token": token, "email": user.email, "role": user.role, "expiresAt": expires}


@router.get("/me")
async def me(user: CurrentUser):
    return {"email": user["sub"], "role": user["role"]}
