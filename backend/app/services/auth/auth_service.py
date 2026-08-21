from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest


class AuthService:
    def register_user(
        self,
        db: Session,
        data: RegisterRequest,
    ) -> tuple[User | None, str | None]:
        normalized_username = data.username.strip()
        normalized_email = str(data.email).strip().lower()

        existing_user = (
            db.query(User)
            .filter(
                or_(
                    User.username == normalized_username,
                    User.email == normalized_email,
                )
            )
            .first()
        )

        if existing_user is not None:
            if existing_user.username == normalized_username:
                return None, "El nombre de usuario ya está registrado."

            return None, "El correo electrónico ya está registrado."

        user = User(
            username=normalized_username,
            email=normalized_email,
            hashed_password=hash_password(data.password),
            is_active=True,
            is_superuser=False,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return user, None

    def authenticate_user(
        self,
        db: Session,
        data: LoginRequest,
    ) -> tuple[User | None, str | None]:
        normalized_email = str(data.email).strip().lower()

        user = (
            db.query(User)
            .filter(User.email == normalized_email)
            .first()
        )

        if user is None:
            return None, "Credenciales incorrectas."

        if not verify_password(
            data.password,
            user.hashed_password,
        ):
            return None, "Credenciales incorrectas."

        if not user.is_active:
            return None, "El usuario está desactivado."

        return user, None

    @staticmethod
    def create_token(
        user: User,
    ) -> str:
        return create_access_token(
            subject=str(user.id),
        )