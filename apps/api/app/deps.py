"""Authentication dependencies for the routers."""

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.services.auth import decode_token

bearer = HTTPBearer(auto_error=False)
UNAUTHORIZED = {"WWW-Authenticate": "Bearer"}


async def current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> dict:
    if creds is None:
        raise HTTPException(401, "Not authenticated", headers=UNAUTHORIZED)
    claims = decode_token(creds.credentials)
    if claims is None:
        raise HTTPException(401, "Session expired or invalid", headers=UNAUTHORIZED)
    return claims


CurrentUser = Annotated[dict, Depends(current_user)]


async def require_operator(user: CurrentUser) -> dict:
    if user["role"] != "operator":
        raise HTTPException(403, "Operators only")
    return user


Operator = Annotated[dict, Depends(require_operator)]
