"""
Comprehensive Recruitment Management System
Built with Streamlit featuring AI-powered JD generation, resume ranking, and end-to-end candidate tracking
"""

import streamlit as st
import sys
import os
import logging
from streamlit.web.server import Server
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Verify OpenAI API key
if not os.getenv("OPENAI_API_KEY"):
    logger.error("OpenAI API key not found in environment variables")
    raise ValueError("OpenAI API key not configured. Please set OPENAI_API_KEY in .env file")

# Add current directory to path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)
logger.info(f"Added to path: {current_dir}")

try:
    from database.database import init_database
    from pages.open_position import show as show_open_position
    from pages.openings import show as show_openings  
    from pages.history import show as show_history
    logger.info("Successfully imported all modules")
except Exception as e:
    logger.error(f"Import error: {str(e)}")
    st.error(f"Failed to import required modules: {str(e)}")
    sys.exit(1)

# Page configuration
try:
    st.set_page_config(
        page_title="Recruitment Management System",
        page_icon="🎯",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    logger.info("Page configuration set successfully")
except Exception as e:
    logger.error(f"Error setting page config: {str(e)}")

def main():
    """Main application entry point"""
    try:
        # Initialize database on startup
        logger.info("Initializing database...")
        init_database()
        logger.info("Database initialized successfully")
        
        # Print access URL
        logger.info("Access the application at: http://localhost:8501")
        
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
        logger.info(f"Routing to page: {page}")
        if page == "Open a Position":
            show_open_position()
        elif page == "Openings":
            show_openings()
        elif page == "History":
            show_history()
            
    except Exception as e:
        logger.error(f"Application error: {str(e)}")
        st.error(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    try:
        logger.info("Starting application...")
        # Run the app
        main()
        logger.info("Application running successfully")
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        st.error("The application failed to start. Please check the logs.")
