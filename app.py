"""
Economic Data Dashboard - Main Streamlit Application
"""
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import logging

# Import local modules
from config import DASHBOARD_TITLE, PAGE_ICON, CACHE_TTL
from data_loader import (
    load_fed_funds_daily, load_fed_funds_monthly, load_unemployment_rate,
    load_sp500, load_vix, load_treasury_yields, load_cpi, load_gdp, load_pe_ratios,
    get_latest_metrics, get_uk_latest_metrics, filter_data_by_date_range,
    load_uk_cpi, load_uk_unemployment, load_uk_gdp, load_uk_bank_rate,
    load_boe_yield_curves, load_boe_yield_curves_latest, load_ftse_100,
    load_gilt_market_prices, load_gilt_market_prices_latest,
    load_index_linked_gilt_prices, load_index_linked_gilt_prices_latest,
    load_corporate_bond_prices, load_corporate_bond_prices_latest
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
        ["Overview", "Economic Indicators", "Market Data", "UK Economic Indicators", "UK Market Data", "Data Status"]
    )
    
    # Date range controls
    st.sidebar.title("📅 Date Range")
    
    # Preset time periods
    time_period = st.sidebar.selectbox(
        "Select time period:",
        ["1 Year", "2 Years", "5 Years", "10 Years", "25 Years", "All Data"],
        index=2  # Default to 5 Years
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
    
    # Custom date picker
    with st.sidebar.expander("🎯 Custom Date Range"):
        custom_start = st.date_input(
            "Start date:",
            value=start_date.date(),
            max_value=datetime.now().date()
        )
        custom_end = st.date_input(
            "End date:",
            value=end_date.date(),
            max_value=datetime.now().date()
        )
        
        if st.button("Apply Custom Range"):
            start_date = datetime.combine(custom_start, datetime.min.time())
            end_date = datetime.combine(custom_end, datetime.min.time())
    
    # Store date range in session state for use in pages
    st.session_state.date_range = (start_date, end_date)
    st.sidebar.write(f"**Viewing:** {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    
    # Add data refresh button
    if st.sidebar.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()
    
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
    elif page == "Data Status":
        show_data_status()

def show_overview():
    """Display overview dashboard page."""
    st.header("📊 Economic Data Overview")
    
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
        daily_fed = load_fed_funds_daily()
        
        # Apply date filtering from sidebar selection
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            daily_fed = filter_data_by_date_range(daily_fed, start_date, end_date)
        
        if not daily_fed.empty:
            fig = create_fed_funds_daily_chart(daily_fed)
            if fig:
                st.plotly_chart(fig, use_container_width=True, key="overview_fed")
    
    with col2:
        st.subheader("S&P 500")
        sp500 = load_sp500()
        
        # Apply date filtering from sidebar selection
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            sp500 = filter_data_by_date_range(sp500, start_date, end_date)
        
        if not sp500.empty:
            fig = create_sp500_chart(sp500)
            if fig:
                st.plotly_chart(fig, use_container_width=True, key="overview_sp500")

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
            st.plotly_chart(fig, use_container_width=True, key="econ_fed")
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
            st.plotly_chart(fig, use_container_width=True, key="econ_unemployment")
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
            st.plotly_chart(fig, use_container_width=True, key="econ_cpi")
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
            st.plotly_chart(fig, use_container_width=True, key="econ_gdp")
    else:
        st.info("No GDP data available")

def show_market_data():
    """Display market data page."""
    st.header("📊 Market Data")
    
    # S&P 500
    st.subheader("S&P 500 Index")
    with st.spinner("Loading S&P 500 data..."):
        sp500 = load_sp500()
        
        # Apply date filtering from sidebar selection
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            sp500 = filter_data_by_date_range(sp500, start_date, end_date)
    
    if not sp500.empty:
        fig = create_sp500_chart(sp500)
        if fig:
            st.plotly_chart(fig, use_container_width=True, key="market_sp500")
    else:
        st.info("No S&P 500 data available")
    
    # VIX
    st.subheader("VIX Volatility Index")
    with st.spinner("Loading VIX data..."):
        vix = load_vix()
        
        # Apply date filtering from sidebar selection
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            vix = filter_data_by_date_range(vix, start_date, end_date)
    
    if not vix.empty:
        fig = create_vix_chart(vix)
        if fig:
            st.plotly_chart(fig, use_container_width=True, key="market_vix")
    else:
        st.info("No VIX data available")
    
    # Treasury Yields
    st.subheader("Treasury Yield Curve")
    with st.spinner("Loading Treasury yields data..."):
        treasury = load_treasury_yields()
        
        # Apply date filtering from sidebar selection
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            treasury = filter_data_by_date_range(treasury, start_date, end_date)
    
    if not treasury.empty:
        # Current yield curve
        fig_curve = create_treasury_yield_curve(treasury)
        if fig_curve:
            st.plotly_chart(fig_curve, use_container_width=True, key="market_treasury_curve")
        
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
                st.plotly_chart(fig_historical, use_container_width=True, key="market_treasury_historical")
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
            st.plotly_chart(fig, use_container_width=True, key="market_pe_ratios")
    else:
        st.info("No P/E ratios data available")

def show_data_status():
    """Display data status and diagnostics."""
    st.header("🔍 Data Status")
    
    # Data availability check
    st.subheader("Data Availability")
    
    data_sources = [
        ("Daily Fed Funds Rate", load_fed_funds_daily),
        ("Monthly Fed Funds Rate", load_fed_funds_monthly),
        ("Unemployment Rate", load_unemployment_rate),
        ("S&P 500 Index", load_sp500),
        ("VIX Index", load_vix),
        ("Treasury Yields", load_treasury_yields),
        ("Consumer Price Index", load_cpi),
        ("GDP", load_gdp),
        ("P/E Ratios", load_pe_ratios),
        # UK Data Sources
        ("UK Consumer Price Index", load_uk_cpi),
        ("UK Unemployment Rate", load_uk_unemployment),
        ("UK GDP (Monthly)", load_uk_gdp),
        ("UK Bank Rate", load_uk_bank_rate),
        ("BoE Yield Curves", load_boe_yield_curves),
        ("FTSE 100 Index", load_ftse_100),
        ("Gilt Market Prices", load_gilt_market_prices),
        ("Index-Linked Gilt Prices", load_index_linked_gilt_prices),
        ("Corporate Bond Prices", load_corporate_bond_prices)
    ]
    
    status_data = []
    for name, loader_func in data_sources:
        try:
            df = loader_func()
            if df.empty:
                status = "❌ No Data"
                last_update = "N/A"
                record_count = 0
            else:
                status = "✅ Available"
                if 'date' in df.columns:
                    last_update = df['date'].max().strftime('%Y-%m-%d')
                else:
                    last_update = "Unknown"
                record_count = len(df)
            
        except Exception as e:
            status = f"⚠️ Error: {str(e)[:50]}"
            last_update = "N/A"
            record_count = 0
        
        status_data.append({
            "Data Source": name,
            "Status": status,
            "Latest Data": last_update,
            "Records": record_count
        })
    
    status_df = pd.DataFrame(status_data)
    st.dataframe(status_df, use_container_width=True)
    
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
    st.subheader("UK Bank Rate")
    with st.spinner("Loading UK Bank Rate data..."):
        uk_bank_rate = load_uk_bank_rate()
        
        # Apply date filtering
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            uk_bank_rate = filter_data_by_date_range(uk_bank_rate, start_date, end_date)
    
    if not uk_bank_rate.empty:
        fig = create_uk_bank_rate_chart(uk_bank_rate)
        if fig:
            st.plotly_chart(fig, use_container_width=True, key="uk_bank_rate")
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
            st.plotly_chart(fig, use_container_width=True, key="uk_cpi")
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
            st.plotly_chart(fig, use_container_width=True, key="uk_unemployment")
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
            st.plotly_chart(fig, use_container_width=True, key="uk_gdp")
    else:
        st.info("No UK GDP data available")

def show_uk_market_data():
    """Display UK market data page."""
    st.header("🇬🇧 UK Market Data")
    
    # FTSE 100 Index
    st.subheader("FTSE 100 Index")
    with st.spinner("Loading FTSE 100 data..."):
        ftse_100 = load_ftse_100()
        
        # Apply date filtering
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            ftse_100 = filter_data_by_date_range(ftse_100, start_date, end_date)
    
    if not ftse_100.empty:
        fig = create_ftse_100_chart(ftse_100)
        if fig:
            st.plotly_chart(fig, use_container_width=True, key="ftse_100")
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
            st.plotly_chart(fig_comprehensive, use_container_width=True, key="boe_comprehensive_curves")
        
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
            st.plotly_chart(fig_single, use_container_width=True, key=f"boe_{selected_yield_type}_curve")
        
        # Historical trends
        st.subheader("Historical Yield Trends")
        with st.spinner("Loading historical BoE yield data..."):
            boe_historical = load_boe_yield_curves()
            
            if hasattr(st.session_state, 'date_range'):
                start_date, end_date = st.session_state.date_range
                boe_historical = filter_data_by_date_range(boe_historical, start_date, end_date)
        
        if not boe_historical.empty:
            col1, col2 = st.columns(2)
            with col1:
                hist_yield_type = st.selectbox(
                    "Yield type for historical view:",
                    options=['nominal', 'real', 'inflation', 'ois'],
                    index=0,
                    key="hist_yield_type"
                )
            with col2:
                available_maturities = sorted(boe_historical['maturity_years'].unique())
                default_maturities = [m for m in [2, 5, 10, 20, 30] if m in available_maturities][:3]
                
                selected_maturities = st.multiselect(
                    "Select maturities (years):",
                    options=available_maturities,
                    default=default_maturities,
                    help="Choose up to 5 maturities for cleaner visualization"
                )
            
            if selected_maturities:
                fig_historical = create_boe_historical_yields_chart(
                    boe_historical, hist_yield_type, selected_maturities
                )
                if fig_historical:
                    st.plotly_chart(fig_historical, use_container_width=True, key="boe_historical_yields")
    else:
        st.info("No BoE yield curve data available - please check data collection status")
    
    # Breakeven Inflation Analysis
    st.subheader("📈 Breakeven Inflation Analysis")
    st.write("Market-implied inflation expectations with trading signals based on your Gilt Market Analysis Guide")
    
    if not boe_yield_curves.empty:
        # Check if we have inflation/breakeven data
        boe_full_data = load_boe_yield_curves()
        if hasattr(st.session_state, 'date_range'):
            start_date, end_date = st.session_state.date_range
            boe_full_data = filter_data_by_date_range(boe_full_data, start_date, end_date)
        
        inflation_data = boe_full_data[boe_full_data['yield_type'] == 'inflation'] if not boe_full_data.empty else pd.DataFrame()
        
        if not inflation_data.empty:
            # Historical breakeven trends
            st.subheader("Breakeven Inflation Trends")
            fig_breakeven_trends = create_breakeven_inflation_chart(boe_full_data)
            if fig_breakeven_trends:
                st.plotly_chart(fig_breakeven_trends, use_container_width=True, key="breakeven_trends")
            
            # Current breakeven levels with signals
            col1, col2 = st.columns([1, 1])
            
            with col1:
                st.subheader("Current Breakeven Levels")
                fig_current_levels = create_breakeven_current_levels_chart(load_boe_yield_curves_latest())
                if fig_current_levels:
                    st.plotly_chart(fig_current_levels, use_container_width=True, key="current_breakevens")
            
            with col2:
                st.subheader("Trading Opportunities")
                opportunities_df = create_breakeven_trading_opportunities(load_boe_yield_curves_latest())
                if opportunities_df is not None and not opportunities_df.empty:
                    st.dataframe(opportunities_df, use_container_width=True, key="breakeven_opportunities")
                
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
            st.plotly_chart(fig_comprehensive, use_container_width=True, key="comprehensive_bond_analysis")
        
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
            st.plotly_chart(fig_gilt_analysis, use_container_width=True, key="gilt_market_analysis")
        
        # Summary table of highest yielding gilts
        st.subheader("Top 10 Highest Yielding Gilts")
        gilt_summary_table = create_gilt_prices_summary_table(gilt_market_prices)
        if gilt_summary_table is not None:
            st.dataframe(gilt_summary_table, use_container_width=True, key="gilt_summary_table")
        
        # Comparison chart: BoE official curves vs market prices
        if not boe_yield_curves.empty:
            st.subheader("Yield Comparison: Official BoE vs Market Prices")
            st.write("Compare official Bank of England yield curves with real-time broker pricing")
            
            with st.spinner("Creating yield comparison..."):
                boe_full_data = load_boe_yield_curves_latest()
                fig_comparison = create_gilt_yield_comparison_chart(boe_full_data, gilt_market_prices)
                
                if fig_comparison:
                    st.plotly_chart(fig_comparison, use_container_width=True, key="gilt_boe_comparison")
                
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

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        st.error(f"Application error: {str(e)}")
        logger.exception("Application error")