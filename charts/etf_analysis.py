"""
ETF Analysis Charts for UK Gilt Market Analysis Dashboard

Charts implementing ETF arbitrage strategies from the Gilt Market Analysis Guide:
- Premium/Discount Analysis
- Trading Signals
- Performance Comparison
- Cross-ETF Analysis
"""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import streamlit as st
from typing import Optional, Dict, Any

def create_etf_premium_discount_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """
    Create premium/discount analysis chart for ETF arbitrage opportunities.
    
    Based on Gilt Market Analysis Guide:
    - ETF discount >0.5%: Potential buying opportunity  
    - ETF premium >0.3%: Potential selling opportunity
    """
    if df.empty:
        return None
    
    # Create subplots: 2x2 layout
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            'Premium/Discount Over Time',
            'Current Premium/Discount by ETF', 
            'NAV vs Market Price',
            'Trading Signal Distribution'
        ),
        specs=[[{"secondary_y": False}, {"secondary_y": False}],
               [{"secondary_y": True}, {"type": "pie"}]]
    )
    
    # Chart 1: Premium/Discount time series
    for etf in df['etf_ticker'].unique():
        etf_data = df[df['etf_ticker'] == etf].sort_values('date')
        if not etf_data.empty and 'premium_discount_pct' in etf_data.columns:
            fig.add_trace(
                go.Scatter(
                    x=etf_data['date'],
                    y=etf_data['premium_discount_pct'],
                    mode='lines+markers',
                    name=f'{etf} Premium/Discount',
                    line=dict(width=2),
                    hovertemplate='<b>%{fullData.name}</b><br>' +
                                'Date: %{x}<br>' +
                                'Premium/Discount: %{y:.2f}%<br>' +
                                '<extra></extra>'
                ),
                row=1, col=1
            )
    
    # Add opportunity threshold lines
    fig.add_hline(y=0.5, line_dash="dash", line_color="red", 
                  annotation_text="SELL Threshold (+0.5%)", row=1, col=1)
    fig.add_hline(y=-0.5, line_dash="dash", line_color="green", 
                  annotation_text="BUY Threshold (-0.5%)", row=1, col=1)
    fig.add_hline(y=0, line_color="gray", line_width=1, row=1, col=1)
    
    # Chart 2: Current premium/discount by ETF (bar chart)
    latest_data = df.groupby('etf_ticker').last().reset_index()
    if not latest_data.empty and 'premium_discount_pct' in latest_data.columns:
        colors = ['red' if x > 0.5 else 'green' if x < -0.5 else 'blue' 
                 for x in latest_data['premium_discount_pct']]
        
        fig.add_trace(
            go.Bar(
                x=latest_data['etf_ticker'],
                y=latest_data['premium_discount_pct'],
                name='Current Premium/Discount',
                marker_color=colors,
                hovertemplate='<b>%{x}</b><br>' +
                            'Premium/Discount: %{y:.2f}%<br>' +
                            '<extra></extra>'
            ),
            row=1, col=2
        )
    
    # Chart 3: NAV vs Market Price scatter
    if 'nav' in latest_data.columns and 'current_market_price' in latest_data.columns:
        fig.add_trace(
            go.Scatter(
                x=latest_data['nav'],
                y=latest_data['current_market_price'],
                mode='markers+text',
                text=latest_data['etf_ticker'],
                textposition="top center",
                name='NAV vs Market Price',
                marker=dict(size=12, color=colors),
                hovertemplate='<b>%{text}</b><br>' +
                            'NAV: £%{x:.3f}<br>' +
                            'Market Price: £%{y:.3f}<br>' +
                            '<extra></extra>'
            ),
            row=2, col=1
        )
        
        # Add perfect correlation line (y=x)
        min_val = min(latest_data['nav'].min(), latest_data['current_market_price'].min())
        max_val = max(latest_data['nav'].max(), latest_data['current_market_price'].max())
        fig.add_trace(
            go.Scatter(
                x=[min_val, max_val],
                y=[min_val, max_val],
                mode='lines',
                name='Perfect NAV=Price',
                line=dict(dash='dash', color='gray'),
                showlegend=False
            ),
            row=2, col=1
        )
    
    # Chart 4: Trading signal distribution
    if 'premium_discount_pct' in latest_data.columns:
        signal_counts = pd.cut(
            latest_data['premium_discount_pct'],
            bins=[-np.inf, -0.5, 0.5, np.inf],
            labels=['BUY (Discount)', 'HOLD (Fair)', 'SELL (Premium)']
        ).value_counts()
        
        fig.add_trace(
            go.Pie(
                labels=signal_counts.index,
                values=signal_counts.values,
                name="Trading Signals",
                marker_colors=['green', 'blue', 'red'],
                hovertemplate='<b>%{label}</b><br>' +
                            'Count: %{value}<br>' +
                            'Percentage: %{percent}<br>' +
                            '<extra></extra>'
            ),
            row=2, col=2
        )
    
    # Update layout
    fig.update_layout(
        height=700,
        title_text="<b>ETF Premium/Discount Analysis - Arbitrage Opportunities</b>",
        title_x=0.5,
        showlegend=True,
        hovermode='closest'
    )
    
    # Update axes
    fig.update_xaxes(title_text="Date", row=1, col=1)
    fig.update_yaxes(title_text="Premium/Discount (%)", row=1, col=1)
    fig.update_xaxes(title_text="ETF Ticker", row=1, col=2)
    fig.update_yaxes(title_text="Premium/Discount (%)", row=1, col=2)
    fig.update_xaxes(title_text="NAV (£)", row=2, col=1)
    fig.update_yaxes(title_text="Market Price (£)", row=2, col=1)
    
    return fig

def create_etf_performance_comparison_chart(nav_data: pd.DataFrame, price_data: pd.DataFrame = None) -> Optional[go.Figure]:
    """Create comprehensive ETF performance comparison chart."""
    if nav_data.empty:
        return None
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            'Normalized Performance (NAV)',
            'Volume Analysis (if available)',
            'Correlation Matrix',
            'Risk-Return Analysis'
        ),
        specs=[[{"secondary_y": False}, {"secondary_y": False}],
               [{"type": "heatmap"}, {"secondary_y": False}]]
    )
    
    # Chart 1: Normalized performance comparison
    etf_performance = {}
    for etf in nav_data['etf_ticker'].unique():
        etf_data = nav_data[nav_data['etf_ticker'] == etf].sort_values('date')
        if len(etf_data) > 1:
            # Normalize to 100 at start
            etf_data = etf_data.copy()
            etf_data['normalized_nav'] = (etf_data['nav'] / etf_data['nav'].iloc[0]) * 100
            etf_performance[etf] = etf_data
            
            fig.add_trace(
                go.Scatter(
                    x=etf_data['date'],
                    y=etf_data['normalized_nav'],
                    mode='lines',
                    name=f'{etf} Performance',
                    line=dict(width=2),
                    hovertemplate='<b>%{fullData.name}</b><br>' +
                                'Date: %{x}<br>' +
                                'Performance: %{y:.1f}<br>' +
                                '<extra></extra>'
                ),
                row=1, col=1
            )
    
    # Chart 2: Volume analysis (if price data available)
    if price_data is not None and not price_data.empty:
        # Placeholder for volume analysis
        fig.add_annotation(
            text="Volume data not available<br>in current dataset",
            xref="x domain", yref="y domain",
            x=0.5, y=0.5, showarrow=False,
            row=1, col=2
        )
    else:
        fig.add_annotation(
            text="Price data required<br>for volume analysis",
            xref="x domain", yref="y domain", 
            x=0.5, y=0.5, showarrow=False,
            row=1, col=2
        )
    
    # Chart 3: Correlation matrix
    if len(etf_performance) > 1:
        # Calculate returns correlation
        returns_data = {}
        for etf, data in etf_performance.items():
            if len(data) > 1:
                returns_data[etf] = data['nav'].pct_change().dropna()
        
        if len(returns_data) > 1:
            returns_df = pd.DataFrame(returns_data)
            corr_matrix = returns_df.corr()
            
            fig.add_trace(
                go.Heatmap(
                    z=corr_matrix.values,
                    x=corr_matrix.columns,
                    y=corr_matrix.index,
                    colorscale='RdBu',
                    zmid=0,
                    name='Correlation',
                    hovertemplate='<b>%{x} vs %{y}</b><br>' +
                                'Correlation: %{z:.3f}<br>' +
                                '<extra></extra>'
                ),
                row=2, col=1
            )
    
    # Chart 4: Risk-Return analysis
    risk_return_data = []
    for etf, data in etf_performance.items():
        if len(data) > 1:
            returns = data['nav'].pct_change().dropna()
            if len(returns) > 0:
                risk_return_data.append({
                    'etf': etf,
                    'return': returns.mean() * 252 * 100,  # Annualized return %
                    'risk': returns.std() * np.sqrt(252) * 100  # Annualized volatility %
                })
    
    if risk_return_data:
        rr_df = pd.DataFrame(risk_return_data)
        fig.add_trace(
            go.Scatter(
                x=rr_df['risk'],
                y=rr_df['return'],
                mode='markers+text',
                text=rr_df['etf'],
                textposition="top center",
                name='Risk-Return',
                marker=dict(size=12),
                hovertemplate='<b>%{text}</b><br>' +
                            'Risk (Volatility): %{x:.1f}%<br>' +
                            'Return (Annualized): %{y:.1f}%<br>' +
                            '<extra></extra>'
            ),
            row=2, col=2
        )
    
    # Update layout
    fig.update_layout(
        height=700,
        title_text="<b>ETF Performance & Risk Analysis</b>",
        title_x=0.5,
        showlegend=True
    )
    
    # Update axes
    fig.update_xaxes(title_text="Date", row=1, col=1)
    fig.update_yaxes(title_text="Normalized Performance", row=1, col=1)
    fig.update_xaxes(title_text="Risk (Volatility %)", row=2, col=2)
    fig.update_yaxes(title_text="Return (Annualized %)", row=2, col=2)
    
    return fig

def create_etf_arbitrage_opportunities_table(df: pd.DataFrame) -> Optional[pd.DataFrame]:
    """Create formatted table showing ETF arbitrage opportunities."""
    if df.empty:
        return None
    
    # Format the data for display
    display_df = df.copy()
    
    # Format columns
    if 'premium_discount_pct' in display_df.columns:
        display_df['Premium/Discount'] = display_df['premium_discount_pct'].apply(lambda x: f"{x:.2f}%")
    
    if 'latest_nav' in display_df.columns:
        display_df['NAV'] = display_df['latest_nav'].apply(lambda x: f"£{x:.3f}")
    
    if 'latest_market_price' in display_df.columns:
        display_df['Market Price'] = display_df['latest_market_price'].apply(lambda x: f"£{x:.3f}" if pd.notna(x) else "N/A")
    
    if 'latest_date' in display_df.columns:
        display_df['Last Updated'] = display_df['latest_date'].dt.strftime('%Y-%m-%d')
    
    # Select and rename columns for display
    columns_to_show = {
        'etf_ticker': 'ETF',
        'NAV': 'NAV',
        'Market Price': 'Market Price', 
        'Premium/Discount': 'Premium/Discount',
        'trading_signal': 'Signal',
        'opportunity_level': 'Opportunity',
        'Last Updated': 'Last Updated'
    }
    
    # Filter to only columns that exist
    available_columns = {k: v for k, v in columns_to_show.items() if k in display_df.columns}
    
    result_df = display_df[list(available_columns.keys())].rename(columns=available_columns)
    
    return result_df

def create_etf_summary_metrics(latest_data: pd.DataFrame) -> Dict[str, Any]:
    """Create summary metrics for ETF dashboard."""
    if latest_data.empty:
        return {}
    
    metrics = {}
    
    # Count ETFs by trading signal
    if 'premium_discount_pct' in latest_data.columns:
        buy_opportunities = len(latest_data[latest_data['premium_discount_pct'] < -0.5])
        sell_opportunities = len(latest_data[latest_data['premium_discount_pct'] > 0.5])
        fair_value = len(latest_data[
            (latest_data['premium_discount_pct'] >= -0.5) & 
            (latest_data['premium_discount_pct'] <= 0.5)
        ])
        
        metrics.update({
            'buy_opportunities': buy_opportunities,
            'sell_opportunities': sell_opportunities,
            'fair_value_etfs': fair_value,
            'total_etfs': len(latest_data)
        })
    
    # Average premium/discount
    if 'premium_discount_pct' in latest_data.columns:
        avg_premium_discount = latest_data['premium_discount_pct'].mean()
        metrics['avg_premium_discount'] = avg_premium_discount
    
    # Data freshness
    if 'latest_nav_date' in latest_data.columns:
        latest_update = latest_data['latest_nav_date'].max()
        metrics['latest_update'] = latest_update
    
    return metrics

def create_etf_trading_signals_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create detailed trading signals chart based on Guide thresholds."""
    if df.empty or 'premium_discount_pct' not in df.columns:
        return None
    
    latest_data = df.groupby('etf_ticker').last().reset_index()
    
    # Create signal categories based on Guide
    def get_signal_category(pct):
        if pct > 0.5:
            return 'SELL - Premium > 0.5%'
        elif pct < -0.5:
            return 'BUY - Discount > 0.5%'
        elif pct > 0.3:
            return 'WATCH - Minor Premium'
        elif pct < -0.3:
            return 'WATCH - Minor Discount'
        else:
            return 'HOLD - Fair Value'
    
    latest_data['signal_category'] = latest_data['premium_discount_pct'].apply(get_signal_category)
    latest_data['abs_premium_discount'] = latest_data['premium_discount_pct'].abs()
    
    # Color mapping
    color_map = {
        'SELL - Premium > 0.5%': '#FF4B4B',      # Red
        'BUY - Discount > 0.5%': '#00CC88',      # Green  
        'WATCH - Minor Premium': '#FF8C00',      # Orange
        'WATCH - Minor Discount': '#1E90FF',     # Blue
        'HOLD - Fair Value': '#808080'           # Gray
    }
    
    fig = go.Figure()
    
    # Add bars colored by signal
    for signal in latest_data['signal_category'].unique():
        signal_data = latest_data[latest_data['signal_category'] == signal]
        
        fig.add_trace(
            go.Bar(
                x=signal_data['etf_ticker'],
                y=signal_data['premium_discount_pct'],
                name=signal,
                marker_color=color_map.get(signal, '#808080'),
                hovertemplate='<b>%{x}</b><br>' +
                            'Premium/Discount: %{y:.2f}%<br>' +
                            'Signal: ' + signal + '<br>' +
                            '<extra></extra>'
            )
        )
    
    # Add threshold lines from Guide
    fig.add_hline(y=0.5, line_dash="dash", line_color="red", line_width=2,
                  annotation_text="SELL Threshold (+0.5%)")
    fig.add_hline(y=-0.5, line_dash="dash", line_color="green", line_width=2,
                  annotation_text="BUY Threshold (-0.5%)")
    fig.add_hline(y=0.3, line_dash="dot", line_color="orange", line_width=1,
                  annotation_text="Watch Premium (+0.3%)")
    fig.add_hline(y=-0.3, line_dash="dot", line_color="blue", line_width=1,
                  annotation_text="Watch Discount (-0.3%)")
    fig.add_hline(y=0, line_color="gray", line_width=1)
    
    fig.update_layout(
        title="<b>ETF Trading Signals - Based on Gilt Market Analysis Guide</b>",
        title_x=0.5,
        xaxis_title="ETF Ticker",
        yaxis_title="Premium/Discount (%)",
        height=500,
        showlegend=True,
        hovermode='closest'
    )
    
    return fig

def create_cross_etf_analysis_chart(nav_data: pd.DataFrame) -> Optional[go.Figure]:
    """
    Create cross-ETF analysis comparing nominal vs index-linked gilts.
    
    Based on Guide strategy: "Cross-ETF Analysis (nominal vs index-linked)"
    """
    if nav_data.empty:
        return None
    
    # Group ETFs by type (this would need ETF metadata)
    nominal_etfs = ['IGLT', 'VGOV']  # Nominal gilt ETFs
    index_linked_etfs = ['INXG']     # Index-linked gilt ETFs
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            'Nominal vs Index-Linked Performance',
            'Implied Breakeven Inflation',
            'Relative Performance Ratio',
            'Sector Rotation Signals'
        )
    )
    
    # Chart 1: Performance comparison
    nominal_data = nav_data[nav_data['etf_ticker'].isin(nominal_etfs)]
    index_linked_data = nav_data[nav_data['etf_ticker'].isin(index_linked_etfs)]
    
    for etf in nominal_etfs:
        etf_data = nominal_data[nominal_data['etf_ticker'] == etf].sort_values('date')
        if not etf_data.empty:
            fig.add_trace(
                go.Scatter(
                    x=etf_data['date'],
                    y=etf_data['nav'],
                    mode='lines',
                    name=f'{etf} (Nominal)',
                    line=dict(dash='solid')
                ),
                row=1, col=1
            )
    
    for etf in index_linked_etfs:
        etf_data = index_linked_data[index_linked_data['etf_ticker'] == etf].sort_values('date')
        if not etf_data.empty:
            fig.add_trace(
                go.Scatter(
                    x=etf_data['date'],
                    y=etf_data['nav'],
                    mode='lines', 
                    name=f'{etf} (Index-Linked)',
                    line=dict(dash='dash')
                ),
                row=1, col=1
            )
    
    # Add placeholder annotations for other charts
    fig.add_annotation(
        text="Breakeven inflation analysis<br>requires yield curve data",
        xref="x domain", yref="y domain",
        x=0.5, y=0.5, showarrow=False,
        row=1, col=2
    )
    
    fig.add_annotation(
        text="Relative performance<br>IGLT/INXG ratio",
        xref="x domain", yref="y domain",
        x=0.5, y=0.5, showarrow=False,
        row=2, col=1
    )
    
    fig.add_annotation(
        text="Sector rotation signals<br>based on relative flows",
        xref="x domain", yref="y domain", 
        x=0.5, y=0.5, showarrow=False,
        row=2, col=2
    )
    
    fig.update_layout(
        height=600,
        title_text="<b>Cross-ETF Analysis: Nominal vs Index-Linked Gilts</b>",
        title_x=0.5
    )
    
    fig.update_xaxes(title_text="Date", row=1, col=1)
    fig.update_yaxes(title_text="NAV (£)", row=1, col=1)
    
    return fig