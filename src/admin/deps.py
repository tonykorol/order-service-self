from fastapi import Header, HTTPException
from starlette.status import HTTP_403_FORBIDDEN

from src.config import settings


async def verify_admin_secret(x_admin_secret: str | None = Header(default=None, alias="X-Admin-Secret")) -> None:
    if not x_admin_secret or x_admin_secret != settings.ADMIN_SECRET:
        raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="Invalid admin secret")
