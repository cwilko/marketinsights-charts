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
HISTORICAL_CACHE_TTL = 3600  # 1 hour cache for historical data (older than 1 week)

# Performance optimization settings
MAX_CHART_POINTS = int(os.getenv('DASHBOARD_MAX_CHART_POINTS', '2000'))
PERFORMANCE_MODE = os.getenv('DASHBOARD_PERFORMANCE_MODE', 'balanced')  # 'fast', 'balanced', 'detailed'

# Database query limits
MAX_BOND_RECORDS = int(os.getenv('DASHBOARD_MAX_BOND_RECORDS', '1000'))
MAX_TIMESERIES_RECORDS = int(os.getenv('DASHBOARD_MAX_TIMESERIES_RECORDS', '5000'))

# UI defaults for better performance
DEFAULT_TIME_PERIOD = os.getenv('DASHBOARD_DEFAULT_TIME_PERIOD', '1 Year')  # Changed from 'All Data'