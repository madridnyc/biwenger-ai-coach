from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.database.database import get_db
from app.models.league import League
from app.models.league_member import LeagueMember
from app.models.user import User


def get_owned_league_member(
    league_member_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeagueMember:
    """
    Devuelve el miembro de liga solicitado cuando pertenece
    al usuario autenticado.

    Los superusuarios pueden acceder a cualquier miembro.
    """

    return ensure_owned_league_member(
        db=db,
        league_member_id=league_member_id,
        current_user=current_user,
    )


def ensure_owned_league_member(
    *,
    db: Session,
    league_member_id: int,
    current_user: User,
) -> LeagueMember:
    league_member = db.get(
        LeagueMember,
        league_member_id,
    )

    if league_member is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miembro de liga no encontrado.",
        )

    if (
        not current_user.is_superuser
        and league_member.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes acceso a este miembro de liga.",
        )

    return league_member


def get_accessible_league(
    league_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> League:
    """
    Devuelve una liga cuando el usuario autenticado pertenece a ella.

    Los superusuarios pueden acceder a cualquier liga.
    """

    return ensure_accessible_league(
        db=db,
        league_id=league_id,
        current_user=current_user,
    )


def ensure_accessible_league(
    *,
    db: Session,
    league_id: int,
    current_user: User,
) -> League:
    league = db.get(
        League,
        league_id,
    )

    if league is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Liga no encontrada.",
        )

    if current_user.is_superuser:
        return league

    membership = (
        db.query(LeagueMember)
        .filter(
            LeagueMember.league_id == league_id,
            LeagueMember.user_id == current_user.id,
        )
        .first()
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes acceso a esta liga.",
        )

    return league
