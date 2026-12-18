from sqlalchemy import Boolean, Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship


from core.database import Base



class Classroom(Base):
    """Classe scolaire de l'établissement."""


    __tablename__ = "classes"


    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )


    nom = Column(
        String(100),
        nullable=False,
        index=True,
    )


    # MODIFICATION ICI : nullable=True
    category_id = Column(
        Integer,
        ForeignKey(
            "class_categories.id",
            ondelete="SET NULL",  # RESTRICT → SET NULL
        ),
        nullable=True,  # False → True
        index=True,
    )


    ordre = Column(
        Integer,
        default=0,
        nullable=False,
    )


    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )


    niveau = Column(
        String(1),
        nullable=True,
    )


    def __repr__(self) -> str:
        return f"<Classroom id={self.id} nom={self.nom!r}>"
