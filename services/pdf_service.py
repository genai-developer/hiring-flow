"""
PDF generation and processing service
"""

import os
import io
from typing import Dict
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from datetime import datetime

class PDFService:
    """Service for PDF generation and processing"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._create_custom_styles()
    
    def _create_custom_styles(self):
        """Create custom paragraph styles"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=18,
            spaceAfter=20,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            spaceBefore=12,
            textColor=colors.darkblue
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['Normal'],
            fontSize=11,
            spaceAfter=6,
            alignment=TA_JUSTIFY
        ))
    
    def generate_jd_pdf(self, job_data: Dict, generated_jd: str) -> bytes:
        """
        Generate a PDF for the job description
        
        Args:
            job_data: Job details
            generated_jd: AI-generated job description
            
        Returns:
            PDF content as bytes
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        # Build the PDF content
        story = []
        
        # Title
        title = Paragraph(f"Job Description: {job_data.get('job_title', 'N/A')}", self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 20))
        
        # Job details table
        job_details = [
            ['Job Title:', job_data.get('job_title', 'N/A')],
            ['Department:', job_data.get('department', 'N/A')],
            ['Job Type:', job_data.get('job_type', 'N/A')],
            ['Posted Date:', datetime.now().strftime('%B %d, %Y')]
        ]
        
        table = Table(job_details, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(table)
        story.append(Spacer(1, 20))
        
        # Generated job description
        jd_heading = Paragraph("Job Description", self.styles['CustomHeading'])
        story.append(jd_heading)
        
        # Split the generated JD into paragraphs and add them
        jd_paragraphs = generated_jd.split('\n\n')
        for para in jd_paragraphs:
            if para.strip():
                formatted_para = Paragraph(para.strip(), self.styles['CustomBody'])
                story.append(formatted_para)
                story.append(Spacer(1, 6))
        
        # Footer
        story.append(Spacer(1, 30))
        footer = Paragraph(
            f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
            self.styles['Normal']
        )
        story.append(footer)
        
        # Build PDF
        doc.build(story)
        
        # Get PDF bytes
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        return pdf_bytes
    
    def generate_candidate_report_pdf(self, position_data: Dict, candidates_data: list) -> bytes:
        """
        Generate a PDF report for candidates in a position
        
        Args:
            position_data: Position details
            candidates_data: List of candidate data
            
        Returns:
            PDF content as bytes
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        story = []
        
        # Title
        title = Paragraph(f"Candidate Report: {position_data.get('job_title', 'N/A')}", self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 20))
        
        # Position summary
        pos_heading = Paragraph("Position Summary", self.styles['CustomHeading'])
        story.append(pos_heading)
        
        pos_details = [
            ['Position ID:', str(position_data.get('id', 'N/A'))],
            ['Job Title:', position_data.get('job_title', 'N/A')],
            ['Department:', position_data.get('department', 'N/A')],
            ['Status:', position_data.get('status', 'N/A')],
            ['Total Candidates:', str(len(candidates_data))]
        ]
        
        pos_table = Table(pos_details, colWidths=[2*inch, 4*inch])
        pos_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(pos_table)
        story.append(Spacer(1, 20))
        
        # Candidates table
        candidates_heading = Paragraph("Candidate Rankings", self.styles['CustomHeading'])
        story.append(candidates_heading)
        
        if candidates_data:
            # Table headers
            table_data = [['Rank', 'Name', 'Email', 'Score', 'Status', 'Recommendation']]
            
            # Sort candidates by ranking score
            sorted_candidates = sorted(
                candidates_data, 
                key=lambda x: x.get('ranking_score', 0), 
                reverse=True
            )
            
            for idx, candidate in enumerate(sorted_candidates, 1):
                ranking_details = candidate.get('ranking_details', {})
                recommendation = ranking_details.get('recommendation', 'N/A') if ranking_details else 'N/A'
                
                table_data.append([
                    str(idx),
                    candidate.get('name', 'N/A'),
                    candidate.get('email', 'N/A'),
                    f"{candidate.get('ranking_score', 0):.1f}",
                    candidate.get('status', 'N/A'),
                    recommendation
                ])
            
            candidates_table = Table(table_data, colWidths=[0.5*inch, 1.5*inch, 2*inch, 0.8*inch, 1*inch, 1.2*inch])
            candidates_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(candidates_table)
        else:
            no_candidates = Paragraph("No candidates found for this position.", self.styles['CustomBody'])
            story.append(no_candidates)
        
        # Footer
        story.append(Spacer(1, 30))
        footer = Paragraph(
            f"Report generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
            self.styles['Normal']
        )
        story.append(footer)
        
        # Build PDF
        doc.build(story)
        
        # Get PDF bytes
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        return pdf_bytes

# Create global instance
pdf_service = PDFService()
