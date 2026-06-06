from sqlalchemy import Column, String, Text, Float, Integer, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship, DeclarativeBase
from sqlalchemy.sql import func
import uuid


def generate_uuid():
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=generate_uuid)
    filename = Column(String(500), nullable=False)
    doc_type = Column(String(100))  # policy, regulation, kyc, customer_profile
    file_path = Column(String(1000))
    chunk_count = Column(Integer, default=0)
    status = Column(String(50), default="processing")  # processing, ready, failed
    uploaded_at = Column(DateTime, server_default=func.now())
    metadata_ = Column("metadata", JSON, default=dict)


class Query(Base):
    __tablename__ = "queries"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_question = Column(Text, nullable=False)
    session_id = Column(String(100))
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    created_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime)
    metadata_ = Column("metadata", JSON, default=dict)
    agent_results = relationship("AgentResult", back_populates="query", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="query", uselist=False)


class AgentResult(Base):
    __tablename__ = "agent_results"

    id = Column(String, primary_key=True, default=generate_uuid)
    query_id = Column(String, ForeignKey("queries.id"), nullable=False)
    agent_name = Column(String(100), nullable=False)
    agent_output = Column(Text)
    retrieved_chunks = Column(JSON, default=list)
    execution_time_ms = Column(Float)
    token_usage = Column(JSON, default=dict)
    created_at = Column(DateTime, server_default=func.now())
    query = relationship("Query", back_populates="agent_results")


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(String, primary_key=True, default=generate_uuid)
    query_id = Column(String, ForeignKey("queries.id"), nullable=False)
    rating = Column(Integer)  # 1-5
    helpful = Column(Boolean)
    comment = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    query = relationship("Query", back_populates="feedback")


class CustomerProfile(Base):
    __tablename__ = "customer_profiles"

    id = Column(String, primary_key=True, default=generate_uuid)
    customer_id = Column(String(100), unique=True)
    name = Column(String(500))
    credit_score = Column(Integer)
    annual_income = Column(Float)
    existing_loans = Column(Float, default=0.0)
    employment_type = Column(String(100))
    years_in_business = Column(Integer)
    industry = Column(String(200))
    kyc_status = Column(String(50), default="pending")
    aml_status = Column(String(50), default="clear")
    risk_rating = Column(String(50))
    profile_data = Column(JSON, default=dict)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
