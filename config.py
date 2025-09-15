"""
Configuration settings for the economic dashboard.
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Database configuration
DATABASE_URL = os.getenv('DATABASE_URL')

# Debug: Print database connection status (without credentials)
if DATABASE_URL:
    # Hide credentials for logging
    display_url = DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else "configured"
    print(f"✅ Database configured: {display_url}")
else:
    print("❌ DATABASE_URL not set")

# Dashboard configuration
DASHBOARD_TITLE = "📈 Economic Data Dashboard"
PAGE_ICON = "📊"

# Chart styling
CHART_THEME = "plotly_white"
PRIMARY_COLOR = "#1f77b4"
SECONDARY_COLOR = "#ff7f0e"

# Data refresh settings
CACHE_TTL = 300  # 5 minutes cache for data queries