from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Float

from database import Base


class Download(Base):
    __tablename__ = "downloads"

    id = Column(Integer, primary_key=True, index=True)

    # Public-facing unique id (UUID string) — used by the frontend to poll
    # progress and to reference a specific download, instead of relying on
    # the autoincrement primary key.
    download_id = Column(String, unique=True, index=True, nullable=False)

    title = Column(String, default="Unknown title")
    url = Column(String, nullable=False)
    format_id = Column(String)
    resolution = Column(String, default="-")
    ext = Column(String, default="-")

    file_path = Column(String, default="")

    # queued | starting | downloading | finished | error | cancelled
    status = Column(String, default="queued")

    progress = Column(Float, default=0)
    speed = Column(String, default="-")
    eta = Column(String, default="-")

    error_message = Column(String, default="")

    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
