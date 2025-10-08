"""
Gilt-Swap Spreads Analysis Charts

Implements gilt-swap spread analysis from the Gilt Market Analysis Guide:
- UK Gilt vs GBP Interest Rate Swap spreads for arbitrage identification
- Cross-maturity spread analysis
- Historical spread percentiles and opportunity levels
"""

import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import streamlit as st
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from config import CHART_THEME, PRIMARY_COLOR, SECONDARY_COLOR

def create_gilt_swap_spreads_chart(gilt_yields_df: pd.DataFrame, swap_rates_df: pd.DataFrame, 
                                  start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> Optional[go.Figure]:
    """
    Create gilt-swap spreads analysis chart showing arbitrage opportunities.
    
    Based on Gilt Market Analysis Guide:
    - Gilt-swap spread widening indicates potential gilt underperformance
    - Spread compression suggests gilt outperformance opportunity
    - Key maturities: 2Y, 5Y, 10Y, 30Y
    """
    if gilt_yields_df.empty or swap_rates_df.empty:
        return None
    
    # Apply date filtering if provided (consistent with other data loaders)
    from data_loader import filter_data_by_date_range, calculate_aggregation_level
    
    if start_date and end_date:
        gilt_yields_df = filter_data_by_date_range(gilt_yields_df, start_date, end_date)
        swap_rates_df = filter_data_by_date_range(swap_rates_df, start_date, end_date)
        
        # Determine appropriate date tolerance based on aggregation level
        aggregation_level = calculate_aggregation_level(start_date, end_date)
        if aggregation_level == 'daily':
            date_tolerance = pd.Timedelta(days=1)
        elif aggregation_level == 'weekly':
            date_tolerance = pd.Timedelta(days=7)
        else:  # monthly
            date_tolerance = pd.Timedelta(days=31)
    else:
        date_tolerance = pd.Timedelta(days=31)  # Default for monthly data
    
    # Ensure timezone consistency
    if not gilt_yields_df.empty and gilt_yields_df['date'].dt.tz is not None:
        gilt_yields_df = gilt_yields_df.copy()
        gilt_yields_df['date'] = gilt_yields_df['date'].dt.tz_localize(None)
    
    if not swap_rates_df.empty and swap_rates_df['date'].dt.tz is not None:
        swap_rates_df = swap_rates_df.copy()
        swap_rates_df['date'] = swap_rates_df['date'].dt.tz_localize(None)
    
    # Key maturities to analyze
    key_maturities = [2.0, 5.0, 10.0, 30.0]
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            '2Y Gilt-Swap Spread', '5Y Gilt-Swap Spread',
            '10Y Gilt-Swap Spread', '30Y Gilt-Swap Spread'
        ),
        vertical_spacing=0.12,
        horizontal_spacing=0.1
    )
    
    positions = [(1, 1), (1, 2), (2, 1), (2, 2)]
    
    for i, maturity in enumerate(key_maturities):
        row, col = positions[i]
        
        # Filter gilt data (nominal yields only)
        gilt_data = gilt_yields_df[
            (gilt_yields_df['maturity_years'] == maturity) & 
            (gilt_yields_df['yield_type'] == 'nominal')
        ].copy()
        
        # Filter swap data
        swap_data = swap_rates_df[
            swap_rates_df['maturity_years'] == maturity
        ].copy()
        
        if not gilt_data.empty and not swap_data.empty:
            # Merge on date with tolerance for aggregated data
            gilt_sorted = gilt_data[['date', 'yield_rate']].rename(columns={'yield_rate': 'gilt_yield'}).sort_values('date')
            swap_sorted = swap_data[['date', 'swap_rate']].rename(columns={'swap_rate': 'swap_rate'}).sort_values('date')
            
            # Use merge_asof for date tolerance (handles aggregated data)
            merged = pd.merge_asof(
                gilt_sorted, swap_sorted,
                on='date',
                tolerance=date_tolerance,  # Dynamic tolerance based on aggregation level
                direction='nearest'
            ).dropna()
            
            if not merged.empty:
                # Convert gilt yield from decimal to percentage to match swap rates
                merged['gilt_yield_pct'] = merged['gilt_yield'] * 100
                # Calculate spread in basis points (gilt yield - swap rate)
                merged['gilt_swap_spread_bp'] = (merged['gilt_yield_pct'] - merged['swap_rate']) * 100
                
                # Add spread line
                fig.add_trace(
                    go.Scatter(
                        x=merged['date'],
                        y=merged['gilt_swap_spread_bp'],
                        mode='lines',
                        name=f'{int(maturity)}Y Spread',
                        line=dict(color=PRIMARY_COLOR, width=2),
                        hovertemplate=f'<b>{int(maturity)}Y Gilt-Swap Spread</b><br>' +
                                    'Date: %{x}<br>' +
                                    'Spread: %{y:.1f} bp<br>' +
                                    '<extra></extra>',
                        showlegend=(i == 0)
                    ),
                    row=row, col=col
                )
                
                # Add historical percentiles for context
                if len(merged) > 20:  # Need sufficient history
                    spread_25th = np.percentile(merged['gilt_swap_spread_bp'], 25)
                    spread_75th = np.percentile(merged['gilt_swap_spread_bp'], 75)
                    spread_median = np.percentile(merged['gilt_swap_spread_bp'], 50)
                    
                    # Add percentile lines
                    fig.add_hline(y=spread_75th, line_dash="dash", line_color="red", 
                                opacity=0.7, annotation_text="75th percentile",
                                annotation_position="bottom right", row=row, col=col)
                    fig.add_hline(y=spread_25th, line_dash="dash", line_color="green",
                                opacity=0.7, annotation_text="25th percentile", 
                                annotation_position="top right", row=row, col=col)
                    fig.add_hline(y=spread_median, line_dash="dot", line_color="gray",
                                opacity=0.5, row=row, col=col)
        
        # Add zero line for reference
        fig.add_hline(y=0, line_color="black", line_width=1, opacity=0.3, row=row, col=col)
    
    fig.update_layout(
        title='Gilt-Swap Spreads Analysis - Arbitrage Opportunities',
        template=CHART_THEME,
        height=600,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    # Update y-axis labels
    for i in range(1, 3):
        for j in range(1, 3):
            fig.update_yaxes(title_text="Spread (bp)", row=i, col=j)
    
    return fig

def create_gilt_swap_opportunities_table(gilt_yields_df: pd.DataFrame, swap_rates_df: pd.DataFrame) -> Optional[pd.DataFrame]:
    """Create table showing current gilt-swap arbitrage opportunities."""
    if gilt_yields_df.empty or swap_rates_df.empty:
        return None
    
    # Ensure timezone consistency
    if gilt_yields_df['date'].dt.tz is not None:
        gilt_yields_df = gilt_yields_df.copy()
        gilt_yields_df['date'] = gilt_yields_df['date'].dt.tz_localize(None)
    
    if swap_rates_df['date'].dt.tz is not None:
        swap_rates_df = swap_rates_df.copy()
        swap_rates_df['date'] = swap_rates_df['date'].dt.tz_localize(None)
    
    opportunities = []
    key_maturities = [2.0, 5.0, 10.0, 30.0]
    
    # Find latest date with tolerance
    all_dates = list(gilt_yields_df['date']) + list(swap_rates_df['date'])
    latest_date = max(all_dates) if all_dates else datetime.now().date()
    
    for maturity in key_maturities:
        # Get latest gilt yield
        gilt_data = gilt_yields_df[
            (gilt_yields_df['maturity_years'] == maturity) & 
            (gilt_yields_df['yield_type'] == 'nominal')
        ].copy()
        
        # Get latest swap rate
        swap_data = swap_rates_df[
            swap_rates_df['maturity_years'] == maturity
        ].copy()
        
        if not gilt_data.empty and not swap_data.empty:
            # Find closest dates within tolerance
            gilt_data['date_diff'] = abs((gilt_data['date'] - pd.Timestamp(latest_date)).dt.days)
            swap_data['date_diff'] = abs((swap_data['date'] - pd.Timestamp(latest_date)).dt.days)
            
            gilt_close = gilt_data[gilt_data['date_diff'] <= 31]  # 31 day tolerance
            swap_close = swap_data[swap_data['date_diff'] <= 31]
            
            if not gilt_close.empty and not swap_close.empty:
                # Get closest values
                latest_gilt = gilt_close.loc[gilt_close['date_diff'].idxmin()]
                latest_swap = swap_close.loc[swap_close['date_diff'].idxmin()]
                
                # Calculate spread
                gilt_yield_pct = latest_gilt['yield_rate'] * 100  # Convert to percentage
                swap_rate = latest_swap['swap_rate']
                spread_bp = (gilt_yield_pct - swap_rate) * 100  # Convert to basis points
                
                # Determine opportunity signal
                signal = get_gilt_swap_signal(spread_bp, maturity)
                
                opportunities.append({
                    'Maturity': f'{int(maturity)}Y',
                    'Gilt_Yield': f'{gilt_yield_pct:.2f}%',
                    'Swap_Rate': f'{swap_rate:.2f}%',
                    'Spread_bp': round(spread_bp, 1),
                    'Signal': signal,
                    'Trade_Direction': get_gilt_swap_direction(spread_bp),
                    'Date': latest_date
                })
    
    return pd.DataFrame(opportunities)

def get_gilt_swap_signal(spread_bp: float, maturity: float) -> str:
    """Determine trading signal based on gilt-swap spread levels."""
    abs_spread = abs(spread_bp)
    
    # Thresholds based on maturity and historical norms
    if maturity <= 2:
        # Short-term: more volatile, higher thresholds
        if abs_spread > 75:
            return "🔴 EXTREME"
        elif abs_spread > 40:
            return "🟡 OPPORTUNITY"
        else:
            return "🟢 NORMAL"
    elif maturity <= 10:
        # Medium-term: benchmark maturity
        if abs_spread > 60:
            return "🔴 EXTREME"
        elif abs_spread > 30:
            return "🟡 OPPORTUNITY"
        else:
            return "🟢 NORMAL"
    else:
        # Long-term: pension/LDI sensitive
        if abs_spread > 80:
            return "🔴 EXTREME"
        elif abs_spread > 45:
            return "🟡 OPPORTUNITY"
        else:
            return "🟢 NORMAL"

def get_gilt_swap_direction(spread_bp: float) -> str:
    """Determine recommended trade direction."""
    if spread_bp > 20:
        return "Long Swaps, Short Gilts"
    elif spread_bp < -20:
        return "Long Gilts, Short Swaps"
    else:
        return "Neutral - Monitor"

def create_gilt_swap_historical_analysis(gilt_yields_df: pd.DataFrame, swap_rates_df: pd.DataFrame) -> Optional[go.Figure]:
    """Create historical analysis showing spread percentiles over time."""
    if gilt_yields_df.empty or swap_rates_df.empty:
        return None
    
    # Focus on 10Y as benchmark maturity
    maturity = 10.0
    
    # Ensure timezone consistency
    if gilt_yields_df['date'].dt.tz is not None:
        gilt_yields_df = gilt_yields_df.copy()
        gilt_yields_df['date'] = gilt_yields_df['date'].dt.tz_localize(None)
    
    if swap_rates_df['date'].dt.tz is not None:
        swap_rates_df = swap_rates_df.copy()
        swap_rates_df['date'] = swap_rates_df['date'].dt.tz_localize(None)
    
    # Filter for 10Y data
    gilt_data = gilt_yields_df[
        (gilt_yields_df['maturity_years'] == maturity) & 
        (gilt_yields_df['yield_type'] == 'nominal')
    ].copy()
    
    swap_data = swap_rates_df[
        swap_rates_df['maturity_years'] == maturity
    ].copy()
    
    if gilt_data.empty or swap_data.empty:
        return None
    
    # Merge data
    gilt_sorted = gilt_data[['date', 'yield_rate']].rename(columns={'yield_rate': 'gilt_yield'}).sort_values('date')
    swap_sorted = swap_data[['date', 'swap_rate']].sort_values('date')
    
    merged = pd.merge_asof(
        gilt_sorted, swap_sorted,
        on='date',
        tolerance=pd.Timedelta(days=31),
        direction='nearest'
    ).dropna()
    
    if merged.empty or len(merged) < 50:
        return None
    
    # Calculate spreads
    merged['gilt_yield_pct'] = merged['gilt_yield'] * 100
    merged['spread_bp'] = (merged['gilt_yield_pct'] - merged['swap_rate']) * 100
    
    # Calculate rolling percentiles (252 trading days = ~1 year)
    window = min(252, len(merged) // 4)
    merged['spread_25th'] = merged['spread_bp'].rolling(window=window, min_periods=20).quantile(0.25)
    merged['spread_75th'] = merged['spread_bp'].rolling(window=window, min_periods=20).quantile(0.75)
    merged['spread_median'] = merged['spread_bp'].rolling(window=window, min_periods=20).median()
    
    fig = go.Figure()
    
    # Add spread line
    fig.add_trace(go.Scatter(
        x=merged['date'],
        y=merged['spread_bp'],
        mode='lines',
        name='10Y Gilt-Swap Spread',
        line=dict(color=PRIMARY_COLOR, width=2),
        hovertemplate='<b>10Y Gilt-Swap Spread</b><br>Date: %{x}<br>Spread: %{y:.1f} bp<extra></extra>'
    ))
    
    # Add percentile bands
    fig.add_trace(go.Scatter(
        x=merged['date'],
        y=merged['spread_75th'],
        mode='lines',
        name='75th Percentile',
        line=dict(color='red', width=1, dash='dash'),
        showlegend=False
    ))
    
    fig.add_trace(go.Scatter(
        x=merged['date'],
        y=merged['spread_25th'],
        mode='lines',
        name='25th Percentile',
        line=dict(color='green', width=1, dash='dash'),
        fill='tonexty',
        fillcolor='rgba(0,100,80,0.1)',
        showlegend=False
    ))
    
    fig.add_trace(go.Scatter(
        x=merged['date'],
        y=merged['spread_median'],
        mode='lines',
        name='Median',
        line=dict(color='gray', width=1, dash='dot'),
        showlegend=False
    ))
    
    # Add zero line
    fig.add_hline(y=0, line_color="black", line_width=1, opacity=0.5)
    
    fig.update_layout(
        title='10Y Gilt-Swap Spread Historical Analysis with Percentile Bands',
        xaxis_title='Date',
        yaxis_title='Spread (basis points)',
        template=CHART_THEME,
        height=500,
        hovermode='x unified'
    )
    
    return fig