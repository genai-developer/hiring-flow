"""
AI service for JD generation and resume ranking using OpenAI GPT
"""

import os
import json
from typing import Dict, List, Optional
from openai import OpenAI

# the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
# do not change this unless explicitly requested by the user
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    print("Warning: OPENAI_API_KEY environment variable not set. AI features will not work.")
    client = None
else:
    client = OpenAI(api_key=OPENAI_API_KEY)

DEFAULT_MODEL_STR = "gpt-4o"

class AIService:
    """Service class for AI-powered recruitment features"""
    
    def __init__(self):
        self.client = client
        self.model = DEFAULT_MODEL_STR
    
    def generate_job_description(self, job_data: Dict) -> str:
        """
        Generate a comprehensive job description using AI
        
        Args:
            job_data: Dictionary containing job details
            
        Returns:
            Generated job description as string
        """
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
            1. Company overview (you can use a generic professional company description)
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
                max_tokens=2000,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            return response.choices[0].message.content or "No job description generated"
            
        except Exception as e:
            raise Exception(f"Error generating job description: {str(e)}")
    
    def rank_resume(self, resume_content: str, job_data: Dict, criteria: Optional[Dict] = None) -> Dict:
        """
        Rank a resume against job requirements using AI
        
        Args:
            resume_content: Extracted text content from resume
            job_data: Job details including requirements
            criteria: Additional ranking criteria
            
        Returns:
            Dictionary with ranking score and detailed breakdown
        """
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
            Analyze and rank this resume against the job requirements. Provide a detailed assessment.
            
            JOB DETAILS:
            Title: {job_data.get('job_title', '')}
            Department: {job_data.get('department', '')}
            Requirements: {job_data.get('job_requirements', '')}
            Responsibilities: {job_data.get('roles_responsibilities', '')}
            {criteria_text}
            
            RESUME CONTENT:
            {resume_content}
            
            Please provide a JSON response with the following structure:
            {{
                "overall_score": <number between 0-100>,
                "skill_match": <number between 0-100>,
                "experience_match": <number between 0-100>,
                "education_match": <number between 0-100>,
                "cultural_fit": <number between 0-100>,
                "strengths": ["list", "of", "key", "strengths"],
                "weaknesses": ["list", "of", "areas", "for", "improvement"],
                "recommendation": "HIGHLY_RECOMMENDED | RECOMMENDED | CONSIDER | NOT_RECOMMENDED",
                "summary": "Brief summary of the assessment"
            }}
            
            Base your scoring on relevance to the job requirements and provide actionable insights.
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=1500,
                messages=[
                    {"role": "system", "content": "You are a recruitment expert. Analyze resumes and provide structured JSON responses for candidate evaluation."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            
            # Parse the JSON response
            response_text = response.choices[0].message.content
            
            # Extract JSON from the response
            try:
                if response_text:
                    ranking_data = json.loads(response_text)
                else:
                    raise json.JSONDecodeError("Empty response", "", 0)
                
                # Validate required fields
                required_fields = ['overall_score', 'skill_match', 'experience_match', 'education_match']
                for field in required_fields:
                    if field not in ranking_data:
                        ranking_data[field] = 0
                
                return ranking_data
                
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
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
            # Return default scoring on error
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
    
    def batch_rank_resumes(self, resumes_data: List[Dict], job_data: Dict, criteria: Optional[Dict] = None) -> List[Dict]:
        """
        Rank multiple resumes efficiently
        
        Args:
            resumes_data: List of resume data dictionaries
            job_data: Job details
            criteria: Additional ranking criteria
            
        Returns:
            List of ranking results
        """
        results = []
        
        for resume_data in resumes_data:
            ranking = self.rank_resume(
                resume_data.get('content', ''),
                job_data,
                criteria or {}
            )
            ranking['candidate_id'] = resume_data.get('candidate_id')
            ranking['filename'] = resume_data.get('filename')
            results.append(ranking)
        
        # Sort by overall score (highest first)
        results.sort(key=lambda x: x.get('overall_score', 0), reverse=True)
        
        return results

# Create global instance
ai_service = AIService()
