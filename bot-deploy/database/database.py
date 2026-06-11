"""Database session management for invite tracking."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from bot.config import Config
from database.models import Base


class InviteDatabase:
    """Small SQLAlchemy database wrapper used by the invite tracker."""

    def __init__(self, database_url: str | None = None):
        self.database_url = database_url or Config.DATABASE_URL

        if self.database_url.startswith("sqlite"):
            self.engine = create_engine(
                self.database_url,
                connect_args={"check_same_thread": False},
                pool_pre_ping=True,
            )
        else:
            self.engine = create_engine(self.database_url, pool_pre_ping=True)

        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
            expire_on_commit=False,
        )

    def create_tables(self):
        Base.metadata.create_all(bind=self.engine)

    def get_session(self):
        return self.SessionLocal()


invite_db = InviteDatabase()
