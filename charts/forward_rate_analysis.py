"""
Forward Rate Analysis for BoE Policy Expectations

Implements forward rate analysis from the Gilt Market Analysis Guide:
- Extract implied forward rates from UK yield curve
- Calculate BoE policy rate expectations
- Monitor changes in forward rate structure
- Identify steepener/flattener opportunities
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

def calculate_forward_rates(yield_curve_df: pd.DataFrame, date: Optional[datetime] = None) -> pd.DataFrame:
    """
    Calculate implied forward rates from yield curve data.
    
    Forward rate formula: f(t1,t2) = [(1 + r2)^t2 / (1 + r1)^t1]^(1/(t2-t1)) - 1
    where r1, r2 are spot rates and t1, t2 are maturities
    """
    if yield_curve_df.empty:
        return pd.DataFrame()
    
    # Filter for specific date if provided, otherwise use latest
    if date:
        target_date = pd.Timestamp(date).normalize()
        curve_data = yield_curve_df[yield_curve_df['date'].dt.normalize() == target_date]
    else:
        # Use latest date
        latest_date = yield_curve_df['date'].max()
        curve_data = yield_curve_df[yield_curve_df['date'] == latest_date]
    
    if curve_data.empty:
        return pd.DataFrame()
    
    # Filter for nominal yields only and sort by maturity
    nominal_data = curve_data[
        curve_data['yield_type'] == 'nominal'
    ].sort_values('maturity_years').copy()
    
    if len(nominal_data) < 2:
        return pd.DataFrame()
    
    # Convert yields from decimal to decimal for calculation (BoE yields are stored as decimals like 0.0475)
    nominal_data['spot_rate'] = nominal_data['yield_rate']
    
    forward_rates = []
    
    for i in range(len(nominal_data) - 1):
        current = nominal_data.iloc[i]
        next_point = nominal_data.iloc[i + 1]
        
        t1 = current['maturity_years']
        t2 = next_point['maturity_years']
        r1 = current['spot_rate']
        r2 = next_point['spot_rate']
        
        # Calculate forward rate
        try:
            if t1 >= t2 or r1 < 0 or r2 < 0:
                continue
                
            # Forward rate calculation
            forward_rate = ((1 + r2) ** t2 / (1 + r1) ** t1) ** (1 / (t2 - t1)) - 1
            
            # Create forward rate period label
            period_start = int(t1)
            period_end = int(t2)
            if t1 < 1:
                period_label = f"{int(t1*12)}M-{period_end}Y"
            else:
                period_label = f"{period_start}Y-{period_end}Y"
            
            forward_rates.append({
                'date': current['date'],
                'period': period_label,
                'start_maturity': t1,
                'end_maturity': t2,
                'forward_rate': forward_rate,
                'forward_rate_pct': forward_rate * 100,  # Convert to percentage for display
                'spot_rate_start': r1,
                'spot_rate_end': r2
            })
            
        except (ValueError, ZeroDivisionError, OverflowError):
            continue
    
    return pd.DataFrame(forward_rates)

def create_forward_rates_chart(yield_curve_df: pd.DataFrame, time_periods: List[str] = None) -> Optional[go.Figure]:
    """
    Create forward rates chart showing implied policy expectations.
    
    Args:
        yield_curve_df: BoE yield curve data
        time_periods: List of forward periods to display (e.g., ['1Y-2Y', '2Y-5Y'])
    """
    if yield_curve_df.empty:
        return None
    
    # Default time periods for policy analysis
    if time_periods is None:
        time_periods = ['1Y-2Y', '2Y-5Y', '5Y-10Y', '10Y-30Y']
    
    # Get unique dates and calculate forward rates for each
    dates = sorted(yield_curve_df['date'].unique())
    
    if len(dates) < 2:
        return None
    
    # Sample dates for performance (take every nth date based on data size)
    if len(dates) > 100:
        step = len(dates) // 100
        dates = dates[::step]
    
    all_forward_rates = []
    
    for date in dates:
        forward_rates = calculate_forward_rates(yield_curve_df, date)
        if not forward_rates.empty:
            all_forward_rates.append(forward_rates)
    
    if not all_forward_rates:
        return None
    
    # Combine all forward rates
    combined_forwards = pd.concat(all_forward_rates, ignore_index=True)
    
    # Create subplot
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            'Near-term Policy Expectations (1Y-2Y)',
            'Medium-term Expectations (2Y-5Y)',
            'Long-term Expectations (5Y-10Y)',
            'Very Long-term (10Y-30Y)'
        ),
        vertical_spacing=0.12,
        horizontal_spacing=0.1
    )
    
    periods = ['1Y-2Y', '2Y-5Y', '5Y-10Y', '10Y-30Y']
    positions = [(1, 1), (1, 2), (2, 1), (2, 2)]
    colors = [PRIMARY_COLOR, SECONDARY_COLOR, '#2ca02c', '#d62728']
    
    for i, period in enumerate(periods):
        if period in time_periods:
            period_data = combined_forwards[combined_forwards['period'] == period]
            
            if not period_data.empty:
                row, col = positions[i]
                period_data_sorted = period_data.sort_values('date')
                
                fig.add_trace(
                    go.Scatter(
                        x=period_data_sorted['date'],
                        y=period_data_sorted['forward_rate_pct'],
                        mode='lines',
                        name=f'{period} Forward',
                        line=dict(color=colors[i], width=2),
                        hovertemplate=f'<b>{period} Forward Rate</b><br>' +
                                    'Date: %{x}<br>' +
                                    'Forward Rate: %{y:.2f}%<br>' +
                                    '<extra></extra>',
                        showlegend=(i == 0)
                    ),
                    row=row, col=col
                )
    
    # Add current BoE Bank Rate reference line (approximately 5.25% as of recent data)
    # This would ideally be loaded from current bank rate data
    current_bank_rate = 5.25  # This should be loaded from actual data
    
    for i in range(1, 3):
        for j in range(1, 3):
            fig.add_hline(
                y=current_bank_rate, 
                line_dash="dash", 
                line_color="red", 
                opacity=0.7,
                annotation_text="Current BoE Rate",
                annotation_position="top right",
                row=i, col=j
            )
    
    fig.update_layout(
        title='Forward Rate Analysis - BoE Policy Expectations',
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
            fig.update_yaxes(title_text="Forward Rate (%)", row=i, col=j)
    
    return fig

def create_forward_rate_expectations_table(yield_curve_df: pd.DataFrame) -> Optional[pd.DataFrame]:
    """Create table showing current forward rate expectations."""
    if yield_curve_df.empty:
        return None
    
    # Calculate forward rates for latest date
    latest_forwards = calculate_forward_rates(yield_curve_df)
    
    if latest_forwards.empty:
        return pd.DataFrame()
    
    # Format for display
    display_data = []
    
    for _, row in latest_forwards.iterrows():
        # Determine policy signal
        forward_rate_pct = row['forward_rate_pct']
        signal = get_policy_expectation_signal(forward_rate_pct, row['period'])
        
        display_data.append({
            'Period': row['period'],
            'Forward_Rate': f"{forward_rate_pct:.2f}%",
            'Policy_Signal': signal,
            'Interpretation': get_policy_interpretation(forward_rate_pct, row['period']),
            'Date': row['date'].strftime('%Y-%m-%d')
        })
    
    return pd.DataFrame(display_data)

def get_policy_expectation_signal(forward_rate_pct: float, period: str) -> str:
    """Determine policy expectation signal based on forward rate level."""
    # These thresholds would ideally be calibrated to historical BoE policy cycles
    current_bank_rate = 5.25  # Current BoE bank rate
    
    if '1Y-2Y' in period:
        # Near-term expectations - most policy sensitive
        if forward_rate_pct > current_bank_rate + 50:  # 50bp above current
            return "🔴 AGGRESSIVE TIGHTENING"
        elif forward_rate_pct > current_bank_rate + 25:  # 25bp above current
            return "🟠 MODERATE TIGHTENING"
        elif forward_rate_pct < current_bank_rate - 50:  # 50bp below current
            return "🔵 AGGRESSIVE EASING"
        elif forward_rate_pct < current_bank_rate - 25:  # 25bp below current
            return "🟡 MODERATE EASING"
        else:
            return "🟢 STABLE POLICY"
    
    elif '2Y-5Y' in period:
        # Medium-term expectations
        if forward_rate_pct > current_bank_rate + 100:
            return "🔴 LONG-TERM HAWKISH"
        elif forward_rate_pct > current_bank_rate + 25:
            return "🟠 MILD HAWKISH BIAS"
        elif forward_rate_pct < current_bank_rate - 100:
            return "🔵 LONG-TERM DOVISH"
        elif forward_rate_pct < current_bank_rate - 25:
            return "🟡 MILD DOVISH BIAS"
        else:
            return "🟢 NEUTRAL OUTLOOK"
    
    else:
        # Long-term expectations (less policy sensitive)
        long_term_neutral = 3.5  # Long-term neutral rate assumption
        if forward_rate_pct > long_term_neutral + 100:
            return "🔴 HIGH LONG-TERM RATES"
        elif forward_rate_pct < long_term_neutral - 100:
            return "🔵 LOW LONG-TERM RATES"
        else:
            return "🟢 NEUTRAL LONG-TERM"

def get_policy_interpretation(forward_rate_pct: float, period: str) -> str:
    """Get interpretation of forward rate level."""
    current_bank_rate = 5.25  # Current BoE bank rate
    
    if '1Y-2Y' in period:
        diff = forward_rate_pct - current_bank_rate
        if diff > 25:
            return f"Markets expect {diff/25:.1f} rate hikes"
        elif diff < -25:
            return f"Markets expect {-diff/25:.1f} rate cuts"
        else:
            return "Markets expect stable rates"
    
    elif '2Y-5Y' in period:
        if forward_rate_pct > current_bank_rate:
            return "Higher medium-term rate expectations"
        elif forward_rate_pct < current_bank_rate:
            return "Lower medium-term rate expectations"
        else:
            return "Stable medium-term outlook"
    
    else:
        return "Long-term structural rate expectations"

def create_curve_steepening_signals_chart(yield_curve_df: pd.DataFrame) -> Optional[go.Figure]:
    """
    Create chart showing curve steepening/flattening signals for trading opportunities.
    
    Based on Gilt Market Analysis Guide curve trading strategies.
    """
    if yield_curve_df.empty:
        return None
    
    # Calculate key curve slopes over time
    dates = sorted(yield_curve_df['date'].unique())
    
    if len(dates) < 10:  # Need sufficient history
        return None
    
    # Sample dates for performance
    if len(dates) > 200:
        step = len(dates) // 200
        dates = dates[::step]
    
    slope_data = []
    
    for date in dates:
        date_data = yield_curve_df[
            (yield_curve_df['date'] == date) & 
            (yield_curve_df['yield_type'] == 'nominal')
        ]
        
        if date_data.empty:
            continue
        
        # Calculate various curve slopes
        slopes = {}
        
        # 2s10s slope (most liquid curve trade)
        y2 = date_data[date_data['maturity_years'] == 2.0]['yield_rate']
        y10 = date_data[date_data['maturity_years'] == 10.0]['yield_rate']
        if not y2.empty and not y10.empty:
            slopes['2s10s'] = (y10.iloc[0] - y2.iloc[0]) * 100 * 100  # Convert to basis points
        
        # 5s30s slope (pension/LDI sensitive)
        y5 = date_data[date_data['maturity_years'] == 5.0]['yield_rate']
        y30 = date_data[date_data['maturity_years'] == 30.0]['yield_rate']
        if not y5.empty and not y30.empty:
            slopes['5s30s'] = (y30.iloc[0] - y5.iloc[0]) * 100 * 100  # Convert to basis points
        
        # 10s30s slope (long-end trading)
        if not y10.empty and not y30.empty:
            slopes['10s30s'] = (y30.iloc[0] - y10.iloc[0]) * 100 * 100  # Convert to basis points
        
        if slopes:
            slope_row = {'date': date}
            slope_row.update(slopes)
            slope_data.append(slope_row)
    
    if not slope_data:
        return None
    
    slopes_df = pd.DataFrame(slope_data)
    
    fig = make_subplots(
        rows=3, cols=1,
        subplot_titles=(
            '2s10s Slope (Policy Sensitive)',
            '5s30s Slope (Pension/LDI Sensitive)',
            '10s30s Slope (Long-end Trading)'
        ),
        vertical_spacing=0.08
    )
    
    slope_pairs = [('2s10s', 1), ('5s30s', 2), ('10s30s', 3)]
    colors = [PRIMARY_COLOR, SECONDARY_COLOR, '#2ca02c']
    
    for i, (slope_name, row) in enumerate(slope_pairs):
        if slope_name in slopes_df.columns:
            slopes_df_sorted = slopes_df.dropna(subset=[slope_name]).sort_values('date')
            
            # Add slope line
            fig.add_trace(
                go.Scatter(
                    x=slopes_df_sorted['date'],
                    y=slopes_df_sorted[slope_name],
                    mode='lines',
                    name=f'{slope_name.upper()} Slope',
                    line=dict(color=colors[i], width=2),
                    hovertemplate=f'<b>{slope_name.upper()} Slope</b><br>' +
                                'Date: %{x}<br>' +
                                'Slope: %{y:.1f} bp<br>' +
                                '<extra></extra>',
                    showlegend=False
                ),
                row=row, col=1
            )
            
            # Add historical percentiles for trading signals
            if len(slopes_df_sorted) > 20:
                slope_25th = np.percentile(slopes_df_sorted[slope_name].dropna(), 25)
                slope_75th = np.percentile(slopes_df_sorted[slope_name].dropna(), 75)
                slope_median = np.percentile(slopes_df_sorted[slope_name].dropna(), 50)
                
                # Add percentile lines
                fig.add_hline(y=slope_75th, line_dash="dash", line_color="red", 
                            opacity=0.7, annotation_text="Steep (75th %ile)",
                            annotation_position="top right", row=row, col=1)
                fig.add_hline(y=slope_25th, line_dash="dash", line_color="green",
                            opacity=0.7, annotation_text="Flat (25th %ile)", 
                            annotation_position="bottom right", row=row, col=1)
                fig.add_hline(y=slope_median, line_dash="dot", line_color="gray",
                            opacity=0.5, row=row, col=1)
    
    fig.update_layout(
        title='Yield Curve Steepening/Flattening Signals - Trading Opportunities',
        template=CHART_THEME,
        height=700,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    # Update y-axis labels
    for i in range(1, 4):
        fig.update_yaxes(title_text="Slope (bp)", row=i, col=1)
    
    return fig