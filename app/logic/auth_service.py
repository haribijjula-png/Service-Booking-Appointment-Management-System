from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, UnauthorizedException, NotFoundException
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserRegister, UserLogin, UserProfileUpdate, ChangePasswordRequest
from jose import JWTError


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UserRepository(db)

    def register(self, payload: UserRegister) -> User:
        if self.repo.get_by_email(payload.email):
            raise ConflictException("An account with this email already exists")

        user = User(
            full_name=payload.full_name,
            email=payload.email,
            phone=payload.phone,
            hashed_password=hash_password(payload.password),
            role=payload.role,
        )
        return self.repo.create(user)

    def login(self, payload: UserLogin) -> dict:
        user = self.repo.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise UnauthorizedException("Incorrect email or password")
        if not user.is_active:
            raise UnauthorizedException("Account is inactive")

        access_token = create_access_token(subject=user.id, role=user.role.value)
        refresh_token = create_refresh_token(subject=user.id)
        return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}

    def refresh(self, refresh_token: str) -> dict:
        try:
            payload = decode_token(refresh_token)
            if payload.get("type") != "refresh":
                raise UnauthorizedException("Invalid refresh token")
        except JWTError:
            raise UnauthorizedException("Invalid or expired refresh token")

        user = self.repo.get(payload.get("sub"))
        if not user or not user.is_active:
            raise UnauthorizedException("Invalid refresh token")

        access_token = create_access_token(subject=user.id, role=user.role.value)
        new_refresh_token = create_refresh_token(subject=user.id)
        return {"access_token": access_token, "refresh_token": new_refresh_token, "token_type": "bearer"}

    def update_profile(self, user: User, payload: UserProfileUpdate) -> User:
        data = payload.model_dump(exclude_unset=True)
        return self.repo.update(user, data)

    def change_password(self, user: User, payload: ChangePasswordRequest) -> None:
        if not verify_password(payload.current_password, user.hashed_password):
            raise UnauthorizedException("Current password is incorrect")
        self.repo.update(user, {"hashed_password": hash_password(payload.new_password)})
