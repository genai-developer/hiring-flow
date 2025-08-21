"""
Open Position page - Create new job positions with AI-powered JD generation
"""

import streamlit as st
import json
from datetime import datetime
from database.database import get_db_session
from database.models import Position
from services.ai_service import ai_service
from services.pdf_service import pdf_service
from utils.constants import DEPARTMENTS, JOB_TYPES, DEPARTMENT_CRITERIA
from utils.helpers import show_success_message, show_error_message, show_warning_message, create_download_link, safe_json_dumps

def show():
    """Display the Open Position page"""
    
    st.header("🆕 Open a New Position")
    st.markdown("Create a new job position with AI-powered job description generation")
    
    # Initialize session state for form data
    if 'jd_generated' not in st.session_state:
        st.session_state.jd_generated = False
    if 'generated_jd_content' not in st.session_state:
        st.session_state.generated_jd_content = ""
    if 'current_job_data' not in st.session_state:
        st.session_state.current_job_data = {}
    
    # Main form
    with st.form("job_position_form", clear_on_submit=False):
        st.subheader("📋 Job Details")
        
        # Basic job information
        col1, col2 = st.columns(2)
        
        with col1:
            job_title = st.text_input(
                "Job Title *",
                placeholder="e.g., Senior Software Engineer",
                help="Enter the official job title"
            )
            
            job_type = st.selectbox(
                "Job Type *",
                options=JOB_TYPES,
                help="Select the type of employment"
            )
        
        with col2:
            department = st.selectbox(
                "Department *",
                options=DEPARTMENTS,
                help="Select the department for this position"
            )
            
            experience_level = st.selectbox(
                "Experience Level",
                options=["Entry Level", "Mid Level", "Senior Level", "Executive Level"],
                help="Required experience level"
            )
        
        # Job description and requirements
        st.subheader("📝 Job Information")
        
        job_description = st.text_area(
            "Job Description *",
            height=120,
            placeholder="Provide a brief description of the role and what the candidate will be doing...",
            help="Describe the main purpose and scope of the role"
        )
        
        job_requirements = st.text_area(
            "Job Requirements *",
            height=120,
            placeholder="List the essential skills, qualifications, and experience required...",
            help="Specify the must-have qualifications and skills"
        )
        
        roles_responsibilities = st.text_area(
            "Roles and Responsibilities *",
            height=120,
            placeholder="Detail the key responsibilities and duties of this position...",
            help="Outline the main tasks and responsibilities"
        )
        
        # Department-specific criteria
        st.subheader("🎯 Selection Criteria")
        
        criteria = {}
        if department and department in DEPARTMENT_CRITERIA:
            st.write(f"**Criteria for {department} Department:**")
            
            # Create criteria selection with importance levels
            criteria_options = DEPARTMENT_CRITERIA[department]
            
            for criterion in criteria_options:
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    selected = st.checkbox(
                        criterion,
                        key=f"criteria_{criterion}",
                        help=f"Include {criterion} in evaluation criteria"
                    )
                
                with col2:
                    if selected:
                        importance = st.selectbox(
                            "Importance",
                            options=["Low", "Medium", "High", "Critical"],
                            key=f"importance_{criterion}",
                            help="How important is this criterion?"
                        )
                        criteria[criterion] = importance
        
        # Additional criteria
        additional_criteria = st.text_area(
            "Additional Criteria (Optional)",
            height=80,
            placeholder="Any additional specific requirements or preferences...",
            help="Add any other criteria not covered above"
        )
        
        if additional_criteria.strip():
            criteria["Additional Requirements"] = additional_criteria.strip()
        
        # Form submission
        submitted = st.form_submit_button("🚀 Generate Job Description", type="primary")
        
        if submitted:
            # Validate required fields
            if not all([job_title, job_description, job_requirements, roles_responsibilities]):
                show_error_message("Please fill in all required fields (marked with *)")
            else:
                # Prepare job data
                job_data = {
                    'job_title': job_title,
                    'job_type': job_type,
                    'department': department,
                    'experience_level': experience_level,
                    'job_description': job_description,
                    'job_requirements': job_requirements,
                    'roles_responsibilities': roles_responsibilities,
                    'criteria': criteria
                }
                
                # Store in session state
                st.session_state.current_job_data = job_data
                
                # Generate JD using AI
                with st.spinner("🤖 Generating job description with AI..."):
                    try:
                        generated_jd = ai_service.generate_job_description(job_data)
                        st.session_state.generated_jd_content = generated_jd
                        st.session_state.jd_generated = True
                        show_success_message("Job description generated successfully!")
                        st.rerun()
                    except Exception as e:
                        show_error_message(f"Error generating job description: {str(e)}")
    
    # Display generated JD if available
    if st.session_state.jd_generated and st.session_state.generated_jd_content:
        st.markdown("---")
        st.subheader("🤖 AI-Generated Job Description")
        
        # Display the generated JD
        with st.container():
            st.markdown("**Preview:**")
            with st.expander("View Generated Job Description", expanded=True):
                st.markdown(st.session_state.generated_jd_content)
        
        # Action buttons
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if st.button("🔄 Regenerate JD", help="Generate a new version of the job description"):
                with st.spinner("🤖 Regenerating job description..."):
                    try:
                        new_jd = ai_service.generate_job_description(st.session_state.current_job_data)
                        st.session_state.generated_jd_content = new_jd
                        show_success_message("Job description regenerated!")
                        st.rerun()
                    except Exception as e:
                        show_error_message(f"Error regenerating job description: {str(e)}")
        
        with col2:
            if st.button("✏️ Edit JD", help="Manually edit the generated job description"):
                st.session_state.edit_mode = True
                st.rerun()
        
        with col3:
            # Download PDF
            try:
                pdf_content = pdf_service.generate_jd_pdf(
                    st.session_state.current_job_data,
                    st.session_state.generated_jd_content
                )
                
                filename = f"JD_{st.session_state.current_job_data.get('job_title', 'Position').replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.pdf"
                
                st.download_button(
                    label="📄 Download PDF",
                    data=pdf_content,
                    file_name=filename,
                    mime="application/pdf",
                    help="Download the job description as PDF"
                )
            except Exception as e:
                show_error_message(f"Error generating PDF: {str(e)}")
        
        with col4:
            if st.button("✅ Finalize & Open Position", type="primary", help="Save this position and open it for applications"):
                with st.spinner("💾 Saving position to database..."):
                    try:
                        # Save to database
                        db = get_db_session()
                        
                        new_position = Position(
                            job_title=st.session_state.current_job_data['job_title'],
                            job_description=st.session_state.current_job_data['job_description'],
                            job_requirements=st.session_state.current_job_data['job_requirements'],
                            roles_responsibilities=st.session_state.current_job_data['roles_responsibilities'],
                            job_type=st.session_state.current_job_data['job_type'],
                            department=st.session_state.current_job_data['department'],
                            criteria=safe_json_dumps(st.session_state.current_job_data['criteria']),
                            generated_jd=st.session_state.generated_jd_content,
                            status='active',
                            created_at=datetime.utcnow()
                        )
                        
                        db.add(new_position)
                        db.commit()
                        
                        position_id = new_position.id
                        db.close()
                        
                        show_success_message(f"Position created successfully! Position ID: {position_id}")
                        
                        # Clear session state
                        st.session_state.jd_generated = False
                        st.session_state.generated_jd_content = ""
                        st.session_state.current_job_data = {}
                        
                        # Suggest navigation
                        st.info("💡 Navigate to the 'Openings' section to start uploading candidate resumes for this position.")
                        
                    except Exception as e:
                        show_error_message(f"Error saving position: {str(e)}")
        
        # Edit mode
        if st.session_state.get('edit_mode', False):
            st.markdown("---")
            st.subheader("✏️ Edit Job Description")
            
            edited_jd = st.text_area(
                "Edit the job description:",
                value=st.session_state.generated_jd_content,
                height=400,
                help="Make any necessary changes to the generated job description"
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("💾 Save Changes"):
                    st.session_state.generated_jd_content = edited_jd
                    st.session_state.edit_mode = False
                    show_success_message("Changes saved successfully!")
                    st.rerun()
            
            with col2:
                if st.button("❌ Cancel"):
                    st.session_state.edit_mode = False
                    st.rerun()
    
    # Instructions and tips
    if not st.session_state.jd_generated:
        st.markdown("---")
        st.subheader("💡 Tips for Better Job Descriptions")
        
        with st.expander("📚 Best Practices", expanded=False):
            st.markdown("""
            **For Better AI-Generated Job Descriptions:**
            
            1. **Be Specific**: Provide detailed information about the role, requirements, and responsibilities
            2. **Use Clear Language**: Avoid jargon and be clear about what you're looking for
            3. **Include Context**: Mention team size, reporting structure, and work environment
            4. **Specify Skills**: List both required and preferred technical and soft skills
            5. **Department Criteria**: Select relevant criteria for better candidate evaluation
            
            **Example Job Description:**
            ```
            We are looking for a Senior Software Engineer to join our growing development team. 
            The candidate will be responsible for designing and implementing scalable web applications 
            using modern technologies and best practices.
            ```
            
            **Example Requirements:**
            ```
            - 5+ years of experience in software development
            - Proficiency in Python, JavaScript, and React
            - Experience with cloud platforms (AWS/Azure)
            - Strong problem-solving and communication skills
            ```
            """)
