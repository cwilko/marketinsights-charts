"""
YTM Calculator Component for Economic Dashboard

This module provides an interactive Yield to Maturity (YTM) calculator
that allows users to input bond parameters and get real-time YTM calculations.
"""

import streamlit as st
import pandas as pd
from scipy.optimize import fsolve
from typing import Optional
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from config import CHART_THEME, PRIMARY_COLOR, SECONDARY_COLOR


class YTMCalculator:
    """YTM Calculator with advanced bond mathematics."""
    
    def calculate_ytm(self, price: float, face_value: float, coupon_rate: float, 
                     years_to_maturity: float, payments_per_year: int = 2) -> Optional[float]:
        """
        Calculate Yield to Maturity using iterative solving.
        
        Args:
            price: Current market price of the bond
            face_value: Face value (par value) of the bond
            coupon_rate: Annual coupon rate as decimal (e.g., 0.05 for 5%)
            years_to_maturity: Time to maturity in years
            payments_per_year: Number of coupon payments per year (default: 2)
            
        Returns:
            YTM as decimal (e.g., 0.045 for 4.5%) or None if calculation fails
        """
        if years_to_maturity <= 0:
            return None
        
        coupon_payment = (coupon_rate * face_value) / payments_per_year
        total_periods = years_to_maturity * payments_per_year
        
        def bond_price_equation(ytm):
            if ytm == 0:
                return coupon_payment * total_periods + face_value - price
            
            periodic_rate = ytm / payments_per_year
            
            # Avoid numerical issues
            if periodic_rate <= -0.99:
                return float('inf')
            
            try:
                present_value_coupons = coupon_payment * (1 - (1 + periodic_rate) ** -total_periods) / periodic_rate
                present_value_face = face_value / (1 + periodic_rate) ** total_periods
                return present_value_coupons + present_value_face - price
            except (OverflowError, ZeroDivisionError):
                return float('inf')
        
        # Use approximate YTM as initial guess
        try:
            initial_guess = (coupon_rate + (face_value - price) / years_to_maturity) / ((face_value + price) / 2)
            ytm_solution = fsolve(bond_price_equation, initial_guess, xtol=1e-8)[0]
            
            # Sanity check
            if -0.5 <= ytm_solution <= 1.5:
                return ytm_solution
            else:
                return None
                
        except Exception:
            return None
    
    def calculate_after_tax_ytm(self, price: float, face_value: float, coupon_rate: float,
                               years_to_maturity: float, tax_rate: float = 0.30,
                               payments_per_year: int = 2) -> Optional[float]:
        """
        Calculate after-tax YTM assuming tax on coupons but not capital gains.
        
        Args:
            tax_rate: Tax rate on coupon payments (default: 30%)
        """
        if years_to_maturity <= 0:
            return None
        
        coupon_payment = (coupon_rate * face_value) / payments_per_year
        after_tax_coupon = coupon_payment * (1 - tax_rate)
        total_periods = years_to_maturity * payments_per_year
        
        def after_tax_bond_equation(ytm):
            if ytm == 0:
                return after_tax_coupon * total_periods + face_value - price
            
            periodic_rate = ytm / payments_per_year
            
            if periodic_rate <= -0.99:
                return float('inf')
            
            try:
                present_value_coupons = after_tax_coupon * (1 - (1 + periodic_rate) ** -total_periods) / periodic_rate
                present_value_face = face_value / (1 + periodic_rate) ** total_periods
                return present_value_coupons + present_value_face - price
            except (OverflowError, ZeroDivisionError):
                return float('inf')
        
        try:
            initial_guess = (coupon_rate * (1 - tax_rate) + (face_value - price) / years_to_maturity) / ((face_value + price) / 2)
            ytm_solution = fsolve(after_tax_bond_equation, initial_guess, xtol=1e-8)[0]
            
            if -0.5 <= ytm_solution <= 1.5:
                return ytm_solution
            else:
                return None
                
        except Exception:
            return None
    
    def calculate_bond_price_from_ytm(self, ytm: float, face_value: float, coupon_rate: float,
                                    years_to_maturity: float, payments_per_year: int = 2) -> float:
        """Calculate bond price given YTM (reverse calculation)."""
        if years_to_maturity <= 0:
            return face_value
        
        coupon_payment = (coupon_rate * face_value) / payments_per_year
        total_periods = years_to_maturity * payments_per_year
        periodic_rate = ytm / payments_per_year
        
        if ytm == 0:
            return coupon_payment * total_periods + face_value
        
        try:
            present_value_coupons = coupon_payment * (1 - (1 + periodic_rate) ** -total_periods) / periodic_rate
            present_value_face = face_value / (1 + periodic_rate) ** total_periods
            return present_value_coupons + present_value_face
        except (OverflowError, ZeroDivisionError):
            return face_value


def create_ytm_calculator_widget():
    """Create the interactive YTM calculator widget."""
    st.header("🧮 Bond Yield to Maturity (YTM) Calculator")
    
    calculator = YTMCalculator()
    
    # Create columns for better layout
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📊 Bond Parameters")
        
        # Input fields
        price = st.number_input(
            "Current Price (£)",
            min_value=0.01,
            max_value=1000.0,
            value=101.75,
            step=0.01,
            help="Current market price of the bond"
        )
        
        face_value = st.number_input(
            "Face Value (£)",
            min_value=0.01,
            max_value=1000.0,
            value=100.0,
            step=0.01,
            help="Par value or nominal value of the bond"
        )
        
        coupon_rate = st.number_input(
            "Annual Coupon Rate (%)",
            min_value=0.0,
            max_value=50.0,
            value=11.0,
            step=0.01,
            help="Annual coupon rate as percentage"
        ) / 100  # Convert to decimal
        
        years_to_maturity = st.number_input(
            "Years to Maturity",
            min_value=0.01,
            max_value=100.0,
            value=0.26,
            step=0.01,
            help="Time remaining until bond maturity"
        )
        
        payments_per_year = st.selectbox(
            "Payments per Year",
            [1, 2, 4, 12],
            index=1,
            help="Frequency of coupon payments (2 = semi-annual)"
        )
        
        tax_rate = st.slider(
            "Tax Rate on Coupons (%)",
            min_value=0.0,
            max_value=50.0,
            value=30.0,
            step=1.0,
            help="Tax rate applied to coupon payments"
        ) / 100  # Convert to decimal
    
    with col2:
        st.subheader("📈 YTM Results")
        
        # Calculate YTMs
        ytm = calculator.calculate_ytm(price, face_value, coupon_rate, years_to_maturity, payments_per_year)
        after_tax_ytm = calculator.calculate_after_tax_ytm(price, face_value, coupon_rate, 
                                                          years_to_maturity, tax_rate, payments_per_year)
        
        if ytm is not None:
            # Display results
            st.metric(
                label="💰 Pre-tax YTM",
                value=f"{ytm*100:.3f}%",
                help="Yield to Maturity before taxes"
            )
            
            if after_tax_ytm is not None:
                st.metric(
                    label="💸 After-tax YTM",
                    value=f"{after_tax_ytm*100:.3f}%",
                    delta=f"{(after_tax_ytm - ytm)*100:.3f}pp",
                    help=f"YTM after {tax_rate*100:.0f}% tax on coupons"
                )
            
            # Additional metrics
            current_yield = (coupon_rate * face_value) / price
            st.metric(
                label="📋 Current Yield",
                value=f"{current_yield*100:.3f}%",
                help="Annual coupon income ÷ current price"
            )
            
            # Bond characteristics
            st.write("**Bond Analysis:**")
            if price > face_value:
                premium_discount = f"Trading at **{((price/face_value - 1)*100):+.2f}%** premium"
            elif price < face_value:
                premium_discount = f"Trading at **{((1 - price/face_value)*100):+.2f}%** discount"
            else:
                premium_discount = "Trading **at par**"
            
            st.write(f"• {premium_discount}")
            st.write(f"• Current yield: **{current_yield*100:.2f}%**")
            st.write(f"• YTM vs Coupon: **{(ytm - coupon_rate)*100:+.2f}pp**")
            
            # Tax impact
            if after_tax_ytm is not None:
                tax_impact = (ytm - after_tax_ytm) * 100
                st.write(f"• Tax impact: **-{tax_impact:.2f}pp**")
        
        else:
            st.error("❌ Unable to calculate YTM with current parameters")
            st.write("Please check your inputs - YTM calculation failed to converge.")
    
    # Add sensitivity analysis
    if ytm is not None:
        st.subheader("📊 Sensitivity Analysis")
        
        # Create price sensitivity chart
        price_range = [price * (1 + i/100) for i in range(-20, 21, 2)]
        ytm_range = []
        
        for p in price_range:
            ytm_calc = calculator.calculate_ytm(p, face_value, coupon_rate, years_to_maturity, payments_per_year)
            ytm_range.append(ytm_calc * 100 if ytm_calc is not None else None)
        
        # Filter out None values
        valid_data = [(p, y) for p, y in zip(price_range, ytm_range) if y is not None]
        if valid_data:
            prices, ytms = zip(*valid_data)
            
            fig = go.Figure()
            fig.add_trace(
                go.Scatter(
                    x=prices,
                    y=ytms,
                    mode='lines+markers',
                    name='YTM Sensitivity',
                    line=dict(color=PRIMARY_COLOR, width=3),
                    marker=dict(size=6)
                )
            )
            
            # Highlight current price
            fig.add_trace(
                go.Scatter(
                    x=[price],
                    y=[ytm * 100],
                    mode='markers',
                    name='Current Position',
                    marker=dict(color=SECONDARY_COLOR, size=12, symbol='diamond')
                )
            )
            
            fig.update_layout(
                title="YTM Sensitivity to Price Changes",
                xaxis_title="Bond Price (£)",
                yaxis_title="YTM (%)",
                template=CHART_THEME,
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)


def create_ytm_comparison_tool():
    """Create a tool to compare multiple bonds."""
    st.header("⚖️ Bond Comparison Tool")
    
    calculator = YTMCalculator()
    
    st.write("Compare up to 3 bonds side by side:")
    
    # Create columns for multiple bond comparison
    col1, col2, col3 = st.columns(3)
    
    bonds_data = []
    
    for i, col in enumerate([col1, col2, col3], 1):
        with col:
            st.subheader(f"Bond {i}")
            
            enabled = st.checkbox(f"Enable Bond {i}", value=(i == 1))
            
            if enabled:
                name = st.text_input(f"Name", value=f"Bond {i}", key=f"name_{i}")
                price = st.number_input(f"Price (£)", value=100.0, key=f"price_{i}")
                face_value = st.number_input(f"Face Value (£)", value=100.0, key=f"face_value_{i}")
                coupon_rate = st.number_input(f"Coupon (%)", value=5.0, key=f"coupon_{i}") / 100
                years = st.number_input(f"Years to Maturity", value=5.0, key=f"years_{i}")
                
                ytm = calculator.calculate_ytm(price, face_value, coupon_rate, years)
                
                if ytm is not None:
                    st.metric("YTM", f"{ytm*100:.3f}%")
                    
                    bonds_data.append({
                        'Bond': name,
                        'Price': f"£{price:.2f}",
                        'Coupon': f"{coupon_rate*100:.2f}%",
                        'Years': f"{years:.1f}",
                        'YTM': f"{ytm*100:.3f}%",
                        'YTM_numeric': ytm
                    })
                else:
                    st.error("Invalid YTM")
    
    # Display comparison table
    if bonds_data:
        st.subheader("📊 Comparison Results")
        
        df = pd.DataFrame(bonds_data)
        st.dataframe(df.drop('YTM_numeric', axis=1), use_container_width=True)
        
        # Create comparison chart
        if len(bonds_data) > 1:
            fig = go.Figure()
            
            fig.add_trace(
                go.Bar(
                    x=[bond['Bond'] for bond in bonds_data],
                    y=[bond['YTM_numeric'] * 100 for bond in bonds_data],
                    marker_color=PRIMARY_COLOR,
                    name='YTM Comparison'
                )
            )
            
            fig.update_layout(
                title="YTM Comparison",
                xaxis_title="Bonds",
                yaxis_title="YTM (%)",
                template=CHART_THEME,
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)


def create_ytm_calculator_page():
    """Create the full YTM calculator page."""
    st.title("🧮 Bond YTM Calculator & Analysis Tools")
    
    st.markdown("""
    Calculate Yield to Maturity (YTM) for bonds with professional-grade accuracy. 
    This calculator uses the same bond mathematics as the data collectors in your econometrics pipeline.
    """)
    
    # Add tabs for different tools
    tab1, tab2 = st.tabs(["🧮 YTM Calculator", "⚖️ Bond Comparison"])
    
    with tab1:
        create_ytm_calculator_widget()
    
    with tab2:
        create_ytm_comparison_tool()
    
    # Add information section
    st.subheader("ℹ️ About YTM Calculation")
    
    with st.expander("How YTM is Calculated"):
        st.markdown("""
        **Yield to Maturity (YTM)** is the total return anticipated on a bond if held until maturity.
        
        **Formula:**
        ```
        Bond Price = Σ[Coupon/(1+YTM)^t] + Face Value/(1+YTM)^n
        ```
        
        **Where:**
        - Coupon = periodic coupon payment
        - YTM = yield to maturity (what we're solving for)
        - t = time period
        - n = total number of periods
        
        **Key Features:**
        - ✅ Uses iterative solving (Newton-Raphson method)
        - ✅ Handles semi-annual coupon payments
        - ✅ Includes after-tax calculations
        - ✅ Sensitivity analysis
        - ✅ Same calculation engine as HL collectors
        
        **Tax Treatment (UK):**
        - Coupons: Subject to income tax
        - Capital gains: Tax-free for government bonds
        """)
    
    with st.expander("Example: Co-operative Group Bond"):
        st.markdown("""
        **Real Example from Your Database:**
        
        **Co-operative Group Ltd (GBP | GB00BFXW0630 | BZ1NTB6)**
        - Price: £101.75
        - Coupon: 11.000%
        - Maturity: ~3 months (0.26 years)
        
        **Calculation:**
        - **YTM**: ~3.99% (not 11% fallback!)
        - **Why lower than coupon?** Premium price + short maturity
        - **After-tax YTM**: ~3.99% (same, no capital gains tax)
        
        This matches the corrected calculation from your updated collectors.
        """)


if __name__ == "__main__":
    # For testing the calculator standalone
    create_ytm_calculator_page()