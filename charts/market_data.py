"""
Market data chart components.
"""
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import streamlit as st
from config import CHART_THEME, PRIMARY_COLOR, SECONDARY_COLOR

def create_sp500_chart(df: pd.DataFrame):
    """Create S&P 500 performance chart."""
    if df.empty:
        return None
    
    # Calculate daily returns
    df_sorted = df.sort_values('date')
    df_sorted['daily_return'] = df_sorted['close_price'].pct_change() * 100
    
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=('S&P 500 Index', 'Daily Returns (%)'),
        vertical_spacing=0.1,
        row_heights=[0.7, 0.3]
    )
    
    # S&P 500 price
    fig.add_trace(
        go.Scatter(
            x=df_sorted['date'],
            y=df_sorted['close_price'],
            mode='lines',
            name='S&P 500',
            line=dict(color=PRIMARY_COLOR, width=2)
        ),
        row=1, col=1
    )
    
    # Daily returns
    colors = ['red' if x < 0 else 'green' for x in df_sorted['daily_return']]
    fig.add_trace(
        go.Bar(
            x=df_sorted['date'],
            y=df_sorted['daily_return'],
            name='Daily Returns',
            marker_color=colors,
            opacity=0.7
        ),
        row=2, col=1
    )
    
    fig.update_layout(
        height=600,
        template=CHART_THEME,
        title_text="S&P 500 Performance",
        showlegend=True
    )
    
    fig.update_yaxes(title_text="Index Value", row=1, col=1)
    fig.update_yaxes(title_text="Returns (%)", row=2, col=1)
    fig.update_xaxes(title_text="Date", row=2, col=1)
    
    return fig

def create_vix_chart(df: pd.DataFrame):
    """Create VIX volatility chart."""
    if df.empty:
        return None
    
    fig = px.line(
        df, 
        x='date', 
        y='vix',
        title='VIX Volatility Index',
        template=CHART_THEME
    )
    
    # Add volatility zones
    fig.add_hline(y=20, line_dash="dash", line_color="orange", 
                  annotation_text="High Volatility (20+)")
    fig.add_hline(y=30, line_dash="dash", line_color="red",
                  annotation_text="Very High Volatility (30+)")
    
    fig.update_traces(line_color=SECONDARY_COLOR, line_width=2)
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="VIX Level",
        hovermode='x unified'
    )
    
    return fig

def create_treasury_yield_curve(df: pd.DataFrame):
    """Create Treasury yield curve chart."""
    if df.empty:
        return None
    
    # Get latest date data for current yield curve
    latest_date = df['date'].max()
    latest_curve = df[df['date'] == latest_date].copy()
    
    # Define maturity order for proper curve display
    maturity_order = ['1M', '3M', '6M', '1Y', '2Y', '5Y', '7Y', '10Y', '20Y', '30Y']
    
    # Filter and sort by maturity order
    latest_curve = latest_curve[latest_curve['maturity'].isin(maturity_order)]
    latest_curve['maturity_sort'] = latest_curve['maturity'].map({m: i for i, m in enumerate(maturity_order)})
    latest_curve = latest_curve.sort_values('maturity_sort')
    
    if latest_curve.empty:
        return None
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Scatter(
            x=latest_curve['maturity'],
            y=latest_curve['yield_rate'],
            mode='lines+markers',
            name=f'Yield Curve ({latest_date.strftime("%Y-%m-%d")})',
            line=dict(color=PRIMARY_COLOR, width=3),
            marker=dict(size=8)
        )
    )
    
    fig.update_layout(
        title="Current Treasury Yield Curve",
        xaxis_title="Maturity",
        yaxis_title="Yield Rate (%)",
        template=CHART_THEME,
        hovermode='x unified'
    )
    
    return fig

def create_treasury_historical_chart(df: pd.DataFrame, selected_maturities=['2Y', '10Y', '30Y']):
    """Create historical Treasury yields chart for selected maturities."""
    if df.empty:
        return None
    
    # Filter for selected maturities
    filtered_df = df[df['maturity'].isin(selected_maturities)]
    
    fig = px.line(
        filtered_df,
        x='date',
        y='yield_rate',
        color='maturity',
        title=f'Historical Treasury Yields ({", ".join(selected_maturities)})',
        template=CHART_THEME
    )
    
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Yield Rate (%)",
        hovermode='x unified'
    )
    
    return fig

def create_pe_ratios_chart(df: pd.DataFrame):
    """Create P/E ratios chart."""
    if df.empty:
        return None
    
    fig = go.Figure()
    
    # Add S&P 500 P/E ratio if available
    if 'sp500_pe' in df.columns and df['sp500_pe'].notna().any():
        fig.add_trace(go.Scatter(
            x=df['date'],
            y=df['sp500_pe'],
            mode='lines+markers',
            name='S&P 500 P/E',
            line=dict(color=PRIMARY_COLOR, width=2),
            marker=dict(size=4)
        ))
    
    # Add Shiller P/E ratio if available
    if 'shiller_pe' in df.columns and df['shiller_pe'].notna().any():
        fig.add_trace(go.Scatter(
            x=df['date'],
            y=df['shiller_pe'],
            mode='lines+markers',
            name='Shiller P/E (CAPE)',
            line=dict(color=SECONDARY_COLOR, width=2),
            marker=dict(size=4)
        ))
    
    fig.update_layout(
        title='Price-to-Earnings Ratios',
        xaxis_title='Date',
        yaxis_title='P/E Ratio',
        template=CHART_THEME,
        hovermode='x unified',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    return fig

def create_market_summary_metrics(metrics: dict):
    """Create summary metrics display for market data."""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if 'sp500' in metrics:
            sp500_data = metrics['sp500']
            st.metric(
                "S&P 500",
                f"{sp500_data['value']:,.0f}",
                help=f"As of {sp500_data['date']}"
            )
        else:
            st.metric("S&P 500", "No data")
    
    with col2:
        if 'vix' in metrics:
            vix_data = metrics['vix']
            st.metric(
                "VIX",
                f"{vix_data['value']:.1f}",
                help=f"As of {vix_data['date']}"
            )
        else:
            st.metric("VIX", "No data")
    
    with col3:
        if 'sp500_pe' in metrics:
            pe_data = metrics['sp500_pe']
            st.metric(
                "S&P 500 P/E",
                f"{pe_data['value']:.1f}",
                help=f"As of {pe_data['date']}"
            )
        else:
            st.metric("S&P 500 P/E", "No data")
            
    with col4:
        if 'shiller_pe' in metrics:
            shiller_data = metrics['shiller_pe']
            st.metric(
                "Shiller P/E",
                f"{shiller_data['value']:.1f}",
                help=f"As of {shiller_data['date']}"
            )
        else:
            st.metric("Shiller P/E", "No data")