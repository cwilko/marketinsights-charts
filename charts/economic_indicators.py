"""
Economic indicators chart components.
"""
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import streamlit as st
from config import CHART_THEME, PRIMARY_COLOR, SECONDARY_COLOR

def create_fed_funds_chart(daily_df: pd.DataFrame, monthly_df: pd.DataFrame):
    """Create Federal Funds Rate chart with daily and monthly data."""
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=('Daily Federal Funds Rate', 'Monthly Federal Funds Rate'),
        vertical_spacing=0.15,
        row_heights=[0.5, 0.5]  # Equal height for both subplots
    )
    
    if not daily_df.empty:
        fig.add_trace(
            go.Scatter(
                x=daily_df['date'],
                y=daily_df['rate'],
                mode='lines',
                name='Daily Rate',
                line=dict(color=PRIMARY_COLOR, width=2),
            ),
            row=1, col=1
        )
    else:
        # Add empty trace to ensure subplot exists
        fig.add_trace(
            go.Scatter(x=[], y=[], mode='lines', name='Daily Rate (No Data)'),
            row=1, col=1
        )
    
    if not monthly_df.empty:
        fig.add_trace(
            go.Scatter(
                x=monthly_df['date'],
                y=monthly_df['rate'],
                mode='lines+markers',
                name='Monthly Rate',
                line=dict(color=SECONDARY_COLOR, width=2),
                marker=dict(size=6)
            ),
            row=2, col=1
        )
    else:
        # Add empty trace to ensure subplot exists
        fig.add_trace(
            go.Scatter(x=[], y=[], mode='lines', name='Monthly Rate (No Data)'),
            row=2, col=1
        )
    
    fig.update_layout(
        height=800,  # Increased height for better visibility
        template=CHART_THEME,
        title_text="Federal Funds Rate Trends",
        showlegend=True,
        margin=dict(l=50, r=50, t=80, b=50)  # Better margins
    )
    
    fig.update_yaxes(title_text="Rate (%)", row=1, col=1)
    fig.update_yaxes(title_text="Rate (%)", row=2, col=1)
    fig.update_xaxes(title_text="Date", row=1, col=1)
    fig.update_xaxes(title_text="Date", row=2, col=1)
    
    return fig

def create_fed_funds_daily_chart(df: pd.DataFrame):
    """Create daily Federal Funds Rate chart only."""
    if df.empty:
        return None
    
    fig = px.line(
        df, 
        x='date', 
        y='rate',
        title='Daily Federal Funds Rate',
        template=CHART_THEME
    )
    
    fig.update_traces(line_color=PRIMARY_COLOR, line_width=2)
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Rate (%)",
        hovermode='x unified'
    )
    
    return fig

def create_fed_funds_monthly_chart(df: pd.DataFrame):
    """Create monthly Federal Funds Rate chart only."""
    if df.empty:
        return None
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Scatter(
            x=df['date'],
            y=df['rate'],
            mode='lines+markers',
            name='Monthly Rate',
            line=dict(color=SECONDARY_COLOR, width=2),
            marker=dict(size=6)
        )
    )
    
    fig.update_layout(
        title='Monthly Federal Funds Rate',
        xaxis_title="Date",
        yaxis_title="Rate (%)",
        template=CHART_THEME,
        hovermode='x unified'
    )
    
    return fig

def create_unemployment_chart(df: pd.DataFrame):
    """Create unemployment rate chart."""
    if df.empty:
        return None
    
    fig = px.line(
        df, 
        x='date', 
        y='rate',
        title='Unemployment Rate Over Time',
        template=CHART_THEME
    )
    
    fig.update_traces(
        line_color=PRIMARY_COLOR, 
        line_width=2,
        mode='lines+markers',
        marker=dict(size=4)
    )
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Unemployment Rate (%)",
        hovermode='x unified'
    )
    
    return fig

def create_cpi_chart(df: pd.DataFrame):
    """Create CPI and inflation chart."""
    if df.empty:
        return None
    
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=('Consumer Price Index', 'Year-over-Year Change (%)'),
        vertical_spacing=0.1
    )
    
    # CPI value
    fig.add_trace(
        go.Scatter(
            x=df['date'],
            y=df['cpi'],
            mode='lines+markers',
            name='CPI',
            line=dict(color=PRIMARY_COLOR),
            marker=dict(size=4)
        ),
        row=1, col=1
    )
    
    # Year-over-year change
    if 'year_over_year_change' in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df['date'],
                y=df['year_over_year_change'],
                mode='lines+markers',
                name='YoY Change (%)',
                line=dict(color=SECONDARY_COLOR),
                marker=dict(size=4)
            ),
            row=2, col=1
        )
    
    fig.update_layout(
        height=600,
        template=CHART_THEME,
        title_text="Consumer Price Index",
        showlegend=True
    )
    
    fig.update_yaxes(title_text="CPI Value", row=1, col=1)
    fig.update_yaxes(title_text="YoY Change (%)", row=2, col=1)
    fig.update_xaxes(title_text="Date", row=2, col=1)
    
    return fig

def create_gdp_chart(df: pd.DataFrame):
    """Create GDP growth chart."""
    if df.empty:
        return None
    
    fig = px.line(
        df, 
        x='date', 
        y='gdp_billions',
        title='Gross Domestic Product (GDP)',
        template=CHART_THEME
    )
    
    fig.update_traces(
        line_color=PRIMARY_COLOR, 
        line_width=2,
        mode='lines+markers',
        marker=dict(size=4)
    )
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="GDP (Billions USD)",
        hovermode='x unified'
    )
    
    return fig

def create_economic_summary_metrics(metrics: dict):
    """Create summary metrics display for economic indicators."""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if 'fed_funds_rate' in metrics:
            fed_data = metrics['fed_funds_rate']
            st.metric(
                "Federal Funds Rate",
                f"{fed_data['value']:.2f}%",
                help=f"As of {fed_data['date']}"
            )
        else:
            st.metric("Federal Funds Rate", "No data")
    
    with col2:
        if 'unemployment_rate' in metrics:
            unemployment_data = metrics['unemployment_rate']
            st.metric(
                "Unemployment Rate",
                f"{unemployment_data['value']:.1f}%",
                help=f"As of {unemployment_data['date']}"
            )
        else:
            st.metric("Unemployment Rate", "No data")
    
    with col3:
        if 'gdp' in metrics:
            gdp_data = metrics['gdp']
            st.metric(
                "GDP (Latest Quarter)",
                f"${gdp_data['value']:,.1f}B",
                help=f"As of {gdp_data['date']}"
            )
        else:
            st.metric("GDP (Latest Quarter)", "No data")
            
    with col4:
        if 'inflation_yoy' in metrics:
            inflation_data = metrics['inflation_yoy']
            st.metric(
                "Inflation (YoY)",
                f"{inflation_data['value']:.1f}%",
                help=f"As of {inflation_data['date']}"
            )
        else:
            st.metric("Inflation (YoY)", "No data", help="Consumer Price Index year-over-year change")