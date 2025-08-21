"""
History page - View closed positions and candidate journey tracking
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from database.database import get_db_session
from database.models import Position, Candidate, EmailLog
from services.pdf_service import pdf_service
from utils.constants import CANDIDATE_STATUS, POSITION_STATUS, DEPARTMENTS
from utils.helpers import (
    show_success_message, show_error_message, show_warning_message, show_info_message,
    format_datetime, format_date, get_ranking_color, get_status_emoji, 
    get_recommendation_emoji, safe_json_loads, create_metrics_row,
    paginate_data, create_pagination_controls, sort_candidates
)

def show():
    """Display the History page"""
    
    st.header("📚 Recruitment History")
    st.markdown("View closed positions and track candidate journeys")
    
    # Get closed positions
    db = get_db_session()
    try:
        closed_positions = db.query(Position).filter(
            Position.status == 'closed'
        ).order_by(Position.closed_at.desc()).all()
        
        # Also get some statistics
        total_positions = db.query(Position).count()
        active_positions = db.query(Position).filter(Position.status == 'active').count()
        total_candidates = db.query(Candidate).count()
        
    except Exception as e:
        show_error_message(f"Error loading history data: {str(e)}")
        closed_positions = []
        total_positions = active_positions = total_candidates = 0
    finally:
        db.close()
    
    # Display overview metrics
    st.subheader("📊 Overview Statistics")
    
    create_metrics_row([
        {"label": "Total Positions", "value": total_positions},
        {"label": "Closed Positions", "value": len(closed_positions)},
        {"label": "Active Positions", "value": active_positions},
        {"label": "Total Candidates", "value": total_candidates}
    ])
    
    if not closed_positions:
        st.info("📭 No closed positions found. Positions will appear here after being closed in the 'Openings' section.")
        return
    
    # Filters and controls
    st.subheader("🔍 Filter & Search")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        department_filter = st.selectbox(
            "Filter by Department:",
            options=["All"] + DEPARTMENTS,
            help="Filter positions by department"
        )
    
    with col2:
        date_range = st.selectbox(
            "Date Range:",
            options=["All Time", "Last 30 Days", "Last 90 Days", "Last 6 Months", "Last Year"],
            help="Filter by when positions were closed"
        )
    
    with col3:
        search_term = st.text_input(
            "Search Positions:",
            placeholder="Search by job title...",
            help="Search positions by job title"
        )
    
    # Apply filters
    filtered_positions = apply_position_filters(closed_positions, department_filter, date_range, search_term)
    
    st.write(f"**Showing {len(filtered_positions)} of {len(closed_positions)} closed positions**")
    
    # Position selection and display
    if filtered_positions:
        # Tabs for different views
        tab1, tab2, tab3 = st.tabs(["📋 Position List", "📊 Analytics", "📈 Reports"])
        
        with tab1:
            show_position_list_tab(filtered_positions)
        
        with tab2:
            show_analytics_tab(filtered_positions)
        
        with tab3:
            show_reports_tab(filtered_positions)

def apply_position_filters(positions, department_filter, date_range, search_term):
    """Apply filters to position list"""
    
    filtered = positions.copy()
    
    # Department filter
    if department_filter != "All":
        filtered = [p for p in filtered if p.department == department_filter]
    
    # Date range filter
    if date_range != "All Time":
        now = datetime.utcnow()
        
        if date_range == "Last 30 Days":
            cutoff = now - timedelta(days=30)
        elif date_range == "Last 90 Days":
            cutoff = now - timedelta(days=90)
        elif date_range == "Last 6 Months":
            cutoff = now - timedelta(days=180)
        elif date_range == "Last Year":
            cutoff = now - timedelta(days=365)
        else:
            cutoff = datetime.min
        
        filtered = [p for p in filtered if p.closed_at and p.closed_at >= cutoff]
    
    # Search filter
    if search_term:
        search_lower = search_term.lower()
        filtered = [p for p in filtered if search_lower in p.job_title.lower()]
    
    return filtered

def show_position_list_tab(positions):
    """Show the position list tab"""
    
    st.subheader("📋 Closed Positions")
    
    if not positions:
        st.info("No positions match the selected filters.")
        return
    
    # Pagination
    items_per_page = st.selectbox("Items per page:", options=[5, 10, 20], index=1, key="history_pagination")
    paginated_positions, total_pages, current_page = paginate_data(positions, items_per_page)
    
    # Display positions
    for position in paginated_positions:
        show_position_card(position)
    
    # Pagination controls
    if total_pages > 1:
        create_pagination_controls(total_pages, current_page)

def show_position_card(position):
    """Display a position card with candidate summary"""
    
    # Get candidates for this position
    db = get_db_session()
    try:
        candidates = db.query(Candidate).filter(
            Candidate.position_id == position.id
        ).all()
        
        # Calculate statistics
        total_candidates = len(candidates)
        status_counts = {}
        total_score = 0
        scored_candidates = 0
        
        for candidate in candidates:
            status = candidate.status
            status_counts[status] = status_counts.get(status, 0) + 1
            
            if candidate.ranking_score:
                total_score += candidate.ranking_score
                scored_candidates += 1
        
        avg_score = total_score / scored_candidates if scored_candidates > 0 else 0
        
    except Exception as e:
        candidates = []
        total_candidates = 0
        status_counts = {}
        avg_score = 0
    finally:
        db.close()
    
    # Position card
    with st.container():
        # Header
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            st.markdown(f"### 🏢 {position.job_title}")
            st.write(f"**Department:** {position.department} | **Type:** {position.job_type}")
        
        with col2:
            st.write(f"**Candidates:** {total_candidates}")
            st.write(f"**Avg Score:** {avg_score:.1f}")
        
        with col3:
            st.write(f"**Closed:** {format_date(position.closed_at)}")
            st.write(f"**Duration:** {calculate_position_duration(position)}")
        
        # Candidate status summary
        if total_candidates > 0:
            st.markdown("**Candidate Status Summary:**")
            
            status_cols = st.columns(len(CANDIDATE_STATUS))
            for i, status in enumerate(CANDIDATE_STATUS):
                count = status_counts.get(status, 0)
                percentage = (count / total_candidates * 100) if total_candidates > 0 else 0
                
                with status_cols[i]:
                    st.metric(
                        label=f"{get_status_emoji(status)} {status.title()}",
                        value=count,
                        delta=f"{percentage:.1f}%" if count > 0 else None
                    )
        
        # Expandable details
        with st.expander(f"📋 View Details - {position.job_title}", expanded=False):
            show_position_details(position, candidates)
        
        st.markdown("---")

def show_position_details(position, candidates):
    """Show detailed information about a position and its candidates"""
    
    # Position information tabs
    detail_tab1, detail_tab2, detail_tab3 = st.tabs(["📄 Position Info", "👥 Candidates", "📧 Communications"])
    
    with detail_tab1:
        show_position_info_details(position)
    
    with detail_tab2:
        show_position_candidates_details(position, candidates)
    
    with detail_tab3:
        show_position_communications_details(position)

def show_position_info_details(position):
    """Show position information details"""
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write(f"**Position ID:** {position.id}")
        st.write(f"**Job Title:** {position.job_title}")
        st.write(f"**Department:** {position.department}")
        st.write(f"**Job Type:** {position.job_type}")
        st.write(f"**Status:** {position.status.title()}")
    
    with col2:
        st.write(f"**Created:** {format_datetime(position.created_at)}")
        st.write(f"**Closed:** {format_datetime(position.closed_at)}")
        st.write(f"**Duration:** {calculate_position_duration(position)}")
    
    # Job description
    if position.job_description:
        st.markdown("**Job Description:**")
        st.text_area("", value=position.job_description, height=100, disabled=True, key=f"desc_{position.id}")
    
    # Requirements
    if position.job_requirements:
        st.markdown("**Job Requirements:**")
        st.text_area("", value=position.job_requirements, height=100, disabled=True, key=f"req_{position.id}")
    
    # Criteria
    if position.criteria:
        criteria = safe_json_loads(position.criteria, {})
        if criteria:
            st.markdown("**Selection Criteria:**")
            for criterion, importance in criteria.items():
                st.write(f"- {criterion}: {importance}")
    
    # Download JD
    if position.generated_jd:
        try:
            pdf_content = pdf_service.generate_jd_pdf(
                {
                    'job_title': position.job_title,
                    'department': position.department,
                    'job_type': position.job_type,
                    'job_description': position.job_description,
                    'job_requirements': position.job_requirements,
                    'roles_responsibilities': position.roles_responsibilities
                },
                position.generated_jd
            )
            
            filename = f"JD_{position.job_title.replace(' ', '_')}_{position.id}.pdf"
            
            st.download_button(
                label="📄 Download Job Description PDF",
                data=pdf_content,
                file_name=filename,
                mime="application/pdf"
            )
        except Exception as e:
            st.error(f"Error generating JD PDF: {str(e)}")

def show_position_candidates_details(position, candidates):
    """Show candidates details for a position"""
    
    if not candidates:
        st.info("No candidates found for this position.")
        return
    
    # Candidate filters
    col1, col2 = st.columns(2)
    
    with col1:
        status_filter = st.selectbox(
            "Filter by Status:",
            options=["All"] + CANDIDATE_STATUS,
            key=f"status_filter_{position.id}"
        )
    
    with col2:
        sort_by = st.selectbox(
            "Sort by:",
            options=["score", "name", "date", "status"],
            format_func=lambda x: {
                "score": "Ranking Score", 
                "name": "Name", 
                "date": "Upload Date",
                "status": "Status"
            }[x],
            key=f"sort_by_{position.id}"
        )
    
    # Apply filters
    filtered_candidates = candidates
    if status_filter != "All":
        filtered_candidates = [c for c in candidates if c.status == status_filter]
    
    # Convert to dict format for sorting
    candidates_data = []
    for candidate in filtered_candidates:
        candidates_data.append({
            'id': candidate.id,
            'name': candidate.name,
            'email': candidate.email,
            'phone': candidate.phone,
            'ranking_score': candidate.ranking_score or 0,
            'ranking_details': safe_json_loads(candidate.ranking_details, {}),
            'status': candidate.status,
            'created_at': candidate.created_at,
            'batch_number': candidate.batch_number,
            'resume_filename': candidate.resume_filename
        })
    
    # Sort candidates
    sorted_candidates = sort_candidates(candidates_data, sort_by)
    
    st.write(f"**Showing {len(sorted_candidates)} of {len(candidates)} candidates**")
    
    # Display candidates
    if sorted_candidates:
        # Create a more compact display for history
        candidate_df_data = []
        
        for candidate in sorted_candidates:
            ranking_details = candidate['ranking_details']
            recommendation = ranking_details.get('recommendation', 'N/A') if ranking_details else 'N/A'
            
            candidate_df_data.append({
                'Name': candidate['name'],
                'Email': candidate['email'],
                'Score': f"{candidate['ranking_score']:.1f}",
                'Status': f"{get_status_emoji(candidate['status'])} {candidate['status'].title()}",
                'Recommendation': f"{get_recommendation_emoji(recommendation)} {recommendation}",
                'Batch': f"#{candidate['batch_number']}",
                'Upload Date': format_date(candidate['created_at'])
            })
        
        # Display as dataframe
        df = pd.DataFrame(candidate_df_data)
        st.dataframe(df, use_container_width=True)
        
        # Detailed view for selected candidates
        st.markdown("### 🔍 Detailed Candidate View")
        
        selected_candidate_name = st.selectbox(
            "Select candidate for detailed view:",
            options=[c['name'] for c in sorted_candidates],
            key=f"candidate_select_{position.id}"
        )
        
        if selected_candidate_name:
            selected_candidate = next(c for c in sorted_candidates if c['name'] == selected_candidate_name)
            show_candidate_detailed_view(selected_candidate)

def show_candidate_detailed_view(candidate):
    """Show detailed view of a candidate"""
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write(f"**Name:** {candidate['name']}")
        st.write(f"**Email:** {candidate['email']}")
        st.write(f"**Phone:** {candidate.get('phone', 'N/A')}")
        st.write(f"**Resume File:** {candidate['resume_filename']}")
    
    with col2:
        st.write(f"**Status:** {get_status_emoji(candidate['status'])} {candidate['status'].title()}")
        st.write(f"**Ranking Score:** {candidate['ranking_score']:.1f} {get_ranking_color(candidate['ranking_score'])}")
        st.write(f"**Batch:** #{candidate['batch_number']}")
        st.write(f"**Upload Date:** {format_datetime(candidate['created_at'])}")
    
    # Ranking details
    ranking_details = candidate['ranking_details']
    if ranking_details:
        st.markdown("**Ranking Breakdown:**")
        
        if 'skill_match' in ranking_details:
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Skills", f"{ranking_details.get('skill_match', 0):.1f}")
            with col2:
                st.metric("Experience", f"{ranking_details.get('experience_match', 0):.1f}")
            with col3:
                st.metric("Education", f"{ranking_details.get('education_match', 0):.1f}")
            with col4:
                st.metric("Cultural Fit", f"{ranking_details.get('cultural_fit', 0):.1f}")
        
        # Strengths and weaknesses
        if 'strengths' in ranking_details and ranking_details['strengths']:
            st.markdown("**Strengths:**")
            for strength in ranking_details['strengths']:
                st.write(f"✅ {strength}")
        
        if 'weaknesses' in ranking_details and ranking_details['weaknesses']:
            st.markdown("**Areas for Improvement:**")
            for weakness in ranking_details['weaknesses']:
                st.write(f"⚠️ {weakness}")
        
        if 'summary' in ranking_details and ranking_details['summary']:
            st.markdown("**AI Summary:**")
            st.write(ranking_details['summary'])

def show_position_communications_details(position):
    """Show communications details for a position"""
    
    # Get email logs for this position
    db = get_db_session()
    try:
        email_logs = db.query(EmailLog).join(Candidate).filter(
            Candidate.position_id == position.id
        ).order_by(EmailLog.sent_at.desc()).all()
    except Exception as e:
        email_logs = []
        st.error(f"Error loading email logs: {str(e)}")
    finally:
        db.close()
    
    if not email_logs:
        st.info("No email communications found for this position.")
        return
    
    # Email statistics
    email_stats = {}
    for log in email_logs:
        email_stats[log.email_type] = email_stats.get(log.email_type, 0) + 1
    
    st.markdown("**Email Statistics:**")
    
    stats_cols = st.columns(len(email_stats))
    for i, (email_type, count) in enumerate(email_stats.items()):
        with stats_cols[i]:
            st.metric(email_type.replace('_', ' ').title(), count)
    
    # Email logs table
    email_data = []
    for log in email_logs:
        # Get candidate name
        db = get_db_session()
        try:
            candidate = db.query(Candidate).filter(Candidate.id == log.candidate_id).first()
            candidate_name = candidate.name if candidate else "Unknown"
        except Exception:
            candidate_name = "Unknown"
        finally:
            db.close()
        
        email_data.append({
            'Candidate': candidate_name,
            'Type': log.email_type.replace('_', ' ').title(),
            'Subject': log.subject[:50] + '...' if len(log.subject) > 50 else log.subject,
            'Sent At': format_datetime(log.sent_at),
            'Status': log.status.title()
        })
    
    if email_data:
        df = pd.DataFrame(email_data)
        st.dataframe(df, use_container_width=True)

def show_analytics_tab(positions):
    """Show analytics for closed positions"""
    
    st.subheader("📊 Recruitment Analytics")
    
    if not positions:
        st.info("No data available for analytics.")
        return
    
    # Prepare analytics data
    analytics_data = prepare_analytics_data(positions)
    
    # Overview metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Positions", analytics_data['total_positions'])
    
    with col2:
        st.metric("Total Candidates", analytics_data['total_candidates'])
    
    with col3:
        st.metric("Avg Candidates/Position", f"{analytics_data['avg_candidates_per_position']:.1f}")
    
    with col4:
        st.metric("Avg Position Duration", f"{analytics_data['avg_duration_days']:.0f} days")
    
    # Department analysis
    st.markdown("### 📈 Department Analysis")
    
    dept_data = analytics_data['department_stats']
    if dept_data:
        dept_df = pd.DataFrame(list(dept_data.items()), columns=['Department', 'Positions'])
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.bar_chart(dept_df.set_index('Department'))
        
        with col2:
            st.dataframe(dept_df, use_container_width=True)
    
    # Candidate status analysis
    st.markdown("### 👥 Candidate Status Analysis")
    
    status_data = analytics_data['status_stats']
    if status_data:
        status_df = pd.DataFrame(list(status_data.items()), columns=['Status', 'Count'])
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.bar_chart(status_df.set_index('Status'))
        
        with col2:
            # Calculate percentages
            total = sum(status_data.values())
            status_df['Percentage'] = (status_df['Count'] / total * 100).round(1)
            st.dataframe(status_df, use_container_width=True)
    
    # Ranking score analysis
    st.markdown("### 📊 Ranking Score Analysis")
    
    if analytics_data['ranking_scores']:
        scores = analytics_data['ranking_scores']
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Average Score", f"{sum(scores) / len(scores):.1f}")
            st.metric("Highest Score", f"{max(scores):.1f}")
            st.metric("Lowest Score", f"{min(scores):.1f}")
        
        with col2:
            # Score distribution
            score_ranges = {
                "80-100": len([s for s in scores if s >= 80]),
                "60-79": len([s for s in scores if 60 <= s < 80]),
                "40-59": len([s for s in scores if 40 <= s < 60]),
                "0-39": len([s for s in scores if s < 40])
            }
            
            range_df = pd.DataFrame(list(score_ranges.items()), columns=['Score Range', 'Count'])
            st.dataframe(range_df, use_container_width=True)

def show_reports_tab(positions):
    """Show reports tab"""
    
    st.subheader("📈 Reports & Export")
    
    if not positions:
        st.info("No positions available for reports.")
        return
    
    # Report options
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📊 Summary Reports")
        
        if st.button("📄 Generate Summary Report", type="primary"):
            generate_summary_report(positions)
        
        st.markdown("**Summary Report includes:**")
        st.write("- Overall recruitment statistics")
        st.write("- Department-wise breakdown")
        st.write("- Candidate status analysis")
        st.write("- Ranking score distribution")
    
    with col2:
        st.markdown("### 📋 Detailed Reports")
        
        selected_position = st.selectbox(
            "Select Position for Detailed Report:",
            options=range(len(positions)),
            format_func=lambda x: f"{positions[x].job_title} (#{positions[x].id})"
        )
        
        if st.button("📄 Generate Detailed Report"):
            generate_detailed_position_report(positions[selected_position])
    
    # Data export
    st.markdown("### 💾 Data Export")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📊 Export Positions Data (CSV)"):
            export_positions_csv(positions)
    
    with col2:
        if st.button("👥 Export Candidates Data (CSV)"):
            export_candidates_csv(positions)

def calculate_position_duration(position):
    """Calculate the duration a position was open"""
    
    if not position.closed_at or not position.created_at:
        return "N/A"
    
    duration = position.closed_at - position.created_at
    days = duration.days
    
    if days == 0:
        return "< 1 day"
    elif days == 1:
        return "1 day"
    else:
        return f"{days} days"

def prepare_analytics_data(positions):
    """Prepare analytics data from positions"""
    
    # Initialize analytics data structure
    analytics = {
        'total_positions': len(positions),
        'total_candidates': 0,
        'avg_candidates_per_position': 0,
        'avg_duration_days': 0,
        'department_stats': {},
        'status_stats': {},
        'ranking_scores': []
    }
    
    total_duration_days = 0
    valid_durations = 0
    
    # Get all candidates for these positions
    db = get_db_session()
    try:
        position_ids = [p.id for p in positions]
        all_candidates = db.query(Candidate).filter(
            Candidate.position_id.in_(position_ids)
        ).all()
        
        analytics['total_candidates'] = len(all_candidates)
        
        # Calculate average candidates per position
        if positions:
            analytics['avg_candidates_per_position'] = len(all_candidates) / len(positions)
        
        # Department statistics
        for position in positions:
            dept = position.department
            analytics['department_stats'][dept] = analytics['department_stats'].get(dept, 0) + 1
            
            # Calculate duration
            if position.closed_at and position.created_at:
                duration = position.closed_at - position.created_at
                total_duration_days += duration.days
                valid_durations += 1
        
        # Average duration
        if valid_durations > 0:
            analytics['avg_duration_days'] = total_duration_days / valid_durations
        
        # Candidate status statistics
        for candidate in all_candidates:
            status = candidate.status
            analytics['status_stats'][status] = analytics['status_stats'].get(status, 0) + 1
            
            # Collect ranking scores
            if candidate.ranking_score:
                analytics['ranking_scores'].append(candidate.ranking_score)
    
    except Exception as e:
        st.error(f"Error preparing analytics data: {str(e)}")
    finally:
        db.close()
    
    return analytics

def generate_summary_report(positions):
    """Generate and download summary report"""
    
    try:
        with st.spinner("📊 Generating summary report..."):
            # Prepare report data
            analytics_data = prepare_analytics_data(positions)
            
            # Create report content
            report_data = {
                'report_type': 'Summary Report',
                'generated_at': datetime.now(),
                'total_positions': len(positions),
                'total_candidates': analytics_data['total_candidates'],
                'department_breakdown': analytics_data['department_stats'],
                'status_breakdown': analytics_data['status_stats']
            }
            
            # Generate PDF report
            pdf_content = pdf_service.generate_candidate_report_pdf(
                {
                    'id': 'SUMMARY',
                    'job_title': 'Recruitment Summary Report',
                    'department': 'All Departments',
                    'status': 'closed'
                },
                []  # No individual candidates for summary
            )
            
            filename = f"Recruitment_Summary_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
            
            st.download_button(
                label="📥 Download Summary Report",
                data=pdf_content,
                file_name=filename,
                mime="application/pdf"
            )
            
            show_success_message("Summary report generated successfully!")
    
    except Exception as e:
        show_error_message(f"Error generating summary report: {str(e)}")

def generate_detailed_position_report(position):
    """Generate detailed report for a specific position"""
    
    try:
        with st.spinner(f"📊 Generating detailed report for {position.job_title}..."):
            # Get candidates for this position
            db = get_db_session()
            candidates = db.query(Candidate).filter(
                Candidate.position_id == position.id
            ).all()
            db.close()
            
            # Prepare candidates data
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
                'id': position.id,
                'job_title': position.job_title,
                'department': position.department,
                'status': position.status
            }
            
            # Generate PDF
            pdf_content = pdf_service.generate_candidate_report_pdf(position_data, candidates_data)
            filename = f"Position_Report_{position.job_title.replace(' ', '_')}_{position.id}_{datetime.now().strftime('%Y%m%d')}.pdf"
            
            st.download_button(
                label="📥 Download Detailed Report",
                data=pdf_content,
                file_name=filename,
                mime="application/pdf"
            )
            
            show_success_message("Detailed report generated successfully!")
    
    except Exception as e:
        show_error_message(f"Error generating detailed report: {str(e)}")

def export_positions_csv(positions):
    """Export positions data as CSV"""
    
    try:
        with st.spinner("📊 Preparing positions export..."):
            # Prepare positions data
            positions_data = []
            
            for position in positions:
                # Get candidate count
                db = get_db_session()
                try:
                    candidate_count = db.query(Candidate).filter(
                        Candidate.position_id == position.id
                    ).count()
                except Exception:
                    candidate_count = 0
                finally:
                    db.close()
                
                positions_data.append({
                    'Position ID': position.id,
                    'Job Title': position.job_title,
                    'Department': position.department,
                    'Job Type': position.job_type,
                    'Status': position.status,
                    'Created Date': format_datetime(position.created_at),
                    'Closed Date': format_datetime(position.closed_at),
                    'Duration (days)': calculate_position_duration(position),
                    'Total Candidates': candidate_count
                })
            
            # Create DataFrame and CSV
            df = pd.DataFrame(positions_data)
            csv_data = df.to_csv(index=False)
            
            filename = f"Positions_Export_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
            
            st.download_button(
                label="📥 Download Positions CSV",
                data=csv_data,
                file_name=filename,
                mime="text/csv"
            )
            
            show_success_message("Positions data exported successfully!")
    
    except Exception as e:
        show_error_message(f"Error exporting positions data: {str(e)}")

def export_candidates_csv(positions):
    """Export candidates data as CSV"""
    
    try:
        with st.spinner("📊 Preparing candidates export..."):
            # Get all candidates for selected positions
            position_ids = [p.id for p in positions]
            
            db = get_db_session()
            try:
                candidates = db.query(Candidate).filter(
                    Candidate.position_id.in_(position_ids)
                ).all()
                
                # Prepare candidates data
                candidates_data = []
                
                for candidate in candidates:
                    # Get position info
                    position = db.query(Position).filter(Position.id == candidate.position_id).first()
                    position_title = position.job_title if position else "Unknown"
                    position_dept = position.department if position else "Unknown"
                    
                    ranking_details = safe_json_loads(candidate.ranking_details, {})
                    
                    candidates_data.append({
                        'Candidate ID': candidate.id,
                        'Name': candidate.name,
                        'Email': candidate.email,
                        'Phone': candidate.phone or 'N/A',
                        'Position ID': candidate.position_id,
                        'Position Title': position_title,
                        'Department': position_dept,
                        'Status': candidate.status,
                        'Ranking Score': candidate.ranking_score or 0,
                        'Recommendation': ranking_details.get('recommendation', 'N/A'),
                        'Batch Number': candidate.batch_number,
                        'Email Sent': 'Yes' if candidate.email_sent else 'No',
                        'Resume Filename': candidate.resume_filename,
                        'Upload Date': format_datetime(candidate.created_at),
                        'Last Updated': format_datetime(candidate.updated_at)
                    })
                
            finally:
                db.close()
            
            # Create DataFrame and CSV
            df = pd.DataFrame(candidates_data)
            csv_data = df.to_csv(index=False)
            
            filename = f"Candidates_Export_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
            
            st.download_button(
                label="📥 Download Candidates CSV",
                data=csv_data,
                file_name=filename,
                mime="text/csv"
            )
            
            show_success_message("Candidates data exported successfully!")
    
    except Exception as e:
        show_error_message(f"Error exporting candidates data: {str(e)}")
