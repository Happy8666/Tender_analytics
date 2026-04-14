from sqlalchemy import Column, Integer, String, DateTime, JSON
from sqlalchemy.sql import func
from .database import Base

class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, default="unknown")
    query = Column(String)
    results_count = Column(Integer)
    status = Column(String)  # completed, in_progress, failed
    response_data = Column(JSON, nullable=True) # Хранение сырого JSON-ответа
    created_at = Column(DateTime(timezone=True), server_default=func.now())
