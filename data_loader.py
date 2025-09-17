"""
Data loading utilities for the economic dashboard.
"""
import pandas as pd
import psycopg2
import streamlit as st
from typing import Optional, Dict, Any
import logging
from datetime import datetime, timedelta
from config import DATABASE_URL, CACHE_TTL, MAX_BOND_RECORDS, MAX_TIMESERIES_RECORDS, MAX_CHART_POINTS

logger = logging.getLogger(__name__)

def calculate_aggregation_level(start_date: datetime, end_date: datetime) -> str:
    """Determine aggregation level based on date range."""
    time_span_days = (end_date - start_date).days
    
    if time_span_days <= 730:  # 2 years or less
        return 'daily'
    elif time_span_days <= 1825:  # 2-5 years  
        return 'weekly'
    else:  # > 5 years
        return 'monthly'

def filter_data_by_date_range(df: pd.DataFrame, start_date: datetime, end_date: datetime) -> pd.DataFrame:
    """Filter dataframe by date range only."""
    if df.empty or 'date' not in df.columns:
        return df
    
    # Ensure dates are datetime objects
    if not pd.api.types.is_datetime64_any_dtype(df['date']):
        df['date'] = pd.to_datetime(df['date'])
    
    # Filter by date range
    mask = (df['date'] >= start_date) & (df['date'] <= end_date)
    return df[mask].copy()



def optimize_for_charting(df: pd.DataFrame, max_points: int = MAX_CHART_POINTS) -> pd.DataFrame:
    """Optimize dataframe for charting by limiting data points while preserving trends."""
    if df.empty or len(df) <= max_points:
        return df
    
    # Calculate sampling ratio
    n_records = len(df)
    sample_ratio = max_points / n_records
    
    logger.info(f"Chart optimization: reducing {n_records:,} points to {max_points:,} ({sample_ratio:.2%} sampling)")
    
    # For time series data, ensure we keep first and last points
    if 'date' in df.columns:
        df_sorted = df.sort_values('date').copy()
        
        # Always keep first and last points
        first_point = df_sorted.iloc[0:1].copy()
        last_point = df_sorted.iloc[-1:].copy()
        
        # Sample middle points
        middle_points = df_sorted.iloc[1:-1]
        if len(middle_points) > 0:
            # Use systematic sampling to preserve trends
            step = max(1, len(middle_points) // (max_points - 2))
            sampled_middle = middle_points.iloc[::step][:max_points-2]
            
            # Combine and sort
            result = pd.concat([first_point, sampled_middle, last_point], ignore_index=True)
            result = result.sort_values('date').reset_index(drop=True)
        else:
            result = pd.concat([first_point, last_point], ignore_index=True)
    else:
        # For non-time series, use systematic sampling
        step = max(1, n_records // max_points)
        result = df.iloc[::step][:max_points].copy()
    
    logger.info(f"Chart optimization complete: {len(result):,} points retained")
    return result

def get_database_connection():
    """Get database connection."""
    if not DATABASE_URL:
        st.error("DATABASE_URL environment variable not set")
        st.write(f"Debug: DATABASE_URL = {DATABASE_URL}")
        st.stop()
    
    try:
        return psycopg2.connect(DATABASE_URL)
    except Exception as e:
        st.error(f"Failed to connect to database: {str(e)}")
        st.stop()

@st.cache_data(ttl=CACHE_TTL)
def load_fed_funds_daily(start_date: datetime = None, end_date: datetime = None) -> pd.DataFrame:
    """Load Federal Funds Rate data with intelligent aggregation based on date range."""
    
    # If no date range provided, use last year as default
    if start_date is None or end_date is None:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
    
    aggregation_level = calculate_aggregation_level(start_date, end_date)
    
    # Build query based on aggregation level
    if aggregation_level == 'daily':
        query = """
        SELECT date, effective_rate as rate
        FROM daily_federal_funds_rate
        WHERE date >= %s AND date <= %s
        ORDER BY date DESC
        """
    elif aggregation_level == 'weekly':
        query = """
        SELECT 
            date_trunc('week', date) as date,
            AVG(effective_rate) as rate
        FROM daily_federal_funds_rate
        WHERE date >= %s AND date <= %s
        GROUP BY date_trunc('week', date)
        ORDER BY date DESC
        """
    else:  # monthly
        query = """
        SELECT 
            date_trunc('month', date) as date,
            AVG(effective_rate) as rate
        FROM daily_federal_funds_rate
        WHERE date >= %s AND date <= %s
        GROUP BY date_trunc('month', date)
        ORDER BY date DESC
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn, params=(start_date, end_date))
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading fed funds data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_fed_funds_daily_aggregated(time_span_days: int) -> pd.DataFrame:
    """Load aggregated Federal Funds Rate data based on time span for better performance."""
    if time_span_days <= 730:  # 2 years or less - daily data
        return load_fed_funds_daily()
    elif time_span_days <= 1825:  # 2-5 years - weekly aggregation
        query = """
        SELECT 
            date_trunc('week', date) as date,
            AVG(effective_rate) as rate
        FROM daily_federal_funds_rate
        GROUP BY date_trunc('week', date)
        ORDER BY date DESC
        """
    else:  # > 5 years - monthly aggregation
        query = """
        SELECT 
            date_trunc('month', date) as date,
            AVG(effective_rate) as rate
        FROM daily_federal_funds_rate
        GROUP BY date_trunc('month', date)
        ORDER BY date DESC
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading aggregated fed funds data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_fed_funds_monthly() -> pd.DataFrame:
    """Load monthly Federal Funds Rate data."""
    query = """
    SELECT date, effective_rate as rate
    FROM federal_funds_rate
    ORDER BY date DESC
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading monthly fed funds data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_unemployment_rate() -> pd.DataFrame:
    """Load unemployment rate data."""
    query = """
    SELECT date, rate
    FROM unemployment_rate
    ORDER BY date DESC
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading unemployment data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_sp500(start_date: datetime = None, end_date: datetime = None) -> pd.DataFrame:
    """Load S&P 500 index data with intelligent aggregation based on date range."""
    
    # If no date range provided, use last year as default
    if start_date is None or end_date is None:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
    
    aggregation_level = calculate_aggregation_level(start_date, end_date)
    
    # Build query based on aggregation level
    if aggregation_level == 'daily':
        query = """
        SELECT date, close_price
        FROM sp500_index
        WHERE date >= %s AND date <= %s
        ORDER BY date DESC
        """
    elif aggregation_level == 'weekly':
        query = """
        SELECT 
            date_trunc('week', date) + interval '6 days' as date,
            (array_agg(close_price ORDER BY date DESC))[1] as close_price
        FROM sp500_index
        WHERE date >= %s AND date <= %s
        GROUP BY date_trunc('week', date)
        ORDER BY date DESC
        """
    else:  # monthly
        query = """
        SELECT 
            date_trunc('month', date) + interval '1 month' - interval '1 day' as date,
            (array_agg(close_price ORDER BY date DESC))[1] as close_price
        FROM sp500_index
        WHERE date >= %s AND date <= %s
        GROUP BY date_trunc('month', date)
        ORDER BY date DESC
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn, params=(start_date, end_date))
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading S&P 500 data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_sp500_aggregated(time_span_days: int) -> pd.DataFrame:
    """Load aggregated S&P 500 data based on time span for better performance."""
    if time_span_days <= 730:  # 2 years or less - daily data
        return load_sp500()
    elif time_span_days <= 1825:  # 2-5 years - weekly aggregation (end of week)
        query = """
        SELECT 
            date_trunc('week', date) + interval '6 days' as date,
            (array_agg(close_price ORDER BY date DESC))[1] as close_price
        FROM sp500_index
        GROUP BY date_trunc('week', date)
        ORDER BY date DESC
        """
    else:  # > 5 years - monthly aggregation (end of month)
        query = """
        SELECT 
            date_trunc('month', date) + interval '1 month' - interval '1 day' as date,
            (array_agg(close_price ORDER BY date DESC))[1] as close_price
        FROM sp500_index
        GROUP BY date_trunc('month', date)
        ORDER BY date DESC
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading aggregated S&P 500 data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_vix(start_date: datetime = None, end_date: datetime = None) -> pd.DataFrame:
    """Load VIX volatility data with intelligent aggregation based on date range."""
    
    # If no date range provided, use last year as default
    if start_date is None or end_date is None:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
    
    aggregation_level = calculate_aggregation_level(start_date, end_date)
    
    # Build query based on aggregation level
    if aggregation_level == 'daily':
        query = """
        SELECT date, close_price as vix
        FROM vix_index
        WHERE date >= %s AND date <= %s
        ORDER BY date DESC
        """
    elif aggregation_level == 'weekly':
        query = """
        SELECT 
            date_trunc('week', date) + interval '6 days' as date,
            (array_agg(close_price ORDER BY date DESC))[1] as vix
        FROM vix_index
        WHERE date >= %s AND date <= %s
        GROUP BY date_trunc('week', date)
        ORDER BY date DESC
        """
    else:  # monthly
        query = """
        SELECT 
            date_trunc('month', date) + interval '1 month' - interval '1 day' as date,
            (array_agg(close_price ORDER BY date DESC))[1] as vix
        FROM vix_index
        WHERE date >= %s AND date <= %s
        GROUP BY date_trunc('month', date)
        ORDER BY date DESC
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn, params=(start_date, end_date))
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading VIX data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_vix_aggregated(time_span_days: int) -> pd.DataFrame:
    """Load aggregated VIX data based on time span for better performance."""
    if time_span_days <= 730:  # 2 years or less - daily data
        return load_vix()
    elif time_span_days <= 1825:  # 2-5 years - weekly aggregation (end of week)
        query = """
        SELECT 
            date_trunc('week', date) + interval '6 days' as date,
            (array_agg(close_price ORDER BY date DESC))[1] as vix
        FROM vix_index
        GROUP BY date_trunc('week', date)
        ORDER BY date DESC
        """
    else:  # > 5 years - monthly aggregation (end of month)
        query = """
        SELECT 
            date_trunc('month', date) + interval '1 month' - interval '1 day' as date,
            (array_agg(close_price ORDER BY date DESC))[1] as vix
        FROM vix_index
        GROUP BY date_trunc('month', date)
        ORDER BY date DESC
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading aggregated VIX data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_treasury_yields_aggregated(time_span_days: int) -> pd.DataFrame:
    """Load aggregated Treasury yield data based on time span for better performance."""
    if time_span_days <= 730:  # 2 years or less - daily data
        return load_treasury_yields()
    elif time_span_days <= 1825:  # 2-5 years - weekly aggregation
        query = """
        SELECT 
            date_trunc('week', date) as date,
            maturity,
            AVG(yield_rate) as yield_rate
        FROM fred_treasury_yields
        GROUP BY date_trunc('week', date), maturity
        ORDER BY date DESC, maturity
        """
    else:  # > 5 years - monthly aggregation
        query = """
        SELECT 
            date_trunc('month', date) as date,
            maturity,
            AVG(yield_rate) as yield_rate
        FROM fred_treasury_yields
        GROUP BY date_trunc('month', date), maturity
        ORDER BY date DESC, maturity
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading aggregated Treasury yields data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_treasury_yields(start_date: datetime = None, end_date: datetime = None) -> pd.DataFrame:
    """Load Treasury yield curve data with intelligent aggregation based on date range."""
    
    # If no date range provided, use last year as default
    if start_date is None or end_date is None:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
    
    aggregation_level = calculate_aggregation_level(start_date, end_date)
    
    # Build query based on aggregation level
    if aggregation_level == 'daily':
        query = """
        SELECT date, maturity, yield_rate
        FROM fred_treasury_yields
        WHERE date >= %s AND date <= %s
        ORDER BY date DESC, maturity
        """
    elif aggregation_level == 'weekly':
        query = """
        SELECT 
            date_trunc('week', date) as date,
            maturity,
            AVG(yield_rate) as yield_rate
        FROM fred_treasury_yields
        WHERE date >= %s AND date <= %s
        GROUP BY date_trunc('week', date), maturity
        ORDER BY date DESC, maturity
        """
    else:  # monthly
        query = """
        SELECT 
            date_trunc('month', date) as date,
            maturity,
            AVG(yield_rate) as yield_rate
        FROM fred_treasury_yields
        WHERE date >= %s AND date <= %s
        GROUP BY date_trunc('month', date), maturity
        ORDER BY date DESC, maturity
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn, params=(start_date, end_date))
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading Treasury yields data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_cpi() -> pd.DataFrame:
    """Load Consumer Price Index data."""
    query = """
    SELECT date, value as cpi, year_over_year_change
    FROM consumer_price_index
    ORDER BY date DESC
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading CPI data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_gdp() -> pd.DataFrame:
    """Load GDP data."""
    query = """
    SELECT quarter as date, gdp_billions
    FROM gross_domestic_product
    ORDER BY quarter DESC
    LIMIT 320
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading GDP data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_pe_ratios() -> pd.DataFrame:
    """Load P/E ratios data."""
    query = """
    SELECT date, sp500_pe, sp500_shiller_pe as shiller_pe
    FROM pe_ratios
    ORDER BY date DESC
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading P/E ratios data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def get_latest_metrics() -> Dict[str, Any]:
    """Get latest values for key economic metrics."""
    metrics = {}
    
    # Fed Funds Rate (daily)
    fed_daily = load_fed_funds_daily()
    if not fed_daily.empty:
        metrics['fed_funds_rate'] = {
            'value': fed_daily.iloc[0]['rate'],
            'date': fed_daily.iloc[0]['date'].strftime('%Y-%m-%d')
        }
    
    # Unemployment Rate
    unemployment = load_unemployment_rate()
    if not unemployment.empty:
        metrics['unemployment_rate'] = {
            'value': unemployment.iloc[0]['rate'],
            'date': unemployment.iloc[0]['date'].strftime('%Y-%m-%d')
        }
    
    # S&P 500
    sp500 = load_sp500()
    if not sp500.empty:
        metrics['sp500'] = {
            'value': sp500.iloc[0]['close_price'],
            'date': sp500.iloc[0]['date'].strftime('%Y-%m-%d')
        }
    
    # VIX
    vix = load_vix()
    if not vix.empty:
        metrics['vix'] = {
            'value': vix.iloc[0]['vix'],
            'date': vix.iloc[0]['date'].strftime('%Y-%m-%d')
        }
    
    # GDP (latest quarter)
    gdp = load_gdp()
    if not gdp.empty:
        metrics['gdp'] = {
            'value': gdp.iloc[0]['gdp_billions'],
            'date': gdp.iloc[0]['date'].strftime('%Y-%m-%d')
        }
    
    # CPI and Inflation (latest month)
    cpi = load_cpi()
    if not cpi.empty:
        latest_cpi = cpi.iloc[0]
        metrics['cpi'] = {
            'value': latest_cpi['cpi'],
            'date': latest_cpi['date'].strftime('%Y-%m-%d')
        }
        # Add inflation YoY if available
        if pd.notna(latest_cpi['year_over_year_change']):
            metrics['inflation_yoy'] = {
                'value': latest_cpi['year_over_year_change'],
                'date': latest_cpi['date'].strftime('%Y-%m-%d')
            }
    
    # P/E Ratios (latest available)
    pe_ratios = load_pe_ratios()
    if not pe_ratios.empty:
        latest_pe = pe_ratios.iloc[0]
        if pd.notna(latest_pe['sp500_pe']):
            metrics['sp500_pe'] = {
                'value': latest_pe['sp500_pe'],
                'date': latest_pe['date'].strftime('%Y-%m-%d')
            }
        if pd.notna(latest_pe['shiller_pe']):
            metrics['shiller_pe'] = {
                'value': latest_pe['shiller_pe'],
                'date': latest_pe['date'].strftime('%Y-%m-%d')
            }
    
    return metrics

@st.cache_data(ttl=CACHE_TTL)
def get_uk_latest_metrics() -> Dict[str, Any]:
    """Get latest values for key UK economic metrics."""
    uk_metrics = {}
    
    # UK Bank Rate
    uk_bank_rate = load_uk_bank_rate()
    if not uk_bank_rate.empty:
        uk_metrics['uk_bank_rate'] = {
            'value': uk_bank_rate.iloc[0]['bank_rate'],
            'date': uk_bank_rate.iloc[0]['date'].strftime('%Y-%m-%d')
        }
    
    # UK CPI
    uk_cpi = load_uk_cpi()
    if not uk_cpi.empty:
        latest_cpi = uk_cpi.iloc[0]
        uk_metrics['uk_cpi'] = {
            'value': latest_cpi['cpi_value'],
            'date': latest_cpi['date'].strftime('%Y-%m-%d')
        }
        # Add UK inflation YoY if available
        if pd.notna(latest_cpi['year_over_year_change']):
            uk_metrics['uk_inflation_yoy'] = {
                'value': latest_cpi['year_over_year_change'],
                'date': latest_cpi['date'].strftime('%Y-%m-%d')
            }
    
    # UK Unemployment Rate
    uk_unemployment = load_uk_unemployment()
    if not uk_unemployment.empty:
        uk_metrics['uk_unemployment'] = {
            'value': uk_unemployment.iloc[0]['unemployment_rate'],
            'date': uk_unemployment.iloc[0]['date'].strftime('%Y-%m-%d')
        }
    
    # UK GDP
    uk_gdp = load_uk_gdp()
    if not uk_gdp.empty:
        uk_metrics['uk_gdp'] = {
            'value': uk_gdp.iloc[0]['gdp_index'],
            'date': uk_gdp.iloc[0]['date'].strftime('%Y-%m-%d')
        }
    
    # FTSE 100
    ftse_100 = load_ftse_100()
    if not ftse_100.empty:
        uk_metrics['ftse_100'] = {
            'value': ftse_100.iloc[0]['close_price'],
            'date': ftse_100.iloc[0]['date'].strftime('%Y-%m-%d')
        }
    
    return uk_metrics

# UK Data Loading Functions

@st.cache_data(ttl=CACHE_TTL)
def load_uk_cpi() -> pd.DataFrame:
    """Load UK Consumer Price Index (CPIH) data."""
    query = """
    SELECT date, value as cpi_value, 
           year_over_year_change, month_over_month_change
    FROM uk_consumer_price_index
    ORDER BY date DESC
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading UK CPI data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_uk_unemployment() -> pd.DataFrame:
    """Load UK unemployment rate data."""
    query = """
    SELECT date, rate as unemployment_rate
    FROM uk_unemployment_rate
    ORDER BY date DESC
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading UK unemployment data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_uk_gdp() -> pd.DataFrame:
    """Load UK GDP monthly data."""
    query = """
    SELECT date, gdp_index
    FROM uk_gross_domestic_product
    ORDER BY date DESC
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading UK GDP data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_uk_bank_rate() -> pd.DataFrame:
    """Load UK Bank Rate data (monthly)."""
    query = """
    SELECT date, rate as bank_rate
    FROM uk_monthly_bank_rate
    ORDER BY date DESC
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading UK Bank Rate data: {str(e)}")
        return pd.DataFrame()


@st.cache_data(ttl=CACHE_TTL)
def load_boe_yield_curves(key_maturities_only: bool = False) -> pd.DataFrame:
    """Load comprehensive BoE yield curve data (80+ maturities, 4 types)."""
    
    # For historical analysis, focus on key maturities to reduce data volume
    maturity_filter = ""
    if key_maturities_only:
        key_maturities = [0.25, 0.5, 1, 2, 5, 10, 15, 20, 25, 30]  # Key benchmark maturities
        maturity_list = "(" + ",".join(map(str, key_maturities)) + ")"
        maturity_filter = f"AND maturity_years IN {maturity_list}"
    
    query = f"""
    SELECT date, maturity_years, yield_rate, yield_type
    FROM boe_yield_curves
    WHERE 1=1 {maturity_filter}
    ORDER BY date DESC, yield_type, maturity_years
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'], utc=True).dt.tz_localize(None)  # Convert to naive datetime
        conn.close()
        logger.info(f"Loaded {len(df):,} BoE yield curve records (key_maturities_only={key_maturities_only})")
        return df
    except Exception as e:
        logger.error(f"Error loading BoE yield curve data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_boe_yield_curves_aggregated(time_span_days: int, key_maturities_only: bool = True) -> pd.DataFrame:
    """Load aggregated BoE yield curve data based on time span for better performance."""
    
    # Key maturities for analysis
    key_maturities = [0.25, 0.5, 1, 2, 5, 10, 15, 20, 25, 30]
    maturity_list = "(" + ",".join(map(str, key_maturities)) + ")"
    maturity_filter = f"AND maturity_years IN {maturity_list}" if key_maturities_only else ""
    
    if time_span_days <= 730:  # 2 years or less - daily data
        return load_boe_yield_curves(key_maturities_only=key_maturities_only)
    elif time_span_days <= 1825:  # 2-5 years - weekly aggregation
        query = f"""
        SELECT 
            date_trunc('week', date) as date,
            maturity_years,
            AVG(yield_rate) as yield_rate,
            yield_type
        FROM boe_yield_curves
        WHERE 1=1 {maturity_filter}
        GROUP BY date_trunc('week', date), maturity_years, yield_type
        ORDER BY date DESC, yield_type, maturity_years
        """
    else:  # > 5 years - monthly aggregation
        query = f"""
        SELECT 
            date_trunc('month', date) as date,
            maturity_years,
            AVG(yield_rate) as yield_rate,
            yield_type
        FROM boe_yield_curves
        WHERE 1=1 {maturity_filter}
        GROUP BY date_trunc('month', date), maturity_years, yield_type
        ORDER BY date DESC, yield_type, maturity_years
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'], utc=True).dt.tz_localize(None)  # Convert to naive datetime
        conn.close()
        logger.info(f"Loaded {len(df):,} aggregated BoE yield curve records for {time_span_days} day span")
        return df
    except Exception as e:
        logger.error(f"Error loading aggregated BoE yield curve data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_boe_yield_curves_selective(yield_types: list = None, maturities: list = None, key_maturities_only: bool = False) -> pd.DataFrame:
    """Load BoE yield curve data with selective filters for yield types and maturities."""
    
    # Build WHERE clause filters
    filters = []
    
    # Yield type filter
    if yield_types:
        yield_type_list = "(" + ",".join([f"'{yt}'" for yt in yield_types]) + ")"
        filters.append(f"yield_type IN {yield_type_list}")
    
    # Maturity filter
    if maturities:
        maturity_list = "(" + ",".join(map(str, maturities)) + ")"
        filters.append(f"maturity_years IN {maturity_list}")
    elif key_maturities_only:
        key_maturities = [0.25, 0.5, 1, 2, 5, 10, 15, 20, 25, 30]
        maturity_list = "(" + ",".join(map(str, key_maturities)) + ")"
        filters.append(f"maturity_years IN {maturity_list}")
    
    # Combine filters
    where_clause = "WHERE " + " AND ".join(filters) if filters else ""
    
    query = f"""
    SELECT date, maturity_years, yield_rate, yield_type
    FROM boe_yield_curves
    {where_clause}
    ORDER BY date DESC, yield_type, maturity_years
    """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        
        # Handle timezone issues - ensure dates are timezone-naive for consistency
        if df['date'].dt.tz is not None:
            df['date'] = df['date'].dt.tz_localize(None)
        
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading selective BoE yield data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_boe_yield_curves_aggregated_selective(time_span_days: int, yield_types: list = None, maturities: list = None, key_maturities_only: bool = True) -> pd.DataFrame:
    """Load aggregated BoE yield curve data with selective filters."""
    
    # Build WHERE clause filters  
    filters = []
    
    # Yield type filter
    if yield_types:
        yield_type_list = "(" + ",".join([f"'{yt}'" for yt in yield_types]) + ")"
        filters.append(f"yield_type IN {yield_type_list}")
    
    # Maturity filter
    if maturities:
        maturity_list = "(" + ",".join(map(str, maturities)) + ")"
        filters.append(f"maturity_years IN {maturity_list}")
    elif key_maturities_only:
        key_maturities = [0.25, 0.5, 1, 2, 5, 10, 15, 20, 25, 30]
        maturity_list = "(" + ",".join(map(str, key_maturities)) + ")"
        filters.append(f"maturity_years IN {maturity_list}")
    
    # Combine filters
    where_clause = "WHERE " + " AND ".join(filters) if filters else "WHERE 1=1"
    
    if time_span_days <= 730:  # 2 years or less - daily data
        return load_boe_yield_curves_selective(yield_types=yield_types, maturities=maturities, key_maturities_only=key_maturities_only)
    elif time_span_days <= 1825:  # 2-5 years - weekly aggregation
        query = f"""
        SELECT 
            date_trunc('week', date) as date,
            maturity_years,
            AVG(yield_rate) as yield_rate,
            yield_type
        FROM boe_yield_curves
        {where_clause}
        GROUP BY date_trunc('week', date), maturity_years, yield_type
        ORDER BY date DESC, yield_type, maturity_years
        """
    else:  # > 5 years - monthly aggregation
        query = f"""
        SELECT 
            date_trunc('month', date) as date,
            maturity_years,
            AVG(yield_rate) as yield_rate,
            yield_type
        FROM boe_yield_curves
        {where_clause}
        GROUP BY date_trunc('month', date), maturity_years, yield_type
        ORDER BY date DESC, yield_type, maturity_years
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        
        # Handle timezone issues - ensure dates are timezone-naive for consistency
        if df['date'].dt.tz is not None:
            df['date'] = df['date'].dt.tz_localize(None)
        
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading selective aggregated BoE yield data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL) 
def load_boe_yield_curves_latest() -> pd.DataFrame:
    """Load latest BoE yield curve data for current curve visualization."""
    query = """
    SELECT date, maturity_years, yield_rate, yield_type
    FROM boe_yield_curves
    WHERE date = (SELECT MAX(date) FROM boe_yield_curves)
    ORDER BY yield_type, maturity_years
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading latest BoE yield curve data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_ftse_100(start_date: datetime = None, end_date: datetime = None) -> pd.DataFrame:
    """Load FTSE 100 index data with intelligent aggregation based on date range."""
    
    # If no date range provided, use last year as default
    if start_date is None or end_date is None:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
    
    aggregation_level = calculate_aggregation_level(start_date, end_date)
    
    # Build query based on aggregation level
    if aggregation_level == 'daily':
        query = """
        SELECT date, open_price, high_price, low_price, close_price, volume
        FROM ftse_100_index
        WHERE date >= %s AND date <= %s
        ORDER BY date DESC
        """
    elif aggregation_level == 'weekly':
        query = """
        SELECT 
            date_trunc('week', date) + interval '6 days' as date,
            (array_agg(open_price ORDER BY date ASC))[1] as open_price,
            MAX(high_price) as high_price,
            MIN(low_price) as low_price,
            (array_agg(close_price ORDER BY date DESC))[1] as close_price,
            SUM(volume) as volume
        FROM ftse_100_index
        WHERE date >= %s AND date <= %s
        GROUP BY date_trunc('week', date)
        ORDER BY date DESC
        """
    else:  # monthly
        query = """
        SELECT 
            date_trunc('month', date) + interval '1 month' - interval '1 day' as date,
            (array_agg(open_price ORDER BY date ASC))[1] as open_price,
            MAX(high_price) as high_price,
            MIN(low_price) as low_price,
            (array_agg(close_price ORDER BY date DESC))[1] as close_price,
            SUM(volume) as volume
        FROM ftse_100_index
        WHERE date >= %s AND date <= %s
        GROUP BY date_trunc('month', date)
        ORDER BY date DESC
        """
    
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn, params=(start_date, end_date))
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading FTSE 100 data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_gilt_market_prices(limit_records: bool = True) -> pd.DataFrame:
    """Load real-time gilt market prices from Hargreaves Lansdown broker."""
    limit_clause = f"LIMIT {MAX_BOND_RECORDS * 10}" if limit_records else ""  # Allow for multiple scraping dates
    
    query = f"""
    SELECT 
        bond_name, clean_price, accrued_interest, dirty_price,
        coupon_rate, maturity_date, years_to_maturity,
        ytm, after_tax_ytm, scraped_date
    FROM gilt_market_prices
    ORDER BY scraped_date DESC, years_to_maturity
    {limit_clause}
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['maturity_date'] = pd.to_datetime(df['maturity_date'])
        df['scraped_date'] = pd.to_datetime(df['scraped_date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading gilt market prices data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_gilt_market_prices_latest() -> pd.DataFrame:
    """Load the most recent gilt market prices scraping."""
    query = """
    SELECT 
        bond_name, clean_price, accrued_interest, dirty_price,
        coupon_rate, maturity_date, years_to_maturity,
        ytm, after_tax_ytm, scraped_date
    FROM gilt_market_prices
    WHERE scraped_date = (SELECT MAX(scraped_date) FROM gilt_market_prices)
    ORDER BY years_to_maturity
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['maturity_date'] = pd.to_datetime(df['maturity_date'])
        df['scraped_date'] = pd.to_datetime(df['scraped_date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading latest gilt market prices: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_index_linked_gilt_prices(limit_records: bool = True) -> pd.DataFrame:
    """Load index-linked gilt prices from Hargreaves Lansdown broker."""
    limit_clause = f"LIMIT {MAX_BOND_RECORDS * 10}" if limit_records else ""  # Allow for multiple scraping dates
    
    query = f"""
    SELECT 
        bond_name, clean_price, accrued_interest, dirty_price,
        coupon_rate, maturity_date, years_to_maturity,
        real_yield, after_tax_real_yield, inflation_assumption, scraped_date
    FROM index_linked_gilt_prices
    ORDER BY scraped_date DESC, years_to_maturity
    {limit_clause}
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['maturity_date'] = pd.to_datetime(df['maturity_date'])
        df['scraped_date'] = pd.to_datetime(df['scraped_date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading index-linked gilt prices data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_index_linked_gilt_prices_latest() -> pd.DataFrame:
    """Load the most recent index-linked gilt prices scraping."""
    query = """
    SELECT 
        bond_name, clean_price, accrued_interest, dirty_price,
        coupon_rate, maturity_date, years_to_maturity,
        real_yield, after_tax_real_yield, inflation_assumption, scraped_date
    FROM index_linked_gilt_prices
    WHERE scraped_date = (SELECT MAX(scraped_date) FROM index_linked_gilt_prices)
    ORDER BY years_to_maturity
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['maturity_date'] = pd.to_datetime(df['maturity_date'])
        df['scraped_date'] = pd.to_datetime(df['scraped_date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading latest index-linked gilt prices data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_corporate_bond_prices(limit_records: bool = True) -> pd.DataFrame:
    """Load corporate bond prices from Hargreaves Lansdown broker."""
    limit_clause = f"LIMIT {MAX_BOND_RECORDS * 10}" if limit_records else ""  # Allow for multiple scraping dates
    
    query = f"""
    SELECT 
        bond_name, company_name, clean_price, accrued_interest, dirty_price,
        coupon_rate, maturity_date, years_to_maturity,
        ytm, after_tax_ytm, credit_rating, scraped_date
    FROM corporate_bond_prices
    ORDER BY scraped_date DESC, years_to_maturity
    {limit_clause}
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['maturity_date'] = pd.to_datetime(df['maturity_date'])
        df['scraped_date'] = pd.to_datetime(df['scraped_date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading corporate bond prices data: {str(e)}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL)
def load_corporate_bond_prices_latest() -> pd.DataFrame:
    """Load the most recent corporate bond prices scraping."""
    query = """
    SELECT 
        bond_name, company_name, clean_price, accrued_interest, dirty_price,
        coupon_rate, maturity_date, years_to_maturity,
        ytm, after_tax_ytm, credit_rating, scraped_date
    FROM corporate_bond_prices
    WHERE scraped_date = (SELECT MAX(scraped_date) FROM corporate_bond_prices)
    ORDER BY ytm DESC
    """
    try:
        conn = get_database_connection()
        df = pd.read_sql_query(query, conn)
        df['maturity_date'] = pd.to_datetime(df['maturity_date'])
        df['scraped_date'] = pd.to_datetime(df['scraped_date'])
        conn.close()
        return df
    except Exception as e:
        logger.error(f"Error loading latest corporate bond prices data: {str(e)}")
        return pd.DataFrame()