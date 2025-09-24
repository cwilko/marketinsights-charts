"""
UK economic indicators chart components.
"""
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import streamlit as st
from config import CHART_THEME, PRIMARY_COLOR, SECONDARY_COLOR

def create_uk_cpi_chart(df: pd.DataFrame):
    """Create UK Consumer Price Index chart."""
    if df.empty:
        return None
    
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=('UK Consumer Price Index (CPIH)', 'UK Inflation Rate (Year-over-Year)'),
        vertical_spacing=0.15
    )
    
    # CPI Index value
    fig.add_trace(
        go.Scatter(
            x=df['date'],
            y=df['cpi_value'],
            mode='lines',
            name='CPIH Index',
            line=dict(color=PRIMARY_COLOR, width=2),
        ),
        row=1, col=1
    )
    
    # Inflation rate (if available)
    if 'year_over_year_change' in df.columns and df['year_over_year_change'].notna().any():
        fig.add_trace(
            go.Scatter(
                x=df['date'],
                y=df['year_over_year_change'],
                mode='lines',
                name='YoY Change (%)',
                line=dict(color=SECONDARY_COLOR, width=2),
            ),
            row=2, col=1
        )
        
        # Add horizontal line at 2% (BoE target)
        fig.add_hline(
            y=2.0, 
            line_dash="dash", 
            line_color="red",
            annotation_text="BoE Target (2%)",
            annotation_position="bottom right",
            row=2, col=1
        )
    
    fig.update_layout(
        height=600,
        title="UK Consumer Price Index & Inflation",
        template=CHART_THEME,
        showlegend=True
    )
    
    fig.update_xaxes(title_text="Date")
    fig.update_yaxes(title_text="Index Value", row=1, col=1)
    fig.update_yaxes(title_text="Inflation Rate (%)", row=2, col=1)
    
    return fig

def create_uk_unemployment_chart(df: pd.DataFrame):
    """Create UK unemployment rate chart."""
    if df.empty:
        return None
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Scatter(
            x=df['date'],
            y=df['unemployment_rate'],
            mode='lines+markers',
            name='UK Unemployment Rate',
            line=dict(color=PRIMARY_COLOR, width=2),
            marker=dict(size=4)
        )
    )
    
    fig.update_layout(
        title="UK Unemployment Rate",
        xaxis_title="Date",
        yaxis_title="Unemployment Rate (%)",
        template=CHART_THEME,
        height=400
    )
    
    return fig

def create_uk_gdp_chart(df: pd.DataFrame):
    """Create UK GDP chart."""
    if df.empty:
        return None
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Scatter(
            x=df['date'],
            y=df['gdp_index'],
            mode='lines',
            name='UK GDP Index',
            line=dict(color=PRIMARY_COLOR, width=2),
            fill='tonexty'
        )
    )
    
    fig.update_layout(
        title="UK Gross Domestic Product (Monthly Index)",
        xaxis_title="Date",
        yaxis_title="GDP Index",
        template=CHART_THEME,
        height=400
    )
    
    return fig

def create_uk_bank_rate_chart(df: pd.DataFrame):
    """Create UK Bank Rate chart."""
    if df.empty:
        return None
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Scatter(
            x=df['date'],
            y=df['bank_rate'],
            mode='lines+markers',
            name='UK Bank Rate',
            line=dict(color=PRIMARY_COLOR, width=2),
            marker=dict(size=4)
        )
    )
    
    fig.update_layout(
        title="UK Bank Rate (Bank of England)",
        xaxis_title="Date",
        yaxis_title="Interest Rate (%)",
        template=CHART_THEME,
        height=400
    )
    
    return fig


def create_boe_yield_curves_comprehensive(df: pd.DataFrame):
    """Create comprehensive BoE yield curves with all 4 types on same chart."""
    if df.empty:
        return None
    
    # Get the most recent date's yields
    latest_date = df['date'].max()
    latest_yields = df[df['date'] == latest_date].copy()
    
    if latest_yields.empty:
        return None
    
    fig = go.Figure()
    
    # Define colors for each yield type
    yield_type_colors = {
        'nominal': PRIMARY_COLOR,        # Blue
        'real': SECONDARY_COLOR,         # Orange/secondary color
        'inflation': '#FF6B6B',          # Red
        'ois': '#4ECDC4'                 # Teal/green
    }
    
    # Plot each yield type as a separate line
    for yield_type in ['nominal', 'real', 'inflation', 'ois']:
        type_data = latest_yields[latest_yields['yield_type'] == yield_type].copy()
        if not type_data.empty:
            type_data = type_data.sort_values('maturity_years')
            
            fig.add_trace(
                go.Scatter(
                    x=type_data['maturity_years'],
                    y=type_data['yield_rate'] * 100,  # Convert decimal to percentage
                    mode='lines+markers',
                    name=f'{yield_type.title()} Yields',
                    line=dict(color=yield_type_colors[yield_type], width=2.5),
                    marker=dict(size=6)
                )
            )
    
    fig.update_layout(
        title=f"UK Yield Curves (All Types) - {latest_date.strftime('%Y-%m-%d')}",
        xaxis_title="Maturity (Years)",
        yaxis_title="Yield Rate (%)",
        template=CHART_THEME,
        height=500,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    # Set logarithmic scale for x-axis to better show short and long maturities
    fig.update_xaxes(type="log", dtick=1)
    
    return fig

def create_boe_yield_curve_single_type(df: pd.DataFrame, yield_type: str = 'nominal'):
    """Create yield curve for a single type with comprehensive maturity range."""
    if df.empty:
        return None
    
    # Get the most recent date's yields for the specified type
    latest_date = df['date'].max()
    latest_yields = df[
        (df['date'] == latest_date) & 
        (df['yield_type'] == yield_type)
    ].copy()
    
    if latest_yields.empty:
        return None
    
    latest_yields = latest_yields.sort_values('maturity_years')
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Scatter(
            x=latest_yields['maturity_years'],
            y=latest_yields['yield_rate'] * 100,  # Convert decimal to percentage
            mode='lines+markers',
            name=f'{yield_type.title()} Yield Curve',
            line=dict(color=PRIMARY_COLOR, width=3),
            marker=dict(size=6)
        )
    )
    
    fig.update_layout(
        title=f"UK {yield_type.title()} Yield Curve - {latest_date.strftime('%Y-%m-%d')}",
        xaxis_title="Maturity (Years)",
        yaxis_title="Yield Rate (%)",
        template=CHART_THEME,
        height=400
    )
    
    # Show key maturities on x-axis
    key_maturities = [0.5, 1, 2, 5, 10, 20, 30, 50]
    available_maturities = latest_yields['maturity_years'].unique()
    tick_vals = [m for m in key_maturities if m in available_maturities]
    
    if tick_vals:
        fig.update_xaxes(
            tickmode='array', 
            tickvals=tick_vals,
            ticktext=[f'{int(m)}Y' if m >= 1 else f'{int(m*12)}M' for m in tick_vals]
        )
    
    return fig

def create_boe_historical_yields_chart(df: pd.DataFrame, yield_type: str = 'nominal', selected_maturities=None):
    """Create historical BoE yields chart for specific type and maturities."""
    if df.empty:
        return None
    
    # Filter by yield type
    type_data = df[df['yield_type'] == yield_type].copy()
    if type_data.empty:
        return None
    
    # Default maturities if none selected
    if selected_maturities is None:
        selected_maturities = [2, 5, 10, 20, 30]
    
    fig = go.Figure()
    
    colors = [PRIMARY_COLOR, SECONDARY_COLOR, '#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7']
    
    for i, maturity in enumerate(selected_maturities):
        maturity_data = type_data[type_data['maturity_years'] == maturity].copy()
        if not maturity_data.empty:
            color = colors[i % len(colors)]
            maturity_label = f'{int(maturity)}Y' if maturity >= 1 else f'{int(maturity*12)}M'
            
            fig.add_trace(
                go.Scatter(
                    x=maturity_data['date'],
                    y=maturity_data['yield_rate'] * 100,  # Convert decimal to percentage
                    mode='lines',
                    name=f'{maturity_label} {yield_type.title()}',
                    line=dict(color=color, width=2)
                )
            )
    
    fig.update_layout(
        title=f"UK {yield_type.title()} Yields - Historical Trends",
        xaxis_title="Date",
        yaxis_title="Yield Rate (%)",
        template=CHART_THEME,
        height=400,
        legend=dict(x=0, y=1)
    )
    
    return fig


def create_ftse_100_chart(df: pd.DataFrame):
    """Create FTSE 100 index chart."""
    if df.empty:
        return None
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Scatter(
            x=df['date'],
            y=df['close_price'],
            mode='lines',
            name='FTSE 100',
            line=dict(color=PRIMARY_COLOR, width=2),
            fill='tonexty'
        )
    )
    
    fig.update_layout(
        title="FTSE 100 Index",
        xaxis_title="Date",
        yaxis_title="Index Value",
        template=CHART_THEME,
        height=400
    )
    
    return fig

def create_uk_summary_metrics(uk_data: dict):
    """Create UK summary metrics display."""
    if not uk_data:
        st.warning("No UK data available for metrics display")
        return
    
    # Create columns for metrics
    col1, col2, col3, col4 = st.columns(4)
    
    # UK Bank Rate
    if 'uk_bank_rate' in uk_data:
        with col1:
            rate = uk_data['uk_bank_rate']['value']
            date = uk_data['uk_bank_rate']['date']
            st.metric(
                label="🏦 UK Bank Rate", 
                value=f"{rate:.2f}%",
                help=f"Bank of England base rate as of {date}"
            )
    
    # UK CPI
    if 'uk_cpi' in uk_data:
        with col2:
            cpi = uk_data['uk_cpi']['value']
            date = uk_data['uk_cpi']['date']
            st.metric(
                label="📊 UK CPI (CPIH)", 
                value=f"{cpi:.1f}",
                help=f"Consumer Price Index as of {date}"
            )
    
    # UK Unemployment
    if 'uk_unemployment' in uk_data:
        with col3:
            unemployment = uk_data['uk_unemployment']['value']
            date = uk_data['uk_unemployment']['date']
            st.metric(
                label="👥 UK Unemployment", 
                value=f"{unemployment:.1f}%",
                help=f"Unemployment rate as of {date}"
            )
    
    # FTSE 100
    if 'ftse_100' in uk_data:
        with col4:
            ftse = uk_data['ftse_100']['value']
            date = uk_data['ftse_100']['date']
            st.metric(
                label="📈 FTSE 100", 
                value=f"{ftse:,.0f}",
                help=f"FTSE 100 index as of {date}"
            )


def create_gilt_market_prices_chart(df: pd.DataFrame):
    """Create gilt market prices chart with YTM analysis."""
    if df.empty:
        return None
    
    # Get the most recent scraping date
    latest_date = df['scraped_date'].max()
    latest_data = df[df['scraped_date'] == latest_date].copy()
    
    if latest_data.empty:
        return None
    
    # Sort by years to maturity for better visualization
    latest_data = latest_data.sort_values('years_to_maturity')
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            'Gilt Yield Curve (Real-time Broker Prices)',
            'Clean vs Dirty Prices',
            'After-Tax vs Pre-Tax YTM',
            'Yield vs Maturity Scatter'
        ),
        specs=[[{"secondary_y": False}, {"secondary_y": False}],
               [{"secondary_y": False}, {"secondary_y": False}]],
        vertical_spacing=0.12,
        horizontal_spacing=0.10
    )
    
    # 1. Yield curve (YTM vs maturity)
    # Create custom hover text with bond identifiers
    hover_text_yield = []
    for _, bond in latest_data.iterrows():
        bond_name = bond['bond_name'][:30]  # Truncate long names
        
        # Add bond identifiers if available
        isin = bond.get('isin', '')
        short_code = bond.get('short_code', '')
        combined_id = bond.get('combined_id', '')
        
        hover_info = f"<b>{bond_name}</b><br>Maturity: {bond['years_to_maturity']:.1f} years<br>YTM: {bond['ytm']*100:.2f}%"
        
        # Add identifier information if available
        if combined_id:
            hover_info += f"<br>ID: {combined_id}"
        elif isin and short_code:
            hover_info += f"<br>ISIN: {isin}<br>Code: {short_code}"
        elif isin:
            hover_info += f"<br>ISIN: {isin}"
        elif short_code:
            hover_info += f"<br>Code: {short_code}"
            
        hover_text_yield.append(hover_info)
    
    fig.add_trace(
        go.Scatter(
            x=latest_data['years_to_maturity'],
            y=latest_data['ytm'] * 100,  # Convert to percentage
            mode='lines+markers',
            name='Gilt Yield Curve',
            line=dict(color=PRIMARY_COLOR, width=3),
            marker=dict(size=6),
            text=hover_text_yield,
            hovertemplate='%{text}<extra></extra>'
        ),
        row=1, col=1
    )
    
    # 2. Clean vs Dirty prices
    # Create hover text for clean prices
    hover_text_clean = []
    for _, bond in latest_data.iterrows():
        bond_name = bond['bond_name'][:30]
        
        # Add bond identifiers if available
        isin = bond.get('isin', '')
        short_code = bond.get('short_code', '')
        combined_id = bond.get('combined_id', '')
        
        hover_info = f"<b>{bond_name}</b><br>Maturity: {bond['years_to_maturity']:.1f} years<br>Clean Price: £{bond['clean_price']:.2f}"
        
        # Add identifier information if available
        if combined_id:
            hover_info += f"<br>ID: {combined_id}"
        elif isin and short_code:
            hover_info += f"<br>ISIN: {isin}<br>Code: {short_code}"
        elif isin:
            hover_info += f"<br>ISIN: {isin}"
        elif short_code:
            hover_info += f"<br>Code: {short_code}"
            
        hover_text_clean.append(hover_info)
    
    # Create hover text for dirty prices
    hover_text_dirty = []
    for _, bond in latest_data.iterrows():
        bond_name = bond['bond_name'][:30]
        
        # Add bond identifiers if available
        isin = bond.get('isin', '')
        short_code = bond.get('short_code', '')
        combined_id = bond.get('combined_id', '')
        
        hover_info = f"<b>{bond_name}</b><br>Maturity: {bond['years_to_maturity']:.1f} years<br>Dirty Price: £{bond['dirty_price']:.2f}"
        
        # Add identifier information if available
        if combined_id:
            hover_info += f"<br>ID: {combined_id}"
        elif isin and short_code:
            hover_info += f"<br>ISIN: {isin}<br>Code: {short_code}"
        elif isin:
            hover_info += f"<br>ISIN: {isin}"
        elif short_code:
            hover_info += f"<br>Code: {short_code}"
            
        hover_text_dirty.append(hover_info)
    
    fig.add_trace(
        go.Scatter(
            x=latest_data['years_to_maturity'],
            y=latest_data['clean_price'],
            mode='markers',
            name='Clean Price',
            marker=dict(color=PRIMARY_COLOR, size=8, symbol='circle'),
            text=hover_text_clean,
            hovertemplate='%{text}<extra></extra>'
        ),
        row=1, col=2
    )
    
    fig.add_trace(
        go.Scatter(
            x=latest_data['years_to_maturity'],
            y=latest_data['dirty_price'],
            mode='markers',
            name='Dirty Price',
            marker=dict(color=SECONDARY_COLOR, size=8, symbol='diamond'),
            text=hover_text_dirty,
            hovertemplate='%{text}<extra></extra>'
        ),
        row=1, col=2
    )
    
    # 3. After-tax vs pre-tax YTM
    # Create hover text for tax impact
    hover_text_tax = []
    for _, bond in latest_data.iterrows():
        bond_name = bond['bond_name'][:30]
        
        # Add bond identifiers if available
        isin = bond.get('isin', '')
        short_code = bond.get('short_code', '')
        combined_id = bond.get('combined_id', '')
        
        hover_info = f"<b>{bond_name}</b><br>Pre-tax YTM: {bond['ytm']*100:.2f}%<br>After-tax YTM: {bond['after_tax_ytm']*100:.2f}%"
        
        # Add identifier information if available
        if combined_id:
            hover_info += f"<br>ID: {combined_id}"
        elif isin and short_code:
            hover_info += f"<br>ISIN: {isin}<br>Code: {short_code}"
        elif isin:
            hover_info += f"<br>ISIN: {isin}"
        elif short_code:
            hover_info += f"<br>Code: {short_code}"
            
        hover_text_tax.append(hover_info)
    
    fig.add_trace(
        go.Scatter(
            x=latest_data['ytm'] * 100,
            y=latest_data['after_tax_ytm'] * 100,
            mode='markers',
            name='Tax Impact',
            marker=dict(
                color=latest_data['years_to_maturity'], 
                colorscale='Viridis',
                size=10,
                showscale=True,
                colorbar=dict(title="Years to Maturity", x=0.48, len=0.4)
            ),
            text=hover_text_tax,
            hovertemplate='%{text}<extra></extra>'
        ),
        row=2, col=1
    )
    
    # Add diagonal line for reference (pre-tax = after-tax)
    max_ytm = max(latest_data['ytm'].max(), latest_data['after_tax_ytm'].max()) * 100
    fig.add_shape(
        type="line",
        x0=0, y0=0, x1=max_ytm, y1=max_ytm,
        line=dict(color="gray", width=1, dash="dash"),
        row=2, col=1
    )
    
    # 4. Yield vs maturity scatter with coupon rate coloring
    # Create hover text for coupon scatter
    hover_text_coupon = []
    for _, bond in latest_data.iterrows():
        bond_name = bond['bond_name'][:30]
        
        # Add bond identifiers if available
        isin = bond.get('isin', '')
        short_code = bond.get('short_code', '')
        combined_id = bond.get('combined_id', '')
        
        hover_info = f"<b>{bond_name}</b><br>Maturity: {bond['years_to_maturity']:.1f} years<br>YTM: {bond['ytm']*100:.2f}%<br>Coupon: {bond['coupon_rate']*100:.2f}%"
        
        # Add identifier information if available
        if combined_id:
            hover_info += f"<br>ID: {combined_id}"
        elif isin and short_code:
            hover_info += f"<br>ISIN: {isin}<br>Code: {short_code}"
        elif isin:
            hover_info += f"<br>ISIN: {isin}"
        elif short_code:
            hover_info += f"<br>Code: {short_code}"
            
        hover_text_coupon.append(hover_info)
    
    fig.add_trace(
        go.Scatter(
            x=latest_data['years_to_maturity'],
            y=latest_data['ytm'] * 100,
            mode='markers',
            name='Coupon Rate',
            marker=dict(
                color=latest_data['coupon_rate'] * 100,
                colorscale='RdYlBu_r',
                size=12,
                showscale=True,
                colorbar=dict(title="Coupon Rate (%)", x=1.02, len=0.4)
            ),
            text=hover_text_coupon,
            hovertemplate='%{text}<extra></extra>'
        ),
        row=2, col=2
    )
    
    fig.update_layout(
        height=800,
        title=f"UK Gilt Market Analysis - Real-time Broker Prices ({latest_date.strftime('%Y-%m-%d')})",
        template=CHART_THEME,
        showlegend=True,
        legend=dict(x=0.02, y=0.98)
    )
    
    # Update axis labels
    fig.update_xaxes(title_text="Years to Maturity", row=1, col=1)
    fig.update_yaxes(title_text="YTM (%)", row=1, col=1)
    
    fig.update_xaxes(title_text="Years to Maturity", row=1, col=2)
    fig.update_yaxes(title_text="Price (£)", row=1, col=2)
    
    fig.update_xaxes(title_text="Pre-tax YTM (%)", row=2, col=1)
    fig.update_yaxes(title_text="After-tax YTM (%)", row=2, col=1)
    
    fig.update_xaxes(title_text="Years to Maturity", row=2, col=2)
    fig.update_yaxes(title_text="YTM (%)", row=2, col=2)
    
    return fig


def create_gilt_prices_summary_table(df: pd.DataFrame):
    """Create a summary table of recent gilt prices."""
    if df.empty:
        return None
    
    # Get the most recent scraping date
    latest_date = df['scraped_date'].max()
    latest_data = df[df['scraped_date'] == latest_date].copy()
    
    if latest_data.empty:
        return None
    
    # Sort by YTM descending to show highest yields first
    latest_data = latest_data.sort_values('ytm', ascending=False)
    
    # Select top 10 highest yielding gilts
    top_gilts = latest_data.head(10).copy()
    
    # Format data for display
    summary_data = {
        'Bond': top_gilts['bond_name'].str.slice(0, 40),  # Truncate names
        'Maturity': top_gilts['maturity_date'].dt.strftime('%Y-%m-%d'),
        'Years': top_gilts['years_to_maturity'].round(1),
        'Coupon': (top_gilts['coupon_rate'] * 100).round(2),
        'Clean Price': top_gilts['clean_price'].round(3),
        'YTM': (top_gilts['ytm'] * 100).round(2),
        'After-tax YTM': (top_gilts['after_tax_ytm'] * 100).round(2)
    }
    
    summary_df = pd.DataFrame(summary_data)
    
    return summary_df


def create_breakeven_inflation_chart(boe_df: pd.DataFrame):
    """Create breakeven inflation rates chart with trading signals."""
    if boe_df.empty:
        return None
    
    # Filter for inflation breakeven data
    breakeven_data = boe_df[boe_df['yield_type'] == 'inflation'].copy()
    
    if breakeven_data.empty:
        return None
    
    # Focus on key maturities for cleaner visualization
    key_maturities = [5.0, 10.0, 20.0, 30.0]
    breakeven_filtered = breakeven_data[breakeven_data['maturity_years'].isin(key_maturities)].copy()
    
    if breakeven_filtered.empty:
        return None
    
    fig = go.Figure()
    
    # Add breakeven lines for each maturity
    for maturity in sorted(breakeven_filtered['maturity_years'].unique()):
        maturity_data = breakeven_filtered[breakeven_filtered['maturity_years'] == maturity].sort_values('date')
        
        if not maturity_data.empty:
            fig.add_trace(
                go.Scatter(
                    x=maturity_data['date'],
                    y=maturity_data['yield_rate'] * 100,  # Convert to percentage
                    mode='lines',
                    name=f'{int(maturity)}Y Breakeven',
                    line=dict(width=2),
                    hovertemplate=f'{int(maturity)}Y Breakeven: %{{y:.2f}}%<br>Date: %{{x}}<extra></extra>'
                )
            )
    
    # Add threshold lines based on your guide
    fig.add_hline(y=3.5, line_dash="dash", line_color="red", 
                  annotation_text="RICH Threshold (>3.5%)", annotation_position="bottom right")
    fig.add_hline(y=2.0, line_dash="dash", line_color="green",
                  annotation_text="CHEAP Threshold (<2.0%)", annotation_position="top right")
    fig.add_hline(y=2.0, line_dash="dot", line_color="blue",
                  annotation_text="BoE Target (2.0%)", annotation_position="top left")
    
    # Add shaded regions for trading signals
    fig.add_hrect(y0=3.5, y1=5.0, fillcolor="red", opacity=0.1, 
                  annotation_text="SELL INFLATION PROTECTION", annotation_position="top right")
    fig.add_hrect(y0=0, y1=2.0, fillcolor="green", opacity=0.1,
                  annotation_text="BUY INFLATION PROTECTION", annotation_position="bottom right")
    
    fig.update_layout(
        title="UK Breakeven Inflation Rates - Trading Signals",
        xaxis_title="Date",
        yaxis_title="Breakeven Inflation Rate (%)",
        hovermode='x unified',
        template="plotly_white",
        height=500,
        yaxis=dict(range=[0, 5])  # Set reasonable range
    )
    
    return fig


def create_breakeven_current_levels_chart(boe_df: pd.DataFrame):
    """Create current breakeven levels bar chart with signals."""
    if boe_df.empty:
        return None
    
    # Get latest breakeven data
    latest_date = boe_df['date'].max()
    latest_breakevens = boe_df[
        (boe_df['date'] == latest_date) & 
        (boe_df['yield_type'] == 'inflation')
    ].copy()
    
    if latest_breakevens.empty:
        return None
    
    # Focus on key maturities
    key_maturities = [2.0, 5.0, 10.0, 20.0, 30.0]
    latest_filtered = latest_breakevens[latest_breakevens['maturity_years'].isin(key_maturities)].copy()
    latest_filtered = latest_filtered.sort_values('maturity_years')
    
    if latest_filtered.empty:
        return None
    
    # Calculate trading signals
    def get_signal(rate, maturity):
        if maturity == 10.0:  # 10Y is the benchmark
            if rate > 0.035:
                return "RICH", "red"
            elif rate < 0.020:
                return "CHEAP", "green"
            else:
                return "FAIR", "blue"
        else:  # Other maturities use relative thresholds
            if rate > 0.040:
                return "RICH", "red"
            elif rate < 0.015:
                return "CHEAP", "green"
            else:
                return "FAIR", "blue"
    
    signals = []
    colors = []
    for _, row in latest_filtered.iterrows():
        signal, color = get_signal(row['yield_rate'], row['maturity_years'])
        signals.append(signal)
        colors.append(color)
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Bar(
            x=[f"{int(m)}Y" for m in latest_filtered['maturity_years']],
            y=latest_filtered['yield_rate'] * 100,
            text=signals,
            textposition='auto',
            marker_color=colors,
            hovertemplate="Maturity: %{x}<br>Breakeven: %{y:.2f}%<br>Signal: %{text}<extra></extra>"
        )
    )
    
    # Add threshold lines
    fig.add_hline(y=3.5, line_dash="dash", line_color="red", 
                  annotation_text="Rich Threshold", annotation_position="bottom right")
    fig.add_hline(y=2.0, line_dash="dash", line_color="green",
                  annotation_text="Cheap Threshold", annotation_position="top right")
    fig.add_hline(y=2.0, line_dash="dot", line_color="blue",
                  annotation_text="BoE Target", annotation_position="top left")
    
    fig.update_layout(
        title=f"Current Breakeven Inflation Levels ({latest_date.strftime('%Y-%m-%d')})",
        xaxis_title="Maturity",
        yaxis_title="Breakeven Inflation Rate (%)",
        template="plotly_white",
        height=400,
        yaxis=dict(range=[0, 5]),
        showlegend=False
    )
    
    return fig


def create_breakeven_trading_opportunities(boe_df: pd.DataFrame):
    """Create table showing current trading opportunities based on breakeven levels."""
    if boe_df.empty:
        return None
    
    # Get latest breakeven data
    latest_date = boe_df['date'].max()
    latest_breakevens = boe_df[
        (boe_df['date'] == latest_date) & 
        (boe_df['yield_type'] == 'inflation')
    ].copy()
    
    if latest_breakevens.empty:
        return None
    
    # Focus on key maturities
    key_maturities = [5.0, 10.0, 20.0, 30.0]
    latest_filtered = latest_breakevens[latest_breakevens['maturity_years'].isin(key_maturities)].copy()
    latest_filtered = latest_filtered.sort_values('maturity_years')
    
    if latest_filtered.empty:
        return None
    
    # Generate trading recommendations
    opportunities = []
    
    for _, row in latest_filtered.iterrows():
        maturity = int(row['maturity_years'])
        rate = row['yield_rate'] * 100
        
        if maturity == 10:  # 10Y benchmark thresholds
            if rate > 3.5:
                signal = "🔴 RICH"
                strategy = "Buy nominal gilts, Sell index-linked"
                rationale = f"Market expects {rate:.2f}% inflation vs 2% target"
            elif rate < 2.0:
                signal = "🟢 CHEAP"  
                strategy = "Buy index-linked, Sell nominal gilts"
                rationale = f"Market expects only {rate:.2f}% inflation"
            else:
                signal = "🔵 FAIR"
                strategy = "Monitor for changes"
                rationale = f"Close to BoE target ({rate:.2f}%)"
        else:  # Other maturities
            if rate > 4.0:
                signal = "🔴 RICH"
                strategy = "Sell inflation protection"
                rationale = f"Very high {rate:.2f}% expectation"
            elif rate < 1.5:
                signal = "🟢 CHEAP"
                strategy = "Buy inflation protection" 
                rationale = f"Low {rate:.2f}% expectation"
            else:
                signal = "🔵 FAIR"
                strategy = "Hold/Monitor"
                rationale = f"Reasonable {rate:.2f}% level"
        
        opportunities.append({
            'Maturity': f"{maturity}Y",
            'Breakeven': f"{rate:.2f}%",
            'Signal': signal,
            'Strategy': strategy,
            'Rationale': rationale
        })
    
    return pd.DataFrame(opportunities)


def create_gilt_yield_comparison_chart(boe_df: pd.DataFrame, gilt_df: pd.DataFrame):
    """Compare BoE official yield curves with real-time gilt market yields."""
    if boe_df.empty or gilt_df.empty:
        return None
    
    # Get latest data for both sources
    boe_latest = boe_df['date'].max()
    boe_latest_data = boe_df[
        (boe_df['date'] == boe_latest) & 
        (boe_df['yield_type'] == 'nominal')
    ].copy()
    
    gilt_latest = gilt_df['scraped_date'].max()
    gilt_latest_data = gilt_df[gilt_df['scraped_date'] == gilt_latest].copy()
    
    if boe_latest_data.empty or gilt_latest_data.empty:
        return None
    
    fig = go.Figure()
    
    # BoE official nominal yields
    boe_data = boe_latest_data.sort_values('maturity_years')
    fig.add_trace(
        go.Scatter(
            x=boe_data['maturity_years'],
            y=boe_data['yield_rate'] * 100,  # Convert decimal to percentage
            mode='lines+markers',
            name='BoE Official (Nominal)',
            line=dict(color=PRIMARY_COLOR, width=3),
            marker=dict(size=6)
        )
    )
    
    # Gilt market yields
    gilt_data = gilt_latest_data.sort_values('years_to_maturity')
    fig.add_trace(
        go.Scatter(
            x=gilt_data['years_to_maturity'],
            y=gilt_data['ytm'] * 100,  # Convert to percentage
            mode='markers',
            name='Market Prices (Broker)',
            marker=dict(color=SECONDARY_COLOR, size=8, symbol='diamond'),
            text=gilt_data['bond_name'].str.slice(0, 30),
            hovertemplate='<b>%{text}</b><br>Maturity: %{x:.1f} years<br>Market YTM: %{y:.2f}%<extra></extra>'
        )
    )
    
    fig.update_layout(
        title=f"UK Yield Comparison: Official BoE vs Market Prices<br><sub>BoE: {boe_latest.strftime('%Y-%m-%d')} | Market: {gilt_latest.strftime('%Y-%m-%d')}</sub>",
        xaxis_title="Maturity (Years)",
        yaxis_title="Yield Rate (%)",
        template=CHART_THEME,
        height=500,
        legend=dict(x=0.02, y=0.98)
    )
    
    return fig


def create_comprehensive_bond_market_chart(gilt_df: pd.DataFrame, index_linked_df: pd.DataFrame, corporate_df: pd.DataFrame):
    """Create comprehensive UK bond market analysis with all three bond types."""
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            'UK Bond Market Yield Curves (All Types)',
            'Credit Spreads: Corporate vs Government',
            'Index-Linked vs Nominal Gilt Yields (Breakeven Inflation)',
            'Yield Distribution by Bond Type'
        ),
        specs=[[{"secondary_y": False}, {"secondary_y": False}],
               [{"secondary_y": False}, {"secondary_y": False}]],
        vertical_spacing=0.12,
        horizontal_spacing=0.10
    )
    
    # Colors for different bond types
    colors = {
        'government': PRIMARY_COLOR,
        'index_linked': SECONDARY_COLOR,
        'corporate': '#FF6B6B'
    }
    
    # 1. Combined yield curves
    if not gilt_df.empty:
        gilt_latest = gilt_df[gilt_df['scraped_date'] == gilt_df['scraped_date'].max()].sort_values('years_to_maturity')
        
        # Create custom hover text with bond identifiers for government gilts
        gilt_hover_text = []
        for _, bond in gilt_latest.iterrows():
            bond_name = bond.get('bond_name', 'Government Gilt')[:30]
            
            # Add bond identifiers if available (handle NaN values)
            isin = bond.get('isin', '')
            short_code = bond.get('short_code', '')
            combined_id = bond.get('combined_id', '')
            
            # Convert NaN to empty string
            if pd.isna(isin):
                isin = ''
            if pd.isna(short_code):
                short_code = ''
            if pd.isna(combined_id):
                combined_id = ''
            
            hover_info = f"{bond_name}<br>Maturity: {bond['years_to_maturity']:.1f} years<br>YTM: {bond['ytm']*100:.2f}%"
            
            # Add short code if available
            if short_code:
                hover_info += f"<br>Code: {short_code}"
                
            gilt_hover_text.append(hover_info)
        
        fig.add_trace(
            go.Scatter(
                x=gilt_latest['years_to_maturity'],
                y=gilt_latest['ytm'] * 100,
                mode='lines+markers',
                name='Government Gilts',
                line=dict(color=colors['government'], width=3),
                marker=dict(size=6),
                text=gilt_hover_text,
                hovertemplate='%{text}<extra></extra>'
            ),
            row=1, col=1
        )
    
    if not index_linked_df.empty:
        il_latest = index_linked_df[index_linked_df['scraped_date'] == index_linked_df['scraped_date'].max()].sort_values('years_to_maturity')
        
        # Create custom hover text with bond identifiers for index-linked gilts
        il_hover_text = []
        for _, bond in il_latest.iterrows():
            bond_name = bond.get('bond_name', 'Index-Linked Gilt')[:30]
            
            # Add bond identifiers if available (handle NaN values)
            isin = bond.get('isin', '')
            short_code = bond.get('short_code', '')
            combined_id = bond.get('combined_id', '')
            
            # Convert NaN to empty string
            if pd.isna(isin):
                isin = ''
            if pd.isna(short_code):
                short_code = ''
            if pd.isna(combined_id):
                combined_id = ''
            
            hover_info = f"{bond_name}<br>Maturity: {bond['years_to_maturity']:.1f} years<br>Real Yield: {bond['real_yield']*100:.2f}%"
            
            # Add short code if available
            if short_code:
                hover_info += f"<br>Code: {short_code}"
                
            il_hover_text.append(hover_info)
        
        fig.add_trace(
            go.Scatter(
                x=il_latest['years_to_maturity'],
                y=il_latest['real_yield'] * 100,
                mode='lines+markers',
                name='Index-Linked Gilts',
                line=dict(color=colors['index_linked'], width=3),
                marker=dict(size=6),
                text=il_hover_text,
                hovertemplate='%{text}<extra></extra>'
            ),
            row=1, col=1
        )
    
    if not corporate_df.empty:
        corp_latest = corporate_df[corporate_df['scraped_date'] == corporate_df['scraped_date'].max()].sort_values('years_to_maturity')
        
        # Create custom hover text with bond names and identifiers
        hover_text = []
        for _, bond in corp_latest.iterrows():
            company = bond.get('company_name', 'Unknown Company')
            bond_name = bond.get('bond_name', 'Unknown Bond')
            # Use company name if available, otherwise use bond name
            display_name = company if company != 'Unknown Company' else bond_name
            
            # Add bond identifiers if available (handle NaN values)
            isin = bond.get('isin', '')
            short_code = bond.get('short_code', '')
            combined_id = bond.get('combined_id', '')
            
            # Convert NaN to empty string
            if pd.isna(isin):
                isin = ''
            if pd.isna(short_code):
                short_code = ''
            if pd.isna(combined_id):
                combined_id = ''
            
            hover_info = f"{display_name}<br>Maturity: {bond['years_to_maturity']:.1f} years<br>YTM: {bond['ytm']*100:.2f}%"
            
            # Add short code if available
            if short_code:
                hover_info += f"<br>Code: {short_code}"
                
            hover_text.append(hover_info)
        
        fig.add_trace(
            go.Scatter(
                x=corp_latest['years_to_maturity'],
                y=corp_latest['ytm'] * 100,
                mode='markers',
                name='Corporate Bonds',
                marker=dict(color=colors['corporate'], size=8, symbol='diamond'),
                text=hover_text,
                hovertemplate='%{text}<extra></extra>'
            ),
            row=1, col=1
        )
    
    # 2. Credit spreads (Corporate vs Government)
    if not gilt_df.empty and not corporate_df.empty:
        corp_latest = corporate_df[corporate_df['scraped_date'] == corporate_df['scraped_date'].max()]
        gilt_latest = gilt_df[gilt_df['scraped_date'] == gilt_df['scraped_date'].max()]
        
        credit_spreads = []
        maturities = []
        spread_hover_text = []
        
        for _, corp_bond in corp_latest.iterrows():
            # Find nearest gilt by maturity
            maturity_diff = abs(gilt_latest['years_to_maturity'] - corp_bond['years_to_maturity'])
            nearest_gilt_idx = maturity_diff.idxmin()
            nearest_gilt = gilt_latest.loc[nearest_gilt_idx]
            
            spread = (corp_bond['ytm'] - nearest_gilt['ytm']) * 10000  # Convert to basis points
            credit_spreads.append(spread)
            maturities.append(corp_bond['years_to_maturity'])
            
            # Create hover text with bond name and identifiers
            company = corp_bond.get('company_name', 'Unknown Company')
            bond_name = corp_bond.get('bond_name', 'Unknown Bond')
            display_name = company if company != 'Unknown Company' else bond_name
            
            # Add bond identifiers if available
            isin = corp_bond.get('isin', '')
            short_code = corp_bond.get('short_code', '')
            combined_id = corp_bond.get('combined_id', '')
            
            spread_info = f"{display_name}<br>Maturity: {corp_bond['years_to_maturity']:.1f} years<br>Credit Spread: {spread:.0f} bps"
            
            # Add identifier information if available
            if combined_id:
                spread_info += f"<br>ID: {combined_id}"
            elif isin and short_code:
                spread_info += f"<br>ISIN: {isin}<br>Code: {short_code}"
            elif isin:
                spread_info += f"<br>ISIN: {isin}"
            elif short_code:
                spread_info += f"<br>Code: {short_code}"
                
            spread_hover_text.append(spread_info)
        
        fig.add_trace(
            go.Scatter(
                x=maturities,
                y=credit_spreads,
                mode='markers',
                name='Credit Spread',
                marker=dict(color=colors['corporate'], size=10),
                text=spread_hover_text,
                hovertemplate='%{text}<extra></extra>'
            ),
            row=1, col=2
        )
    
    # Update layout
    fig.update_layout(
        title="Comprehensive UK Bond Market Analysis",
        template=CHART_THEME,
        height=700,
        showlegend=True
    )
    
    return fig