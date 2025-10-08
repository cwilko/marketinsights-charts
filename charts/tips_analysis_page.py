"""
TIPS (Treasury Inflation-Protected Securities) Analysis Page
Comprehensive analysis of real yields, breakeven inflation, and forward inflation expectations.
"""
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import logging

# Import data loading functions
from data_loader import (
    load_us_tips_yields, load_us_tips_yields_aggregated, load_us_tips_yields_latest,
    load_us_forward_inflation_expectations, load_us_forward_inflation_expectations_aggregated,
    load_treasury_yield_spreads, load_treasury_yield_spreads_aggregated,
    calculate_breakeven_inflation, calculate_breakeven_inflation_aggregated, 
    calculate_aggregation_level
)

# Import chart functions
from charts.tips_analysis import (
    create_real_yield_curve, create_breakeven_inflation_chart,
    create_treasury_yield_spreads_chart, create_forward_inflation_chart,
    create_nominal_vs_real_yields_comparison, create_tips_summary_metrics
)

from config import DEFAULT_TIME_PERIOD, MAX_CHART_POINTS

logger = logging.getLogger(__name__)

def show_tips_analysis():
    """Display the TIPS analysis page."""
    st.title("TIPS & Inflation Expectations Analysis")
    st.markdown("""
    **Treasury Inflation-Protected Securities (TIPS)** provide insights into real yields and market inflation expectations.
    This analysis shows real yield curves, breakeven inflation rates, yield curve health, and forward inflation expectations.
    """)
    
    # Get date range from session state (set by main app)
    if hasattr(st.session_state, 'date_range'):
        start_date, end_date = st.session_state.date_range
    else:
        # Fallback if session state not available
        end_date = datetime.now()
        start_date = end_date - timedelta(days=1825)  # Default to 5 years
    
    # Load data with intelligent aggregation
    with st.spinner("Loading TIPS and inflation data..."):
        # Determine aggregation level based on time span
        time_span_days = (end_date - start_date).days
        
        # Load TIPS yields with aggregation
        if time_span_days > 730:  # Use aggregated data for longer periods
            tips_df = load_us_tips_yields_aggregated(time_span_days)
        else:
            tips_df = load_us_tips_yields(start_date, end_date)
        
        # Load latest TIPS yields for current curve display
        latest_tips_df = load_us_tips_yields_latest()
        
        # Load breakeven inflation with intelligent aggregation
        if time_span_days > 730:
            breakeven_df = calculate_breakeven_inflation_aggregated(time_span_days)
        else:
            breakeven_df = calculate_breakeven_inflation(start_date, end_date)
        
        # Load Treasury yield spreads with intelligent aggregation
        if time_span_days > 730:
            spreads_df = load_treasury_yield_spreads_aggregated(time_span_days)
        else:
            spreads_df = load_treasury_yield_spreads(start_date, end_date)
        
        # Load forward inflation expectations with intelligent aggregation
        if time_span_days > 730:
            forward_df = load_us_forward_inflation_expectations_aggregated(time_span_days)
        else:
            forward_df = load_us_forward_inflation_expectations(start_date, end_date)
    
    # Display summary metrics
    if not tips_df.empty or not breakeven_df.empty or not forward_df.empty or not spreads_df.empty:
        st.subheader("📊 Current Market Snapshot")
        
        metrics = create_tips_summary_metrics(latest_tips_df, breakeven_df, forward_df, spreads_df)
        
        if metrics:
            # Display metrics in columns
            cols = st.columns(min(len(metrics), 5))
            for i, (label, value) in enumerate(metrics.items()):
                with cols[i % 5]:
                    st.metric(label, value)
        else:
            st.warning("Unable to load current market metrics.")
    
    # Create tabs for different analyses
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Real Yield Curve", 
        "Breakeven Inflation", 
        "Yield Curve Health", 
        "Forward Inflation", 
        "Nominal vs Real"
    ])
    
    with tab1:
        st.subheader("🎯 Current Real Yield Curve (TIPS)")
        st.markdown("""
        The **real yield curve** shows inflation-adjusted returns available from TIPS.
        Real yields reflect the market's assessment of real economic growth and risk.
        """)
        
        if not latest_tips_df.empty:
            fig_curve = create_real_yield_curve(latest_tips_df)
            if fig_curve:
                st.plotly_chart(fig_curve, use_container_width=True)
                
                # Show data table
                if st.checkbox("Show TIPS yield data", key="tips_data"):
                    display_df = latest_tips_df[['maturity', 'yield_rate', 'date']].copy()
                    display_df['yield_rate'] = display_df['yield_rate'].apply(lambda x: f"{x:.2f}%")
                    display_df = display_df.rename(columns={
                        'maturity': 'Maturity',
                        'yield_rate': 'Real Yield',
                        'date': 'Date'
                    })
                    st.dataframe(display_df, use_container_width=True)
            else:
                st.error("Unable to create real yield curve.")
        else:
            st.warning("No TIPS yield data available.")
    
    with tab2:
        st.subheader("📈 Breakeven Inflation Rates")
        st.markdown("""
        **Breakeven inflation** = Nominal Treasury Yield - TIPS Yield  
        Shows the market's expectation of average inflation over the bond's life.
        """)
        
        # Maturity selection for breakeven inflation
        breakeven_maturities = st.multiselect(
            "Select Maturities to Display",
            options=["5Y", "7Y", "10Y", "20Y", "30Y"],
            default=["5Y", "10Y", "30Y"],
            help="Choose which maturities to show in the breakeven inflation chart"
        )
        
        if not breakeven_df.empty:
            fig_breakeven = create_breakeven_inflation_chart(breakeven_df, breakeven_maturities)
            if fig_breakeven:
                st.plotly_chart(fig_breakeven, use_container_width=True)
                
                # Latest breakeven rates
                latest_breakeven = breakeven_df[breakeven_df['date'] == breakeven_df['date'].max()]
                if not latest_breakeven.empty:
                    st.subheader("Current Breakeven Rates")
                    cols = st.columns(len(breakeven_maturities))
                    for i, maturity in enumerate(breakeven_maturities):
                        maturity_data = latest_breakeven[latest_breakeven['maturity'] == maturity]
                        if not maturity_data.empty:
                            rate = maturity_data['breakeven_inflation'].iloc[0]
                            with cols[i]:
                                st.metric(f"{maturity} Breakeven", f"{rate:.2f}%")
            else:
                st.error("Unable to create breakeven inflation chart.")
        else:
            st.warning("No breakeven inflation data available.")
    
    with tab3:
        st.subheader("📉 Yield Curve Health (Recession Indicators)")
        st.markdown("""
        **Yield curve spreads** indicate economic outlook:
        - **10Y-2Y**: Primary recession indicator (inverted = recession likely within 12-18 months)
        - **10Y-3M**: Another key recession predictor
        
        **Inverted curves** (negative spreads) historically precede recessions.
        """)
        
        if not spreads_df.empty:
            fig_spreads = create_treasury_yield_spreads_chart(spreads_df)
            if fig_spreads:
                st.plotly_chart(fig_spreads, use_container_width=True)
                
                # Current spread analysis
                latest_spreads = spreads_df[spreads_df['date'] == spreads_df['date'].max()]
                if not latest_spreads.empty:
                    spread_10y2y = latest_spreads['spread_10y2y'].iloc[0]
                    spread_10y3m = latest_spreads['spread_10y3m'].iloc[0]
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        color = "normal" if spread_10y2y > 0 else "inverse"
                        st.metric("10Y-2Y Spread", f"{spread_10y2y:.2f}%", 
                                delta="Normal" if spread_10y2y > 0 else "⚠️ INVERTED")
                    with col2:
                        color = "normal" if spread_10y3m > 0 else "inverse"
                        st.metric("10Y-3M Spread", f"{spread_10y3m:.2f}%",
                                delta="Normal" if spread_10y3m > 0 else "⚠️ INVERTED")
            else:
                st.error("Unable to create yield spreads chart.")
        else:
            st.warning("No yield spread data available.")
    
    with tab4:
        st.subheader("🔮 Long-Term Forward Inflation Expectations")
        st.markdown("""
        **5-Year, 5-Year Forward Inflation Expectation (T5YIFR)**:
        - Market's expectation of inflation 5 years from now, over a 5-year period
        - Key indicator Fed watches for inflation expectations anchoring
        - Target: Close to Fed's 2% long-term inflation goal
        """)
        
        if not forward_df.empty:
            fig_forward = create_forward_inflation_chart(forward_df)
            if fig_forward:
                st.plotly_chart(fig_forward, use_container_width=True)
                
                # Latest forward rate
                latest_forward = forward_df[forward_df['date'] == forward_df['date'].max()]
                t5yifr = latest_forward[latest_forward['series_id'] == 'T5YIFR']
                if not t5yifr.empty:
                    rate = t5yifr['expectation_rate'].iloc[0]
                    delta_from_target = rate - 2.0
                    
                    st.metric(
                        "5Y5Y Forward Inflation", 
                        f"{rate:.2f}%",
                        delta=f"{delta_from_target:+.2f}% vs Fed target",
                        help="Difference from Fed's 2% inflation target"
                    )
                    
                    # Analysis
                    if abs(delta_from_target) <= 0.25:
                        st.success("✅ Inflation expectations well-anchored near Fed target")
                    elif delta_from_target > 0.25:
                        st.warning("⚠️ Inflation expectations above Fed target")
                    else:
                        st.info("ℹ️ Inflation expectations below Fed target")
            else:
                st.error("Unable to create forward inflation chart.")
        else:
            st.warning("No forward inflation data available.")
    
    with tab5:
        st.subheader("⚖️ Nominal vs Real Yields Comparison")
        st.markdown("""
        Compare nominal Treasury yields with real TIPS yields:
        - **Nominal yield**: Total return including inflation
        - **Real yield (TIPS)**: Inflation-adjusted return
        - **Gap**: Represents breakeven inflation expectation
        """)
        
        # Comparison maturity selection
        comparison_maturity = st.selectbox(
            "Select Maturity for Comparison",
            options=["5Y", "7Y", "10Y", "20Y", "30Y"],
            index=2,  # Default to 10Y
            help="Choose maturity to compare nominal vs real yields"
        )
        
        if not tips_df.empty:
            # Need to load nominal Treasury yields for comparison
            from data_loader import load_treasury_yields, load_treasury_yields_aggregated
            
            if time_span_days > 730:
                nominal_df = load_treasury_yields_aggregated(time_span_days)
                nominal_df = nominal_df[nominal_df['maturity'] == comparison_maturity]
            else:
                nominal_df = load_treasury_yields(start_date, end_date)
                nominal_df = nominal_df[nominal_df['maturity'] == comparison_maturity]
            
            if not nominal_df.empty:
                fig_comparison = create_nominal_vs_real_yields_comparison(nominal_df, tips_df, comparison_maturity)
                if fig_comparison:
                    st.plotly_chart(fig_comparison, use_container_width=True)
                else:
                    st.error("Unable to create nominal vs real comparison chart.")
            else:
                st.warning(f"No nominal Treasury data available for {comparison_maturity}.")
        else:
            st.warning("No TIPS data available for comparison.")
    
    # Footer information
    st.markdown("---")
    st.markdown("""
    **Data Sources**: 
    - TIPS yields: FRED (DFII series)
    - Treasury yields: FRED (DGS series) 
    - Forward inflation: FRED (T5YIFR)
    
    **Note**: Breakeven inflation rates are calculated as Nominal Treasury Yield minus TIPS Yield for matching maturities.
    """)

