# Recruitment Management System

## Overview

A comprehensive AI-powered recruitment management system built with Streamlit that streamlines the entire hiring process from job posting to candidate selection. The system features intelligent job description generation using Anthropic's Claude AI, automated resume parsing and ranking, candidate tracking, and communication management. It provides recruiters with a centralized platform to manage positions, evaluate candidates, and track the complete recruitment lifecycle.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

**Frontend Framework**
- Built with Streamlit for rapid development and intuitive user interface
- Multi-page architecture with sidebar navigation (Open Position, Openings, History)
- Real-time data updates and interactive components for seamless user experience

**Backend Architecture**
- Python-based service layer with modular design
- SQLAlchemy ORM for database abstraction and management
- Service-oriented architecture with dedicated modules for AI, email, PDF generation, and resume parsing
- Session-based database connections with proper resource management

**Database Design**
- SQLite for development (configurable to PostgreSQL via DATABASE_URL environment variable)
- Two main entities: Position and Candidate with one-to-many relationship
- JSON columns for flexible storage of criteria and ranking details
- Timestamp tracking for audit trails and workflow management

**AI Integration**
- Anthropic Claude API (claude-sonnet-4-20250514) for job description generation and resume ranking
- Structured prompts for consistent AI outputs
- Error handling and fallback mechanisms for AI service reliability

**File Processing**
- Multi-format resume parsing (PDF, DOC, DOCX, TXT)
- PDF generation using ReportLab for professional job descriptions
- File validation and size limits for security

**Email Communication**
- SMTP-based email service for candidate communication
- Template-based email generation with HTML/plain text support
- Email tracking and logging capabilities

**Data Management**
- Batch processing for candidate uploads
- Status tracking throughout recruitment pipeline
- Pagination and filtering for large datasets
- Export capabilities for reporting and analysis

## External Dependencies

**AI Services**
- Anthropic Claude API for natural language processing and content generation
- Requires ANTHROPIC_API_KEY environment variable

**Email Infrastructure**
- SMTP server configuration (defaults to Gmail)
- Environment variables: SMTP_SERVER, SMTP_PORT, EMAIL_USER, EMAIL_PASSWORD
- Company branding via COMPANY_NAME environment variable

**Python Libraries**
- Streamlit for web application framework
- SQLAlchemy for database ORM and management
- PyPDF2 and pdfplumber for PDF text extraction
- python-docx for Microsoft Word document processing
- ReportLab for PDF generation and formatting
- pandas for data manipulation and analysis

**Database Options**
- SQLite for local development and testing
- PostgreSQL support via DATABASE_URL environment variable for production
- Configurable database backend through connection string

**File Storage**
- Local file system for resume storage
- Configurable upload limits and file type restrictions
- Support for multiple document formats with validation