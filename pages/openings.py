"""
Openings page - Manage active positions and candidate applications
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from database.database import get_db_session
from database.models import Position, Candidate, EmailLog
from services.ai_service import ai_service
from services.resume_parser import resume_parser
from services.email_service import email_service
from services.pdf_service import pdf_service
from utils.constants import CANDIDATE_STATUS, MAX_FILE_SIZE_MB, ALLOWED_EXTENSIONS
from utils.helpers import (
    show_success_message, show_error_message, show_warning_message, show_info_message,
    create_progress_bar, format_datetime, format_file_size, get_ranking_color,
    get_status_emoji, get_recommendation_emoji, safe_json_loads, safe_json_dumps,
    create_metrics_row, create_candidate_summary_card, paginate_data, create_pagination_controls,
    filter_candidates_by_status, sort_candidates
)

def show():
    """Display the Openings page"""
    
    st.header("📊 Active Openings")
    st.markdown("Manage active positions and candidate applications")
    
    # Get active positions
    db = get_db_session()
    try:
        active_positions = db.query(Position).filter(Position.status == 'active').order_by(Position.created_at.desc()).all()
    except Exception as e:
        show_error_message(f"Error loading positions: {str(e)}")
        active_positions = []
    finally:
        db.close()
    
    if not active_positions:
        st.info("📭 No active positions found. Create a new position in the 'Open a Position' section.")
        return
    
    # Position selection
    position_options = [f"#{pos.id} - {pos.job_title} ({pos.department})" for pos in active_positions]
    
    selected_position_idx = st.selectbox(
        "Select Position to Manage:",
        range(len(position_options)),
        format_func=lambda x: position_options[x],
        help="Choose a position to manage candidates"
    )
    
    selected_position = active_positions[selected_position_idx]
    
    # Display position details
    with st.expander(f"📋 Position Details: {selected_position.job_title}", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            st.write(f"**Position ID:** {selected_position.id}")
            st.write(f"**Department:** {selected_position.department}")
            st.write(f"**Job Type:** {selected_position.job_type}")
            st.write(f"**Created:** {format_datetime(selected_position.created_at)}")
        
        with col2:
            # Get candidate stats
            db = get_db_session()
            try:
                total_candidates = db.query(Candidate).filter(Candidate.position_id == selected_position.id).count()
                shortlisted = db.query(Candidate).filter(
                    Candidate.position_id == selected_position.id,
                    Candidate.status == 'shortlisted'
                ).count()
                interviewed = db.query(Candidate).filter(
                    Candidate.position_id == selected_position.id,
                    Candidate.status == 'interviewed'
                ).count()
                selected_count = db.query(Candidate).filter(
                    Candidate.position_id == selected_position.id,
                    Candidate.status == 'selected'
                ).count()
            except Exception as e:
                total_candidates = shortlisted = interviewed = selected_count = 0
            finally:
                db.close()
            
            st.write(f"**Total Candidates:** {total_candidates}")
            st.write(f"**Shortlisted:** {shortlisted}")
            st.write(f"**Interviewed:** {interviewed}")
            st.write(f"**Selected:** {selected_count}")
        
        # Quick actions
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("📊 Download Candidate Report"):
                try:
                    db = get_db_session()
                    candidates = db.query(Candidate).filter(Candidate.position_id == selected_position.id).all()
                    db.close()
                    
                    candidates_data = []
                    for candidate in candidates:
                        candidates_data.append({
                            'id': candidate.id,
                            'name': candidate.name,
                            'email': candidate.email,
                            'status': candidate.status,
                            'ranking_score': candidate.ranking_score or 0,
                            'ranking_details': safe_json_loads(candidate.ranking_details, {}),
                            'created_at': candidate.created_at
                        })
                    
                    position_data = {
                        'id': selected_position.id,
                        'job_title': selected_position.job_title,
                        'department': selected_position.department,
                        'status': selected_position.status
                    }
                    
                    pdf_content = pdf_service.generate_candidate_report_pdf(position_data, candidates_data)
                    filename = f"Candidate_Report_{selected_position.job_title.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.pdf"
                    
                    st.download_button(
                        label="📥 Download Report PDF",
                        data=pdf_content,
                        file_name=filename,
                        mime="application/pdf"
                    )
                    
                except Exception as e:
                    show_error_message(f"Error generating report: {str(e)}")
        
        with col2:
            if st.button("🔒 Close Position", type="secondary"):
                st.session_state.show_close_confirmation = True
    
    # Close position confirmation
    if st.session_state.get('show_close_confirmation', False):
        st.warning("⚠️ Are you sure you want to close this position? This action cannot be undone.")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("✅ Yes, Close Position"):
                try:
                    db = get_db_session()
                    position = db.query(Position).filter(Position.id == selected_position.id).first()
                    if position:
                        position.status = 'closed'
                        position.closed_at = datetime.utcnow()
                        db.commit()
                        show_success_message("Position closed successfully!")
                    db.close()
                    st.session_state.show_close_confirmation = False
                    st.rerun()
                except Exception as e:
                    show_error_message(f"Error closing position: {str(e)}")
        
        with col2:
            if st.button("❌ Cancel"):
                st.session_state.show_close_confirmation = False
                st.rerun()
    
    st.markdown("---")
    
    # Candidate management tabs
    tab1, tab2, tab3 = st.tabs(["📤 Upload Candidates", "👥 Manage Candidates", "📧 Email Communications"])
    
    with tab1:
        show_upload_candidates_tab(selected_position)
    
    with tab2:
        show_manage_candidates_tab(selected_position)
    
    with tab3:
        show_email_communications_tab(selected_position)

def show_upload_candidates_tab(position):
    """Show the upload candidates tab"""
    
    st.subheader("📤 Upload Candidate Resumes")
    
    # Upload interface
    uploaded_files = st.file_uploader(
        "Choose resume files",
        type=['pdf', 'doc', 'docx', 'txt'],
        accept_multiple_files=True,
        help=f"Upload resumes (PDF, DOC, DOCX, TXT). Max size: {MAX_FILE_SIZE_MB}MB per file"
    )
    
    if uploaded_files:
        st.write(f"📄 **{len(uploaded_files)} files selected**")
        
        # Display file information
        file_info = []
        valid_files = []
        
        for file in uploaded_files:
            file_size = len(file.read())
            file.seek(0)  # Reset file pointer
            
            file_info.append({
                'name': file.name,
                'size': format_file_size(file_size),
                'valid': file_size <= MAX_FILE_SIZE_MB * 1024 * 1024
            })
            
            if file_size <= MAX_FILE_SIZE_MB * 1024 * 1024:
                valid_files.append(file)
        
        # Show file summary
        df_files = pd.DataFrame(file_info)
        st.dataframe(df_files, use_container_width=True)
        
        if len(valid_files) != len(uploaded_files):
            show_warning_message(f"{len(uploaded_files) - len(valid_files)} files exceed size limit and will be skipped")
        
        # Processing options
        col1, col2 = st.columns(2)
        
        with col1:
            auto_rank = st.checkbox(
                "Auto-rank candidates",
                value=True,
                help="Automatically rank candidates using AI based on job requirements"
            )
        
        with col2:
            batch_name = st.text_input(
                "Batch Name (Optional)",
                placeholder=f"Batch {datetime.now().strftime('%Y%m%d_%H%M')}",
                help="Optional name to identify this batch of candidates"
            )
        
        # Process candidates button
        if st.button("🚀 Process Candidates", type="primary", disabled=len(valid_files) == 0):
            process_candidates(position, valid_files, auto_rank, batch_name)

def process_candidates(position, files, auto_rank, batch_name):
    """Process uploaded candidate files"""
    
    if not files:
        show_error_message("No valid files to process")
        return
    
    # Get next batch number
    db = get_db_session()
    try:
        max_batch = db.query(Candidate.batch_number).filter(
            Candidate.position_id == position.id
        ).order_by(Candidate.batch_number.desc()).first()
        
        next_batch = (max_batch[0] + 1) if max_batch and max_batch[0] else 1
    except Exception:
        next_batch = 1
    finally:
        db.close()
    
    progress_container = st.container()
    status_container = st.container()
    
    with progress_container:
        progress_bar = st.progress(0)
        status_text = st.empty()
    
    processed_candidates = []
    failed_candidates = []
    
    # Step 1: Parse resumes
    status_text.text("📄 Parsing resume files...")
    
    for i, file in enumerate(files):
        try:
            # Update progress
            progress = (i + 1) / len(files) * 0.5  # First 50% for parsing
            progress_bar.progress(progress)
            status_text.text(f"📄 Parsing {file.name}...")
            
            # Parse resume
            file_content = file.read()
            file.seek(0)
            
            parsed_data = resume_parser.parse_resume(file_content, file.name)
            
            # Extract candidate information
            candidate_name = parsed_data.get('name') or f"Candidate_{i+1}"
            candidate_email = parsed_data.get('email') or f"candidate{i+1}@example.com"
            
            processed_candidates.append({
                'name': candidate_name,
                'email': candidate_email,
                'phone': parsed_data.get('phone'),
                'filename': file.name,
                'content': parsed_data.get('text_content', ''),
                'batch_number': next_batch
            })
            
        except Exception as e:
            failed_candidates.append({
                'filename': file.name,
                'error': str(e)
            })
    
    # Step 2: AI Ranking (if enabled)
    if auto_rank and processed_candidates:
        status_text.text("🤖 AI ranking candidates...")
        
        # Prepare job data for AI ranking
        job_data = {
            'job_title': position.job_title,
            'job_description': position.job_description,
            'job_requirements': position.job_requirements,
            'roles_responsibilities': position.roles_responsibilities,
            'department': position.department
        }
        
        criteria = safe_json_loads(position.criteria, {})
        
        # Process rankings
        for i, candidate in enumerate(processed_candidates):
            try:
                # Update progress
                progress = 0.5 + (i + 1) / len(processed_candidates) * 0.5  # Second 50% for ranking
                progress_bar.progress(progress)
                status_text.text(f"🤖 Ranking {candidate['name']}...")
                
                ranking_result = ai_service.rank_resume(
                    candidate['content'],
                    job_data,
                    criteria
                )
                
                candidate['ranking_score'] = ranking_result.get('overall_score', 0)
                candidate['ranking_details'] = ranking_result
                
            except Exception as e:
                candidate['ranking_score'] = 0
                candidate['ranking_details'] = {
                    'error': f"Ranking failed: {str(e)}",
                    'overall_score': 0
                }
    
    # Step 3: Save to database
    status_text.text("💾 Saving candidates to database...")
    
    db = get_db_session()
    try:
        saved_count = 0
        for candidate_data in processed_candidates:
            try:
                new_candidate = Candidate(
                    position_id=position.id,
                    name=candidate_data['name'],
                    email=candidate_data['email'],
                    phone=candidate_data.get('phone'),
                    resume_filename=candidate_data['filename'],
                    resume_content=candidate_data['content'],
                    ranking_score=candidate_data.get('ranking_score'),
                    ranking_details=safe_json_dumps(candidate_data.get('ranking_details')),
                    batch_number=candidate_data['batch_number'],
                    status='uploaded',
                    created_at=datetime.utcnow()
                )
                
                db.add(new_candidate)
                saved_count += 1
                
            except Exception as e:
                failed_candidates.append({
                    'filename': candidate_data['filename'],
                    'error': f"Database save failed: {str(e)}"
                })
        
        db.commit()
        
    except Exception as e:
        db.rollback()
        show_error_message(f"Database error: {str(e)}")
        return
    finally:
        db.close()
    
    # Complete progress
    progress_bar.progress(1.0)
    status_text.text("✅ Processing complete!")
    
    # Show results
    with status_container:
        st.success(f"✅ Successfully processed {saved_count} candidates")
        
        if failed_candidates:
            st.error(f"❌ Failed to process {len(failed_candidates)} files:")
            for failed in failed_candidates:
                st.write(f"- {failed['filename']}: {failed['error']}")
        
        # Show summary
        if saved_count > 0:
            st.info(f"📊 Candidates added to batch #{next_batch}")
            
            if auto_rank:
                avg_score = sum(c.get('ranking_score', 0) for c in processed_candidates) / len(processed_candidates)
                st.write(f"📈 Average ranking score: {avg_score:.1f}")

def show_manage_candidates_tab(position):
    """Show the manage candidates tab"""
    
    st.subheader("👥 Manage Candidates")
    
    # Get candidates for this position
    db = get_db_session()
    try:
        candidates = db.query(Candidate).filter(
            Candidate.position_id == position.id
        ).order_by(Candidate.ranking_score.desc().nullslast()).all()
    except Exception as e:
        show_error_message(f"Error loading candidates: {str(e)}")
        candidates = []
    finally:
        db.close()
    
    if not candidates:
        st.info("👤 No candidates found for this position. Upload resumes in the 'Upload Candidates' tab.")
        return
    
    # Convert to list of dictionaries for easier handling
    candidates_data = []
    for candidate in candidates:
        candidates_data.append({
            'id': candidate.id,
            'name': candidate.name,
            'email': candidate.email,
            'phone': candidate.phone,
            'filename': candidate.resume_filename,
            'ranking_score': candidate.ranking_score or 0,
            'ranking_details': safe_json_loads(candidate.ranking_details, {}),
            'status': candidate.status,
            'batch_number': candidate.batch_number,
            'email_sent': candidate.email_sent,
            'created_at': candidate.created_at
        })
    
    # Filters and controls
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        status_filter = st.selectbox(
            "Filter by Status:",
            options=["All"] + CANDIDATE_STATUS,
            help="Filter candidates by their current status"
        )
    
    with col2:
        sort_by = st.selectbox(
            "Sort by:",
            options=["score", "name", "date"],
            format_func=lambda x: {"score": "Ranking Score", "name": "Name", "date": "Upload Date"}[x]
        )
    
    with col3:
        batch_filter = st.selectbox(
            "Filter by Batch:",
            options=["All"] + sorted(list(set(c['batch_number'] for c in candidates_data))),
            help="Filter candidates by upload batch"
        )
    
    with col4:
        items_per_page = st.selectbox(
            "Items per page:",
            options=[10, 20, 50],
            index=0
        )
    
    # Apply filters
    filtered_candidates = filter_candidates_by_status(candidates_data, status_filter)
    
    if batch_filter != "All":
        filtered_candidates = [c for c in filtered_candidates if c['batch_number'] == batch_filter]
    
    # Sort candidates
    filtered_candidates = sort_candidates(filtered_candidates, sort_by)
    
    # Pagination
    paginated_candidates, total_pages, current_page = paginate_data(filtered_candidates, items_per_page)
    
    # Display metrics
    create_metrics_row([
        {"label": "Total Candidates", "value": len(candidates_data)},
        {"label": "Filtered Results", "value": len(filtered_candidates)},
        {"label": "Average Score", "value": f"{sum(c['ranking_score'] for c in filtered_candidates) / len(filtered_candidates):.1f}" if filtered_candidates else "0"},
        {"label": "Current Page", "value": f"{current_page}/{total_pages}"}
    ])
    
    # Bulk actions
    st.markdown("### 🔧 Bulk Actions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📧 Send Invitation Emails"):
            st.session_state.show_bulk_email = True
            st.session_state.bulk_email_type = "invitation"
    
    with col2:
        if st.button("❌ Send Rejection Emails"):
            st.session_state.show_bulk_email = True
            st.session_state.bulk_email_type = "rejection"
    
    with col3:
        if st.button("📊 Bulk Status Update"):
            st.session_state.show_bulk_status = True
    
    # Bulk email interface
    if st.session_state.get('show_bulk_email', False):
        show_bulk_email_interface(position, filtered_candidates)
    
    # Bulk status update interface
    if st.session_state.get('show_bulk_status', False):
        show_bulk_status_interface(filtered_candidates)
    
    st.markdown("---")
    
    # Display candidates
    if paginated_candidates:
        for candidate in paginated_candidates:
            show_candidate_card(position, candidate)
    
    # Pagination controls
    if total_pages > 1:
        create_pagination_controls(total_pages, current_page)

def show_candidate_card(position, candidate):
    """Display individual candidate card"""
    
    with st.container():
        # Header with name and status
        col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
        
        with col1:
            st.markdown(f"**{candidate['name']}** {get_status_emoji(candidate['status'])}")
        
        with col2:
            score = candidate['ranking_score']
            st.markdown(f"**Score:** {score:.1f} {get_ranking_color(score)}")
        
        with col3:
            recommendation = candidate['ranking_details'].get('recommendation', 'N/A')
            st.markdown(f"**Rec:** {get_recommendation_emoji(recommendation)}")
        
        with col4:
            st.markdown(f"**Batch:** #{candidate['batch_number']}")
        
        # Candidate details
        with st.expander(f"View Details - {candidate['name']}", expanded=False):
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"📧 **Email:** {candidate['email']}")
                st.write(f"📱 **Phone:** {candidate.get('phone', 'N/A')}")
                st.write(f"📄 **Resume:** {candidate['filename']}")
                st.write(f"📅 **Uploaded:** {format_datetime(candidate['created_at'])}")
            
            with col2:
                st.write(f"📊 **Status:** {candidate['status'].title()}")
                st.write(f"📧 **Email Sent:** {'Yes' if candidate['email_sent'] else 'No'}")
                
                # Ranking breakdown
                ranking_details = candidate['ranking_details']
                if ranking_details and 'skill_match' in ranking_details:
                    st.write("**Ranking Breakdown:**")
                    st.write(f"  - Skills: {ranking_details.get('skill_match', 0):.1f}")
                    st.write(f"  - Experience: {ranking_details.get('experience_match', 0):.1f}")
                    st.write(f"  - Education: {ranking_details.get('education_match', 0):.1f}")
            
            # Summary and actions
            if ranking_details.get('summary'):
                st.write(f"**Summary:** {ranking_details['summary']}")
            
            # Action buttons
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                new_status = st.selectbox(
                    "Update Status:",
                    options=CANDIDATE_STATUS,
                    index=CANDIDATE_STATUS.index(candidate['status']),
                    key=f"status_{candidate['id']}"
                )
                
                if new_status != candidate['status']:
                    if st.button("💾 Update", key=f"update_{candidate['id']}"):
                        update_candidate_status(candidate['id'], new_status)
            
            with col2:
                if st.button("📧 Send Email", key=f"email_{candidate['id']}"):
                    st.session_state[f"show_email_{candidate['id']}"] = True
            
            with col3:
                if st.button("🔄 Re-rank", key=f"rerank_{candidate['id']}"):
                    rerank_candidate(position, candidate)
            
            with col4:
                if st.button("🗑️ Remove", key=f"remove_{candidate['id']}"):
                    st.session_state[f"confirm_remove_{candidate['id']}"] = True
            
            # Email interface for individual candidate
            if st.session_state.get(f"show_email_{candidate['id']}", False):
                show_individual_email_interface(position, candidate)
            
            # Remove confirmation
            if st.session_state.get(f"confirm_remove_{candidate['id']}", False):
                st.warning("⚠️ Are you sure you want to remove this candidate?")
                col1, col2 = st.columns(2)
                
                with col1:
                    if st.button("✅ Yes, Remove", key=f"confirm_yes_{candidate['id']}"):
                        remove_candidate(candidate['id'])
                
                with col2:
                    if st.button("❌ Cancel", key=f"confirm_no_{candidate['id']}"):
                        st.session_state[f"confirm_remove_{candidate['id']}"] = False
                        st.rerun()
        
        st.markdown("---")

def show_bulk_email_interface(position, candidates):
    """Show bulk email interface"""
    
    st.markdown("### 📧 Bulk Email Interface")
    
    email_type = st.session_state.get('bulk_email_type', 'invitation')
    
    # Filter options
    col1, col2 = st.columns(2)
    
    with col1:
        selection_mode = st.radio(
            "Selection Mode:",
            options=["Automatic", "Manual"],
            help="Automatic: select based on ranking; Manual: choose specific candidates"
        )
    
    with col2:
        if selection_mode == "Automatic":
            if email_type == "invitation":
                min_score = st.slider(
                    "Minimum Score for Invitation:",
                    min_value=0.0,
                    max_value=100.0,
                    value=70.0,
                    step=5.0,
                    help="Candidates with score above this will be selected"
                )
            else:
                max_score = st.slider(
                    "Maximum Score for Rejection:",
                    min_value=0.0,
                    max_value=100.0,
                    value=50.0,
                    step=5.0,
                    help="Candidates with score below this will be selected"
                )
    
    # Select candidates
    if selection_mode == "Automatic":
        if email_type == "invitation":
            selected_candidates = [c for c in candidates if c['ranking_score'] >= min_score and not c['email_sent']]
        else:
            selected_candidates = [c for c in candidates if c['ranking_score'] <= max_score and not c['email_sent']]
    else:
        # Manual selection
        st.write("Select candidates manually:")
        selected_candidates = []
        
        for candidate in candidates:
            if not candidate['email_sent']:
                key = f"select_{candidate['id']}"
                if st.checkbox(f"{candidate['name']} (Score: {candidate['ranking_score']:.1f})", key=key):
                    selected_candidates.append(candidate)
    
    # Show selection summary
    st.write(f"**Selected candidates:** {len(selected_candidates)}")
    
    if selected_candidates:
        # Email preview
        if selected_candidates:
            sample_candidate = selected_candidates[0]
            
            if email_type == "invitation":
                subject, body = email_service.create_invitation_email(
                    sample_candidate['name'],
                    position.job_title
                )
            else:
                subject, body = email_service.create_rejection_email(
                    sample_candidate['name'],
                    position.job_title
                )
            
            with st.expander("📧 Email Preview", expanded=False):
                st.write(f"**Subject:** {subject}")
                st.write("**Body:**")
                st.text(body)
        
        # Send emails
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button(f"📧 Send {email_type.title()} Emails", type="primary"):
                send_bulk_emails(position, selected_candidates, email_type)
        
        with col2:
            if st.button("❌ Cancel"):
                st.session_state.show_bulk_email = False
                st.rerun()
    else:
        st.info("No candidates selected or all selected candidates already have emails sent.")
        
        if st.button("❌ Cancel"):
            st.session_state.show_bulk_email = False
            st.rerun()

def show_bulk_status_interface(candidates):
    """Show bulk status update interface"""
    
    st.markdown("### 📊 Bulk Status Update")
    
    col1, col2 = st.columns(2)
    
    with col1:
        new_status = st.selectbox(
            "New Status:",
            options=CANDIDATE_STATUS,
            help="Status to apply to selected candidates"
        )
    
    with col2:
        filter_current_status = st.selectbox(
            "Filter by Current Status:",
            options=["All"] + CANDIDATE_STATUS,
            help="Only update candidates with this current status"
        )
    
    # Filter candidates
    if filter_current_status != "All":
        filtered_candidates = [c for c in candidates if c['status'] == filter_current_status]
    else:
        filtered_candidates = candidates
    
    st.write(f"**Candidates to update:** {len(filtered_candidates)}")
    
    if filtered_candidates:
        # Show affected candidates
        with st.expander("👥 Affected Candidates", expanded=False):
            for candidate in filtered_candidates[:10]:  # Show first 10
                st.write(f"- {candidate['name']} (Current: {candidate['status']})")
            
            if len(filtered_candidates) > 10:
                st.write(f"... and {len(filtered_candidates) - 10} more")
        
        # Update buttons
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("✅ Update Status", type="primary"):
                update_bulk_status(filtered_candidates, new_status)
        
        with col2:
            if st.button("❌ Cancel"):
                st.session_state.show_bulk_status = False
                st.rerun()
    else:
        st.info("No candidates match the selected criteria.")
        
        if st.button("❌ Cancel"):
            st.session_state.show_bulk_status = False
            st.rerun()

def show_individual_email_interface(position, candidate):
    """Show email interface for individual candidate"""
    
    st.markdown(f"**📧 Send Email to {candidate['name']}**")
    
    email_type = st.selectbox(
        "Email Type:",
        options=["invitation", "rejection", "interview_invitation", "follow_up"],
        format_func=lambda x: x.replace('_', ' ').title()
    )
    
    # Generate default content
    if email_type == "invitation":
        default_subject, default_body = email_service.create_invitation_email(
            candidate['name'], position.job_title
        )
    elif email_type == "rejection":
        default_subject, default_body = email_service.create_rejection_email(
            candidate['name'], position.job_title
        )
    else:
        default_subject = f"Update regarding {position.job_title} position"
        default_body = f"Dear {candidate['name']},\n\n[Your message here]\n\nBest regards,\nRecruitment Team"
    
    # Email composition
    subject = st.text_input("Subject:", value=default_subject)
    body = st.text_area("Body:", value=default_body, height=200)
    
    # Send email
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📧 Send Email", key=f"send_individual_{candidate['id']}"):
            try:
                success = email_service.send_email(candidate['email'], subject, body)
                
                if success:
                    # Log email and update candidate
                    db = get_db_session()
                    try:
                        # Log email
                        email_log = EmailLog(
                            candidate_id=candidate['id'],
                            email_type=email_type,
                            subject=subject,
                            content=body,
                            sent_at=datetime.utcnow(),
                            status='sent'
                        )
                        db.add(email_log)
                        
                        # Update candidate email_sent flag
                        candidate_record = db.query(Candidate).filter(Candidate.id == candidate['id']).first()
                        if candidate_record:
                            candidate_record.email_sent = True
                        
                        db.commit()
                        show_success_message(f"Email sent successfully to {candidate['name']}")
                        
                    except Exception as e:
                        db.rollback()
                        show_warning_message(f"Email sent but failed to log: {str(e)}")
                    finally:
                        db.close()
                else:
                    show_error_message("Failed to send email")
                
                st.session_state[f"show_email_{candidate['id']}"] = False
                st.rerun()
                
            except Exception as e:
                show_error_message(f"Error sending email: {str(e)}")
    
    with col2:
        if st.button("❌ Cancel", key=f"cancel_individual_{candidate['id']}"):
            st.session_state[f"show_email_{candidate['id']}"] = False
            st.rerun()

def show_email_communications_tab(position):
    """Show the email communications tab"""
    
    st.subheader("📧 Email Communications")
    
    # Get email logs for this position
    db = get_db_session()
    try:
        email_logs = db.query(EmailLog).join(Candidate).filter(
            Candidate.position_id == position.id
        ).order_by(EmailLog.sent_at.desc()).all()
    except Exception as e:
        show_error_message(f"Error loading email logs: {str(e)}")
        email_logs = []
    finally:
        db.close()
    
    if not email_logs:
        st.info("📭 No emails sent for this position yet.")
        return
    
    # Email statistics
    total_emails = len(email_logs)
    email_types = {}
    
    for log in email_logs:
        email_types[log.email_type] = email_types.get(log.email_type, 0) + 1
    
    # Display metrics
    create_metrics_row([
        {"label": "Total Emails", "value": total_emails},
        {"label": "Invitations", "value": email_types.get('invitation', 0)},
        {"label": "Rejections", "value": email_types.get('rejection', 0)},
        {"label": "Follow-ups", "value": email_types.get('follow_up', 0)}
    ])
    
    # Email logs table
    st.markdown("### 📋 Email History")
    
    email_data = []
    for log in email_logs:
        # Get candidate name
        db = get_db_session()
        try:
            candidate = db.query(Candidate).filter(Candidate.id == log.candidate_id).first()
            candidate_name = candidate.name if candidate else "Unknown"
            candidate_email = candidate.email if candidate else "Unknown"
        except Exception:
            candidate_name = "Unknown"
            candidate_email = "Unknown"
        finally:
            db.close()
        
        email_data.append({
            'Candidate': candidate_name,
            'Email': candidate_email,
            'Type': log.email_type.replace('_', ' ').title(),
            'Subject': log.subject,
            'Sent At': format_datetime(log.sent_at),
            'Status': log.status.title()
        })
    
    if email_data:
        df = pd.DataFrame(email_data)
        st.dataframe(df, use_container_width=True)

# Helper functions for database operations
def update_candidate_status(candidate_id, new_status):
    """Update candidate status in database"""
    try:
        db = get_db_session()
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        
        if candidate:
            candidate.status = new_status
            candidate.updated_at = datetime.utcnow()
            db.commit()
            show_success_message(f"Status updated to {new_status}")
        else:
            show_error_message("Candidate not found")
        
        db.close()
        st.rerun()
        
    except Exception as e:
        show_error_message(f"Error updating status: {str(e)}")

def rerank_candidate(position, candidate):
    """Re-rank a candidate using AI"""
    try:
        with st.spinner(f"🤖 Re-ranking {candidate['name']}..."):
            # Prepare job data
            job_data = {
                'job_title': position.job_title,
                'job_description': position.job_description,
                'job_requirements': position.job_requirements,
                'roles_responsibilities': position.roles_responsibilities,
                'department': position.department
            }
            
            criteria = safe_json_loads(position.criteria, {})
            
            # Get candidate's resume content
            db = get_db_session()
            candidate_record = db.query(Candidate).filter(Candidate.id == candidate['id']).first()
            
            if not candidate_record or not candidate_record.resume_content:
                show_error_message("Resume content not found")
                return
            
            # Perform ranking
            ranking_result = ai_service.rank_resume(
                candidate_record.resume_content,
                job_data,
                criteria
            )
            
            # Update database
            candidate_record.ranking_score = ranking_result.get('overall_score', 0)
            candidate_record.ranking_details = safe_json_dumps(ranking_result)
            candidate_record.updated_at = datetime.utcnow()
            
            db.commit()
            db.close()
            
            show_success_message(f"Re-ranking completed. New score: {ranking_result.get('overall_score', 0):.1f}")
            st.rerun()
    
    except Exception as e:
        show_error_message(f"Error re-ranking candidate: {str(e)}")

def remove_candidate(candidate_id):
    """Remove candidate from database"""
    try:
        db = get_db_session()
        
        # Remove email logs first (foreign key constraint)
        db.query(EmailLog).filter(EmailLog.candidate_id == candidate_id).delete()
        
        # Remove candidate
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if candidate:
            db.delete(candidate)
            db.commit()
            show_success_message("Candidate removed successfully")
        else:
            show_error_message("Candidate not found")
        
        db.close()
        st.rerun()
        
    except Exception as e:
        show_error_message(f"Error removing candidate: {str(e)}")

def send_bulk_emails(position, candidates, email_type):
    """Send bulk emails to candidates"""
    try:
        with st.spinner(f"📧 Sending {email_type} emails..."):
            success_count = 0
            failed_count = 0
            
            progress_container = st.container()
            
            with progress_container:
                progress_bar = st.progress(0)
                status_text = st.empty()
            
            db = get_db_session()
            
            for i, candidate in enumerate(candidates):
                try:
                    # Update progress
                    progress = (i + 1) / len(candidates)
                    progress_bar.progress(progress)
                    status_text.text(f"Sending email to {candidate['name']}...")
                    
                    # Generate email content
                    if email_type == "invitation":
                        subject, body = email_service.create_invitation_email(
                            candidate['name'], position.job_title
                        )
                    else:
                        subject, body = email_service.create_rejection_email(
                            candidate['name'], position.job_title
                        )
                    
                    # Send email
                    success = email_service.send_email(candidate['email'], subject, body)
                    
                    if success:
                        # Log email
                        email_log = EmailLog(
                            candidate_id=candidate['id'],
                            email_type=email_type,
                            subject=subject,
                            content=body,
                            sent_at=datetime.utcnow(),
                            status='sent'
                        )
                        db.add(email_log)
                        
                        # Update candidate
                        candidate_record = db.query(Candidate).filter(Candidate.id == candidate['id']).first()
                        if candidate_record:
                            candidate_record.email_sent = True
                        
                        success_count += 1
                    else:
                        failed_count += 1
                
                except Exception as e:
                    failed_count += 1
                    print(f"Error sending email to {candidate['name']}: {str(e)}")
            
            db.commit()
            db.close()
            
            # Show results
            progress_bar.progress(1.0)
            status_text.text("✅ Bulk email sending complete!")
            
            if success_count > 0:
                show_success_message(f"Successfully sent {success_count} emails")
            
            if failed_count > 0:
                show_warning_message(f"Failed to send {failed_count} emails")
        
        st.session_state.show_bulk_email = False
        st.rerun()
        
    except Exception as e:
        show_error_message(f"Error sending bulk emails: {str(e)}")

def update_bulk_status(candidates, new_status):
    """Update status for multiple candidates"""
    try:
        with st.spinner(f"📊 Updating status to {new_status}..."):
            db = get_db_session()
            updated_count = 0
            
            for candidate in candidates:
                try:
                    candidate_record = db.query(Candidate).filter(Candidate.id == candidate['id']).first()
                    if candidate_record:
                        candidate_record.status = new_status
                        candidate_record.updated_at = datetime.utcnow()
                        updated_count += 1
                
                except Exception as e:
                    print(f"Error updating candidate {candidate['name']}: {str(e)}")
            
            db.commit()
            db.close()
            
            show_success_message(f"Updated status for {updated_count} candidates")
        
        st.session_state.show_bulk_status = False
        st.rerun()
        
    except Exception as e:
        show_error_message(f"Error updating bulk status: {str(e)}")
