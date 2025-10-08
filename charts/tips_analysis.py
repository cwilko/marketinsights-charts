"""
TIPS (Treasury Inflation-Protected Securities) analysis chart components.
Comprehensive real yield, breakeven inflation, and forward rate analysis.
"""
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import streamlit as st
from datetime import datetime, timedelta
from typing import Optional, List
from config import CHART_THEME, PRIMARY_COLOR, SECONDARY_COLOR

def create_real_yield_curve(tips_df: pd.DataFrame, date: Optional[datetime] = None):
    """
    Create a real yield curve from TIPS data.
    
    Args:
        tips_df: TIPS yields DataFrame
        date: Specific date for curve (uses latest if None)
    """
    if tips_df.empty:
        return None
    
    # Filter for specific date or use latest
    if date:
        curve_data = tips_df[tips_df['date'] == date]
    else:
        latest_date = tips_df['date'].max()
        curve_data = tips_df[tips_df['date'] == latest_date]
    
    if curve_data.empty:
        return None
    
    # Sort by maturity
    curve_data = curve_data.sort_values('maturity_years')
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=curve_data['maturity_years'],
        y=curve_data['yield_rate'],
        mode='lines+markers',
        name='Real Yield Curve (TIPS)',
        line=dict(color=PRIMARY_COLOR, width=3),
        marker=dict(size=8, color=PRIMARY_COLOR),
        hovertemplate='<b>%{x}-Year TIPS</b><br>Real Yield: %{y:.2f}%<extra></extra>'
    ))
    
    date_str = curve_data['date'].iloc[0].strftime('%B %d, %Y')
    
    fig.update_layout(
        title=f'US Real Yield Curve (TIPS) - {date_str}',
        xaxis_title='Maturity (Years)',
        yaxis_title='Real Yield (%)',
        template=CHART_THEME,
        showlegend=False,
        height=400,
        xaxis=dict(
            tickmode='array',
            tickvals=curve_data['maturity_years'].tolist(),
            ticktext=[f'{int(y)}Y' for y in curve_data['maturity_years']],
        ),
        yaxis=dict(
            tickformat='.2f',
            ticksuffix='%'
        )
    )
    
    return fig

def create_breakeven_inflation_chart(breakeven_df: pd.DataFrame, maturities: Optional[List[str]] = None):
    """
    Create breakeven inflation chart showing market inflation expectations.
    
    Args:
        breakeven_df: Breakeven inflation DataFrame
        maturities: List of maturities to display
    """
    if breakeven_df.empty:
        return None
    
    if maturities:
        breakeven_df = breakeven_df[breakeven_df['maturity'].isin(maturities)]
    
    fig = go.Figure()
    
    # Color mapping for different maturities
    colors = {
        '5Y': '#1f77b4',
        '7Y': '#ff7f0e', 
        '10Y': '#2ca02c',
        '20Y': '#d62728',
        '30Y': '#9467bd'
    }
    
    for maturity in breakeven_df['maturity'].unique():
        maturity_data = breakeven_df[breakeven_df['maturity'] == maturity].sort_values('date')
        
        fig.add_trace(go.Scatter(
            x=maturity_data['date'],
            y=maturity_data['breakeven_inflation'],
            mode='lines',
            name=f'{maturity} Breakeven',
            line=dict(color=colors.get(maturity, PRIMARY_COLOR), width=2),
            hovertemplate=f'<b>{maturity} Breakeven Inflation</b><br>Date: %{{x}}<br>Rate: %{{y:.2f}}%<extra></extra>'
        ))
    
    fig.update_layout(
        title='Breakeven Inflation Rates (Market Inflation Expectations)',
        xaxis_title='Date',
        yaxis_title='Breakeven Inflation (%)',
        template=CHART_THEME,
        height=500,
        yaxis=dict(
            tickformat='.2f',
            ticksuffix='%'
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    return fig

def create_treasury_yield_spreads_chart(spreads_df: pd.DataFrame):
    """
    Create Treasury yield spreads chart (10Y-2Y, 10Y-3M).
    
    Args:
        spreads_df: Treasury yield spreads DataFrame
    """
    if spreads_df.empty:
        return None
    
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=['10-Year minus 2-Year Treasury Spread', '10-Year minus 3-Month Treasury Spread'],
        vertical_spacing=0.12
    )
    
    # 10Y-2Y spread
    fig.add_trace(
        go.Scatter(
            x=spreads_df['date'],
            y=spreads_df['spread_10y2y'],
            mode='lines',
            name='10Y-2Y Spread',
            line=dict(color=PRIMARY_COLOR, width=2),
            hovertemplate='<b>10Y-2Y Spread</b><br>Date: %{x}<br>Spread: %{y:.2f}%<extra></extra>'
        ),
        row=1, col=1
    )
    
    # Add zero line for 10Y-2Y
    fig.add_hline(y=0, line_dash="dash", line_color="red", row=1, col=1,
                  annotation_text="Inversion Level", annotation_position="bottom right")
    
    # 10Y-3M spread  
    fig.add_trace(
        go.Scatter(
            x=spreads_df['date'],
            y=spreads_df['spread_10y3m'],
            mode='lines',
            name='10Y-3M Spread',
            line=dict(color=SECONDARY_COLOR, width=2),
            hovertemplate='<b>10Y-3M Spread</b><br>Date: %{x}<br>Spread: %{y:.2f}%<extra></extra>'
        ),
        row=2, col=1
    )
    
    # Add zero line for 10Y-3M
    fig.add_hline(y=0, line_dash="dash", line_color="red", row=2, col=1,
                  annotation_text="Inversion Level", annotation_position="bottom right")
    
    fig.update_layout(
        title='Treasury Yield Curve Spreads (Recession Indicators)',
        template=CHART_THEME,
        height=600,
        showlegend=False
    )
    
    fig.update_yaxes(title_text="Spread (%)", tickformat='.2f', ticksuffix='%')
    fig.update_xaxes(title_text="Date", row=2, col=1)
    
    return fig

def create_forward_inflation_chart(forward_df: pd.DataFrame):
    """
    Create forward inflation expectations chart (T5YIFR).
    
    Args:
        forward_df: Forward inflation DataFrame
    """
    if forward_df.empty:
        return None
    
    fig = go.Figure()
    
    for series_id in forward_df['series_id'].unique():
        series_data = forward_df[forward_df['series_id'] == series_id].sort_values('date')
        
        # Get label and description
        if series_id == 'T5YIFR':
            name = '5-Year, 5-Year Forward Inflation'
            description = 'Market expectation of inflation 5 years from now, over a 5-year period'
        else:
            name = f'Forward Inflation ({series_id})'
            description = f'Forward inflation expectation from {series_id}'
        
        fig.add_trace(go.Scatter(
            x=series_data['date'],
            y=series_data['expectation_rate'],
            mode='lines',
            name=name,
            line=dict(color=PRIMARY_COLOR, width=2),
            hovertemplate=f'<b>{name}</b><br>Date: %{{x}}<br>Rate: %{{y:.2f}}%<extra></extra>'
        ))
    
    # Add Fed's 2% target line
    fig.add_hline(y=2.0, line_dash="dash", line_color="green", 
                  annotation_text="Fed 2% Target", annotation_position="top right")
    
    fig.update_layout(
        title='Long-Term Forward Inflation Expectations',
        xaxis_title='Date',
        yaxis_title='Expected Inflation Rate (%)',
        template=CHART_THEME,
        height=400,
        yaxis=dict(
            tickformat='.2f',
            ticksuffix='%'
        ),
        annotations=[
            dict(
                text="Shows market expectations of inflation far in the future<br>Key indicator of inflation expectations anchoring",
                xref="paper", yref="paper",
                x=0.02, y=0.98, xanchor="left", yanchor="top",
                showarrow=False,
                font=dict(size=10, color="gray"),
                bgcolor="rgba(255,255,255,0.8)",
                bordercolor="gray",
                borderwidth=1
            )
        ]
    )
    
    return fig

def create_nominal_vs_real_yields_comparison(nominal_df: pd.DataFrame, tips_df: pd.DataFrame, maturity: str = '10Y'):
    """
    Create comparison chart of nominal vs real yields for a specific maturity.
    
    Args:
        nominal_df: Nominal Treasury yields DataFrame
        tips_df: TIPS yields DataFrame  
        maturity: Maturity to compare (e.g., '10Y')
    """
    if nominal_df.empty or tips_df.empty:
        return None
    
    # Extract maturity years
    maturity_years = float(maturity.replace('Y', ''))
    
    # Filter nominal yields (convert from FRED series format)
    nominal_filtered = nominal_df[
        (nominal_df['maturity'] == maturity) | 
        (nominal_df.get('maturity_years') == maturity_years)
    ].sort_values('date')
    
    # Filter TIPS yields
    tips_filtered = tips_df[tips_df['maturity_years'] == maturity_years].sort_values('date')
    
    if nominal_filtered.empty or tips_filtered.empty:
        return None
    
    fig = go.Figure()
    
    # Nominal yield
    fig.add_trace(go.Scatter(
        x=nominal_filtered['date'],
        y=nominal_filtered['yield_rate'],
        mode='lines',
        name=f'{maturity} Nominal Treasury',
        line=dict(color='#1f77b4', width=2),
        hovertemplate=f'<b>{maturity} Nominal</b><br>Date: %{{x}}<br>Yield: %{{y:.2f}}%<extra></extra>'
    ))
    
    # Real yield (TIPS)
    fig.add_trace(go.Scatter(
        x=tips_filtered['date'],
        y=tips_filtered['yield_rate'],
        mode='lines',
        name=f'{maturity} Real (TIPS)',
        line=dict(color='#ff7f0e', width=2),
        hovertemplate=f'<b>{maturity} Real (TIPS)</b><br>Date: %{{x}}<br>Yield: %{{y:.2f}}%<extra></extra>'
    ))
    
    fig.update_layout(
        title=f'{maturity} Treasury: Nominal vs Real Yields',
        xaxis_title='Date',
        yaxis_title='Yield (%)',
        template=CHART_THEME,
        height=400,
        yaxis=dict(
            tickformat='.2f',
            ticksuffix='%'
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    return fig

def create_tips_summary_metrics(tips_df: pd.DataFrame, breakeven_df: pd.DataFrame, forward_df: pd.DataFrame, spreads_df: pd.DataFrame):
    """
    Create summary metrics display for TIPS analysis.
    
    Args:
        tips_df: TIPS yields DataFrame
        breakeven_df: Breakeven inflation DataFrame
        forward_df: Forward inflation DataFrame
        spreads_df: Treasury yield spreads DataFrame
    """
    metrics = {}
    
    # Latest TIPS yields
    if not tips_df.empty:
        latest_tips = tips_df[tips_df['date'] == tips_df['date'].max()]
        for _, row in latest_tips.iterrows():
            metrics[f"TIPS {row['maturity']}"] = f"{row['yield_rate']:.2f}%"
    
    # Latest breakeven inflation
    if not breakeven_df.empty:
        latest_breakeven = breakeven_df[breakeven_df['date'] == breakeven_df['date'].max()]
        be_10y = latest_breakeven[latest_breakeven['maturity'] == '10Y']
        if not be_10y.empty:
            metrics["10Y Breakeven"] = f"{be_10y['breakeven_inflation'].iloc[0]:.2f}%"
    
    # Forward inflation expectation
    if not forward_df.empty:
        latest_forward = forward_df[forward_df['date'] == forward_df['date'].max()]
        t5yifr = latest_forward[latest_forward['series_id'] == 'T5YIFR']
        if not t5yifr.empty:
            metrics["5Y5Y Forward"] = f"{t5yifr['expectation_rate'].iloc[0]:.2f}%"
    
    # Yield curve spreads
    if not spreads_df.empty:
        latest_spreads = spreads_df[spreads_df['date'] == spreads_df['date'].max()]
        if not latest_spreads.empty:
            row = latest_spreads.iloc[0]
            metrics["10Y-2Y Spread"] = f"{row['spread_10y2y']:.2f}%"
            metrics["10Y-3M Spread"] = f"{row['spread_10y3m']:.2f}%"
    
    return metrics