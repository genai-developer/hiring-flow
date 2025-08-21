"""
Database models for the recruitment management system
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Float, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class Position(Base):
    """Model for job positions"""
    __tablename__ = 'positions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_title = Column(String(200), nullable=False)
    job_description = Column(Text, nullable=False)
    job_requirements = Column(Text, nullable=False)
    roles_responsibilities = Column(Text, nullable=False)
    job_type = Column(String(50), nullable=False)  # permanent, contract, part-time
    department = Column(String(100), nullable=False)
    criteria = Column(JSON, nullable=True)  # Store criteria as JSON
    generated_jd = Column(Text, nullable=True)  # AI-generated JD
    status = Column(String(20), default='active')  # active, closed
    created_at = Column(DateTime, default=datetime.utcnow)
    closed_at = Column(DateTime, nullable=True)
    
    # Relationship with candidates
    candidates = relationship("Candidate", back_populates="position", cascade="all, delete-orphan")

class Candidate(Base):
    """Model for candidates"""
    __tablename__ = 'candidates'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    position_id = Column(Integer, ForeignKey('positions.id'), nullable=False)
    name = Column(String(200), nullable=False)
    email = Column(String(200), nullable=False)
    phone = Column(String(20), nullable=True)
    resume_filename = Column(String(300), nullable=False)
    resume_content = Column(Text, nullable=True)  # Extracted text content
    ranking_score = Column(Float, nullable=True)  # AI-generated ranking score
    ranking_details = Column(JSON, nullable=True)  # Detailed ranking breakdown
    status = Column(String(50), default='uploaded')  # uploaded, shortlisted, interviewed, selected, rejected
    batch_number = Column(Integer, default=1)  # For tracking upload batches
    email_sent = Column(Boolean, default=False)
    interview_feedback = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship with position
    position = relationship("Position", back_populates="candidates")

class EmailLog(Base):
    """Model for tracking email communications"""
    __tablename__ = 'email_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_id = Column(Integer, ForeignKey('candidates.id'), nullable=False)
    email_type = Column(String(50), nullable=False)  # invitation, rejection, etc.
    subject = Column(String(300), nullable=False)
    content = Column(Text, nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(20), default='sent')  # sent, failed
