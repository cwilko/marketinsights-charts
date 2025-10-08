"""
Market Stress Dashboard for Crisis Detection

Implements market stress analysis from the Gilt Market Analysis Guide:
- Cross-market volatility indicators
- Yield spread stress signals
- ETF premium/discount stress levels
- Flight-to-quality indicators
"""

import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import streamlit as st
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from config import CHART_THEME, PRIMARY_COLOR, SECONDARY_COLOR

def calculate_yield_volatility(yield_data: pd.DataFrame, window_days: int = 30) -> pd.DataFrame:
    """Calculate rolling volatility of yield changes."""
    if yield_data.empty or 'date' not in yield_data.columns:
        return pd.DataFrame()
    
    volatility_data = []
    
    for maturity in yield_data['maturity_years'].unique():
        maturity_data = yield_data[
            yield_data['maturity_years'] == maturity
        ].sort_values('date').copy()
        
        if len(maturity_data) < window_days + 1:
            continue
        
        # Calculate daily yield changes
        maturity_data['yield_change'] = maturity_data['yield_rate'].diff()
        
        # Calculate rolling volatility (standard deviation of changes)
        maturity_data['yield_volatility'] = maturity_data['yield_change'].rolling(
            window=window_days, min_periods=window_days//2
        ).std() * np.sqrt(252) * 100  # Annualized volatility in basis points
        
        # Add maturity info
        vol_data = maturity_data[['date', 'yield_volatility']].copy()
        vol_data['maturity_years'] = maturity
        vol_data['maturity_label'] = f"{int(maturity)}Y"
        
        volatility_data.append(vol_data)
    
    if volatility_data:
        return pd.concat(volatility_data, ignore_index=True).dropna()
    return pd.DataFrame()

def calculate_stress_indicators(uk_yields: pd.DataFrame, us_yields: pd.DataFrame = None, 
                               german_yields: pd.DataFrame = None) -> pd.DataFrame:
    """Calculate various market stress indicators."""
    stress_indicators = []
    
    # Get unique dates
    dates = sorted(uk_yields['date'].unique()) if not uk_yields.empty else []
    
    for date in dates:
        date_indicators = {'date': date}
        
        # UK yield stress indicators
        uk_date_data = uk_yields[
            (uk_yields['date'] == date) & 
            (uk_yields['yield_type'] == 'nominal')
        ]
        
        if not uk_date_data.empty:
            # 2s10s slope (inverted curve stress signal)
            y2 = uk_date_data[uk_date_data['maturity_years'] == 2.0]['yield_rate']
            y10 = uk_date_data[uk_date_data['maturity_years'] == 10.0]['yield_rate']
            
            if not y2.empty and not y10.empty:
                slope_2s10s = (y10.iloc[0] - y2.iloc[0]) * 100 * 100  # Convert to basis points
                date_indicators['uk_2s10s_slope'] = slope_2s10s
                
                # Stress signal: negative slope indicates inversion stress
                date_indicators['curve_inversion_stress'] = 1 if slope_2s10s < 0 else 0
            
            # Long-end volatility stress (30Y yield level)
            y30 = uk_date_data[uk_date_data['maturity_years'] == 30.0]['yield_rate']
            if not y30.empty:
                long_end_yield = y30.iloc[0] * 100  # Convert to percentage
                date_indicators['uk_30y_yield'] = long_end_yield
                
                # Stress signal: very high long-end yields (>5.5% based on recent history)
                date_indicators['high_long_rates_stress'] = 1 if long_end_yield > 5.5 else 0
        
        # Cross-market spread stress (if US/German data available)
        if us_yields is not None and not us_yields.empty:
            us_date_data = us_yields[us_yields['date'] == date]
            
            if not us_date_data.empty and not uk_date_data.empty:
                # 10Y US-UK spread stress
                us_10y = us_date_data[us_date_data['maturity'].str.contains('10Y', na=False)]['yield_rate']
                uk_10y = uk_date_data[uk_date_data['maturity_years'] == 10.0]['yield_rate']
                
                if not us_10y.empty and not uk_10y.empty:
                    # Convert UK yield to percentage to match US format
                    uk_10y_pct = uk_10y.iloc[0] * 100
                    spread_us_uk = (us_10y.iloc[0] - uk_10y_pct) * 100  # Basis points
                    date_indicators['us_uk_10y_spread'] = spread_us_uk
                    
                    # Extreme spread stress (>200bp absolute)
                    date_indicators['extreme_spread_stress'] = 1 if abs(spread_us_uk) > 200 else 0
        
        if date_indicators:  # Only add if we have some indicators
            stress_indicators.append(date_indicators)
    
    return pd.DataFrame(stress_indicators)

def create_market_stress_dashboard(uk_yields: pd.DataFrame, us_yields: pd.DataFrame = None,
                                  german_yields: pd.DataFrame = None, 
                                  etf_data: pd.DataFrame = None) -> Optional[go.Figure]:
    """
    Create comprehensive market stress dashboard.
    
    Combines multiple stress indicators into a single view.
    """
    if uk_yields.empty:
        return None
    
    # Calculate stress indicators
    stress_data = calculate_stress_indicators(uk_yields, us_yields, german_yields)
    
    if stress_data.empty:
        return None
    
    # Calculate yield volatility
    yield_vol = calculate_yield_volatility(uk_yields)
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            'Yield Curve Stress (2s10s Slope)',
            'Long-end Rate Stress (30Y Yield)',
            'Yield Volatility Stress',
            'Market Stress Composite'
        ),
        vertical_spacing=0.12,
        horizontal_spacing=0.1,
        specs=[[{}, {}], [{}, {}]]
    )
    
    # Chart 1: Yield curve inversion stress
    if 'uk_2s10s_slope' in stress_data.columns:
        stress_sorted = stress_data.dropna(subset=['uk_2s10s_slope']).sort_values('date')
        
        # Color code by stress level
        colors = ['red' if x < 0 else 'orange' if x < 50 else 'green' 
                 for x in stress_sorted['uk_2s10s_slope']]
        
        fig.add_trace(
            go.Scatter(
                x=stress_sorted['date'],
                y=stress_sorted['uk_2s10s_slope'],
                mode='lines+markers',
                name='2s10s Slope',
                line=dict(color=PRIMARY_COLOR, width=2),
                marker=dict(color=colors, size=4),
                hovertemplate='<b>2s10s Slope</b><br>' +
                            'Date: %{x}<br>' +
                            'Slope: %{y:.1f} bp<br>' +
                            '<extra></extra>'
            ),
            row=1, col=1
        )
        
        # Add stress threshold lines
        fig.add_hline(y=0, line_dash="dash", line_color="red", 
                     annotation_text="INVERSION STRESS", row=1, col=1)
        fig.add_hline(y=50, line_dash="dot", line_color="orange", 
                     annotation_text="Caution Level", row=1, col=1)
    
    # Chart 2: Long-end rate stress
    if 'uk_30y_yield' in stress_data.columns:
        stress_sorted = stress_data.dropna(subset=['uk_30y_yield']).sort_values('date')
        
        # Color code by stress level
        colors = ['red' if x > 5.5 else 'orange' if x > 4.5 else 'green' 
                 for x in stress_sorted['uk_30y_yield']]
        
        fig.add_trace(
            go.Scatter(
                x=stress_sorted['date'],
                y=stress_sorted['uk_30y_yield'],
                mode='lines+markers',
                name='30Y Yield',
                line=dict(color=SECONDARY_COLOR, width=2),
                marker=dict(color=colors, size=4),
                hovertemplate='<b>30Y Yield</b><br>' +
                            'Date: %{x}<br>' +
                            'Yield: %{y:.2f}%<br>' +
                            '<extra></extra>'
            ),
            row=1, col=2
        )
        
        # Add stress threshold lines
        fig.add_hline(y=5.5, line_dash="dash", line_color="red", 
                     annotation_text="HIGH RATE STRESS", row=1, col=2)
        fig.add_hline(y=4.5, line_dash="dot", line_color="orange", 
                     annotation_text="Elevated Level", row=1, col=2)
    
    # Chart 3: Yield volatility stress
    if not yield_vol.empty:
        # Focus on 10Y volatility as benchmark
        vol_10y = yield_vol[yield_vol['maturity_years'] == 10.0].sort_values('date')
        
        if not vol_10y.empty:
            # Color code by volatility level
            colors = ['red' if x > 100 else 'orange' if x > 50 else 'green' 
                     for x in vol_10y['yield_volatility']]
            
            fig.add_trace(
                go.Scatter(
                    x=vol_10y['date'],
                    y=vol_10y['yield_volatility'],
                    mode='lines+markers',
                    name='10Y Volatility',
                    line=dict(color='#2ca02c', width=2),
                    marker=dict(color=colors, size=4),
                    hovertemplate='<b>10Y Yield Volatility</b><br>' +
                                'Date: %{x}<br>' +
                                'Volatility: %{y:.1f} bp<br>' +
                                '<extra></extra>'
                ),
                row=2, col=1
            )
            
            # Add volatility stress thresholds
            fig.add_hline(y=100, line_dash="dash", line_color="red", 
                         annotation_text="HIGH VOLATILITY", row=2, col=1)
            fig.add_hline(y=50, line_dash="dot", line_color="orange", 
                         annotation_text="Elevated Vol", row=2, col=1)
    
    # Chart 4: Composite stress index
    if len(stress_data) > 0:
        # Create composite stress score (0-4 scale)
        stress_score_data = []
        
        for _, row in stress_data.iterrows():
            score = 0
            
            # Add points for each stress condition
            if 'curve_inversion_stress' in row:
                score += row['curve_inversion_stress']
            if 'high_long_rates_stress' in row:
                score += row['high_long_rates_stress']
            if 'extreme_spread_stress' in row:
                score += row['extreme_spread_stress']
                
            # Add volatility stress if available
            date_vol = yield_vol[
                (yield_vol['date'] == row['date']) & 
                (yield_vol['maturity_years'] == 10.0)
            ]
            if not date_vol.empty:
                vol_level = date_vol['yield_volatility'].iloc[0]
                if vol_level > 100:
                    score += 1
                elif vol_level > 50:
                    score += 0.5
            
            stress_score_data.append({
                'date': row['date'],
                'stress_score': score
            })
        
        if stress_score_data:
            stress_df = pd.DataFrame(stress_score_data).sort_values('date')
            
            # Color code by stress level
            colors = ['red' if x >= 3 else 'orange' if x >= 2 else 'yellow' if x >= 1 else 'green' 
                     for x in stress_df['stress_score']]
            
            fig.add_trace(
                go.Scatter(
                    x=stress_df['date'],
                    y=stress_df['stress_score'],
                    mode='lines+markers',
                    name='Stress Index',
                    line=dict(color='purple', width=2),
                    marker=dict(color=colors, size=6),
                    hovertemplate='<b>Market Stress Index</b><br>' +
                                'Date: %{x}<br>' +
                                'Stress Score: %{y:.1f}/4<br>' +
                                '<extra></extra>'
                ),
                row=2, col=2
            )
            
            # Add stress level thresholds
            fig.add_hline(y=3, line_dash="dash", line_color="red", 
                         annotation_text="SEVERE STRESS", row=2, col=2)
            fig.add_hline(y=2, line_dash="dash", line_color="orange", 
                         annotation_text="ELEVATED STRESS", row=2, col=2)
            fig.add_hline(y=1, line_dash="dot", line_color="yellow", 
                         annotation_text="Mild Stress", row=2, col=2)
    
    fig.update_layout(
        title='Market Stress Dashboard - Crisis Detection Signals',
        template=CHART_THEME,
        height=700,
        showlegend=False
    )
    
    # Update y-axis labels
    fig.update_yaxes(title_text="Slope (bp)", row=1, col=1)
    fig.update_yaxes(title_text="Yield (%)", row=1, col=2)
    fig.update_yaxes(title_text="Volatility (bp)", row=2, col=1)
    fig.update_yaxes(title_text="Stress Score", row=2, col=2)
    
    return fig

def create_stress_summary_metrics(uk_yields: pd.DataFrame, us_yields: pd.DataFrame = None,
                                 etf_data: pd.DataFrame = None) -> Dict[str, Any]:
    """Create summary metrics for current stress levels."""
    if uk_yields.empty:
        return {}
    
    # Get latest stress indicators
    stress_data = calculate_stress_indicators(uk_yields, us_yields)
    
    if stress_data.empty:
        return {}
    
    # Get most recent data
    latest_stress = stress_data.sort_values('date').iloc[-1]
    
    metrics = {
        'date': latest_stress['date'],
        'stress_signals': []
    }
    
    # Check each stress condition
    if 'curve_inversion_stress' in latest_stress and latest_stress['curve_inversion_stress'] == 1:
        metrics['stress_signals'].append("🔴 YIELD CURVE INVERSION")
    
    if 'high_long_rates_stress' in latest_stress and latest_stress['high_long_rates_stress'] == 1:
        metrics['stress_signals'].append("🔴 ELEVATED LONG RATES")
    
    if 'extreme_spread_stress' in latest_stress and latest_stress['extreme_spread_stress'] == 1:
        metrics['stress_signals'].append("🔴 EXTREME CROSS-MARKET SPREADS")
    
    # Calculate volatility stress
    yield_vol = calculate_yield_volatility(uk_yields)
    if not yield_vol.empty:
        latest_vol = yield_vol[
            yield_vol['maturity_years'] == 10.0
        ].sort_values('date').iloc[-1]
        
        if latest_vol['yield_volatility'] > 100:
            metrics['stress_signals'].append("🔴 HIGH VOLATILITY")
        elif latest_vol['yield_volatility'] > 50:
            metrics['stress_signals'].append("🟡 ELEVATED VOLATILITY")
    
    # Overall stress level
    stress_count = len([s for s in metrics['stress_signals'] if s.startswith('🔴')])
    
    if stress_count >= 3:
        metrics['overall_stress'] = "🔴 SEVERE STRESS"
    elif stress_count >= 2:
        metrics['overall_stress'] = "🟠 HIGH STRESS"
    elif stress_count >= 1:
        metrics['overall_stress'] = "🟡 MODERATE STRESS"
    else:
        metrics['overall_stress'] = "🟢 LOW STRESS"
    
    return metrics

def create_crisis_periods_timeline(uk_yields: pd.DataFrame) -> Optional[go.Figure]:
    """
    Identify and visualize historical crisis periods based on stress indicators.
    """
    if uk_yields.empty:
        return None
    
    # Calculate stress indicators over full history
    stress_data = calculate_stress_indicators(uk_yields)
    yield_vol = calculate_yield_volatility(uk_yields)
    
    if stress_data.empty:
        return None
    
    # Merge volatility data
    if not yield_vol.empty:
        vol_10y = yield_vol[yield_vol['maturity_years'] == 10.0][['date', 'yield_volatility']]
        stress_data = stress_data.merge(vol_10y, on='date', how='left')
    
    # Calculate composite stress score
    stress_scores = []
    for _, row in stress_data.iterrows():
        score = 0
        if 'curve_inversion_stress' in row and pd.notna(row['curve_inversion_stress']):
            score += row['curve_inversion_stress']
        if 'high_long_rates_stress' in row and pd.notna(row['high_long_rates_stress']):
            score += row['high_long_rates_stress']
        if 'extreme_spread_stress' in row and pd.notna(row['extreme_spread_stress']):
            score += row['extreme_spread_stress']
        if 'yield_volatility' in row and pd.notna(row['yield_volatility']):
            if row['yield_volatility'] > 100:
                score += 1
            elif row['yield_volatility'] > 50:
                score += 0.5
        
        stress_scores.append(score)
    
    stress_data['composite_stress'] = stress_scores
    stress_data = stress_data.sort_values('date')
    
    # Identify crisis periods (stress score >= 2 for consecutive periods)
    crisis_periods = []
    in_crisis = False
    crisis_start = None
    
    for i, (_, row) in enumerate(stress_data.iterrows()):
        if row['composite_stress'] >= 2 and not in_crisis:
            # Start of crisis period
            in_crisis = True
            crisis_start = row['date']
        elif row['composite_stress'] < 2 and in_crisis:
            # End of crisis period
            in_crisis = False
            crisis_periods.append({
                'start': crisis_start,
                'end': row['date'],
                'max_stress': stress_data[
                    (stress_data['date'] >= crisis_start) & 
                    (stress_data['date'] <= row['date'])
                ]['composite_stress'].max()
            })
    
    # Handle case where we're currently in crisis
    if in_crisis:
        crisis_periods.append({
            'start': crisis_start,
            'end': stress_data['date'].max(),
            'max_stress': stress_data[stress_data['date'] >= crisis_start]['composite_stress'].max()
        })
    
    fig = go.Figure()
    
    # Plot stress score timeline
    fig.add_trace(go.Scatter(
        x=stress_data['date'],
        y=stress_data['composite_stress'],
        mode='lines+markers',
        name='Market Stress Score',
        line=dict(color=PRIMARY_COLOR, width=2),
        marker=dict(size=4),
        hovertemplate='<b>Market Stress</b><br>Date: %{x}<br>Score: %{y:.1f}/4<extra></extra>'
    ))
    
    # Add crisis period shading
    for i, crisis in enumerate(crisis_periods):
        fig.add_vrect(
            x0=crisis['start'], x1=crisis['end'],
            fillcolor="red", opacity=0.2,
            layer="below", line_width=0,
            annotation_text=f"Crisis Period {i+1}<br>Max Stress: {crisis['max_stress']:.1f}",
            annotation_position="top left"
        )
    
    # Add stress level thresholds
    fig.add_hline(y=3, line_dash="dash", line_color="red", 
                 annotation_text="Severe Stress Threshold")
    fig.add_hline(y=2, line_dash="dash", line_color="orange", 
                 annotation_text="High Stress Threshold")
    fig.add_hline(y=1, line_dash="dot", line_color="yellow", 
                 annotation_text="Moderate Stress")
    
    fig.update_layout(
        title='Historical Crisis Periods - Market Stress Timeline',
        xaxis_title='Date',
        yaxis_title='Composite Stress Score',
        template=CHART_THEME,
        height=500,
        hovermode='x unified'
    )
    
    return fig