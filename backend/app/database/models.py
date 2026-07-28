from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Float

from app.database.database import Base


class Player(Base):
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, index=True)

    player_id = Column(Integer, unique=True)

    name = Column(String)

    team = Column(String)

    position = Column(String)

    price = Column(Float)

    points = Column(Float)