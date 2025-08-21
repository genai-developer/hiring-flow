"""
Email service for candidate communication
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict
from datetime import datetime

class EmailService:
    """Service for sending emails to candidates"""
    
    def __init__(self):
        # Email configuration - using environment variables
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.email_user = os.getenv("EMAIL_USER", "")
        self.email_password = os.getenv("EMAIL_PASSWORD", "")
        self.from_email = os.getenv("FROM_EMAIL", self.email_user)
        self.company_name = os.getenv("COMPANY_NAME", "Your Company")
    
    def send_email(self, to_email: str, subject: str, body: str, is_html: bool = False) -> bool:
        """
        Send email to a single recipient
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            body: Email body content
            is_html: Whether body is HTML content
            
        Returns:
            True if email sent successfully, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = self.from_email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add body
            if is_html:
                msg.attach(MIMEText(body, 'html'))
            else:
                msg.attach(MIMEText(body, 'plain'))
            
            # Connect to server and send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                if self.email_user and self.email_password:
                    server.login(self.email_user, self.email_password)
                
                server.send_message(msg)
            
            return True
            
        except Exception as e:
            print(f"Error sending email to {to_email}: {str(e)}")
            return False
    
    def send_bulk_emails(self, recipients: List[str], subject: str, body: str, is_html: bool = False) -> Dict:
        """
        Send emails to multiple recipients
        
        Args:
            recipients: List of email addresses
            subject: Email subject
            body: Email body content
            is_html: Whether body is HTML content
            
        Returns:
            Dictionary with success/failure counts and details
        """
        results = {
            'total': len(recipients),
            'success': 0,
            'failed': 0,
            'failed_emails': []
        }
        
        for email in recipients:
            if self.send_email(email, subject, body, is_html):
                results['success'] += 1
            else:
                results['failed'] += 1
                results['failed_emails'].append(email)
        
        return results
    
    def create_invitation_email(self, candidate_name: str, job_title: str, company_name: str = None) -> tuple:
        """
        Create invitation email content
        
        Args:
            candidate_name: Name of the candidate
            job_title: Job title for the position
            company_name: Company name (optional)
            
        Returns:
            Tuple of (subject, body)
        """
        company = company_name or self.company_name
        
        subject = f"Opportunity at {company} - {job_title}"
        
        body = f"""
Dear {candidate_name},

We hope this email finds you well.

We have reviewed your resume and are impressed with your background and experience. We would like to invite you to discuss a potential opportunity for the {job_title} position at {company}.

Based on your qualifications, we believe you could be a great fit for our team. We would love to learn more about your experience and discuss how this role aligns with your career goals.

Next Steps:
- We will be in touch shortly to schedule an initial interview
- Please feel free to reach out if you have any questions about the role
- We look forward to hearing from you

Thank you for your interest in joining our team.

Best regards,
{company} Recruitment Team

---
This is an automated message from our recruitment system.
"""
        
        return subject, body
    
    def create_rejection_email(self, candidate_name: str, job_title: str, company_name: str = None) -> tuple:
        """
        Create rejection email content
        
        Args:
            candidate_name: Name of the candidate
            job_title: Job title for the position
            company_name: Company name (optional)
            
        Returns:
            Tuple of (subject, body)
        """
        company = company_name or self.company_name
        
        subject = f"Update on your application - {job_title} at {company}"
        
        body = f"""
Dear {candidate_name},

Thank you for your interest in the {job_title} position at {company} and for taking the time to submit your application.

After careful consideration of all applications, we have decided to move forward with other candidates whose experience more closely matches our current requirements.

We appreciate the time and effort you put into your application. Your background is impressive, and we encourage you to apply for future opportunities that align with your skills and experience.

We wish you the best of luck in your job search and future endeavors.

Best regards,
{company} Recruitment Team

---
This is an automated message from our recruitment system.
"""
        
        return subject, body
    
    def create_interview_invitation_email(self, candidate_name: str, job_title: str, interview_details: Dict, company_name: str = None) -> tuple:
        """
        Create interview invitation email content
        
        Args:
            candidate_name: Name of the candidate
            job_title: Job title for the position
            interview_details: Dictionary with interview details
            company_name: Company name (optional)
            
        Returns:
            Tuple of (subject, body)
        """
        company = company_name or self.company_name
        
        subject = f"Interview Invitation - {job_title} at {company}"
        
        # Extract interview details
        date_time = interview_details.get('datetime', 'TBD')
        location = interview_details.get('location', 'TBD')
        interviewer = interview_details.get('interviewer', 'Hiring Team')
        duration = interview_details.get('duration', '45-60 minutes')
        
        body = f"""
Dear {candidate_name},

Congratulations! We are pleased to invite you for an interview for the {job_title} position at {company}.

Interview Details:
- Date & Time: {date_time}
- Duration: {duration}
- Location: {location}
- Interviewer: {interviewer}

What to Expect:
- Discussion about your experience and background
- Overview of the role and team
- Opportunity for you to ask questions
- Next steps in the process

Please confirm your availability for this interview by replying to this email. If the proposed time doesn't work for you, please let us know your preferred alternatives.

We look forward to meeting you and learning more about your experience.

Best regards,
{company} Recruitment Team

---
This is an automated message from our recruitment system.
"""
        
        return subject, body

# Create global instance
email_service = EmailService()
