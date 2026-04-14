# backend/app/models/contractor.py
from sqlalchemy import Column, Integer, String, Float, JSON, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.database import Base


class Contractor(Base):
    __tablename__ = "contractors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    inn = Column(String(12), unique=True, index=True, nullable=True)
    ogrn = Column(String(15), nullable=True)
    name = Column(String(500), nullable=False)
    short_name = Column(String(300), nullable=True)
    legal_address = Column(Text, nullable=True)
    actual_address = Column(Text, nullable=True)

    # Руководство
    director_name = Column(String(300), nullable=True)
    director_inn = Column(String(12), nullable=True)

    # Финансовые данные
    revenue = Column(Float, nullable=True)  # Выручка
    profit = Column(Float, nullable=True)  # Прибыль
    authorized_capital = Column(Float, nullable=True)  # Уставный капитал
    employees_count = Column(Integer, nullable=True)

    # Статус
    status = Column(String(50), default="active")  # active, liquidated, reorganizing
    registration_date = Column(DateTime, nullable=True)
    okved_main = Column(String(10), nullable=True)
    okved_description = Column(Text, nullable=True)

    # AI-оценки
    reliability_score = Column(Float, nullable=True)  # 0-100
    risk_level = Column(String(20), nullable=True)  # low, medium, high, critical
    ai_summary = Column(Text, nullable=True)

    # Метаданные
    raw_data = Column(JSON, nullable=True)  # Сырые данные из источников
    data_sources = Column(JSON, nullable=True)  # Откуда собраны данные
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relations
    tender_history = relationship("TenderHistory", back_populates="contractor")
    court_cases = relationship("CourtCase", back_populates="contractor")
    reviews = relationship("ContractorReview", back_populates="contractor")


class TenderHistory(Base):
    __tablename__ = "tender_history"

    id = Column(Integer, primary_key=True)
    contractor_id = Column(Integer, ForeignKey("contractors.id"))
    tender_number = Column(String(100))
    tender_name = Column(Text)
    customer = Column(String(500))
    price = Column(Float)
    status = Column(String(50))  # won, lost, participated
    date = Column(DateTime)
    source_url = Column(Text)

    contractor = relationship("Contractor", back_populates="tender_history")


class CourtCase(Base):
    __tablename__ = "court_cases"

    id = Column(Integer, primary_key=True)
    contractor_id = Column(Integer, ForeignKey("contractors.id"))
    case_number = Column(String(100))
    court_name = Column(String(500))
    role = Column(String(50))  # plaintiff, defendant
    amount = Column(Float, nullable=True)
    status = Column(String(50))
    description = Column(Text)
    date = Column(DateTime)

    contractor = relationship("Contractor", back_populates="court_cases")


class ContractorReview(Base):
    __tablename__ = "contractor_reviews"

    id = Column(Integer, primary_key=True)
    contractor_id = Column(Integer, ForeignKey("contractors.id"))
    source = Column(String(200))
    rating = Column(Float, nullable=True)
    text = Column(Text)
    date = Column(DateTime)

    contractor = relationship("Contractor", back_populates="reviews")


class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=True)
    query = Column(Text, nullable=False)
    interpreted_query = Column(Text)  # Как LLM понял запрос
    filters = Column(JSON)  # Извлечённые фильтры
    results_count = Column(Integer)
    results = Column(JSON)  # ID найденных контрагентов
    feedback = Column(String(20), nullable=True)  # helpful, not_helpful
    created_at = Column(DateTime, default=datetime.utcnow)