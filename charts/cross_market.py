"""
Cross-market analysis chart components for bond yields and spreads.
Supports arbitrage strategies from Gilt Market Analysis Guide.
"""
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import streamlit as st
from datetime import datetime, timedelta
from config import CHART_THEME, PRIMARY_COLOR, SECONDARY_COLOR

def create_cross_market_yield_comparison(us_yields_df: pd.DataFrame, 
                                       uk_yields_df: pd.DataFrame, 
                                       german_yields_df: pd.DataFrame, 
                                       target_maturity: float = 10.0):
    """
    Create a comparison chart of equivalent maturity yields across US, UK, and German markets.
    
    Args:
        us_yields_df: US Treasury yields data
        uk_yields_df: UK BoE yield curves data  
        german_yields_df: German Bund yields data
        target_maturity: Maturity to compare (default 10Y)
    """
    if us_yields_df.empty and uk_yields_df.empty and german_yields_df.empty:
        return None
    
    # Ensure all date columns are timezone-naive for consistency
    if not us_yields_df.empty and 'date' in us_yields_df.columns:
        if us_yields_df['date'].dt.tz is not None:
            us_yields_df = us_yields_df.copy()
            us_yields_df['date'] = us_yields_df['date'].dt.tz_localize(None)
    
    if not uk_yields_df.empty and 'date' in uk_yields_df.columns:
        if uk_yields_df['date'].dt.tz is not None:
            uk_yields_df = uk_yields_df.copy()
            uk_yields_df['date'] = uk_yields_df['date'].dt.tz_localize(None)
    
    if not german_yields_df.empty and 'date' in german_yields_df.columns:
        if german_yields_df['date'].dt.tz is not None:
            german_yields_df = german_yields_df.copy()
            german_yields_df['date'] = german_yields_df['date'].dt.tz_localize(None)
    
    fig = go.Figure()
    
    # US Treasury yields (filter for target maturity)
    if not us_yields_df.empty:
        # Assuming US data has maturity column, filter for closest to target
        us_data = us_yields_df[us_yields_df['maturity'].str.contains(f'{int(target_maturity)}Y', na=False)]
        if not us_data.empty:
            us_data_sorted = us_data.sort_values('date')
            fig.add_trace(go.Scatter(
                x=us_data_sorted['date'],
                y=us_data_sorted['yield_rate'],
                mode='lines',
                name=f'US {target_maturity}Y Treasury',
                line=dict(color='#1f77b4', width=2),
                hovertemplate='<b>US Treasury</b><br>Date: %{x}<br>Yield: %{y:.2f}%<extra></extra>'
            ))
    
    # UK BoE yields (filter for target maturity)
    if not uk_yields_df.empty:
        uk_target = uk_yields_df[
            (uk_yields_df['maturity_years'] == target_maturity) & 
            (uk_yields_df['yield_type'] == 'nominal')
        ]
        if not uk_target.empty:
            uk_target_sorted = uk_target.sort_values('date')
            # Convert UK yields from decimal to percentage for display (0.0475 -> 4.75)
            uk_yields_pct = uk_target_sorted['yield_rate'] * 100
            fig.add_trace(go.Scatter(
                x=uk_target_sorted['date'],
                y=uk_yields_pct,
                mode='lines',
                name=f'UK {target_maturity}Y Gilt',
                line=dict(color='#ff7f0e', width=2),
                hovertemplate='<b>UK Gilt</b><br>Date: %{x}<br>Yield: %{y:.2f}%<extra></extra>'
            ))
    
    # German Bund yields (filter for target maturity)
    if not german_yields_df.empty:
        german_target = german_yields_df[german_yields_df['maturity_years'] == target_maturity]
        if not german_target.empty:
            german_target_sorted = german_target.sort_values('date')
            # German yields are already stored as percentages (3.38 = 3.38%)
            fig.add_trace(go.Scatter(
                x=german_target_sorted['date'],
                y=german_target_sorted['yield_rate'],
                mode='lines',
                name=f'German {target_maturity}Y Bund',
                line=dict(color='#2ca02c', width=2),
                hovertemplate='<b>German Bund</b><br>Date: %{x}<br>Yield: %{y:.2f}%<extra></extra>'
            ))
    
    fig.update_layout(
        title=f'{int(target_maturity)}-Year Government Bond Yields Comparison',
        xaxis_title='Date',
        yaxis_title='Yield (%)',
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

def create_cross_market_spreads_chart(us_yields_df: pd.DataFrame, 
                                    uk_yields_df: pd.DataFrame, 
                                    german_yields_df: pd.DataFrame):
    """
    Create spreads analysis chart showing yield differentials between markets.
    Key for arbitrage opportunity identification.
    """
    if us_yields_df.empty or uk_yields_df.empty or german_yields_df.empty:
        return None
    
    # Ensure all date columns are timezone-naive for merging
    if not us_yields_df.empty and 'date' in us_yields_df.columns:
        if us_yields_df['date'].dt.tz is not None:
            us_yields_df = us_yields_df.copy()
            us_yields_df['date'] = us_yields_df['date'].dt.tz_localize(None)
    
    if not uk_yields_df.empty and 'date' in uk_yields_df.columns:
        if uk_yields_df['date'].dt.tz is not None:
            uk_yields_df = uk_yields_df.copy()
            uk_yields_df['date'] = uk_yields_df['date'].dt.tz_localize(None)
    
    if not german_yields_df.empty and 'date' in german_yields_df.columns:
        if german_yields_df['date'].dt.tz is not None:
            german_yields_df = german_yields_df.copy()
            german_yields_df['date'] = german_yields_df['date'].dt.tz_localize(None)
    
    # Key maturities to analyze
    key_maturities = [2.0, 5.0, 10.0, 30.0]
    
    # Determine appropriate date tolerance based on data span
    # For aggregated data, we need to allow for different truncation strategies
    date_tolerance = pd.Timedelta(days=31)  # Default for monthly data (5+ years)
    if not us_yields_df.empty and not uk_yields_df.empty:
        # Check date range to determine if this is weekly or monthly aggregated data
        us_date_span = (us_yields_df['date'].max() - us_yields_df['date'].min()).days
        if us_date_span <= 1825:  # 5 years or less - likely weekly aggregation
            date_tolerance = pd.Timedelta(days=7)
        else:  # > 5 years - likely monthly aggregation
            date_tolerance = pd.Timedelta(days=31)
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            '2Y Spreads', '5Y Spreads',
            '10Y Spreads', '30Y Spreads'
        ),
        vertical_spacing=0.12,
        horizontal_spacing=0.1
    )
    
    positions = [(1, 1), (1, 2), (2, 1), (2, 2)]
    
    for i, maturity in enumerate(key_maturities):
        row, col = positions[i]
        
        # Get yields for this maturity
        us_data = us_yields_df[us_yields_df['maturity'].str.contains(f'{int(maturity)}Y', na=False)]
        uk_data = uk_yields_df[
            (uk_yields_df['maturity_years'] == maturity) & 
            (uk_yields_df['yield_type'] == 'nominal')
        ]
        german_data = german_yields_df[german_yields_df['maturity_years'] == maturity]
        
        if not us_data.empty and not uk_data.empty:
            # US-UK spread (convert UK decimal yields to percentage to match US format)
            # Use merge_asof for date alignment tolerance (handles aggregated data misalignment)
            us_sorted = us_data[['date', 'yield_rate']].rename(columns={'yield_rate': 'us_yield'}).sort_values('date')
            uk_sorted = uk_data[['date', 'yield_rate']].rename(columns={'yield_rate': 'uk_yield'}).sort_values('date')
            merged_us_uk = pd.merge_asof(
                us_sorted, uk_sorted,
                on='date',
                tolerance=date_tolerance,  # Dynamic tolerance based on data aggregation level
                direction='nearest'
            )
            # Filter out rows where merge didn't find a match (NaN values)
            merged_us_uk = merged_us_uk.dropna(subset=['uk_yield'])
            # Convert UK yields from decimal to percentage and calculate spread in basis points
            if not merged_us_uk.empty:
                merged_us_uk['uk_yield_pct'] = merged_us_uk['uk_yield'] * 100
                # Calculate directional spread (positive = US higher, negative = UK higher)
                merged_us_uk['us_uk_spread'] = (merged_us_uk['us_yield'] - merged_us_uk['uk_yield_pct']) * 100  # Convert to basis points
                # For arbitrage analysis, also calculate absolute spread magnitude
                merged_us_uk['spread_magnitude'] = abs(merged_us_uk['us_uk_spread'])
            
            if not merged_us_uk.empty:
                fig.add_trace(
                    go.Scatter(
                        x=merged_us_uk['date'],
                        y=merged_us_uk['us_uk_spread'],
                        mode='lines',
                        name='US-UK Spread',
                        line=dict(color='#1f77b4', width=1.5),
                        showlegend=(i == 0)
                    ),
                    row=row, col=col
                )
        
        if not german_data.empty and not uk_data.empty:
            # German-UK spread (German is percentage, UK is decimal)
            # Use merge_asof for date alignment tolerance 
            german_sorted = german_data[['date', 'yield_rate']].rename(columns={'yield_rate': 'german_yield'}).sort_values('date')
            uk_sorted = uk_data[['date', 'yield_rate']].rename(columns={'yield_rate': 'uk_yield'}).sort_values('date')
            merged_de_uk = pd.merge_asof(
                german_sorted, uk_sorted,
                on='date',
                tolerance=date_tolerance,  # Dynamic tolerance based on data aggregation level
                direction='nearest'
            )
            # Filter out rows where merge didn't find a match (NaN values)
            merged_de_uk = merged_de_uk.dropna(subset=['uk_yield'])
            # Convert UK yield from decimal to percentage, then calculate spread in basis points
            if not merged_de_uk.empty:
                merged_de_uk['uk_yield_pct'] = merged_de_uk['uk_yield'] * 100
                # Calculate directional spread (positive = German higher, negative = UK higher)
                merged_de_uk['german_uk_spread'] = (merged_de_uk['german_yield'] - merged_de_uk['uk_yield_pct']) * 100  # Convert to basis points
                # For arbitrage analysis, also calculate absolute spread magnitude
                merged_de_uk['spread_magnitude'] = abs(merged_de_uk['german_uk_spread'])
            
            if not merged_de_uk.empty:
                fig.add_trace(
                    go.Scatter(
                        x=merged_de_uk['date'],
                        y=merged_de_uk['german_uk_spread'],
                        mode='lines',
                        name='German-UK Spread',
                        line=dict(color='#ff7f0e', width=1.5),
                        showlegend=(i == 0)
                    ),
                    row=row, col=col
                )
        
        if not us_data.empty and not german_data.empty:
            # US-German spread (both already stored as percentages)
            # Use merge_asof for date alignment tolerance
            us_sorted = us_data[['date', 'yield_rate']].rename(columns={'yield_rate': 'us_yield'}).sort_values('date')
            german_sorted = german_data[['date', 'yield_rate']].rename(columns={'yield_rate': 'german_yield'}).sort_values('date')
            merged_us_de = pd.merge_asof(
                us_sorted, german_sorted,
                on='date',
                tolerance=date_tolerance,  # Dynamic tolerance based on data aggregation level
                direction='nearest'
            )
            # Filter out rows where merge didn't find a match (NaN values)
            merged_us_de = merged_us_de.dropna(subset=['german_yield'])
            # Both yields are already percentages, calculate spread in basis points
            if not merged_us_de.empty:
                # Calculate directional spread (positive = US higher, negative = German higher)
                merged_us_de['us_german_spread'] = (merged_us_de['us_yield'] - merged_us_de['german_yield']) * 100  # Convert to basis points
                # For arbitrage analysis, also calculate absolute spread magnitude
                merged_us_de['spread_magnitude'] = abs(merged_us_de['us_german_spread'])
            
            if not merged_us_de.empty:
                fig.add_trace(
                    go.Scatter(
                        x=merged_us_de['date'],
                        y=merged_us_de['us_german_spread'],
                        mode='lines',
                        name='US-German Spread',
                        line=dict(color='#2ca02c', width=1.5),
                        showlegend=(i == 0)
                    ),
                    row=row, col=col
                )
        
        # Add zero line for reference
        fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5, row=row, col=col)
    
    fig.update_layout(
        title='Cross-Market Yield Spreads (Basis Points)',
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

def create_yield_curve_shapes_comparison(us_yields_df: pd.DataFrame, 
                                       uk_yields_df: pd.DataFrame, 
                                       german_yields_df: pd.DataFrame,
                                       date_filter: str = "latest"):
    """
    Compare yield curve shapes across markets on a specific date.
    Useful for relative value analysis and curve trading strategies.
    """
    fig = go.Figure()
    
    # Ensure all date columns are timezone-naive for comparisons
    if not us_yields_df.empty and 'date' in us_yields_df.columns:
        if us_yields_df['date'].dt.tz is not None:
            us_yields_df = us_yields_df.copy()
            us_yields_df['date'] = us_yields_df['date'].dt.tz_localize(None)
    
    if not uk_yields_df.empty and 'date' in uk_yields_df.columns:
        if uk_yields_df['date'].dt.tz is not None:
            uk_yields_df = uk_yields_df.copy()
            uk_yields_df['date'] = uk_yields_df['date'].dt.tz_localize(None)
    
    if not german_yields_df.empty and 'date' in german_yields_df.columns:
        if german_yields_df['date'].dt.tz is not None:
            german_yields_df = german_yields_df.copy()
            german_yields_df['date'] = german_yields_df['date'].dt.tz_localize(None)
    
    # Determine target date
    if date_filter == "latest":
        # Find the most recent date from any dataset (use tolerance-based matching)
        all_dates = []
        
        # Collect all dates from each non-empty dataframe
        for df in [us_yields_df, uk_yields_df, german_yields_df]:
            if not df.empty:
                dates = pd.to_datetime(df['date']).dt.date
                all_dates.extend(dates)
        
        if not all_dates:
            return None
            
        # Use the most recent date from any country as reference
        target_date = max(all_dates)
    else:
        target_date = pd.to_datetime(date_filter).date()
    
    # Determine appropriate date tolerance based on data span (same as other functions)
    date_tolerance_days = 31  # Default for monthly data (5+ years)
    if not us_yields_df.empty and not uk_yields_df.empty:
        us_date_span = (us_yields_df['date'].max() - us_yields_df['date'].min()).days
        if us_date_span <= 1825:  # 5 years or less - likely weekly aggregation
            date_tolerance_days = 7
        else:  # > 5 years - likely monthly aggregation
            date_tolerance_days = 31
    
    # US Treasury curve - use tolerance-based date matching
    if not us_yields_df.empty:
        us_data = us_yields_df.copy()
        us_data['date_diff'] = abs((us_data['date'] - pd.Timestamp(target_date)).dt.days)
        us_close = us_data[us_data['date_diff'] <= date_tolerance_days]
        
        if not us_close.empty:
            # Get data from the closest available date
            closest_date = us_close.loc[us_close['date_diff'].idxmin(), 'date']
            us_target = us_close[us_close['date'] == closest_date]
            
            # Extract maturity from string (e.g., "10Y" -> 10)
            us_target = us_target.copy()
            us_target['maturity_numeric'] = us_target['maturity'].str.extract('(\d+)').astype(float)
            us_target = us_target.sort_values('maturity_numeric')
            
            fig.add_trace(go.Scatter(
                x=us_target['maturity_numeric'],
                y=us_target['yield_rate'],
                mode='lines+markers',
                name='US Treasury',
                line=dict(color='#1f77b4', width=2),
                marker=dict(size=6)
            ))
    
    # UK BoE curve (nominal) - use tolerance-based date matching
    if not uk_yields_df.empty:
        uk_data = uk_yields_df[uk_yields_df['yield_type'] == 'nominal'].copy()
        if not uk_data.empty:
            uk_data['date_diff'] = abs((uk_data['date'] - pd.Timestamp(target_date)).dt.days)
            uk_close = uk_data[uk_data['date_diff'] <= date_tolerance_days]
            
            if not uk_close.empty:
                # Get data from the closest available date
                closest_date = uk_close.loc[uk_close['date_diff'].idxmin(), 'date']
                uk_target = uk_close[uk_close['date'] == closest_date]
                uk_target_sorted = uk_target.sort_values('maturity_years')
                # Convert UK yields from decimal to percentage for display
                uk_yields_pct = uk_target_sorted['yield_rate'] * 100
                
                fig.add_trace(go.Scatter(
                    x=uk_target_sorted['maturity_years'],
                    y=uk_yields_pct,
                    mode='lines+markers',
                    name='UK Gilt',
                    line=dict(color='#ff7f0e', width=2),
                    marker=dict(size=6)
                ))
    
    # German Bund curve - use tolerance-based date matching
    if not german_yields_df.empty:
        german_data = german_yields_df.copy()
        german_data['date_diff'] = abs((german_data['date'] - pd.Timestamp(target_date)).dt.days)
        german_close = german_data[german_data['date_diff'] <= date_tolerance_days]
        
        if not german_close.empty:
            # Get data from the closest available date
            closest_date = german_close.loc[german_close['date_diff'].idxmin(), 'date']
            german_target = german_close[german_close['date'] == closest_date]
            german_target_sorted = german_target.sort_values('maturity_years')
            # German yields are already stored as percentages (3.38 = 3.38%)
            
            fig.add_trace(go.Scatter(
                x=german_target_sorted['maturity_years'],
                y=german_target_sorted['yield_rate'],
                mode='lines+markers',
                name='German Bund',
                line=dict(color='#2ca02c', width=2),
                marker=dict(size=6)
            ))
    
    fig.update_layout(
        title=f'Yield Curve Shapes Comparison - {target_date}',
        xaxis_title='Maturity (Years)',
        yaxis_title='Yield (%)',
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

def create_arbitrage_opportunities_table(us_yields_df: pd.DataFrame, 
                                        uk_yields_df: pd.DataFrame, 
                                        german_yields_df: pd.DataFrame):
    """
    Create a table showing current arbitrage opportunities based on spread analysis.
    """
    opportunities = []
    
    # Ensure all date columns are timezone-naive for comparisons
    if not us_yields_df.empty and 'date' in us_yields_df.columns:
        if us_yields_df['date'].dt.tz is not None:
            us_yields_df = us_yields_df.copy()
            us_yields_df['date'] = us_yields_df['date'].dt.tz_localize(None)
    
    if not uk_yields_df.empty and 'date' in uk_yields_df.columns:
        if uk_yields_df['date'].dt.tz is not None:
            uk_yields_df = uk_yields_df.copy()
            uk_yields_df['date'] = uk_yields_df['date'].dt.tz_localize(None)
    
    if not german_yields_df.empty and 'date' in german_yields_df.columns:
        if german_yields_df['date'].dt.tz is not None:
            german_yields_df = german_yields_df.copy()
            german_yields_df['date'] = german_yields_df['date'].dt.tz_localize(None)
    
    # Find the most recent date from any dataset (use tolerance-based matching later)
    all_dates = []
    
    # Collect all dates from each non-empty dataframe
    for df in [us_yields_df, uk_yields_df, german_yields_df]:
        if not df.empty:
            dates = pd.to_datetime(df['date']).dt.date
            all_dates.extend(dates)
    
    if not all_dates:
        return pd.DataFrame()
        
    # Use the most recent date from any country as reference
    latest_date = max(all_dates)
    
    key_maturities = [2.0, 5.0, 10.0, 30.0]
    
    # Determine appropriate date tolerance based on data span (same as spreads chart)
    date_tolerance_days = 31  # Default for monthly data (5+ years)
    if not us_yields_df.empty and not uk_yields_df.empty:
        us_date_span = (us_yields_df['date'].max() - us_yields_df['date'].min()).days
        if us_date_span <= 1825:  # 5 years or less - likely weekly aggregation
            date_tolerance_days = 7
        else:  # > 5 years - likely monthly aggregation
            date_tolerance_days = 31
    
    for maturity in key_maturities:
        # Get yields for this maturity within date tolerance of latest_date
        us_yield = None
        uk_yield = None
        german_yield = None
        
        # US yield - find closest date within tolerance
        us_data = us_yields_df[
            us_yields_df['maturity'].str.contains(f'{int(maturity)}Y', na=False)
        ]
        if not us_data.empty:
            us_data = us_data.copy()
            us_data['date_diff'] = abs((us_data['date'] - pd.Timestamp(latest_date)).dt.days)
            us_close = us_data[us_data['date_diff'] <= date_tolerance_days]
            if not us_close.empty:
                # Get the closest date
                closest_us = us_close.loc[us_close['date_diff'].idxmin()]
                us_yield = closest_us['yield_rate']
        
        # UK yield - find closest date within tolerance
        uk_data = uk_yields_df[
            (uk_yields_df['maturity_years'] == maturity) & 
            (uk_yields_df['yield_type'] == 'nominal')
        ]
        if not uk_data.empty:
            uk_data = uk_data.copy()
            uk_data['date_diff'] = abs((uk_data['date'] - pd.Timestamp(latest_date)).dt.days)
            uk_close = uk_data[uk_data['date_diff'] <= date_tolerance_days]
            if not uk_close.empty:
                # Get the closest date
                closest_uk = uk_close.loc[uk_close['date_diff'].idxmin()]
                uk_yield = closest_uk['yield_rate']
        
        # German yield - find closest date within tolerance
        german_data = german_yields_df[
            german_yields_df['maturity_years'] == maturity
        ]
        if not german_data.empty:
            german_data = german_data.copy()
            german_data['date_diff'] = abs((german_data['date'] - pd.Timestamp(latest_date)).dt.days)
            german_close = german_data[german_data['date_diff'] <= date_tolerance_days]
            if not german_close.empty:
                # Get the closest date
                closest_german = german_close.loc[german_close['date_diff'].idxmin()]
                german_yield = closest_german['yield_rate']
        
        # Calculate spreads and identify opportunities
        if us_yield and uk_yield:
            # Convert UK yield from decimal to percentage, then calculate spread in basis points
            uk_yield_pct = uk_yield * 100
            us_uk_spread = (us_yield - uk_yield_pct) * 100  # Convert to basis points
            opportunities.append({
                'Maturity': f'{int(maturity)}Y',
                'Trade': 'US vs UK',
                'US_Yield': f'{us_yield:.2f}%',
                'UK_Yield': f'{uk_yield_pct:.2f}%',
                'Spread_bp': round(abs(us_uk_spread), 1),  # Keep as numeric for proper sorting
                'Direction': get_trade_direction(us_uk_spread, 'US-UK'),
                'Signal': get_arbitrage_signal(us_uk_spread, 'US-UK', maturity),
                'Date': latest_date
            })
        
        if german_yield and uk_yield:
            # German yield is percentage, UK yield is decimal - convert UK to percentage
            uk_yield_pct = uk_yield * 100
            german_uk_spread = (german_yield - uk_yield_pct) * 100  # Convert to basis points
            opportunities.append({
                'Maturity': f'{int(maturity)}Y',
                'Trade': 'German vs UK',
                'German_Yield': f'{german_yield:.2f}%',
                'UK_Yield': f'{uk_yield_pct:.2f}%',
                'Spread_bp': round(abs(german_uk_spread), 1),  # Keep as numeric for proper sorting
                'Direction': get_trade_direction(german_uk_spread, 'German-UK'),
                'Signal': get_arbitrage_signal(german_uk_spread, 'German-UK', maturity),
                'Date': latest_date
            })
        
        if us_yield and german_yield:
            # Both yields are already stored as percentages
            us_german_spread = (us_yield - german_yield) * 100  # Convert to basis points
            opportunities.append({
                'Maturity': f'{int(maturity)}Y',
                'Trade': 'US vs German',
                'US_Yield': f'{us_yield:.2f}%',
                'German_Yield': f'{german_yield:.2f}%',
                'Spread_bp': round(abs(us_german_spread), 1),  # Keep as numeric for proper sorting
                'Direction': get_trade_direction(us_german_spread, 'US-German'),
                'Signal': get_arbitrage_signal(us_german_spread, 'US-German', maturity),
                'Date': latest_date
            })
    
    return pd.DataFrame(opportunities)

def get_trade_direction(spread_bp: float, trade_type: str) -> str:
    """
    Determine which direction the arbitrage trade should go based on spread sign.
    """
    if trade_type == 'US-UK':
        return 'Long US, Short UK' if spread_bp > 0 else 'Long UK, Short US'
    elif trade_type == 'German-UK':
        return 'Long German, Short UK' if spread_bp > 0 else 'Long UK, Short German'
    elif trade_type == 'US-German':
        return 'Long US, Short German' if spread_bp > 0 else 'Long German, Short US'
    else:
        return 'Long Higher, Short Lower' if spread_bp > 0 else 'Long Lower, Short Higher'

def get_arbitrage_signal(spread_bp: float, trade_type: str, maturity: float) -> str:
    """
    Determine arbitrage signal based on spread levels and historical norms.
    """
    abs_spread = abs(spread_bp)
    
    # Different thresholds for different maturity buckets
    if maturity <= 2:
        # Short-term: policy sensitive
        if abs_spread > 50:
            return "🔴 EXTREME"
        elif abs_spread > 25:
            return "🟡 OPPORTUNITY"
        else:
            return "🟢 NORMAL"
    elif maturity <= 10:
        # Medium-term: benchmark
        if abs_spread > 75:
            return "🔴 EXTREME"
        elif abs_spread > 35:
            return "🟡 OPPORTUNITY"
        else:
            return "🟢 NORMAL"
    else:
        # Long-term: pension/LDI sensitive
        if abs_spread > 100:
            return "🔴 EXTREME"
        elif abs_spread > 50:
            return "🟡 OPPORTUNITY"
        else:
            return "🟢 NORMAL"

def create_policy_rate_divergence_chart(us_fed_funds_df: pd.DataFrame,
                                       uk_bank_rate_df: pd.DataFrame):
    """
    Chart showing central bank policy rate divergence between US and UK.
    Key driver of short-term yield spreads and FX moves.
    
    Note: German central bank rate data not yet available in database.
    """
    if us_fed_funds_df.empty and uk_bank_rate_df.empty:
        return None
    
    fig = go.Figure()
    
    if not us_fed_funds_df.empty:
        us_sorted = us_fed_funds_df.sort_values('date')
        
        # US Fed funds data should have 'effective_rate' column
        # From schema: daily_federal_funds_rate.effective_rate
        rate_column = None
        for col in ['effective_rate', 'rate']:
            if col in us_sorted.columns:
                rate_column = col
                break
        
        if rate_column:
            fig.add_trace(go.Scatter(
                x=us_sorted['date'],
                y=us_sorted[rate_column],
                mode='lines',
                name='Fed Funds Rate',
                line=dict(color='#1f77b4', width=2),
                hovertemplate='<b>Fed Funds</b><br>Date: %{x}<br>Rate: %{y:.2f}%<extra></extra>'
            ))
    
    if not uk_bank_rate_df.empty:
        uk_sorted = uk_bank_rate_df.sort_values('date')
        
        # UK bank rate data should have 'rate' column  
        # From schema: uk_daily_bank_rate.rate
        uk_rate_col = None
        for col in ['rate', 'bank_rate']:
            if col in uk_sorted.columns:
                uk_rate_col = col
                break
        
        if uk_rate_col:
            fig.add_trace(go.Scatter(
                x=uk_sorted['date'],
                y=uk_sorted[uk_rate_col],
                mode='lines',
                name='BoE Bank Rate',
                line=dict(color='#ff7f0e', width=2),
                hovertemplate='<b>BoE Bank Rate</b><br>Date: %{x}<br>Rate: %{y:.2f}%<extra></extra>'
            ))
    
    # Calculate and show rate differential if both available
    if not us_fed_funds_df.empty and not uk_bank_rate_df.empty:
        # Find the correct rate column for US Fed funds data
        # From schema: daily_federal_funds_rate.effective_rate
        us_rate_column = None
        for col in ['effective_rate', 'rate']:
            if col in us_fed_funds_df.columns:
                us_rate_column = col
                break
        
        # Find the correct rate column for UK bank rate data
        # From schema: uk_daily_bank_rate.rate  
        uk_rate_column = None
        for col in ['rate', 'bank_rate']:
            if col in uk_bank_rate_df.columns:
                uk_rate_column = col
                break
        
        if us_rate_column and uk_rate_column:
            try:
                merged = pd.merge(
                    us_fed_funds_df[['date', us_rate_column]].rename(columns={us_rate_column: 'fed_rate'}),
                    uk_bank_rate_df[['date', uk_rate_column]].rename(columns={uk_rate_column: 'boe_rate'}),
                    on='date'
                )
                if not merged.empty:
                    merged['rate_differential'] = merged['fed_rate'] - merged['boe_rate']
                    
                    # Add secondary y-axis for differential
                    fig.add_trace(go.Scatter(
                        x=merged['date'],
                        y=merged['rate_differential'],
                        mode='lines',
                        name='Fed-BoE Differential',
                        line=dict(color='#2ca02c', width=2, dash='dash'),
                        yaxis='y2',
                        hovertemplate='<b>Rate Differential</b><br>Date: %{x}<br>Diff: %{y:.2f}pp<extra></extra>'
                    ))
            except Exception:
                # Skip differential if merge fails due to timezone or other issues
                pass
    
    fig.update_layout(
        title='Central Bank Policy Rate Divergence',
        xaxis_title='Date',
        yaxis_title='Policy Rate (%)',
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
    
    # Add secondary y-axis for differential
    fig.update_layout(
        yaxis2=dict(
            title='Rate Differential (pp)',
            overlaying='y',
            side='right'
        )
    )
    
    return fig