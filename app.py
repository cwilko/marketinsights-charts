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
    load_real_gdp_growth_components, load_real_gdp_growth_components_aggregated,
    get_latest_metrics, get_uk_latest_metrics, filter_data_by_date_range, calculate_aggregation_level, optimize_for_charting,
    load_uk_cpi, load_uk_unemployment, load_uk_gdp, load_uk_gdp_all_sectors, load_uk_gdp_all_sectors_aggregated, load_uk_gdp_sector_weights, load_uk_bank_rate, load_uk_daily_bank_rate, load_uk_daily_bank_rate_aggregated,
    load_boe_yield_curves, load_boe_yield_curves_aggregated, load_boe_yield_curves_latest, 
    load_boe_yield_curves_selective, load_boe_yield_curves_aggregated_selective, load_ftse_100,
    load_gilt_market_prices, load_gilt_market_prices_latest,
    load_index_linked_gilt_prices, load_index_linked_gilt_prices_latest,
    load_corporate_bond_prices, load_corporate_bond_prices_latest,
    load_etf_nav_history, load_etf_price_history, load_etf_latest_data, load_etf_arbitrage_opportunities, load_etf_combined_data,
    load_german_bund_yields, load_german_bund_yields_aggregated, load_german_bund_yields_selective, load_german_bund_yields_latest,
    load_uk_swap_rates, load_uk_swap_rates_aggregated, load_uk_swap_rates_latest,
    load_us_tips_yields, load_us_tips_yields_aggregated, load_us_tips_yields_latest,
    load_us_forward_inflation_expectations, load_treasury_yield_spreads, calculate_breakeven_inflation,
    load_uk_inflation_topline_data, load_uk_inflation_topline_aggregated, load_uk_inflation_hierarchy,
    load_uk_inflation_contributions, load_uk_inflation_contributions_aggregated,
    get_database_connection
)
from charts.economic_indicators import (
    create_fed_funds_chart, create_fed_funds_daily_chart, create_fed_funds_monthly_chart,
    create_unemployment_chart, create_cpi_chart, create_gdp_chart, create_economic_summary_metrics,
    create_real_gdp_growth_chart, create_gdp_forecast_vs_actual_chart, create_gdp_components_stacked_chart, 
    create_gdp_components_individual_chart, create_gdp_growth_vs_components_correlation_chart,
    create_gdp_summary_metrics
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
    create_uk_gdp_topline_growth_chart, create_uk_gdp_sector_growth_chart, create_uk_gdp_sector_weights_table,
    create_uk_gdp_sector_summary_metrics, create_uk_gdp_sector_composition_chart,
    create_uk_gdp_sector_components_stacked_chart, create_uk_gdp_sector_components_individual_chart,
    create_uk_gdp_sector_correlation_chart,
    create_breakeven_current_levels_chart, create_breakeven_trading_opportunities,
    create_comprehensive_bond_market_chart,
    create_uk_inflation_topline_chart, create_uk_inflation_contributions_chart,
    create_uk_inflation_contributions_timeseries, create_uk_inflation_hierarchy_selector,
    create_uk_inflation_summary_metrics
)
from charts.etf_analysis import (
    create_etf_premium_discount_chart, create_etf_performance_comparison_chart,
    create_etf_arbitrage_opportunities_table, create_etf_summary_metrics,
    create_etf_trading_signals_chart, create_cross_etf_analysis_chart
)
from charts.cross_market import (
    create_cross_market_yield_comparison, create_cross_market_spreads_chart,
    create_yield_curve_shapes_comparison, create_arbitrage_opportunities_table,
    create_policy_rate_divergence_chart, create_sovereign_risk_analysis_chart,
    create_sovereign_risk_summary_table
)
from charts.gilt_swap_analysis import (
    create_gilt_swap_spreads_chart, create_gilt_swap_opportunities_table,
    create_gilt_swap_historical_analysis
)
from charts.forward_rate_analysis import (
    create_forward_rates_chart, create_forward_rate_expectations_table,
    create_curve_steepening_signals_chart
)
from charts.market_stress_analysis import (
    create_market_stress_dashboard, create_stress_summary_metrics,
    create_crisis_periods_timeline
)
from ytm_calculator import create_ytm_calculator_page

# Import TIPS analysis page
from charts.tips_analysis_page import show_tips_analysis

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
        ["Overview", "Economic Indicators", "GDP Analysis", "Market Data", "TIPS Analysis", "UK Economic Indicators", "UK Inflation Analysis", "UK Market Data", "Cross-Market Analysis", "Gilt-Swap Analysis", "ETF Analysis", "YTM Calculator", "Data Status"]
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
    elif page == "GDP Analysis":
        show_unified_gdp_analysis()
    elif page == "Market Data":
        show_market_data()
    elif page == "TIPS Analysis":
        show_tips_analysis()
    elif page == "UK Economic Indicators":
        show_uk_economic_indicators()
    elif page == "UK Inflation Analysis":
        show_uk_inflation_analysis()
    elif page == "UK Market Data":
        show_uk_market_data()
    elif page == "Cross-Market Analysis":
        show_cross_market_analysis()
    elif page == "Gilt-Swap Analysis":
        show_gilt_swap_analysis()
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

def show_uk_inflation_analysis():
    """Display UK inflation analysis page."""
    st.header("🇬🇧 UK Inflation Analysis")
    st.markdown("""
    Analysis of UK inflation data using comprehensive COICOP hierarchy. Compare CPI, CPIH, and RPI 
    inflation rates and explore detailed contributions from individual categories.
    
    **Data includes:**
    - **CPI**: Consumer Price Index 
    - **CPIH**: Consumer Price Index including owner occupiers' housing costs
    - **RPI**: Retail Price Index
    - **COICOP Hierarchy**: 4-level classification (318 categories total)
    """)
    
    # Get date range from session state
    if hasattr(st.session_state, 'date_range'):
        start_date, end_date = st.session_state.date_range
    else:
        # Fallback
        end_date = datetime.now()
        start_date = end_date - timedelta(days=1825)  # 5 years
    
    # Load topline inflation data
    with st.spinner("Loading UK inflation data..."):
        time_span_days = (end_date - start_date).days
        
        if time_span_days > 730:
            topline_df = load_uk_inflation_topline_aggregated(time_span_days)
        else:
            topline_df = load_uk_inflation_topline_data(start_date, end_date)
    
    # Load hierarchy data for dropdowns
    hierarchy_df = load_uk_inflation_hierarchy()
    
    # Topline Comparison Section
    st.subheader("📊 CPI, CPIH, RPI Rate Comparison")
    
    if not topline_df.empty:
        # Create summary metrics
        metrics = create_uk_inflation_summary_metrics(topline_df)
        if metrics:
            col1, col2, col3 = st.columns(3)
            with col1:
                if 'cpih_rate' in metrics:
                    st.metric(
                        "CPIH Rate",
                        f"{metrics['cpih_rate']['value']:.2f}%",
                        help="Consumer Price Index including owner occupiers' housing costs"
                    )
                    st.caption(f"As of {metrics['cpih_rate']['date'].strftime('%B %Y')}")
            
            with col2:
                if 'cpi_rate' in metrics:
                    st.metric(
                        "CPI Rate", 
                        f"{metrics['cpi_rate']['value']:.2f}%",
                        help="Consumer Price Index"
                    )
                    st.caption(f"As of {metrics['cpi_rate']['date'].strftime('%B %Y')}")
            
            with col3:
                if 'rpi_rate' in metrics:
                    st.metric(
                        "RPI Rate",
                        f"{metrics['rpi_rate']['value']:.2f}%", 
                        help="Retail Price Index"
                    )
                    st.caption(f"As of {metrics['rpi_rate']['date'].strftime('%B %Y')}")
        
        # Create topline comparison chart
        fig = create_uk_inflation_topline_chart(topline_df)
        if fig:
            st.plotly_chart(fig, use_container_width=True)
        
        # Data info
        st.info(f"""
        📊 **Data coverage**: {len(topline_df):,} records across {topline_df['series_type'].nunique()} inflation measures
        
        📅 **Time range**: {topline_df['date'].min().strftime('%B %Y')} to {topline_df['date'].max().strftime('%B %Y')}
        
        🎯 **Bank of England inflation target**: 2% (shown as dashed line)
        """)
    else:
        st.warning("⚠️ No UK inflation data available. Please ensure the UK inflation data collection pipeline is running.")
    
    st.markdown("---")
    
    # Category Contribution Analysis Section
    st.subheader("🔍 Category Contribution Analysis")
    
    if hierarchy_df.empty:
        st.warning("⚠️ No UK inflation hierarchy data available. Please ensure the UK inflation data collection pipeline is running.")
        return
    
    # Controls for contribution analysis
    col1, col2 = st.columns(2)
    
    with col1:
        series_type = st.selectbox(
            "Select inflation measure:",
            ["CPIH", "CPI", "RPI"],
            index=0,
            help="Choose which inflation measure to analyze for contributions"
        )
    
    with col2:
        level = st.selectbox(
            "Select hierarchy level:",
            [0, 1, 2, 3],
            index=0,
            help="Level 0: All Items (00), Level 1: Major groups (Food, Housing, etc.), Level 2: Sub-groups, Level 3: Classes"
        )
    
    # Create hierarchical selector
    level_options = create_uk_inflation_hierarchy_selector(hierarchy_df, level)
    
    if level_options:
        # Default to "All Items" if available, otherwise first option
        default_option = None
        for label, coicop_id in level_options.items():
            if coicop_id == '00':
                default_option = label
                break
        
        if default_option:
            default_index = list(level_options.keys()).index(default_option)
        else:
            default_index = 0
        
        selected_label = st.selectbox(
            f"Select Level {level} category:",
            options=list(level_options.keys()),
            index=default_index,
            help=f"Choose a Level {level} category to see contributions from its child categories"
        )
        
        selected_coicop_id = level_options[selected_label]
        
        # Load contribution data
        with st.spinner("Loading contribution data..."):
            if time_span_days > 730:
                contributions_df = load_uk_inflation_contributions_aggregated(
                    selected_coicop_id, series_type, time_span_days
                )
            else:
                contributions_df = load_uk_inflation_contributions(
                    selected_coicop_id, series_type, start_date, end_date
                )
        
        if not contributions_df.empty:
            # Latest contributions chart
            st.subheader("📊 Latest Contributions")
            fig = create_uk_inflation_contributions_chart(
                contributions_df, selected_label, series_type
            )
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            
            # Time series of contributions
            st.subheader("📈 Trend Analysis")
            fig = create_uk_inflation_contributions_timeseries(
                contributions_df, selected_label, series_type
            )
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            
            # Data summary and validation
            latest_date = contributions_df['date'].max()
            n_categories = contributions_df['coicop_id'].nunique()
            
            # Calculate sum of contributions for validation (using same rounding as displayed)
            latest_contributions = contributions_df[contributions_df['date'] == latest_date]
            total_contribution = latest_contributions['contribution_ppt'].round(2).sum()
            
            # For Level 0 (ALL ITEMS), validate against topline rate
            if selected_coicop_id == '00' and not topline_df.empty:
                # Get topline rate for same date and series
                topline_latest = topline_df[
                    (topline_df['date'] == latest_date) & 
                    (topline_df['series_type'] == series_type)
                ]
                
                if not topline_latest.empty:
                    topline_rate = topline_latest.iloc[0]['yoy_rate_pct']
                    difference = total_contribution - topline_rate
                    
                    # Choose message based on difference magnitude
                    if abs(difference) < 0.1:
                        validation_status = "✅ **Validation**: Contributions sum correctly to topline rate"
                    elif abs(difference) < 0.5:
                        validation_status = f"⚠️ **Validation**: Small difference of {difference:+.3f}pp from topline rate ({topline_rate:.3f}%)"
                    else:
                        validation_status = f"❌ **Validation**: Significant difference of {difference:+.3f}pp from topline rate ({topline_rate:.3f}%)"
                    
                    st.info(f"""
                    📊 **Analysis**: {n_categories} child categories contributing to {selected_label}
                    
                    📅 **Latest data**: {latest_date.strftime('%B %Y')}
                    
                    📈 **Sum of contributions**: {total_contribution:+.3f}pp
                    
                    {validation_status}
                    
                    💡 **Interpretation**: Positive contributions increase overall inflation, negative contributions decrease it
                    """)
                else:
                    st.info(f"""
                    📊 **Analysis**: {n_categories} child categories contributing to {selected_label}
                    
                    📅 **Latest data**: {latest_date.strftime('%B %Y')}
                    
                    📈 **Sum of contributions**: {total_contribution:+.3f}pp
                    
                    💡 **Interpretation**: Positive contributions increase overall inflation, negative contributions decrease it
                    """)
            else:
                st.info(f"""
                📊 **Analysis**: {n_categories} child categories contributing to {selected_label}
                
                📅 **Latest data**: {latest_date.strftime('%B %Y')}
                
                📈 **Sum of contributions**: {total_contribution:+.3f}pp
                
                💡 **Interpretation**: Positive contributions increase overall inflation, negative contributions decrease it
                """)
            
        else:
            st.warning(f"⚠️ No contribution data available for {selected_label}. This category may not have child categories or data may be missing.")
    else:
        st.warning(f"⚠️ No Level {level} categories available in the hierarchy data.")

def show_unified_gdp_analysis():
    """Display unified GDP analysis page with country selector."""
    st.header("📊 GDP Analysis")
    
    # Country selector at the top of the page
    analysis_type = st.selectbox(
        "Select Analysis:",
        ["United States", "United Kingdom", "Combined Analysis"],
        help="Choose which country's GDP data to analyze or compare both countries"
    )
    
    if analysis_type == "United States":
        show_us_gdp_analysis()
    elif analysis_type == "United Kingdom":
        show_uk_gdp_analysis()
    else:  # Combined Analysis
        show_combined_gdp_analysis()

def show_us_gdp_analysis():
    """Display US GDP analysis (renamed from show_gdp_analysis)."""
    st.subheader("🇺🇸 United States GDP Analysis")
    st.markdown("""
    **Comprehensive analysis of US Real GDP growth and its components**
    
    This page analyzes Real GDP growth data from the FRED database, showing:
    - **Real GDP Growth Rate**: Quarter-over-quarter percentage changes  
    - **Growth Components**: How consumption, investment, government spending, and net exports contribute to overall growth
    - **Historical Trends**: Long-term patterns and economic cycles
    - **Component Analysis**: Individual contributions and correlations with overall GDP growth
    """)
    
    # Load data with intelligent aggregation
    with st.spinner("Loading GDP components data..."):
        # Get date range from session state 
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            time_span_days = (end_date - start_date).days
            
            # Use aggregated loading for performance
            if time_span_days > 730:  # More than 2 years
                gdp_data = load_real_gdp_growth_components_aggregated(time_span_days)
            else:
                gdp_data = load_real_gdp_growth_components(start_date, end_date)
        else:
            # Fallback to regular loading
            gdp_data = load_real_gdp_growth_components()
    
    if gdp_data.empty:
        st.warning("⚠️ No GDP growth components data available. Please ensure the data collection pipeline is running.")
        st.info("💡 GDP components data is collected quarterly from FRED via the Airflow pipeline.")
        return
    
    # Display summary metrics
    st.subheader("📈 Key GDP Metrics")
    create_gdp_summary_metrics(gdp_data)
    
    st.markdown("---")
    
    # Create tabs for different analyses
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 GDP Growth Rate", 
        "🏗️ Components Breakdown", 
        "📈 Individual Trends", 
        "🔍 Correlation Analysis"
    ])
    
    with tab1:
        st.subheader("Real GDP Growth Rate Over Time")
        st.write("**Quarter-over-quarter annualized growth rates showing economic expansion and contraction periods**")
        
        # Check if GDP forecast data is available
        has_forecast = 'gdp_now_forecast' in gdp_data.columns and not gdp_data['gdp_now_forecast'].isna().all()
        
        if has_forecast:
            # Show forecast vs actual comparison
            fig_forecast = create_gdp_forecast_vs_actual_chart(gdp_data)
            if fig_forecast:
                st.plotly_chart(fig_forecast, use_container_width=True, key="gdp_forecast_vs_actual")
                
                st.info("📈 **GDPNow Forecast**: Real-time GDP growth forecasts from the Federal Reserve Bank of Atlanta based on monthly economic releases.")
        else:
            # Show just actual GDP growth if no forecast data
            fig_growth = create_real_gdp_growth_chart(gdp_data)
            if fig_growth:
                st.plotly_chart(fig_growth, use_container_width=True, key="gdp_growth_rate")
        
        # Add insights section
        with st.expander("📊 GDP Growth Insights"):
            if not gdp_data.empty:
                # Get latest quarter data - prioritize records with actual GDP data
                latest = None
                for idx, row in gdp_data.iterrows():
                    if row['real_gdp_growth'] is not None and not pd.isna(row['real_gdp_growth']):
                        latest = row
                        break
                
                # If no actual GDP data found, use the most recent record (even if forecast-only)
                if latest is None:
                    latest = gdp_data.iloc[0]
                
                avg_growth = gdp_data['real_gdp_growth'].mean()
                positive_quarters = len(gdp_data[gdp_data['real_gdp_growth'] > 0])
                negative_quarters = len(gdp_data[gdp_data['real_gdp_growth'] < 0])
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    # Handle case where latest record might only have forecast data
                    if latest['real_gdp_growth'] is not None and not pd.isna(latest['real_gdp_growth']):
                        gdp_value = f"{latest['real_gdp_growth']:.1f}%"
                    else:
                        gdp_value = "No data"
                    
                    st.metric("Latest Growth Rate", gdp_value)
                    
                    avg_value = f"{avg_growth:.1f}%" if avg_growth is not None and not pd.isna(avg_growth) else "No data"
                    st.metric("Average Growth Rate", avg_value)
                
                with col2:
                    st.metric("Positive Quarters", f"{positive_quarters}")
                    st.metric("Negative Quarters", f"{negative_quarters}")
                
                with col3:
                    growth_volatility = gdp_data['real_gdp_growth'].std()
                    st.metric("Growth Volatility (Std Dev)", f"{growth_volatility:.1f}%")
                    
                    if negative_quarters > 0:
                        recession_pct = (negative_quarters / len(gdp_data)) * 100
                        st.metric("Recession Periods", f"{recession_pct:.1f}% of time")
                
                st.markdown(f"""
                **Analysis Period**: {gdp_data['date'].min().strftime('%Y-%m-%d')} to {gdp_data['date'].max().strftime('%Y-%m-%d')} 
                ({len(gdp_data)} quarters)
                
                **Key Insights**:
                - The US economy has grown at an average rate of **{avg_growth:.1f}%** over this period
                - **{positive_quarters}** quarters of positive growth vs **{negative_quarters}** quarters of contraction
                - Growth volatility of **{growth_volatility:.1f}%** indicates economic stability/instability
                """)
    
    with tab2:
        st.subheader("GDP Growth Components (Stacked View)")
        st.write("**See how consumption, investment, government spending, and net exports contribute to overall GDP growth**")
        
        fig_stacked = create_gdp_components_stacked_chart(gdp_data)
        if fig_stacked:
            st.plotly_chart(fig_stacked, use_container_width=True, key="gdp_components_stacked")
        
        # Component analysis
        st.subheader("💡 Component Analysis")
        
        if not gdp_data.empty:
            # Calculate averages for each component
            avg_consumption = gdp_data['consumption_contribution'].mean()
            avg_investment = gdp_data['investment_contribution'].mean()
            avg_government = gdp_data['government_contribution'].mean()
            avg_net_exports = gdp_data['net_exports_contribution'].mean()
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Average Quarterly Contributions:**")
                st.write(f"🛒 **Personal Consumption**: {avg_consumption:.1f}% (typically largest contributor)")
                st.write(f"🏭 **Private Investment**: {avg_investment:.1f}% (most volatile component)")
                st.write(f"🏛️ **Government Spending**: {avg_government:.1f}% (policy-driven changes)")
                st.write(f"🌍 **Net Exports**: {avg_net_exports:.1f}% (trade balance impact)")
            
            with col2:
                # Show latest quarter breakdown
                if len(gdp_data) > 0:
                    latest = gdp_data.iloc[0]
                    total_contributions = (latest['consumption_contribution'] + 
                                         latest['investment_contribution'] + 
                                         latest['government_contribution'] + 
                                         latest['net_exports_contribution'])
                    
                    st.markdown(f"**Latest Quarter ({latest['date'].strftime('%Y-Q%q')}) Breakdown:**")
                    st.write(f"🛒 Consumption: {latest['consumption_contribution']:.1f}%")
                    st.write(f"🏭 Investment: {latest['investment_contribution']:.1f}%")  
                    st.write(f"🏛️ Government: {latest['government_contribution']:.1f}%")
                    st.write(f"🌍 Net Exports: {latest['net_exports_contribution']:.1f}%")
                    st.write(f"**📊 Total GDP Growth**: {latest['real_gdp_growth']:.1f}%")
                    
                    # Verification note
                    difference = abs(total_contributions - latest['real_gdp_growth'])
                    if difference < 0.1:
                        st.success("✅ Components sum correctly to total GDP growth")
                    else:
                        st.info(f"ℹ️ Component sum difference: {difference:.1f}% (normal due to rounding)")
    
    with tab3:
        st.subheader("Individual Component Trends")
        st.write("**Analyze each GDP component separately to understand their individual patterns and volatility**")
        
        fig_individual = create_gdp_components_individual_chart(gdp_data)
        if fig_individual:
            st.plotly_chart(fig_individual, use_container_width=True, key="gdp_components_individual")
        
        # Component volatility analysis
        st.subheader("📊 Component Volatility Analysis")
        
        if not gdp_data.empty:
            vol_consumption = gdp_data['consumption_contribution'].std()
            vol_investment = gdp_data['investment_contribution'].std()
            vol_government = gdp_data['government_contribution'].std()
            vol_net_exports = gdp_data['net_exports_contribution'].std()
            
            # Create volatility ranking
            volatility_data = {
                'Component': ['🛒 Personal Consumption', '🏭 Private Investment', '🏛️ Government Spending', '🌍 Net Exports'],
                'Volatility (Std Dev)': [vol_consumption, vol_investment, vol_government, vol_net_exports],
                'Interpretation': [
                    'Most stable - consumer spending is consistent',
                    'Most volatile - sensitive to business cycles', 
                    'Moderate - driven by policy changes',
                    'High - affected by global trade conditions'
                ]
            }
            
            vol_df = pd.DataFrame(volatility_data)
            vol_df = vol_df.sort_values('Volatility (Std Dev)', ascending=False)
            
            st.dataframe(vol_df, use_container_width=True, hide_index=True)
            
            most_volatile = vol_df.iloc[0]['Component']
            least_volatile = vol_df.iloc[-1]['Component']
            
            st.info(f"""
            **Volatility Insights:**
            - **Most Volatile**: {most_volatile} - drives economic uncertainty
            - **Most Stable**: {least_volatile} - provides economic foundation
            - **Investment volatility** typically signals business cycle changes
            - **Net exports volatility** reflects global economic conditions and trade policy
            """)
    
    with tab4:
        st.subheader("GDP Growth vs Components - Correlation Analysis")
        st.write("**Understand which components have the strongest relationship with overall GDP growth**")
        
        fig_correlation = create_gdp_growth_vs_components_correlation_chart(gdp_data)
        if fig_correlation:
            st.plotly_chart(fig_correlation, use_container_width=True, key="gdp_correlation")
        
        # Calculate and display correlation coefficients
        st.subheader("🔗 Correlation Coefficients with GDP Growth")
        
        if not gdp_data.empty:
            corr_consumption = gdp_data['real_gdp_growth'].corr(gdp_data['consumption_contribution'])
            corr_investment = gdp_data['real_gdp_growth'].corr(gdp_data['investment_contribution'])
            corr_government = gdp_data['real_gdp_growth'].corr(gdp_data['government_contribution'])
            corr_net_exports = gdp_data['real_gdp_growth'].corr(gdp_data['net_exports_contribution'])
            
            correlation_data = {
                'Component': ['🛒 Personal Consumption', '🏭 Private Investment', '🏛️ Government Spending', '🌍 Net Exports'],
                'Correlation': [corr_consumption, corr_investment, corr_government, corr_net_exports],
                'Strength': [
                    'Strong' if abs(corr_consumption) > 0.7 else 'Moderate' if abs(corr_consumption) > 0.4 else 'Weak',
                    'Strong' if abs(corr_investment) > 0.7 else 'Moderate' if abs(corr_investment) > 0.4 else 'Weak',
                    'Strong' if abs(corr_government) > 0.7 else 'Moderate' if abs(corr_government) > 0.4 else 'Weak',
                    'Strong' if abs(corr_net_exports) > 0.7 else 'Moderate' if abs(corr_net_exports) > 0.4 else 'Weak'
                ]
            }
            
            corr_df = pd.DataFrame(correlation_data)
            corr_df['Correlation'] = corr_df['Correlation'].round(3)
            corr_df = corr_df.sort_values('Correlation', key=abs, ascending=False)
            
            # Style the correlation table
            def style_correlation_table(df):
                def color_correlation(val):
                    try:
                        val_float = float(val)
                        if abs(val_float) > 0.7:
                            return 'background-color: #e8f5e8'  # Strong - green
                        elif abs(val_float) > 0.4:
                            return 'background-color: #fff3e0'  # Moderate - yellow
                        else:
                            return 'background-color: #ffebee'  # Weak - light red
                    except:
                        return ''
                return df.style.applymap(color_correlation, subset=['Correlation'])
            
            st.dataframe(style_correlation_table(corr_df), use_container_width=True, hide_index=True)
            
            # Find strongest and weakest correlations
            strongest_idx = corr_df['Correlation'].abs().idxmax()
            weakest_idx = corr_df['Correlation'].abs().idxmin()
            
            strongest_component = corr_df.loc[strongest_idx, 'Component']
            strongest_corr = corr_df.loc[strongest_idx, 'Correlation']
            weakest_component = corr_df.loc[weakest_idx, 'Component']
            weakest_corr = corr_df.loc[weakest_idx, 'Correlation']
            
            st.info(f"""
            **Correlation Insights:**
            - **Strongest Correlation**: {strongest_component} (r = {strongest_corr:.3f})
            - **Weakest Correlation**: {weakest_component} (r = {weakest_corr:.3f})
            
            **Interpretation Guide:**
            - **Strong (>0.7)**: Component moves closely with GDP growth
            - **Moderate (0.4-0.7)**: Component has meaningful relationship with GDP
            - **Weak (<0.4)**: Component has limited direct relationship with GDP growth
            
            **Economic Insights:**
            - High consumption correlation indicates consumer-driven economy
            - High investment correlation suggests business cycle sensitivity  
            - Low net exports correlation may indicate domestic-focused economy
            """)
    
    # Data status information
    st.markdown("---")
    st.subheader("📊 Data Information")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("📅 Total Quarters", len(gdp_data))
        st.metric("📆 Date Range", f"{(gdp_data['date'].max() - gdp_data['date'].min()).days // 365} years")
    
    with col2:
        st.metric("🔄 Data Frequency", "Quarterly")
        st.metric("📡 Data Source", "FRED API")
    
    with col3:
        latest_date = gdp_data['date'].max().strftime('%Y-%m-%d') if not gdp_data.empty else 'N/A'
        st.metric("📊 Latest Data", latest_date)
        st.metric("🎯 Components Tracked", "4")
    
    with st.expander("ℹ️ About GDP Components Data"):
        st.markdown("""
        **Data Source**: Federal Reserve Economic Data (FRED) API
        
        **GDP Growth Components Explained**:
        - **Real GDP Growth**: Quarter-over-quarter annualized growth rate (A191RL1Q225SBEA)
        - **Personal Consumption**: Consumer spending contribution (DPCERY2Q224SBEA)  
        - **Private Investment**: Business investment and residential construction (A006RY2Q224SBEA)
        - **Government Spending**: Federal, state, and local government expenditures (A822RY2Q224SBEA)
        - **Net Exports**: Exports minus imports contribution (A019RY2Q224SBEA)
        
        **Key Insights**:
        - Components are measured as **percentage point contributions** to GDP growth
        - The sum of all components should approximately equal the total GDP growth rate
        - **Consumption** typically contributes 2-3 percentage points to growth (~70% of economy)
        - **Investment** is the most volatile component and key recession indicator
        - **Net exports** can be negative (imports > exports) and drag on growth
        
        **Update Frequency**: Data is updated quarterly, approximately 30 days after quarter end
        """)
    
def show_uk_gdp_analysis():
    """Display comprehensive UK GDP sector analysis page."""
    st.subheader("🇬🇧 United Kingdom GDP Analysis")
    st.markdown("""
    **Comprehensive analysis of UK GVA (Gross Value Added) growth by economic sector with weighted contributions**
    
    This page analyzes UK GVA sector data from the ONS Beta API, showing:
    - **Quarterly Growth Rates**: Quarter-over-quarter (QoQ) percentage changes calculated from quarterly averages of monthly GVA index values
    - **Weighted Contributions**: How each sector's QoQ growth contributes proportionally to total A--T growth using ONS sector weights
    - **Sector Composition**: The relative importance of each sector in the UK economy (weights sum to 1000)
    - **GVA Index Analysis**: Individual sector trends and their proportional impact on total economic growth
    
    **Methodology**: Monthly GVA index values are averaged by quarter, then QoQ growth is calculated. Sector contributions are weighted proportionally.
    """)
    
    # Import datetime utilities
    from datetime import datetime, timedelta
    
    # Get date range from session state (set by main app)
    if hasattr(st.session_state, 'date_range'):
        start_date, end_date = st.session_state.date_range
    else:
        # Fallback
        end_date = datetime.now()
        start_date = end_date - timedelta(days=1825)
    
    # Load data with intelligent aggregation
    with st.spinner("Loading UK GDP sector data..."):
        time_span_days = (end_date - start_date).days
        
        if time_span_days > 730:
            # Add 6 months buffer for QoQ calculations (need previous quarter data)
            uk_gdp_all = load_uk_gdp_all_sectors_aggregated(time_span_days + 180)
        else:
            # Add 6 months buffer for QoQ calculations
            buffer_start_date = start_date - timedelta(days=180)
            uk_gdp_all = load_uk_gdp_all_sectors(buffer_start_date, end_date)
        
        # Load sector weights (these don't need date filtering)
        uk_weights = load_uk_gdp_sector_weights()
    
    if uk_gdp_all.empty:
        st.warning("⚠️ No UK GDP sector data available. Please ensure the data collection pipeline is running.")
        st.info("💡 UK GDP sector data is collected monthly from ONS via the Airflow pipeline.")
        return
    
    if uk_weights.empty:
        st.warning("⚠️ No UK GDP sector weights data available. Please ensure the sector weights collector is running.")
        st.info("💡 UK GDP sector weights are collected from ONS GDP Source Catalogue via the Airflow pipeline.")
        return
    
    # Display summary metrics
    st.subheader("📈 UK GDP Sector Metrics")
    create_uk_gdp_sector_summary_metrics(uk_gdp_all, uk_weights)
    
    st.markdown("---")
    
    # Create tabs for different analyses
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 GDP Growth", 
        "🥧 Sector Composition", 
        "📈 Correlation Analysis", 
        "🔍 Individual Sectors"
    ])
    
    with tab1:
        st.subheader("UK GDP Growth Analysis")
        st.write("**Quarter-over-quarter and annualized growth rates for total UK GDP (GVA Index A--T)**")
        
        # Main topline GDP chart
        fig_gdp_growth = create_uk_gdp_topline_growth_chart(uk_gdp_all, start_date, end_date)
        if fig_gdp_growth:
            st.plotly_chart(fig_gdp_growth, use_container_width=True, key="uk_gdp_topline_growth")
        
        # Add insights section
        with st.expander("📊 UK GDP Growth Methodology"):
            st.markdown("""
            **Understanding UK GDP Growth Analysis:**
            
            - **QoQ Growth Rate**: Quarter-over-quarter percentage change in UK total GDP
              - Calculated from quarterly averages of monthly GVA index values (A--T sector)
              - QoQ Growth = (Current Quarter Average - Previous Quarter Average) / Previous Quarter Average × 100
              
            - **Annualized Growth Rate**: QoQ rate scaled to annual equivalent (QoQ × 4)
              - Shows what annual growth would be if quarterly rate continued for full year
              - Matches US GDP reporting convention for international comparisons
              - Example: 0.7% QoQ = 2.8% annualized rate
            
            **Data Source & Methodology:**
              - **Source**: ONS Beta API - GDP to Four Decimal Places dataset
              - **Sector**: A--T (Total GVA - all economic sectors combined)
              - **Frequency**: Monthly data aggregated to quarterly averages
              - **Index Base**: GVA Index values (inflation-adjusted)
            
            **Key Features:**
              - **Quarterly Averaging**: Monthly index values averaged within each calendar quarter
              - **Quarter Labels**: Charts show quarters in standard format (1Q2025, 2Q2025, 3Q2025, 4Q2025)
              - **Proper Buffer**: Historical data loaded to ensure accurate QoQ calculations
              - **Separate Charts**: Top chart shows QoQ rates, bottom chart shows annualized rates
              
            **Note**: Individual sector contributions are available in other tabs for detailed analysis.
            """)
    
    with tab2:
        st.subheader("UK Sector Components Breakdown")
        st.write("**How UK economic sectors contribute to total GVA growth over time**")
        
        # Create sub-tabs for different component analyses
        components_tab1, components_tab2, components_tab3 = st.tabs([
            "📊 Stacked Contributions", 
            "📈 Individual Trends",
            "🥧 Sector Composition"
        ])
        
        with components_tab1:
            st.write("**Stacked view of sector contributions building up to total GVA growth**")
            fig_stacked = create_uk_gdp_sector_components_stacked_chart(uk_gdp_all, uk_weights, start_date, end_date)
            if fig_stacked:
                st.plotly_chart(fig_stacked, use_container_width=True, key="uk_gdp_sector_stacked")
            
            st.markdown("""
            **Understanding the Chart:**
            - Each colored segment shows a sector's weighted contribution to total growth
            - Positive contributions add to growth; negative contributions subtract from growth
            - The black diamond line shows total A--T GDP growth
            - All colored contributions sum to the total growth rate
            """)
        
        with components_tab2:
            st.write("**Individual sector contribution trends over time**")
            fig_individual = create_uk_gdp_sector_components_individual_chart(uk_gdp_all, uk_weights, start_date, end_date)
            if fig_individual:
                st.plotly_chart(fig_individual, use_container_width=True, key="uk_gdp_sector_individual")
            
            st.markdown("""
            **Sector Analysis:**
            - **Services (G--T)**: Largest contributor due to ~80% weight in economy
            - **Production (B--E)**: Manufacturing and industrial output (~13% weight)
            - **Construction (F)**: Building and infrastructure sector (~6% weight)
            - **Agriculture (A)**: Primary sector with smallest weight (~1% weight)
            """)
        
        with components_tab3:
            st.write("**Relative importance of each sector in the UK economy**")
            fig_composition = create_uk_gdp_sector_composition_chart(uk_weights)
            if fig_composition:
                st.plotly_chart(fig_composition, use_container_width=True, key="uk_gdp_sector_composition")
            
            st.markdown("""
            **Key Insights:**
            - **Services (G-T)** dominate the UK economy, representing ~80% of GDP
            - **Production (B-E)** includes manufacturing and represents ~13% of GDP
            - **Construction (F)** and **Agriculture (A)** are smaller but important sectors
            """)
    
    with tab3:
        st.subheader("UK GDP Sector Correlation Analysis")
        st.write("**Understand which sectors have the strongest relationship with overall UK GDP growth**")
        
        # Create correlation analysis
        fig_correlation, correlation_data = create_uk_gdp_sector_correlation_chart(uk_gdp_all, uk_weights)
        if fig_correlation:
            st.plotly_chart(fig_correlation, use_container_width=True, key="uk_gdp_correlation")
        
        # Calculate and display correlation coefficients
        st.subheader("🔗 Correlation Coefficients with Total GDP Growth")
        
        if not correlation_data.empty:
            # Calculate correlations for all sectors
            correlations = {}
            for sector in ['A', 'B--E', 'F', 'G--T']:
                if sector in correlation_data.columns:
                    correlations[sector] = correlation_data['total_qoq_growth'].corr(correlation_data[sector])
                else:
                    correlations[sector] = None
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                if correlations['A'] is not None:
                    st.metric(
                        "🌾 Agriculture (A)", 
                        f"{correlations['A']:.3f}",
                        help="Correlation between Agriculture sector contribution and total GDP growth"
                    )
                else:
                    st.metric("🌾 Agriculture (A)", "No data")
            
            with col2:
                if correlations['B--E'] is not None:
                    st.metric(
                        "🏭 Production (B--E)", 
                        f"{correlations['B--E']:.3f}",
                        help="Correlation between Production sector contribution and total GDP growth"
                    )
                else:
                    st.metric("🏭 Production (B--E)", "No data")
            
            with col3:
                if correlations['F'] is not None:
                    st.metric(
                        "🏗️ Construction (F)", 
                        f"{correlations['F']:.3f}",
                        help="Correlation between Construction sector contribution and total GDP growth"
                    )
                else:
                    st.metric("🏗️ Construction (F)", "No data")
            
            with col4:
                if correlations['G--T'] is not None:
                    st.metric(
                        "🛍️ Services (G--T)", 
                        f"{correlations['G--T']:.3f}",
                        help="Correlation between Services sector contribution and total GDP growth"
                    )
                else:
                    st.metric("🛍️ Services (G--T)", "No data")
            
            st.markdown("""
            **Correlation Interpretation:**
            - **+1.0**: Perfect positive correlation (sector moves exactly with GDP)
            - **0.0**: No correlation (sector independent of GDP)
            - **-1.0**: Perfect negative correlation (sector moves opposite to GDP)
            - **|r| > 0.7**: Strong correlation
            - **|r| > 0.5**: Moderate correlation
            - **|r| < 0.3**: Weak correlation
            
            **Note**: Limited to sectors with available data (A, F). Missing sectors (B--E, G--T) indicate data collection issues.
            """)
        else:
            st.info("Insufficient data for correlation analysis")
    
    with tab4:
        st.subheader("Detailed Sector Analysis")
        st.write("**Quarter-over-quarter growth rates and weighted contributions for all sectors**")
        
        # Main detailed sector analysis chart (moved from tab1)
        fig_sector_growth = create_uk_gdp_sector_growth_chart(uk_gdp_all, uk_weights, start_date, end_date)
        if fig_sector_growth:
            st.plotly_chart(fig_sector_growth, use_container_width=True, key="uk_gdp_detailed_sector_growth")
        
        # Add insights section
        with st.expander("📊 Detailed Sector Analysis Methodology"):
            st.markdown("""
            **Understanding Detailed Sector Analysis:**
            
            - **Top Chart**: Shows quarter-over-quarter (QoQ) growth rates for each sector
              - Calculated from quarterly averages of monthly GVA index values
              - QoQ Growth = (Q2 average - Q1 average) / Q1 average * 100
            - **Bottom Chart**: Shows weighted contributions to total A--T QoQ growth
              - Contribution = (Sector Weight / 1000) × Sector QoQ Growth
              - All sector contributions sum to the total A--T growth
            
            **Sector Classifications (GVA Index):**
              - **A**: Agriculture, forestry and fishing (~0.7% weight)
              - **B--E**: Production industries (~13.1% weight) - Mining, Manufacturing, Electricity, Water
              - **F**: Construction (~6.1% weight)
              - **G--T**: Services (~80.0% weight) - Trade, Transport, Finance, etc.
              - **A--T**: Total GVA (all sectors combined = 100%)
            
            **Key Insight**: The individual sector GVA indices are combined via their weights to equal the total (A--T) GVA index value.
            
            **Note**: Only sectors with available data are displayed. Missing sectors (B--E, G--T) indicate data collection issues.
            """)

def show_combined_gdp_analysis():
    """Display combined US/UK GDP comparative analysis."""
    st.subheader("🌍 US & UK Combined GDP Analysis")
    st.markdown("""
    **Comparative analysis of US and UK GDP growth with cross-country insights**
    
    This analysis compares Real GDP growth between the United States and United Kingdom, showing:
    - **Side-by-Side Growth Comparison**: Annualized GDP growth rates for both countries
    - **Economic Synchronization**: How closely the two economies move together
    - **Relative Performance**: Which economy is outperforming and by how much
    - **Cross-Country Correlation**: Statistical relationship between US and UK growth
    - **Divergence Analysis**: Periods when the economies moved in different directions
    """)
    
    # Import datetime utilities
    from datetime import datetime, timedelta
    from plotly.subplots import make_subplots
    import plotly.graph_objects as go
    from config import CHART_THEME
    import pandas as pd
    
    # Get date range from session state (set by main app)
    if hasattr(st.session_state, 'date_range'):
        start_date, end_date = st.session_state.date_range
    else:
        # Fallback
        end_date = datetime.now()
        start_date = end_date - timedelta(days=1825)
    
    # Load data for both countries
    with st.spinner("Loading US and UK GDP data..."):
        time_span_days = (end_date - start_date).days
        
        # Load US GDP data
        if time_span_days > 730:
            # Add buffer for QoQ calculations (8 months)
            us_gdp_data = load_real_gdp_growth_components_aggregated(time_span_days + 240)
        else:
            # Add buffer for QoQ calculations (8 months)
            buffer_start_date = start_date - timedelta(days=240)
            us_gdp_data = load_real_gdp_growth_components(buffer_start_date, end_date)
        
        # Load UK GDP data (topline)
        if time_span_days > 730:
            # Add buffer for QoQ calculations
            uk_gdp_all = load_uk_gdp_all_sectors_aggregated(time_span_days + 180)
        else:
            # Add buffer for QoQ calculations
            buffer_start_date = start_date - timedelta(days=180)
            uk_gdp_all = load_uk_gdp_all_sectors(buffer_start_date, end_date)
    
    # Check if we have data for both countries
    if us_gdp_data.empty and uk_gdp_all.empty:
        st.warning("⚠️ No GDP data available for either country. Please ensure the data collection pipelines are running.")
        return
    elif us_gdp_data.empty:
        st.warning("⚠️ No US GDP data available. Please ensure the US data collection pipeline is running.")
        return
    elif uk_gdp_all.empty:
        st.warning("⚠️ No UK GDP data available. Please ensure the UK data collection pipeline is running.")
        return
    
    # Process UK data to get topline GDP growth (need to create this from sector data)
    # For now, let's focus on what we can compare directly
    
    # Summary metrics
    st.subheader("📊 Comparative Economic Overview")
    
    # Create summary metrics comparing both countries
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        # Latest US GDP growth
        if not us_gdp_data.empty:
            latest_us = None
            for idx, row in us_gdp_data.iterrows():
                if row['real_gdp_growth'] is not None and not pd.isna(row['real_gdp_growth']):
                    latest_us = row
                    break
            
            if latest_us is not None:
                st.metric(
                    "🇺🇸 Latest US GDP Growth",
                    f"{latest_us['real_gdp_growth']:.1f}%",
                    help=f"Quarter ending {latest_us['date'].strftime('%Y-%m-%d')}"
                )
            else:
                st.metric("🇺🇸 Latest US GDP Growth", "No data")
        else:
            st.metric("🇺🇸 Latest US GDP Growth", "No data")
    
    with col2:
        # Average US GDP growth
        if not us_gdp_data.empty:
            avg_us_growth = us_gdp_data['real_gdp_growth'].mean()
            st.metric(
                "🇺🇸 Average US Growth",
                f"{avg_us_growth:.1f}%" if not pd.isna(avg_us_growth) else "No data",
                help="Average GDP growth over the selected period"
            )
        else:
            st.metric("🇺🇸 Average US Growth", "No data")
    
    with col3:
        # Latest UK GDP info (placeholder - would need topline UK GDP calculation)
        st.metric(
            "🇬🇧 UK GDP Status", 
            "Sector Data",
            help="UK shows sector-level GVA data (A, F sectors available)"
        )
    
    with col4:
        # Data availability comparison
        us_quarters = len(us_gdp_data) if not us_gdp_data.empty else 0
        uk_data_points = len(uk_gdp_all) if not uk_gdp_all.empty else 0
        
        st.metric(
            "📊 Data Coverage",
            f"US: {us_quarters}Q",
            help=f"US: {us_quarters} quarters, UK: {uk_data_points} observations"
        )
    
    st.markdown("---")
    
    # Create tabs for different analyses
    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 Growth Comparison", 
        "🔗 Economic Synchronization",
        "⚖️ Relative Performance", 
        "📊 Cross-Country Insights"
    ])
    
    with tab1:
        st.subheader("GDP Growth Rate Comparison")
        st.write("**Compare annualized GDP growth rates between US and UK economies**")
        
        # Create comparison chart with both time series
        fig = go.Figure()
        
        # Add US data - group by quarters
        if not us_gdp_data.empty:
            # Filter out NaN values first
            us_clean = us_gdp_data.dropna(subset=['real_gdp_growth']).copy()
            
            # Group data by quarters
            us_clean['quarter'] = us_clean['date'].apply(lambda date: ((date.month + 2) // 3))
            us_clean['year'] = us_clean['date'].dt.year
            us_clean['quarter_label'] = us_clean['quarter'].astype(str) + 'Q' + us_clean['year'].astype(str)
            
            # Aggregate by quarter (take the latest value in each quarter)
            us_quarterly = us_clean.groupby('quarter_label').agg({
                'real_gdp_growth': 'last',  # Take last value in quarter
                'date': 'max',  # Take latest date in quarter
                'quarter': 'first',
                'year': 'first'
            }).reset_index()
            
            # Create quarter end dates for x-axis positioning
            quarter_end_months = {1: 3, 2: 6, 3: 9, 4: 12}
            us_quarterly['quarter_date'] = us_quarterly.apply(
                lambda row: pd.Timestamp(row['year'], quarter_end_months[row['quarter']], 1), axis=1
            )
            
            # Sort by quarter date
            us_quarterly = us_quarterly.sort_values('quarter_date')
            
            # Filter to selected date range (remove buffer data)
            # Include quarters that overlap with the selected date range
            # A quarter should be included if its quarter_date is within a reasonable range of our date selection
            quarter_buffer = timedelta(days=90)  # Allow quarters within 3 months of date range
            us_quarterly = us_quarterly[
                (us_quarterly['quarter_date'] >= start_date - quarter_buffer) & 
                (us_quarterly['quarter_date'] <= end_date + quarter_buffer)
            ]
            
            if not us_quarterly.empty:
                fig.add_trace(
                    go.Scatter(
                        x=us_quarterly['quarter_date'],  # Use quarter end dates for positioning
                        y=us_quarterly['real_gdp_growth'],
                        mode='lines+markers',
                        name='🇺🇸 US GDP Growth',
                        line=dict(color='#1f77b4', width=3),
                        marker=dict(size=6),
                        text=us_quarterly['quarter_label'],  # Quarter labels for display
                        hovertemplate='<b>US GDP Growth</b><br>Quarter: %{text}<br>Growth: %{y:.1f}%<extra></extra>'
                    )
                )
        
        # Add UK data - align to same quarter dates as US
        if not uk_gdp_all.empty:
            from charts.uk_indicators import create_uk_gdp_topline_growth_chart
            
            uk_fig = create_uk_gdp_topline_growth_chart(uk_gdp_all)
            
            if uk_fig and len(uk_fig.data) > 1:
                uk_trace = uk_fig.data[1]  # Annualized Rate trace
                
                # Convert UK quarter labels to standard quarter end dates
                uk_quarter_data = []
                quarter_end_months = {1: 3, 2: 6, 3: 9, 4: 12}
                
                for i, quarter_str in enumerate(uk_trace.x):
                    # Convert "1Q2024" to datetime
                    quarter_num = int(quarter_str[0])
                    year = int(quarter_str[2:])
                    
                    # Use same quarter end date as US data
                    quarter_date = pd.Timestamp(year, quarter_end_months[quarter_num], 1)
                    
                    uk_quarter_data.append({
                        'quarter_date': quarter_date,
                        'growth': uk_trace.y[i],
                        'quarter_label': quarter_str
                    })
                
                # Convert to DataFrame and sort
                uk_df = pd.DataFrame(uk_quarter_data).sort_values('quarter_date')
                
                fig.add_trace(
                    go.Scatter(
                        x=uk_df['quarter_date'],  # Use same quarter dates as US
                        y=uk_df['growth'],
                        mode='lines+markers',
                        name='🇬🇧 UK GDP Growth',
                        line=dict(color='#ff7f0e', width=3),
                        marker=dict(size=6),
                        text=uk_df['quarter_label'],  # Original quarter labels for display
                        hovertemplate='<b>UK GDP Growth</b><br>Quarter: %{text}<br>Growth: %{y:.1f}%<extra></extra>'
                    )
                )
        
        # Add zero line
        fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
        
        # Collect all unique quarter dates and labels for custom x-axis
        all_quarter_dates = set()
        quarter_date_to_label = {}
        
        # Add US quarter dates and labels
        if not us_gdp_data.empty and 'us_quarterly' in locals():
            for _, row in us_quarterly.iterrows():
                all_quarter_dates.add(row['quarter_date'])
                quarter_date_to_label[row['quarter_date']] = row['quarter_label']
        
        # Add UK quarter dates and labels  
        if not uk_gdp_all.empty and 'uk_df' in locals():
            for _, row in uk_df.iterrows():
                all_quarter_dates.add(row['quarter_date'])
                quarter_date_to_label[row['quarter_date']] = row['quarter_label']
        
        # Sort quarter dates and create tick arrays
        sorted_quarter_dates = sorted(all_quarter_dates)
        tick_dates = sorted_quarter_dates
        tick_labels = [quarter_date_to_label[date] for date in sorted_quarter_dates]
        
        # Update layout
        fig.update_layout(
            height=500,
            title="🌍 US vs UK GDP Growth Comparison (Annualized)",
            xaxis_title="Quarter",
            yaxis_title="GDP Growth Rate (%)",
            template=CHART_THEME,
            hovermode='x unified',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5
            ),
            xaxis=dict(
                tickmode='array',
                tickvals=tick_dates,
                ticktext=tick_labels,
                tickangle=45
            )
        )
        
        st.plotly_chart(fig, use_container_width=True, key="combined_gdp_chart")
    
    with tab2:
        st.subheader("Economic Synchronization Analysis")
        st.write("**Analyze how closely US and UK economic cycles move together**")
        
        if not us_gdp_data.empty:
            # Economic cycle analysis
            st.markdown("### Economic Cycle Indicators")
            
            # US economic cycle analysis
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**🇺🇸 US Economic Cycle**")
                
                # Recession/expansion periods
                positive_quarters = len(us_gdp_data[us_gdp_data['real_gdp_growth'] > 0])
                total_quarters = len(us_gdp_data)
                expansion_pct = (positive_quarters / total_quarters) * 100 if total_quarters > 0 else 0
                
                st.metric("Expansion Periods", f"{expansion_pct:.1f}%")
                st.metric("Current Trend", 
                         "Expansion" if us_gdp_data.iloc[0]['real_gdp_growth'] > 0 else "Contraction")
                
                # Volatility
                gdp_volatility = us_gdp_data['real_gdp_growth'].std()
                st.metric("Growth Volatility", f"{gdp_volatility:.1f}%")
            
            with col2:
                st.markdown("**🇬🇧 UK Economic Data**")
                
                if not uk_gdp_all.empty:
                    # Check what columns are available in UK data
                    uk_columns = uk_gdp_all.columns.tolist()
                    sector_col = None
                    if 'sector_code' in uk_columns:
                        sector_col = 'sector_code'
                    elif 'sector' in uk_columns:
                        sector_col = 'sector'
                    elif 'code' in uk_columns:
                        sector_col = 'code'
                    
                    if sector_col:
                        available_sectors = uk_gdp_all[sector_col].unique()
                        st.metric("Available Sectors", f"{len(available_sectors)}")
                    else:
                        st.metric("UK Data Type", "Available")
                    
                    st.metric("Data Points", f"{len(uk_gdp_all):,}")
                    st.metric("Date Range", 
                             f"{uk_gdp_all['date'].min().strftime('%Y-%m')} to {uk_gdp_all['date'].max().strftime('%Y-%m')}")
                else:
                    st.info("No UK data available")
            
            # Policy rate comparison (if we had the data)
            st.markdown("### Policy Environment")
            st.info("""
            🏛️ **Cross-Country Policy Analysis** would include:
            - Federal Funds Rate vs BoE Bank Rate correlation
            - Policy divergence periods and their impact on GDP
            - Monetary policy synchronization analysis
            
            This requires additional central bank rate data integration.
            """)
        else:
            st.info("Insufficient data for synchronization analysis.")
    
    with tab3:
        st.subheader("Relative Economic Performance")
        st.write("**Compare which economy is outperforming and identify key drivers**")
        
        if not us_gdp_data.empty:
            # Performance metrics
            st.markdown("### Performance Summary")
            
            # US performance analysis
            us_avg_growth = us_gdp_data['real_gdp_growth'].mean()
            us_latest_growth = None
            for idx, row in us_gdp_data.iterrows():
                if row['real_gdp_growth'] is not None and not pd.isna(row['real_gdp_growth']):
                    us_latest_growth = row['real_gdp_growth']
                    break
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("**🇺🇸 US Performance Metrics**")
                st.metric("Average Growth", f"{us_avg_growth:.1f}%" if not pd.isna(us_avg_growth) else "No data")
                st.metric("Latest Growth", f"{us_latest_growth:.1f}%" if us_latest_growth is not None else "No data")
                
                # Growth consistency
                growth_std = us_gdp_data['real_gdp_growth'].std()
                consistency_score = "High" if growth_std < 2 else "Medium" if growth_std < 4 else "Low"
                st.metric("Growth Consistency", consistency_score)
            
            with col2:
                st.markdown("**🇬🇧 UK Data Status**")
                if not uk_gdp_all.empty:
                    # Check what columns are available in UK data
                    uk_columns = uk_gdp_all.columns.tolist()
                    sector_col = None
                    if 'sector_code' in uk_columns:
                        sector_col = 'sector_code'
                    elif 'sector' in uk_columns:
                        sector_col = 'sector'
                    elif 'code' in uk_columns:
                        sector_col = 'code'
                    
                    if sector_col:
                        available_sectors = uk_gdp_all[sector_col].unique()
                        st.metric("Sector Coverage", f"{len(available_sectors)} sectors")
                        
                        # Data completeness
                        expected_sectors = ['A', 'B--E', 'F', 'G--T']  # Expected UK sectors
                        completeness = len([s for s in expected_sectors if s in available_sectors]) / len(expected_sectors) * 100
                        st.metric("Data Completeness", f"{completeness:.0f}%")
                    else:
                        st.metric("Data Structure", "Non-sector format")
                        st.metric("Data Completeness", "Unknown")
                    
                    st.metric("Latest Update", uk_gdp_all['date'].max().strftime('%Y-%m'))
                else:
                    st.info("No UK data available")
            
            with col3:
                st.markdown("**⚖️ Comparative Analysis**")
                
                # Now we have synchronized quarterly data for both countries
                if not uk_gdp_all.empty and 'us_quarterly' in locals() and not us_quarterly.empty:
                    # Calculate comparative metrics
                    us_avg = us_quarterly['real_gdp_growth'].mean()
                    uk_avg = None
                    
                    # Get UK average from the chart data
                    from charts.uk_indicators import create_uk_gdp_topline_growth_chart
                    uk_fig = create_uk_gdp_topline_growth_chart(uk_gdp_all)
                    if uk_fig and len(uk_fig.data) > 1:
                        uk_trace = uk_fig.data[1]  # Annualized Rate trace
                        uk_avg = sum(uk_trace.y) / len(uk_trace.y) if len(uk_trace.y) > 0 else None
                    
                    if uk_avg is not None:
                        performance_diff = us_avg - uk_avg
                        leader = "🇺🇸 US" if performance_diff > 0 else "🇬🇧 UK"
                        
                        st.success(f"""
                        **Synchronized Quarterly Comparison:**
                        - **🇺🇸 US Average**: {us_avg:.1f}%
                        - **🇬🇧 UK Average**: {uk_avg:.1f}%
                        - **Performance Leader**: {leader}
                        - **Growth Gap**: {abs(performance_diff):.1f}pp
                        """)
                    else:
                        st.info("UK data available but aggregation needed")
                else:
                    st.info("""
                    **Comparative Analysis Available:**
                    - ✅ UK topline GDP data (synchronized)
                    - ✅ Synchronized quarterly periods
                    - ⏳ Loading comparative metrics...
                    """)
            
            # Component analysis for US
            if not us_gdp_data.empty and 'consumption_contribution' in us_gdp_data.columns:
                st.markdown("### US GDP Growth Drivers")
                
                # Use the most recent data point with valid component data
                latest_us_data = None
                for idx, row in us_gdp_data.iterrows():
                    if (pd.notna(row.get('consumption_contribution')) and 
                        pd.notna(row.get('investment_contribution')) and
                        pd.notna(row.get('government_contribution')) and
                        pd.notna(row.get('net_exports_contribution'))):
                        latest_us_data = row
                        break
                
                if latest_us_data is not None:
                    # Create a simple bar chart of latest contributions
                    components = ['Consumption', 'Investment', 'Government', 'Net Exports']
                    values = [
                        latest_us_data['consumption_contribution'],
                        latest_us_data['investment_contribution'],
                        latest_us_data['government_contribution'],
                        latest_us_data['net_exports_contribution']
                    ]
                    
                    fig_components = go.Figure([
                        go.Bar(
                            x=components,
                            y=values,
                            marker_color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728'],
                            hovertemplate='<b>%{x}</b><br>Contribution: %{y:.1f}%<extra></extra>'
                        )
                    ])
                    
                    fig_components.update_layout(
                        title=f"US GDP Components - Latest Quarter ({latest_us_data['date'].strftime('%Y-%m')})",
                        xaxis_title="Component",
                        yaxis_title="Contribution to GDP Growth (%)",
                        template=CHART_THEME,
                        height=400
                    )
                    
                    fig_components.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
                    
                    st.plotly_chart(fig_components, use_container_width=True, key="us_components_latest")
                else:
                    st.info("💡 Component contribution data not available for the latest period")
            else:
                st.info("💡 US GDP component breakdown data not available in current dataset")
        else:
            st.info("No US data available for performance analysis.")
    
    with tab4:
        st.subheader("Cross-Country Economic Insights")
        st.write("**Key insights from comparing US and UK economic data**")
        
        # Data summary
        st.markdown("### Data Availability Summary")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**🇺🇸 United States**")
            if not us_gdp_data.empty:
                st.write(f"✅ **Data Available**: {len(us_gdp_data)} quarterly observations")
                st.write(f"📅 **Period**: {us_gdp_data['date'].min().strftime('%Y-Q%q')} to {us_gdp_data['date'].max().strftime('%Y-Q%q')}")
                st.write(f"📊 **Components**: GDP growth + 4 component contributions")
                st.write(f"🎯 **Source**: Federal Reserve (FRED) API")
                
                if 'gdp_now_forecast' in us_gdp_data.columns:
                    forecast_available = not us_gdp_data['gdp_now_forecast'].isna().all()
                    st.write(f"🔮 **Forecasts**: {'Available' if forecast_available else 'Not available'}")
            else:
                st.write("❌ **No US data available**")
        
        with col2:
            st.markdown("**🇬🇧 United Kingdom**")
            if not uk_gdp_all.empty:
                st.write(f"✅ **Data Available**: {len(uk_gdp_all)} monthly observations")
                st.write(f"📅 **Period**: {uk_gdp_all['date'].min().strftime('%Y-%m')} to {uk_gdp_all['date'].max().strftime('%Y-%m')}")
                
                # Check what columns are available in UK data
                uk_columns = uk_gdp_all.columns.tolist()
                sector_col = None
                if 'sector_code' in uk_columns:
                    sector_col = 'sector_code'
                elif 'sector' in uk_columns:
                    sector_col = 'sector'
                elif 'code' in uk_columns:
                    sector_col = 'code'
                
                if sector_col:
                    available_sectors = uk_gdp_all[sector_col].unique()
                    st.write(f"📊 **Sectors**: {', '.join(available_sectors)}")
                else:
                    st.write(f"📊 **Data Structure**: {', '.join(uk_columns[:3])}..." if len(uk_columns) > 3 else ', '.join(uk_columns))
                
                st.write(f"🎯 **Source**: ONS Beta API")
                st.write(f"📈 **Type**: GVA Index by sector" if sector_col else "GDP data")
            else:
                st.write("❌ **No UK data available**")
        
        # Analysis limitations and recommendations
        st.markdown("---")
        st.markdown("### Analysis Recommendations")
        
        st.info("""
        💡 **To Enable Full Cross-Country Comparison:**
        
        **Data Enhancements Needed:**
        1. **UK Topline GDP**: Add ONS quarterly GDP data collection
        2. **Policy Rates**: Include Fed Funds Rate and BoE Bank Rate
        3. **Exchange Rates**: USD/GBP for currency-adjusted comparisons
        4. **Inflation Data**: Compare real vs nominal growth
        
        **Advanced Analysis Possibilities:**
        - **Economic Cycle Synchronization**: Cross-correlation analysis
        - **Policy Transmission**: How monetary policy affects GDP in each country
        - **Structural Differences**: Sectoral composition comparisons
        - **Crisis Response**: How each economy responds to external shocks
        
        **Current Capabilities:**
        - ✅ US comprehensive GDP component analysis
        - ✅ UK sector-level GVA trend analysis  
        - ✅ Individual country deep-dive analysis
        """)
        
        # Technical notes
        with st.expander("🔧 Technical Implementation Notes"):
            st.markdown("""
            **Data Architecture:**
            - **US Data**: FRED API → PostgreSQL → Quarterly aggregation → Component analysis
            - **UK Data**: ONS Beta API → PostgreSQL → Monthly aggregation → Sector analysis
            
            **Chart Framework:**
            - Plotly subplots for multi-country visualization
            - Intelligent aggregation based on date range selection
            - Real-time data loading with caching optimization
            
            **Future Enhancements:**
            - Add currency conversion utilities
            - Implement cross-correlation analysis functions
            - Create policy divergence indicators
            - Build crisis detection algorithms
            """)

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
    
    # Forward Rate Analysis and Policy Expectations
    st.header("📈 Forward Rate Analysis & BoE Policy Expectations")
    
    st.markdown("""
    **Extract policy expectations and identify curve trading opportunities from the UK yield curve.**
    
    Based on the Gilt Market Analysis Guide:
    - **Forward Rates**: Calculate implied forward rates showing market expectations
    - **Policy Expectations**: Extract BoE policy rate expectations from near-term forwards
    - **Curve Signals**: Identify steepening/flattening opportunities across different curve segments
    """)
    
    # Load yield curve data for forward rate analysis
    with st.spinner("Loading yield curve data for forward rate analysis..."):
        # Get time span for aggregation
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            time_span_days = (end_date - start_date).days
        else:
            # Default to 1 year for forward rate analysis
            time_span_days = 365
            end_date = datetime.now()
            start_date = end_date - timedelta(days=time_span_days)
        
        # Load BoE yield curves with aggregation for forward rate calculation
        forward_rate_yields = load_boe_yield_curves_aggregated_selective(
            time_span_days=time_span_days,
            yield_types=['nominal'],  # Only need nominal for forward rate calculation
            key_maturities_only=False  # Need full curve for forward rate calculation
        )
        
        # Apply date filtering if session state has date range
        if hasattr(st.session_state, 'date_range') and not forward_rate_yields.empty:
            forward_rate_yields = filter_data_by_date_range(forward_rate_yields, start_date, end_date)
    
    if not forward_rate_yields.empty:
        # Create tabs for forward rate analysis
        forward_tab1, forward_tab2, forward_tab3 = st.tabs([
            "📊 Forward Rates", 
            "🏛️ Policy Expectations", 
            "📈 Curve Trading Signals"
        ])
        
        with forward_tab1:
            st.subheader("Implied Forward Rates Over Time")
            
            try:
                fig_forwards = create_forward_rates_chart(forward_rate_yields)
                if fig_forwards:
                    st.plotly_chart(fig_forwards, use_container_width=True)
                    
                    st.markdown("""
                    **Forward Rate Interpretation:**
                    - **1Y-2Y**: Near-term policy expectations - most sensitive to BoE decisions
                    - **2Y-5Y**: Medium-term economic outlook and structural policy changes
                    - **5Y-10Y**: Long-term growth and inflation expectations
                    - **10Y-30Y**: Very long-term structural economic assumptions
                    """)
                else:
                    st.info("Insufficient data for forward rates chart.")
            except Exception as e:
                st.error(f"Error creating forward rates chart: {str(e)}")
        
        with forward_tab2:
            st.subheader("Current BoE Policy Expectations")
            
            try:
                expectations_df = create_forward_rate_expectations_table(forward_rate_yields)
                if expectations_df is not None and not expectations_df.empty:
                    
                    # Display summary metrics
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        # Count aggressive signals
                        aggressive_count = len(expectations_df[
                            expectations_df['Policy_Signal'].str.contains('AGGRESSIVE', na=False)
                        ])
                        st.metric("🔴 Aggressive Expectations", aggressive_count)
                    
                    with col2:
                        # Count moderate signals  
                        moderate_count = len(expectations_df[
                            expectations_df['Policy_Signal'].str.contains('MODERATE', na=False)
                        ])
                        st.metric("🟡 Moderate Expectations", moderate_count)
                    
                    with col3:
                        # Count stable signals
                        stable_count = len(expectations_df[
                            expectations_df['Policy_Signal'].str.contains('STABLE|NEUTRAL', na=False)
                        ])
                        st.metric("🟢 Stable Expectations", stable_count)
                    
                    # Display expectations table
                    st.markdown("### Current Forward Rate Policy Signals")
                    
                    # Style the expectations table
                    def style_expectations_table(df):
                        def highlight_policy_signals(val):
                            val_str = str(val)
                            if 'AGGRESSIVE' in val_str:
                                return 'background-color: #ffebee'
                            elif 'MODERATE' in val_str:
                                return 'background-color: #fff3e0'
                            elif 'STABLE' in val_str or 'NEUTRAL' in val_str:
                                return 'background-color: #e8f5e8'
                            return ''
                        
                        return df.style.applymap(highlight_policy_signals, subset=['Policy_Signal'])
                    
                    st.dataframe(
                        style_expectations_table(expectations_df),
                        use_container_width=True,
                        hide_index=True
                    )
                    
                    st.markdown("""
                    **Policy Signals Guide:**
                    - 🔴 **AGGRESSIVE**: Significant policy moves expected (>50bp from current)
                    - 🟡 **MODERATE**: Gradual policy changes expected (25-50bp from current)
                    - 🟢 **STABLE/NEUTRAL**: Policy rates expected to remain around current levels
                    """)
                    
                else:
                    st.info("No current policy expectations data available.")
            except Exception as e:
                st.error(f"Error creating policy expectations table: {str(e)}")
        
        with forward_tab3:
            st.subheader("Yield Curve Steepening/Flattening Trading Signals")
            
            try:
                fig_curve_signals = create_curve_steepening_signals_chart(forward_rate_yields)
                if fig_curve_signals:
                    st.plotly_chart(fig_curve_signals, use_container_width=True)
                    
                    st.markdown("""
                    **Curve Trading Opportunities:**
                    - **2s10s**: Most liquid curve trade - policy sensitive front-end vs benchmark 10Y
                    - **5s30s**: Pension/LDI flows sensitive - medium-term vs very long-term rates
                    - **10s30s**: Long-end curve trading - benchmark vs ultra-long gilt rates
                    
                    **Trading Signals:**
                    - **Above 75th percentile (red dash)**: Curve steep → Consider flatteners
                    - **Below 25th percentile (green dash)**: Curve flat → Consider steepeners
                    - **Median line**: Historical average slope for mean reversion trades
                    """)
                else:
                    st.info("Insufficient data for curve trading signals.")
            except Exception as e:
                st.error(f"Error creating curve trading signals: {str(e)}")
        
    else:
        st.warning("⚠️ No yield curve data available for forward rate analysis. Please ensure BoE yield curves data collection is running.")

def show_gilt_swap_analysis():
    """Display gilt-swap spreads analysis for arbitrage opportunities."""
    st.header("🔄 Gilt-Swap Spreads Analysis")
    
    st.markdown("""
    **Analyze UK Gilt vs GBP Interest Rate Swap spreads for arbitrage identification.**
    
    Based on the Gilt Market Analysis Guide strategies:
    - **Gilt-Swap Spreads**: Monitor spread levels across key maturities (2Y, 5Y, 10Y, 30Y)
    - **Historical Context**: Compare current spreads to historical percentiles
    - **Arbitrage Signals**: Identify extreme spreads requiring immediate attention
    - **Trade Direction**: Determine optimal positioning based on spread analysis
    """)
    
    # Load data with intelligent aggregation
    try:
        # Calculate time span for aggregation
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            time_span_days = (end_date - start_date).days
        else:
            # Default to 2 years for gilt-swap analysis
            time_span_days = 730
            end_date = datetime.now()
            start_date = end_date - timedelta(days=time_span_days)
        
        # Load UK BoE yields (nominal only)
        uk_yields = load_boe_yield_curves_aggregated_selective(
            time_span_days, 
            yield_types=['nominal'], 
            key_maturities_only=True
        )
        
        # Load UK swap rates with intelligent aggregation
        uk_swaps = load_uk_swap_rates_aggregated(
            time_span_days,
            maturities=[2.0, 5.0, 10.0, 30.0]  # Key maturities only
        )
        
        # Apply date filtering if session state has date range
        if hasattr(st.session_state, 'date_range'):
            uk_yields = filter_data_by_date_range(uk_yields, start_date, end_date)
            uk_swaps = filter_data_by_date_range(uk_swaps, start_date, end_date)
        
    except Exception as e:
        st.error(f"Error loading gilt-swap data: {str(e)}")
        return
    
    # Check if we have data
    if uk_yields.empty or uk_swaps.empty:
        st.warning("⚠️ No gilt-swap data available. Please ensure UK yield curves and swap rates data collection pipelines are running.")
        return
    
    # Create tabs for different analyses
    tab1, tab2, tab3 = st.tabs([
        "📊 Spreads Analysis", 
        "📈 Historical Context", 
        "⚡ Arbitrage Opportunities"
    ])
    
    with tab1:
        st.subheader("Gilt-Swap Spreads Across Key Maturities")
        
        try:
            # Get date range for chart
            chart_start = start_date if hasattr(st.session_state, 'date_range') else None
            chart_end = end_date if hasattr(st.session_state, 'date_range') else None
            
            fig_spreads = create_gilt_swap_spreads_chart(uk_yields, uk_swaps, chart_start, chart_end)
            if fig_spreads:
                st.plotly_chart(fig_spreads, use_container_width=True)
                
                st.markdown("""
                **Chart Interpretation:**
                - **Positive spread** (gilt yield > swap rate): Gilts cheap relative to swaps → Consider long gilt, short swap
                - **Negative spread** (gilt yield < swap rate): Gilts rich relative to swaps → Consider short gilt, long swap
                - **Percentile bands** show historical context for identifying opportunities
                """)
            else:
                st.info("Insufficient data for spreads analysis chart.")
        except Exception as e:
            st.error(f"Error creating spreads chart: {str(e)}")
    
    with tab2:
        st.subheader("10Y Gilt-Swap Spread Historical Analysis")
        
        try:
            fig_historical = create_gilt_swap_historical_analysis(uk_yields, uk_swaps)
            if fig_historical:
                st.plotly_chart(fig_historical, use_container_width=True)
                
                st.markdown("""
                **Historical Context:**
                - **Gray band**: 25th-75th percentile range (normal trading range)
                - **Above 75th percentile**: Gilts potentially cheap - consider long gilt positions
                - **Below 25th percentile**: Gilts potentially rich - consider short gilt positions
                - **Median line**: Historical average spread level
                """)
            else:
                st.info("Insufficient historical data for context analysis.")
        except Exception as e:
            st.error(f"Error creating historical analysis: {str(e)}")
    
    with tab3:
        st.subheader("Current Arbitrage Opportunities")
        
        try:
            opportunities_df = create_gilt_swap_opportunities_table(uk_yields, uk_swaps)
            if opportunities_df is not None and not opportunities_df.empty:
                
                # Display summary metrics
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    extreme_count = len(opportunities_df[opportunities_df['Signal'].str.contains('EXTREME', na=False)])
                    st.metric("🔴 Extreme Opportunities", extreme_count)
                
                with col2:
                    opportunity_count = len(opportunities_df[opportunities_df['Signal'].str.contains('OPPORTUNITY', na=False)])
                    st.metric("🟡 Trading Opportunities", opportunity_count)
                
                with col3:
                    normal_count = len(opportunities_df[opportunities_df['Signal'].str.contains('NORMAL', na=False)])
                    st.metric("🟢 Normal Spreads", normal_count)
                
                with col4:
                    avg_spread = opportunities_df['Spread_bp'].mean() if 'Spread_bp' in opportunities_df.columns else 0
                    st.metric("📊 Avg Spread", f"{avg_spread:.1f} bp")
                
                # Display opportunities table
                st.markdown("### Current Gilt-Swap Spread Opportunities")
                
                # Style the dataframe for better presentation
                def style_opportunities_table(df):
                    def highlight_signals(val):
                        if '🔴 EXTREME' in str(val):
                            return 'background-color: #ffebee'
                        elif '🟡 OPPORTUNITY' in str(val):
                            return 'background-color: #fff3e0'
                        elif '🟢 NORMAL' in str(val):
                            return 'background-color: #e8f5e8'
                        return ''
                    
                    return df.style.applymap(highlight_signals, subset=['Signal'])
                
                st.dataframe(
                    style_opportunities_table(opportunities_df),
                    use_container_width=True,
                    hide_index=True
                )
                
                st.markdown("""
                **Trading Signals:**
                - 🔴 **EXTREME**: Significant arbitrage opportunity - immediate attention required
                - 🟡 **OPPORTUNITY**: Moderate spread dislocation - monitor for entry
                - 🟢 **NORMAL**: Spread within historical norms - no immediate action
                """)
                
            else:
                st.info("No current arbitrage opportunities data available.")
        except Exception as e:
            st.error(f"Error creating opportunities table: {str(e)}")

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
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Yield Comparison", 
        "📈 Cross-Market Spreads", 
        "🔄 Curve Shapes", 
        "⚡ Arbitrage Opportunities",
        "🚨 Market Stress",
        "🏛️ Sovereign Risk"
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
    
    with tab5:
        st.subheader("Market Stress Dashboard - Crisis Detection")
        st.markdown("**Monitor market stress indicators and identify crisis periods across global markets.**")
        
        try:
            # Create market stress summary first
            stress_metrics = create_stress_summary_metrics(uk_yields, us_yields)
            
            if stress_metrics:
                # Display current stress level
                col1, col2, col3 = st.columns([2, 2, 3])
                
                with col1:
                    st.metric("📊 Overall Stress Level", stress_metrics.get('overall_stress', 'N/A'))
                
                with col2:
                    signal_count = len(stress_metrics.get('stress_signals', []))
                    st.metric("⚠️ Active Stress Signals", signal_count)
                
                with col3:
                    update_date = stress_metrics.get('date')
                    if update_date:
                        st.metric("📅 Last Updated", update_date.strftime('%Y-%m-%d'))
                
                # Display active stress signals
                if stress_metrics.get('stress_signals'):
                    st.markdown("### 🚨 Active Stress Signals")
                    for signal in stress_metrics['stress_signals']:
                        st.markdown(f"- {signal}")
                    
                    st.markdown("---")
            
            # Market stress dashboard
            st.markdown("### Market Stress Indicators")
            
            fig_stress = create_market_stress_dashboard(uk_yields, us_yields, german_yields)
            if fig_stress:
                st.plotly_chart(fig_stress, use_container_width=True)
                
                st.markdown("""
                **Stress Indicators Guide:**
                - **🔴 Red markers**: High stress conditions requiring immediate attention
                - **🟠 Orange markers**: Elevated stress levels - monitor closely  
                - **🟡 Yellow markers**: Mild stress - normal market fluctuations
                - **🟢 Green markers**: Low stress - normal market conditions
                """)
            else:
                st.info("Insufficient data for market stress dashboard.")
            
            # Historical crisis timeline
            st.markdown("### Historical Crisis Periods")
            
            fig_crisis = create_crisis_periods_timeline(uk_yields)
            if fig_crisis:
                st.plotly_chart(fig_crisis, use_container_width=True)
                
                st.markdown("""
                **Crisis Detection Methodology:**
                - **Composite Stress Score**: Combines yield curve inversion, high long-term rates, extreme spreads, and volatility
                - **Crisis Periods**: Identified when stress score ≥ 2.0 for consecutive periods
                - **Severity Levels**: Mild (1.0), Moderate (2.0), High (3.0), Severe (4.0)
                """)
            else:
                st.info("Insufficient historical data for crisis timeline.")
                
        except Exception as e:
            st.error(f"Error creating market stress analysis: {str(e)}")
        
        # Stress analysis methodology
        st.markdown("""
        ---
        **🔬 Stress Detection Methodology:**
        
        **Yield Curve Stress:**
        - 2s10s inversion (negative slope) indicates recession expectations
        - Flat curves (<50bp) suggest policy uncertainty
        
        **Long-end Rate Stress:**
        - 30Y yields >5.5% indicate fiscal/inflation concerns
        - Rapid long-end moves signal pension/LDI forced selling
        
        **Volatility Stress:**
        - 10Y yield volatility >100bp indicates market dislocation
        - Elevated volatility often precedes major market moves
        
        **Cross-market Stress:**
        - Extreme spreads (>200bp) suggest flight-to-quality flows
        - Breakdown of normal correlations indicates crisis conditions
        """)
    
    with tab6:
        st.subheader("Sovereign Risk Analysis - Risk Premiums vs Germany")
        st.markdown("**Analyze relative sovereign credit risk using Germany as the risk-free benchmark.**")
        
        try:
            # Create sovereign risk summary first
            risk_summary_df = create_sovereign_risk_summary_table(uk_yields, us_yields, german_yields)
            
            if risk_summary_df is not None and not risk_summary_df.empty:
                # Display current risk summary
                st.markdown("### Current Sovereign Risk Premiums")
                
                # Create risk level summary metrics
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    high_risk_count = len(risk_summary_df[risk_summary_df['Risk_Level'].str.contains('HIGH RISK', na=False)])
                    st.metric("🔴 High Risk", high_risk_count)
                
                with col2:
                    moderate_risk_count = len(risk_summary_df[risk_summary_df['Risk_Level'].str.contains('MODERATE RISK', na=False)])
                    st.metric("🟡 Moderate Risk", moderate_risk_count)
                
                with col3:
                    low_risk_count = len(risk_summary_df[risk_summary_df['Risk_Level'].str.contains('LOW RISK', na=False)])
                    st.metric("🟢 Low Risk", low_risk_count)
                
                # Display risk summary table
                def style_risk_table(df):
                    def highlight_risk_levels(val):
                        if 'HIGH RISK' in str(val):
                            return 'background-color: #ffebee'
                        elif 'MODERATE RISK' in str(val):
                            return 'background-color: #fff3e0'
                        elif 'LOW RISK' in str(val):
                            return 'background-color: #e8f5e8'
                        return ''
                    
                    return df.style.applymap(highlight_risk_levels, subset=['Risk_Level'])
                
                st.dataframe(
                    style_risk_table(risk_summary_df),
                    use_container_width=True,
                    hide_index=True
                )
                
                st.markdown("---")
            
            # Sovereign risk analysis chart
            st.markdown("### Risk Premium Analysis Over Time")
            
            fig_sovereign = create_sovereign_risk_analysis_chart(uk_yields, us_yields, german_yields)
            if fig_sovereign:
                st.plotly_chart(fig_sovereign, use_container_width=True)
                
                st.markdown("""
                **Sovereign Risk Interpretation:**
                - **Risk Premiums**: Yield differences vs Germany reflect market perception of credit risk
                - **10Y Premiums**: Medium-term sovereign risk and fiscal sustainability concerns
                - **30Y Premiums**: Long-term structural risk and debt sustainability
                - **Term Structure**: Shape of risk premium curve indicates market concerns over different time horizons
                """)
            else:
                st.info("Insufficient data for sovereign risk analysis.")
                
        except Exception as e:
            st.error(f"Error creating sovereign risk analysis: {str(e)}")
        
        # Risk analysis methodology
        st.markdown("""
        ---
        **📊 Risk Analysis Framework:**
        
        **German Benchmark:**
        - Germany used as "risk-free" European benchmark due to AAA rating and low volatility
        - Risk premiums calculated as: Country Yield - German Yield (in basis points)
        
        **Risk Level Thresholds:**
        - **UK**: Low <50bp (10Y), <75bp (30Y) | Moderate 50-100bp (10Y), 75-150bp (30Y) | High >100bp (10Y), >150bp (30Y)
        - **US**: Low <40bp (10Y), <60bp (30Y) | Moderate 40-80bp (10Y), 60-120bp (30Y) | High >80bp (10Y), >120bp (30Y)
        
        **Key Risk Factors:**
        - **Fiscal Position**: Debt-to-GDP ratios and deficit trends
        - **Monetary Policy**: Central bank credibility and policy divergence
        - **Political Risk**: Government stability and policy uncertainty
        - **Economic Fundamentals**: Growth prospects and structural imbalances
        """)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        st.error(f"Application error: {str(e)}")
        logger.exception("Application error")