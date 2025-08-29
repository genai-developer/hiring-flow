"""
AI service for JD generation and resume ranking using OpenAI
"""

import os
import json
from typing import Dict, List, Optional
from openai import OpenAI

# Initialize OpenAI client
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    print("Warning: OPENAI_API_KEY environment variable not set. AI features will not work.")
    client = None
else:
    client = OpenAI(api_key=OPENAI_API_KEY)

DEFAULT_MODEL = "gpt-4-turbo-preview"

class AIService:
    """Service class for AI-powered recruitment features"""
    
    def __init__(self):
        self.client = client
        self.model = DEFAULT_MODEL
    
    def generate_job_description(self, job_data: Dict) -> str:
        """Generate job description using OpenAI"""
        if not self.client:
            raise Exception("OpenAI API key not configured. Please set OPENAI_API_KEY environment variable.")
        
        try:
            prompt = f"""
            Generate a comprehensive and professional job description based on the following details:
            
            Job Title: {job_data.get('job_title', '')}
            Job Type: {job_data.get('job_type', '')}
            Department: {job_data.get('department', '')}
            
            Job Description: {job_data.get('job_description', '')}
            Job Requirements: {job_data.get('job_requirements', '')}
            Roles and Responsibilities: {job_data.get('roles_responsibilities', '')}
            Criteria: {job_data.get('criteria', '')}
            
            Please create a well-structured, professional job description that includes:
            1. Company overview (use a generic professional company description)
            2. Position summary
            3. Key responsibilities
            4. Required qualifications
            5. Preferred qualifications
            6. What we offer (generic benefits)
            7. How to apply
            
            Make it engaging and professional while maintaining all the provided information.
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert recruitment consultant who creates professional job descriptions."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=0.7
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            raise Exception(f"Error generating job description: {str(e)}")
    
    def rank_resume(self, resume_content: str, job_data: Dict, criteria: Optional[Dict] = None) -> Dict:
        """Rank resume using OpenAI"""
        if not self.client:
            return {
                "overall_score": 0,
                "skill_match": 0,
                "experience_match": 0,
                "education_match": 0,
                "cultural_fit": 0,
                "strengths": [],
                "weaknesses": ["OpenAI API key not configured"],
                "recommendation": "NOT_RECOMMENDED",
                "summary": "AI ranking unavailable - API key not configured"
            }
        
        try:
            criteria_text = ""
            if criteria:
                criteria_text = f"Additional Criteria: {json.dumps(criteria, indent=2)}"
            
            prompt = f"""
            Analyze this resume against the job requirements and provide a detailed assessment.
            
            JOB DETAILS:
            Title: {job_data.get('job_title', '')}
            Department: {job_data.get('department', '')}
            Requirements: {job_data.get('job_requirements', '')}
            Responsibilities: {job_data.get('roles_responsibilities', '')}
            {criteria_text}
            
            RESUME CONTENT:
            {resume_content}
            
            Provide a detailed assessment in JSON format with:
            - overall_score (0-100)
            - skill_match (0-100)
            - experience_match (0-100)
            - education_match (0-100)
            - cultural_fit (0-100)
            - strengths (list of key strengths)
            - weaknesses (list of areas for improvement)
            - recommendation (HIGHLY_RECOMMENDED/RECOMMENDED/CONSIDER/NOT_RECOMMENDED)
            - summary (brief assessment)
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert recruitment consultant who evaluates resumes. Provide responses in JSON format."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.3
            )
            
            # Parse JSON response
            try:
                result = json.loads(response.choices[0].message.content)
                return result
            except json.JSONDecodeError:
                return {
                    "overall_score": 50,
                    "skill_match": 50,
                    "experience_match": 50,
                    "education_match": 50,
                    "cultural_fit": 50,
                    "strengths": ["Unable to parse detailed analysis"],
                    "weaknesses": ["Resume analysis failed"],
                    "recommendation": "CONSIDER",
                    "summary": "Unable to complete detailed analysis. Manual review recommended."
                }
            
        except Exception as e:
            return {
                "overall_score": 0,
                "skill_match": 0,
                "experience_match": 0,
                "education_match": 0,
                "cultural_fit": 0,
                "strengths": [],
                "weaknesses": [f"Analysis error: {str(e)}"],
                "recommendation": "NOT_RECOMMENDED",
                "summary": "Error occurred during resume analysis"
            }

# Create global instance
ai_service = AIService()
