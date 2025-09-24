"""
Economic Data Dashboard - Main Streamlit Application
"""
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import logging

# Import local modules
from config import (
    DASHBOARD_TITLE, PAGE_ICON, CACHE_TTL,
    MAX_CHART_POINTS, DEFAULT_TIME_PERIOD, PERFORMANCE_MODE,
    MAX_TIMESERIES_RECORDS, MAX_BOND_RECORDS
)
from data_loader import (
    load_fed_funds_daily, load_fed_funds_daily_aggregated, load_fed_funds_monthly, load_unemployment_rate,
    load_sp500, load_sp500_aggregated, load_vix, load_vix_aggregated, load_treasury_yields, load_treasury_yields_aggregated, load_cpi, load_gdp, load_pe_ratios,
    get_latest_metrics, get_uk_latest_metrics, filter_data_by_date_range, calculate_aggregation_level, optimize_for_charting,
    load_uk_cpi, load_uk_unemployment, load_uk_gdp, load_uk_bank_rate, load_uk_daily_bank_rate, load_uk_daily_bank_rate_aggregated,
    load_boe_yield_curves, load_boe_yield_curves_aggregated, load_boe_yield_curves_latest, 
    load_boe_yield_curves_selective, load_boe_yield_curves_aggregated_selective, load_ftse_100,
    load_gilt_market_prices, load_gilt_market_prices_latest,
    load_index_linked_gilt_prices, load_index_linked_gilt_prices_latest,
    load_corporate_bond_prices, load_corporate_bond_prices_latest,
    load_etf_nav_history, load_etf_price_history, load_etf_latest_data, load_etf_arbitrage_opportunities, load_etf_combined_data,
    load_german_bund_yields, load_german_bund_yields_aggregated, load_german_bund_yields_selective, load_german_bund_yields_latest,
    get_database_connection
)
from charts.economic_indicators import (
    create_fed_funds_chart, create_fed_funds_daily_chart, create_fed_funds_monthly_chart,
    create_unemployment_chart, create_cpi_chart, create_gdp_chart, create_economic_summary_metrics
)
from charts.market_data import (
    create_sp500_chart, create_vix_chart, create_treasury_yield_curve,
    create_treasury_historical_chart, create_pe_ratios_chart, create_market_summary_metrics
)
from charts.uk_indicators import (
    create_uk_cpi_chart, create_uk_unemployment_chart, create_uk_gdp_chart,
    create_uk_bank_rate_chart, create_boe_yield_curves_comprehensive, 
    create_boe_yield_curve_single_type, create_boe_historical_yields_chart,
    create_ftse_100_chart, create_uk_summary_metrics,
    create_gilt_market_prices_chart, create_gilt_prices_summary_table,
    create_gilt_yield_comparison_chart, create_breakeven_inflation_chart,
    create_breakeven_current_levels_chart, create_breakeven_trading_opportunities,
    create_comprehensive_bond_market_chart
)
from charts.etf_analysis import (
    create_etf_premium_discount_chart, create_etf_performance_comparison_chart,
    create_etf_arbitrage_opportunities_table, create_etf_summary_metrics,
    create_etf_trading_signals_chart, create_cross_etf_analysis_chart
)
from charts.cross_market import (
    create_cross_market_yield_comparison, create_cross_market_spreads_chart,
    create_yield_curve_shapes_comparison, create_arbitrage_opportunities_table,
    create_policy_rate_divergence_chart
)
from ytm_calculator import create_ytm_calculator_page

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title=DASHBOARD_TITLE,
    page_icon=PAGE_ICON,
    layout="wide",
    initial_sidebar_state="expanded"
)

def main():
    """Main dashboard application."""
    st.title(DASHBOARD_TITLE)
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Choose a page:",
        ["Overview", "Economic Indicators", "Market Data", "UK Economic Indicators", "UK Market Data", "Cross-Market Analysis", "ETF Analysis", "YTM Calculator", "Data Status"]
    )
    
    # Date range controls
    st.sidebar.title("📅 Date Range")
    
    # Preset time periods
    # Get the index for the default time period
    time_periods = ["1 Year", "2 Years", "5 Years", "10 Years", "25 Years", "All Data"]
    default_index = time_periods.index(DEFAULT_TIME_PERIOD) if DEFAULT_TIME_PERIOD in time_periods else 0
    
    time_period = st.sidebar.selectbox(
        "Select time period:",
        time_periods,
        index=default_index,
        help="Longer periods automatically use downsampling for better performance"
    )
    
    # Convert to date range
    end_date = datetime.now()
    if time_period == "1 Year":
        start_date = end_date - timedelta(days=365)
    elif time_period == "2 Years":
        start_date = end_date - timedelta(days=730)
    elif time_period == "5 Years":
        start_date = end_date - timedelta(days=1825)
    elif time_period == "10 Years":
        start_date = end_date - timedelta(days=3650)
    elif time_period == "25 Years":
        start_date = end_date - timedelta(days=9125)  # 25 years * 365 days
    else:  # All Data
        start_date = datetime(1950, 1, 1)  # Far back date to access all historical data
    
    
    # Store date range in session state for use in pages
    st.session_state.date_range = (start_date, end_date)
    
    # Main content area
    if page == "Overview":
        show_overview()
    elif page == "Economic Indicators":
        show_economic_indicators()
    elif page == "Market Data":
        show_market_data()
    elif page == "UK Economic Indicators":
        show_uk_economic_indicators()
    elif page == "UK Market Data":
        show_uk_market_data()
    elif page == "Cross-Market Analysis":
        show_cross_market_analysis()
    elif page == "ETF Analysis":
        show_etf_analysis()
    elif page == "YTM Calculator":
        create_ytm_calculator_page()
    elif page == "Data Status":
        show_data_status()

def show_overview():
    """Display overview dashboard page."""
    st.header("📊 Economic Data Overview")
    
    # Performance monitoring section
    if st.checkbox("📊 Show Performance Metrics", help="Display data loading and chart optimization metrics"):
        perf_col1, perf_col2, perf_col3 = st.columns(3)
        
        with perf_col1:
            cache_info = st.cache_data.get_stats()
            st.metric("Cache Hits", f"{len(cache_info) if cache_info else 0}")
        
        with perf_col2:
            if hasattr(st.session_state, 'date_range'):
                start_date, end_date = st.session_state.date_range
                time_span = (end_date - start_date).days
                st.metric("Time Span", f"{time_span} days")
            else:
                st.metric("Time Span", "N/A")
        
        with perf_col3:
            performance_mode = getattr(st.session_state, 'performance_mode', 'Auto (Recommended)')
            st.metric("Performance Mode", performance_mode)
    
    # Load latest metrics
    with st.spinner("Loading latest metrics..."):
        metrics = get_latest_metrics()
        uk_metrics = get_uk_latest_metrics()
    
    if not metrics and not uk_metrics:
        st.warning("No data available. Please check your database connection.")
        return
    
    # Create two columns for US and UK data
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🇺🇸 US Economic Indicators")
        if metrics:
            create_economic_summary_metrics(metrics)
            st.subheader("🇺🇸 US Market Indicators")  
            create_market_summary_metrics(metrics)
        else:
            st.info("No US data available")
    
    with col2:
        st.subheader("🇬🇧 UK Economic Indicators")
        if uk_metrics:
            create_uk_summary_metrics(uk_metrics)
        else:
            st.info("No UK data available")
    
    # Quick charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Fed Funds Rate")
        
        # Use intelligent loading with date range
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            daily_fed = load_fed_funds_daily(start_date, end_date)
        else:
            daily_fed = load_fed_funds_daily()
        
        if not daily_fed.empty:
            # Show data point count
            original_count = len(daily_fed)
            
            # Apply chart-level optimization if needed
            if len(daily_fed) > MAX_CHART_POINTS:
                daily_fed = optimize_for_charting(daily_fed)
                st.caption(f"📊 Chart optimized: {original_count:,} → {len(daily_fed):,} points")
            else:
                st.caption(f"📊 Data points: {original_count:,}")
                
            fig = create_fed_funds_daily_chart(daily_fed)
            if fig:
                st.plotly_chart(fig, width='stretch', key="overview_fed")
    
    with col2:
        st.subheader("S&P 500")
        
        # Use intelligent loading with date range  
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            sp500 = load_sp500(start_date, end_date)
        else:
            sp500 = load_sp500()
        
        if not sp500.empty:
            # Show data point count
            original_count = len(sp500)
            
            # Apply chart-level optimization if needed
            if len(sp500) > MAX_CHART_POINTS:
                sp500 = optimize_for_charting(sp500)
                st.caption(f"📊 Chart optimized: {original_count:,} → {len(sp500):,} points")
            else:
                st.caption(f"📊 Data points: {original_count:,}")
                
            fig = create_sp500_chart(sp500)
            if fig:
                st.plotly_chart(fig, width='stretch', key="overview_sp500")

def show_economic_indicators():
    """Display economic indicators page."""
    st.header("📈 Economic Indicators")
    
    # Federal Funds Rate
    st.subheader("Federal Funds Rate")
    with st.spinner("Loading Federal Funds Rate data..."):
        monthly_fed = load_fed_funds_monthly()
        
        # Apply date filtering
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            monthly_fed = filter_data_by_date_range(monthly_fed, start_date, end_date)
    
    if not monthly_fed.empty:
        fig = create_fed_funds_monthly_chart(monthly_fed)
        if fig:
            st.plotly_chart(fig, width='stretch', key="econ_fed")
    else:
        st.info("No Federal Funds Rate data available")
    
    # Unemployment Rate
    st.subheader("Unemployment Rate")
    with st.spinner("Loading unemployment data..."):
        unemployment = load_unemployment_rate()
        
        # Apply date filtering from sidebar selection
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            unemployment = filter_data_by_date_range(unemployment, start_date, end_date)
    
    if not unemployment.empty:
        fig = create_unemployment_chart(unemployment)
        if fig:
            st.plotly_chart(fig, width='stretch', key="econ_unemployment")
    else:
        st.info("No unemployment data available")
    
    # Consumer Price Index
    st.subheader("Consumer Price Index")
    with st.spinner("Loading CPI data..."):
        cpi = load_cpi()
        
        # Apply date filtering from sidebar selection
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            cpi = filter_data_by_date_range(cpi, start_date, end_date)
    
    if not cpi.empty:
        fig = create_cpi_chart(cpi)
        if fig:
            st.plotly_chart(fig, width='stretch', key="econ_cpi")
    else:
        st.info("No CPI data available")
    
    # GDP Growth Rate
    st.subheader("Gross Domestic Product (GDP)")
    with st.spinner("Loading GDP data..."):
        gdp = load_gdp()
        
        # Apply date filtering from sidebar selection
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            gdp = filter_data_by_date_range(gdp, start_date, end_date)
    
    if not gdp.empty:
        fig = create_gdp_chart(gdp)
        if fig:
            st.plotly_chart(fig, width='stretch', key="econ_gdp")
    else:
        st.info("No GDP data available")

def show_market_data():
    """Display market data page."""
    st.header("📊 Market Data")
    
    # S&P 500
    st.subheader("S&P 500 Index")
    with st.spinner("Loading S&P 500 data..."):
        # Use intelligent loading with date range
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            sp500 = load_sp500(start_date, end_date)
        else:
            sp500 = load_sp500()
    
    if not sp500.empty:
        fig = create_sp500_chart(sp500)
        if fig:
            st.plotly_chart(fig, width='stretch', key="market_sp500")
    else:
        st.info("No S&P 500 data available")
    
    # VIX  
    st.subheader("VIX Volatility Index")
    with st.spinner("Loading VIX data..."):
        # Use intelligent loading with date range
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            vix = load_vix(start_date, end_date)
        else:
            vix = load_vix()
    
    if not vix.empty:
        fig = create_vix_chart(vix)
        if fig:
            st.plotly_chart(fig, width='stretch', key="market_vix")
    else:
        st.info("No VIX data available")
    
    # Treasury Yields
    st.subheader("Treasury Yield Curve")
    with st.spinner("Loading Treasury yields data..."):
        # Use intelligent loading with date range
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            treasury = load_treasury_yields(start_date, end_date)
        else:
            treasury = load_treasury_yields()
    
    if not treasury.empty:
        # Current yield curve
        fig_curve = create_treasury_yield_curve(treasury)
        if fig_curve:
            st.plotly_chart(fig_curve, width='stretch', key="market_treasury_curve")
        
        # Historical yields
        st.subheader("Historical Treasury Yields")
        selected_maturities = st.multiselect(
            "Select maturities to display:",
            options=['1M', '3M', '6M', '1Y', '2Y', '5Y', '7Y', '10Y', '20Y', '30Y'],
            default=['2Y', '10Y', '30Y']
        )
        
        if selected_maturities:
            fig_historical = create_treasury_historical_chart(treasury, selected_maturities)
            if fig_historical:
                st.plotly_chart(fig_historical, width='stretch', key="market_treasury_historical")
    else:
        st.info("No Treasury yields data available")
    
    # P/E Ratios
    st.subheader("Price-to-Earnings Ratios")
    with st.spinner("Loading P/E ratios data..."):
        pe_ratios = load_pe_ratios()
        
        # Apply date filtering from sidebar selection
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            pe_ratios = filter_data_by_date_range(pe_ratios, start_date, end_date)
    
    if not pe_ratios.empty:
        fig = create_pe_ratios_chart(pe_ratios)
        if fig:
            st.plotly_chart(fig, width='stretch', key="market_pe_ratios")
    else:
        st.info("No P/E ratios data available")

def show_data_status():
    """Display data status and diagnostics."""
    st.header("🔍 Data Status")
    
    # Data availability check using efficient SQL queries
    st.subheader("Data Availability")
    
    # Map table names to display names
    data_tables = [
        ("Daily Fed Funds Rate", "daily_federal_funds_rate", "date"),
        ("Monthly Fed Funds Rate", "federal_funds_rate", "date"), 
        ("Unemployment Rate", "unemployment_rate", "date"),
        ("S&P 500 Index", "sp500_index", "date"),
        ("VIX Index", "vix_index", "date"),
        ("Treasury Yields", "fred_treasury_yields", "date"),
        ("Consumer Price Index", "consumer_price_index", "date"),
        ("GDP", "gross_domestic_product", "quarter"),
        ("P/E Ratios", "pe_ratios", "date"),
        ("UK Consumer Price Index", "uk_consumer_price_index", "date"),
        ("UK Unemployment Rate", "uk_unemployment_rate", "date"),
        ("UK GDP (Monthly)", "uk_gross_domestic_product", "date"),
        ("UK Bank Rate", "uk_monthly_bank_rate", "date"),
        ("BoE Yield Curves", "boe_yield_curves", "date"),
        ("FTSE 100 Index", "ftse_100_index", "date"),
        ("Gilt Market Prices", "gilt_market_prices", "scraped_date"),
        ("Index-Linked Gilt Prices", "index_linked_gilt_prices", "scraped_date"),
        ("Corporate Bond Prices", "corporate_bond_prices", "scraped_date"),
        ("ETF NAV History", "etf_nav_history", "date"),
        ("ETF Price History", "etf_price_history", "date")
    ]
    
    with st.spinner("Checking data status..."):
        status_data = []
        
        try:
            conn = get_database_connection()
            
            for display_name, table_name, date_column in data_tables:
                try:
                    # Use efficient COUNT and MIN/MAX queries
                    query = f"""
                    SELECT 
                        COUNT(*) as record_count,
                        MIN({date_column}) as earliest_date,
                        MAX({date_column}) as latest_date
                    FROM {table_name}
                    """
                    
                    result = pd.read_sql_query(query, conn)
                    
                    if len(result) > 0 and result.iloc[0]['record_count'] > 0:
                        status = "✅ Available"
                        record_count = f"{result.iloc[0]['record_count']:,}"
                        earliest_date = pd.to_datetime(result.iloc[0]['earliest_date']).strftime('%Y-%m-%d')
                        latest_date = pd.to_datetime(result.iloc[0]['latest_date']).strftime('%Y-%m-%d')
                    else:
                        status = "❌ No Data"
                        record_count = "0"
                        earliest_date = "N/A"
                        latest_date = "N/A"
                        
                except Exception as e:
                    status = f"⚠️ Error: {str(e)[:30]}..."
                    record_count = "Unknown"
                    earliest_date = "N/A"
                    latest_date = "N/A"
                
                status_data.append({
                    "Data Source": display_name,
                    "Database Table": table_name,
                    "Status": status,
                    "Records": record_count,
                    "Earliest Date": earliest_date,
                    "Latest Date": latest_date
                })
            
            conn.close()
            
        except Exception as e:
            st.error(f"Database connection error: {str(e)}")
            return
    
    status_df = pd.DataFrame(status_data)
    st.dataframe(status_df, width='stretch')
    
    # Database connection info
    st.subheader("Database Information")
    from config import DATABASE_URL
    if DATABASE_URL:
        # Hide credentials in display
        display_url = DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else "Configured"
        st.success(f"Database connected: {display_url}")
    else:
        st.error("DATABASE_URL not configured")
    
    # Cache management
    st.subheader("Cache Management")
    st.write("Data is cached for 5 minutes to improve performance.")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Clear Data Cache"):
            st.cache_data.clear()
            st.success("Data cache cleared!")
    
    with col2:
        cache_ttl_minutes = CACHE_TTL // 60
        st.metric("Cache TTL", f"{cache_ttl_minutes} minutes")

def show_uk_economic_indicators():
    """Display UK economic indicators page."""
    st.header("🇬🇧 UK Economic Indicators")
    
    # UK Bank Rate
    st.subheader("UK Bank Rate (Monthly)")
    with st.spinner("Loading UK Bank Rate data..."):
        uk_bank_rate = load_uk_bank_rate()
        
        # Apply date filtering
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            uk_bank_rate = filter_data_by_date_range(uk_bank_rate, start_date, end_date)
    
    if not uk_bank_rate.empty:
        fig = create_uk_bank_rate_chart(uk_bank_rate)
        if fig:
            st.plotly_chart(fig, width='stretch', key="uk_bank_rate")
    else:
        st.info("No UK Bank Rate data available")
    
    # UK Consumer Price Index
    st.subheader("UK Consumer Price Index (CPIH)")
    with st.spinner("Loading UK CPI data..."):
        uk_cpi = load_uk_cpi()
        
        # Apply date filtering
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            uk_cpi = filter_data_by_date_range(uk_cpi, start_date, end_date)
    
    if not uk_cpi.empty:
        fig = create_uk_cpi_chart(uk_cpi)
        if fig:
            st.plotly_chart(fig, width='stretch', key="uk_cpi")
    else:
        st.info("No UK CPI data available")
    
    # UK Unemployment Rate
    st.subheader("UK Unemployment Rate")
    with st.spinner("Loading UK unemployment data..."):
        uk_unemployment_raw = load_uk_unemployment()
        uk_unemployment = uk_unemployment_raw.copy()
        
        # Apply date filtering
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            uk_unemployment = filter_data_by_date_range(uk_unemployment, start_date, end_date)
    
    if not uk_unemployment.empty:
        fig = create_uk_unemployment_chart(uk_unemployment)
        if fig:
            st.plotly_chart(fig, width='stretch', key="uk_unemployment")
    else:
        if not uk_unemployment_raw.empty:
            # Data exists but filtered out by date range
            data_start = uk_unemployment_raw['date'].min().strftime('%Y-%m-%d')
            data_end = uk_unemployment_raw['date'].max().strftime('%Y-%m-%d') 
            current_range_start = st.session_state.date_range[0].strftime('%Y-%m-%d') if hasattr(st.session_state, 'date_range') else "Unknown"
            current_range_end = st.session_state.date_range[1].strftime('%Y-%m-%d') if hasattr(st.session_state, 'date_range') else "Unknown"
            
            st.warning(f"""
            UK unemployment data is available from **{data_start}** to **{data_end}**, 
            but your selected date range (**{current_range_start}** to **{current_range_end}**) 
            doesn't include this data.
            
            💡 **Try changing the date range in the sidebar to "All Data" or "25 Years" to see this historical data.**
            """)
        else:
            st.info("No UK unemployment data available")
    
    # UK GDP
    st.subheader("UK Gross Domestic Product (Monthly)")
    with st.spinner("Loading UK GDP data..."):
        uk_gdp = load_uk_gdp()
        
        # Apply date filtering
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            uk_gdp = filter_data_by_date_range(uk_gdp, start_date, end_date)
    
    if not uk_gdp.empty:
        fig = create_uk_gdp_chart(uk_gdp)
        if fig:
            st.plotly_chart(fig, width='stretch', key="uk_gdp")
    else:
        st.info("No UK GDP data available")

def show_uk_market_data():
    """Display UK market data page."""
    st.header("🇬🇧 UK Market Data")
    
    # FTSE 100 Index
    st.subheader("FTSE 100 Index")
    with st.spinner("Loading FTSE 100 data..."):
        # Use intelligent loading with date range
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            ftse_100 = load_ftse_100(start_date, end_date)
        else:
            ftse_100 = load_ftse_100()
    
    if not ftse_100.empty:
        fig = create_ftse_100_chart(ftse_100)
        if fig:
            st.plotly_chart(fig, width='stretch', key="ftse_100")
    else:
        st.info("No FTSE 100 data available")
    
    # UK Yield Curves - Comprehensive BoE Data
    st.subheader("UK Yield Curves (Bank of England)")
    with st.spinner("Loading comprehensive BoE yield curve data..."):
        boe_yield_curves = load_boe_yield_curves_latest()
    
    if not boe_yield_curves.empty:
        # Main chart: All 4 yield types on same chart
        st.subheader("Current Yield Curves (All Types)")
        fig_comprehensive = create_boe_yield_curves_comprehensive(boe_yield_curves)
        if fig_comprehensive:
            st.plotly_chart(fig_comprehensive, width='stretch', key="boe_comprehensive_curves")
        
        # Individual yield type selector
        st.subheader("Individual Yield Curve")
        selected_yield_type = st.selectbox(
            "Select yield type:",
            options=['nominal', 'real', 'inflation', 'ois'],
            index=0,
            help="Nominal: standard government bonds; Real: inflation-adjusted; Inflation: breakeven inflation; OIS: overnight indexed swaps"
        )
        
        fig_single = create_boe_yield_curve_single_type(boe_yield_curves, selected_yield_type)
        if fig_single:
            st.plotly_chart(fig_single, width='stretch', key=f"boe_{selected_yield_type}_curve")
        
        # Historical trends
        st.subheader("Historical Yield Trends")
        
        # Step 1: Get available yield types and maturities (cached in session state)
        if 'boe_metadata' not in st.session_state:
            with st.spinner("Loading available yield data options..."):
                metadata_query = """
                SELECT DISTINCT yield_type, maturity_years 
                FROM boe_yield_curves 
                ORDER BY yield_type, maturity_years
                """
                conn = get_database_connection()
                metadata_df = pd.read_sql_query(metadata_query, conn)
                conn.close()
                
                available_yield_types = sorted(metadata_df['yield_type'].unique())
                all_available_maturities = sorted(metadata_df['maturity_years'].unique())
                
                # Cache in session state
                st.session_state.boe_metadata = {
                    'yield_types': available_yield_types,
                    'maturities': all_available_maturities,
                    'metadata_df': metadata_df
                }
        else:
            # Use cached metadata
            available_yield_types = st.session_state.boe_metadata['yield_types']
            all_available_maturities = st.session_state.boe_metadata['maturities']
            metadata_df = st.session_state.boe_metadata['metadata_df']
        
        # Step 2: User selections
        col1, col2 = st.columns(2)
        with col1:
            default_yield_type = 'nominal' if 'nominal' in available_yield_types else available_yield_types[0]
            hist_yield_type = st.selectbox(
                "Yield type for historical view:",
                options=available_yield_types,
                index=available_yield_types.index(default_yield_type),
                key="hist_yield_type"
            )
        with col2:
            # Filter maturities available for the selected yield type
            type_maturities = sorted(metadata_df[metadata_df['yield_type'] == hist_yield_type]['maturity_years'].unique())
            available_maturities = type_maturities if type_maturities else all_available_maturities
            
            # Pick sensible defaults from available maturities
            if available_maturities:
                default_maturities = []
                preferred_maturities = [2, 5, 10, 20, 30]
                for pref in preferred_maturities:
                    if pref in available_maturities:
                        default_maturities.append(pref)
                    if len(default_maturities) >= 3:
                        break
                
                # If we don't have enough preferred maturities, add others
                if len(default_maturities) < 3:
                    for mat in available_maturities:
                        if mat not in default_maturities:
                            default_maturities.append(mat)
                        if len(default_maturities) >= 3:
                            break
            else:
                default_maturities = []
            
            selected_maturities = st.multiselect(
                "Select maturities (years):",
                options=available_maturities,
                default=default_maturities,
                help=f"Available maturities for {hist_yield_type}: {available_maturities}"
            )
        
        # Step 3: Load only the selected data
        if selected_maturities:
            with st.spinner(f"Loading {hist_yield_type} yield data for {len(selected_maturities)} maturities..."):
                # Get time span for aggregation logic
                if hasattr(st.session_state, 'date_range'):
                    start_date, end_date = st.session_state.date_range
                    time_span_days = (end_date - start_date).days
                else:
                    time_span_days = 365  # Default to 1 year
                
                # Load only the selected yield type and maturities
                boe_historical = load_boe_yield_curves_aggregated_selective(
                    time_span_days=time_span_days,
                    yield_types=[hist_yield_type],
                    maturities=selected_maturities,
                    key_maturities_only=False
                )
                
                # Apply date filtering if needed
                if hasattr(st.session_state, 'date_range') and not boe_historical.empty:
                    start_date, end_date = st.session_state.date_range
                    boe_historical = boe_historical[
                        (boe_historical['date'] >= start_date) & 
                        (boe_historical['date'] <= end_date)
                    ]
            
            if not boe_historical.empty:
                # Show optimized data loading statistics
                st.caption(f"📊 Selectively loaded {len(boe_historical):,} data points for {hist_yield_type} yields ({len(selected_maturities)} maturities) from {boe_historical['date'].min().strftime('%Y-%m-%d')} to {boe_historical['date'].max().strftime('%Y-%m-%d')}")
                
                fig_historical = create_boe_historical_yields_chart(
                    boe_historical, hist_yield_type, selected_maturities
                )
                if fig_historical:
                    st.plotly_chart(fig_historical, width='stretch', key="boe_historical_yields")
                else:
                    st.warning("No data available for the selected yield type and maturities combination.")
            else:
                st.warning("No data available for the selected combination. Try adjusting the date range or selections.")
        else:
            st.info("Please select at least one maturity to display historical yield trends.")
    else:
        st.info("No BoE yield curve data available - please check data collection status")
    
    # Breakeven Inflation Analysis
    st.subheader("📈 Breakeven Inflation Analysis")
    st.write("Market-implied inflation expectations with trading signals based on your Gilt Market Analysis Guide")
    
    if not boe_yield_curves.empty:
        # Check if we have inflation/breakeven data
        boe_full_data = load_boe_yield_curves(key_maturities_only=True)
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            boe_full_data = filter_data_by_date_range(boe_full_data, start_date, end_date)
        
        inflation_data = boe_full_data[boe_full_data['yield_type'] == 'inflation'] if not boe_full_data.empty else pd.DataFrame()
        
        if not inflation_data.empty:
            # Historical breakeven trends
            st.subheader("Breakeven Inflation Trends")
            fig_breakeven_trends = create_breakeven_inflation_chart(boe_full_data)
            if fig_breakeven_trends:
                st.plotly_chart(fig_breakeven_trends, width='stretch', key="breakeven_trends")
            
            # Current breakeven levels with signals
            col1, col2 = st.columns([1, 1])
            
            with col1:
                st.subheader("Current Breakeven Levels")
                fig_current_levels = create_breakeven_current_levels_chart(load_boe_yield_curves_latest())
                if fig_current_levels:
                    st.plotly_chart(fig_current_levels, width='stretch', key="current_breakevens")
            
            with col2:
                st.subheader("Trading Opportunities")
                opportunities_df = create_breakeven_trading_opportunities(load_boe_yield_curves_latest())
                if opportunities_df is not None and not opportunities_df.empty:
                    st.dataframe(opportunities_df, width='stretch', key="breakeven_opportunities")
                
                # Add interpretation guide
                with st.expander("💡 How to Interpret Signals"):
                    st.markdown("""
                    **🔴 RICH (>3.5% for 10Y)**: Market overestimating inflation
                    - **Strategy**: Buy nominal gilts, sell index-linked gilts
                    - **ETF Trade**: Buy IGLT (gilts), sell INXG (index-linked)
                    
                    **🟢 CHEAP (<2.0% for 10Y)**: Market underestimating inflation
                    - **Strategy**: Buy index-linked gilts, sell nominal gilts
                    - **ETF Trade**: Buy INXG (index-linked), sell IGLT (gilts)
                    
                    **🔵 FAIR (2.0%-3.5%)**: Close to BoE 2% target
                    - **Strategy**: Monitor for directional changes
                    
                    **Thresholds from your Gilt Market Analysis Guide**
                    """)
        else:
            st.info("No breakeven inflation data available - this may indicate the data collection needs to be enabled")
            st.write("💡 Breakeven data comes from the BoE comprehensive yield curves (inflation type)")
    else:
        st.info("Breakeven analysis requires BoE yield curve data")
    
    # Comprehensive Bond Market Analysis
    st.subheader("🔍 Comprehensive UK Bond Market Analysis")
    st.write("Complete analysis of Government Gilts, Index-Linked Gilts, and Corporate Bonds")
    
    with st.spinner("Loading comprehensive bond market data..."):
        gilt_market_prices = load_gilt_market_prices_latest()
        index_linked_prices = load_index_linked_gilt_prices_latest()
        corporate_bond_prices = load_corporate_bond_prices_latest()
    
    if not gilt_market_prices.empty or not index_linked_prices.empty or not corporate_bond_prices.empty:
        # Create comprehensive analysis chart
        fig_comprehensive = create_comprehensive_bond_market_chart(
            gilt_market_prices, index_linked_prices, corporate_bond_prices
        )
        if fig_comprehensive:
            st.plotly_chart(fig_comprehensive, width='stretch', key="comprehensive_bond_analysis")
        
        # Summary metrics for all bond types
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Government Gilts",
                f"{len(gilt_market_prices)} bonds" if not gilt_market_prices.empty else "0 bonds",
                f"Avg YTM: {(gilt_market_prices['ytm'].mean() * 100):.2f}%" if not gilt_market_prices.empty else None
            )
        
        with col2:
            st.metric(
                "Index-Linked Gilts", 
                f"{len(index_linked_prices)} bonds" if not index_linked_prices.empty else "0 bonds",
                f"Avg Real Yield: {(index_linked_prices['real_yield'].mean() * 100):.2f}%" if not index_linked_prices.empty else None
            )
        
        with col3:
            st.metric(
                "Corporate Bonds",
                f"{len(corporate_bond_prices)} bonds" if not corporate_bond_prices.empty else "0 bonds", 
                f"Avg YTM: {(corporate_bond_prices['ytm'].mean() * 100):.2f}%" if not corporate_bond_prices.empty else None
            )
        
        # Key insights
        with st.expander("📊 Market Insights"):
            if not gilt_market_prices.empty and not corporate_bond_prices.empty:
                # Calculate average credit spread
                avg_govt_ytm = gilt_market_prices['ytm'].mean() * 100
                avg_corp_ytm = corporate_bond_prices['ytm'].mean() * 100
                avg_spread = avg_corp_ytm - avg_govt_ytm
                
                st.write(f"**Average Credit Spread**: {avg_spread:.0f} basis points")
                st.write(f"**Government Yield**: {avg_govt_ytm:.2f}%")
                st.write(f"**Corporate Yield**: {avg_corp_ytm:.2f}%")
            
            if not gilt_market_prices.empty and not index_linked_prices.empty:
                # Calculate breakeven inflation estimate
                avg_nominal_ytm = gilt_market_prices['ytm'].mean() * 100
                avg_real_yield = index_linked_prices['real_yield'].mean() * 100
                implied_inflation = avg_nominal_ytm - avg_real_yield
                
                st.write(f"**Implied Breakeven Inflation**: {implied_inflation:.2f}%")
                st.write("_Difference between average nominal and real yields_")
    
    else:
        st.info("No bond market data available - please check data collection status")
    
    # Real-time Gilt Market Prices (Detailed Analysis)
    st.subheader("📈 Government Gilts - Detailed Analysis")
    st.write("Live broker prices from Hargreaves Lansdown with YTM calculations and tax analysis")
    
    with st.spinner("Loading gilt market prices..."):
        gilt_market_prices = load_gilt_market_prices_latest()
    
    if not gilt_market_prices.empty:
        # Main gilt analysis chart (2x2 subplots)
        fig_gilt_analysis = create_gilt_market_prices_chart(gilt_market_prices)
        if fig_gilt_analysis:
            st.plotly_chart(fig_gilt_analysis, width='stretch', key="gilt_market_analysis")
        
        # Summary table of highest yielding gilts
        st.subheader("Top 10 Highest Yielding Gilts")
        gilt_summary_table = create_gilt_prices_summary_table(gilt_market_prices)
        if gilt_summary_table is not None:
            st.dataframe(gilt_summary_table, width='stretch', key="gilt_summary_table")
        
        # Comparison chart: BoE official curves vs market prices
        if not boe_yield_curves.empty:
            st.subheader("Yield Comparison: Official BoE vs Market Prices")
            st.write("Compare official Bank of England yield curves with real-time broker pricing")
            
            with st.spinner("Creating yield comparison..."):
                boe_full_data = load_boe_yield_curves_latest()
                fig_comparison = create_gilt_yield_comparison_chart(boe_full_data, gilt_market_prices)
                
                if fig_comparison:
                    st.plotly_chart(fig_comparison, width='stretch', key="gilt_boe_comparison")
                
                st.info("""
                💡 **Understanding the Comparison:**
                - **BoE Official**: Theoretical yield curves from government data
                - **Market Prices**: Real-time broker prices with bid/ask spreads
                - **Differences**: May indicate market sentiment, liquidity premiums, or arbitrage opportunities
                """)
        
        # Gilt market insights
        with st.expander("📊 Gilt Market Analysis Insights"):
            latest_scrape = gilt_market_prices['scraped_date'].iloc[0]
            total_gilts = len(gilt_market_prices)
            avg_ytm = (gilt_market_prices['ytm'] * 100).mean()
            avg_after_tax_ytm = (gilt_market_prices['after_tax_ytm'] * 100).mean()
            tax_impact = avg_ytm - avg_after_tax_ytm
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("📈 Total Gilts", f"{total_gilts}")
            with col2:
                st.metric("📊 Avg YTM", f"{avg_ytm:.2f}%")
            with col3:
                st.metric("💰 Avg After-tax YTM", f"{avg_after_tax_ytm:.2f}%")
            with col4:
                st.metric("🏛️ Tax Impact", f"{tax_impact:.2f}%")
            
            st.write(f"""
            **Data freshness:** {latest_scrape.strftime('%Y-%m-%d %H:%M:%S')}
            
            **Tax assumptions:** 30% tax on coupon payments, 0% tax on capital gains (typical UK gilt treatment)
            
            **Analysis covers:** Clean prices, accrued interest, dirty prices, pre-tax and after-tax yields
            """)
    
    else:
        st.info("No gilt market price data available - please check data collection status")
        st.write("💡 Gilt market prices are collected daily via the Airflow pipeline from Hargreaves Lansdown broker.")

def show_etf_analysis():
    """Display ETF analysis page implementing strategies from Gilt Market Analysis Guide."""
    st.header("📈 ETF Analysis & Arbitrage Opportunities")
    
    st.markdown("""
    **UK Gilt ETF Arbitrage Strategies** - Based on your Gilt Market Analysis Guide
    
    This page implements ETF arbitrage analysis for:
    - **IGLT**: iShares Core UK Gilts UCITS ETF (Broad gilt market exposure)
    - **VGOV**: Vanguard UK Gilt UCITS ETF (Low-cost gilt fund)  
    - **INXG**: iShares UK Index-Linked Gilts UCITS ETF (Inflation-protected bonds)
    - **GLTY**: SSGA SPDR Bloomberg UK Gilt ETF (Additional gilt exposure)
    """)
    
    # ETF selector
    available_etfs = ['IGLT', 'VGOV', 'INXG', 'GLTY']
    selected_etfs = st.multiselect(
        "Select ETFs to analyze:",
        options=available_etfs,
        default=available_etfs,
        help="Choose which UK gilt ETFs to include in the analysis"
    )
    
    if not selected_etfs:
        st.warning("Please select at least one ETF to analyze.")
        return
    
    # Load ETF data
    with st.spinner("Loading ETF data..."):
        # Get date range from session state
        start_date, end_date = None, None
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
        
        # Load data
        latest_data = load_etf_latest_data(selected_etfs)
        nav_history = load_etf_nav_history(selected_etfs, start_date, end_date)
        price_history = load_etf_price_history(selected_etfs, start_date, end_date)
        combined_data = load_etf_combined_data(selected_etfs, start_date, end_date)  # NAV + market prices for premium/discount
        arbitrage_opportunities = load_etf_arbitrage_opportunities()
        
        # Filter arbitrage opportunities to selected ETFs
        if not arbitrage_opportunities.empty:
            arbitrage_opportunities = arbitrage_opportunities[
                arbitrage_opportunities['etf_ticker'].isin(selected_etfs)
            ]
    
    # Check if we have data
    if latest_data.empty and nav_history.empty and combined_data.empty:
        st.warning("No ETF data available. Please check the data collection pipeline.")
        st.info("💡 ETF data is collected daily via the Airflow pipeline from iShares, Vanguard, and other providers.")
        return
    
    # Summary Metrics
    st.subheader("📊 ETF Market Overview")
    
    if not latest_data.empty:
        metrics = create_etf_summary_metrics(latest_data)
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "🎯 Buy Opportunities", 
                metrics.get('buy_opportunities', 0),
                help="ETFs trading at >0.5% discount to NAV"
            )
        
        with col2:
            st.metric(
                "⚠️ Sell Opportunities", 
                metrics.get('sell_opportunities', 0),
                help="ETFs trading at >0.5% premium to NAV"
            )
        
        with col3:
            st.metric(
                "✅ Fair Value ETFs", 
                metrics.get('fair_value_etfs', 0),
                help="ETFs trading within ±0.5% of NAV"
            )
        
        with col4:
            avg_premium = metrics.get('avg_premium_discount', 0)
            st.metric(
                "📈 Avg Premium/Discount", 
                f"{avg_premium:.2f}%",
                help="Average premium/discount across selected ETFs"
            )
    
    # Premium/Discount Analysis - Main Chart
    st.subheader("🎯 Premium/Discount Analysis")
    st.write("**ETF arbitrage opportunities based on your Guide thresholds:**")
    st.write("- 🟢 **BUY**: ETF discount >0.5% - potential buying opportunity")
    st.write("- 🔴 **SELL**: ETF premium >0.3% - potential selling opportunity")
    
    if not combined_data.empty:
        fig_premium_discount = create_etf_premium_discount_chart(combined_data)
        if fig_premium_discount:
            st.plotly_chart(fig_premium_discount, use_container_width=True, key="etf_premium_discount")
    else:
        st.info("Premium/discount analysis requires both ETF NAV and market price data from the same dates")
    
    # Trading Signals
    st.subheader("⚡ Current Trading Signals")
    
    if not arbitrage_opportunities.empty:
        # Trading signals chart
        fig_signals = create_etf_trading_signals_chart(arbitrage_opportunities)
        if fig_signals:
            st.plotly_chart(fig_signals, use_container_width=True, key="etf_trading_signals")
        
        # Opportunities table
        st.subheader("📋 Arbitrage Opportunities Table")
        opportunities_table = create_etf_arbitrage_opportunities_table(arbitrage_opportunities)
        if opportunities_table is not None:
            st.dataframe(
                opportunities_table,
                use_container_width=True,
                key="etf_opportunities_table"
            )
        
        # Strategy implementation guide
        with st.expander("💡 How to Implement These Strategies"):
            st.markdown("""
            **Based on your Gilt Market Analysis Guide:**
            
            ### Premium/Discount Trading
            1. **ETF Premium >0.5%**: 
               - Consider selling the ETF
               - Buy underlying gilts directly (if accessible)
               - Wait for convergence to NAV
            
            2. **ETF Discount >0.5%**:
               - Consider buying the ETF
               - Sell underlying gilts (if held)
               - Profit from convergence to NAV
            
            ### Cross-ETF Analysis
            - **IGLT vs VGOV**: Compare broad gilt exposure options
            - **IGLT vs INXG**: Nominal vs inflation-linked arbitrage
            - **Volume Analysis**: Monitor creation/redemption flows
            
            ### Risk Management
            - Monitor bid-ask spreads for liquidity
            - Consider transaction costs
            - Track institutional flow activity
            - Use stop-losses at 2x historical spread volatility
            """)
    
    else:
        st.info("No current arbitrage opportunities detected based on your thresholds")
    
    # Performance Comparison
    st.subheader("📈 ETF Performance & Risk Analysis")
    
    if not nav_history.empty:
        fig_performance = create_etf_performance_comparison_chart(nav_history, price_history)
        if fig_performance:
            st.plotly_chart(fig_performance, use_container_width=True, key="etf_performance")
    else:
        st.info("Performance analysis requires historical ETF data")
    
    # Cross-ETF Analysis (Guide Strategy)
    st.subheader("🔄 Cross-ETF Analysis: Nominal vs Index-Linked")
    st.write("**Breakeven inflation strategy implementation from your Guide**")
    
    if not nav_history.empty:
        fig_cross_etf = create_cross_etf_analysis_chart(nav_history)
        if fig_cross_etf:
            st.plotly_chart(fig_cross_etf, use_container_width=True, key="cross_etf_analysis")
        
        # Strategy explanation
        with st.expander("🎯 Cross-ETF Strategy Implementation"):
            st.markdown("""
            **From your Gilt Market Analysis Guide:**
            
            ### Breakeven Inflation Trades
            - **IGLT (nominal) vs INXG (index-linked)**: Market-implied inflation expectations
            - **Monitor the spread**: IGLT NAV growth - INXG NAV growth = implied inflation
            
            ### Trading Signals
            1. **Breakevens Too High (>3.5%)**:
               - Market overestimating inflation
               - **Trade**: Buy IGLT (nominal), sell INXG (index-linked)
               
            2. **Breakevens Too Low (<2.0%)**:
               - Market underestimating inflation  
               - **Trade**: Buy INXG (index-linked), sell IGLT (nominal)
            
            ### Sector Rotation Signals
            - **Persistent premiums/discounts**: Indicate investor sentiment shifts
            - **Volume spikes**: Signal institutional rebalancing
            - **Creation/redemption activity**: Shows supply/demand imbalances
            """)
    
    else:
        st.info("Cross-ETF analysis requires historical data for both nominal and index-linked ETFs")
    
    # Data Status
    st.subheader("📊 Data Status")
    
    data_status = []
    for etf in selected_etfs:
        etf_nav = nav_history[nav_history['etf_ticker'] == etf] if not nav_history.empty else pd.DataFrame()
        etf_price = price_history[price_history['etf_ticker'] == etf] if not price_history.empty else pd.DataFrame()
        etf_combined = combined_data[combined_data['etf_ticker'] == etf] if not combined_data.empty else pd.DataFrame()
        etf_latest = latest_data[latest_data['etf_ticker'] == etf] if not latest_data.empty else pd.DataFrame()
        
        nav_status = "✅ Available" if not etf_nav.empty else "❌ No Data"
        price_status = "✅ Available" if not etf_price.empty else "❌ No Data"
        combined_status = "✅ Available" if not etf_combined.empty else "❌ No Data"
        
        nav_latest = etf_nav['date'].max().strftime('%Y-%m-%d') if not etf_nav.empty else "N/A"
        price_latest = etf_price['date'].max().strftime('%Y-%m-%d') if not etf_price.empty else "N/A"
        
        premium_discount = "N/A"
        if not etf_latest.empty and 'premium_discount_pct' in etf_latest.columns:
            pd_val = etf_latest['premium_discount_pct'].iloc[0]
            premium_discount = f"{pd_val:.2f}%" if pd.notna(pd_val) else "N/A"
        
        data_status.append({
            'ETF': etf,
            'NAV Data (Provider)': nav_status,
            'Market Price Data (Investing.com)': price_status,
            'Combined Data (For Analysis)': combined_status,
            'Latest NAV': nav_latest,
            'Latest Price': price_latest,
            'Current Premium/Discount': premium_discount
        })
    
    status_df = pd.DataFrame(data_status)
    st.dataframe(status_df, use_container_width=True, key="etf_data_status")

def show_cross_market_analysis():
    """Display cross-market bond yield analysis and arbitrage opportunities."""
    st.header("🌍 Cross-Market Bond Analysis")
    
    st.markdown("""
    **Analyze yield differentials and arbitrage opportunities across US, UK, and German government bond markets.**
    
    This analysis supports the strategies outlined in the Gilt Market Analysis Guide:
    - **Cross-Market Spreads**: Track yield differentials for arbitrage opportunities
    - **Yield Curve Shapes**: Compare curve structures across markets  
    - **Policy Divergence**: Monitor central bank policy rate differences
    - **Arbitrage Signals**: Identify extreme spreads requiring attention
    """)
    
    # Load data for all three markets with intelligent database-level aggregation
    try:
        # Calculate time span for aggregation if date range is set
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            time_span_days = (end_date - start_date).days
        else:
            # Default to 1 year
            time_span_days = 365
            end_date = datetime.now()
            start_date = end_date - timedelta(days=time_span_days)
        
        # US Treasury yields - uses intelligent aggregation
        if hasattr(st.session_state, 'date_range'):
            us_yields = load_treasury_yields(start_date, end_date)
        else:
            us_yields = load_treasury_yields()
        
        # UK BoE yields - use aggregated function for proper downsampling
        uk_yields = load_boe_yield_curves_aggregated_selective(
            time_span_days, 
            yield_types=['nominal'], 
            key_maturities_only=True
        )
        
        # German Bund yields - use aggregated function for proper downsampling
        german_yields = load_german_bund_yields_aggregated(
            time_span_days, 
            key_maturities_only=True
        )
        
        # Policy rates for divergence analysis - use daily data with intelligent aggregation
        if hasattr(st.session_state, 'date_range'):
            # Use aggregated Fed funds data for policy rate analysis
            fed_funds = load_fed_funds_daily_aggregated((end_date - start_date).days)
            fed_funds = filter_data_by_date_range(fed_funds, start_date, end_date)
            # Use aggregated UK daily bank rate data
            uk_bank_rate = load_uk_daily_bank_rate_aggregated((end_date - start_date).days)
            uk_bank_rate = filter_data_by_date_range(uk_bank_rate, start_date, end_date)
        else:
            # Default to daily data for policy rate analysis with 1 year span
            fed_funds = load_fed_funds_daily_aggregated(365)
            uk_bank_rate = load_uk_daily_bank_rate_aggregated(365)
        
    except Exception as e:
        st.error(f"Error loading cross-market data: {str(e)}")
        return
    
    # Check if we have data
    data_available = not (us_yields.empty and uk_yields.empty and german_yields.empty)
    
    if not data_available:
        st.warning("⚠️ No cross-market yield data available. Please ensure the data collection pipelines are running.")
        return
    
    # Maturity selector
    selected_maturity = st.selectbox(
        "Select maturity for comparison:",
        [2.0, 5.0, 10.0, 30.0],
        index=2,  # Default to 10Y
        format_func=lambda x: f"{int(x)}-Year"
    )
    
    # Create tabs for different analyses
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Yield Comparison", 
        "📈 Cross-Market Spreads", 
        "🔄 Curve Shapes", 
        "⚡ Arbitrage Opportunities"
    ])
    
    with tab1:
        st.subheader(f"{int(selected_maturity)}-Year Government Bond Yields")
        
        try:
            fig_comparison = create_cross_market_yield_comparison(
                us_yields, uk_yields, german_yields, selected_maturity
            )
            if fig_comparison:
                st.plotly_chart(fig_comparison, use_container_width=True)
            else:
                st.info("Insufficient data for yield comparison chart.")
        except Exception as e:
            st.error(f"Error creating yield comparison chart: {str(e)}")
    
    with tab2:
        st.subheader("Cross-Market Yield Spreads")
        st.markdown("**Basis point spreads between government bond yields. Watch for extreme values indicating arbitrage opportunities.**")
        
        try:
            fig_spreads = create_cross_market_spreads_chart(us_yields, uk_yields, german_yields)
            if fig_spreads:
                st.plotly_chart(fig_spreads, use_container_width=True)
            else:
                st.info("Insufficient data for spreads analysis.")
        except Exception as e:
            st.error(f"Error creating spreads chart: {str(e)}")
    
    with tab3:
        st.subheader("Current Yield Curve Shapes")
        st.markdown("**Compare yield curve structures across markets for relative value analysis.**")
        
        try:
            fig_curves = create_yield_curve_shapes_comparison(us_yields, uk_yields, german_yields)
            if fig_curves:
                st.plotly_chart(fig_curves, use_container_width=True)
            else:
                st.info("Insufficient data for curve shape comparison.")
        except Exception as e:
            st.error(f"Error creating curve shapes chart: {str(e)}")
        
        # Policy rate divergence
        st.subheader("Central Bank Policy Rate Divergence (Daily)")
        try:
            fig_policy = create_policy_rate_divergence_chart(fed_funds, uk_bank_rate)
            if fig_policy:
                st.plotly_chart(fig_policy, use_container_width=True)
            else:
                st.info("Insufficient policy rate data.")
        except Exception as e:
            st.error(f"Error creating policy rate chart: {str(e)}")
    
    with tab4:
        st.subheader("Current Arbitrage Opportunities")
        st.markdown("**Live arbitrage signals based on current yield spreads and historical norms.**")
        
        try:
            arbitrage_table = create_arbitrage_opportunities_table(us_yields, uk_yields, german_yields)
            if not arbitrage_table.empty:
                # Style the table
                def highlight_signals(row):
                    if row['Signal'] == '🔴 EXTREME':
                        return ['background-color: #ffebee'] * len(row)
                    elif row['Signal'] == '🟡 OPPORTUNITY':
                        return ['background-color: #fff8e1'] * len(row)
                    else:
                        return ['background-color: #e8f5e8'] * len(row)
                
                styled_table = arbitrage_table.style.apply(highlight_signals, axis=1).format({'Spread_bp': '{:.0f}'})
                st.dataframe(styled_table, use_container_width=True)
                
                # Legend
                st.markdown("""
                **Signal Legend:**
                - 🟢 **NORMAL**: Spreads within typical ranges
                - 🟡 **OPPORTUNITY**: Spreads above normal - potential arbitrage  
                - 🔴 **EXTREME**: Spreads far above normal - high probability arbitrage
                """)
            else:
                st.info("No arbitrage opportunities data available.")
        except Exception as e:
            st.error(f"Error creating arbitrage opportunities table: {str(e)}")
        
        # Analysis notes
        st.markdown("""
        ---
        **💡 Analysis Notes:**
        - **Normal ranges** vary by maturity: 2Y (15-25bp), 10Y (25-50bp), 30Y (30-75bp)
        - **Policy-sensitive maturities** (2Y, 5Y) react quickly to central bank expectations
        - **Long-term spreads** (30Y) influenced by pension fund flows and fiscal concerns  
        - **Cross-market arbitrage** requires careful consideration of FX risk and transaction costs
        """)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        st.error(f"Application error: {str(e)}")
        logger.exception("Application error")