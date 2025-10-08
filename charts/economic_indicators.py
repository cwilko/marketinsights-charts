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

def create_real_gdp_growth_chart(df: pd.DataFrame):
    """Create Real GDP Growth Rate chart with quarter-over-quarter percentage changes."""
    if df.empty:
        return None
    
    # Create a copy with quarter labels for better display
    df_display = df.copy()
    df_display['quarter_label'] = df_display['date'].dt.to_period('Q').astype(str)
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Scatter(
            x=df_display['date'],
            y=df_display['real_gdp_growth'],
            mode='lines+markers',
            name='GDP Growth',
            line=dict(color=PRIMARY_COLOR, width=3),
            marker=dict(size=6),
            hovertemplate='<b>%{customdata}</b><br>GDP Growth: %{y:.1f}%<extra></extra>',
            customdata=df_display['quarter_label']
        )
    )
    
    # Add zero line
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    
    fig.update_layout(
        title='Real GDP Growth Rate (Quarter-over-Quarter)',
        xaxis_title="Quarter",
        yaxis_title="GDP Growth Rate (%)",
        template=CHART_THEME,
        hovermode='x unified',
        height=400
    )
    
    return fig

def create_gdp_forecast_vs_actual_chart(df: pd.DataFrame):
    """Create chart comparing GDP forecast (GDPNow) vs actual GDP growth, including latest forecast-only points."""
    if df.empty:
        return None
    
    # Create a copy with quarter labels for better display
    df_display = df.copy()
    df_display['quarter_label'] = df_display['date'].dt.to_period('Q').astype(str)
    
    fig = go.Figure()
    
    # Add actual GDP growth (only where we have actual data)
    actual_mask = df_display['real_gdp_growth'].notna()
    if actual_mask.any():
        fig.add_trace(
            go.Scatter(
                x=df_display[actual_mask]['date'],
                y=df_display[actual_mask]['real_gdp_growth'],
                mode='lines+markers',
                name='Actual GDP Growth',
                line=dict(color=PRIMARY_COLOR, width=3),
                marker=dict(size=6),
                hovertemplate='<b>Actual GDP Growth</b><br>Quarter: %{customdata}<br>Growth: %{y:.1f}%<extra></extra>',
                customdata=df_display[actual_mask]['quarter_label']
            )
        )
    
    # Add ALL GDP forecast data (both historical and latest)
    if 'gdp_now_forecast' in df_display.columns:
        forecast_mask = df_display['gdp_now_forecast'].notna()
        if forecast_mask.any():
            fig.add_trace(
                go.Scatter(
                    x=df_display[forecast_mask]['date'],
                    y=df_display[forecast_mask]['gdp_now_forecast'],
                    mode='lines+markers',
                    name='GDPNow Forecast',
                    line=dict(color=SECONDARY_COLOR, width=3, dash='dash'),
                    marker=dict(size=6, symbol='diamond'),
                    hovertemplate='<b>GDPNow Forecast</b><br>Quarter: %{customdata}<br>Forecast: %{y:.1f}%<extra></extra>',
                    customdata=df_display[forecast_mask]['quarter_label']
                )
            )
    
    # Add zero line
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    
    fig.update_layout(
        title='GDP Growth: Actual vs GDPNow Forecast',
        xaxis_title="Quarter",
        yaxis_title="GDP Growth Rate (%)",
        template=CHART_THEME,
        hovermode='x unified',
        height=400,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        )
    )
    
    return fig

def create_gdp_components_stacked_chart(df: pd.DataFrame):
    """Create waterfall chart showing how GDP components build up to total growth."""
    if df.empty:
        return None
    
    # Create a copy with quarter labels for better display
    df_display = df.copy()
    df_display['quarter_label'] = df_display['date'].dt.to_period('Q').astype(str)
    
    # For waterfall chart, we'll create subplots - one waterfall per quarter
    # But since that could be overwhelming, let's create a diverging bar chart instead
    # This shows positive contributions above zero, negative below zero
    
    fig = go.Figure()
    
    # Define colors
    colors = {
        'consumption': '#1f77b4',      # Blue
        'investment': '#ff7f0e',       # Orange  
        'government': '#2ca02c',       # Green
        'net_exports': '#d62728'       # Red
    }
    
    components = ['consumption_contribution', 'investment_contribution', 'government_contribution', 'net_exports_contribution']
    component_names = ['Personal Consumption', 'Private Investment', 'Government Spending', 'Net Exports']
    
    # Create diverging bars for each component
    for col, name, color in zip(components, component_names, colors.values()):
        fig.add_trace(go.Bar(
            x=df_display['date'],
            y=df_display[col],
            name=name,
            marker_color=color,
            hovertemplate=f'<b>{name}</b><br>Quarter: %{{customdata}}<br>Contribution: %{{y:.2f}}%<extra></extra>',
            customdata=df_display['quarter_label']
        ))
    
    # Add total GDP growth as a thick line overlay
    fig.add_trace(go.Scatter(
        x=df_display['date'],
        y=df_display['real_gdp_growth'],
        mode='lines+markers',
        name='Total GDP Growth',
        line=dict(color='black', width=4),
        marker=dict(size=10, color='black', symbol='diamond'),
        hovertemplate='<b>Total GDP Growth</b><br>Quarter: %{customdata}<br>Total: %{y:.2f}%<extra></extra>',
        customdata=df_display['quarter_label'],
        yaxis='y2'
    ))
    
    fig.update_layout(
        title='GDP Growth Components - Diverging Contribution Analysis',
        xaxis_title='Quarter',
        yaxis_title='Component Contribution (%)',
        yaxis2=dict(
            title='Total GDP Growth (%)',
            overlaying='y',
            side='right',
            showgrid=False
        ),
        barmode='relative',  # This stacks positive and negative properly
        template=CHART_THEME,
        height=500,
        hovermode='x unified',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        )
    )
    
    # Add zero line
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.8, line_width=2)
    
    return fig

def create_gdp_components_individual_chart(df: pd.DataFrame):
    """Create individual line charts for each GDP component."""
    if df.empty:
        return None
    
    # Create a copy with quarter labels for better display
    df_display = df.copy()
    df_display['quarter_label'] = df_display['date'].dt.to_period('Q').astype(str)
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Personal Consumption Expenditures', 'Gross Private Domestic Investment',
                       'Government Expenditures', 'Net Exports'),
        vertical_spacing=0.12,
        horizontal_spacing=0.10
    )
    
    # Personal Consumption
    fig.add_trace(
        go.Scatter(
            x=df_display['date'], y=df_display['consumption_contribution'],
            mode='lines+markers',
            name='Consumption',
            line_color='#1f77b4',
            showlegend=False,
            hovertemplate='Quarter: %{customdata}<br>Contribution: %{y:.2f}%<extra></extra>',
            customdata=df_display['quarter_label']
        ), row=1, col=1
    )
    
    # Private Investment
    fig.add_trace(
        go.Scatter(
            x=df_display['date'], y=df_display['investment_contribution'],
            mode='lines+markers',
            name='Investment',
            line_color='#ff7f0e',
            showlegend=False,
            hovertemplate='Quarter: %{customdata}<br>Contribution: %{y:.2f}%<extra></extra>',
            customdata=df_display['quarter_label']
        ), row=1, col=2
    )
    
    # Government Spending
    fig.add_trace(
        go.Scatter(
            x=df_display['date'], y=df_display['government_contribution'],
            mode='lines+markers',
            name='Government',
            line_color='#2ca02c',
            showlegend=False,
            hovertemplate='Quarter: %{customdata}<br>Contribution: %{y:.2f}%<extra></extra>',
            customdata=df_display['quarter_label']
        ), row=2, col=1
    )
    
    # Net Exports
    fig.add_trace(
        go.Scatter(
            x=df_display['date'], y=df_display['net_exports_contribution'],
            mode='lines+markers',
            name='Net Exports',
            line_color='#d62728',
            showlegend=False,
            hovertemplate='Quarter: %{customdata}<br>Contribution: %{y:.2f}%<extra></extra>',
            customdata=df_display['quarter_label']
        ), row=2, col=2
    )
    
    # Add zero lines to all subplots
    for row in range(1, 3):
        for col in range(1, 3):
            fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.3, row=row, col=col)
    
    fig.update_layout(
        title='GDP Growth Components - Individual Trends',
        template=CHART_THEME,
        height=600
    )
    
    # Update y-axis labels
    for row in range(1, 3):
        for col in range(1, 3):
            fig.update_yaxes(title_text="Contribution (%)", row=row, col=col)
            fig.update_xaxes(title_text="Quarter", row=row, col=col)
    
    return fig

def create_gdp_growth_vs_components_correlation_chart(df: pd.DataFrame):
    """Create correlation chart showing GDP growth vs individual components."""
    if df.empty:
        return None
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('GDP Growth vs Consumption', 'GDP Growth vs Investment',
                       'GDP Growth vs Government', 'GDP Growth vs Net Exports'),
        vertical_spacing=0.12,
        horizontal_spacing=0.10
    )
    
    # Consumption vs GDP Growth
    fig.add_trace(
        go.Scatter(
            x=df['consumption_contribution'], y=df['real_gdp_growth'],
            mode='markers',
            name='Consumption',
            marker_color='#1f77b4',
            showlegend=False,
            hovertemplate='<b>Consumption vs GDP</b><br>Consumption: %{x:.2f}%<br>GDP Growth: %{y:.2f}%<extra></extra>'
        ), row=1, col=1
    )
    
    # Investment vs GDP Growth
    fig.add_trace(
        go.Scatter(
            x=df['investment_contribution'], y=df['real_gdp_growth'],
            mode='markers',
            name='Investment',
            marker_color='#ff7f0e',
            showlegend=False,
            hovertemplate='<b>Investment vs GDP</b><br>Investment: %{x:.2f}%<br>GDP Growth: %{y:.2f}%<extra></extra>'
        ), row=1, col=2
    )
    
    # Government vs GDP Growth
    fig.add_trace(
        go.Scatter(
            x=df['government_contribution'], y=df['real_gdp_growth'],
            mode='markers',
            name='Government',
            marker_color='#2ca02c',
            showlegend=False,
            hovertemplate='<b>Government vs GDP</b><br>Government: %{x:.2f}%<br>GDP Growth: %{y:.2f}%<extra></extra>'
        ), row=2, col=1
    )
    
    # Net Exports vs GDP Growth
    fig.add_trace(
        go.Scatter(
            x=df['net_exports_contribution'], y=df['real_gdp_growth'],
            mode='markers',
            name='Net Exports',
            marker_color='#d62728',
            showlegend=False,
            hovertemplate='<b>Net Exports vs GDP</b><br>Net Exports: %{x:.2f}%<br>GDP Growth: %{y:.2f}%<extra></extra>'
        ), row=2, col=2
    )
    
    fig.update_layout(
        title='GDP Growth vs Components - Correlation Analysis',
        template=CHART_THEME,
        height=600
    )
    
    # Update axis labels
    for row in range(1, 3):
        for col in range(1, 3):
            fig.update_yaxes(title_text="GDP Growth (%)", row=row, col=col)
    
    fig.update_xaxes(title_text="Consumption Contribution (%)", row=1, col=1)
    fig.update_xaxes(title_text="Investment Contribution (%)", row=1, col=2)
    fig.update_xaxes(title_text="Government Contribution (%)", row=2, col=1)
    fig.update_xaxes(title_text="Net Exports Contribution (%)", row=2, col=2)
    
    return fig

def create_gdp_summary_metrics(df: pd.DataFrame):
    """Create summary metrics for GDP analysis."""
    if df.empty:
        st.info("No GDP data available for metrics")
        return
    
    # Get latest quarter data - prioritize records with actual GDP data for summary
    latest = None
    for idx, row in df.iterrows():
        if row['real_gdp_growth'] is not None and not pd.isna(row['real_gdp_growth']):
            latest = row
            break
    
    # If no actual GDP data found, use the most recent record (even if forecast-only)
    if latest is None:
        latest = df.iloc[0]
    
    # Calculate averages over last 4 quarters (if available)
    last_4_quarters = df.head(4)
    
    # Check if forecast data is available
    has_forecast = 'gdp_now_forecast' in df.columns and not latest.get('gdp_now_forecast', pd.NA) is pd.NA
    
    if has_forecast:
        # 5 columns including forecast
        col1, col2, col3, col4, col5 = st.columns(5)
    else:
        # 4 columns without forecast
        col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        # Convert date to proper quarter format
        quarter_label = latest['date'].to_period('Q')
        
        # Handle case where latest record might only have forecast data
        if latest['real_gdp_growth'] is not None and not pd.isna(latest['real_gdp_growth']):
            gdp_value = f"{latest['real_gdp_growth']:.1f}%"
            help_text = f"Real GDP Growth Rate for {quarter_label}"
        else:
            gdp_value = "No data"
            help_text = f"No actual GDP data available for {quarter_label} yet"
            
        st.metric(
            "📊 Latest GDP Growth",
            gdp_value,
            help=help_text
        )
    
    with col2:
        avg_consumption = last_4_quarters['consumption_contribution'].mean() if len(last_4_quarters) >= 2 else latest['consumption_contribution']
        consumption_value = f"{avg_consumption:.1f}%" if avg_consumption is not None and not pd.isna(avg_consumption) else "No data"
        st.metric(
            "🛒 Avg Consumption",
            consumption_value,
            help="Average consumption contribution over last 4 quarters"
        )
    
    with col3:
        avg_investment = last_4_quarters['investment_contribution'].mean() if len(last_4_quarters) >= 2 else latest['investment_contribution']
        investment_value = f"{avg_investment:.1f}%" if avg_investment is not None and not pd.isna(avg_investment) else "No data"
        st.metric(
            "🏭 Avg Investment", 
            investment_value,
            help="Average private investment contribution over last 4 quarters"
        )
    
    with col4:
        avg_government = last_4_quarters['government_contribution'].mean() if len(last_4_quarters) >= 2 else latest['government_contribution']
        government_value = f"{avg_government:.1f}%" if avg_government is not None and not pd.isna(avg_government) else "No data"
        st.metric(
            "🏛️ Avg Government",
            government_value, 
            help="Average government spending contribution over last 4 quarters"
        )
    
    # Add forecast metric if available
    if has_forecast:
        with col5:
            forecast_value = f"{latest['gdp_now_forecast']:.1f}%" if latest['gdp_now_forecast'] is not None and not pd.isna(latest['gdp_now_forecast']) else "No data"
            st.metric(
                "🔮 GDPNow Forecast",
                forecast_value,
                help=f"Federal Reserve Bank of Atlanta real-time GDP forecast for {quarter_label}"
            )