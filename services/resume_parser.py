"""
Resume parsing service for extracting text content from various file formats
"""

import os
import io
from typing import Dict, Optional
import PyPDF2
import docx
from pdfplumber import PDF
import streamlit as st
from utils.helpers import clean_text_for_database

class ResumeParser:
    """Service for parsing resumes and extracting text content"""
    
    def __init__(self):
        self.supported_formats = ['.pdf', '.doc', '.docx', '.txt']
    
    def extract_text_from_pdf(self, file_content: bytes) -> str:
        """
        Extract text from PDF file
        
        Args:
            file_content: PDF file content as bytes
            
        Returns:
            Extracted text content
        """
        try:
            # Try with pdfplumber first (better text extraction)
            with PDF(io.BytesIO(file_content)) as pdf:
                text = ""
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                
                if text.strip():
                    return clean_text_for_database(text)
            
            # Fallback to PyPDF2
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
            text = ""
            
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            
            return clean_text_for_database(text)
            
        except Exception as e:
            raise Exception(f"Error extracting text from PDF: {str(e)}")
    
    def extract_text_from_docx(self, file_content: bytes) -> str:
        """
        Extract text from DOCX file
        
        Args:
            file_content: DOCX file content as bytes
            
        Returns:
            Extracted text content
        """
        try:
            doc = docx.Document(io.BytesIO(file_content))
            text = ""
            
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + " "
                    text += "\n"
            
            return clean_text_for_database(text)
            
        except Exception as e:
            raise Exception(f"Error extracting text from DOCX: {str(e)}")
    
    def extract_text_from_txt(self, file_content: bytes) -> str:
        """
        Extract text from TXT file
        
        Args:
            file_content: TXT file content as bytes
            
        Returns:
            Extracted text content
        """
        try:
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'cp1252']
            
            for encoding in encodings:
                try:
                    text = file_content.decode(encoding)
                    return clean_text_for_database(text)
                except UnicodeDecodeError:
                    continue
            
            # If all encodings fail, use utf-8 with error handling
            text = file_content.decode('utf-8', errors='ignore')
            return clean_text_for_database(text)
            
        except Exception as e:
            raise Exception(f"Error extracting text from TXT: {str(e)}")
    
    def parse_resume(self, file_content: bytes, filename: str) -> Dict:
        """
        Parse resume and extract relevant information
        
        Args:
            file_content: File content as bytes
            filename: Original filename
            
        Returns:
            Dictionary with extracted information
        """
        file_ext = os.path.splitext(filename.lower())[1]
        
        if file_ext not in self.supported_formats:
            raise Exception(f"Unsupported file format: {file_ext}")
        
        try:
            # Extract text based on file type
            if file_ext == '.pdf':
                text_content = self.extract_text_from_pdf(file_content)
            elif file_ext == '.docx':
                text_content = self.extract_text_from_docx(file_content)
            elif file_ext in ['.doc']:
                # For .doc files, we'll treat them as text for now
                # In a production environment, you might want to use python-docx2txt or similar
                text_content = self.extract_text_from_txt(file_content)
            elif file_ext == '.txt':
                text_content = self.extract_text_from_txt(file_content)
            else:
                raise Exception(f"Handler not implemented for {file_ext}")
            
            # Basic information extraction
            extracted_info = {
                'filename': filename,
                'file_type': file_ext,
                'text_content': text_content,
                'text_length': len(text_content),
                'word_count': len(text_content.split()) if text_content else 0
            }
            
            # Extract basic contact information using simple patterns
            contact_info = self._extract_contact_info(text_content)
            extracted_info.update(contact_info)
            
            return extracted_info
            
        except Exception as e:
            raise Exception(f"Error parsing resume {filename}: {str(e)}")
    
    def _extract_contact_info(self, text: str) -> Dict:
        """
        Extract basic contact information from text
        
        Args:
            text: Resume text content
            
        Returns:
            Dictionary with extracted contact information
        """
        import re
        
        contact_info = {
            'email': None,
            'phone': None,
            'name': None
        }
        
        if not text:
            return contact_info
        
        # Extract email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_matches = re.findall(email_pattern, text)
        if email_matches:
            contact_info['email'] = email_matches[0]
        
        # Extract phone number (basic patterns)
        phone_patterns = [
            r'\b(?:\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b',
            r'\b\d{10}\b',
            r'\b\+\d{1,3}[-.\s]?\d{10}\b'
        ]
        
        for pattern in phone_patterns:
            phone_matches = re.findall(pattern, text)
            if phone_matches:
                if isinstance(phone_matches[0], tuple):
                    contact_info['phone'] = ''.join(phone_matches[0])
                else:
                    contact_info['phone'] = phone_matches[0]
                break
        
        # Extract name (simple heuristic - first line that looks like a name)
        lines = text.split('\n')
        for line in lines[:5]:  # Check first 5 lines
            line = line.strip()
            if line and len(line.split()) <= 4 and len(line) <= 50:
                # Simple check: if it contains letters and possibly spaces
                if re.match(r'^[A-Za-z\s.-]+$', line) and not '@' in line:
                    contact_info['name'] = line
                    break
        
        return contact_info
    
    def batch_parse_resumes(self, uploaded_files: list) -> list:
        """
        Parse multiple resume files
        
        Args:
            uploaded_files: List of uploaded file objects
            
        Returns:
            List of parsed resume data
        """
        parsed_resumes = []
        
        for uploaded_file in uploaded_files:
            try:
                file_content = uploaded_file.read()
                # Reset file pointer for potential re-use
                uploaded_file.seek(0)
                
                parsed_data = self.parse_resume(file_content, uploaded_file.name)
                parsed_resumes.append(parsed_data)
                
            except Exception as e:
                # Add error information for failed parsing
                parsed_resumes.append({
                    'filename': uploaded_file.name,
                    'error': str(e),
                    'text_content': '',
                    'parsing_failed': True
                })
        
        return parsed_resumes

# Create global instance
resume_parser = ResumeParser()
