"""
Reusable FastAPI dependencies: current user resolution and role-based access control.
"""
from typing import Iterable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User, UserRole

# HTTPBearer gives Swagger's "Authorize" dialog a single "Value" field for the
# raw JWT (e.g. "eyJhbGciOi...") instead of OAuth2PasswordBearer's
# username/password form, since this API issues tokens via a JSON /auth/login
# endpoint rather than the OAuth2 password grant.
bearer_scheme = HTTPBearer(auto_error=True)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token = credentials.credentials
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise credentials_exception
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive")
    return user


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user


class RoleChecker:
    """Dependency factory for role-based access control.

    Usage: Depends(RoleChecker([UserRole.ADMIN, UserRole.PROVIDER]))
    """

    def __init__(self, allowed_roles: Iterable[UserRole]):
        self.allowed_roles = set(allowed_roles)

    def __call__(self, current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation not permitted for role '{current_user.role.value}'",
            )
        return current_user


require_admin = RoleChecker([UserRole.ADMIN])
require_provider = RoleChecker([UserRole.PROVIDER])
require_customer = RoleChecker([UserRole.CUSTOMER])
require_admin_or_provider = RoleChecker([UserRole.ADMIN, UserRole.PROVIDER])
require_any_role = RoleChecker([UserRole.ADMIN, UserRole.PROVIDER, UserRole.CUSTOMER])


class PaginationParams:
    def __init__(self, page: int = 1, page_size: int = 10):
        from app.core.config import settings

        if page < 1:
            page = 1
        if page_size < 1:
            page_size = settings.DEFAULT_PAGE_SIZE
        if page_size > settings.MAX_PAGE_SIZE:
            page_size = settings.MAX_PAGE_SIZE
        self.page = page
        self.page_size = page_size
        self.offset = (page - 1) * page_size
        self.limit = page_size