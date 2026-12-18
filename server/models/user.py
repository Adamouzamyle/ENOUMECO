from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.sql import func

from core.database import Base


class User(Base):
    """Utilisateur de l'application."""

    __tablename__ = "users"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    username = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
    )

    password_hash = Column(
        String(255),
        nullable=False,
    )

    full_name = Column(
        String(100),
        nullable=False,
    )

    email = Column(
        String(100),
        unique=True,
        nullable=True,
        index=True,
    )

    role = Column(
        String(50),
        nullable=False,
        default="utilisateur",
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    last_login = Column(
        DateTime(timezone=True),
        nullable=True,
    )


    fonction = Column(
        String(100),
        nullable=True,
        default="",
    )

    def __repr__(self) -> str:
        return (
            f"<User "
            f"id={self.id} "
            f"username={self.username!r} "
            f"role={self.role!r}>"
        )

