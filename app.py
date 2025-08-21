"""
Comprehensive Recruitment Management System
Built with Streamlit featuring AI-powered JD generation, resume ranking, and end-to-end candidate tracking
"""

import streamlit as st
import sys
import os

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.database import init_database
from pages.open_position import show as show_open_position
from pages.openings import show as show_openings  
from pages.history import show as show_history

# Page configuration
st.set_page_config(
    page_title="Recruitment Management System",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

def main():
    """Main application entry point"""
    
    # Initialize database on startup
    init_database()
    
    # App header
    st.title("🎯 Recruitment Management System")
    st.markdown("### AI-Powered Recruitment with End-to-End Candidate Tracking")
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Select Section",
        ["Open a Position", "Openings", "History"],
        help="Navigate between different sections of the recruitment system"
    )
    
    # Route to appropriate page
    if page == "Open a Position":
        show_open_position()
    elif page == "Openings":
        show_openings()
    elif page == "History":
        show_history()

if __name__ == "__main__":
    main()
