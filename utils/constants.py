"""
Constants used throughout the recruitment system
"""

# Department options
DEPARTMENTS = [
    'Tech',
    'HR', 
    'Accounts',
    'Management/BDE',
    'Studio',
    'Creative',
    'Design',
    'Finance',
    'Catalog',
    'Editing (Image)',
    'Editing (Video)'
]

# Job types
JOB_TYPES = [
    'Permanent',
    'Contract',
    'Part-time'
]

# Candidate status options
CANDIDATE_STATUS = [
    'uploaded',
    'shortlisted',
    'interviewed',
    'selected',
    'rejected'
]

# Position status options
POSITION_STATUS = [
    'active',
    'closed'
]

# Email types
EMAIL_TYPES = [
    'invitation',
    'rejection',
    'interview_invitation',
    'follow_up'
]

# Ranking recommendations
RANKING_RECOMMENDATIONS = [
    'HIGHLY_RECOMMENDED',
    'RECOMMENDED', 
    'CONSIDER',
    'NOT_RECOMMENDED'
]

# Department-specific criteria options
DEPARTMENT_CRITERIA = {
    'Tech': [
        'Programming Languages (Python, Java, JavaScript, etc.)',
        'Frameworks (React, Angular, Django, Spring, etc.)',
        'Database Technologies (SQL, NoSQL, MongoDB, etc.)',
        'Cloud Platforms (AWS, Azure, GCP)',
        'DevOps Tools (Docker, Kubernetes, CI/CD)',
        'Years of Experience',
        'Education Level',
        'Certifications',
        'Problem Solving Skills',
        'Team Collaboration'
    ],
    'HR': [
        'HR Management Experience',
        'Recruitment Experience',
        'Employee Relations',
        'Training & Development',
        'Compensation & Benefits',
        'Labor Law Knowledge',
        'HRIS Systems',
        'Communication Skills',
        'Leadership Experience',
        'Educational Background'
    ],
    'Accounts': [
        'Accounting Software (QuickBooks, SAP, etc.)',
        'Financial Reporting',
        'Tax Preparation',
        'Auditing Experience',
        'Budget Management',
        'AP/AR Management',
        'CPA/CA Certification',
        'Years of Experience',
        'Industry Experience',
        'Analytical Skills'
    ],
    'Management/BDE': [
        'Leadership Experience',
        'Business Development',
        'Sales Management',
        'Strategic Planning',
        'Team Management',
        'Client Relationship Management',
        'Revenue Generation',
        'Market Analysis',
        'Negotiation Skills',
        'MBA/Business Education'
    ],
    'Studio': [
        'Audio Production',
        'Recording Equipment',
        'Sound Engineering',
        'Music Production',
        'Audio Editing Software',
        'Live Sound Management',
        'Technical Setup',
        'Creative Collaboration',
        'Project Management',
        'Portfolio Quality'
    ],
    'Creative': [
        'Creative Strategy',
        'Brand Development',
        'Campaign Management',
        'Copywriting',
        'Content Creation',
        'Market Research',
        'Client Presentation',
        'Project Management',
        'Portfolio Quality',
        'Industry Experience'
    ],
    'Design': [
        'Design Software (Adobe Creative Suite, Figma, etc.)',
        'UI/UX Design',
        'Graphic Design',
        'Web Design',
        'Print Design',
        'Brand Identity',
        'Portfolio Quality',
        'Creative Problem Solving',
        'Client Collaboration',
        'Design Trends Knowledge'
    ],
    'Finance': [
        'Financial Analysis',
        'Financial Modeling',
        'Investment Analysis',
        'Risk Management',
        'Corporate Finance',
        'Financial Planning',
        'Excel/Financial Software',
        'CFA/FRM Certification',
        'Years of Experience',
        'Educational Background'
    ],
    'Catalog': [
        'Product Catalog Management',
        'Data Entry Accuracy',
        'E-commerce Platforms',
        'Product Classification',
        'Inventory Management',
        'Database Management',
        'Attention to Detail',
        'Quality Control',
        'Process Optimization',
        'Technical Skills'
    ],
    'Editing (Image)': [
        'Adobe Photoshop',
        'Adobe Lightroom',
        'Color Correction',
        'Photo Retouching',
        'Image Manipulation',
        'RAW Processing',
        'Batch Processing',
        'Portfolio Quality',
        'Attention to Detail',
        'Technical Skills'
    ],
    'Editing (Video)': [
        'Video Editing Software (Premiere Pro, Final Cut, etc.)',
        'Motion Graphics',
        'Color Grading',
        'Audio Editing',
        'Video Compression',
        'Storytelling Skills',
        'Portfolio Quality',
        'Technical Skills',
        'Project Management',
        'Creative Vision'
    ]
}

# Default email configuration messages
DEFAULT_EMAIL_TEMPLATES = {
    'invitation': {
        'subject': 'Opportunity at {company} - {job_title}',
        'body': '''Dear {candidate_name},

We hope this email finds you well.

We have reviewed your resume and are impressed with your background and experience. We would like to invite you to discuss a potential opportunity for the {job_title} position at {company}.

Based on your qualifications, we believe you could be a great fit for our team. We would love to learn more about your experience and discuss how this role aligns with your career goals.

Next Steps:
- We will be in touch shortly to schedule an initial interview
- Please feel free to reach out if you have any questions about the role
- We look forward to hearing from you

Thank you for your interest in joining our team.

Best regards,
{company} Recruitment Team'''
    },
    'rejection': {
        'subject': 'Update on your application - {job_title} at {company}',
        'body': '''Dear {candidate_name},

Thank you for your interest in the {job_title} position at {company} and for taking the time to submit your application.

After careful consideration of all applications, we have decided to move forward with other candidates whose experience more closely matches our current requirements.

We appreciate the time and effort you put into your application. Your background is impressive, and we encourage you to apply for future opportunities that align with your skills and experience.

We wish you the best of luck in your job search and future endeavors.

Best regards,
{company} Recruitment Team'''
    }
}

# File upload settings
MAX_FILE_SIZE_MB = 10
ALLOWED_EXTENSIONS = ['.pdf', '.doc', '.docx', '.txt']

# UI Configuration
ITEMS_PER_PAGE = 10
MAX_BATCH_SIZE = 50
