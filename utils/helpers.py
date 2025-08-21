"""
Helper functions used throughout the recruitment system
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import json
import re
import unicodedata

def clean_text_for_database(text: str) -> str:
    """
    Clean text content to prevent database errors
    
    Args:
        text: Raw text content
        
    Returns:
        Cleaned text safe for database storage
    """
    if not text:
        return ""
    
    # Remove NUL characters (0x00) and other control characters
    text = text.replace('\x00', '')
    
    # Remove other problematic control characters but keep useful ones
    text = ''.join(char for char in text if unicodedata.category(char)[0] != 'C' or char in '\n\r\t')
    
    # Normalize unicode characters
    text = unicodedata.normalize('NFKC', text)
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    
    # Limit text length to prevent extremely large entries
    max_length = 100000  # 100KB text limit
    if len(text) > max_length:
        text = text[:max_length] + "... [Text truncated for database storage]"
    
    return text

def validate_email(email: str) -> bool:
    """
    Validate email address format
    
    Args:
        email: Email address to validate
        
    Returns:
        True if valid, False otherwise
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def format_datetime(dt: datetime) -> str:
    """
    Format datetime for display
    
    Args:
        dt: Datetime object
        
    Returns:
        Formatted datetime string
    """
    if not dt:
        return "N/A"
    return dt.strftime("%Y-%m-%d %H:%M")

def format_date(dt: datetime) -> str:
    """
    Format date for display
    
    Args:
        dt: Datetime object
        
    Returns:
        Formatted date string
    """
    if not dt:
        return "N/A"
    return dt.strftime("%Y-%m-%d")

def safe_json_loads(json_str: str, default: Any = None) -> Any:
    """
    Safely load JSON string with fallback
    
    Args:
        json_str: JSON string to parse
        default: Default value if parsing fails
        
    Returns:
        Parsed JSON or default value
    """
    try:
        return json.loads(json_str) if json_str else default
    except (json.JSONDecodeError, TypeError):
        return default

def safe_json_dumps(obj: Any, default: str = "{}") -> str:
    """
    Safely dump object to JSON string
    
    Args:
        obj: Object to serialize
        default: Default value if serialization fails
        
    Returns:
        JSON string
    """
    try:
        return json.dumps(obj) if obj is not None else default
    except (TypeError, ValueError):
        return default

def create_download_link(content: bytes, filename: str, mime_type: str = "application/octet-stream") -> None:
    """
    Create a download button for file content
    
    Args:
        content: File content as bytes
        filename: Filename for download
        mime_type: MIME type of the file
    """
    st.download_button(
        label=f"📥 Download {filename}",
        data=content,
        file_name=filename,
        mime=mime_type
    )

def show_success_message(message: str) -> None:
    """Show success message with consistent styling"""
    st.success(f"✅ {message}")

def show_error_message(message: str) -> None:
    """Show error message with consistent styling"""
    st.error(f"❌ {message}")

def show_warning_message(message: str) -> None:
    """Show warning message with consistent styling"""
    st.warning(f"⚠️ {message}")

def show_info_message(message: str) -> None:
    """Show info message with consistent styling"""
    st.info(f"ℹ️ {message}")

def create_progress_bar(current: int, total: int, label: str = "Progress") -> None:
    """
    Create a progress bar
    
    Args:
        current: Current progress value
        total: Total value
        label: Progress bar label
    """
    if total > 0:
        progress = current / total
        st.progress(progress, text=f"{label}: {current}/{total} ({progress:.1%})")
    else:
        st.progress(0, text=f"{label}: 0/0")

def format_file_size(size_bytes: int) -> str:
    """
    Format file size for display
    
    Args:
        size_bytes: File size in bytes
        
    Returns:
        Formatted file size string
    """
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    while size_bytes >= 1024.0 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"

def get_ranking_color(score: float) -> str:
    """
    Get color based on ranking score
    
    Args:
        score: Ranking score (0-100)
        
    Returns:
        Color code for display
    """
    if score >= 80:
        return "🟢"  # Green
    elif score >= 60:
        return "🟡"  # Yellow
    elif score >= 40:
        return "🟠"  # Orange
    else:
        return "🔴"  # Red

def get_status_emoji(status: str) -> str:
    """
    Get emoji for candidate status
    
    Args:
        status: Candidate status
        
    Returns:
        Emoji representation
    """
    status_emojis = {
        'uploaded': '📄',
        'shortlisted': '✅',
        'interviewed': '🎤',
        'selected': '🎉',
        'rejected': '❌'
    }
    return status_emojis.get(status, '❓')

def get_recommendation_emoji(recommendation: str) -> str:
    """
    Get emoji for ranking recommendation
    
    Args:
        recommendation: Ranking recommendation
        
    Returns:
        Emoji representation
    """
    rec_emojis = {
        'HIGHLY_RECOMMENDED': '⭐⭐⭐',
        'RECOMMENDED': '⭐⭐',
        'CONSIDER': '⭐',
        'NOT_RECOMMENDED': '❌'
    }
    return rec_emojis.get(recommendation, '❓')

def create_metrics_row(metrics: List[Dict]) -> None:
    """
    Create a row of metrics using Streamlit columns
    
    Args:
        metrics: List of metric dictionaries with 'label', 'value', and optional 'delta'
    """
    cols = st.columns(len(metrics))
    
    for i, metric in enumerate(metrics):
        with cols[i]:
            st.metric(
                label=metric.get('label', ''),
                value=metric.get('value', 0),
                delta=metric.get('delta', None)
            )

def create_candidate_summary_card(candidate: Dict) -> None:
    """
    Create a summary card for a candidate
    
    Args:
        candidate: Candidate data dictionary
    """
    ranking_details = safe_json_loads(candidate.get('ranking_details'), {})
    score = candidate.get('ranking_score', 0)
    recommendation = ranking_details.get('recommendation', 'N/A')
    
    with st.container():
        st.markdown(f"**{candidate.get('name', 'Unknown')}** {get_status_emoji(candidate.get('status', ''))}")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write(f"📧 {candidate.get('email', 'N/A')}")
        with col2:
            st.write(f"📊 Score: {score:.1f} {get_ranking_color(score)}")
        with col3:
            st.write(f"💼 {candidate.get('status', 'N/A').title()}")
        
        if ranking_details.get('summary'):
            st.write(f"📝 {ranking_details['summary']}")

def paginate_data(data: List, page_size: int = 10) -> tuple:
    """
    Paginate data for display
    
    Args:
        data: List of data items
        page_size: Number of items per page
        
    Returns:
        Tuple of (current_page_data, total_pages, current_page)
    """
    if not data:
        return [], 0, 1
    
    total_pages = (len(data) - 1) // page_size + 1
    
    # Get current page from session state
    if 'current_page' not in st.session_state:
        st.session_state.current_page = 1
    
    current_page = st.session_state.current_page
    
    # Ensure current page is within bounds
    if current_page > total_pages:
        current_page = total_pages
        st.session_state.current_page = current_page
    elif current_page < 1:
        current_page = 1
        st.session_state.current_page = current_page
    
    start_idx = (current_page - 1) * page_size
    end_idx = start_idx + page_size
    current_page_data = data[start_idx:end_idx]
    
    return current_page_data, total_pages, current_page

def create_pagination_controls(total_pages: int, current_page: int) -> None:
    """
    Create pagination controls
    
    Args:
        total_pages: Total number of pages
        current_page: Current page number
    """
    if total_pages <= 1:
        return
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col1:
        if st.button("⬅️ Previous", disabled=(current_page <= 1)):
            st.session_state.current_page = max(1, current_page - 1)
            st.rerun()
    
    with col2:
        st.write(f"Page {current_page} of {total_pages}")
    
    with col3:
        if st.button("Next ➡️", disabled=(current_page >= total_pages)):
            st.session_state.current_page = min(total_pages, current_page + 1)
            st.rerun()

def filter_candidates_by_status(candidates: List[Dict], status_filter: str = "All") -> List[Dict]:
    """
    Filter candidates by status
    
    Args:
        candidates: List of candidate dictionaries
        status_filter: Status to filter by ("All" for no filter)
        
    Returns:
        Filtered list of candidates
    """
    if status_filter == "All":
        return candidates
    
    return [c for c in candidates if c.get('status', '').lower() == status_filter.lower()]

def sort_candidates(candidates: List[Dict], sort_by: str = "score", ascending: bool = False) -> List[Dict]:
    """
    Sort candidates by specified criteria
    
    Args:
        candidates: List of candidate dictionaries
        sort_by: Field to sort by
        ascending: Sort order
        
    Returns:
        Sorted list of candidates
    """
    if sort_by == "score":
        return sorted(candidates, key=lambda x: x.get('ranking_score', 0), reverse=not ascending)
    elif sort_by == "name":
        return sorted(candidates, key=lambda x: x.get('name', ''), reverse=not ascending)
    elif sort_by == "date":
        return sorted(candidates, key=lambda x: x.get('created_at', datetime.min), reverse=not ascending)
    else:
        return candidates
